#!/usr/bin/env python3
"""Export the traceability catalogue (C01–C34, Q01–Q15, R01–R16, indicators) to docs/MATRIZ_RASTREABILIDADE_V02.csv.
Single source of truth: backend/sigtp/catalog.py."""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sigtp.catalog import CLASSES, INDICATORS, QUESTIONS, RULES  # noqa: E402


def main():
    target = ROOT / "docs" / "MATRIZ_RASTREABILIDADE_V02.csv"
    with target.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["tipo", "id", "nome", "status", "processos", "classes_ou_persistencia", "medida_ou_formula", "observacao"])
        for cid, name, status, persistence, note in CLASSES:
            writer.writerow(["classe", cid, name, status, "", persistence, "", note])
        for qid, question, processes, classes, measure, status in QUESTIONS:
            writer.writerow(["pergunta", qid, question, status.split(":")[0], processes, classes, measure, status])
        for code, name, formula, unit, status, method in INDICATORS:
            writer.writerow(["indicador", code, name, status, "", method or "", f"{formula} [{unit}]", ""])
        for rid, name, status, evidence in RULES:
            writer.writerow(["regra", rid, name, status, "", "", "", evidence])
    print(f"Wrote {target.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
