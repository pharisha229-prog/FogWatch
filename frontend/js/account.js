// Account, saved routes, history and alerts. English only for now.
let token = null, current = null;
try { token = sessionStorage.getItem("fw-token"); } catch {}
const say = text => { $("acc-msg").textContent = text; };

async function call(method, path, body) {
  const res = await fetch(window.FOGWATCH_API + path, {method, signal: AbortSignal.timeout(15000),
    headers: {"Content-Type": "application/json", ...(token && {Authorization: `Bearer ${token}`})},
    body: body && JSON.stringify(body)});
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed.");
  return data;
}

function routeBody(data) {
  return {originLabel: data.origin.label, originCoords: data.origin.coords,
    destinationLabel: data.destination.label, destinationCoords: data.destination.coords,
    travelMode: $("mode").value};
}

function listItem(text, buttonText, action) {
  const li = el("li", text + " "), b = el("button", buttonText);
  b.type = "button"; b.onclick = action; li.append(b);
  return li;
}

async function refresh() {
  $("signed-out").hidden = !!token; $("signed-in").hidden = !token;
  if (!token) return;
  try {
    const [saved, history] = await Promise.all([call("GET", "/routes/saved"), call("GET", "/routes/history")]);
    $("saved").replaceChildren(...saved.items.map(r => listItem(
      `${r.origin.label} to ${r.destination.label} (${r.travelMode})`, "Delete", async () => {
        await call("DELETE", `/routes/${encodeURIComponent(r.routeId)}`); refresh(); })));
    saved.items.forEach((r, i) => {
      const load = el("button", "Use"); load.type = "button";
      load.onclick = () => { $("origin").value = r.origin.label; $("destination").value = r.destination.label; $("mode").value = r.travelMode; };
      $("saved").children[i].append(" ", load);
    });
    $("history").replaceChildren(...history.items.map(h => el("li",
      `${new Date(h.searchedAt).toLocaleString()}: ${h.origin.label} to ${h.destination.label}. ` +
      `Forecast segments: ${h.riskSummary.HIGH || 0} high, ${h.riskSummary.MEDIUM || 0} medium, ${h.riskSummary.UNKNOWN || 0} unknown.`)));
  } catch (e) { token = null; say(e.message); refresh(); }
}

async function sign(path) {
  try {
    const body = {email: $("email").value, password: $("password").value};
    if (path === "register") { await call("POST", "/auth/register", body); say("Registered. Now log in."); return; }
    token = (await call("POST", "/auth/login", body)).token;
    try { sessionStorage.setItem("fw-token", token); } catch {}
    $("password").value = ""; say(""); refresh();
  } catch (e) { say(e.name === "TypeError" ? "Cannot reach the server." : e.message); }
}
$("register").onclick = () => sign("register");
$("login").onclick = () => sign("login");
$("logout").onclick = () => { token = null; try { sessionStorage.removeItem("fw-token"); } catch {} refresh(); };
$("save").onclick = async () => {
  if (!current) return say("Check a route first.");
  try { await call("POST", "/routes/save", routeBody(current)); say("Route saved."); refresh(); } catch (e) { say(e.message); }
};

async function afterAnalysis(data) {
  current = data;
  if (!token) return;
  try { await call("POST", "/routes/history", {...routeBody(data), riskSummary: data.routes[0].analysis.counts}); refresh(); }
  catch (e) { say(e.message); }
}

function showAlerts(a) {
  const alerts = [];
  for (const g of a.segments) {
    if (g.risk !== "HIGH" && g.risk !== "MEDIUM") continue;
    const worst = g.samples.reduce((x, y) => (y.weather.visibility ?? 1e9) < (x.weather.visibility ?? 1e9) ? y : x);
    alerts.push(`${g.risk} risk, about km ${g.start_km.toFixed(0)} to ${g.end_km.toFixed(0)}. Lowest forecast visibility ${worst.weather.visibility} m near km ${worst.km.toFixed(0)}, forecast for ${new Date(worst.forecast_for).toLocaleString()}. Source: Open-Meteo forecast.`);
  }
  if (a.coverage_percent < 90) alerts.push(`Missing data: forecast visibility is unavailable for ${100 - a.coverage_percent}% of sampled points. They are not assumed clear.`);
  if (!alerts.length) alerts.push("No medium or high risk was forecast at the sampled points.");
  $("alerts").replaceChildren(el("h3", "Alerts (shown in this page only, no notifications are sent)"),
    ...alerts.map(x => el("p", x)), el("p", "Take care: forecasts can be wrong and conditions change."));
}
refresh();
