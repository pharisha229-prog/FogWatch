"""Draft ~50 languages with Amazon Translate. Needs AWS credentials and boto3; may incur charges.
Run from the project folder: python tools/translate_locales.py"""
import json, re
from pathlib import Path
import boto3

WANTED = ("fr es de pt it nl ru uk pl sv no da fi el tr ro hu cs sk bg sr hr sl bn te kn ml mr gu pa ur "
          "ja zh zh-TW id ms th vi fa he sw am ha so af az kk uz").split()
root = Path("frontend")
english = json.loads((root / "locales/en.json").read_text(encoding="utf-8"))
client = boto3.client("translate")
supported = {l["LanguageCode"]: l["LanguageName"] for l in client.list_languages(MaxResults=500)["Languages"]}
names = json.loads((root / "js/languages.js").read_text(encoding="utf-8").split("=", 1)[1].strip(" ;\n"))
holes = lambda s: sorted(re.findall(r"{\w+}", s))

for code in WANTED:
    if code not in supported or code in names:
        continue
    words = {}
    for key, text in english.items():
        out = client.translate_text(Text=text, SourceLanguageCode="en", TargetLanguageCode=code)["TranslatedText"]
        words[key] = out if holes(out) == holes(text) else text
    (root / f"locales/{code}.json").write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
    names[code] = supported[code]
    (root / "js/languages.js").write_text("const LANGUAGES = " + json.dumps(names, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("done", code)
