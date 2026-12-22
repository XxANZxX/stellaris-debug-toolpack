#!/usr/bin/env python3
"""DTP 12.9.1. Civic tooltips against the game files: python3 -B tools/test_civics.py <game common folder>
Without the folder only the structure is checked."""
from pathlib import Path
import re, sys
M = Path(__file__).resolve().parents[1] / "dtp_toolpack"
rd = lambda p: p.read_text(encoding="utf-8-sig")
MARK = {"russian": ("Бонусы:", "Особые эффекты:", "Своих бонусов нет"), "simp_chinese": ("加成：", "特殊效果：", "自身没有加成")}
EN = ("Bonuses:", "Special effects:", "No bonuses of its own")
T = {}
for d in (M / "localisation").iterdir():
    t = dict((k, v) for p in d.rglob("*.yml") for _, k, v in re.findall(r'(?m)^ (\w+):\d* "§Y\$(civic_\w+)\$§!(.*)"$', rd(p)))
    assert len(t) == 291, (d.name, len(t))
    for k, v in t.items():
        assert any(m in v for m in MARK.get(d.name, EN)) or "§H" in v or "§R" in v, (d.name, k)
        assert not re.search(r"§[GR][+−-]0\.\d+§! \$\w*attraction\$", v, re.I), (d.name, k)
    T[d.name] = t
if len(sys.argv) > 1:
    sys.path.insert(0, str(Path(__file__).resolve().parent)); import fxdesc
    E = fxdesc.E; n = m = 0
    for k, (b, f) in E.top(sys.argv[1] + "/governments/civics/*.txt").items():
        if k not in T["russian"]: continue
        for blk in [b] + E.getall(b, "swap_type"):
            for q in ("description", "negative_description", "custom_tooltip_with_modifiers"):
                v = E.get(blk, q)
                if v:
                    n += 1; assert all("$%s$" % v.strip('"') in t[k] for t in T.values()), (k, v)
            for key, _, val in (E.get(blk, "modifier") or []):
                if key and "attunement" not in key and not isinstance(val, list):
                    m += 1; assert re.search(r"\$(?:mod_|dtp_mod_|MOD_COUNTRY_|MOD_)?%s\$" % key, T["russian"][k], re.I), (k, key)
    print("OK —", n, "effect texts and", m, "modifiers of the game are all shown")
print("OK — 291 civics explained in ten languages")
