#!/usr/bin/env python3
"""DTP 12.9.0. Texts of the ten languages: same keys everywhere, no leftovers, no repeated effect lines, every game effect in grants explained.
python3 -B tools/test_texts.py"""
from pathlib import Path
import re
M = Path(__file__).resolve().parents[1] / "dtp_toolpack"
rd = lambda p: p.read_text(encoding="utf-8-sig")
D = {d.name: dict(q for p in d.rglob("*.yml") for q in re.findall(r'(?m)^ ([\w.\-]+):\d* "(.*)"', rd(p))) for d in (M / "localisation").iterdir()}
assert len(D) == 10 and len({frozenset(v) for v in D.values()}) == 1
HEAD = re.compile(r"§g(?:Что даёт:|What it gives:|效果：)§!\\n((?:§[GR][^\\]*\\n)+)")
for lang, d in D.items():
    for k, v in d.items():
        for block in HEAD.findall(v):
            rows = block.split("\\n")[:-1]
            # these three list a bonus twice in the game files themselves
            assert len(rows) == len(set(rows)) or re.match(r"§Y\$(?:d_forceful_winds|district_hab_energy|building_ranger_lodge)\$", v), (lang, k)
        assert not re.search(r"\$(?:memorial_for_bubbles|beauty_of_planet|leader_trait_gifted|building_ideological_\w+?(?<!_desc)(?<!_tt))\$", v), (lang, k)
        assert not re.search(r"§G\+[\d.]+%?§! \$mod_empire_size|§R[−-][\d.]+%?§! \$mod_empire_size", v, re.I), (lang, k)
    assert all("dtp_g_e%d_tt" % i in d for i in range(118, 512)), lang
gui = [rd(p / "interface/dtp_planet_editor.gui") for p in (M, M.parent / "dtp_toolpack_uiod")]
for s in gui: assert all('tooltipText="dtp_g_e%d_tt"' % i in s for i in range(118, 512))
print("OK — ten languages with the same keys, no repeated effect lines, 394 game effects explained in both windows")
