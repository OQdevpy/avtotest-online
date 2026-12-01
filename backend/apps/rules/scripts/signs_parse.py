import json, re, sys
CODE = r"\d+\.\d+(?:\.\d+)?"
PREFIX = re.compile(rf"^((?:{CODE})\.?(?:\s*(?:,|—|–|-)\s*(?:{CODE})\.?)*)\s*(.*)$")
QUOTE_OPEN = "“«\""
QUOTE_CLOSE = "”»\""
GROUP = re.compile(r"^([1-8])\.\s+(\S.{2,80})$")
AMEND_START = re.compile(r"^\((\d|пункт|Пункт|\d+\.\d)")
def expand(codes_str):
    parts = re.split(r"\s*,\s*", codes_str.strip().rstrip("."))
    out = []
    for p in parts:
        m = re.match(rf"^({CODE})\.?\s*(?:—|–|-)\s*({CODE})\.?$", p)
        if m:
            a, b = m.group(1), m.group(2)
            pa, pb = a.split("."), b.split(".")
            if pa[:-1] == pb[:-1]:
                out += [".".join(pa[:-1] + [str(i)]) for i in range(int(pa[-1]), int(pb[-1]) + 1)]
            else:
                out += [a, b]
        else:
            out.append(p.rstrip("."))
    return [c for c in out if re.fullmatch(CODE, c)]
def parse(lines):
    groups, cur_g, cur_s, skip = [], None, None, False
    for l in lines:
        if skip:
            if l.endswith(")") or l.endswith(");"): skip = False
            continue
        if AMEND_START.match(l) and ("band" in l or "Vazirlar" in l or "редакции" in l or "Вазирлар" in l or "банд" in l):
            skip = not (l.endswith(")") or l.endswith(");")); continue
        if l in ("Oldingi", "tahrirga qarang.", "Олдинги", "таҳрирга қаранг.", "Предыдущая", "редакция", "См. предыдущую", "редакцию."): continue
        g = GROUP.match(l)
        if g and not re.match(rf"^{CODE}", l) and len(l) < 90 and not any(q in l for q in QUOTE_OPEN):
            cur_g = {"num": int(g.group(1)), "name": g.group(2).rstrip("."), "intro": [], "signs": []}
            groups.append(cur_g); cur_s = None; continue
        m = PREFIX.match(l)
        if cur_g is not None and m and m.group(1):
            codes, rest = m.group(1), m.group(2)
            is_head = False
            if rest[:1] in QUOTE_OPEN:
                is_head = True
            elif re.match(r"^[A-ZА-ЯЎҚҒҲЁ]", rest) and len(rest) < 70 and "." not in rest.rstrip("."):
                is_head = True
            if is_head and not rest.startswith(("—", "–")):
                name, desc = rest, ""
                if rest[:1] in QUOTE_OPEN:
                    close = min([i for i in (rest.find(c, 1) for c in QUOTE_CLOSE) if i > 0] or [len(rest)])
                    name, desc = rest[1:close], rest[close + 1:].lstrip(".").strip()
                name = name.strip().rstrip(".")
                cur_s = {"codes": expand(codes), "name": name, "desc": [desc] if desc else []}
                cur_g["signs"].append(cur_s); continue
        if cur_s is not None: cur_s["desc"].append(l)
        elif cur_g is not None: cur_g["intro"].append(l)
    return groups
if __name__ == "__main__":
    L = json.load(open(sys.argv[1])); a, b = int(sys.argv[2]), int(sys.argv[3])
    gs = parse(L[a:b])
    json.dump(gs, open(sys.argv[4], "w"), ensure_ascii=False, indent=1)
    for g in gs: print(g["num"], g["name"], "signs:", len(g["signs"]), "codes:", sum(len(s["codes"]) for s in g["signs"]))
