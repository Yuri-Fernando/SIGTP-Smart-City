#!/usr/bin/env python3
"""Produces an ORIGINAL SYNTHETIC GTFS Schedule zip for exercising the CLI importer."""
from pathlib import Path
import csv,io,zipfile
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'datasets'/'demo'
OUT=SRC/'demo_gtfs_original_sintetico.zip'
with zipfile.ZipFile(OUT,'w') as z:
    z.writestr(zipfile.ZipInfo('agency.txt'),'agency_id,agency_name,agency_url,agency_timezone\nA0,Agencia Ficticia SIGTP,https://example.org,America/Sao_Paulo\n')
    for name in ['routes','stops','trips','stop_times','calendar','calendar_dates']:
        with (SRC/(name+'.csv')).open(encoding='utf-8',newline='') as f:
            reader=csv.DictReader(f)
            convert={'stops':{'lat':'stop_lat','lon':'stop_lon'}}.get(name,{})
            fields=[convert.get(x,x) for x in reader.fieldnames]
            tmp=io.StringIO();w=csv.DictWriter(tmp,fieldnames=fields);w.writeheader()
            for r in reader:
                out={convert.get(k,k):v for k,v in r.items()}
                w.writerow(out)
            z.writestr(zipfile.ZipInfo(name+'.txt'),tmp.getvalue())
print('Criado GTFS totalmente fictício:',OUT)
