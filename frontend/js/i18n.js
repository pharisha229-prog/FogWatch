let lang = "en", words = {}, english = {};
const t = (key, vars = {}) => (words[key] ?? english[key] ?? key).replace(/\{(\w+)\}/g, (m, n) => vars[n] ?? m);
const load = async code => (await fetch(`locales/${code}.json`)).json();

async function setLanguage(code) {
  english = Object.keys(english).length ? english : await load("en");
  try { words = code === "en" ? english : await load(code); lang = code; }
  catch { words = english; lang = "en"; }
  document.documentElement.lang = lang;
  document.documentElement.dir = ["ar", "he", "fa", "ur"].includes(lang) ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach(e => e.textContent = t(e.dataset.i18n));
  document.getElementById("lang").value = lang;
  fillCountries();
  document.getElementById("draft").hidden = lang === "en";
  const original = document.getElementById("english");
  original.textContent = english.disclaimer; original.hidden = lang === "en";
  document.getElementById("status").textContent = "";
  if (typeof last !== "undefined" && last && !document.getElementById("results").hidden) render(...last);
}

document.getElementById("lang").replaceChildren(
  ...Object.entries(LANGUAGES).map(([code, name]) => new Option(name, code)));
document.getElementById("lang").onchange = e => {
  try { localStorage.setItem("fogwatch-lang", e.target.value); } catch {}
  setLanguage(e.target.value);
};
let saved;
try { saved = localStorage.getItem("fogwatch-lang"); } catch {}
const preferred = saved || navigator.language.slice(0, 2);
addEventListener("DOMContentLoaded", () =>
  setLanguage(preferred in LANGUAGES ? preferred : "en"));
