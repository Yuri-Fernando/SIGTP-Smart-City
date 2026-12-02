'use strict';
/* Aba "Acesso e cenários" (v0.4–v0.6): A1/A2/A3 por rede caminhável, métricas O2–O4, Q1/Q3/A4/G1,
   cenário de frota (SIMULAÇÃO) e exportações com proveniência. Nenhuma requisição externa. */

const AX = {territory: 'DEMO', zone_version: 'demo-v0.4', network_id: 'DEMO_WALK_V04', feed_id: 'DEMO_V02_SINTETICO'};
const ZONE_COLOR = {REACHED: '#0e827b', NOT_REACHED: '#d8a521', NOT_ALLOCABLE: '#9aa9b8'};
let axMap, axZones, axNet, axLoaded, axRequest = 0;

const axParams = extra => new URLSearchParams({...AX, service_date: $('axDate').value, ...extra});
const pct = v => v === null || v === undefined ? 'N/C' : fmt(v) + '%';

function axCard(label, value, caption) {
  return `<div class="kpi"><div class="top">${esc(label)}</div><strong>${value}</strong><div class="metric-caption">${caption}</div></div>`;
}

async function axInit() {
  axMap = L.map('axMap');
  axNet = L.layerGroup().addTo(axMap);
  axZones = L.layerGroup().addTo(axMap);
  const net = await get('/api/v2/walk-networks/' + AX.network_id + '.geojson');
  L.geoJSON(net, {style: f => f.properties.barrier ? {color: '#c8553f', weight: 3, dashArray: '3,4'} : {color: '#b9c4cf', weight: 1}})
    .addTo(axNet);
  const networks = await get('/api/v2/walk-networks');
  const info = networks.find(n => n.network_id === AX.network_id);
  $('axTopology').textContent = info ? `Rede ${info.network_id}: ${info.nodes} nós, ${info.segments} segmentos, ${info.components} componentes `
    + `(maior: ${fmt(info.largest_component_share * 100)}%), ${info.topology_report.barrier_segments} segmentos de barreira (tracejado vermelho).` : '';
  await axRefresh();
  const runs = await get('/api/v2/indicators/q1');
  $('axEtl').innerHTML = runs.map(r => `<tr><td>${r.run_id}</td><td>${esc(r.source_kind)}</td><td>${esc(r.input)}</td><td>${esc(r.status)}</td><td>${pct(r.value)}</td></tr>`).join('');
}

async function axRefresh() {
  const request = ++axRequest;
  const threshold = $('axThreshold').value;
  $('axStatus').textContent = 'Calculando…';
  try {
    const [a1, a2, a3, sens, metrics, q3, a4, g1, scen] = await Promise.all([
      get('/api/v2/access?' + axParams({threshold_m: threshold})),
      get('/api/v2/access?' + axParams({threshold_m: threshold, hour_from: $('axFrom').value, hour_to: $('axTo').value})),
      get('/api/v2/access/equity?' + axParams({threshold_m: threshold})),
      get('/api/v2/access/sensitivity?' + axParams({})),
      get('/api/v2/feeds/' + AX.feed_id + '/metrics?' + new URLSearchParams({service_date: $('axDate').value})),
      get('/api/v2/indicators/q3'),
      get('/api/v2/indicators/a4?' + new URLSearchParams({feed_id: AX.feed_id, on_date: $('axDate').value})),
      get('/api/v2/indicators/g1?' + new URLSearchParams({period_start: $('axDate').value.slice(0, 8) + '01', period_end: $('axDate').value.slice(0, 8) + '28'})),
      get('/api/v2/scenarios/frequency?' + axParams({fleet_max: $('axFleet').value, equity_weight: $('axEquity').value}))
    ]);
    if (request !== axRequest) return;
    $('axKpis').innerHTML =
      axCard('A1 · REDE CAMINHÁVEL', pct(a1.value), `${fmt(a1.numerator, 0)} / ${fmt(a1.denominator, 0)} hab. · ≤ ${a1.threshold_m} m · ${a1.stops_with_service} paradas com embarque`)
      + axCard('LINHA RETA (NÃO É A1)', pct(a1.straight_line_comparison.value), 'Mesmo limiar em linha reta, só para comparação')
      + axCard('A2 · JANELA ' + $('axFrom').value + 'h–' + $('axTo').value + 'h', pct(a2.value), 'Ponto com partida na janela do dia de serviço')
      + axCard('A3 · EQUIDADE', a3.value === null ? 'N/C' : fmt(a3.value) + ' p.p.', `periferia ${pct(a3.group.A1)} × referência ${pct(a3.reference.A1)}`);
    $('axNature').innerHTML = `${natureBadge(a1.evidence_nature)} Não alocável: ${fmt(a1.not_allocable, 0)} hab. · cobertura avaliada ${fmt(a1.coverage_evaluated * 100)}% · ${esc(a1.limitations[0])}`;
    $('axSens').innerHTML = sens.map(s => `<tr><td>${s.threshold_m} m</td><td>${pct(s.value)}</td><td>${fmt(s.numerator, 0)}</td></tr>`).join('');
    const metric = (m, label, f) => axCard(label, m.status === 'NOT_CALCULABLE' ? 'N/C' : f(m), esc(m.status === 'NOT_CALCULABLE' ? m.reason : (m.percentile_method || m.method_id || '')));
    $('axMetrics').innerHTML = metric(metrics.O2, 'O2 · PONTUALIDADE', m => pct(m.value) + ` <small>(${m.numerator}/${m.denominator})</small>`)
      + metric(metrics.O3, 'O3 · INTERVALO P50/P90', m => fmt(m.p50, 2) + ' / ' + fmt(m.p90, 2) + ' min')
      + metric(metrics.O4, 'O4 · DURAÇÃO P50/P90', m => fmt(m.p50, 1) + ' / ' + fmt(m.p90, 1) + ' min')
      + metric(q3, 'Q3 · AUDITABILIDADE', m => pct(m.value))
      + metric(a4, 'A4 · PARADAS ACESSÍVEIS', m => pct(m.value))
      + metric(g1, 'G1 · AÇÕES NO PRAZO', m => pct(m.value));
    $('axO2Note').textContent = metrics.O2.tolerance_status ? 'O2: ' + metrics.O2.tolerance_status.replaceAll('_', ' ').toLowerCase() + '.' : '';
    $('axScenario').innerHTML = scen.allocation.map(a => `<tr><td>${esc(a.route)}</td><td>${a.headway_min ?? 'sem serviço'}</td><td>${a.vehicles}</td><td>${fmt(a.score, 0)}</td></tr>`).join('')
      + `<tr><td colspan="2"><b>Total</b></td><td><b>${scen.vehicles_used}</b></td><td><b>${fmt(scen.score, 0)}</b></td></tr>`;
    $('axFrontier').textContent = 'Fronteira de Pareto (frota → pontuação): ' + scen.pareto_frontier.map(p => `${p.fleet}→${fmt(p.score, 0)}`).join(' · ');
    axZones.clearLayers();
    const geo = await get('/api/v2/access/export?' + axParams({threshold_m: threshold}));
    L.geoJSON(geo, {style: f => ({color: '#fff', weight: .5, fillColor: ZONE_COLOR[f.properties.status], fillOpacity: .55}),
      onEachFeature: (f, layer) => layer.bindPopup(`<b>${esc(f.properties.code)}</b> (${esc(f.properties.group)})<br>${esc(f.properties.status)}<br>`
        + `A pé: ${f.properties.walk_m === null ? '—' : fmt(f.properties.walk_m, 0) + ' m'}<br>Linha reta ≤ limiar: ${f.properties.straight_line_within ? 'sim' : 'não'}<br>População (sintética): ${fmt(f.properties.population, 0)}`)
    }).addTo(axZones);
    const reached = geo.features.filter(f => f.properties.status === 'REACHED');
    if (!axMap._loaded || !axMap.getZoom()) axMap.fitBounds(L.geoJSON(geo).getBounds(), {padding: [20, 20]});
    requestAnimationFrame(() => axMap.invalidateSize());
    $('axExportGeo').href = '/api/v2/access/export?' + axParams({threshold_m: threshold});
    $('axExportCsv').href = '/api/v2/access/export?' + axParams({threshold_m: threshold, format: 'csv'});
    $('axStatus').textContent = `${reached.length} de ${geo.features.length} zonas alcançadas a pé em ${$('axDate').value}. Dados 100% sintéticos.`;
  } catch (error) {
    if (request === axRequest) $('axStatus').textContent = 'Falha no cálculo (' + error.message + ').';
  }
}

document.querySelector('[data-tab="analytics"]').addEventListener('click', () => {
  axLoaded ??= axInit().catch(error => {
    axLoaded = null;
    $('axStatus').textContent = 'Falha ao carregar (' + error.message + ').';
  });
  requestAnimationFrame(() => axMap?.invalidateSize());
});
for (const id of ['axDate', 'axThreshold', 'axFrom', 'axTo', 'axFleet', 'axEquity']) $(id).addEventListener('change', axRefresh);
