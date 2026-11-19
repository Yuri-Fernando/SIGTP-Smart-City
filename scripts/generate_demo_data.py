#!/usr/bin/env python3
"""Reproducible fixtures. Every coordinate, population and schedule here is invented."""
from pathlib import Path
import csv

DST=Path(__file__).resolve().parents[1]/'datasets'/'demo'
DST.mkdir(parents=True,exist_ok=True)
def export(name,fields,rows):
    with (DST/f'{name}.csv').open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)

stops=[
 ('S01','Ponto Fictício Central A',-23.5490,-46.6370,1),
 ('S02','Ponto Fictício Central B',-23.5490,-46.6320,1),
 ('S03','Ponto Fictício Norte',-23.5440,-46.6360,0),
 ('S04','Ponto Fictício Sul',-23.5550,-46.6360,1),
 ('S05','Ponto Fictício Leste',-23.5505,-46.6275,0),
 ('S06','Ponto Fictício Oeste',-23.5505,-46.6450,1),
 ('S07','Ponto Fictício Norte Distante',-23.5402,-46.6400,0),
 ('S08','Ponto Fictício Sul Distante',-23.5590,-46.6380,0),
 ('S09','Ponto Fictício Leste Distante',-23.5520,-46.6220,0),
]
export('stops',['stop_id','stop_name','lat','lon','wheelchair_boarding'],stops)
routes=[('R01','EX-101','Exemplo Norte–Centro',3),('R02','EX-202','Exemplo Sul–Centro',3),('R03','EX-303','Exemplo Leste–Oeste',3),('R04','EX-404','Exemplo Periferia–Centro',3)]
export('routes',['route_id','route_short_name','route_long_name','route_type'],routes)
paths={'R01':['S07','S03','S01','S02'],'R02':['S08','S04','S01','S02'],'R03':['S06','S01','S02','S05','S09'],'R04':['S07','S03','S01','S04','S08']}
trips=[]; times=[]
for r in routes:
    for i,hhmm in enumerate(['06:00','06:30','07:00','07:30']):
        tid=f'T{r[0]}-{i+1:02d}'
        trips.append((tid,r[0],'WD',r[2],0))
        start=int(hhmm[:2])*60+int(hhmm[3:]);
        for n,sid in enumerate(paths[r[0]],1):
            mins=start+(n-1)*8
            t=f'{mins//60:02d}:{mins%60:02d}:00'
            times.append((tid,n,sid,t,t))
export('trips',['trip_id','route_id','service_id','trip_headsign','direction_id'],trips)
export('stop_times',['trip_id','stop_sequence','stop_id','arrival_time','departure_time'],times)
export('calendar',['service_id','monday','tuesday','wednesday','thursday','friday','saturday','sunday','start_date','end_date'],[('WD',1,1,1,1,1,0,0,'20260101','20261231')])
export('calendar_dates',['service_id','date','exception_type'],[])
zones=[
 ('Z01','Zona Fictícia Alpha',2100,-23.5486,-46.6370,2026,'synthetic'),
 ('Z02','Zona Fictícia Beta',1400,-23.5445,-46.6370,2026,'synthetic'),
 ('Z03','Zona Fictícia Gamma',1700,-23.5540,-46.6358,2026,'synthetic'),
 ('Z04','Zona Fictícia Delta',900,-23.5510,-46.6280,2026,'synthetic'),
 ('Z05','Zona Fictícia Epsilon',800,-23.5460,-46.6470,2026,'synthetic'),
 ('Z06','Zona Fictícia Zeta',1100,-23.5580,-46.6490,2026,'synthetic'),
 ('Z07','Zona Fictícia Eta',1300,-23.5390,-46.6505,2026,'synthetic'),
 ('Z08','Zona Fictícia Theta',1500,-23.5506,-46.6220,2026,'synthetic'),
]
export('zones',['zone_id','zone_name','population','representative_lat','representative_lon','population_year','evidence'],zones)
print('Demo-only fixtures generated:',len(stops),'stops;',len(routes),'routes;',len(trips),'trips;',len(zones),'zones')
