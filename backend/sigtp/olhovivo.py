"""SPTrans Olho Vivo API v2.1 client (v0.3) — token from environment, session cookie, rate limit,
exponential backoff and short cache. Without SPTRANS_OLHOVIVO_TOKEN the integration status is
BLOCKED_BY_CONFIGURATION and nothing is requested. The base URL follows the official developer guide
(https://www.sptrans.com.br/desenvolvedores/api-do-olho-vivo-guia-de-referencia/documentacao-api/) and can be
overridden by SPTRANS_OLHOVIVO_BASE_URL; confirm terms and limits before collecting.

Positions are stored in C12 as REAL_OBSERVADO only, idempotently (event_key) and UNRECONCILED: linking an
observation to a dated trip (C09/C11) is a separate, explicit step (P04/P05). No collection was performed
in this repository; tests use a fake transport with the documented payload shape.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.cookiejar import CookieJar

from .timeutil import normalize_instant

DEFAULT_BASE_URL = "http://api.olhovivo.sptrans.com.br/v2.1"
TOKEN_ENV = "SPTRANS_OLHOVIVO_TOKEN"


class OlhoVivoError(RuntimeError):
    pass


class UrllibTransport:
    def __init__(self, timeout_s: float = 15):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        self.timeout = timeout_s

    def request(self, method: str, url: str) -> tuple[int, bytes]:
        req = urllib.request.Request(url, method=method, data=b"" if method == "POST" else None,
                                     headers={"User-Agent": "SIGTP-research-prototype"})
        try:
            with self.opener.open(req, timeout=self.timeout) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read() if exc.fp else b""


class OlhoVivoClient:
    def __init__(self, token: str | None = None, *, base_url: str | None = None, transport=None,
                 min_interval_s: float = 15.0, cache_ttl_s: float = 30.0, max_retries: int = 3,
                 sleep=time.sleep, clock=time.monotonic):
        self.token = token if token is not None else os.environ.get(TOKEN_ENV)
        self.base_url = (base_url or os.environ.get("SPTRANS_OLHOVIVO_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self.transport = transport or UrllibTransport()
        self.min_interval, self.cache_ttl, self.max_retries = min_interval_s, cache_ttl_s, max_retries
        self.sleep, self.clock = sleep, clock
        self.authenticated = False
        self._last_call = None
        self._cache: dict[str, tuple[float, object]] = {}

    def status(self) -> str:
        return "BLOCKED_BY_CONFIGURATION" if not self.token else ("AUTHENTICATED" if self.authenticated else "CONFIGURED")

    def _call(self, method: str, path: str):
        if not self.token:
            raise OlhoVivoError(f"BLOCKED_BY_CONFIGURATION: defina {TOKEN_ENV} (token individual do desenvolvedor)")
        if self._last_call is not None:
            wait = self.min_interval - (self.clock() - self._last_call)
            if wait > 0:
                self.sleep(wait)
        for attempt in range(self.max_retries + 1):
            self._last_call = self.clock()
            try:
                status, body = self.transport.request(method, self.base_url + path)
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                status, body = None, str(exc).encode()
            if status == 200:
                return json.loads(body.decode("utf-8") or "null")
            if status in (401, 403):
                raise OlhoVivoError(f"Acesso negado pela API ({status}); revise token e termos")
            if attempt < self.max_retries:
                self.sleep(2 ** attempt)
        raise OlhoVivoError(f"Falha após {self.max_retries + 1} tentativas (último status {status})")

    def authenticate(self) -> bool:
        from urllib.parse import quote
        result = self._call("POST", f"/Login/Autenticar?token={quote(self.token or '')}")
        self.authenticated = result is True
        if not self.authenticated:
            raise OlhoVivoError("Autenticação recusada pela API Olho Vivo")
        return True

    def positions(self):
        cached = self._cache.get("/Posicao")
        if cached and self.clock() - cached[0] < self.cache_ttl:
            return cached[1]
        if not self.authenticated:
            self.authenticate()
        payload = self._call("GET", "/Posicao")
        self._cache["/Posicao"] = (self.clock(), payload)
        return payload


def parse_positions(payload) -> list[dict]:
    """Flatten the documented /Posicao payload: {"hr": ..., "l": [{"c": line, "vs": [{"p","a","ta","py","px"}]}]}."""
    records = []
    for line in (payload or {}).get("l") or []:
        for vehicle in line.get("vs") or []:
            try:
                observed = normalize_instant(vehicle["ta"])
                lat, lon = float(vehicle["py"]), float(vehicle["px"])
            except (KeyError, TypeError, ValueError):
                continue
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                continue
            records.append({"vehicle_ref": str(vehicle.get("p")), "route_ref": line.get("c"), "observed_at": observed,
                            "lat": lat, "lon": lon,
                            "accessible_declared": None if vehicle.get("a") is None else int(bool(vehicle.get("a")))})
    return records


def store_positions(con, records: list[dict], source_id: str, received_at: str | None = None) -> dict:
    nature = con.execute("SELECT evidence_nature FROM data_sources WHERE source_id=?", (source_id,)).fetchone()
    if nature is None or nature[0] != "REAL_OBSERVADO":
        raise OlhoVivoError("Posições AVL exigem fonte C19 REAL_OBSERVADO registrada")
    received = received_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    inserted = 0
    for r in records:
        key = hashlib.sha1(f"{source_id}|{r['vehicle_ref']}|{r['observed_at']}".encode()).hexdigest()
        cur = con.execute("""INSERT OR IGNORE INTO avl_observations (vehicle_ref, route_ref, observed_at, received_at, lat,
                             lon, accessible_declared, source_id, quality, event_key) VALUES (?,?,?,?,?,?,?,?,?,?)""",
                          (r["vehicle_ref"], r["route_ref"], r["observed_at"], received, r["lat"], r["lon"],
                           r["accessible_declared"], source_id, "raw_avl", key))
        inserted += cur.rowcount
    return {"received": len(records), "inserted": inserted, "duplicates": len(records) - inserted}
