#!/usr/bin/env python3
"""Import local GTFS Schedule into the SIGTP SQLite database."""
import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sigtp.gtfs import GTFSImportError, LICENSE_STATUSES, import_archive


def main():
    parser = argparse.ArgumentParser(description="Importe um GTFS local obtido legitimamente.")
    parser.add_argument("zipfile", type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--license-status", default="not_assessed", choices=sorted(LICENSE_STATUSES))
    parser.add_argument("--synthetic", action="store_true", help="Identifica dados inteiramente inventados.")
    args = parser.parse_args()
    demo = ROOT / "datasets" / "demo" / "demo_gtfs_original_sintetico.zip"
    try:
        synthetic = args.synthetic or args.zipfile.resolve() == demo
        if not synthetic and demo.is_file() and args.zipfile.is_file() and args.zipfile.stat().st_size == demo.stat().st_size:
            synthetic = hashlib.sha256(args.zipfile.read_bytes()).digest() == hashlib.sha256(demo.read_bytes()).digest()
        result = import_archive(args.zipfile, args.source, args.license_status, synthetic=synthetic)
    except (GTFSImportError, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
