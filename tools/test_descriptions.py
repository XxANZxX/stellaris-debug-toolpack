#!/usr/bin/env python3
"""DTP 12.9.2. Tooltips of game objects: python3 -B tools/test_descriptions.py [game common folder] [game localisation folder]
Without the folders only the texts themselves are checked."""
from pathlib import Path
import collections, re, sys
T = Path(__file__).resolve().parent; M = T.parent / "dtp_toolpack"
rd = lambda p: p.read_text(encoding="utf-8-sig", errors="replace")
D = {d.name: dict(q for p in d.rglob("*.yml") for q in re.findall(r'(?m)^ ([\w.\-]+):\d* "(.*)"$', rd(p))) for d in (M / "localisation").iterdir()}
SHARE = re.compile(r"(?:_mult|_habitability|_hardening_add|_chance_add|(?:_chance|_armor|_shield|_assembly)_reduction)$", re.I)
ref = D["russian"]; tips = [k for k, v in ref.items() if re.match(r"§Y\$\w+\$", v)]
for lang, t in D.items():
    assert set(ref) == set(t), (lang, sorted(set(ref) ^ set(t))[:5])
    for k in tips:
        v = t[k]
        assert v.count("§!") <= len(re.findall(r"§[^!]", v)), (lang, k)
        assert "\\n\\n\\n" not in v, (lang, k)
        for num, m in re.findall(r"§[GR][+−-]([\d.]+)§! \$(\w+)\$", v): assert not SHARE.search(m), (lang, k, m, num)
        if lang == "russian": continue
        n = lambda s: sorted(re.sub(r"\s", "", x.replace("−", "-")) for x in re.findall(r"§[GR]([+−-][\d.]+%?)§!", s))
        assert n(v) == n(ref[k]), (lang, k)                       # the same numbers in every language
if len(sys.argv) > 2:
    sys.path.insert(0, str(T)); import fxdesc
    E = fxdesc.E; E.INLINE_ROOT = sys.argv[1] + "/inline_scripts"; game = fxdesc.Game(*sys.argv[1:3])
    head = {re.match(r"§Y\$(\w+)\$( [IVX]+)?", ref[k]).group(0): ref[k] for k in tips}; c = collections.Counter()
    V = game.loc["russian"]
    for folder in ("armies", "zones", "governments/authorities", "ethics", "edicts"):      # every description the game has is there
        for k in E.top(sys.argv[1] + "/%s/*.txt" % folder):
            v = head.get("§Y$%s$" % k)
            if v and V.get(k + "_desc", "").strip() and "[" not in V[k + "_desc"]: assert "$%s_desc$" % k in v, k; c["descriptions"] += 1
    for k, (b, f) in E.top(sys.argv[1] + "/traits/*.txt").items():                       # leader traits: every scope the game lists has its heading
        v = head.get("§Y$%s$" % k); b = game.expand(b)
        if not v or not k.startswith("leader_trait") or any(q[0] == "custom_tooltip" for q in b): continue
        for kind, title in (("councilor", "В совете"), ("fleet", "Флоту"), ("sector", "Сектору"), ("army", "Армиям"), ("federation", "Федерации")):
            for q in b:
                if q[0] in (kind + "_modifier", "triggered_%s_modifier" % kind) and any(z and not isinstance(y, list) and game.num(y) and "attunement" not in z for z, _, y in q[2]):
                    assert title in v, (k, kind); c["leader scopes"] += 1
    print("OK —", dict(c))
print("OK —", len(tips), "tooltips of game objects, the same numbers in", len(D), "languages")
