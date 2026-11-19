'use strict';

const feedSelect = $('feedSelect');
const feedView = $('feedView');
const feedDate = $('feedDate');
const feedHour = $('feedHour');
const pageSize = 25;
const networkColumns = {
  departures: [['departure_time', 'Horário GTFS'], ['route', 'Linha'], ['stop_name', 'Parada'], ['trip_id', 'Viagem']],
  routes: [['route_short_name', 'Linha'], ['route_long_name', 'Nome'], ['route_id', 'ID'], ['trips_in_static_feed', 'Viagens no feed']],
  stops: [['stop_id', 'ID'], ['stop_name', 'Parada'], ['lat', 'Latitude'], ['lon', 'Longitude']]
};
const licenseLabels = {
  original_demo: 'Fixture original',
  confirmed_redistributable: 'Redistribuição informada como confirmada',
  internal_only: 'Uso interno',
  not_assessed: 'Licença por avaliar'
};
let feedsLoading;
let snapshotRequest = 0;
let queryRequest = 0;
let currentQuery;

function feedLabel(feed) {
  if (feed.snapshot_kind === 'demo_fixture' || feed.feed_id === 'DEMO_2026_FAKE') return 'Demonstração nativa';
  return feed.classification === 'synthetic' || feed.source_type === 'synthetic'
    ? 'ZIP sintético' : 'GTFS externo importado';
}

function textElement(tag, value) {
  const node = document.createElement(tag);
  node.textContent = value ?? '—';
  return node;
}

function renderFeed(report) {
  const metadata = [
    ['Tipo de fonte', feedLabel(report)],
    ['Origem', report.source_name],
    ['Importação (UTC)', new Date(report.imported_at).toLocaleString('pt-BR', {timeZone: 'UTC'})],
    ['Licença declarada', licenseLabels[report.license_status] ?? report.license_status],
    ['Calendário declarado', report.calendar_start ? report.calendar_start + ' a ' + report.calendar_end : 'N/D']
  ];
  if (report.sha256) metadata.push(['SHA-256', report.sha256]);
  if (report.ignored_files?.length) metadata.push(['Arquivos fora do escopo', report.ignored_files.join(', ')]);
  $('feedMeta').replaceChildren(...metadata.flatMap(([label, value]) => [
    textElement('dt', label), textElement('dd', value)
  ]));

  const fields = [
    ['routes', 'Rotas de ônibus'], ['stops', 'Paradas'], ['trips', 'Viagens cadastradas'],
    ['stop_times', 'Registros em paradas'], ['invalid_coordinates', 'Coordenadas inválidas'],
    ['trips_without_stop_times', 'Viagens sem registros'], ['unreferenced_stops', 'Paradas sem vínculo'],
    ['stop_times_without_departure', 'Registros sem horário de partida']
  ];
  $('feedQuality').replaceChildren(...fields.map(([key, label]) => {
    const card = document.createElement('div');
    card.append(textElement('b', fmt(report[key], 0)), textElement('small', label));
    return card;
  }));
  $('feedStatus').textContent = report.limitations.join(' ');
}

async function loadFeeds() {
  try {
    const feeds = await get('/api/feeds');
    feedSelect.replaceChildren(...feeds.map(feed => new Option(feedLabel(feed) + ' · ' + feed.source_name, feed.feed_id)));
    if (!feeds.length) {
      $('feedStatus').textContent = 'Nenhum feed disponível.';
      return;
    }
    const preferred = feeds.find(feed => feed.feed_id.startsWith('GTFS_')) ?? feeds[0];
    feedSelect.value = preferred.feed_id;
    await selectFeed();
  } catch (error) {
    feedsLoading = null;
    $('feedStatus').textContent = 'Falha ao listar feeds (' + error.message + '). Reabra a seção para tentar novamente.';
  }
}

async function selectFeed() {
  const request = ++snapshotRequest;
  ++queryRequest;
  const id = feedSelect.value;
  $('feedMeta').replaceChildren();
  $('feedQuality').replaceChildren();
  $('feedNetwork').hidden = true;
  $('feedStatus').textContent = 'Carregando o snapshot…';
  try {
    const report = await get('/api/network/' + encodeURIComponent(id) + '/quality');
    if (request !== snapshotRequest) return;
    renderFeed(report);
    feedDate.value = report.calendar_start ?? '';
    $('feedNetwork').hidden = false;
    submitNetworkQuery();
  } catch (error) {
    if (request === snapshotRequest) $('feedStatus').textContent = 'Falha ao carregar o snapshot (' + error.message + ').';
  }
}

function updateServiceFields() {
  const enabled = feedView.value === 'departures';
  $('feedDateField').hidden = $('feedHourField').hidden = !enabled;
  feedDate.disabled = feedHour.disabled = !enabled;
}

function submitNetworkQuery() {
  const view = feedView.value;
  if (!$('feedForm').reportValidity()) {
    ++queryRequest;
    $('feedTableHead').replaceChildren();
    $('feedTableBody').replaceChildren();
    $('feedPagination').hidden = true;
    $('feedResultStatus').textContent = 'Preencha o dia e a hora do serviço.';
    return;
  }
  currentQuery = {id: feedSelect.value, view, date: feedDate.value, hour: feedHour.value};
  renderNetworkPage(0);
}

async function renderNetworkPage(offset) {
  const request = ++queryRequest;
  const {id, view, date, hour} = currentQuery;
  const params = new URLSearchParams({limit: pageSize + 1, offset});
  if (view === 'departures') {
    params.set('service_date', date);
    params.set('hour', hour);
  }
  $('feedTableHead').replaceChildren();
  $('feedTableBody').replaceChildren();
  $('feedPagination').hidden = true;
  $('feedResultStatus').textContent = 'Consultando…';
  try {
    const {items} = await get('/api/network/' + encodeURIComponent(id) + '/' + view + '?' + params);
    if (request !== queryRequest) return;
    const columns = networkColumns[view];
    const heading = document.createElement('tr');
    heading.append(...columns.map(([, label]) => textElement('th', label)));
    $('feedTableHead').append(heading);

    const visible = items.slice(0, pageSize);
    for (const item of visible) {
      const row = document.createElement('tr');
      row.append(...columns.map(([key]) => textElement('td', item[key])));
      $('feedTableBody').append(row);
    }
    const period = view === 'departures' ? ' em ' + date + ' às ' + hour.padStart(2, '0') + 'h (dia GTFS)' : '';
    $('feedResultStatus').textContent = visible.length
      ? 'Registros ' + (offset + 1) + ' a ' + (offset + visible.length) + period + '.'
      : 'Nenhum registro programado encontrado' + period + '.';
    $('feedPagination').hidden = offset === 0 && items.length <= pageSize;
    $('feedPrev').disabled = offset === 0;
    $('feedNext').disabled = items.length <= pageSize;
    $('feedPrev').onclick = () => renderNetworkPage(offset - pageSize);
    $('feedNext').onclick = () => renderNetworkPage(offset + pageSize);
  } catch (error) {
    if (request === queryRequest) $('feedResultStatus').textContent = 'Falha na consulta (' + error.message + ').';
  }
}

document.querySelector('[data-tab="schedule"]').addEventListener('click', () => {
  feedsLoading ??= loadFeeds();
});
feedSelect.addEventListener('change', selectFeed);
feedView.addEventListener('change', () => {
  updateServiceFields();
  submitNetworkQuery();
});
$('feedForm').addEventListener('submit', event => {
  event.preventDefault();
  submitNetworkQuery();
});
