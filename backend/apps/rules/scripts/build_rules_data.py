"""lex.uz (VMQ 172, 12.04.2022) dan ajratilgan matnni ilova uchun JSON'ga yig'adi."""
import json, re, sys
sys.path.insert(0, sys.argv[1])
from signs_parse import parse as parse_signs
from yhq_parse import parse as parse_yhq
LEX = sys.argv[2]; OUT = sys.argv[3]
cry = json.load(open(f"{LEX}/lines_cry.json")); ru = json.load(open(f"{LEX}/lines_ru.json"))
END = re.compile(r"[.:;!?»”)]$")
def join(parts):
    """lex.uz havolalarni alohida qatorga ajratadi — bo'lak gaplarni qayta ulaymiz."""
    out = ""
    for p in [x.strip() for x in parts if x and x.strip()]:
        if not out: out = p
        elif not END.search(out) or re.match(r"^[a-zа-яўқғҳё0-9(,.;:»”-]", p):
            out += ("" if p[:1] in ",.;:)»”" else " ") + p
        else: out += "\n" + p
    out = out.replace("ʻ", "'").replace("ʼ", "'")
    # Tahrir izohlari: "(... qarori tahririda — Qonunchilik ma'lumotlari milliy bazasi, ...)"
    out = re.sub(r"\s*\([^()]*(?:Qonunchilik ma'lumotlari|Национальн|Қонунчилик маълумотлари|qarori|qaroriga|постановлени|қарори)[^()]*\)", "", out)
    return re.sub(r"[ \t]{2,}", " ", out).strip()
def clean(s): return s.replace("ʻ", "'").replace("ʼ", "'").strip()
def ck(code): return tuple(int(x) for x in code.split("."))

S = {"uz": parse_signs(cry[1217:1645]), "cry": parse_signs(cry[3156:3584]), "ru": parse_signs(ru[2922:3260])}
groups, signs = [], {}
for gi, g in enumerate(S["uz"]):
    row = {"num": g["num"], "order": gi + 1}
    for lang in ("uz", "ru", "cry"):
        gg = S[lang][gi]; assert gg["num"] == g["num"]
        row[f"name_{lang}"] = clean(gg["name"]); row[f"intro_{lang}"] = join(gg["intro"])
    groups.append(row)
for lang in ("uz", "ru", "cry"):
    for g in S[lang]:
        for s in g["signs"]:
            for code in s["codes"]:
                # Guruh — kodning birinchi raqami (lex.uz ilova oxirida ba'zi belgilar takrorlanadi)
                rec = signs.setdefault(code, {"code": code, "group": int(code.split(".")[0])})
                if f"name_{lang}" in rec:  # takror kod (masalan 5.48) — izohni qo'shamiz
                    rec[f"description_{lang}"] = join([rec[f"description_{lang}"], *s["desc"]]); continue
                rec[f"name_{lang}"] = clean(s["name"]); rec[f"description_{lang}"] = join(s["desc"])
# 3.35 lex.uz da qo'shtirnoqsiz va ichki qo'shtirnoqlar bilan yozilgan — qo'lda to'g'rilaymiz
FIX = {"3.35": {
    "name_uz": "Ekologik zonada \"o'rta\" va \"zararli\" toifadagi avtotransport harakatlanishi taqiqlangan",
    "description_uz": "Ekologik zona hududida \"o'rta\" va \"zararli\" ekologik toifalarga ega avtotransport vositalari harakatlanishi taqiqlangan.\n3.35 belgisi ekologik zona hududiga kirishdan 150 — 300 metr oldin o'rnatiladi.",
    "name_cry": "Экологик зонада \"ўрта\" ва \"зарарли\" тоифадаги автотранспорт ҳаракатланиши тақиқланган",
    "description_cry": "Экологик зона ҳудудида \"ўрта\" ва \"зарарли\" экологик тоифаларга эга автотранспорт воситалари ҳаракатланиши тақиқланган.\n3.35 белгиси экологик зона ҳудудига киришдан 150 — 300 метр олдин ўрнатилади.",
}}
for code, vals in FIX.items():
    signs[code].update(vals); signs[code]["group"] = int(code.split(".")[0])
out_signs = sorted(signs.values(), key=lambda r: ck(r["code"]))
for i, r in enumerate(out_signs): r["order"] = i + 1
json.dump({"source": "https://lex.uz/docs/-5953883 (VMQ 172, 12.04.2022), 1-ilova", "groups": groups, "signs": out_signs},
          open(f"{OUT}/signs.json", "w"), ensure_ascii=False, indent=1)
missing_ru = [r["code"] for r in out_signs if "name_ru" not in r]
print("signs:", len(out_signs), "groups:", len(groups), "ru yo'q:", missing_ru)

Y = {"uz": parse_yhq(cry[78:1215]), "cry": parse_yhq(cry[2017:3154]), "ru": parse_yhq(ru[2019:2917])}
chapters = []
for ci, c in enumerate(Y["uz"]):
    ch = {"num": c["num"], "order": ci + 1, "items": []}
    by = {lang: {it["num"]: it for it in Y[lang][ci]["items"]} for lang in Y}
    for lang in Y:
        assert Y[lang][ci]["num"] == c["num"]; ch[f"title_{lang}"] = clean(Y[lang][ci]["title"])
    for ii, it in enumerate(c["items"]):
        row = {"num": it["num"], "order": ii + 1}
        for lang in Y:
            src = by[lang].get(it["num"])
            row[f"text_{lang}"] = join(src["text"].split("\n")) if src else ""
        ch["items"].append(row)
    chapters.append(ch)
json.dump({"source": "https://lex.uz/docs/-5953883 (VMQ 172, 12.04.2022), 1-ilova", "chapters": chapters},
          open(f"{OUT}/yhq.json", "w"), ensure_ascii=False, indent=1)
print("bob:", len(chapters), "band:", sum(len(c["items"]) for c in chapters))
