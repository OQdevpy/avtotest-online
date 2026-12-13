"""lex.uz (VMQ 172, 12.04.2022) dagi «Yo'l chiziqlari» qismini ilova uchun JSON'ga yig'adi.

    python build_markings.py <lex papkasi> ../data/markings.json

<lex papkasi> — README'dagi 1–2-qadamlar natijasi: lines_cry.json (lotin+kirill) va
lines_ru.json (lotin+rus). Qism sarlavhalar bo'yicha topiladi (qator raqami emas):
«1. Yotiq chiziqlar» … «2. Tik chiziqlar» … «Transport vositalaridan foydalanishni …».
"""
import json
import re
import sys

LEX, OUT = sys.argv[1], sys.argv[2]
cry = json.load(open(f"{LEX}/lines_cry.json", encoding="utf-8"))
ru = json.load(open(f"{LEX}/lines_ru.json", encoding="utf-8"))

DASH = r"\s*[—–-]\s*"
CODE = r"\d+(?:\.\d+)+"
ITEM = re.compile(rf"^({CODE})(?:{DASH}({CODE}))?\s*(?:[—–-]\s*)?(?:\(([^()]*)\))?{DASH}(.+)$")
GROUP = re.compile(r"^([12])\.\s+(\S.{2,60})$")


def clean(s: str) -> str:
    return s.replace("ʻ", "'").replace("ʼ", "'").replace("«", '"').replace("»", '"').strip()


def section(lines, start_pat, end_pat, after=0):
    start = next(i for i, l in enumerate(lines) if i >= after and re.match(start_pat, l))
    end = next(i for i, l in enumerate(lines) if i > start and re.match(end_pat, l))
    return lines[start:end]


def expand(a: str, b: str | None) -> list[str]:
    """1.16.1 — 1.16.3 -> [1.16.1, 1.16.2, 1.16.3]"""
    if not b:
        return [a]
    pa, pb = a.split("."), b.split(".")
    if pa[:-1] != pb[:-1]:
        return [a, b]
    return [".".join(pa[:-1] + [str(n)]) for n in range(int(pa[-1]), int(pb[-1]) + 1)]


def short_name(desc: str) -> str:
    first = re.split(r"[;.](?:\s|$)", desc, maxsplit=1)[0].strip()
    first = first[:1].upper() + first[1:]
    return first if len(first) <= 90 else first[:88].rsplit(" ", 1)[0] + "…"


def parse(lines):
    groups = []
    for line in lines:
        line = clean(line)
        g = GROUP.match(line)
        if g and not ITEM.match(line):
            groups.append({"num": int(g.group(1)), "name": g.group(2), "intro": [], "notes": [], "items": []})
            continue
        m = ITEM.match(line)
        if m:
            codes = expand(m.group(1), m.group(2))
            paren, desc = (m.group(3) or "").strip(), m.group(4).strip()
            for code in codes:
                groups[-1]["items"].append({"code": code, "name": paren[:1].upper() + paren[1:] if paren else short_name(desc), "description": desc})
        elif groups[-1]["items"]:
            groups[-1]["notes"].append(line)
        else:
            groups[-1]["intro"].append(line)
    return groups


UZ = parse(section(cry, r"^1\. Yo.?tiq chiziqlar$", r"^Transport vositalaridan foydalanishni", after=900))
CRY = parse(section(cry, r"^1\. Ётиқ чизиқлар$", r"^Транспорт воситаларидан фойдаланишни"))
RU = parse(section(ru, r"^1\. Горизонтальная разметка$", r"^Условия, при которых запрещается"))
assert [g["num"] for g in UZ] == [g["num"] for g in CRY] == [g["num"] for g in RU] == [1, 2]

groups, markings = [], {}
for gi, g in enumerate(UZ):
    row = {"num": g["num"], "order": gi + 1}
    for lang, src in (("uz", UZ), ("cry", CRY), ("ru", RU)):
        gg = src[gi]
        row[f"name_{lang}"] = gg["name"]
        intro = "\n".join(gg["intro"])
        if gg["notes"]:
            intro += "\n\n" + "\n".join(gg["notes"])
        row[f"intro_{lang}"] = intro.strip()
        for it in gg["items"]:
            rec = markings.setdefault(it["code"], {"code": it["code"], "group": g["num"]})
            rec[f"name_{lang}"] = it["name"]
            rec[f"description_{lang}"] = it["description"]
    groups.append(row)


def ck(code):
    return tuple(int(x) for x in code.split("."))


# Faqat rus tarjimasida bor (o'zbekcha asl matnda yo'q) — chiqarilmaydi, aks holda
# o'zbek foydalanuvchiga ruscha matn ko'rinardi. Kerak bo'lsa admin'dan qo'shiladi.
skipped = sorted((c for c, r in markings.items() if "name_uz" not in r), key=ck)
out = sorted((r for r in markings.values() if "name_uz" in r), key=lambda r: ck(r["code"]))
for i, r in enumerate(out):
    r["order"] = i + 1
json.dump({"source": "https://lex.uz/docs/-5953883 (VMQ 172, 12.04.2022), Yo'l chiziqlari",
           "groups": groups, "markings": out}, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
missing = {lang: [r["code"] for r in out if f"name_{lang}" not in r] for lang in ("ru", "cry")}
print("chiziqlar:", len(out), "guruh:", len(groups), "tarjimasi yo'q:", missing, "faqat ruschada (tashlandi):", skipped)
