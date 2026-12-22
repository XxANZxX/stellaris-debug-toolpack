#!/usr/bin/env python3
"""Reading of game objects for tooltips, shared with other builders (the logic of fix1292 as a library).
make(game, V, L): V - texts of the game (and of another mod) by language, L - texts of Debug Toolpack."""
from types import SimpleNamespace
import collections, re
import fxdesc, fix1290
from fix1292 import SCOPE, DLCS, FACT, CLASS, NAMED, FLAG, SKIP, SPECIAL, NOT, OR_, FALLEN, FE, PLAIN, NAMEFIX, OWN, SHARE, GROWS, shape
E = fxdesc.E; get, getall = E.get, E.getall
u = lambda s: s.strip('"') if isinstance(s, str) else s


def make(game, V, L, only_all=True):
    # a text another language lacks is given in English
    ALL = set(V["english"]) & set(V["russian"]) & set(V["simp_chinese"]) if only_all else set(V["english"])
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
    unnamed = collections.Counter()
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
    return SimpleNamespace(**{k: v for k, v in locals().items() if k not in ("game", "V", "L")})
