#!/usr/bin/env python3
"""DTP 12.9.1. Run once on a 12.9.0 build, from the repository root:
    python3 -B tools/fix1291.py <game common folder> <game localisation folder>
Civics: the tooltip shows everything the game knows about a civic - description, bonuses, special effects
(the game's own text), penalties, variants under a condition, species traits, start-only parts.
"""
from pathlib import Path
import re, sys
OLD, NEW = "12.9.0", "12.9.1"
T = Path(__file__).resolve().parent; R = T.parent; M = R / "dtp_toolpack"
sys.path.insert(0, str(T))
import fxdesc, fix1290
from fix1290 import rd, wr, once
E = fxdesc.E
u = lambda s: s.strip('"') if isinstance(s, str) else s
G_, X_ = E.get, E.getall
HEAD = ("§gБонусы:§!", "§gBonuses:§!", "§g加成：§!")
FXT = ("§gОсобые эффекты:§!", "§gSpecial effects:§!", "§g特殊效果：§!")
NEG = ("§RМинусы:§!", "§RPenalties:§!", "§R惩罚：§!")
START = ("§gПри создании державы (кнопка этого не добавит):§!", "§gAt empire creation (the button does not add this):§!", "§g仅在创建帝国时（按钮不会添加）：§!")
TRAIT = ("черта вида: $%s$", "species trait: $%s$", "物种特质：$%s$")
SECOND = ("второй вид: $%s$", "second species: $%s$", "第二物种：$%s$")
WORLD = ("доступен родной мир: $%s$", "home world available: $%s$", "可选母星：$%s$")
NONE = ("§gСвоих бонусов нет: служебная модель игры (ранние цивилизации, анклавы, особые державы).§!",
        "§gNo bonuses of its own: a service civic of the game (early civilisations, enclaves, special empires).§!",
        "§g自身没有加成：游戏的内部国策（早期文明、飞地、特殊帝国）。§!")
PER = {"value:species_in_empire": ("за каждый вид в державе", "per species in the empire", "帝国内每个物种"),
       "value:species_on_planet_capped": ("за каждый вид в колонии", "per species on the colony", "殖民地上每个物种")}
CIV = ("модель «$%s$»", "civic $%s$", "国策“$%s$”"); NOCIV = ("без модели «$%s$»", "without civic $%s$", "没有国策“$%s$”")
DLC = ("дополнение %s", "%s DLC", "%s DLC")
ATOM = {("is_wilderness_empire", "yes"): ("происхождение «$origin_wilderness$»", "origin $origin_wilderness$", "起源“$origin_wilderness$”"),
        ("is_wilderness_empire", "no"): None, ("is_nomadic", "yes"): ("кочевая держава", "nomadic empire", "游牧帝国"),
        ("is_nomadic", "no"): ("не кочевая держава", "non-nomadic empire", "非游牧帝国"),
        ("is_species_class", "MACHINE"): ("вид — машины", "machine species", "机械物种"), ("is_species_class", "LITHOID"): ("вид — литоиды", "lithoid species", "石质物种"),
        ("is_gestalt", "no"): ("не коллективный разум", "not a gestalt", "非格式塔"), ("is_at_war", "no"): ("в мирное время", "while at peace", "未处于战争时"),
        ("are_galcom_members_at_peace", "yes"): ("пока всё галактическое сообщество в мире", "while the whole Galactic Community is at peace", "银河共同体全体和平时"),
        ("is_at_war_with_equivalent_or_stronger_empire", "no"): ("нет войны с равным или более сильным врагом", "not at war with an equal or stronger empire", "未与同等或更强的帝国交战时"),
        ("is_hospitality_servitor_empire", "yes"): ("корпорация гостеприимных слуг", "hospitality servitor empire", "款待型服务帝国"),
        ("has_country_flag", "dark_forest_achievement"): ("особая партия «Тёмный лес»", "special Dark Forest game", "特殊“黑暗森林”局"),
        ("has_biogenesis_dlc", "yes"): "BioGenesis", ("has_first_contact_dlc", "yes"): "First Contact", ("has_paragon_dlc", "yes"): "Galactic Paragons",
        ("has_astral_planes_dlc", "yes"): "Astral Planes", ("has_force_of_will_dlc", "yes"): "Force of Will",
        ("has_first_contact_dlc", "no"): ("без дополнения First Contact", "without the First Contact DLC", "没有 First Contact DLC")}
KIND = {("yes", "yes"): ("машинный разум", "machine intelligence", "机械智能"), ("no", "yes"): ("разум улья", "hive mind", "蜂巢思维"),
        ("yes", "no"): ("обычная держава машин", "individualist machines", "个体主义机械")}


def cond(nodes, x):
    out = []; d = {k: v for k, o, v in nodes if isinstance(v, str)}
    if "is_robot_empire" in d: return [KIND[(d["is_robot_empire"], d["is_gestalt"])][x]]
    for k, o, v in nodes:
        v = u(v)
        if k in ("exists", "is_scope_valid"): continue
        if k in ("owner?", "owner"): out += cond(v, x)
        elif k == "OR": out += [c for c in cond([q for q in v if q[0] != "NOT"], x)]
        elif k in ("NOT", "NOR"):
            for a, _, b in v:
                assert a in ("has_civic",), (a, b); out.append(NOCIV[x] % u(b))
        elif k in ("has_civic", "has_valid_civic"): out.append(CIV[x] % v)
        elif k == "has_origin": out.append(("происхождение «$%s$»", "origin $%s$", "起源“$%s$”")[x] % v)
        elif k == "host_has_dlc": out.append(DLC[x] % v)
        else:
            a = ATOM[(k, v)]
            if a: out.append(DLC[x] % a if isinstance(a, str) else a[x])
    return out


def main(common, vloc):
    game = fxdesc.Game(common, vloc)
    C = {k: b for k, (b, f) in E.top(str(Path(common) / "governments/civics/*.txt")).items() if k.startswith("civic_")}
    V = {}
    for p in Path(vloc).rglob("*.yml"):
        t = p.read_text(encoding="utf-8-sig", errors="replace"); h = re.search(r"(?m)^\s*l_(\w+):", t)
        if h: V.setdefault(h[1], {}).update(re.findall(r'(?m)^\s*([\w.\-]+):\d*\s*"(.*)"', t))
    fix1290.KEYS |= {k for k in V["english"] if k.lower().startswith("mod_") and all(k in q for q in V.values())}      # names added to the game later
    # the game names this one in three languages only
    HALL = ("Стоимость модулей Галактического зала", "Galactic Hall Module Cost", "银河大厅模块花费")
    for d in (M / "localisation").iterdir():
        p = d / ("dtp_gifts_l_%s.yml" % d.name)
        wr(p, rd(p).rstrip("\n") + '\n dtp_mod_starbase_galactic_hall_modules_cost_mult:0 "%s"\n' % HALL[{"russian": 0, "simp_chinese": 2}.get(d.name, 1)], True)
    own = {k for p in (M / "localisation/english").rglob("*.yml") for k in re.findall(r"(?m)^ ([\w.\-]+):\d* ", rd(p))}
    SKIP = ("mult", "fix_key", "custom_tooltip")
    fall = []
    def nums(block):
        r = []
        for k, o, v in block or []:
            if not k or isinstance(v, list) or k in SKIP or "attunement" in k: continue
            n = game.num(v)
            if n is not None: r.append((k, n))
        return r
    def modlines(mods, minus):
        keep = []
        for k, v in mods:
            if "dtp_mod_" + k in own and not any(c in fix1290.KEYS for c in ("MOD_" + k.upper(), "mod_" + k, k, "MOD_COUNTRY_" + k.upper())):
                fix1290.KEYS.add("mod_" + k); ALIAS["mod_" + k] = "dtp_mod_" + k      # texts the mod supplies for modifiers the game does not name
            keep.append((k, v))
        s = fix1290.lines(keep, minus)
        return re.sub(r"\$(\w+)\$", lambda q: "$%s$" % ALIAS.get(q[1], q[1]), s)
    ALIAS = {}
    def build(k, x, lang):
        b = C[k]; minus = "−" if x == 0 else "-"; out = []; L = V[lang]
        def text(key):
            if key in L: return "$%s$" % key
            fall.append((lang, key)); return V["english"][key]
        def two(rows): return "\\n".join(rows)
        ml = [modlines(nums(G_(b, "modifier")), minus)]
        for kind in ("triggered_country_modifier", "triggered_planet_modifier"):
            for t in X_(b, kind):
                s = modlines(nums(t), minus)
                if not s:                                  # value@variable with a scripted multiplier still has a number
                    continue
                m = G_(t, "mult"); p = G_(t, "potential")
                if m: 
                    per = PER[u(m).split("|")[0]][x]; s = "\\n".join("%s (%s)" % (l, per) for l in s.split("\\n"))
                if isinstance(p, list): s = "§H%s:§!\\n%s" % (", ".join(cond(p, x)).capitalize() if x < 2 else "、".join(cond(p, x)), s)
                ml.append(s)
        ml = [q for q in ml if q]
        if ml: out.append(HEAD[x] + "\\n" + "\\n".join(ml))
        d = u(G_(b, "description")); extra = u(G_(b, "custom_tooltip_with_modifiers")); neg = u(G_(b, "negative_description"))
        fx = [text(q) for q in (d, extra) if q]
        if fx: out.append(FXT[x] + "\\n" + "\\n".join(fx))
        if neg: out.append(NEG[x] + "\\n" + text(neg))
        for s in X_(b, "swap_type"):
            rows = [q for q in [modlines(nums(G_(s, "modifier")), minus)] if q]
            sd, sn = u(G_(s, "description")), u(G_(s, "negative_description"))
            if sd and sd != d: rows.append(text(sd))
            if sn and sn != neg: rows.append(text(sn))
            if not rows: continue
            c = cond(G_(s, "trigger"), x) or [("обычная держава", "ordinary empire", "普通帝国")[x]]
            h = ("、" if x == 2 else ", ").join(dict.fromkeys(c)); h = h[:1].upper() + h[1:]
            out.append("§H%s%s§!\\n%s" % (h, "：" if x == 2 else ":", "\\n".join(rows)))
        st = []
        for t in X_(b, "traits"): st += [TRAIT[x] % u(v) for a, o, v in t if a == "trait"]
        s = G_(b, "has_secondary_species")
        if isinstance(s, list): st.append(SECOND[x] % u(G_(s, "title")))
        w = G_(b, "added_planet_types")
        if isinstance(w, list): st += [WORLD[x] % next(z for z in q if z) for q in w if any(q)]
        if st: out.append(START[x] + "\\n" + "\\n".join("• " + q if x == 0 else "- " + q for q in st))
        return "\\n\\n".join(out) or NONE[x]
    for d in sorted((M / "localisation").iterdir()):
        x = {"russian": 0, "simp_chinese": 2}.get(d.name, 1); n = 0; empty = []
        for p in d.rglob("*.yml"):
            t = o = rd(p)
            def civ(q):
                nonlocal n
                if q[2] not in C: return q[0]
                tail = q[3].rsplit("\\n\\n", 1)[1]; n += 1; body = build(q[2], x, d.name)
                if body == NONE[x]: empty.append(q[2])
                return ' %s:0 "§Y$%s$§!\\n%s\\n%s\\n\\n%s"' % (q[1], q[2], "$%s_desc$\\n" % q[2] if V[d.name].get(q[2] + "_desc", "").strip() else "", body, tail)
            t = re.sub(r'(?m)^ (\w+):\d* "§Y\$(civic_\w+)\$§!(.*)"$', civ, t)
            # 12.9.0 showed attraction as a plain fraction; the game shows a percentage
            t = re.sub(r"(§[GR][+−-])(0\.\d+)(§! \$\w*ATTRACTION\$)", lambda q: "%s%g%%%s" % (q[1], round(float(q[2]) * 100, 1), q[3]), t, flags=re.I)
            t = t.replace("§g%s§!" % OLD, "§g%s§!" % NEW)
            if t != o: wr(p, t, True)
        assert n == 291, (d.name, n)
        if d.name == "russian": print("civics without anything to show:", len(empty), empty)
    print("texts missing in a language (English used):", sorted(set(fall))[:10], len(set(fall)), "| unnamed", sorted(fix1290.UNNAMED))
    for p in [M / "descriptor.mod", R / "dtp_toolpack.mod", R / "dtp_toolpack_uiod/descriptor.mod", R / "dtp_toolpack_uiod.mod"]:
        wr(p, once(rd(p), 'version="%s"' % OLD, 'version="%s"' % NEW))
    p = T / "test_native_icons.py"; wr(p, once(rd(p), "'%s' in labels['dqoi186k']" % OLD, "'%s' in labels['dqoi186k']" % NEW))
    p = R / "docs/MANUAL_ru.md"; s = rd(p)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % OLD, "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- Гражданские модели: подсказка показывает всё — описание, бонусы, особые эффекты текстом игры, минусы, варианты при условии "
             "(дополнение, кочевники, происхождение) и то, что игра даёт только при создании державы.\n" % (NEW, NEW))
    wr(p, s.replace("указана версия %s." % OLD, "указана версия %s." % NEW))


if __name__ == "__main__": main(*sys.argv[1:3])
