"""Forecast evaluation harness (v0.6). It only evaluates BASELINES; no model is trained or claimed.

Rules (plano v0.6): real observed data only (REAL_OBSERVADO) unless the caller explicitly runs a labelled
synthetic exercise; temporal split without leakage (rolling origin: train strictly before each test window);
naive and seasonal-naive baselines; MAE and RMSE per fold and averaged. With fewer than
MIN_SEASONS × season points the result is INSUFFICIENT_DATA. A future model must beat these baselines on
the same folds before any performance is reported.
"""
from __future__ import annotations

from math import sqrt

MIN_SEASONS = 3


class ForecastError(ValueError):
    pass


def _metrics(actual, predicted):
    errors = [a - p for a, p in zip(actual, predicted)]
    return {"mae": round(sum(abs(e) for e in errors) / len(errors), 4),
            "rmse": round(sqrt(sum(e * e for e in errors) / len(errors)), 4)}


def evaluate_baselines(series: list[tuple[str, float]], *, nature: str, horizon: int = 7, season: int = 7,
                       folds: int = 3, allow_synthetic: bool = False) -> dict:
    if nature != "REAL_OBSERVADO" and not (allow_synthetic and nature == "SINTETICO"):
        raise ForecastError("Avaliação exige série REAL_OBSERVADO (ou exercício sintético explicitamente rotulado)")
    dates = [d for d, _ in series]
    if dates != sorted(dates) or len(set(dates)) != len(dates):
        raise ForecastError("série deve estar ordenada no tempo e sem datas repetidas")
    values = [float(v) for _, v in series]
    needed = MIN_SEASONS * season + folds * horizon
    if len(values) < needed:
        return {"status": "INSUFFICIENT_DATA", "points": len(values), "needed": needed, "label": nature,
                "note": "Sem série longitudinal suficiente; nenhum desempenho é reportado."}
    results = {"naive": [], "seasonal_naive": []}
    for k in range(folds, 0, -1):
        cut = len(values) - k * horizon
        train, test = values[:cut], values[cut:cut + horizon]
        naive = [train[-1]] * len(test)
        seasonal = [train[len(train) - season + (i % season)] for i in range(len(test))]
        results["naive"].append(_metrics(test, naive))
        results["seasonal_naive"].append(_metrics(test, seasonal))
    summary = {name: {"mae": round(sum(f["mae"] for f in fs) / len(fs), 4), "rmse": round(sum(f["rmse"] for f in fs) / len(fs), 4),
                      "folds": fs} for name, fs in results.items()}
    return {"status": "EVALUATED", "label": nature, "points": len(values), "horizon": horizon, "season": season,
            "split": "rolling-origin, treino estritamente anterior a cada janela de teste", "baselines": summary,
            "best_baseline": min(summary, key=lambda n: summary[n]["mae"]),
            "note": "Somente baselines; nenhum modelo treinado. Exercício sintético não indica desempenho real."
            if nature == "SINTETICO" else "Somente baselines; nenhum modelo treinado."}


def completed_trips_series(con, feed_id: str) -> tuple[list[tuple[str, float]], str]:
    """Daily COMPLETED counts from REAL_OBSERVADO executions only (synthetic executions are never used)."""
    rows = con.execute("""SELECT i.service_date, SUM(e.state='COMPLETED') FROM scheduled_trip_instances i
            JOIN trip_models m ON m.trip_model_id=i.trip_model_id
            JOIN trip_executions e ON e.instance_id=i.instance_id AND e.is_current=1
            JOIN data_sources d ON d.source_id=e.source_id
            WHERE m.feed_id=? AND d.evidence_nature='REAL_OBSERVADO' GROUP BY i.service_date ORDER BY i.service_date""",
                       (feed_id,)).fetchall()
    return [(r[0], r[1]) for r in rows], "REAL_OBSERVADO"
