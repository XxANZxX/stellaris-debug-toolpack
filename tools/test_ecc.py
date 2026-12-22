#!/usr/bin/env python3
"""Checks of the Ethics and Civics Classic patch: python3 -B tools/test_ecc.py <game common> <mod common> [<picture list>]"""
from pathlib import Path
import collections, json, re, sys
T = Path(__file__).resolve().parent; R = T.parent; M = R / "dtp_toolpack"; P = R / "dtp_toolpack_ecc"; sys.path.insert(0, str(T))
import fxdesc; E = fxdesc.E
rd = lambda p: Path(p).read_text(encoding="utf-8-sig"); bad = []
def ok(c, *a):
    if not c: bad.append(" ".join(map(str, a)))
for p in P.rglob("*"):
    if p.suffix in (".txt", ".gui", ".gfx"):
        t = re.sub(r'"[^"\n]*"', '""', re.sub(r"(?m)#.*$", "", rd(p))); d = 0
        for c in t:
            d += {"{": 1, "}": -1}.get(c, 0); ok(d >= 0, "brace", p)
            if d < 0: break
        ok(d == 0, "braces", p, d)
def defs(d, roots=(M, P)): return {m[1]: m[0] for r in roots for p in sorted((r / "common" / d).glob("*.txt")) for m in re.finditer(r"(?ms)^(\w+) = \{\n.*?^\}", rd(p))}
TR, EF, BT = defs("scripted_triggers"), defs("scripted_effects"), defs("button_effects"); PB = defs("button_effects", (P,)); PT = defs("scripted_triggers", (P,))
for n in ("scripted_triggers", "scripted_effects", "button_effects"): ok(not set(defs(n, (M,))) & set(defs(n, (P,))), "redefined", n)
ev = rd(P / "events/dtp_ecc.txt"); known = set(TR) | set(EF)
for src in [*PB.values(), *PT.values(), *defs("scripted_effects", (P,)).values(), ev]:
    for k in re.findall(r"\b((?:dtp_|d[xyzw])\w+) = (?:yes|\{ [A-Z] = )", src): ok(k in known, "unknown", k)
# texts
def texts(root, l): return {k: v for p in (root / "localisation" / l).rglob("*.yml") for k, v in re.findall(r'(?m)^ ([\w.\-]+):\d* "(.*)"$', rd(p))}
langs = sorted(p.name for p in (M / "localisation").iterdir()); PL = {l: texts(P, l) for l in langs}; ML = {l: texts(M, l) for l in langs}
for l in langs:
    ok(set(PL[l]) == set(PL["russian"]), "keys differ", l)
    for p in (P / "localisation" / l).rglob("*.yml"):
        ok(p.read_bytes()[:3] == b"\xef\xbb\xbf", "bom", p); ok(len(rd(p).split("\n")) - 2 == len(re.findall(r'(?m)^ [\w.\-]+:\d* ".*"$', rd(p))), "line", p)
    for k, v in PL[l].items(): ok(v.count("$") % 2 == 0 and not re.search(r"\bNone\b|dtp_ecc_", v), "text", l, k)
# windows
g = rd(P / "interface/dtp_editor_windows.gui"); mg = rd(M / "interface/dtp_editor_windows.gui")
WINS = (1, 2, 4, 5, 6, 7, 11, 12, 13, 14, 17)
def rest(t):
    for n in WINS: t = t.replace(win(t, n), "")
    return t
def win(t, n):
    i = t.index('name = "dtp_ed_win_%d"\n' % n); a = t.rfind("containerWindowType", 0, i); k = t.index("{", a); d = 0
    while True:
        d += {"{": 1, "}": -1}.get(t[k], 0); k += 1
        if d == 0: return t[a:k]
EL = re.compile(r'effectbuttonType=\{name="(\w+)" position=\{x=(\d+) y=(\d+)\} size=\{x=(\d+) y=(\d+)\} quadTextureSprite="(\w+)"([^\n]*?) effect="(\w+)"([^\n]*)\}')
SP = {n for r in (M, P) for p in (r / "interface").glob("*.gfx") for n in re.findall(r'name = "(GFX_\w+)"', rd(p))}
ok(rest(g) == rest(mg), "the other windows differ"); ok("\\n" not in g and "\\n" not in mg, "a literal line break")
act = lambda b: re.search(r"which = dtp_act\s+value = (\d+)", b)
one = lambda t: re.sub(r"\s+", " ", t)
def place(eff):
    """(section, tab, page) an element is shown on; None: on several"""
    t = re.search(r"potential = \{(.*?)\} allow = ", one(BT[eff]))[1]; out = {}; todo = [t]
    while todo:
        t = re.sub(r"NOT = \{ \w+ = yes \}", "", todo.pop())
        if "OR = {" in t: return None
        t = re.sub(r"NOT = \{.*", "", t)
        out.update((a, int(b)) for a, b in re.findall(r"which = dtp_ed(tab|cat|pg) value = (\d+)", t)); todo += [one(TR[k]).split("{", 1)[1] for k in re.findall(r"(\w+) = yes", t) if k in TR and ("dtp_ed" in TR[k])]
    return out.get("tab"), out.get("cat"), out.get("pg")
shown = set(); cells = 0
for n in WINS:
    w, o = win(g, n), win(mg, n); e, old = EL.findall(w), EL.findall(o); ok(len(e) == w.count("effectbuttonType"), "parsed", n); names = [q[0] for q in e]; ok(len(names) == len(set(names)), "names", n)
    ok(not {q[0] for q in old} - set(names), "lost", n); strip = lambda t: re.sub(r"effectbuttonType=\{[^\n]*", "", t).split(); ok(strip(w) == strip(o), "the rest of window", n)
    O = {q[0]: q for q in old}; boxes = []
    for nm, x, y, a, b, sp, x1, eff, x2 in e:
        x, y, a, b = map(int, (x, y, a, b)); shown.add(eff); ok(eff in BT, "effect", eff); ok(nm in O or sp in SP, "sprite", sp); ok(nm in O or nm == "dtp_ecc_fail" or x + a <= 1112 and y + b <= 792, "outside", nm, x, y, a, b)
        for k in re.findall(r'(?:buttonText|tooltipText)="(\w+)"', x1 + x2): ok(k in PL["russian"] or k in ML["russian"], "no text", k)
        if nm in O and O[nm][7] != eff and act(BT[eff]): ok(act(BT[eff])[1] == act(BT[O[nm][7]])[1], "act", nm)
        if nm in O: ok(re.findall(r'tooltipText="\w+"', x2) == re.findall(r'tooltipText="\w+"', O[nm][8]), "tooltip", nm)
        p = place(eff)
        if nm.startswith("dtp_ecc_") and nm != "dtp_ecc_fail": ok(p and p[0] == n, "wrong section", nm, n, p); cells += bool(re.fullmatch(r"dtp_ecc_b\d+", nm))
        if 135 <= y < 790 and x >= 215 and b < 60 and "alwaysTransparent" not in x2 and p and (nm not in O or "buttonText" in x1 or a >= 180): boxes.append((x, y, a, b, nm, p))
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if not (a[4].startswith("dtp_ecc") or b[4].startswith("dtp_ecc")) or a[4].rstrip("i") == b[4].rstrip("i") or a[:4] == b[:4] and "_pg" in a[4] + b[4]: continue
            if any(u is not None and v is not None and u != v for u, v in zip(a[5], b[5])): continue
            ok(a[0] >= b[0] + b[2] or b[0] >= a[0] + a[2] or a[1] >= b[1] + b[3] or b[1] >= a[1] + a[3], "overlap", n, a, b)
# a page button for every page the mod adds, and none skipped
for t, p in re.findall(r"(?m)^dtp_ecc_pg(\d+_\d+)_(\d+) = ", "\n".join(PB.values())):
    tab, cat = map(int, t.split("_")); have = [int(m[1]) for k, v in defs("scripted_triggers", (M,)).items() for m in [re.search(r"dtp_edtab value = %d \}%s check_variable = \{ which = dtp_edpg value = (\d+)" % (tab, r" check_variable = \{ which = dtp_edcat value = %d \}" % cat if cat else ""), one(v))] if m]
    ok(int(p) > max(have) and (int(p) == max(have) + 1 or "dtp_ecc_pg%s_%d" % (t, int(p) - 1) in PB), "page", t, p, max(have))
ok(set(PB) <= shown, "never shown", sorted(set(PB) - shown)[:5])
# every item: button, act, one branch in the event its number leads to
items = sorted(int(k[9:]) for k in PB if re.fullmatch(r"dtp_ecc_b\d+", k)); ok(items == list(range(1, len(items) + 1)) and cells == len(items), "numbers", cells)
body = {int(m[1]): m[0] for m in re.finditer(r"(?ms)^country_event = \{\n\tid = dtpecc\.(\d+).*?^\}", ev)}
rng = [(int(a), int(b), int(c)) for a, b, c in re.findall(r"dtp_ecc_act value >= (\d+) \}.*?value <= (\d+) \} \}\n\t\t\tcountry_event = \{ id = dtpecc\.(\d+) \}", body[1])]
for i in items:
    ok("which = dtp_ecc_act value = %d }" % i in PB["dtp_ecc_b%d" % i], "act of", i); r = [c for a, b, c in rng if a <= i <= b]
    ok(len(r) == 1 and body[r[0]].count("which = dtp_ecc_act value = %d }" % i) == 1 and ev.count("dtp_ecc_act value = %d }" % i) == 1, "branch", i); ok("dtp_ecc_n%d_tt" % i in PL["russian"], "tooltip", i)
# authorities of the game go through the event that prepares the ethics: every number leads to the act DTP has for that button
via = dict(re.findall(r"dtp_ecc_act value = (\d+) \} \} \} from = \{ set_variable = \{ which = dtp_act value = (\d+)", body[100])); ok(len(via) == 5 and min(map(int, via)) > len(items), "via", via)
for k, v in PB.items():
    if k.startswith(("dtp_ecc_v_auth", "dtp_ecc_v_ethic_gestalt")) and "dtp_ecc_act" in v:
        a = via.get(re.search(r"dtp_ecc_act value = (\d+)", v)[1]); o = [q for q in defs("button_effects", (M,)).values() if re.search(r"which = dtp_act\s+value = %s\s" % a, q)]; ok(a and len(o) == 1 and re.search(r"potential = \{ (\w+)", re.sub(r"\s+", " ", o[0]))[1] in v, "via act", k, a)
# everything the mod adds is there
if len(sys.argv) > 2:
    G, X = sys.argv[1:3]; new = lambda d: {k: v[0] for k, v in E.top("%s/%s/*.txt" % (X, d)).items() if k not in E.top("%s/%s/*.txt" % (G, d))}
    for k in new("ethics"): ok("country_add_ethic = %s\n" % k in EF.get("dtp_ecc_ethic_" + k[6:], ""), "ethic", k)
    for k, b in new("governments/civics").items(): ok(E.get(b, "is_origin") == "yes" or "{ C = %s }" % k in ev, "civic", k)
    for k in new("governments/authorities"): ok("authority = %s " % k in EF["dtp_ecc_direct"], "authority", k)
    for k in re.findall(r"has_ethic = (\w+)", "".join(PT.values())): ok(k == "ethic_dtp_gamemaster" or k in E.top(X + "/ethics/*.txt"), "no such ethic", k)
    civ = set(E.top(X + "/governments/civics/*.txt")) | set(E.top(G + "/governments/civics/*.txt"))
    for k in re.findall(r"has_(?:civic|origin) = (\w+)", "".join(PT.values())): ok(k in civ, "no such civic", k)
if len(sys.argv) > 3:
    F = {x.replace("\\", "/") for x in json.loads(rd(sys.argv[3]))} | set(re.findall(r'textureFile = "([^"]+)"', rd(M / "interface/dtp_gameicons.gfx")))
    for f in re.findall(r'textureFile = "([^"]+)"', rd(P / "interface/dtp_ecc.gfx")): ok(f in F, "picture", f)
print("items", len(items), "buttons", len(PB), "triggers", len(PT), "texts", len(PL["russian"])); print("\n".join(bad[:40]) if bad else "OK"); sys.exit(bool(bad))
