"""Governance (v0.5): actors/roles (C32), API keys, RBAC, occurrences (C15), improvement actions (C16),
stop assessments (C14), evidences (C24), workflow P07–P11, indicators A4 and G1.

Rules: least privilege (Word, section 4.1); decisions are human and justified (R10); an action has origin,
responsible, due date and acceptance criterion and is verified by someone other than who completed it (R16);
descriptions are minimised; public summaries suppress cells below SMALL_CELL to avoid identifying people.
Keys are stored as PBKDF2-SHA256 hashes; the plaintext is shown only once at creation.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import time
from collections import defaultdict, deque
from datetime import date, datetime, timezone

ROLES = ("gestor", "planejamento", "operadora", "analista", "atendimento", "cidadao")
PERMISSIONS = {
    "occurrence.create": {"atendimento", "cidadao", "gestor"},
    "occurrence.triage": {"atendimento", "gestor"},
    "occurrence.read": {"atendimento", "gestor", "planejamento", "analista"},
    "action.create": {"planejamento", "gestor"},
    "action.decide": {"gestor"},
    "action.execute": {"planejamento", "operadora"},
    "action.verify": {"analista", "gestor"},
    "assessment.create": {"analista", "planejamento"},
    "evidence.create": {"atendimento", "operadora", "analista", "planejamento", "gestor"},
    "execution.ingest": {"operadora"},
}
OCCURRENCE_FLOW = {"OPEN": {"TRIAGED", "REJECTED"}, "TRIAGED": {"IN_ACTION", "CLOSED", "REJECTED"}, "IN_ACTION": {"CLOSED"}}
SMALL_CELL = 3
PBKDF2_ROUNDS = 120_000


class GovernanceError(ValueError):
    pass


class PermissionDenied(PermissionError):
    pass


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _hash(secret: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", secret.encode(), bytes.fromhex(salt), PBKDF2_ROUNDS).hex()


def _audit(con, event, target, actor_id, detail):
    con.execute("INSERT INTO audit_log(event,target,happened_at,actor,detail) VALUES(?,?,?,?,?)",
                (event, target, _now(), actor_id, json.dumps(detail, ensure_ascii=False)))


def create_actor(con, display_name: str, role: str, organization: str | None = None) -> dict:
    if role not in ROLES or not display_name.strip():
        raise GovernanceError(f"perfil deve ser um de {', '.join(ROLES)}")
    actor_id = "ACT-" + secrets.token_hex(4)
    con.execute("INSERT INTO actors (actor_id, display_name, role, organization, valid_from) VALUES (?,?,?,?,?)",
                (actor_id, display_name.strip(), role, organization, _now()))
    key_id, secret, salt = secrets.token_hex(6), secrets.token_urlsafe(32), secrets.token_hex(16)
    con.execute("INSERT INTO api_keys VALUES (?,?,?,?,?,NULL)", (key_id, actor_id, salt, _hash(secret, salt), _now()))
    _audit(con, "actor_created", actor_id, "admin_cli", {"role": role})
    return {"actor_id": actor_id, "role": role, "api_key": f"sigtp_{key_id}_{secret}"}


def revoke_key(con, key_id: str) -> None:
    con.execute("UPDATE api_keys SET revoked_at=? WHERE key_id=? AND revoked_at IS NULL", (_now(), key_id))


def authenticate(con, api_key: str | None) -> dict | None:
    if not api_key or not api_key.startswith("sigtp_") or api_key.count("_") < 2:
        return None
    _, key_id, secret = api_key.split("_", 2)
    row = con.execute("""SELECT k.salt, k.key_hash, a.* FROM api_keys k JOIN actors a USING(actor_id)
                         WHERE k.key_id=? AND k.revoked_at IS NULL AND a.status='ACTIVE'""", (key_id,)).fetchone()
    if row is None or not hmac.compare_digest(_hash(secret, row["salt"]), row["key_hash"]):
        return None
    return {"actor_id": row["actor_id"], "role": row["role"], "display_name": row["display_name"]}


def authorize(actor: dict | None, permission: str) -> dict:
    if actor is None:
        raise PermissionDenied("autenticação obrigatória (X-API-Key)")
    if actor["role"] not in PERMISSIONS[permission]:
        raise PermissionDenied(f"perfil {actor['role']} não pode executar {permission}")
    return actor


class RateLimiter:
    """Sliding window per key: at most `limit` calls in `window_s` seconds."""

    def __init__(self, limit: int = 30, window_s: float = 60.0, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window_s, clock
        self.calls = defaultdict(deque)

    def check(self, key: str) -> bool:
        now, queue = self.clock(), self.calls[key]
        while queue and now - queue[0] > self.window:
            queue.popleft()
        if len(queue) >= self.limit:
            return False
        queue.append(now)
        return True


# ------------------------------------------------------------------ P07 occurrences
def create_occurrence(con, actor, *, scope: str, type: str, description: str, observed_at: str | None = None,
                      feed_id=None, route_id=None, stop_id=None, instance_id=None, priority: str = "normal") -> dict:
    authorize(actor, "occurrence.create")
    if not scope.strip():
        raise GovernanceError("escopo/localização obrigatório")
    description = " ".join(description.split())[:500]
    cur = con.execute("""INSERT INTO occurrences (protocol, feed_id, route_id, stop_id, instance_id, scope, observed_at,
                         received_at, type, description, priority, registered_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                      ("PENDENTE-" + secrets.token_hex(4), feed_id, route_id, stop_id, instance_id, scope.strip(), observed_at,
                       _now(), type, description, priority, actor["actor_id"]))
    protocol = f"OC-{date.today():%Y%m%d}-{cur.lastrowid:05d}"
    con.execute("UPDATE occurrences SET protocol=? WHERE occurrence_id=?", (protocol, cur.lastrowid))
    _audit(con, "occurrence_created", protocol, actor["actor_id"], {"type": type})
    return {"occurrence_id": cur.lastrowid, "protocol": protocol, "status": "OPEN"}


def transition_occurrence(con, actor, occurrence_id: int, new_status: str, assigned_to: str | None = None) -> dict:
    authorize(actor, "occurrence.triage")
    row = con.execute("SELECT status FROM occurrences WHERE occurrence_id=?", (occurrence_id,)).fetchone()
    if row is None:
        raise GovernanceError("ocorrência inexistente")
    if new_status not in OCCURRENCE_FLOW.get(row["status"], set()):
        raise GovernanceError(f"transição {row['status']} → {new_status} não permitida")
    con.execute("UPDATE occurrences SET status=?, assigned_to=COALESCE(?, assigned_to) WHERE occurrence_id=?",
                (new_status, assigned_to, occurrence_id))
    _audit(con, "occurrence_status", str(occurrence_id), actor["actor_id"], {"from": row["status"], "to": new_status})
    return {"occurrence_id": occurrence_id, "status": new_status}


# ------------------------------------------------------------------ P08–P10 actions
def create_action(con, actor, *, objective: str, responsible_id: str, acceptance_criteria: str, due_date: str,
                  occurrence_id: int | None = None, indicator_result_id: int | None = None,
                  estimated_cost_brl: float | None = None) -> dict:
    authorize(actor, "action.create")
    if occurrence_id is None and indicator_result_id is None:
        raise GovernanceError("a ação precisa de origem: ocorrência e/ou resultado de indicador")
    if not acceptance_criteria.strip():
        raise GovernanceError("critério de aceite obrigatório")
    date.fromisoformat(due_date)
    cur = con.execute("""INSERT INTO improvement_actions (occurrence_id, indicator_result_id, responsible_id, objective,
                         estimated_cost_brl, acceptance_criteria, due_date, created_by, created_at) VALUES (?,?,?,?,?,?,?,?,?)""",
                      (occurrence_id, indicator_result_id, responsible_id, objective, estimated_cost_brl,
                       acceptance_criteria, due_date, actor["actor_id"], _now()))
    _audit(con, "action_created", str(cur.lastrowid), actor["actor_id"], {"origin": occurrence_id or indicator_result_id})
    return {"action_id": cur.lastrowid, "decision": "PENDING", "status": "PLANNED"}


def _action(con, action_id):
    row = con.execute("SELECT * FROM improvement_actions WHERE action_id=?", (action_id,)).fetchone()
    if row is None:
        raise GovernanceError("ação inexistente")
    return row


def decide_action(con, actor, action_id: int, decision: str, justification: str) -> dict:
    authorize(actor, "action.decide")
    row = _action(con, action_id)
    if row["decision"] != "PENDING" or decision not in ("APPROVED", "REJECTED"):
        raise GovernanceError("decisão já registrada ou inválida")
    if not justification.strip():
        raise GovernanceError("justificativa humana obrigatória")
    status = "CANCELLED" if decision == "REJECTED" else row["status"]
    con.execute("""UPDATE improvement_actions SET decision=?, decision_justification=?, decided_by=?, decided_at=?, status=?,
                   version=version+1 WHERE action_id=?""", (decision, justification.strip(), actor["actor_id"], _now(), status, action_id))
    _audit(con, "action_decided", str(action_id), actor["actor_id"], {"decision": decision})
    return {"action_id": action_id, "decision": decision, "status": status}


def start_action(con, actor, action_id: int) -> dict:
    authorize(actor, "action.execute")
    row = _action(con, action_id)
    if row["decision"] != "APPROVED" or row["status"] != "PLANNED":
        raise GovernanceError("só ações aprovadas e planejadas podem iniciar")
    con.execute("UPDATE improvement_actions SET status='IN_PROGRESS', version=version+1 WHERE action_id=?", (action_id,))
    _audit(con, "action_started", str(action_id), actor["actor_id"], {})
    return {"action_id": action_id, "status": "IN_PROGRESS"}


def complete_action(con, actor, action_id: int, actual_cost_brl: float | None = None) -> dict:
    authorize(actor, "action.execute")
    row = _action(con, action_id)
    if row["status"] != "IN_PROGRESS":
        raise GovernanceError("só ações em andamento podem ser concluídas")
    if not con.execute("SELECT 1 FROM evidences WHERE owner_kind='action' AND owner_id=?", (action_id,)).fetchone():
        raise GovernanceError("conclusão exige evidência de implantação (C24)")
    con.execute("""UPDATE improvement_actions SET status='DONE', completed_by=?, completed_at=?, actual_cost_brl=?,
                   version=version+1 WHERE action_id=?""", (actor["actor_id"], _now(), actual_cost_brl, action_id))
    _audit(con, "action_completed", str(action_id), actor["actor_id"], {})
    return {"action_id": action_id, "status": "DONE"}


def verify_action(con, actor, action_id: int, result: str) -> dict:
    authorize(actor, "action.verify")
    row = _action(con, action_id)
    if row["status"] != "DONE":
        raise GovernanceError("só ações concluídas podem ser verificadas")
    if row["completed_by"] == actor["actor_id"]:
        raise GovernanceError("separação de funções: quem concluiu não pode verificar")
    con.execute("""UPDATE improvement_actions SET status='VERIFIED', verified_by=?, verified_at=?, result=?, version=version+1
                   WHERE action_id=?""", (actor["actor_id"], _now(), result, action_id))
    _audit(con, "action_verified", str(action_id), actor["actor_id"], {"result": result[:200]})
    return {"action_id": action_id, "status": "VERIFIED",
            "note": "Verificação administrativa do critério de aceite; não comprova melhoria territorial (R16)."}


def add_evidence(con, actor, *, owner_kind: str, owner_id: int, kind: str, uri: str, sha256: str | None = None,
                 captured_at: str | None = None) -> dict:
    authorize(actor, "evidence.create")
    table = {"occurrence": ("occurrences", "occurrence_id"), "action": ("improvement_actions", "action_id"),
             "assessment": ("stop_assessments", "assessment_id"), "execution": ("trip_executions", "execution_id")}.get(owner_kind)
    if table is None or not con.execute(f"SELECT 1 FROM {table[0]} WHERE {table[1]}=?", (owner_id,)).fetchone():
        raise GovernanceError("proprietário da evidência inexistente")
    cur = con.execute("""INSERT INTO evidences (owner_kind, owner_id, kind, uri, sha256, captured_at, received_at, registered_by)
                         VALUES (?,?,?,?,?,?,?,?)""", (owner_kind, owner_id, kind, uri, sha256, captured_at, _now(), actor["actor_id"]))
    return {"evidence_id": cur.lastrowid}


# ------------------------------------------------------------------ C14 and indicators A4 / G1
def create_assessment(con, actor, *, feed_id: str, stop_id: str, assessed_on: str, checklist: dict,
                      method_id: str = "A4_SIGTP_v1", validity_days: int = 365) -> dict:
    authorize(actor, "assessment.create")
    if not checklist or not all(isinstance(v, bool) for v in checklist.values()):
        raise GovernanceError("checklist deve ter itens booleanos")
    day = date.fromisoformat(assessed_on)
    conclusion = "APPROVED" if all(checklist.values()) else "REJECTED"
    valid_until = date.fromordinal(day.toordinal() + validity_days).isoformat()
    cur = con.execute("""INSERT INTO stop_assessments (feed_id, stop_id, method_id, assessed_on, actor_id, checklist_json,
                         conclusion, valid_until) VALUES (?,?,?,?,?,?,?,?)""",
                      (feed_id, stop_id, method_id, assessed_on, actor["actor_id"], json.dumps(checklist), conclusion, valid_until))
    return {"assessment_id": cur.lastrowid, "conclusion": conclusion, "valid_until": valid_until}


def accessibility_a4(con, feed_id: str, on_date: str) -> dict:
    active = {r[0] for r in con.execute("SELECT DISTINCT stop_id FROM itinerary_stops WHERE feed_id=?", (feed_id,))}
    latest = {}
    for r in con.execute("""SELECT stop_id, conclusion, assessed_on FROM stop_assessments
                            WHERE feed_id=? AND assessed_on<=? AND valid_until>=? ORDER BY assessed_on, assessment_id""",
                         (feed_id, on_date, on_date)):
        if r["stop_id"] in active:
            latest[r["stop_id"]] = r["conclusion"]
    rate = {"assessed": len(latest), "active": len(active),
            "value": round(100 * len(latest) / len(active), 1) if active else None}
    if not latest:
        return {"code": "A4", "status": "NOT_CALCULABLE", "value": None, "inspection_rate": rate,
                "reason": "nenhuma parada ativa com vistoria válida; não vistoriado ≠ acessível"}
    approved = sum(1 for c in latest.values() if c == "APPROVED")
    return {"code": "A4", "method_id": "A4_SIGTP_v1", "status": "CALCULATED", "unit": "%",
            "value": round(100 * approved / len(latest), 1), "numerator": approved, "denominator": len(latest),
            "inspection_rate": rate, "not_assessed": len(active) - len(latest)}


def actions_g1(con, period_start: str, period_end: str) -> dict:
    rows = con.execute("""SELECT due_date, status, verified_at FROM improvement_actions
                          WHERE decision='APPROVED' AND due_date BETWEEN ? AND ?""", (period_start, period_end)).fetchall()
    if not rows:
        return {"code": "G1", "status": "NOT_CALCULABLE", "value": None, "reason": "nenhuma ação aprovada com prazo no período"}
    ok = sum(1 for r in rows if r["status"] == "VERIFIED" and r["verified_at"][:10] <= r["due_date"])
    return {"code": "G1", "method_id": "G1_SIGTP_v1", "status": "CALCULATED", "unit": "%", "value": round(100 * ok / len(rows), 1),
            "numerator": ok, "denominator": len(rows), "note": "Produto administrativo; não mede sozinho melhora do transporte."}


def occurrence_summary(con) -> dict:
    """Public aggregate (Q10) with small-cell suppression; no protocol, description or identity."""
    cells = []
    for r in con.execute("SELECT type, status, COUNT(*) AS n FROM occurrences GROUP BY type, status ORDER BY type, status"):
        cells.append({"type": r["type"], "status": r["status"], "count": r["n"] if r["n"] >= SMALL_CELL else f"<{SMALL_CELL}"})
    return {"cells": cells, "suppression": f"contagens menores que {SMALL_CELL} são suprimidas"}
