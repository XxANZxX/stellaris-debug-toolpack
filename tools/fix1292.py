#!/usr/bin/env python3
"""DTP 12.9.2. Run once on a 12.9.1 build, from the repository root:
    python3 -B tools/fix1292.py <game common folder> <game localisation folder>
What 12.9.1 did for civics, for every other game object in the mod: a tooltip that lacks something the game
files say about its object gets it - description, bonuses that were skipped, the game's own effect text.
Nothing already shown is rebuilt: the pass only adds, and drops a bonus line when the added game text repeats it.
"""
from pathlib import Path
import collections, re, sys
OLD, NEW = "12.9.1", "12.9.2"
T = Path(__file__).resolve().parent; R = T.parent; M = R / "dtp_toolpack"
sys.path.insert(0, str(T))
import fxdesc, fix1290
from fix1290 import rd, wr, once
E = fxdesc.E; get, getall = E.get, E.getall
u = lambda s: s.strip('"') if isinstance(s, str) else s

DIRS = ("buildings", "districts", "zones", "deposits", "colony_types", "technology", "edicts", "ascension_perks", "traits", "ethics",
        "governments/authorities", "relics", "resolutions", "armies", "static_modifiers", "anomalies", "archaeological_site_types", "planet_classes", "storm_types")
# block -> heading (Russian, English, Chinese); the first ten repeat the headings the leader tooltips already use
WHAT = ("Что даёт", "What it gives", "效果")
SCOPE = {"councilor_modifier": ("В совете", "On the council", "在议会中"), "self_modifier": ("Самому лидеру", "To the leader", "对领袖本人"),
         "modifier": ("Где назначен", "Where assigned", "所在岗位"), "planet_modifier": ("Планете губернатора", "Governor's planet", "总督所在星球"),
         "sector_modifier": ("Сектору", "Sector", "星区"), "fleet_modifier": ("Флоту", "Fleet", "舰队"), "army_modifier": ("Армиям", "Armies", "陆军"),
         "federation_modifier": ("Федерации", "Federation", "联邦"), "galcom_modifier": ("Галактическому сообществу", "Galactic Community", "银河议会"),
         "leader_modifier": ("Самому лидеру", "To the leader", "对领袖本人"),
         "advocate_modifier": ("Проводнику идеологии", "As an ideology advocate", "作为意识形态倡导者"),
         "background_planet_modifier": ("Родной колонии лидера", "Leader's background colony", "领袖出身的殖民地"),
         "country_modifier": ("Державе", "Empire", "帝国")}
DLCS = {"has_force_of_will_dlc": "Force of Will", "has_astral_planes_dlc": "Astral Planes", "has_first_contact_dlc": "First Contact", "has_grand_archive_dlc": "Grand Archive",
        "has_cosmic_storms_dlc": "Cosmic Storms", "has_biogenesis_dlc": "BioGenesis", "has_shroud_dlc": "Shadows of the Shroud", "has_ancrel": "Ancient Relics", "has_paragon_dlc": "Galactic Paragons"}
GEST, REG = ("коллективный разум", "gestalt", "格式塔意识"), ("обычная держава", "regular empire", "普通帝国")
NOM, NNOM = ("кочевая держава", "nomadic empire", "游牧帝国"), ("не кочевая держава", "non-nomadic empire", "非游牧帝国")
WILD, NWILD = ("дикая природа", "wilderness", "荒野"), ("не дикая природа", "not wilderness", "非荒野")
FACT = {"trait_is_gestalt_check": (GEST, REG), "is_gestalt": (GEST, REG), "trait_is_nomad_check": (NOM, NNOM), "is_nomadic": (NOM, NNOM),
        "trait_is_wilderness_check": (WILD, NWILD), "is_wilderness_empire": (WILD, NWILD),
        "trait_is_individual_machine_check": (("держава машин-личностей", "individualist machines", "个体主义机械"), ("не машины-личности", "not individualist machines", "非个体主义机械")),
        "trait_is_machine_check": (("машинный разум", "machine intelligence", "机械智能"), ("не машинный разум", "not a machine intelligence", "非机械智能")),
        "trait_is_hive_check": (("разум улья", "hive mind", "蜂巢思维"), ("не разум улья", "not a hive mind", "非蜂巢思维")),
        "is_robot_empire": (("держава роботов или машин", "robotic empire", "机械种族帝国"), ("не держава роботов", "not a robotic empire", "非机械种族帝国")),
        "is_lithoid_empire": (("держава литоидов", "lithoid empire", "石质种族帝国"), ("не литоиды", "not lithoid", "非石质种族")),
        "is_ruler": (("если это правитель", "as the ruler", "作为统治者"), ("если это не правитель", "when not the ruler", "非统治者")),
        "is_councilor": (("в совете", "on the council", "在内阁中"), ("вне совета", "not on the council", "不在内阁中")),
        "leader_can_govern": (("как губернатор", "as a governor", "作为总督"), None),
        "is_leader_in_storm": (("во время космической бури", "inside a cosmic storm", "处于宇宙风暴中"), ("вне бури", "outside a storm", "风暴之外")),
        "is_inside_storm": (("во время космической бури", "inside a cosmic storm", "处于宇宙风暴中"), ("вне бури", "outside a storm", "风暴之外")),
        "is_tankbound_empire": (("вид с чертой «$trait_tankbound$»", "species with $trait_tankbound$", "物种拥有“$trait_tankbound$”"), ("вид без черты «$trait_tankbound$»", "species without $trait_tankbound$", "物种没有“$trait_tankbound$”")),
        "is_galactic_community_member": (("член Галактического сообщества", "Galactic Community member", "银河共同体成员"), ("не член Галактического сообщества", "not a Galactic Community member", "非银河共同体成员")),
        "biologist_is_ranger_trigger": (("биологи работают рейнджерами", "biologists work as rangers", "生物学家担任护林员"), None),
        "has_ringworld_output_boost": (("мир-кольцо", "ringworld", "环形世界"), None),
        "industrial_jobs_are_catalytic_trigger": (("каталитическая металлургия (сплавы из пищи)", "catalytic processing (alloys from food)", "催化冶金（用食物制造合金）"), ("обычная металлургия", "ordinary metallurgy", "普通冶金")),
        "is_catalytic_empire": (("каталитическая металлургия (сплавы из пищи)", "catalytic processing (alloys from food)", "催化冶金（用食物制造合金）"), ("обычная металлургия", "ordinary metallurgy", "普通冶金")),
        "has_auto_modding_trait": (("есть население с чертой автомодификации", "pops with an auto-modding trait", "拥有自动改造特质的人口"), None),
        "is_artificial": (("искусственный мир", "artificial world", "人造世界"), ("не искусственный мир", "not an artificial world", "非人造世界")),
        "is_colony": (("колония", "colony", "殖民地"), ("не колония", "not a colony", "非殖民地")),
        "country_uses_bio_ships": (("биокорабли", "biological ships", "生物舰船"), ("обычные корабли", "mechanical ships", "机械舰船")),
        "is_currently_excavating_site": (("ведёт раскопки", "while excavating", "正在发掘"), ("не ведёт раскопки", "while not excavating", "未在发掘")),
        "has_galactic_custodian": (("в галактике есть хранитель", "there is a Galactic Custodian", "存在银河监管者"), None),
        "has_galactic_emperor": (("в галактике есть император", "there is a Galactic Emperor", "存在银河皇帝"), None),
        "is_immortal": (("бессмертный лидер", "immortal leader", "不朽的领袖"), ("смертный лидер", "mortal leader", "会衰老的领袖")),
        "is_transcendent_authority": (("трансцендентная власть", "transcendent authority", "超越政体"), None),
        "is_individual_machine": (("держава машин-личностей", "individualist machines", "个体主义机械"), ("не машины-личности", "not individualist machines", "非个体主义机械")),
        "is_military_arkship": (("военный ковчег", "military arkship", "军用方舟舰"), None), "is_civilian_arkship": (("гражданский ковчег", "civilian arkship", "民用方舟舰"), None),
        "is_science_arkship": (("научный ковчег", "science arkship", "科研方舟舰"), None),
        "has_knights_zone": (("на планете есть рыцари", "knights on the planet", "行星上有骑士"), ("на планете нет рыцарей", "no knights on the planet", "行星上没有骑士")),
        "is_hive_species": (("вид с разумом улья", "hive-minded species", "蜂巢思维物种"), None), "is_psionic_species": (("псионический вид", "psionic species", "灵能物种"), None),
        "planet_is_habitat_equivalent": (("на орбитальном поселении", "on a habitat", "在轨道居所上"), ("не орбитальное поселение", "not a habitat", "非轨道居所")),
        "planet_is_ecu_equivalent": (("на экуменополисе", "on an ecumenopolis", "在星球都市上"), ("не экуменополис", "not an ecumenopolis", "非星球都市")),
        "planet_is_ring_world_equivalent": (("на мире-кольце", "on a ringworld", "在环形世界上"), ("не мир-кольцо", "not a ringworld", "非环形世界")),
        "is_democratic_authority": (("демократия", "democratic", "民主政体"), ("не демократия", "not democratic", "非民主政体")), "is_oligarchic_authority": (("олигархия", "oligarchic", "寡头政体"), ("не олигархия", "not oligarchic", "非寡头政体")),
        "is_dictatorial_authority": (("диктатура", "dictatorial", "独裁政体"), ("не диктатура", "not dictatorial", "非独裁政体")), "is_imperial_authority": (("империя (наследная власть)", "imperial", "帝制政体"), ("не наследная власть", "not imperial", "非帝制政体")),
        "is_purity_authority": (("власть пути Чистоты", "Purity authority", "纯净政体"), None), "is_cloning_authority": (("власть пути Клонирования", "Cloning authority", "克隆政体"), None), "is_mutation_authority": (("власть пути Мутации", "Mutation authority", "变异政体"), None),
        "has_corporate_government": (("корпоративное правление", "corporate government", "企业政体"), None), "has_current_purge": (("на планете идёт геноцид", "a purge is under way", "正在进行清除"), None),
        "has_orbital_bombardment": (("планету бомбардируют", "under orbital bombardment", "遭受轨道轰炸"), None), "is_worker_coop_empire": (("рабочий кооператив", "worker cooperative", "工人合作社"), ("не рабочий кооператив", "not a worker cooperative", "非工人合作社")),
        "is_void_dweller_empire": (("происхождение «$origin_void_dwellers$»", "origin $origin_void_dwellers$", "起源“$origin_void_dwellers$”"), None),
        "is_infernal_empire": (("держава инферналов", "infernal empire", "炼狱种族帝国"), ("не инферналы", "not infernal", "非炼狱种族")), "is_livestock": (("вид на положении скота", "species kept as livestock", "物种被视为牲畜"), None),
        "has_foundry_designation": (("специализация — сплавы", "foundry designation", "铸造专精"), None), "has_factory_designation": (("специализация — товары", "factory designation", "工厂专精"), None),
        "has_finished_synthetic_ascension": (("завершён путь синтетиков", "synthetic ascension finished", "已完成合成飞升"), None), "is_corporeal_authority": (("телесная власть машин", "corporeal authority", "实体政体"), None),
        "has_psi_corps_tradition": (("есть традиция пси-корпуса", "has the Psi Corps tradition", "拥有灵能军团传统"), None), "is_crafter_empire": (("держава мастеров", "crafter empire", "工匠帝国"), ("не держава мастеров", "not a crafter empire", "非工匠帝国"))}
FALLEN = re.compile(r"is_fallen_empire|has_country_flag=fallen_empire_|is_primitive|is_country_type=(?!default)")
FE = ("FE",) * 3
CLASS = {"commander": ("командир", "commander", "指挥官"), "official": ("чиновник", "official", "官员"), "scientist": ("учёный", "scientist", "科学家")}
NAMED = {"has_active_tenet": ("принцип идеологии «%s»", "tenet %s", "信条“%s”"), "is_active_resolution": ("резолюция «%s»", "resolution %s", "决议“%s”"), "RES": ("резолюция «%s»", "resolution %s", "决议“%s”"),
         "zone": ("зона «%s»", "zone %s", "区划“%s”"), "has_civic": ("модель «%s»", "civic %s", "国策“%s”"), "has_valid_civic": ("модель «%s»", "civic %s", "国策“%s”"),
         "has_origin": ("происхождение «%s»", "origin %s", "起源“%s”"), "has_ascension_perk": ("перк «%s»", "perk %s", "飞升天赋“%s”"),
         "has_technology": ("технология «%s»", "technology %s", "科技“%s”"), "has_trait": ("черта «%s»", "trait %s", "特质“%s”"), "has_ethic": ("%s", "%s", "%s"),
         "has_building": ("здание «%s»", "building %s", "建筑“%s”"), "has_active_building": ("здание «%s» работает", "%s is active", "建筑“%s”运转中"),
         "has_starbase_building": ("на станции «%s»", "starbase with %s", "恒星基地拥有“%s”"),
         "is_planet_class": ("%s", "%s", "%s"), "has_deposit": ("особенность «%s»", "feature %s", "地貌“%s”"), "has_modifier": ("действует «%s»", "%s is active", "“%s”生效中"),
         "has_tradition": ("традиция «%s»", "tradition %s", "传统“%s”"), "has_active_tradition": ("традиция «%s»", "tradition %s", "传统“%s”"), "has_policy_flag": ("политика «%s»", "policy %s", "政策“%s”"),
         "has_authority": ("%s", "%s", "%s"), "has_edict": ("указ «%s»", "edict %s", "法令“%s”"), "has_federation_perk": ("перк федерации «%s»", "federation perk %s", "联邦特权“%s”")}
FLAG = {("has_planet_flag", "habitat"): ("орбитальное поселение", "habitat", "轨道居所"), ("uses_district_set", "nomad"): ("ковчег кочевников", "nomad arkship", "游牧方舟舰"),
        ("uses_district_set", "ring_world"): ("мир-кольцо", "ringworld", "环形世界"), ("uses_district_set", "habitat"): ("орбитальное поселение", "habitat", "轨道居所"),
        ("has_star_flag", "storm_system"): ("в системе бушует буря", "storm in the system", "星系内有风暴"), ("has_climate", "cold"): ("холодный климат", "cold climate", "寒冷气候"),
        ("has_climate", "wet"): ("влажный климат", "wet climate", "湿润气候"), ("has_climate", "dry"): ("сухой климат", "dry climate", "干旱气候"),
        ("is_archetype", "BIOLOGICAL"): ("биологический вид", "biological species", "生物物种")}
SKIP = {"exists", "is_scope_valid", "is_same_value", "always", "count", "text"}
SPECIAL = ("при особых условиях", "under special conditions", "特殊条件下")
NOT = ("нет: %s", "not: %s", "非：%s"); OR_ = (" или ", " or ", "或")
FORMS = ("§gПри вознесении может смениться на:§!", "§gAscension can change it to:§!", "§g飞升后可能变为：§!")
FXT = ("§gОсобые эффекты:§!", "§gSpecial effects:§!", "§g特殊效果：§!")
STAT = (("damage", ("Урон", "Damage", "伤害")), ("health", ("Прочность", "Health", "生命值")), ("morale", ("Боевой дух", "Morale", "士气")),
        ("morale_damage", ("Урон боевому духу", "Morale damage", "士气伤害")), ("collateral_damage", ("Сопутствующий ущерб", "Collateral damage", "附带伤害")), ("war_exhaustion", ("Усталость от войны при гибели", "War exhaustion when lost", "损失时的厌战度")))
BASE = ("§gСила (обычная армия = 100%):§!", "§gStrength (ordinary army = 100%):§!", "§g强度（普通陆军 = 100%）：§!")
RES = {"cost": ("§gСтоимость в игре:§!", "§gCost in the game:§!", "§g游戏内费用：§!"), "upkeep": ("§gСодержание в месяц:§!", "§gMonthly upkeep:§!", "§g每月维护费：§!")}
LEVEL = ("§gУровень аномалии:§! §Y%s§!", "§gAnomaly level:§! §Y%s§!", "§g异常等级：§! §Y%s§!"); STAGES = ("§gЭтапов раскопок:§! §Y%s§!", "§gExcavation stages:§! §Y%s§!", "§g发掘阶段：§! §Y%s§!")
GROWS = ("растёт в игре", "scales in the game", "随游戏变化")
# multipliers that are 1 in an ordinary game: the number is shown as it is
PLAIN = re.compile(r"transcended_psionic_multiplier|scripted_modifier_mult|storm_resistant_production_multiplier|storm_building_production_multiplier")
RIGHTS = """citizenship_full citizenship_slavery citizenship_purge living_standard_utopian living_standard_good living_standard_normal living_standard_academic_privilege
living_standard_stratified living_standard_decadent living_standard_subsistence living_standard_none military_service_full military_service_limited military_service_none slavery_normal
slavery_domestic slavery_military slavery_indentured slavery_livestock purge_normal purge_displacement purge_labor_camps purge_neutering purge_processing""".split()
NAMEFIX = {"cohesion_ethics_penalty_mult": "MOD_FEDERATION_COHESION_ETHICS_PENALTY_MULT", "ship_anomaly_research_speed_mult": "MOD_SHIP_ANOMALY_RESEARCH_SPEED"}
OWN = {"councilor_exp_gain": ("Опыт членов совета", "Councilor experience gain", "内阁成员经验获取"), "rare_tech_research_speed_mult": ("Скорость изучения редких технологий", "Rare technology research speed", "稀有科技研究速度"),
       "cohesion_add": ("Сплочённость федерации в месяц", "Monthly federation cohesion", "每月联邦凝聚力"), "ideological_reach_mult": ("Охват идеологии", "Ideological reach", "意识形态影响范围"),
       "country_storm_attraction_influence_add": ("Притяжение космических бурь", "Cosmic storm attraction", "宇宙风暴吸引"), "country_storm_repulsion_influence_add": ("Отталкивание космических бурь", "Cosmic storm repulsion", "宇宙风暴排斥"),
       "storm_attraction_field_modifier": ("Притяжение космических бурь", "Cosmic storm attraction", "宇宙风暴吸引"), "storm_repelling_field_modifier": ("Отталкивание космических бурь", "Cosmic storm repulsion", "宇宙风暴排斥"),
       "monthly_loyalty_from_organic_subjects": ("Верность органических подданных в месяц", "Monthly loyalty of organic subjects", "有机附庸每月忠诚度")}


# modifiers that are a share of the value whatever their size: 5 is +500%, not +5
SHARE = re.compile(r"(?:_mult|_habitability|habitability_(?:floor|ceil)_add|_hardening_add|_chance_add|(?:_chance|_armor|_shield|_assembly)_reduction)$", re.I)
MORE = ("§gи ещё условий: %d§!", "§gmore conditions: %d§!", "§g其他条件：%d§!")
LIMIT = 46                                                # lines of a tooltip that still fit a 1080p screen


def shape(B, height):
    """How to shorten a tooltip that does not fit: indexes of lines, so the answer holds for every language.
    Repeated bonuses go, a condition and its bonuses share a line, the narrowest conditions are only counted."""
    out = []; sec = 0; i = 0; seen = {}
    while i < len(B):
        if B[i].startswith("§g") or re.match(r"§H\$\w+\$§!$", B[i]): sec = i
        if re.match(r"§H.*[:：]§!$", B[i]):
            j = i + 1
            while j < len(B) and re.match(r"§[GR]", B[j]): j += 1
            if j > i + 1:
                g = seen.get((sec, B[i]))
                if g is None: g = seen[sec, B[i]] = ["group", i, []]; out.append(g)
                for q in range(i + 1, j):
                    if B[q] not in [B[z] for z in g[2]]: g[2].append(q)
                i = j; continue
        out.append(["line", i, None]); i += 1
    size = lambda: sum(max(1, -(-sum(height(q) for q in [i] + (ls or [])) // 62)) for t, i, ls in out)
    n = 0
    while size() > LIMIT:
        g = [q for q in out if q[0] == "group"]
        if len(g) < 6: break
        big = max(g, key=lambda q: (B[q[1]].count(",") + B[q[1]].count("«") + B[q[1]].count("$") // 2, q[1])); out.remove(big); n += 1
        last = max((i for i, q in enumerate(out) if q[0] == "group" and q[1] < big[1]), default=0)
        out[:] = [q for q in out if q[0] != "more"]; out.insert(max(i for i, q in enumerate(out) if q[0] == "group") + 1, ["more", n, None])
    return out


def main(common, vloc):
    E.INLINE_ROOT = common + "/inline_scripts"
    game = fxdesc.Game(common, vloc)
    V = {}
    for p in Path(vloc).rglob("*.yml"):
        t = p.read_text(encoding="utf-8-sig", errors="replace"); h = re.search(r"(?m)^\s*l_(\w+):", t)
        if h: V.setdefault(h[1], {}).update(re.findall(r'(?m)^\s*([\w.\-]+):\d*\s*"(.*)"', t))
    ALL = set(V["english"]) & set(V["russian"]) & set(V["simp_chinese"])       # a text another language lacks is given in English
    L = {}; WHERE = {}
    for d in sorted((M / "localisation").iterdir()):
        L[d.name] = {}
        for p in d.rglob("*.yml"):
            for k, v in re.findall(r'(?m)^ ([\w.\-]+):\d* "(.*)"$', rd(p)): L[d.name][k] = v; WHERE[d.name, k] = p
    OBJ = collections.defaultdict(dict)
    for d in DIRS:
        for sub in ("/*.txt", "/*/*.txt"):
            for k, (b, f) in E.top(common + "/" + d + sub).items():
                if isinstance(b, list): OBJ[k].setdefault(d, game.expand(b))
    for k, (b, f) in E.top(common + "/policies/*.txt").items():
        for o in getall(b, "option"):
            if get(o, "name"): OBJ[u(get(o, "name"))]["policy_option"] = o
        if k + "_desc" in ALL: OBJ[k].setdefault("policy", [])
        OBJ["policy_" + k].setdefault("policy", [])
    TRAD = {k: game.expand(b) for k, (b, f) in E.top(common + "/traditions/*.txt").items()}
    # ---------- names of modifiers
    low = {k.lower(): k for k in sorted(ALL) if k.isascii()}
    own = {k[8:]: k for k in L["russian"] if k.startswith("dtp_mod_")}; used = set()
    def name(m):
        q = m.lower()
        if m in OWN: used.add(m); return "dtp_mod_" + m
        if m in NAMEFIX: return NAMEFIX[m]
        if m in own: return own[m]
        for c in ("mod_" + q, q, "mod_country_" + q):
            if c in low and V["english"][low[c]].strip(): return low[c]
        return None
    unnamed = collections.Counter(); nosay = set()
    def val(m, v):
        pct = bool(SHARE.search(m)) or abs(v) < 5 and (m.endswith(("_mult", "pop_happiness", "_tolerance", "_speed", "_chance", "approval", "_perc", "exp_gain", "_attraction", "_weapon_damage", "_workforce", "_field_modifier"))
                              or (abs(v) < 1 and not m.endswith("_add"))) or m in ("country_storm_attraction_influence_add", "country_storm_repulsion_influence_add") or m.endswith("_hardening_add")
        bad = any(b in m for b in fix1290.UP) or fix1290.UP_BAD.match(m)
        return ("§G" if (v > 0) != bool(bad) else "§R") + (("%+g%%" % round(v * 100, 1)) if pct else "%+g" % round(v, 2))
    def mods(block):
        """[(modifier, number text)] of one modifier block, and whether its multiplier is a counter of the game"""
        mu = get(block, "mult"); k = 1; counter = False
        if mu is not None:
            n = game.num(mu) if isinstance(mu, str) else None
            if n is None: counter = not PLAIN.search(str(mu))
            else: k = n
        inner = get(block, "modifier"); out = []
        for m, o, v in block + (inner if isinstance(inner, list) else []):
            if not m or isinstance(v, list) or m in ("potential", "mult", "description", "custom_tooltip", "icon", "icon_frame", "show_only_custom_tooltip", "description_parameters") or "attunement" in m: continue
            n = game.num(v)
            if not n: continue
            if not name(m): unnamed[m] += 1; continue
            out.append((m, val(m, n * k)))
        return out, counter
    # ---------- conditions
    unknown = collections.Counter()
    def cond(nodes, neg=False):
        out = []
        for k, o, v in nodes:
            if k is None: continue
            k = k.rstrip("?")
            if not isinstance(v, list) and FALLEN.match("%s=%s" % (k, u(v))):
                if (u(v) != "no") != neg: out.append(FE)
                continue
            if isinstance(v, list):
                if k in ("NOT", "NOR", "NAND"): out += cond(v, not neg)
                elif k == "OR":
                    s = [q for q in dict.fromkeys(cond(v, neg)) if q != FE] or ([FE] if v and FE in cond(v, neg) else [])
                    if len(s) > 3: res = [q for q in s if q[1].startswith("resolution")]; s = [("действует нужная резолюция Сената", "a matching Senate resolution is active", "相关议会决议生效中")] if len(res) == len(s) else s[:3] + [SPECIAL]
                    if s: out.append(tuple(OR_[x].join(q[x] for q in s) for x in range(3)))
                elif k.startswith(("check_variable", "count_", "num_", "any_")) and k != "any_owned_pop_group": unknown[k] += 1; out.append(SPECIAL)
                else: out += cond(v, neg)
                continue
            v = u(v)
            if k in SKIP or k.startswith("exists"): continue
            c = None
            if k in FACT and v in ("yes", "no"): c = FACT[k][(v == "no") != neg]
            elif k in DLCS and v in ("yes", "no"): c = tuple(q % DLCS[k] for q in (("дополнение %s", "%s DLC", "%s DLC") if (v == "yes") != neg else ("без дополнения %s", "without the %s DLC", "没有 %s DLC")))
            elif k == "leader_class" and v in CLASS and not neg: c = CLASS[v]
            elif k == "has_planetary_ascension_tier": c = tuple(q % v for q in ("уровень возвышения планеты %s", "planetary ascension tier %s", "行星飞升等级%s"))
            elif k == "capital_tier": c = tuple(q % v for q in ("столичное здание уровня %s", "capital building tier %s", "首府建筑等级%s"))
            elif k == "has_sector_type" and v == "core_sector": c = ("центральный сектор", "core sector", "核心星区")
            elif (k, v) in FLAG: c = FLAG[k, v]; c = tuple(NOT[x] % c[x] for x in range(3)) if neg else c
            elif k in NAMED:
                key = v if v in ALL else None
                m = re.match(r"tr_(\w+?)_(finish|adopt)", v)
                if k in ("has_tradition", "has_active_tradition") and m and "tradition_" + m[1] in ALL:
                    t = "$tradition_%s$" % m[1]
                    c = (("завершено дерево «%s»", "%s tree finished", "传统树“%s”已完成") if m[2] == "finish" else ("открыто дерево «%s»", "%s tree adopted", "传统树“%s”已采用")); c = tuple(q % t for q in c)
                elif k == "has_edict": key = next((q for q in ("edict_" + v, v) if q in ALL), None)
                if key and not c: c = tuple(q % ("$%s$" % key) for q in NAMED[k])
                if c and neg: c = tuple(NOT[x] % c[x] for x in range(3))
            elif k in fxdesc._BOOL and v in ("yes", "no") and fxdesc._BOOL[k]:
                w = fxdesc._BOOL[k]; c = w if (v == "yes") != neg else ("не " + w[0], "not " + w[1], "非" + w[2])
            if c is None: unknown[k + "=" + str(v)] += 1; c = SPECIAL
            out.append(c)
        return out
    def label(nodes):
        c = list(dict.fromkeys(cond(nodes or [])))
        if FE in c: return (FE,)                                             # fallen or primitive empires only
        three = [FACT[q][1] for q in ("planet_is_habitat_equivalent", "planet_is_ecu_equivalent", "planet_is_ring_world_equivalent")]
        if all(q in c for q in three): c = [q for q in c if q not in three] + [("на обычной планете", "on an ordinary planet", "在普通行星上")]
        if SPECIAL in c: c = [q for q in c if q != SPECIAL] + [SPECIAL]
        return tuple(c)
    def head(c, x):
        s = ("、" if x == 2 else ", ").join(q[x] for q in c); return "§H%s%s§!" % (s[:1].upper() + s[1:], "：" if x == 2 else ":")
    # ---------- texts of the game
    def plain(s, lang, n=0): return re.sub(r"\$([\w.]+)(\|[^$]*)?\$", lambda q: plain(V[lang].get(q[1], ""), lang, n + 1) if n < 6 else "", s)
    skipped = collections.Counter()
    def ok(key):
        """the text exists in every language and does not need data of a particular planet, leader or event"""
        key = u(key)
        if not isinstance(key, str) or key not in ALL: return False
        for lang in V:
            if key not in V[lang]: continue
            s = plain(V[lang][key], lang)
            if not re.sub(r"§.|\\n|\s", "", s): return False
            for q in re.findall(r"\[(?!')([^\]]*)\]", s):
                a = re.split(r"[.:&]", q)
                if len(a) > 1 and "." in q and a[0] != "global_event_country" and "job_" + a[0] not in ALL and a[0] not in ALL and q != "Root.GetName": skipped[key] += 1; return False
        return True
    def when(t):
        """triggered text -> (key, condition) ; None if the game hides it"""
        if isinstance(t, str): return (u(t), ())
        k = get(t, "text") or get(t, "success_text"); g = get(t, "trigger")
        return (u(k), label(g) if isinstance(g, list) else ()) if k else None
    def texts(d, b):
        out = []; full = False
        for k, o, v in b:
            if k == "custom_tooltip": q = when(v); full = full or bool(q and ok(q[0]) and not q[1] and d in ("traits", "ascension_perks", "edicts"))
            elif k == "custom_tooltip_with_modifiers": q = when(v)
            elif k == "triggered_desc" and isinstance(v, list): q = when(v)
            elif k and k.endswith("modifier") and isinstance(v, list) and k != "weight_modifier":
                p = get(v, "potential"); c = label(p) if isinstance(p, list) else ()
                for z in ("custom_tooltip", "description"):
                    for w in getall(v, z):
                        r = when(w)
                        if r: out.append((r[0], c + r[1]))
                inner = get(v, "modifier")
                if isinstance(inner, list): out += [(when(w)[0], c) for w in getall(inner, "custom_tooltip") if when(w)]
                continue
            elif k in ("on_enabled", "effect", "on_cleared", "on_built") and isinstance(v, list): out += acts(v); continue
            elif k == "tags" and d in ("ethics", "governments/authorities"):
                out += [(u(t), ()) for _, _, t in v if u(t) not in ("NEW_LINE", "ETHIC_GESTALT_CONSCIOUSNESS_NO_TUTORIAL")]; continue
            else: continue
            if q: out.append(q)
        return [q for q in dict.fromkeys(out) if q[0] and ok(q[0])], full
    def acts(nodes, c=(), depth=0):
        out = []
        for k, o, v in nodes:
            if k == "custom_tooltip":
                q = when(v)
                if q: out.append((q[0], c + q[1]))
            elif k in ("if", "else_if") and depth < 3: out += acts([q for q in v if q[0] != "limit"], c + label(get(v, "limit") or []), depth + 1)
            elif k == "else" and depth < 3: out += acts(v, c + (("иначе", "otherwise", "否则"),), depth + 1)
        return out
    stat = collections.defaultdict(collections.Counter); size = []
    changed = 0; PLAN = {}
    ROM = {"I": "", "II": "_2", "III": "_3", "IV": "_4", "V": "_5"}
    edicts = {("edict_" + k): k for k in OBJ if "edicts" in OBJ[k]}
    from gifts70 import catalog
    ROWS = {q.i: q.key for q in catalog(M) if q.cat >= 6}
    HEADRE = re.compile(r"§Y\$(\w+)\$( [IVX]+)?§!((?:  §g\((?:(?!§!).)*\)§!)?)")
    for key, ru in L["russian"].items():
        m = HEADRE.match(ru)
        if not m: continue
        n0 = re.sub(r"^dtp_(?:fx|n)_", "", m[1]); n = n0 + ROM[(m[2] or " I").strip()]
        n = n if n in OBJ else (edicts.get(n) or (n0 if n0 in OBJ else None))
        if m[1].startswith("dtp_g_entry"): n = ROWS.get(int(m[1][11:])); n0 = n or n0
        plan = PLAN[key] = {"desc": None, "drop": set(), "add": [], "text": [], "extra": []}
        shown = set(re.findall(r"\$([\w.]+)\$", ru))
        if m[1] in shown and m[1].startswith("tradition_"):                                # a tree: texts of the traditions that carry one
            plan["trad"] = True
        if n is None: 
            if not plan.get("trad"): nosay.add(m[1])
            continue
        obj = OBJ[n]; order = [d for d in obj if d != "static_modifiers"] + [d for d in obj if d == "static_modifiers"]; d = order[0]; b = obj[d]
        # description
        for c in (get(b, "desc") if d in ("anomalies", "archaeological_site_types") else None, n0 + "_desc", n + "_desc", n0 + "_DESC"):
            if isinstance(c, str) and ok(c):
                c = u(c)
                if c not in shown and not any(s.endswith(("_desc", "_DESC")) and s in ru[:len(m[0]) + 90] for s in shown): plan["desc"] = c
                break
        # texts
        tx, full = texts(d, b); tx = [q for q in tx if q[0] not in shown and q[0] != plan["desc"]]
        if d == "technology":
            pd = get(b, "prereqfor_desc")
        # a text that only repeats the description
        base = plain(V["english"].get(n0 + "_desc", ""), "english")
        tx = [q for q in tx if plain(V["english"][q[0]], "english").strip() != base.strip()]
        plan["text"] = tx
        said = " ".join(plain(V["english"][q[0]], "english") + " $" + " $".join(re.findall(r"\$([\w.]+)\$", V["english"][q[0]])) for q in tx).lower().replace("–", "-")
        said = re.sub(r"§.", "", said)
        def repeats(ref, num):
            nm = re.sub(r"§.|£\w+£", "", plain(V["english"].get(ref, ref), "english")).strip().lower()
            return bool(said) and (("$" + ref.lower()) in said or (nm and nm in said)) and re.search(r"(?<![\d.])%s(?![\d.]*\d)" % re.escape(num.lstrip("+-−").rstrip("%")), said)
        if said:
            for g, num, ref in re.findall(r"(§[GR])([+−-][\d.]+%?)§! \$([\w.]+)\$", ru):
                if repeats(ref, num): plan["drop"].add((num.replace("−", "-"), ref))
        # bonuses
        lead = d == "traits" and ("leader_class" in {q[0] for q in b} or n.startswith(("leader_trait", "subclass", "trait_ruler", "gestalt_trait")) or bool(re.search(r"§gВ совете|§gСамому лидеру|§gГде назначен", ru)))
        have = {}; cur = None                                    # condition heading -> modifiers already listed under it
        for line in ru.split("\\n"):
            if line.startswith("§H") and line.endswith("§!"): cur = line
            elif line.startswith("§g"): cur = None
            for r in re.findall(r"^§[GR][^$]*\$([\w.]+)\$", line): have.setdefault(cur, set()).add(r.lower())
        anyh = set().union(*have.values()) if have else set()
        if d in ("resolutions", "anomalies", "relics", "archaeological_site_types", "armies", "policy") : blocks = []
        else: blocks = [q for q in b if q[0] and q[0].endswith("modifier") and q[0] not in ("weight_modifier", "relay_network_modifier") and isinstance(q[2], list)]
        for k, o, v in blocks:
            ms, counter = mods(v)
            if not ms or full: continue
            k2 = re.sub("^triggered_", "", k); p = get(v, "potential"); c = label(p) if isinstance(p, list) else ()
            if lead:
                sc = SCOPE.get(k2)
                if sc is None: unknown["scope " + k] += 1; continue
                if not k.startswith("triggered_"): ms = [q for q in ms if name(q[0]).lower() not in anyh and "mod_" + q[0].lower() not in anyh]
            else:
                sc = None
                if k == "habitat_modifier": c = (FLAG["has_planet_flag", "habitat"],) + c
                old = fxdesc.cond_label(p, game.has_loc) if isinstance(p, list) and k.startswith("triggered_") else None
                if old and old[0] == "FE": continue
                if old and old[0] != "?": was = have.get("§H%s:§!" % (old[0][:1].upper() + old[0][1:]), set())
                elif old: was = have.get("§HПри особых условиях:§!", set()) if c else anyh
                else: was = anyh
                if k == "habitat_modifier": was = have.get(head(c, 0), set())
                ms = [q for q in ms if name(q[0]).lower() not in was and "mod_country_" + q[0].lower() not in was]
            ms = [q for q in ms if not repeats(name(q[0]), re.sub("^§.", "", q[1]))]
            if ms: plan["add"].append((sc, c, [(name(a), w) for a, w in ms], counter))
        # one heading per scope and condition, one line per modifier
        g = {}; plan["text"] = [q for q in plan["text"] if FE not in q[1]]
        for sc, c, ms, counter in plan["add"]:
            if FE in c: continue
            t = g.setdefault((sc, c), [])
            for q in ms:
                if (q, counter) not in t: t.append((q, counter))
        def merge(t):
            w = {}
            for (a, v), cn in t: w.setdefault(a, ([], []))[0].append(v); w[a][1].append(cn)
            return [((a, "§! / ".join(dict.fromkeys(v))), any(cn)) for a, (v, cn) in w.items()]
        for sc in {a for a, _ in g}:                             # the same bonus under a dozen conditions: its values in one line
            many = [q for q in g if q[0] == sc and q[1]]
            if lead and len(many) > 12 and len({a for q in many for (a, _), _ in g[q]}) <= 2:
                t = [z for q in many for z in g.pop(q)]; g[sc, (SPECIAL,)] = t
        plan["add"] = [(sc, c, merge(t)) for (sc, c), t in g.items()]
        # special cards
        if d == "armies":
            rows = [(nm, game.num(get(b, s))) for s, nm in STAT if get(b, s) and game.num(get(b, s)) is not None]
            plan["extra"].append(("stats", rows))
            for kind in ("cost", "upkeep"):
                r = game.resources(b).get(kind) or []; q = [v for c, v in r if c is None] or [v for c, v in r][:1]
                q = [(a, z) for v in q for a, z in v if a in ALL]
                if q: plan["extra"].append((kind, q))
        if d == "anomalies":
            lv = get(b, "level"); lv = lv if isinstance(lv, str) else None
            if lv and game.num(lv): plan["extra"].append(("level", "%g" % game.num(lv)))
        if d == "archaeological_site_types":
            s = get(b, "stages")
            if isinstance(s, str) and game.num(s): plan["extra"].append(("stages", "%g" % game.num(s)))
        if d == "governments/authorities":
            f = list(dict.fromkeys(u(get(s, "name")) for s in getall(b, "advanced_authority_swap"))); f = [q for q in f if q in ALL]
            if f: plan["extra"].append(("forms", f))
        if plan["desc"]: stat[d]["description"] += 1
        if tx: stat[d]["game text"] += 1
        if plan["add"]: stat[d]["bonuses"] += 1
        if plan["extra"]: stat[d]["other"] += 1
        stat[d]["tooltips"] += 1
    # trees of traditions
    trees = {}
    for key, pl in PLAN.items():
        if not pl.get("trad"): continue
        ru = L["russian"][key]; tree = HEADRE.match(ru)[1][len("tradition_"):]
        rows = []
        for k, b in TRAD.items():
            if not re.match(r"tr_%s_" % tree, k): continue
            t, _ = texts("traditions", b); t = [q for q in t if q[0] not in ru]
            other = ("иначе", "otherwise", "否则")
            if any(q[1] and other not in q[1] for q in t): t = [q for q in t if other not in q[1]]      # the version for a game without the DLC says the same
            sec = re.search(r"§H\$%s\$§!(.*?)(?:§H\$tr_|\\n\\n|$)" % k, ru); part = re.search(r"_(adopt|finish)$", k)
            if part: sec = re.search({"adopt": r"§gПринятие дерева:§!(.*?)\\n\\n", "finish": r"§gЗавершение дерева:§!(.*?)\\n\\n"}[part[1]], ru)
            miss = []
            if not (t and (any(q[0] == "custom_tooltip" for q in b) or any("@" in plain(V["english"][q[0]], "english") for q in t))):
                for z, _, v in b:
                    if z in ("modifier", "triggered_modifier") and isinstance(v, list):
                        ms, cn = mods(v); ms = [((name(a), w), cn) for a, w in ms if name(a).lower() not in (sec[1] if sec else "").lower()]
                        pt = get(v, "potential")
                        if ms and FE not in (label(pt) if isinstance(pt, list) else ()): miss.append((label(pt) if isinstance(pt, list) else (), ms))
            if t or miss: rows.append((k, t, miss))
        trees[key] = rows
    # (tooltips that do not fit the screen are shortened after all languages are composed)
    TREE = {"adopt": ("§gПринятие дерева:§!", "§gAdopting the tree:§!", "§g采纳传统树：§!"), "finish": ("§gЗавершение дерева:§!", "§gFinishing the tree:§!", "§g完成传统树：§!")}; MISSED = []
    # ---------- rights of a species: the game explains each option
    rights = [k for k, v in L["russian"].items() if re.match(r"(?:Гражданство|Уровень жизни|Военная служба|Рабство|Чистка) выбранного вида \(выше\)", v)]
    assert len(rights) == len(RIGHTS), rights
    # ---------- writing
    out = {}; LINES = {}; SHAPES = {}; RIGHT_X = {}
    for lang, D in sorted(L.items(), key=lambda q: q[0] != "russian"):
        if lang != "russian" and not SHAPES:
            for (_, key), (h, B, tail) in LINES.items():
                size = lambda i: len(re.sub(r"§.|\$\$|£\w+£", "", plain(B[i], "russian")))
                full = "\n".join([h] + B + [tail]).replace("\\n", "\n")
                if sum(max(1, -(-len(re.sub(r"§.", "", q)) // 62)) for q in plain(full, "russian").replace("\\n", "\n").split("\n")) > LIMIT: SHAPES[key] = shape(B, size)
        x = {"russian": 0, "simp_chinese": 2}.get(lang, 1); minus = "−" if x == 0 else "-"
        num = lambda s: s.replace("-", minus)
        colon = "：" if x == 2 else ":"
        W = lambda h: "§g%s%s§!" % (h[x], colon)
        def rows(c, t): return ([head(c, x)] if c else []) + ["%s§! $%s$%s" % (num(w), a, " §g(%s)§!" % GROWS[x] if cn else "") for (a, w), cn in t]
        for key, pl in PLAN.items():
            s = D[key]; h = s.split("\\n")[0]; rest = s[len(h):]
            if "\\n\\n" in rest: body, tail = rest.rsplit("\\n\\n", 1); tail = "\\n\\n" + tail
            else: body, tail = rest, ""
            B = [q for q in body.split("\\n")] if body else [""]
            assert B[0] == "", (lang, key, s[:120])
            B = B[1:]
            while B and not B[-1]: B.pop()
            if pl["desc"]: B.insert(0, "$%s$" % pl["desc"])
            if pl["drop"]:
                B = [q for q in B if not ((z := re.match(r"§[GR]([+−-][\d.]+%?)§! \$([\w.]+)\$$", q)) and (z[1].replace("−", "-"), z[2]) in pl["drop"])]
                # a heading left without lines goes too
                keep = []
                for i, q in enumerate(B):
                    nx = B[i + 1] if i + 1 < len(B) else ""
                    if q.startswith("§H") and q.endswith("§!") and not re.match(r"§[GR]|\$|£", nx): continue
                    keep.append(q)
                B = keep; keep = []
                for i, q in enumerate(B):
                    nx = B[i + 1] if i + 1 < len(B) else ""
                    if q.startswith("§g") and q.endswith((":§!", "：§!")) and (not nx or nx.startswith("§g")): continue
                    keep.append(q)
                B = keep
            for sc, c, t in pl["add"]:
                r = rows(c, t); H = W(sc) if sc else None
                if sc is None:
                    a = next((i for i, q in enumerate(B) if q == W(WHAT)), None)
                    if a is None: a = 0 if B and re.match(r"\$[\w.]+\$$", B[0]) else -1
                else:
                    a = next((i for i, q in enumerate(B) if q == H), None)
                    if a is None: B += [H]; a = len(B) - 1
                e = a + 1
                if c:
                    while e < len(B) and not B[e].startswith("§g"):
                        if B[e] == r[0]:                       # the condition already has a heading here
                            r = r[1:]; e += 1
                            while e < len(B) and re.match(r"§[GR]", B[e]): e += 1
                            break
                        e += 1
                else:
                    while e < len(B) and re.match(r"§[GR]", B[e]): e += 1
                B[e:e] = r
            if pl["text"]:
                B += [""] if B else []; B.append(FXT[x]); last = ()
                for k, c in sorted(pl["text"], key=lambda q: bool(q[1])):
                    if c and c != last: B.append(head(c, x))
                    last = c; B.append("$%s$" % k)
            for e in pl["extra"]:
                if e[0] == "stats":
                    B += [""] if B else []; B.append(BASE[x]); B += ["%s%s%s§Y%g%%§!" % (nm[x], colon, "" if x == 2 else " ", round(v * 100)) for nm, v in e[1]]
                elif e[0] in RES: B.append(RES[e[0]][x]); B.append("   ".join("£%s£ %s%g§!" % (a, "§Y" if e[0] == "cost" else "§R", v) for a, v in e[1]))
                elif e[0] == "level": B.append(LEVEL[x] % e[1])
                elif e[0] == "stages": B.append(STAGES[x] % e[1])
                elif e[0] == "forms": B += ["", FORMS[x], ("、" if x == 2 else ", ").join("$%s$" % q for q in e[1])]
            for k, t, miss in trees.get(key, []):
                part = re.search(r"_(adopt|finish)$", k)
                H = TREE[part[1]][x] if part else "§H$%s$§!" % k; a = next((i for i, q in enumerate(B) if q == H), None)
                r = [y for q, c in t for y in ([head(c, x)] if c else []) + ["$%s$" % q]]
                extra = [y for c, ms in miss for y in rows(c, ms)]
                if not t:
                    if a is None:
                        if part: MISSED.append((k, extra)); continue
                        a = next((i - 1 for i, q in enumerate(B) if q == TREE["finish"][x]), len(B)); B[a:a] = [H] + extra; continue
                    e = a + 1
                    while e < len(B) and re.match(r"§[GR]", B[e]): e += 1
                    if any(c for c, _ in miss):
                        while e < len(B) and B[e] and not B[e].startswith(("§H$tr_", "§g")): e += 1
                    B[e:e] = extra; continue
                if a is None:
                    a = next((i - 1 for i, q in enumerate(B) if q == TREE["finish"][x]), len(B)); a = a if part is None else next((i for i, q in enumerate(B) if q == "" and i > 1), len(B))
                    if part: continue
                    B[a:a] = [H] + r
                else:
                    e = a + 1
                    while e < len(B) and re.match(r"§[GR]", B[e]): e += 1
                    B[a + 1:e] = r                                # the game text names the same numbers
            if lang == "russian" or key in SHAPES: LINES[lang, key] = (h, B, tail); continue
            new = h + ("\\n" + "\\n".join(B) if B else "") + tail
            if new != s: out[lang, key] = new
        RIGHT_X[lang] = x
        for key, n in zip(rights, RIGHTS):
            assert n + "_tooltip" in ALL and "\\n\\n" not in D[key], n
            a, _, b = D[key].partition("\\n"); out[lang, key] = a + "\\n$%s_tooltip$" % n + ("\\n" + b if b else "")
    for (lang, key), (h, B, tail) in LINES.items():
        x = RIGHT_X[lang]
        if key in SHAPES:
            assert len(B) == len(LINES["russian", key][1]), (lang, key)
            B = [MORE[x] % i if t == "more" else B[i] if ls is None else B[i] + ("" if x == 2 else " ") + (("，" if x == 2 else ", ").join(B[q] for q in ls)) for t, i, ls in SHAPES[key]]
        new = h + ("\\n" + "\\n".join(B) if B else "") + tail
        if new != L[lang][key]: out[lang, key] = new
    lack = collections.Counter()
    for (lang, key), v in list(out.items()):
        def eng(q, n=0):
            if (q[1] in V[lang] and not n) or q[1] in L[lang] or (q[1] in V[lang] and "dtp_n_" + q[1] not in L[lang]) or q[1] not in V["english"] or n > 4: return q[0]
            if "dtp_n_" + q[1] in L[lang]: return "$dtp_n_%s$" % q[1]
            lack[lang, q[1]] += 1; return re.sub(r"\$([\w.]+)\$", lambda z: eng(z, n + 1), V["english"][q[1]])
        out[lang, key] = re.sub(r"\$([\w.]+)\$", eng, v)
    print("given in English because the game lacks the text:", len(lack), collections.Counter(a for a, b in lack))
    print("shortened:", len(SHAPES), "| tradition bonuses without a place:", MISSED[:8])
    for d in sorted((M / "localisation").iterdir()):
        for p in d.rglob("*.yml"):
            t = o = rd(p)
            t = re.sub(r'(?m)^ ([\w.\-]+):(\d*) "(.*)"$', lambda q: ' %s:%s "%s"' % (q[1], q[2], out[d.name, q[1]]) if (d.name, q[1]) in out else q[0], t)
            t = re.sub(r"(§[GR])([+−-])([\d.]+)§! \$(\w+)\$", lambda q: "%s%s%g%%§! $%s$" % (q[1], q[2], round(float(q[3]) * 100, 1), q[4]) if SHARE.search(q[4]) else q[0], t)
            t = t.replace("§g%s§!" % OLD, "§g%s§!" % NEW)
            if p.name.startswith("dtp_gifts"):
                x = {"russian": 0, "simp_chinese": 2}.get(d.name, 1)
                t = t.rstrip("\n") + "\n" + "".join(' dtp_mod_%s:0 "%s"\n' % (k, OWN[k][x]) for k in sorted(used))
            if t != o: wr(p, t, True)
    for d, c in stat.items(): print(d, dict(c))
    print("changed per language", collections.Counter(a for a, b in out)); print("trees", sum(map(len, trees.values())))
    print("unnamed", dict(unnamed)); print("texts that need event data", len(skipped)); print("no game object:", len(nosay), sorted(nosay)[:40])
    print("conditions called special:", unknown.most_common(130))
    import json                                               # names of modifiers added to the game after the list was made
    p = T / "i18n/game_modloc_keys.json"; j = json.loads(rd(p)); more = sorted(k for k in ALL if k.lower().startswith("mod_") and k not in set(j))
    wr(p, "[\n" + ",\n".join(json.dumps(q, ensure_ascii=False) for q in sorted(j + more)) + "\n]\n"); print("new modifier names in the list:", len(more))
    for p in [M / "descriptor.mod", R / "dtp_toolpack.mod", R / "dtp_toolpack_uiod/descriptor.mod", R / "dtp_toolpack_uiod.mod"]:
        wr(p, once(rd(p), 'version="%s"' % OLD, 'version="%s"' % NEW))
    p = T / "test_native_icons.py"; wr(p, once(rd(p), "'%s' in labels['dqoi186k']" % OLD, "'%s' in labels['dqoi186k']" % NEW))
    p = R / "docs/MANUAL_ru.md"; s = rd(p)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % OLD, "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- Подсказки всех разделов дополнены по файлам игры: описания (политики, армии, зоны, модификаторы планет, аномалии), пропущенные бонусы "
             "(прежде всего у черт лидеров) и «Особые эффекты» — текстом самой игры.\n"
             "- Армии: сила, стоимость и содержание. Аномалии: уровень. Раскопки: число этапов. Форма правления: во что она превращается при вознесении.\n" % (NEW, NEW))
    wr(p, s.replace("указана версия %s." % OLD, "указана версия %s." % NEW))


if __name__ == "__main__": main(*sys.argv[1:3])
