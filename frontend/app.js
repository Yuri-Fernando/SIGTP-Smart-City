'use strict';

const $ = id => document.getElementById(id);
async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('HTTP ' + response.status);
  return response.json();
}
const fmt = (n, digits = 1) => Number(n).toLocaleString('pt-BR', {
  minimumFractionDigits: digits, maximumFractionDigits: digits
});
const esc = value => String(value).replace(/[&<>"]/g, character => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'
}[character]));

const tabs = {
  overview: ['VISÃO GERAL', 'Inteligência para mobilidade urbana', 'Evidências públicas de São Paulo e um laboratório de modelagem operacional.'],
  mapview: ['ANÁLISE ESPACIAL', 'Laboratório geoespacial', 'Explore cobertura por centróide com rede inteiramente inventada.'],
  schedule: ['PROGRAMAÇÃO', 'Consulta GTFS', 'Consulte a procedência, o calendário e a oferta planejada por feed.'],
  operations: ['OPERAÇÃO', 'Viagens datadas e distâncias no itinerário', 'C07, C09, C11 e C27: programado × observado por data de serviço, com natureza da evidência.'],
  analytics: ['ACESSO E CENÁRIOS', 'Acesso pela rede caminhável e simulação', 'A1/A2/A3, métricas operacionais, governança e cenário de frota sobre dados sintéticos.'],
  quality: ['QUALIDADE', 'Qualidade e integridade dos dados', 'Regras de consistência e prontidão do laboratório sintético.'],
  trace: ['RASTREABILIDADE', 'Processos e informação', 'Do problema público às perguntas respondíveis por dados.']
};

let map, zonesLayer, scenarioLayer, demoNetwork;
let radius = 500;
let scenarioEnabled = false;
let scenarioPoint;
let coverageRequest = 0;
let scenarioRequest = 0;

const navButtons = document.querySelectorAll('.nav');
for (const button of navButtons) {
  button.addEventListener('click', () => {
    const tab = button.dataset.tab;
    for (const item of navButtons) {
      item.classList.toggle('active', item === button);
      if (item === button) item.setAttribute('aria-current', 'page');
      else item.removeAttribute('aria-current');
    }
    document.querySelectorAll('.tab').forEach(section => section.classList.toggle('active', section.id === tab));
    [$('crumb').textContent, $('pageTitle').textContent, $('pageDesc').textContent] = tabs[tab];
    if (tab === 'mapview') {
      ensureMap();
      updateCoverage();
      requestAnimationFrame(() => map?.invalidateSize());
    }
  });
}

async function overview() {
  const data = await get('/api/observed');
  const chosen = [
    ['M0_DAY_300', '2025-11', 'COBERTURA DIURNA', '%', 'Proximidade até 300 m · linha reta'],
    ['M0_JOBS_60', '2025-11', 'ACESSO A EMPREGOS', '%', 'Empregos a até 60 minutos'],
    ['M0_INTERVAL_BCPM', '2025', 'INTERVALO MÉDIO', 'time', 'BC / pico da manhã'],
    ['M0_OCCUPANCY_BCPM', '2025-11', 'OCUPAÇÃO MÉDIA', 'pass/m²', 'Passageiros em pé por m²']
  ];
  $('realKpis').innerHTML = chosen.map(([code, period, label, unit, help]) => {
    const indicator = data.find(row => row.code === code && row.period === period);
    let value = 'N/D';
    if (indicator) {
      value = unit === 'time'
        ? Math.floor(indicator.value / 60) + 'm' + String(indicator.value % 60).padStart(2, '0') + 's'
        : fmt(indicator.value, unit === 'pass/m²' ? 2 : 1) + (unit === '%' ? '%' : '');
    }
    return `<div class="kpi"><div class="top">${label}</div><strong>${value}</strong><div class="metric-caption">${help}<br><b>SPTrans ${period.slice(0, 4)}</b></div></div>`;
  }).join('');
  const history = data.filter(row => row.code === 'M0_DAY_300').sort((a, b) => a.period.localeCompare(b.period));
  $('history').innerHTML = history.map(row => `<div class="trenditem"><span>${fmt(row.value)}%</span><div class="bar" style="height:${Math.min(100, Math.max(0, row.value))}%"></div><small>${esc(row.period.slice(0, 4))}</small></div>`).join('');
}

function ensureMap() {
  if (map) return;
  map = L.map('map').setView([-23.5495, -46.6365], 14);
  zonesLayer = L.layerGroup().addTo(map);
  scenarioLayer = L.layerGroup().addTo(map);
  map.on('click', event => {
    if (!scenarioEnabled) return;
    scenarioPoint = event.latlng.wrap();
    scenarioLayer.clearLayers();
    L.circleMarker(scenarioPoint, {radius: 10, color: '#a64c00', fillColor: '#ffa63d', fillOpacity: .85})
      .addTo(scenarioLayer).bindTooltip('Parada hipotética').openTooltip();
    setScenarioMode(false);
    updateScenario();
  });
}

async function renderDemoNetwork() {
  const [stops, routes] = await Promise.all([get('/api/demo/stops'), get('/api/demo/routes')]);
  const geometry = await Promise.all(routes.map(route => get('/api/demo/route/' + encodeURIComponent(route.route_id) + '/stops')));
  const colors = ['#387a9d', '#a98648', '#a7698e', '#57a589'];
  geometry.forEach((points, index) => {
    L.polyline(points.map(point => [point.lat, point.lon]), {
      color: colors[index % colors.length], weight: 3, opacity: .7, dashArray: '8,4'
    }).addTo(map).bindTooltip('Linha fictícia ' + esc(routes[index].route_short_name));
  });
  for (const stop of stops) {
    L.circleMarker([stop.lat, stop.lon], {radius: 6, color: '#244b6d', fillOpacity: 1})
      .addTo(map).bindPopup('<b>' + esc(stop.stop_name) + '</b><br>Ponto inventado');
  }
  if (stops.length) map.fitBounds(stops.map(stop => [stop.lat, stop.lon]), {padding: [35, 35], maxZoom: 15});
  $('routes').innerHTML = routes.map(route => `<div class="routechip"><b>${esc(route.route_short_name)}</b><span>${route.scheduled_trips} viagens demo</span></div>`).join('');
}

async function updateCoverage() {
  const request = ++coverageRequest;
  const selectedRadius = radius;
  $('proxyMetric').textContent = '…';
  $('radiusLabel').textContent = fmt(selectedRadius, 0);
  demoNetwork ??= renderDemoNetwork().catch(error => {
    demoNetwork = null;
    $('routes').textContent = 'Falha ao carregar a rede. Reabra a seção para tentar novamente.';
    console.error(error);
  });
  try {
    const out = await get('/api/demo/coverage?radius_m=' + selectedRadius);
    if (request !== coverageRequest) return;
    $('proxyMetric').textContent = out.percentage === null ? 'N/D' : fmt(out.percentage) + '%';
    $('proxyBar').firstElementChild.style.width = (out.percentage ?? 0) + '%';
    zonesLayer.clearLayers();
    for (const zone of out.zones) {
      L.circleMarker([zone.representative_lat, zone.representative_lon], {
        radius: 7, fillOpacity: .85, color: zone.covered_proxy ? '#097b6c' : '#aa552a'
      }).addTo(zonesLayer).bindPopup(
        '<b>' + esc(zone.zone_name) + '</b><br>População inventada: ' + fmt(zone.population, 0)
        + '<br>Distância: ' + (zone.nearest_stop_m === null ? 'N/D' : fmt(zone.nearest_stop_m) + ' m')
      );
    }
  } catch {
    if (request !== coverageRequest) return;
    $('proxyMetric').textContent = 'Falha na consulta';
    $('proxyBar').firstElementChild.style.width = '0%';
    zonesLayer.clearLayers();
  }
}

async function updateScenario() {
  const request = ++scenarioRequest;
  const {lat, lng} = scenarioPoint;
  $('scenarioResult').textContent = 'Calculando…';
  try {
    const response = await fetch('/api/demo/scenario/add-stop', {
      method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({lat, lon: lng, radius_m: radius})
    });
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const result = await response.json();
    if (request !== scenarioRequest) return;
    const metric = value => value === null ? 'N/D' : fmt(value) + '%';
    const delta = result.delta_percentage_points;
    const difference = delta === null ? 'N/D' : (delta > 0 ? '+' : '') + fmt(delta) + ' p.p.';
    $('scenarioResult').innerHTML = `Antes: <b>${metric(result.before)}</b><br>Depois: <b>${metric(result.after)}</b><br>Diferença: <b>${difference}</b>`;
  } catch (error) {
    if (request === scenarioRequest) $('scenarioResult').textContent = 'Falha na simulação (' + error.message + ').';
  }
}

function setScenarioMode(enabled) {
  scenarioEnabled = enabled;
  $('scenarioMode').classList.toggle('on', enabled);
  $('scenarioMode').setAttribute('aria-pressed', String(enabled));
  $('scenarioMode').textContent = enabled ? 'Clique no mapa…' : 'Simular novo ponto';
}

$('radius').addEventListener('change', event => {
  radius = Number(event.target.value);
  if (map) updateCoverage();
  if (scenarioPoint) updateScenario();
});
$('scenarioMode').addEventListener('click', () => setScenarioMode(!scenarioEnabled));
$('resetScenario').addEventListener('click', () => {
  ++scenarioRequest;
  scenarioPoint = null;
  scenarioLayer?.clearLayers();
  $('scenarioResult').textContent = '';
  setScenarioMode(false);
});

async function quality() {
  const data = await get('/api/demo/quality');
  const fields = [
    ['routes', 'Rotas fictícias'], ['stops', 'Pontos fictícios'], ['trips', 'Viagens programadas'],
    ['stop_times', 'Passagens agendadas'], ['invalid_coordinates', 'Coordenadas inválidas'],
    ['trips_without_stop_times', 'Viagens sem pontos']
  ];
  $('qualityKpis').innerHTML = fields.map(([key, label]) => `<div><b>${data[key]}</b><small>${label}</small></div>`).join('');
  $('limits').innerHTML = data.limitations.map(value => '<li>' + esc(value) + '</li>').join('');
}

async function trace() {
  const [questions, processes] = await Promise.all([get('/api/questions'), get('/api/processes')]);
  $('questions').innerHTML = questions.map(row => `<tr><td>${esc(row.id)}</td><td>${esc(row.question)}<br><small>${esc(row.entities)}</small></td><td>${esc(row.processes)}</td><td>${esc(row.requirements_or_limitations)}</td></tr>`).join('');
  $('processes').innerHTML = processes.map(row => `<span><b>${esc(row.id)}</b>${esc(row.name)}</span>`).join('');
}

Promise.allSettled([overview(), quality(), trace()]).then(results => {
  if (results[0].status === 'rejected') $('realKpis').textContent = 'Falha ao carregar os indicadores publicados.';
  if (results[1].status === 'rejected') $('qualityKpis').textContent = 'Falha ao consultar a qualidade da demonstração.';
  if (results[2].status === 'rejected') $('processes').textContent = 'Falha ao carregar perguntas e processos.';
});
