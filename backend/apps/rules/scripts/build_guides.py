"""Kontent menejer yozgan bob tushuntirishlarini (uz, ru) yig'adi va kirillchasini o'giradi.

    python build_guides.py out1.json out2.json ... ../data/yhq_guides.json

Kirillga faqat matn qismlari o'giriladi — HTML teglar, atributlar (data-sign) va
&nbsp; kabi belgilar o'zgarmaydi.
"""
import json
import re
import sys

PAIRS = [("Yo'", "Йў"), ("yo'", "йў"), ("O'", "Ў"), ("o'", "ў"), ("G'", "Ғ"), ("g'", "ғ"), ("Sh", "Ш"), ("sh", "ш"),
         ("Ch", "Ч"), ("ch", "ч"), ("Ya", "Я"), ("ya", "я"), ("Yo", "Ё"), ("yo", "ё"), ("Yu", "Ю"), ("yu", "ю"),
         ("Ye", "Е"), ("ye", "е"), ("Ts", "Ц"), ("ts", "ц"),
         *zip("ABDEFGHIJKLMNOPQRSTUVXYZC", "АБДЕФГҲИЖКЛМНОПҚРСТУВХЙЗС"),
         *zip("abdefghijklmnopqrstuvxyzc", "абдефгҳижклмнопқрстувхйзс"), ("'", "ъ")]


def translit(s):
    out, i = "", 0
    s = s.replace("ʻ", "'").replace("‘", "'").replace("’", "'")
    while i < len(s):
        if s[i] in "Ee" and (i == 0 or not s[i - 1].isalpha()):
            out += "Э" if s[i] == "E" else "э"; i += 1; continue
        for lat, cyr in PAIRS:
            if s.startswith(lat, i):
                out += cyr; i += len(lat); break
        else:
            out += s[i]; i += 1
    return out


def translit_html(html):
    parts = re.split(r"(<[^>]+>|&[a-zA-Z#0-9]+;)", html)
    return "".join(p if (p.startswith("<") or p.startswith("&")) else translit(p) for p in parts)


if __name__ == "__main__":
    *inputs, out = sys.argv[1:]
    guides = {}
    for f in inputs:
        for num, g in json.load(open(f, encoding="utf-8")).items():
            guides[str(int(num))] = {"guide_uz": g["guide_uz"], "guide_ru": g["guide_ru"],
                                     "guide_cry": translit_html(g["guide_uz"])}
    json.dump({"note": "Kontent menejer tushuntirishlari (rasmiy YHQ matni asosida). cry — uz dan o'girilgan.",
               "chapters": guides}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(guides), "bob")
