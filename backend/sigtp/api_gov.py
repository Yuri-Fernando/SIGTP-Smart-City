"""API v2 — governance (v0.5). Writes require an API key (X-API-Key) and the role permission; write calls are
rate limited per key; public responses are aggregated with small-cell suppression."""
from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field

from . import governance as gov
from .db import connection
from .execution import ExecutionError, ingest_execution

router = APIRouter(prefix="/api/v2", tags=["v2 — governança (v0.5)"])
limiter = gov.RateLimiter()


def _run(api_key, permission, fn):
    with connection() as con:
        actor = gov.authenticate(con, api_key)
        try:
            gov.authorize(actor, permission)
        except gov.PermissionDenied as exc:
            raise HTTPException(401 if actor is None else 403, str(exc)) from exc
        if not limiter.check(actor["actor_id"]):
            raise HTTPException(429, "Limite de requisições excedido")
        try:
            con.execute("BEGIN IMMEDIATE")
            return fn(con, actor)
        except (gov.GovernanceError, ExecutionError, ValueError, sqlite3.IntegrityError) as exc:
            raise HTTPException(422, str(exc)) from exc


class OccurrenceIn(BaseModel):
    scope: str = Field(min_length=3, max_length=200)
    type: str
    description: str = Field(min_length=3, max_length=500)
    observed_at: str | None = None
    feed_id: str | None = None
    route_id: str | None = None
    stop_id: str | None = None
    priority: str = "normal"


class TransitionIn(BaseModel):
    status: str
    assigned_to: str | None = None


class ActionIn(BaseModel):
    objective: str = Field(min_length=3)
    responsible_id: str
    acceptance_criteria: str = Field(min_length=3)
    due_date: str
    occurrence_id: int | None = None
    indicator_result_id: int | None = None
    estimated_cost_brl: float | None = Field(None, ge=0)


class DecisionIn(BaseModel):
    decision: str
    justification: str = Field(min_length=3)


class VerifyIn(BaseModel):
    result: str = Field(min_length=3)


class EvidenceIn(BaseModel):
    owner_kind: str
    owner_id: int
    kind: str
    uri: str
    sha256: str | None = None
    captured_at: str | None = None


class AssessmentIn(BaseModel):
    feed_id: str
    stop_id: str
    assessed_on: str
    checklist: dict[str, bool]


class ExecutionIn(BaseModel):
    instance_id: int
    state: str
    ingest_key: str
    source_id: str
    actual_start: str | None = None
    actual_end: str | None = None
    vehicle_id: str | None = None
    reason: str | None = None
    evidence: str | None = None


@router.post("/occurrences", summary="P07 — registrar manifestação (atendimento, cidadão, gestor)")
def post_occurrence(body: OccurrenceIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "occurrence.create", lambda con, a: gov.create_occurrence(con, a, **body.model_dump()))


@router.post("/occurrences/{occurrence_id}/status", summary="P07 — triagem e encaminhamento")
def post_occurrence_status(occurrence_id: int, body: TransitionIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "occurrence.triage",
                lambda con, a: gov.transition_occurrence(con, a, occurrence_id, body.status, body.assigned_to))


@router.get("/occurrences", summary="Lista restrita de ocorrências (perfis internos)")
def get_occurrences(x_api_key: str | None = Header(None), status: str | None = None):
    def fn(con, actor):
        sql, args = "SELECT occurrence_id, protocol, scope, type, priority, status, received_at, assigned_to FROM occurrences", []
        if status:
            sql, args = sql + " WHERE status=?", [status]
        return [dict(r) for r in con.execute(sql + " ORDER BY occurrence_id", args)]
    return _run(x_api_key, "occurrence.read", fn)


@router.get("/occurrences/summary", summary="Q10 público — agregado com supressão de células pequenas")
def occurrences_summary():
    with connection() as con:
        return gov.occurrence_summary(con)


@router.post("/actions", summary="P08 — propor ação com origem, responsável, prazo e critério de aceite")
def post_action(body: ActionIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "action.create", lambda con, a: gov.create_action(con, a, **body.model_dump()))


@router.post("/actions/{action_id}/decision", summary="P08 — decisão humana justificada (gestor)")
def post_decision(action_id: int, body: DecisionIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "action.decide", lambda con, a: gov.decide_action(con, a, action_id, body.decision, body.justification))


@router.post("/actions/{action_id}/start", summary="P09 — iniciar ação aprovada")
def post_start(action_id: int, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "action.execute", lambda con, a: gov.start_action(con, a, action_id))


@router.post("/actions/{action_id}/complete", summary="P09 — concluir com evidência")
def post_complete(action_id: int, x_api_key: str | None = Header(None), actual_cost_brl: float | None = Query(None, ge=0)):
    return _run(x_api_key, "action.execute", lambda con, a: gov.complete_action(con, a, action_id, actual_cost_brl))


@router.post("/actions/{action_id}/verify", summary="P10 — verificação por outro ator")
def post_verify(action_id: int, body: VerifyIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "action.verify", lambda con, a: gov.verify_action(con, a, action_id, body.result))


@router.post("/evidences", summary="C24 — registrar evidência (um proprietário)")
def post_evidence(body: EvidenceIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "evidence.create", lambda con, a: gov.add_evidence(con, a, **body.model_dump()))


@router.post("/assessments", summary="C14 — vistoria de ponto com checklist")
def post_assessment(body: AssessmentIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "assessment.create", lambda con, a: gov.create_assessment(con, a, **body.model_dump()))


@router.post("/executions", summary="P04 — ingestão autenticada de execução (operadora)")
def post_execution(body: ExecutionIn, x_api_key: str | None = Header(None)):
    return _run(x_api_key, "execution.ingest",
                lambda con, a: ingest_execution(con, actor=a["actor_id"], **body.model_dump()))


@router.get("/indicators/a4", summary="A4 — paradas vistoriadas aprovadas e taxa de vistoria")
def a4(feed_id: str, on_date: str = Query(pattern=r"^\d{4}-\d{2}-\d{2}$")):
    with connection() as con:
        return gov.accessibility_a4(con, feed_id, on_date)


@router.get("/indicators/g1", summary="G1 — ações verificadas no prazo")
def g1(period_start: str = Query(pattern=r"^\d{4}-\d{2}-\d{2}$"), period_end: str = Query(pattern=r"^\d{4}-\d{2}-\d{2}$")):
    with connection() as con:
        return gov.actions_g1(con, period_start, period_end)
