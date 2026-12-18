// Rule-based answers built only from the analysed route. This is not AI.
function answer(question, data, index) {
  if (!data) return "Check a route first, then ask me about it.";
  const a = data.routes[index].analysis, q = question.toLowerCase();
  const has = (...words) => words.some(w => q.includes(w));
  if (has("safe", "guarantee")) return "No route can be called completely safe. These are forecasts at sampled points, and conditions change. Check again before you travel.";
  if (has("compare", "alternative", "better", "which route")) return data.recommendation ? data.recommendation.text : "Tick 'Show alternative routes' and check again to compare.";
  if (has("missing", "unknown", "data", "confidence", "coverage"))
    return `Data confidence is ${a.confidence}, with ${a.coverage_percent}% of sampled points having a visibility forecast. Points without data are never treated as clear. Forecasts come from model grid points, not the road itself.`;
  if (has("why", "high", "medium", "risk", "fog", "visibility", "worst", "lowest"))
    return a.explanation.join(" ");
  if (has("how long", "distance", "time", "far"))
    return `${(a.distance_m / 1000).toFixed(1)} km, about ${Math.round(a.duration_s / 60)} minutes, as estimated by the routing provider.`;
  return "I can explain risk and visibility, missing data and confidence, route comparison, and distance and time for the route you checked.";
}
if (typeof document !== "undefined") {
  document.getElementById("ask").onclick = () => {
    const text = document.getElementById("a");
    text.textContent = answer(document.getElementById("q").value, last && last[0], last ? last[1] : 0);
  };
}
if (typeof module !== "undefined") module.exports = {answer};
