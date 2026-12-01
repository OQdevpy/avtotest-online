import json, re, sys
CH = re.compile(r"^(\d+)-(?:bob|боб)\.\s*(.+)$|^Глава\s+(\d+)\.\s*(.+)$")
IT = re.compile(r"^(\d+)\.\s+(\S.*)$")
AMEND = re.compile(r"^\((\d+(?:\.\d+)?-band|\d+(?:\.\d+)?-банд|пункт|абзац|\d+-bob|\d+-боб|глава)", re.I)
SKIP = {"Oldingi", "tahrirga qarang.", "Олдинги", "таҳрирга қаранг.", "См. предыдущую", "редакцию.", "Предыдущая редакция"}
def parse(lines):
    chs, ch, it, skip = [], None, None, False
    for l in lines:
        if skip:
            if l.rstrip().endswith(")"): skip = False
            continue
        if AMEND.match(l):
            skip = not l.rstrip().endswith(")"); continue
        if l in SKIP: continue
        m = CH.match(l)
        if m:
            num = int(m.group(1) or m.group(3)); title = (m.group(2) or m.group(4)).strip()
            ch = {"num": num, "title": title, "items": []}; chs.append(ch); it = None; continue
        if ch is None: continue
        m = IT.match(l)
        if m and (it is None or int(m.group(1)) > int(it["num"])):
            it = {"num": m.group(1), "text": m.group(2)}; ch["items"].append(it); continue
        if it is None:
            it = {"num": "", "text": l}; ch["items"].append(it)
        else:
            it["text"] += "\n" + l
    return chs
if __name__ == "__main__":
    L = json.load(open(sys.argv[1])); a, b = int(sys.argv[2]), int(sys.argv[3])
    chs = parse(L[a:b]); json.dump(chs, open(sys.argv[4], "w"), ensure_ascii=False, indent=1)
    print(len(chs), "bob;", sum(len(c["items"]) for c in chs), "band; oxirgi band:", chs[-1]["items"][-1]["num"])
    for c in chs[:3] + chs[-2:]: print(" ", c["num"], c["title"][:60], len(c["items"]))
