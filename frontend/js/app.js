const $ = id => document.getElementById(id);
const RISK = {
  LOW: {color: "#1d7a3a", icon: "✓"},
  MEDIUM: {color: "#9a6b00", icon: "!", dash: "12 6"},
  HIGH: {color: "#b3261e", icon: "⚠", dash: "4 6"},
  UNKNOWN: {color: "#66707a", icon: "?", dash: "1 8"}
};
const map = window.L && L.map("map").setView([20, 0], 2);
if (map) L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png",
  {maxZoom: 19, attribution: "© OpenStreetMap contributors"}).addTo(map);
else $("map").dataset.i18n = "mapFail";
const layer = map && L.layerGroup().addTo(map);

// Text only (never innerHTML), so provider strings cannot inject markup.
function el(tag, text) { const e = document.createElement(tag); e.textContent = text; return e; }
const label = r => `${RISK[r].icon} ${t(r)}`;
let last;
const latlng = c => [c[1], c[0]];
const show = (v, unit) => v === null || v === undefined ? t("unavailable") : `${v} ${unit}`;

function details(s) {
  const w = s.weather;
  return t("details", {v: show(w.visibility, "m"), t: show(w.temperature_2m, "°C"),
    h: show(w.relative_humidity_2m, "%"), w: show(w.wind_speed_10m, "km/h"), p: show(w.precipitation, "mm"),
    time: new Date(s.forecast_for).toLocaleString(lang)}) + " " +
    (s.grid_km === null ? t("noGrid") : t("grid", {km: s.grid_km.toFixed(1)}));
}

// Route vertices between two distances along the line, with interpolated ends.
function slice(line, from, to) {
  const out = []; let done = 0;
  for (let i = 1; i < line.length; i++) {
    const a = latlng(line[i - 1]), b = latlng(line[i]);
    const len = L.latLng(a).distanceTo(b) / 1000;
    if (len && done + len >= from && done <= to) {
      const at = km => { const f = Math.min(1, Math.max(0, (km - done) / len));
        return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]; };
      out.push(at(from), at(to));
    }
    done += len;
  }
  return out;
}

function render(data, index) {
  const route = data.routes[index], a = route.analysis;
  $("results").hidden = false;
  $("heading").textContent = `${data.origin.label} to ${data.destination.label}`;
  last = [data, index];
  $("summary").textContent = t("summary", {km: (a.distance_m / 1000).toFixed(1), min: Math.round(a.duration_s / 60),
    c: a.confidence, cov: a.coverage_percent, time: new Date(a.retrieved_at).toLocaleString(lang)}) + " " +
    Object.entries(a.counts).map(([r, n]) => `${label(r)}: ${n}`).join(", ") + ". " + data.notices.join(" ");
  $("segments").replaceChildren(); $("strip").replaceChildren(); layer?.clearLayers();
  drawCharts(a);
  showAlerts(a);
  const advice = $("advice");
  advice.replaceChildren(el("h3", "Rule-based summary (not AI, English only)"),
    ...a.explanation.map(line => el("p", line)),
    ...(data.recommendation ? [el("p", data.recommendation.text)] : []));
  const total = a.segments.at(-1).end_km || 1;
  a.segments.forEach((g, i) => {
    const style = RISK[g.risk], prev = a.segments[i - 1], next = a.segments[i + 1];
    // Boundaries sit midway between samples of differing risk.
    const from = prev ? (prev.end_km + g.start_km) / 2 : 0;
    const to = next ? (g.end_km + next.start_km) / 2 : total;
    const item = el("li", ""); item.style.borderColor = style.color;
    item.append(el("strong", t("segment", {risk: label(g.risk), a: from.toFixed(0), b: to.toFixed(0)})));
    const more = el("details", ""); more.append(el("summary", t("more")));
    item.append(more);
    g.samples.forEach(s => more.append(el("div", `km ${s.km.toFixed(0)}: ${t("why_" + g.risk)} ${details(s)}`)));
    $("segments").append(item);
    const bar = el("span", ""); bar.style.cssText = `flex:${to - from};background:${style.color}`;
    $("strip").append(bar);
    if (!map) return;
    L.polyline(slice(route.geometry, from, to), {color: style.color, weight: 7, dashArray: style.dash})
      .bindTooltip(label(g.risk)).addTo(layer);
    g.samples.forEach(s => L.circleMarker([s.lat, s.lon], {radius: 5, color: style.color})
      .bindPopup(el("div", `${label(g.risk)}. ${details(s)}`)).addTo(layer));
  });
  if (map) {
    const line = route.geometry.map(latlng);
    L.marker(line[0]).bindTooltip(t("start")).addTo(layer);
    L.marker(line.at(-1)).bindTooltip(t("destination")).addTo(layer);
    map.fitBounds(L.latLngBounds(line));
  }
  $("choices").replaceChildren(...(data.routes.length > 1 ? data.routes.map((_, i) => {
    const b = el("button", t("route", {n: i + 1})); b.type = "button";
    b.setAttribute("aria-pressed", i === index); b.onclick = () => render(data, i); return b;
  }) : []));
}

$("search").addEventListener("submit", async event => {
  event.preventDefault();
  const button = event.target.querySelector("button");
  button.disabled = true; $("results").hidden = true; layer?.clearLayers();
  $("status").textContent = t("finding");
  try {
    const when = $("departure").value;
    const response = await fetch(`${window.FOGWATCH_API}/routes/analyze`, {
      method: "POST", headers: {"Content-Type": "application/json"},
      signal: AbortSignal.timeout(30000),
      body: JSON.stringify({origin: $("origin").value, destination: $("destination").value,
        mode: $("mode").value, country: $("country").value, alternatives: $("alternatives").checked,
        ...(when && {departure: new Date(when).toISOString()})})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "The request failed.");
    render(data, 0);
    afterAnalysis(data);
    $("status").textContent = t("checkNames");
  } catch (error) {
    $("status").textContent = ["TypeError", "TimeoutError"].includes(error.name)
      ? t("netError") : error.message;
  } finally { button.disabled = false; }
});
