const CODES = "AE AF AL AM AO AR AT AU AZ BA BD BE BF BG BH BI BJ BN BO BR BS BT BW BY BZ CA CD CF CG CH CI CL CM CN CO CR CU CV CY CZ DE DJ DK DM DO DZ EC EE EG ER ES ET FI FJ FM FR GA GB GD GE GH GM GN GQ GR GT GW GY HN HR HT HU ID IE IL IN IQ IR IS IT JM JO JP KE KG KH KI KM KN KP KR KW KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MG MH MK ML MM MN MR MT MU MV MW MX MY MZ NA NE NG NI NL NO NP NR NZ OM PA PE PG PH PK PL PS PT PW PY QA RO RS RU RW SA SB SC SD SE SG SI SK SL SM SN SO SR SS ST SV SY SZ TD TG TH TJ TL TM TN TO TR TT TV TW TZ UA UG US UY UZ VA VC VE VN VU WS YE ZA ZM ZW".split(" ");

function fillCountries() {
  const box = document.getElementById("country"), chosen = box.value;
  const names = new Intl.DisplayNames([lang, "en"], {type: "region"});
  box.replaceChildren(new Option(t("anyCountry"), ""), ...CODES.map(c => [names.of(c), c])
    .sort((a, b) => a[0].localeCompare(b[0], lang)).map(([n, c]) => new Option(n, c)));
  box.value = chosen;
}

function card(title, ...content) {
  const box = document.createElement("div"), h = document.createElement("h3");
  box.className = "card"; h.textContent = title; box.append(h, ...content);
  return box;
}

function pie(parts) { // parts: [percent, color]
  const p = document.createElement("div"); let at = 0;
  p.className = "pie";
  p.style.background = `conic-gradient(${parts.map(([v, c]) => `${c} ${at}% ${at += v}%`).join(",")})`;
  return p;
}

function bars(samples, read) {
  const values = samples.map(s => read(s.weather)), box = document.createElement("div");
  const max = Math.max(1, ...values.filter(Number.isFinite).map(Math.abs));
  box.className = "bars";
  values.forEach((v, i) => {
    const col = document.createElement("div"), bar = document.createElement("i");
    bar.style.height = `${Number.isFinite(v) ? Math.abs(v) / max * 7 : 0}rem`;
    col.title = `km ${samples[i].km.toFixed(0)}`;
    col.append(Number.isFinite(v) ? Math.round(v) : "?", bar, samples[i].km.toFixed(0));
    box.append(col);
  });
  return box;
}

function drawCharts(a) {
  const samples = a.segments.flatMap(g => g.samples);
  const humid = samples.map(s => s.weather.relative_humidity_2m).filter(Number.isFinite);
  const average = humid.length ? Math.round(humid.reduce((x, y) => x + y) / humid.length) : null;
  const colors = {LOW: "#1d7a3a", MEDIUM: "#d99a00", HIGH: "#b3261e", UNKNOWN: "#8a939d"};
  const share = Object.entries(colors).map(([r, c]) =>
    [samples.filter(s => s.risk === r).length / samples.length * 100, c, r]);
  const legend = document.createElement("p");
  legend.textContent = share.filter(x => x[0]).map(([v, , r]) => `${t(r)}: ${Math.round(v)}%`).join(", ");
  const percent = document.createElement("p");
  percent.textContent = average === null ? t("unavailable") : `${average}%`;
  document.getElementById("charts").replaceChildren(
    card(t("riskShare"), pie(share), legend),
    card(t("avgHumidity"), ...(average === null ? [] : [pie([[average, "#2f6fb0"], [100 - average, "#dbe4ee"]])]), percent),
    card(t("chartHum"), bars(samples, w => w.relative_humidity_2m)),
    card(t("chartTemp"), bars(samples, w => w.temperature_2m)),
    card(t("chartVis"), bars(samples, w => Number.isFinite(w.visibility) ? w.visibility / 1000 : null)));
}
