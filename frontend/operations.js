'use strict';
/* Painel operacional v0.2 — C07 (distância no itinerário), C09 (viagem datada), C11/C27 (execução).
   Todos os textos vêm da API via textContent/esc; nenhuma requisição externa. */

const NATURE_LABEL = {
  REAL_PUBLICADO: 'Real publicado', REAL_OBSERVADO: 'Real observado', PLANEJADO: 'Planejado (GTFS)',
  SINTETICO: 'Sintético', PROXY_DERIVADO: 'Proxy derivado'
};
const STATE_LABEL = {
  COMPLETED: 'Concluída', PARTIAL: 'Parcial', CANCELLED_CONFIRMED: 'Cancelada (confirmada)',
  INDETERMINATE: 'Indeterminada', NO_EVIDENCE: 'Sem evidência'
};
const QUALITY_LABEL = {
  measured_on_shape: 'medida no shape', ambiguous_projection: 'projeção ambígua (NULL)',
  off_shape: 'fora do shape (NULL)', no_shape: 'sem shape (NULL)'
};
let opsMap, opsLayer, opsLoaded;
let opsRequest = 0;

const badge = (value, kind) => `<span class="badge ${kind || ''} b-${esc(String(value).toLowerCase())}">${esc(value)}</span>`;
const natureBadge = value => value ? badge(NATURE_LABEL[value] || value, 'nature n-' + value.toLowerCase()) : '<span class="badge">—</span>';
const stateBadge = value => badge(STATE_LABEL[value] || value, 'state s-' + String(value).toLowerCase());
const meters = value => value === null || value === undefined ? 'NULL' : fmt(value, 0) + ' m';
const clock = iso => iso ? iso.slice(11, 16) : '—';

async function opsInit() {
  const feeds = await get('/api/feeds');
  const select = $('opsFeed');
  select.replaceChildren(...feeds.map(f => new Option(f.feed_id + ' · ' + f.source_name, f.feed_id)));
  select.value = feeds.some(f => f.feed_id === 'DEMO_V02_SINTETICO') ? 'DEMO_V02_SINTETICO' : feeds[0]?.feed_id;
  const sources = await get('/api/v2/sources');
  $('opsSources').innerHTML = sources.map(s => `<li>${natureBadge(s.evidence_nature)} <b>${esc(s.source_id)}</b> — ${esc(s.title)}</li>`).join('');
  await opsFeedChanged();
}

async function opsFeedChanged() {
  const feed = $('opsFeed').value;
  const its = await get('/api/v2/feeds/' + encodeURIComponent(feed) + '/itineraries?limit=500');
  const routes = [...new Map(its.items.map(i => [i.route_id, i.route_short_name])).entries()];
  $('opsRoute').replaceChildren(new Option('Todas', ''), ...routes.map(([id, name]) => new Option(name, id)));
  $('opsItinerary').replaceChildren(...its.items.map(i => new Option(i.route_short_name + ' · ' + i.variant_label, i.itinerary_version_id)));
  $('opsFeedNature').innerHTML = natureBadge(its.evidence_nature);
  if (its.items.length) await opsItinerary();
  else $('opsStops').innerHTML = '<tr><td colspan="7">Feed sem itinerário derivado.</td></tr>';
  await opsRefresh();
}

async function opsRefresh() {
  const request = ++opsRequest;
  const feed = encodeURIComponent($('opsFeed').value);
  const params = new URLSearchParams({service_date: $('opsDate').value, limit: 500});
  if ($('opsRoute').value) params.set('route_id', $('opsRoute').value);
  if ($('opsDirection').value !== '') params.set('direction_id', $('opsDirection').value);
  $('opsStatus').textContent = 'Consultando…';
  try {
    const opsParams = new URLSearchParams({service_date: $('opsDate').value});
    if ($('opsRoute').value) opsParams.set('route_id', $('opsRoute').value);
    const [data, ops] = await Promise.all([
      get('/api/v2/feeds/' + feed + '/instances?' + params),
      get('/api/v2/feeds/' + feed + '/operations?' + opsParams)
    ]);
    if (request !== opsRequest) return;
    renderKpis(ops);
    renderInstances(data);
    renderTimeline(data.items, data.service_date);
    $('opsStatus').textContent = data.items.length
      ? `${data.items.length} viagens programadas em ${data.service_date} (fuso ${data.timezone}). ${data.note}`
      : `Nenhuma viagem datada em ${data.service_date}. ${data.materialized_instances_for_date ? '' : 'Instâncias não materializadas para esta data.'}`;
  } catch (error) {
    if (request === opsRequest) $('opsStatus').textContent = 'Falha na consulta (' + error.message + ').';
  }
}

function kpi(indicator, label) {
  const value = indicator.status === 'NOT_CALCULABLE' ? 'N/C' : fmt(indicator.value) + '%';
  const detail = indicator.status === 'NOT_CALCULABLE'
    ? esc(indicator.reason)
    : `${indicator.numerator} / ${indicator.denominator} · ${esc(indicator.method_id)}`;
  return `<div class="kpi"><div class="top">${label}</div><strong>${value}</strong><div class="metric-caption">${detail}</div></div>`;
}

function renderKpis(ops) {
  const counts = Object.entries(ops.counts).map(([state, n]) => `<span>${stateBadge(state)} ${n}</span>`).join(' ');
  $('opsKpis').innerHTML = kpi(ops.O1, 'O1 · CUMPRIMENTO COMPROVADO') + kpi(ops.Q2, 'Q2 · COBERTURA DE OBSERVAÇÃO')
    + `<div class="kpi wide"><div class="top">ESTADOS DAS VIAGENS DATADAS</div><div class="counts">${counts}</div>`
    + `<div class="metric-caption">Programação: ${natureBadge(ops.O1.schedule_nature)} · Execução: ${(ops.O1.execution_natures.length ? ops.O1.execution_natures : [null]).map(natureBadge).join(' ')}`
    + `<br>Eventos legados não conciliados: ${ops.legacy_unreconciled_events}</div></div>`;
  $('opsLimits').innerHTML = ops.limitations.map(l => '<li>' + esc(l) + '</li>').join('');
}

function renderInstances(data) {
  $('opsInstances').innerHTML = data.items.map(i => `<tr data-id="${i.instance_id}" tabindex="0">
    <td><b>${esc(i.route_short_name)}</b><br><small>${esc(i.trip_id)}</small></td>
    <td>${esc(i.service_date)}</td>
    <td>${esc(i.start_service_time ?? '—')} → ${esc(i.end_service_time ?? '—')}</td>
    <td>${clock(i.scheduled_start_local)} → ${clock(i.scheduled_end_local)}${i.crosses_midnight ? ' <span class="badge warn">dia civil ' + esc(i.end_civil_date) + '</span>' : ''}</td>
    <td>${stateBadge(i.execution_state)}${i.revision ? ' <small>rev. ' + i.revision + '</small>' : ''}</td>
    <td>${natureBadge(i.schedule_nature)} ${i.execution_nature ? natureBadge(i.execution_nature) : ''}</td>
    <td>${i.passages}</td></tr>`).join('') || '<tr><td colspan="7">Sem viagens para o filtro.</td></tr>';
  for (const row of $('opsInstances').querySelectorAll('tr[data-id]')) {
    const open = () => opsDetail(row.dataset.id);
    row.addEventListener('click', open);
    row.addEventListener('keydown', event => { if (event.key === 'Enter') open(); });
  }
}

function renderTimeline(items, serviceDate) {
  const from = 5 * 3600, to = 27 * 3600, span = to - from;
  const pct = s => Math.max(0, Math.min(100, (s - from) / span * 100));
  const ticks = [];
  for (let h = 6; h <= 26; h += 2) ticks.push(`<span class="tick${h === 24 ? ' midnight' : ''}" style="left:${pct(h * 3600)}%">${String(h).padStart(2, '0')}h</span>`);
  $('opsTimeline').innerHTML = `<div class="tl-axis">${ticks.join('')}<span class="tl-midnight" style="left:${pct(24 * 3600)}%" title="Meia-noite: horários ≥ 24:00 pertencem ao dia de serviço ${esc(serviceDate)}"></span></div>`
    + items.filter(i => i.start_service_s !== null).map(i => `<div class="tl-row"><span class="tl-label">${esc(i.trip_id)}</span>
      <div class="tl-track"><span class="tl-bar s-${String(i.execution_state).toLowerCase()}" style="left:${pct(i.start_service_s)}%;width:${Math.max(0.8, pct(i.end_service_s) - pct(i.start_service_s))}%" title="${esc(i.start_service_time)}–${esc(i.end_service_time)} · ${esc(STATE_LABEL[i.execution_state])}"></span></div></div>`).join('');
}

async function opsDetail(id) {
  const info = await get('/api/v2/instances/' + encodeURIComponent(id));
  $('opsDetailTitle').textContent = `${info.route_short_name} · ${info.trip_id} · dia de serviço ${info.service_date}`;
  $('opsDetailBody').innerHTML = info.stops.map(s => `<tr><td>${s.sequence}</td><td>${esc(s.stop_id)}</td>
    <td>${esc(s.departure_service_time ?? s.arrival_service_time ?? '—')} <small>${esc(s.time_kind)}</small></td>
    <td>${s.departure ? clock(s.departure.local) + (s.departure.after_midnight_of_service_date ? ' (+1 dia)' : '') : '—'}</td>
    <td>${s.observed ? esc(new Date(s.observed.arrival_utc || s.observed.departure_utc).toLocaleTimeString('pt-BR', {timeZone: info.timezone, hour: '2-digit', minute: '2-digit'})) + ' <small>' + esc(s.observed.method) + '</small>' : '<span class="badge">sem passagem</span>'}</td>
    <td>${meters(s.cumulative_distance_m)}</td></tr>`).join('');
  $('opsRevisions').innerHTML = info.revisions.length
    ? info.revisions.map(r => `<li>rev. ${r.revision} ${stateBadge(r.state)} ${r.is_current ? '<b>vigente</b>' : '(histórico)'} · ${natureBadge(r.evidence_nature)} · ${esc(r.evidence || r.reason || 'sem evidência')}</li>`).join('')
    : `<li>${stateBadge('NO_EVIDENCE')} Nenhum registro de execução. Isto não é cancelamento.</li>`;
  $('opsDetail').hidden = false;
}

function ensureOpsMap() {
  if (opsMap) return;
  opsMap = L.map('opsMap');
  opsLayer = L.layerGroup().addTo(opsMap);
}

async function opsItinerary() {
  ensureOpsMap();
  const it = await get('/api/v2/itineraries/' + encodeURIComponent($('opsItinerary').value));
  opsLayer.clearLayers();
  const points = it.stops.map(s => [s.lat, s.lon]);
  if (it.shape.length) L.polyline(it.shape, {color: '#387a9d', weight: 4, opacity: .8}).addTo(opsLayer).bindTooltip('Geometria do itinerário (shape)');
  else L.polyline(points, {color: '#aa552a', weight: 2, dashArray: '4,6'}).addTo(opsLayer).bindTooltip('Sem shape: ligação visual, não geometria');
  for (const s of it.stops) {
    L.marker([s.lat, s.lon], {icon: L.divIcon({className: 'seqicon', html: String(s.sequence), iconSize: [22, 22]})})
      .addTo(opsLayer).bindPopup(`<b>#${s.sequence} ${esc(s.stop_name)}</b>${s.repeated_stop ? ' (ponto repetido)' : ''}<br>Trecho: ${meters(s.segment_distance_m)}<br>Acumulada: ${meters(s.cumulative_distance_m)}<br>Método: ${esc(s.distance_method)}<br>Qualidade: ${esc(QUALITY_LABEL[s.distance_quality] || s.distance_quality)}`);
  }
  const bounds = it.shape.length ? it.shape : points;
  if (bounds.length) opsMap.fitBounds(bounds, {padding: [30, 30], maxZoom: 16});
  requestAnimationFrame(() => opsMap.invalidateSize());
  $('opsItMeta').innerHTML = `${natureBadge(it.evidence_nature)} Extensão: <b>${meters(it.length_m)}</b> · método ${esc(it.length_method)} · unidade do produtor: ${esc(it.distance_unit_check)}<br><small>${esc(it.distance_semantics)}</small>`;
  $('opsStops').innerHTML = it.stops.map(s => `<tr><td>${s.sequence}</td><td>${esc(s.stop_id)}${s.repeated_stop ? ' <span class="badge warn">repetido</span>' : ''}</td>
    <td>${meters(s.segment_distance_m)}</td><td>${meters(s.cumulative_distance_m)}</td>
    <td>${esc(QUALITY_LABEL[s.distance_quality] || s.distance_quality)}</td>
    <td>${s.approx_straight_line_m === null ? '—' : fmt(s.approx_straight_line_m, 0) + ' m <small>(aprox.)</small>'}</td>
    <td><small>emb.: ${esc(s.pickup_label)} · desemb.: ${esc(s.drop_off_label)}</small></td></tr>`).join('');
}

document.querySelector('[data-tab="operations"]').addEventListener('click', () => {
  opsLoaded ??= opsInit().catch(error => {
    opsLoaded = null;
    $('opsStatus').textContent = 'Falha ao carregar o painel (' + error.message + ').';
  });
  requestAnimationFrame(() => opsMap?.invalidateSize());
});
$('opsFeed').addEventListener('change', opsFeedChanged);
$('opsItinerary').addEventListener('change', opsItinerary);
for (const id of ['opsDate', 'opsRoute', 'opsDirection']) $(id).addEventListener('change', opsRefresh);
