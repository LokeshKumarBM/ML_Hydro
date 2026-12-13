'use strict';
const $ = id => document.getElementById(id);
const fields = ['hydrogenConcentration', 'temperature', 'pressure'];
let latest = null;
let showExample = true;
let updateInProgress = false;
const mode = () => 'live';
const text = (id, value) => { $(id).textContent = value; };
const formatTime = value => value ? new Date(value).toLocaleString() : 'Never';
const api = async (url, options = {}) => {
  const headers = {'Content-Type': 'application/json'};
  const response = await fetch(url, {...options, headers});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Request failed (${response.status})`);
  return data;
};
function setMessage(message) { text('message', message); }
function drawChart(id, history, field) {
  const canvas = $(id), width = canvas.clientWidth || 300, height = 110;
  const ratio = window.devicePixelRatio || 1;
  canvas.width = width * ratio; canvas.height = height * ratio;
  const ctx = canvas.getContext('2d'); ctx.scale(ratio, ratio);
  ctx.strokeStyle = '#e3edef'; ctx.beginPath();
  for (let i = 0; i < 3; i++) { const y = 10 + i * 40; ctx.moveTo(5, y); ctx.lineTo(width - 5, y); }
  ctx.stroke();
  const values = history.map(row => row[field]);
  if (!values.length) return;
  const min = Math.min(...values), max = Math.max(...values), span = max - min || 1;
  ctx.strokeStyle = '#188087'; ctx.lineWidth = 2; ctx.beginPath();
  values.forEach((value, index) => {
    const x = 8 + (width - 16) * index / Math.max(values.length - 1, 1);
    const y = 90 - 75 * (value - min) / span;
    if (index === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  if (values.length === 1) ctx.lineTo(9, 90);
  ctx.stroke(); ctx.fillStyle = '#728993'; ctx.font = '10px sans-serif';
  ctx.fillText(`${min.toFixed(1)} – ${max.toFixed(1)} (session range)`, 8, 106);
}
function render(s) {
  if (s.mode !== mode()) return;
  latest = s;
  if (showExample) {
    const sample = {hydrogenConcentration: 0.2, temperature: 30, pressure: 250, valveStatus: 'OPEN', alarmStatus: false, shutdownStatus: false};
    const levels = Object.fromEntries(fields.map(key => [key, sample[key] > s.limits[key][1] ? 'Critical' : sample[key] > s.limits[key][0] ? 'Warning' : 'Normal']));
    const condition = Object.values(levels).includes('Critical') ? 'Critical' : Object.values(levels).includes('Warning') ? 'Warning' : 'Normal';
    s = {...s, offline: false, data: sample, last_received: null, condition, levels, history: [{time: null, ...sample}], events: [{time: null, message: 'Example readings displayed'}]};
  }
  const live = s.mode === 'live', data = s.data;
  text('connection', showExample ? 'Example readings - not live' : (s.offline ? 'ESP32 offline / stale' : 'ESP32 telemetry online'));
  $('connection').className = 'pill ' + (s.offline ? 'bad' : 'ok');
  text('last', showExample ? 'Example' : formatTime(s.last_received));
  text('visual-note', showExample ? 'Example values, not ESP32 telemetry' : (s.offline ? 'Awaiting current ESP32 telemetry' : 'ESP32-reported telemetry'));
  text('source-note', showExample ? 'Example' : 'ESP32 reported');
  const state = !data ? 'Unknown' : s.condition;
  text('condition', (s.offline ? 'Last condition: ' : 'Condition: ') + state);
  $('condition').className = 'condition ' + state.toLowerCase();
  $('cylinder').className = 'cylinder ' + state.toLowerCase();
  for (const [id, key] of [['hydrogen','hydrogenConcentration'],['temperature','temperature'],['pressure','pressure']]) text(id, data ? Number(data[key]).toFixed(1) : '—');
  text('alarm', data ? ((live && s.offline ? 'Last: ' : '') + (data.alarmStatus ? 'Active' : 'Inactive')) : 'Unknown');
  for (const [id, key] of [['gas-indicator',fields[0]], ['temp-indicator',fields[1]], ['pressure-indicator',fields[2]]]) $(id).className = (s.levels[key] || '').toLowerCase();
  const knownValve = data && !(live && s.offline);
  const valve = knownValve ? data.valveStatus : 'UNKNOWN';
  text('valve-badge', 'Valve ' + valve.toLowerCase());
  $('valve-badge').className = 'pill ' + (valve === 'OPEN' ? 'ok' : valve === 'CLOSED' ? 'bad' : 'warn');
  $('valve-light').className = 'light ' + valve.toLowerCase();
  text('valve-state', valve + (live && s.offline && data ? ' (last reported ' + data.valveStatus + ')' : ''));
  text('shutdown-state', data && !(live && s.offline) ? (data.shutdownStatus ? 'Active' : 'Inactive') : 'Unknown');
  const list = $('events'); list.replaceChildren();
  if (!s.events.length) { const li = document.createElement('li'); li.textContent = 'No events yet.'; list.append(li); }
  s.events.forEach(event => { const li = document.createElement('li'), time = document.createElement('time'); time.textContent = formatTime(event.time); li.append(time, document.createTextNode(event.message)); list.append(li); });
  text('limits', `Hydrogen: warning > ${s.limits.hydrogenConcentration[0]}%, critical > ${s.limits.hydrogenConcentration[1]}%; temperature: > ${s.limits.temperature[0]} / > ${s.limits.temperature[1]} °C; pressure: > ${s.limits.pressure[0]} / > ${s.limits.pressure[1]} bar.`);
  drawChart('gas-chart', s.history, fields[0]); drawChart('temp-chart', s.history, fields[1]); drawChart('pressure-chart', s.history, fields[2]);
  const candidates = $('candidates'); candidates.replaceChildren();
  s.model.candidates.forEach(row => { const tr = document.createElement('tr'); [row.material_name, row.cost_per_kg, row.density, row.performance].forEach(value => { const td = document.createElement('td'); td.textContent = value; tr.append(td); }); candidates.append(tr); });
  const m = s.model; text('evaluation', `Held-out accuracy: ${(m.accuracy * 100).toFixed(2)}% (${m.train_size} train / ${m.test_size} test). Confusion matrix, rows actual and columns predicted (${m.labels.join(', ')}): ${m.confusion_matrix.map(row => '[' + row.join(', ') + ']').join(' ')}. Feature importance: ${Object.entries(m.feature_importance).map(([key, val]) => key.replaceAll('_',' ') + ' ' + val.toFixed(3)).join('; ')}. Labels follow predefined synthetic rules, not material certification.`);
}
async function refresh() {
  if (updateInProgress) return;
  updateInProgress = true;
  try { render(await api('/api/status?mode=' + mode())); }
  catch (error) { setMessage('Dashboard cannot reach the server: ' + error.message); }
  finally { updateInProgress = false; }
}
async function post(url, body) {
  try { setMessage(''); const result = await api(url, {method:'POST', body:JSON.stringify(body)}); if (result.mode) render(result); return result; }
  catch (error) { setMessage(error.message); return null; }
}
$('example-toggle').addEventListener('click', () => {
  showExample = !showExample;
  text('example-toggle', showExample ? 'Show live monitoring' : 'Show example readings');
  if (latest) render(latest);
});
$('predict-form').addEventListener('submit', async event => {
  event.preventDefault(); const values = {};
  for (const [key, value] of new FormData(event.target)) values[key] = Number(value);
  const result = await post('/api/predict', values);
  if (result) text('prediction', 'Educational suitability: ' + result.prediction);
});
// Show the prediction for the pre-filled example when the page opens.
$('predict-form').requestSubmit();
refresh(); setInterval(refresh, 2000);
