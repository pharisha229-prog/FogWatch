"""Plain rule-based route comparison and explanation. This is not AI."""


def _count(analysis, risk):
    return sum(len(g["samples"]) for g in analysis["segments"] if g["risk"] == risk)


def explain(analysis):
    """Short sentences built only from the analysed data."""
    out = []
    for risk, label in (("HIGH", "high risk (under 1,000 m)"), ("MEDIUM", "medium risk (1,000 to 5,000 m)")):
        for g in analysis["segments"]:
            if g["risk"] == risk:
                out.append(f"Forecast shows {label} from about km {g['start_km']:.0f} to {g['end_km']:.0f}.")
    seen = [(s["weather"]["visibility"], s["km"]) for g in analysis["segments"]
            for s in g["samples"] if s["weather"].get("visibility") is not None]
    if seen:
        low = min(seen)
        out.append(f"Lowest forecast visibility: {low[0]:,.0f} m near km {low[1]:.0f}.")
    total = sum(len(g["samples"]) for g in analysis["segments"])
    unknown = _count(analysis, "UNKNOWN")
    if unknown:
        out.append(f"No usable visibility forecast for {unknown} of {total} points; these are not assumed clear.")
    if not any(r in " ".join(out) for r in ("high risk", "medium risk")) and seen:
        out.append("No medium or high risk points were forecast at the sampled locations.")
    out.append(f"Data confidence is {analysis['confidence']}. Forecasts change; check again before travelling.")
    return out


def recommend(routes):
    """Recommend only when every route has enough comparable data."""
    if len(routes) < 2:
        return {"recommended": None, "text": "No alternative route was available to compare."}
    for r in routes:
        a = r["analysis"]
        if a["confidence"] not in ("MEDIUM", "HIGH") or a["coverage_percent"] < 90:
            return {"recommended": None,
                    "text": "Not enough forecast data on every route for a fair comparison."}
    score = [(_count(r["analysis"], "HIGH"), _count(r["analysis"], "MEDIUM")) for r in routes]
    ranked = sorted(range(len(routes)), key=lambda i: score[i])
    best, second = ranked[0], ranked[1]
    if score[best] == score[second]:
        return {"recommended": None,
                "text": "The routes show no difference in forecast visibility risk. Choose by time and distance."}
    return {"recommended": best,
            "text": f"Route {best + 1} has fewer forecast high and medium risk points "
                    f"({score[best][0]} high, {score[best][1]} medium) than the next best route "
                    f"({score[second][0]} high, {score[second][1]} medium). This compares sampled points only, "
                    "it is not a safety guarantee, and conditions can change."}
