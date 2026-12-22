#!/usr/bin/env python3
"""DTP 12.9.0. Run once on a 12.8.9 build, from the repository root:
    python3 -B tools/fix1290.py <game common folder>
  1. grants: each of the 394 game effects shows what it gives;
  2. "Modifiers": game modifiers list their effects instead of internal names;
  3. effect lists: modifiers where "more" is worse (empire size, damage taken, cooldowns) are no longer green;
  4. "Repeal: Reverence for Life" of tier 4 is really the Last Resort Doctrine;
  5. names that the game builds from an event (20 exhibits, ideology buildings, Gifted) get plain names.
"""
from pathlib import Path
import json, re, sys
OLD, NEW = "12.8.9", "12.9.0"
T = Path(__file__).resolve().parent; R = T.parent; M = R / "dtp_toolpack"
sys.path.insert(0, str(T))
def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=False): p.write_text(("\ufeff" if bom else "") + s, encoding="utf-8", newline="\n")
def once(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a)); return s.replace(a, b)

UP = ("crime", "upkeep", "cost", "usage", "devastation", "unemployment", "decline", "war_exhaustion", "_unrest", "deviancy")
# checked against the game's own names and values
UP_BAD = re.compile(r"(?:army_(?:morale_)?damage_taken_mult|country_specialist_subject_conversion_time_mult|country_specimen_storage_cooldown_mult|"
    r"emergency_measures_cooldown_mult|empire_size_\w+|species_empire_size_mult|espionage_operation_difficulty_add|op_cat_infiltration_difficulty_add|"
    r"operation_smuggle_pops_difficulty_add|federation_join_malus_mult|fleet_mia_time_mult|gravity_snare_cooldown_mult|planet_army_build_time_mult|"
    r"planet_clear_blocker_time_mult|planet_pop_assembly_reduction|ship_disengage_chance_reduction|ship_emergency_ftl_min_days_mult|ship_jumpdrive_cooldown_mult|"
    r"ship_speed_reduction|ship_windup_mult|ship_winddown_mult|shroud_delve_cooldown|veto_cooldown_mult|cultural_envoy_opinion_loss_mult|"
    r"country_border_friction_mult|ships_logistics_mult|planet_orbital_bombardment_damage|negative_traits_(?:country|leader))$")
KEYS = set(json.loads((T / "i18n/game_modloc_keys.json").read_text(encoding="utf-8")))

IDE = {"church": ("Храм идеологии", "Ideological Church", "意识形态教堂"), "high_church": ("Верховный храм идеологии", "Ideological High Church", "高阶意识形态教堂"),
       "sanctum": ("Святилище идеологии", "Ideological Sanctum", "意识形态圣所"), "citadel": ("Цитадель идеологии", "Ideological Citadel", "意识形态堡垒"),
       "core": ("Ядро идеологии", "Ideological Core", "意识形态核心"), "grid": ("Сеть идеологии", "Ideological Grid", "意识形态网格"),
       "hall": ("Зал идеологии", "Ideological Hall", "意识形态大厅"), "institute": ("Институт идеологии", "Ideological Institute", "意识形态学院"),
       "nexus": ("Узел идеологии", "Ideological Nexus", "意识形态枢纽"), "creche": ("Выводковая камера идеологии", "Ideological Creche", "意识形态保育所"),
       "greater_creche": ("Большая выводковая камера идеологии", "Greater Ideological Creche", "大型意识形态保育所"),
       "grand_creche": ("Великая выводковая камера идеологии", "Grand Ideological Creche", "宏伟意识形态保育所")}
NAMES = {"building_ideological_" + k: v for k, v in IDE.items()}
NAMES.update({
    "leader_trait_gifted": ("Одарённость", "Gifted", "天赋异禀"),
    "beauty_of_planet": ("Красота планеты", "Beauty of a Planet", "行星之美"), "the_planet_orchestra": ("Планетный оркестр", "The Planet Orchestra", "行星管乐队"),
    "destroyed_mascot_of_colony": ("Останки робота-талисмана", "Remains of a Mascot Robot", "机器人吉祥物残骸"),
    "first_defiled_astronaut": ("Первый космонавт", "First Astronaut", "首位宇航员"), "memorial_for_bubbles": ("Мемориал Пузырька", "Memorial for Bubbles", "泡泡纪念碑"),
    "memorial_to_homeworld": ("Мемориал родного мира", "Memorial to the Homeworld", "母星纪念碑"), "planet_vaccine": ("Планетная вакцина", "Planetary Vaccine", "行星疫苗"),
    "shipyard_schematics": ("Схемы верфи", "Shipyard Schematics", "船坞设计"), "unfinished_manifesto": ("Незаконченный манифест", "Unfinished Manifesto", "未完宣言"),
    "wormhole_anchor": ("Якорь червоточины", "Wormhole Anchor", "虫洞锚"), "lost_makers_predecessor_components": ("Компоненты предшественников", "Predecessor Components", "前代组件"),
    "cult_pendant": ("Кулон культа", "Cult Pendant", "教派吊坠"), "curator_survey": ("Кураторская разведка", "Curator Survey", "策展人调查"),
    "genetic_code": ("Генетический код", "Genetic Code", "遗传密码"), "high_geode_of_the_molluscoids": ("Высшая жеода моллюсков", "High Geode of the Molluscoids", "软体动物至高晶洞"),
    "hyper_mulch": ("Гипермульча", "Hyper Mulch", "超覆层"), "key_to_fertility": ("Ключ к репродуктивности", "Key to Fertility", "生育之钥"),
    "planet_crystalose": ("Кристалоза", "Crystalose", "晶糖"), "planet_super_roots": ("Суперкорни", "Super Roots", "超级根茎"),
    "terraforming_records": ("Записи о терраформировании", "Terraforming Records", "环境改造记录")})
HEAD = ("§gЧто даёт:§!", "§gWhat it gives:§!", "§g效果：§!")
NONE = ("§gПрямых бонусов нет: это отметка для событий игры.§!", "§gNo direct bonuses: a marker for game events.§!", "§g没有直接加成：仅为游戏事件的标记。§!")
ERASE = ("Стереть последнюю цифру (Backspace).", "Erase the last digit (Backspace).", "删除最后一位数字（Backspace）。")


def lines(mods, minus):
    out = []
    for k, v in mods:
        if v == 0: continue
        pct = abs(v) < 5 and (k.endswith(("_mult", "pop_happiness", "_tolerance", "_speed", "_chance", "approval")) or (abs(v) < 1 and not k.endswith("_add")))
        bad = any(b in k for b in UP) or UP_BAD.match(k)
        name = next((c for c in ("MOD_" + k.upper(), "mod_" + k, k, "MOD_COUNTRY_" + k.upper()) if c in KEYS), None)
        if k == "pop_ethics_shift_speed_mult": name = "dtp_mod_" + k      # the game has no text for it, the mod does
        if name is None: UNNAMED.add(k); continue
        val = ("%+g%%" % round(v * 100, 1)) if pct else "%+g" % round(v, 2)
        out.append("%s%s§! $%s$" % ("§G" if (v > 0) != bool(bad) else "§R", val.replace("-", minus), name))
    return "\\n".join(out)
UNNAMED = set()


def main(common):
    import fxdesc
    from gifts70 import catalog
    sm = fxdesc.Game(common).smods
    rows = [r for r in catalog(M) if r.cat >= 6]
    assert len(rows) == 394 and all(r.key in sm for r in rows), [r.key for r in rows if r.key not in sm]
    # GUI: every game effect has its own tooltip
    for mod in (M, R / "dtp_toolpack_uiod"):
        f = mod / "interface/dtp_planet_editor.gui"; s = rd(f)
        for r in rows:
            s, n = re.subn(r'(buttonText="dtp_g_entry%d" tooltipText=)"dtp_g_(?:native|cap)_tt"' % r.i, r'\1"dtp_g_e%d_tt"' % r.i, s)
            assert n == 1, r.i
        wr(f, s)
    stat = {}
    for d in sorted((M / "localisation").iterdir()):
        x = {"russian": 0, "simp_chinese": 2}.get(d.name, 1); minus = "−" if x == 0 else "-"
        c = dict(colour=0, mods=0, names=0, repeal=0)
        for p in d.rglob("*.yml"):
            t = o = rd(p)
            def recolour(q):
                k = re.sub(r"^mod_", "", q[4].lower())
                if not UP_BAD.match(k) or any(b in k for b in UP): return q[0]
                g = "§G" if q[2] != "+" else "§R"
                c["colour"] += g != q[1]
                return "%s%s%s§! $%s$" % (g, q[2], q[3], q[4])
            t = re.sub(r"(§[GR])([+−-])([\d.]+%?)§! \$(\w+)\$", recolour, t)
            def repeal(q): c["repeal"] += 1; return q[0].replace("resolution_rulesofwar_reverence_for_life", "resolution_rulesofwar_last_resort_doctrine")
            t = re.sub(r"(?m)^ dqb62izq:.*$", repeal, t)
            # game modifiers: "Game modifier 'X' (key): ..." and "Active (key) ..."
            def gamemod(q):
                k = MODKEY.get(q[1])
                if not k: return q[0]
                fx = HEAD[x] + "\\n" + lines(sm[k], minus); c["mods"] += 1
                if q[1] in ACTIVE:
                    return ' %s:0 "%s\\n%s\\n\\n%s"' % (q[1], ("§GДействует.§!", "§GActive.§!", "§G生效中。§!")[x], fx,
                                                      ("§gНажмите, чтобы снять.§!", "§gClick to remove.§!", "§g点击以移除。§!")[x])
                nm = re.search(r"«(.+?)»|'(.+?)' \(|“(.+?)”", q[2]); nm = next(g for g in nm.groups() if g)
                return ' %s:0 "§Y%s§!\\n%s\\n\\n%s"' % (q[1], nm, fx, ("§gСрок — калькулятор справа.§!", "§gThe term is on the calculator on the right.§!", "§g期限由右侧计算器设定。§!")[x])
            t = re.sub(r'(?m)^ (\w+):\d* "(.*)"$', gamemod, t)
            for k in NAMES:
                t, n = re.subn(r"\$%s\$(?: §g\((?:for bubbles|to homeworld)\)§!)?" % k, "$dtp_n_%s$" % k, t); c["names"] += n
                t = t.replace("$%s_desc_details$\\n" % k, "")       # these stories quote the same missing event data
            t = re.sub(r'(?m)^ dqenj2xo:\d* ".*"$', ' dqenj2xo:0 "%s"' % ERASE[x], t)
            t = t.replace("§g%s§!" % OLD, "§g%s§!" % NEW)
            if p.name.startswith("dtp_gifts"):
                add = {"dtp_n_" + k: v[x] for k, v in NAMES.items()}
                for r in rows:
                    fx = lines(sm[r.key], minus)
                    add["dtp_g_e%d_tt" % r.i] = "§Y$dtp_g_entry%d$§!\\n%s\\n\\n$dtp_g_%s_tt$" % (
                        r.i, HEAD[x] + "\\n" + fx if fx else NONE[x], "native" if r.cat == 6 else "cap")
                t = t.rstrip("\n") + "\n" + "".join(' %s:0 "%s"\n' % q for q in add.items())
            if t != o: wr(p, t, True)
        stat[d.name] = c; assert c["repeal"] == 1 and c["names"] >= 60, (d.name, c)
        print(d.name, c)
    print("modifiers without a game name:", sorted(UNNAMED))
    print("rows without direct bonuses:", [r.key for r in rows if not lines(sm[r.key], "-")])
    for p in [M / "descriptor.mod", R / "dtp_toolpack.mod", R / "dtp_toolpack_uiod/descriptor.mod", R / "dtp_toolpack_uiod.mod"]:
        wr(p, once(rd(p), 'version="%s"' % OLD, 'version="%s"' % NEW))
    p = T / "test_native_icons.py"; wr(p, once(rd(p), "'%s' in labels['dqoi186k']" % OLD, "'%s' in labels['dqoi186k']" % NEW))
    p = R / "docs/MANUAL_ru.md"; s = rd(p)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % OLD, "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- «Быстрые выдачи»: у каждого из 394 игровых эффектов подсказка показывает, что он даёт.\n"
             "- «Модификаторы»: игровые модификаторы описаны строками «Что даёт», без служебных имён.\n"
             "- В списках «Что даёт» вредные увеличения (размер империи, получаемый урон, перезарядка) больше не зелёные.\n"
             "- Сенат: отмена четвёртого закона войны подписана верно — «Доктрина последнего средства».\n"
             "- Экспонаты и идеологические здания, чьи названия игра собирает из событий, получили обычные названия.\n" % (NEW, NEW))
    wr(p, s.replace("указана версия %s." % OLD, "указана версия %s." % NEW))
    p = R / "README.md"
    wr(p, once(rd(p), "- Standard and Compact window sizes; the UIOD patch is updated with every release.",
               "- This repository holds the Standard window size (1280×900 and up); the UIOD patch is updated with every release."))


def modkeys():
    ru = "\n".join(rd(p) for p in (M / "localisation/russian").rglob("*.yml")); en = "\n".join(rd(p) for p in (M / "localisation/english").rglob("*.yml"))
    k = {}; act = set()
    for a, b in re.findall(r"(?m)^ (\w+):\d* \"Game modifier '.+?' \((\w+)\)", en): k[a] = b
    for a, b in re.findall(r'(?m)^ (\w+):\d* "Active \((\w+)\)', en): k[a] = b; act.add(a)
    odd = [a for a in re.findall(r'(?m)^ (\w+):\d* "(?:Модификатор игры «|Действует: )', ru) if a not in k]
    print("game modifier texts", len(k), "active", len(act), "RU only", odd)
    return k, act


if __name__ == "__main__":
    MODKEY, ACTIVE = modkeys(); main(sys.argv[1])
