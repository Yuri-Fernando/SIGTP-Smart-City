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
    parser.add_argument("--timezone", default=None,
                        help="Fuso IANA, somente se o feed não tiver agency.txt (registrado como declarado na importação).")
    args = parser.parse_args()
    demos = [ROOT / "datasets" / "demo" / name for name in ("demo_gtfs_original_sintetico.zip", "demo_v02_gtfs_sintetico.zip")]
    try:
        synthetic = args.synthetic
        if not synthetic and args.zipfile.is_file():
            digest = hashlib.sha256(args.zipfile.read_bytes()).digest()
            synthetic = any(d.is_file() and hashlib.sha256(d.read_bytes()).digest() == digest for d in demos)
        result = import_archive(args.zipfile, args.source, args.license_status, synthetic=synthetic,
                                timezone_name=args.timezone)
    except (GTFSImportError, OSError) as exc:
        print(f"ERRO: {exc}", file=sys.stderr)
        return 2
    print(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
