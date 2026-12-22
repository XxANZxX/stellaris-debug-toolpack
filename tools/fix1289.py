#!/usr/bin/env python3
"""DTP 12.8.9. Run once on a 12.8.8 build, from the repository root:
    python3 -B tools/fix1289.py <game localisation folder>
  1. "000" pressed first on a negative amount kept no minus (digits did);
  2. texts that point to keys the game does not have are repaired in every language;
  3. catalogue rows with the same name in the game get a suffix that tells them apart.
"""
from pathlib import Path
import re, sys
OLD, NEW = "12.8.8", "12.8.9"
R = Path(__file__).resolve().parents[1]; M = R / "dtp_toolpack"
def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=False): p.write_text(("\ufeff" if bom else "") + s, encoding="utf-8", newline="\n")
def once(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a)); return s.replace(a, b)
VOL, GES = ("вулканич.", "volcanic", "火山"), ("гештальт", "gestalt", "格式塔")
SUFFIX = {"volcanic_asteroid_belt": VOL, "volcanic_asteroid_impacts": VOL, "volcanic_mineral_poor": VOL, "volcanic_mineral_rich": VOL,
          "obsidian_lakes_volcanic": VOL, "volcanic_subterranean": VOL, "volcanic_ultra_rich": VOL,
          "hypertransmissible_virus_gestalt": GES, "shroud_portal_gestalt": GES, "whisperers_madness_gestalt": GES,
          "eater_unhappiness_planet_2_gestalt": GES,
          "recent_comet": ("+10%",) * 3, "comet_sighted_positive": ("+5%",) * 3, "comet_sighted_negative": ("-5%",) * 3,
          "planet_new_colony_authoritarian_attraction": ("новая колония", "new colony", "新殖民地"),
          "planet_luxuries_boost_fow": ("+ этика", "+ ethics", "+ 思潮"),
          "horror_study_trophy2": ("изучение", "study", "研究"), "horror_deify_trophy2": ("почитание", "worship", "崇拜"),
          "brainslug_woes_phobe": ("ксенофобы", "xenophobe", "排外"), "seismological_phenomena_2": ("2",) * 3}


def main(game):
    f = M / "common/scripted_effects/dtp_gifts.txt"; s = rd(f)
    i = s.index("which = dtp_u_cmd value = 295 }"); j = s.index("\n", i); ln = s[i:j]
    a = "if = { limit = { has_country_flag = dtp_g_fresh } set_variable = { which = dtp_g_amt value = 0 }"
    ln = once(ln, a, "if = { limit = { has_country_flag = dtp_g_fresh } if = { limit = { check_variable = { which = dtp_g_amt value < 0 } } "
                     "set_country_flag = dtp_g_kneg } set_variable = { which = dtp_g_amt value = 0 }")
    wr(f, s[:i] + ln + s[j:])
    V = {}
    for p in Path(game).rglob("*.yml"):
        t = p.read_text(encoding="utf-8-sig", errors="replace"); h = re.search(r"(?m)^\s*l_(\w+):", t)
        if h: V.setdefault(h[1], {}).update(re.findall(r'(?m)^\s*([\w.\-]+):\d*\s*"(.*)"', t))
    EN = V["english"]
    def full(k, n=0): return re.sub(r"\$([\w.]+)\$", lambda q: full(q[1], n + 1) if q[1] in EN and n < 6 else q[0], EN[k])
    for d in sorted((M / "localisation").iterdir()):
        L = V[d.name]; files = {p: rd(p) for p in d.rglob("*.yml")}
        own = {k for t in files.values() for k in re.findall(r"(?m)^ ([\w.\-]+):\d* ", t)}
        fixed = named = 0
        def ref(q):
            nonlocal fixed
            k = q[1]
            if (k in L or k in own) and not re.fullmatch(r"leader_trait_space_miner_[23](_desc)?", k): return q[0]      # the same form in every language
            fixed += 1
            nl = q[2] or ""
            if k == "resolution_galactic_threats_commitee": return "$resolution_galactic_threats_committee$" + nl
            m = re.fullmatch(r"leader_trait_space_miner_([23])(_desc)?", k)
            if m: return ("$leader_trait_space_miner_desc$" if m[2] else "$leader_trait_space_miner$ " + "I" * int(m[1])) + nl
            if k in EN: return full(k) + nl          # the game itself has no translation: English text instead of a raw key
            assert k.endswith("_desc"), (d.name, k)
            return ""                                # the game has no description: drop the line
        x = {"russian": 0, "simp_chinese": 2}.get(d.name, 1)
        for p, t in files.items():
            n = re.sub(r"\$([A-Za-z_][\w.]*)\$(\\n)?", ref, t)
            if p.name.startswith("dtp_gifts"):
                for k, suf in SUFFIX.items():
                    w = "（%s）" % suf[x] if x == 2 else " (%s)" % suf[x]
                    n, c = re.subn(r'(?m)^( dtp_g_entry\d+:\d* ".*?\$%s\$)' % k, lambda q: q[1] + w, n); named += c
            n = n.replace("§g%s§!" % OLD, "§g%s§!" % NEW)
            if n != t: wr(p, n, True)
        assert named == len(SUFFIX), (d.name, named)
        print(d.name, "| references repaired", fixed, "| rows named", named)
    for p in [M / "descriptor.mod", R / "dtp_toolpack.mod", R / "dtp_toolpack_uiod/descriptor.mod", R / "dtp_toolpack_uiod.mod"]:
        wr(p, once(rd(p), 'version="%s"' % OLD, 'version="%s"' % NEW))
    p = R / "tools/test_native_icons.py"; wr(p, once(rd(p), "'%s' in labels['dqoi186k']" % OLD, "'%s' in labels['dqoi186k']" % NEW))
    p = R / "docs/MANUAL_ru.md"; s = rd(p)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % OLD, "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- Калькулятор выдач: «000» первой клавишей больше не теряет минус.\n"
             "- Исправлены подсказки, которые ссылались на отсутствующие в игре тексты.\n"
             "- Эффекты с одинаковым игровым названием теперь различаются пометкой в скобках.\n" % (NEW, NEW))
    wr(p, s.replace("указана версия %s." % OLD, "указана версия %s." % NEW))


if __name__ == "__main__": main(sys.argv[1])
