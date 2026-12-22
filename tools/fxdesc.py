# -*- coding: utf-8 -*-
"""12.1.6: «что это даёт» — описание объектов игры для подсказок DTP, собранное из файлов самой игры.

Из блока объекта (реликвия, экспонат, резолюция, здание, район, залежь, специализация колонии, цивик…) достаём:
  * бонусы — постоянные и при условиях (triggered_*: условие переводится в короткую подпись: «литоиды», «$цивик$»…);
    резолюции и т. п. ссылаются на статичные модификаторы игры по имени (имя = 1) — раскрываем их содержимое;
  * ресурсы — стоимость, содержание, производство (в том числе «только при условии»);
  * действия (активный эффект реликвии, эффект резолюции): тексты игры (custom_tooltip), модификаторы на срок,
    разовые ресурсы, доля месячного дохода. Скрытые части (hidden_effect) игра не показывает — и мы не показываем.
Модуль ничего не пишет: только данные. Текст подсказок собирает editor3.py (FXT)."""
import os, re, glob
import eddata as E

_NUM = re.compile(r"^[+-]?\d+(?:\.\d+)?$")

class Game:
    def __init__(self, vc, vloc=None):
        self.vc = vc
        self.smods = {}
        for k, (b, f) in E.top(os.path.join(vc, "static_modifiers/*.txt")).items():
            self.smods[k] = self._flat(b)
        self.loc = {"russian": {}, "english": {}}
        if vloc:
            for lang in self.loc:
                for f in glob.glob(os.path.join(vloc, lang, "**", "*.yml"), recursive=True):
                    for m in re.finditer(r'^\s+([\w.\-]+):\d*\s+"(.*)"[ \t]*(?:#.*)?$', open(f, encoding="utf-8-sig", errors="replace").read(), re.M):
                        self.loc[lang][m.group(1)] = m.group(2)
        self._il_cache = {}

    # ---------- числа и модификаторы
    def num(self, v):
        if not isinstance(v, str): return None
        r = E.resolve(v, self.vc)
        if r is None or not _NUM.match(r.strip()): return None
        return float(r)
    def _flat(self, b):
        out = []
        for k, op, v in b:
            if not k or isinstance(v, list) or k in ("icon", "icon_frame", "description", "custom_tooltip", "mult", "potential"): continue
            n = self.num(v)
            if n is not None: out.append((k, n))
        return out
    def has_loc(self, key): return key in self.loc["russian"] or key in self.loc["english"]

    # ---------- вложенные inline_script (на любом уровне) — как в игре
    def expand(self, nodes):
        out = []
        for k, op, v in nodes:
            if k == "inline_script":
                args, path = {}, None
                if isinstance(v, list):
                    for kk, _o, vv in v:
                        if kk == "script": path = vv.strip('"')
                        elif kk and isinstance(vv, str): args[kk] = vv.strip('"')
                else: path = v.strip('"')
                f = os.path.join(E.INLINE_ROOT or "", (path or "") + ".txt")
                if path and os.path.exists(f):
                    body = re.sub(r"#[^\n]*", "", open(f, encoding="utf-8-sig", errors="ignore").read())
                    for _ in range(3):
                        body = re.sub(r"\[\[(!?)(\w+)\]([^\[\]]*)\]", lambda mm: mm.group(3) if ((mm.group(2) in args) != bool(mm.group(1))) else "", body)
                    body = re.sub(r"\$(\w+)\|([^$]*)\$", lambda mm: args.get(mm.group(1), mm.group(2)), body)
                    body = re.sub(r"\$(\w+)\$", lambda mm: args.get(mm.group(1), mm.group(0)), body)
                    out.extend(self.expand(E.parse(body)))
                continue
            out.append((k, op, self.expand(v) if isinstance(v, list) else v))
        return out

    # ---------- бонусы: [(условие | None, [(модификатор, число)], масштаб_растёт)]
    def groups(self, b, keys=("modifier", "country_modifier", "planet_modifier", "pop_modifier", "triggered_modifier",
                              "triggered_country_modifier", "triggered_planet_modifier", "triggered_pop_modifier",
                              "triggered_planet_pop_group_modifier", "triggered_pop_group_modifier", "pop_group_modifier", "planet_pop_group_modifier"), static_refs=False):
        b = self.expand(b); out = []
        for key in keys:
            for blk in E.getall(b, key):
                if not isinstance(blk, list): continue
                cond = E.get(blk, "potential") if key.startswith("triggered_") else None
                if isinstance(cond, list) and all(k_ in ("always", None) and v_ in ("yes", "optimize_memory") for k_, _o, v_ in cond): cond = None   # always = yes
                scaled = E.get(blk, "mult") is not None and self.num(E.get(blk, "mult")) is None
                mods = []
                inner = E.get(blk, "modifier")
                src = blk + (inner if isinstance(inner, list) else [])
                for k, op, v in src:
                    if not k or isinstance(v, list) or k in ("potential", "mult", "description", "custom_tooltip", "icon"): continue
                    n = self.num(v)
                    if n is None: continue
                    if static_refs and k in self.smods:            # резолюции: «имя статичного модификатора = множитель»
                        mods += [(mk, mv * n) for mk, mv in self.smods[k]]
                    else: mods.append((k, n))
                if mods: out.append((cond if isinstance(cond, list) and cond else None, mods, scaled))
        return out

    # ---------- ресурсы: {"cost"|"upkeep"|"produces": [(условие | None, [(ресурс, число)])]}
    def resources(self, b):
        b = self.expand(b); r = E.get(b, "resources"); out = {}
        if not isinstance(r, list): return out
        for kind in ("cost", "upkeep", "produces"):
            for blk in E.getall(r, kind):
                if not isinstance(blk, list): continue
                trig = E.get(blk, "trigger")
                vals = [(k, self.num(v)) for k, op, v in blk if k and not isinstance(v, list) and k not in ("trigger", "mult", "multiplier")]
                vals = [(k, n) for k, n in vals if n]
                if vals: out.setdefault(kind, []).append((trig if isinstance(trig, list) and trig else None, vals))
        return out

    # ---------- действия: [("tt", ключ) | ("mod", имя, дни|None) | ("res", ресурс, число) | ("mres", ресурс, мес.) | ("cond", условие, [...]) | ("other",)]
    def effects(self, blk, depth=0):
        out = []
        if not isinstance(blk, list) or depth > 4: return out
        blk = self.expand(blk)
        for k, op, v in blk:
            if not k or k in ("hidden_effect", "log", "limit") or k.startswith(("set_", "remove_", "clear_", "save_", "change_variable")): continue
            if k == "custom_tooltip":
                key = v.strip('"') if isinstance(v, str) else (E.get(v, "text") or E.get(v, "success_text") or "")
                key = key.strip('"') if isinstance(key, str) else ""
                if key and self.has_loc(key): out.append(("tt", key))
                continue
            if k == "add_modifier" and isinstance(v, list):
                m = (E.get(v, "modifier") or "").strip('"')
                if m and m not in ("relic_activation_cooldown",):
                    d = E.get(v, "days"); y = E.get(v, "years")
                    days = self.num(d) if d else ((self.num(y) or 0) * 360 if y else None)
                    out.append(("mod", m, days))
                continue
            if k == "add_resource" and isinstance(v, list):
                for rk, _o, rv in v:
                    n = self.num(rv)
                    if rk and n and rk not in ("mult", "multiplier"): out.append(("res", rk, n))
                continue
            if k in ("add_monthly_resource_mult", "add_monthly_resource_mult_if_produced") and isinstance(v, list):
                rk = (E.get(v, "resource") or "").strip('"'); n = self.num(E.get(v, "value") or "")
                if rk and n: out.append(("mres", rk, n))
                continue
            if k in ("if", "else_if") and isinstance(v, list):
                sub = self.effects([x for x in v if x[0] != "limit"], depth + 1)
                if sub: out.append(("cond", E.get(v, "limit"), sub))
                continue
            if k == "else" and isinstance(v, list):
                sub = self.effects(v, depth + 1)
                if sub: out.append(("cond", "else", sub))
                continue
            if isinstance(v, list) and k in ("owner", "capital_scope", "root", "from", "every_owned_leader", "random_owned_leader"):
                out += self.effects(v, depth + 1); continue
            out.append(("other",))
        return out


# ---------- условие → короткая подпись (рус., англ.); None — условия нет; "FE" — только павшие империи (не показываем)
_BOOL = {
    "is_lithoid": ("литоиды", "lithoids", "岩石类"), "is_infernal": ("инферналы", "infernals", "炼狱类"), "is_gestalt": ("коллективный разум", "gestalt", "格式塔意识"),
    "is_machine_empire": ("машинный разум", "machine intelligence", "机械智能"), "is_hive_empire": ("разум улья", "hive mind", "蜂巢思维"),
    "is_megacorp": ("мегакорпорация", "megacorporation", "超级企业"), "is_regular_empire": ("обычная держава", "regular empire", "普通帝国"),
    "is_nomadic": ("кочевники", "nomads", "游牧者"), "country_uses_food": ("держава потребляет пищу", "empire uses food", "帝国消耗食物"),
    "country_uses_consumer_goods": ("держава потребляет товары", "empire uses consumer goods", "帝国消耗消费品"),
    "is_wilderness_empire": ("дикая природа", "wilderness", "荒野"), "is_spiritualist": ("спиритуалисты", "spiritualists", "唯心主义者"),
    "is_materialist": ("материалисты", "materialists", "唯物主义者"), "is_xenophile": ("ксенофилы", "xenophiles", "亲外主义者"), "is_xenophobe": ("ксенофобы", "xenophobes", "排外主义者"),
    "is_militarist": ("милитаристы", "militarists", "军国主义者"), "is_pacifist": ("пацифисты", "pacifists", "和平主义者"), "is_egalitarian": ("эгалитаристы", "egalitarians", "平等主义者"),
    "is_authoritarian": ("авторитаристы", "authoritarians", "威权主义者"), "is_at_war": ("во время войны", "at war", "战争期间"), "is_capital": ("столица", "capital", "首都"),
    "is_homeworld": ("родная планета", "homeworld", "母星"), "is_overlord": ("сюзерен", "overlord", "宗主"), "is_subject": ("подданный", "subject", "附庸"),
    "is_galactic_community_member": ("член Галактического сообщества", "Galactic Community member", "银河共同体成员"),
    "is_organic_species": ("органики", "organics", "有机生物"), "is_robotic_species": ("роботы", "robots", "机器人"), "is_cyborg_empire": ("киборги", "cyborgs", "赛博格"),
    "is_virtual_empire": ("виртуальность", "virtuality", "虚拟化"), "is_synthetic_empire": ("синтетики", "synthetics", "合成人"), "is_psionic_empire": ("псионики", "psionics", "灵能者"),
    "is_ai": None, "exists": None, "is_colony": None, "has_owner": None, "is_scope_valid": None,
}
_KEYED = ("has_ethic", "has_civic", "has_valid_civic", "has_origin", "has_authority", "has_technology", "has_tradition",
          "has_ascension_perk", "has_trait", "has_planet_flag", "is_planet_class", "has_deposit", "has_building", "has_modifier",
          "has_active_tradition", "has_tradition_category", "has_district", "has_policy", "is_country_type", "has_relic", "has_specimen")

def cond_text(nodes, has_loc, neg=False):
    """[(рус., англ., кит.)] частей условия; ("FE",) — только павшие империи; пустой список — особые условия."""
    parts = []
    if not isinstance(nodes, list): return parts
    for k, op, v in nodes:
        if k is None: continue
        k = k.rstrip("?")
        if isinstance(v, list) and "." in k: k = "owner"                 # from.owner и т. п. — та же держава/планета
        if k == "adopted_ideology_level" and isinstance(v, str) and v.isdigit():
            n = int(v) + 1
            parts.append(("уровень идеологии %d" % n, "ideology level %d" % n, "意识形态等级%d" % n)); continue
        if k == "has_deficit" and isinstance(v, str) and has_loc(v.strip('"')):
            r = v.strip('"')
            parts.append((("нет нехватки " if neg else "нехватка ") + "$%s$" % r, ("no " if neg else "") + "$%s$ deficit" % r, ("无" if neg else "") + "$%s$短缺" % r)); continue
        if k == "is_pop_category" and isinstance(v, str) and has_loc("pop_cat_" + v):
            nm = "$pop_cat_%s$" % v
            parts.append((("не " if neg else "") + nm, ("not " if neg else "") + nm, ("非" if neg else "") + nm)); continue
        if k.startswith("is_fallen_empire") and v == "yes" and not neg: return [("FE", "FE", "FE")]
        if k in ("owner", "root", "from", "planet", "solar_system", "capital_scope", "AND", "ideology", "sector", "leader", "species") and isinstance(v, list):
            parts += cond_text(v, has_loc, neg); continue
        if k in ("NOT", "NOR") and isinstance(v, list):
            sub = cond_text(v, has_loc, not neg)
            if sub and sub[0][0] == "FE": continue
            parts += sub; continue
        if k == "OR" and isinstance(v, list):
            sub = [p for p in cond_text(v, has_loc, neg) if p[0] != "FE"]
            if sub: parts.append((" или ".join(p[0] for p in sub), " or ".join(p[1] for p in sub), "或".join(p[2] for p in sub)))
            continue
        if k in _BOOL and v in ("yes", "no"):
            w = _BOOL[k]
            if w is None: continue
            pos = (v == "yes") != neg
            parts.append(w if pos else ("не " + w[0], "not " + w[1], "非" + w[2])); continue
        if k in _KEYED and isinstance(v, str):
            key = v.strip('"')
            nm = "$%s$" % key if has_loc(key) else None
            if nm: parts.append((("не " if neg else "") + nm, ("not " if neg else "") + nm, ("非" if neg else "") + nm))
            continue
    return parts

def cond_label(nodes, has_loc):
    """(рус., англ., кит.) подписи условия; ("FE", …) — не показывать; ("?", …) — особые условия."""
    p = cond_text(nodes, has_loc)
    if p and p[0][0] == "FE": return ("FE", "FE", "FE")
    p = [x for x in p if x[0] != "FE"]
    if not p: return ("?", "?", "?")
    seen, out = set(), []
    for x in p:
        if x[0] not in seen: seen.add(x[0]); out.append(x)
    return (", ".join(x[0] for x in out[:3]), ", ".join(x[1] for x in out[:3]), "、".join(x[2] for x in out[:3]))

# ---------- что открывает технология: объекты игры, у которых она в prerequisites, и пояснения prereqfor_desc
_UNLOCK_DIRS = ("buildings", "districts", "zones", "component_templates", "edicts", "decisions", "megastructures", "starbase_buildings",
                "starbase_modules", "armies", "ship_sizes", "policies", "bombardment_stances", "colony_types", "deposits", "astral_actions")
def tech_unlocks(game):
    out = {}
    for d in _UNLOCK_DIRS:
        for k, (b, f) in E.top(os.path.join(game.vc, d + "/*.txt")).items():
            pr = E.get(b, "prerequisites")
            if not isinstance(pr, list): continue
            for _k, _o, t in pr:
                t = (t or "").strip('"') if isinstance(t, str) else ""
                if t.startswith("tech_") and game.has_loc(k): out.setdefault(t, []).append(k)
    # компоненты кораблей: верхний ключ — тип шаблона (их много одинаковых), имя — key = "…"
    for f in sorted(glob.glob(os.path.join(game.vc, "component_templates/*.txt"))):
        for _t, _o, b in E.parse(open(f, encoding="utf-8-sig", errors="ignore").read()):
            if not isinstance(b, list): continue
            k = (E.get(b, "key") or "").strip('"'); pr = E.get(b, "prerequisites")
            if not k or not isinstance(pr, list) or not game.has_loc(k): continue
            for _k, _o2, t in pr:
                t = (t or "").strip('"') if isinstance(t, str) else ""
                if t.startswith("tech_") and k not in out.get(t, []): out.setdefault(t, []).append(k)
    for k, (b, f) in E.top(os.path.join(game.vc, "technology/*.txt")).items():
        pd = E.get(b, "prereqfor_desc")
        if not isinstance(pd, list): continue
        for _k, _o, v in pd:
            if isinstance(v, list):
                t = (E.get(v, "title") or "").strip('"')
                if t and game.has_loc(t): out.setdefault(k, []).append(t)
    return out
