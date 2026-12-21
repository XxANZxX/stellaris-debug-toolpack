#!/usr/bin/env python3
"""DTP 12.8.2. Run once on a 12.8.0 build:
    python3 -B dtp_toolpack/tools/fix129.py dtp_toolpack [dtp_toolpack_uiod]
Grants section ("Выдачи"):
  1. an icon on every catalogue row (511): game modifier art for DTP bonuses,
     the game's own static-modifier icon for empire/capital effects, resource art for income/stock;
  2. removed: "Обновить" (the list is recounted on every switch anyway), "Из «Числа»"
     (copied a number from another panel), the help line under the years;
  3. a keypad for the amount, the same as the Number panel elsewhere: field, digits 0-9
     (keyboard digits or Alt+digit), numpad minus, Backspace, Delete; totals for monthly income.
No game artwork is shipped: sprites point to textures of the game or of DTP itself.
"""
from pathlib import Path
import sys, re

V_OLD, V_NEW = "12.8.0", "12.8.2"
HERE = Path(__file__).resolve().parent


def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=False): p.write_text(("\ufeff" if bom else "") + s, encoding="utf-8", newline="\n")
def once(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a))
    return s.replace(a, b)


# ---------------------------------------------------------------- icons
RES = {"energy": "gfx/interface/dtp/res/energy.dds", "minerals": "gfx/interface/dtp/res/minerals.dds",
       "food": "gfx/interface/dtp/res/food.dds", "alloys": "gfx/interface/dtp/res/alloys.dds",
       "consumer_goods": "gfx/interface/dtp/res/consumer_goods.dds", "influence": "gfx/interface/dtp/res/influence.dds",
       "unity": "gfx/interface/dtp/res/unity.dds", "physics_research": "gfx/interface/dtp/res/physics_research.dds",
       "society_research": "gfx/interface/dtp/res/society_research.dds",
       "engineering_research": "gfx/interface/dtp/res/engineering_research.dds",
       "exotic_gases": "gfx/interface/dtp/res/exotic_gases.dds", "rare_crystals": "gfx/interface/dtp/res/rare_crystals.dds",
       "volatile_motes": "gfx/interface/dtp/res/volatile_motes.dds", "sr_dark_matter": "gfx/interface/dtp/res/dark_matter_large.dds",
       "sr_living_metal": "gfx/interface/dtp/res/sr_living_metal_large.dds", "sr_zro": "gfx/interface/dtp/res/sr_zro.dds",
       "nanites": "gfx/interface/icons/planet_modifiers/pm_nanite_world.dds",
       "minor_artifacts": "gfx/interface/dtp/res/minor_artifacts.dds", "astral_threads": "gfx/interface/dtp/res/astral_threads.dds",
       "trade": "gfx/interface/dtp/res/trade_value.dds", "diplomatic_weight": "gfx/interface/dtp/res/diplomatic_weight.dds"}
MOD = "gfx/interface/icons/modifiers/"
TECH = "gfx/interface/icons/technologies/"
SHORT = {
    "research": MOD + "mod_country_all_tech_research_speed.dds", "output": MOD + "mod_planet_jobs_worker_produces_mult.dds",
    "stab": MOD + "mod_planet_stability_mult.dds", "stabm": MOD + "mod_planet_stability_mult.dds",
    "naval": MOD + "mod_navy_size_add.dds", "fire": MOD + "mod_ship_fire_rate_mult.dds", "hull": MOD + "mod_ship_hull_add.dds",
    "growth": MOD + "mod_pop_growth_req.dds", "build": MOD + "mod_planet_building_build_speed_mult.dds",
    "happy": MOD + "mod_pop_happiness.dds", "amen": MOD + "mod_planet_amenities_mult.dds", "habit": MOD + "mod_habitability.dds",
    "storage": "gfx/interface/icons/buildings/building_resource_silo.dds",
    "energy": RES["energy"], "minerals": RES["minerals"], "food": RES["food"], "alloys": RES["alloys"],
    "cg": RES["consumer_goods"], "unity": RES["unity"], "phys": RES["physics_research"], "soc": RES["society_research"],
    "eng": RES["engineering_research"], "infl": RES["influence"], "gases": RES["exotic_gases"],
    "crystals": RES["rare_crystals"], "motes": RES["volatile_motes"], "trade": RES["trade"],
    "speed": MOD + "mod_ship_speed_mult.dds", "shield": MOD + "mod_ship_shield_mult.dds", "armor": MOD + "mod_ship_armor_mult.dds",
    "range": MOD + "mod_ship_weapon_range_mult.dds", "evasion": MOD + "mod_ship_evasion_mult.dds",
    "upkeep": MOD + "mod_ship_upkeep_mult.dds", "army": MOD + "mod_army_damage_mult.dds", "diplo": RES["diplomatic_weight"],
    "wex": MOD + "mod_pop_war_happiness.dds", "yard": MOD + "mod_starbase_ship_build_speed_mult.dds",
    "mega": TECH + "tech_mega_engineering.dds", "sbcap": TECH + "tech_starbase_5.dds", "leaders": "gfx/interface/icons/icon_council.dds",
    "envoys": TECH + "tech_cultural_envoys.dds", "crime": MOD + "mod_planet_crime_mult.dds", "housing": TECH + "tech_housing_1.dds",
    "districts": "gfx/interface/icons/text_icons/districtadd.dds", "dcost": TECH + "tech_repeatable_reduced_building_cost.dds",
    "bcost": TECH + "tech_repeatable_reduced_building_cost.dds", "jupkeep": MOD + "mod_planet_researchers_upkeep_mult.dds",
    "work": MOD + "mod_pop_workforce_mult.dds", "armies": MOD + "mod_army_morale.dds", "armyhp": MOD + "mod_army_health.dds",
    "bomb": "gfx/interface/icons/planet_modifiers/pm_under_orbital_bombardment.dds",
    "assembly": MOD + "mod_planet_pop_assembly_mult.dds", "terra": TECH + "tech_wilderness_terraform.dds",
    "decision": MOD + "mod_country_edict_length_mult.dds"}
CAT_SHORT = {(2, "upkeep"): MOD + "mod_pop_consumer_goods_mult.dds"}

# The game's own icon of each static modifier offered in categories 6-7 (common/static_modifiers, 4.6.2).
def _blocks(s):
    s = re.sub(r"#[^\n]*", "", s); i = 0; n = len(s); out = {}
    head = re.compile(r"\s*([\w.:@-]+)\s*=\s*\{")
    while i < n:
        m = head.match(s, i)
        if not m:
            j = s.find("\n", i); i = n if j < 0 else j + 1; continue
        d = 1; j = m.end()
        while j < n and d:
            d += (s[j] == "{") - (s[j] == "}"); j += 1
        out[m.group(1)] = s[m.end():j - 1]; i = j
    return out


def native_icons(game):
    r = {}
    for f in sorted(Path(game, "common/static_modifiers").glob("*.txt")):
        for k, b in _blocks(f.read_text(encoding="utf-8-sig", errors="ignore")).items():
            q = re.search(r'\bicon\s*=\s*"?([^"\s}]+)"?', b)
            if q: r[k] = q.group(1)
    return r


def icon_of(r, native):
    if r.cat in (1, 2, 3):
        short = re.sub(r"^dtp_u[cpf]_", "", r.key)
        return CAT_SHORT.get((r.cat, short)) or SHORT[short]
    if r.cat == 4: return RES[r.key[len("dtp_inc_"):]]
    if r.cat == 5: return RES[r.key]
    return native[r.key]


# ---------------------------------------------------------------- keypad (as the "Number" panel elsewhere)
# commands: digit d = 280 + d, minus 290, erase 291, clear 292
DIG = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
KX0, KSTEP, KW = -546, 37, 34
TXT = {
    "russian": {
        "dtp_g_field": "  §Y[From.dtp_g_amt]§!",
        "dtp_g_field_tt": "Величина. Набирайте цифрами справа или на клавиатуре: цифры над буквами (или Alt+цифра), «-» на цифровом блоке — минус, Backspace — стереть, Delete — очистить. Первая цифра после готового значения или смены категории начинает число заново.$LIM$",
        "dtp_g_digit_tt": "Цифра $D$. На клавиатуре: $D$ (ряд над буквами) или Alt+$D$.",
        "dtp_g_kneg": "−", "dtp_g_kneg_tt": "Минус: бонус станет штрафом и наоборот. Если число ещё 0, следующие цифры наберутся с минусом. Клавиша: «-» на цифровом блоке.",
        "dtp_g_kbs": "«", "dtp_g_kbs_tt": "Стереть последнюю цифру (Backspace).",
        "dtp_g_kclr": "C", "dtp_g_kclr_tt": "Очистить число (Delete).",
        "dtp_g_khint": "§gможно набирать с клавиатуры§!",
        "dtp_g_sum4": "Год §G[From.dtp_g_cy]§!  •  срок §G[From.dtp_g_ct]§!",
        "dtp_g_sum4i": "Год §G[From.dtp_g_cy]§!  •  бессрочно",
        "dtp_g_sum4b": "Год §G[From.dtp_g_cy]§!  •  срок > 2 млн",
        "dtp_g_zero": "Величина равна 0 — наберите число.",
        "LIM": " Пределы: бонусы от -1000 до 1000, доход от -10000 до 10000 в месяц, склад от 1 до 1000000."},
    "english": {
        "dtp_g_field": "  §Y[From.dtp_g_amt]§!",
        "dtp_g_field_tt": "Amount. Type with the digits on the right or on the keyboard: digits above the letters (or Alt+digit), '-' on the numpad for minus, Backspace to erase, Delete to clear. The first digit after a preset or a category switch starts a new number.$LIM$",
        "dtp_g_digit_tt": "Digit $D$. Keyboard: $D$ (row above the letters) or Alt+$D$.",
        "dtp_g_kneg": "-", "dtp_g_kneg_tt": "Minus: a bonus becomes a penalty and back. If the number is still 0, the next digits are typed as negative. Key: '-' on the numpad.",
        "dtp_g_kbs": "<-", "dtp_g_kbs_tt": "Erase the last digit (Backspace).",
        "dtp_g_kclr": "C", "dtp_g_kclr_tt": "Clear the number (Delete).",
        "dtp_g_khint": "§gthe keyboard works too§!",
        "dtp_g_sum4": "Year §G[From.dtp_g_cy]§!  |  term §G[From.dtp_g_ct]§!",
        "dtp_g_sum4i": "Year §G[From.dtp_g_cy]§!  |  no limit",
        "dtp_g_sum4b": "Year §G[From.dtp_g_cy]§!  |  term > 2M",
        "dtp_g_zero": "The amount is 0: type a number.",
        "LIM": " Limits: bonuses -1000 to 1000, income -10000 to 10000 a month, stock 1 to 1000000."},
    "simp_chinese": {
        "dtp_g_field": "  §Y[From.dtp_g_amt]§!",
        "dtp_g_field_tt": "数值。用右侧数字按钮或键盘输入：字母上方的数字键（或 Alt+数字），小键盘“-”为负号，Backspace 删除，Delete 清空。选择预设值或切换类别后，第一个数字会重新开始输入。$LIM$",
        "dtp_g_digit_tt": "数字 $D$。键盘：$D$（字母上方一排）或 Alt+$D$。",
        "dtp_g_kneg": "-", "dtp_g_kneg_tt": "负号：加成变为惩罚，反之亦然。如果数值仍为 0，之后输入的数字为负数。按键：小键盘“-”。",
        "dtp_g_kbs": "<-", "dtp_g_kbs_tt": "删除最后一位数字（Backspace）。",
        "dtp_g_kclr": "C", "dtp_g_kclr_tt": "清空数值（Delete）。",
        "dtp_g_khint": "§g也可以用键盘输入§!",
        "dtp_g_sum4": "每年 §G[From.dtp_g_cy]§!  |  期限内 §G[From.dtp_g_ct]§!",
        "dtp_g_sum4i": "每年 §G[From.dtp_g_cy]§!  |  永久",
        "dtp_g_sum4b": "每年 §G[From.dtp_g_cy]§!  |  期限内 > 200万",
        "dtp_g_zero": "数值为 0：请输入数字。",
        "LIM": "范围：加成 -1000 至 1000，收入每月 -10000 至 10000，库存 1 至 1000000。"}}
BASE = "dtp_g_view = yes from = { check_variable = { which = dtp_g_mode value = 0 } }"
def cv(w, op, v): return "check_variable = { which = %s value %s %s }" % (w, op, v)
KON = "NOT = { has_country_flag = dtp_kbd_off }"
LABELS = [("dtp_g_sum4", "from = { %s NOT = { %s } %s }" % (cv("dtp_g_cat", "=", 4), cv("dtp_g_y", "=", 0), cv("dtp_g_big", "=", 0))),
          ("dtp_g_sum4i", "from = { %s %s }" % (cv("dtp_g_cat", "=", 4), cv("dtp_g_y", "=", 0))),
          ("dtp_g_sum4b", "from = { %s NOT = { %s } %s }" % (cv("dtp_g_cat", "=", 4), cv("dtp_g_y", "=", 0), cv("dtp_g_big", "=", 1))),
          ("dtp_g_khint", "from = { %s NOT = { %s } }" % (cv("dtp_g_cat", "<=", 5), cv("dtp_g_cat", "=", 4)))]


def keypad_effects():
    def fire(cmd): return "effect = { hidden_effect = { from = { set_variable = { which = dtp_u_cmd value = %d } country_event = { id = dtpu.1 } } } }" % cmd
    def one(name, pot, cmd):
        return "%s = {\n    potential = { %s %s }\n    allow = { always = yes }\n    %s\n}\n" % (name, BASE, pot, fire(cmd) if cmd else "effect = {  }")
    c5 = "from = { %s }" % cv("dtp_g_cat", "<=", 5)
    out = ["", "# 12.8.2: keypad of the amount (same keys as the Number panel: digits, Alt+digit, numpad minus, Backspace, Delete)"]
    out.append(one("dtp_g_field", c5, 0))
    for d in DIG:
        out.append(one("dtp_g_k%d" % d, c5 + " from = { %s }" % KON, 280 + d))                       # with the plain digit key
        out.append(one("dtp_g_q%d" % d, c5 + " from = { has_country_flag = dtp_kbd_off }", 280 + d))  # keyboard digits switched off
        out.append(one("dtp_g_a%d" % d, c5, 280 + d))                                                # Alt+digit, always
    out.append(one("dtp_g_kneg", "from = { %s }" % cv("dtp_g_cat", "<=", 4), 290))
    out.append(one("dtp_g_kbs", c5, 291))
    out.append(one("dtp_g_kclr", c5, 292))
    for k, cond in LABELS: out.append(one(k, cond, 0))
    return "\n".join(out)


def keypad_script():
    def br(cmd, body, cat="<= 5"):
        return ("    else_if = { limit = { check_variable = { which = dtp_u_cmd value = %d } check_variable = { which = dtp_g_cat value %s } "
                "check_variable = { which = dtp_g_mode value = 0 } } %s }\n" % (cmd, cat, body))
    s = ""
    for d in range(10):
        s += br(280 + d,
                "if = { limit = { has_country_flag = dtp_g_fresh } "
                "if = { limit = { check_variable = { which = dtp_g_amt value < 0 } } set_country_flag = dtp_g_kneg } "
                "set_variable = { which = dtp_g_amt value = 0 } remove_country_flag = dtp_g_fresh } "
                "if = { limit = { check_variable = { which = dtp_g_amt value <= 200000 } check_variable = { which = dtp_g_amt value >= -200000 } } "
                "multiply_variable = { which = dtp_g_amt value = 10 } "
                "if = { limit = { OR = { check_variable = { which = dtp_g_amt value < 0 } AND = { check_variable = { which = dtp_g_amt value = 0 } has_country_flag = dtp_g_kneg } } } "
                "change_variable = { which = dtp_g_amt value = %d } } else = { change_variable = { which = dtp_g_amt value = %d } } }" % (-d, d))
    s += br(290, "if = { limit = { NOT = { check_variable = { which = dtp_g_amt value = 0 } } } multiply_variable = { which = dtp_g_amt value = -1 } } "
                 "else_if = { limit = { has_country_flag = dtp_g_kneg } remove_country_flag = dtp_g_kneg } else = { set_country_flag = dtp_g_kneg }", "<= 4")
    s += br(291, "remove_country_flag = dtp_g_fresh divide_variable = { which = dtp_g_amt value = 10 } "
                 "if = { limit = { check_variable = { which = dtp_g_amt value < 0 } } ceiling_variable = dtp_g_amt } else = { floor_variable = dtp_g_amt }")
    s += br(292, "set_variable = { which = dtp_g_amt value = 0 } remove_country_flag = dtp_g_kneg remove_country_flag = dtp_g_fresh")
    return s


def clamp(lo, hi):
    return ("if = { limit = { check_variable = { which = dtp_g_amt value > %d } } set_variable = { which = dtp_g_amt value = %d } } "
            "if = { limit = { check_variable = { which = dtp_g_amt value < %d } } set_variable = { which = dtp_g_amt value = %d } }"
            % (hi, hi, lo, lo))


CALC_FIX = """
# 12.8.2: after any other setting the next digit starts a new number; keep the amount inside the limits
# (0 is allowed while typing, the catalogue rows refuse it) and show the totals for monthly income.
# Variables are fixed point (about +/-2.1 million), so the term total is only shown when it fits.
dtp_g_calc_fix = {
    optimize_memory
    if = { limit = { NOT = { AND = { check_variable = { which = dtp_u_cmd value >= 280 } check_variable = { which = dtp_u_cmd value <= 292 } } } } set_country_flag = dtp_g_fresh remove_country_flag = dtp_g_kneg }
    if = { limit = { check_variable = { which = dtp_g_cat value <= 3 } } %s }
    else_if = { limit = { check_variable = { which = dtp_g_cat value = 4 } } %s }
    else_if = { limit = { check_variable = { which = dtp_g_cat value = 5 } } %s }
    set_variable = { which = dtp_g_cy value = dtp_g_amt }
    multiply_variable = { which = dtp_g_cy value = 12 }
    set_variable = { which = dtp_g_big value = 0 }
    if = { limit = { check_variable = { which = dtp_g_y value = 100 } OR = { check_variable = { which = dtp_g_cy value > 20000 } check_variable = { which = dtp_g_cy value < -20000 } } } set_variable = { which = dtp_g_big value = 1 } }
    else_if = { limit = { check_variable = { which = dtp_g_y value = 50 } OR = { check_variable = { which = dtp_g_cy value > 40000 } check_variable = { which = dtp_g_cy value < -40000 } } } set_variable = { which = dtp_g_big value = 1 } }
    else_if = { limit = { check_variable = { which = dtp_g_y value = 20 } OR = { check_variable = { which = dtp_g_cy value > 100000 } check_variable = { which = dtp_g_cy value < -100000 } } } set_variable = { which = dtp_g_big value = 1 } }
    set_variable = { which = dtp_g_ct value = 0 }
    if = { limit = { check_variable = { which = dtp_g_big value = 0 } } set_variable = { which = dtp_g_ct value = dtp_g_cy } multiply_variable = { which = dtp_g_ct value = dtp_g_y } }
}
""" % (clamp(-1000, 1000), clamp(-10000, 10000), clamp(0, 1000000))


# ---------------------------------------------------------------- GUI
def gui_pass(f, rows, sprite_of):
    s = rd(f)
    compact = 'name="dtp_g_home" position={x=-90 y=65}' in s
    def box(x,y,w,h):
        if compact: y,h=56+round((y-56)*.86),round(h*.86)
        return "position={x=%s y=%s} size={x=%s y=%s}"%(x,y,w,h)
    lines = s.split("\n")
    out = []; icons = 0; gone = set()
    for ln in lines:
        n = re.search(r'effectbuttonType=\{name="(dtp_g_\w+)"', ln)
        name = n.group(1) if n else None
        if name in ("dtp_g_refresh", "dtp_g_read", "dtp_g_none"):
            gone.add(name); continue
        if name == "dtp_g_grant":
            ln = once(ln, box(-668,192,201,34), box(-668,192,280,34))
        elif name == "dtp_g_active":
            ln = once(ln, box(-460,192,211,34), box(-382,192,294,34))
        elif name == "dtp_g_stock_note":
            ln = once(ln, box(-668,272,866,54), box(-668,272,866,32))
        out.append(ln)
        if name == "dtp_g_stock_note":
            y = 274 if compact else 309
            B = 'effectbuttonType={name="%s" position={x=%d y=%d} size={x=%d y=28} quadTextureSprite="%s" effect="%s" font="cg_16b" buttonText="%s"'
            if compact: B = B.replace("y=28}", "y=24}")
            out.append(B % ("dtp_g_field", -668, y, 118, "GFX_dtp_field", "dtp_g_field", "dtp_g_field") + ' tooltipText="dtp_g_field_tt"}')
            for j, d in enumerate(DIG):
                x = KX0 + KSTEP * j
                out.append(B % ("dtp_g_k%d" % d, x, y, KW, "GFX_dtp_btn_key", "dtp_g_k%d" % d, "dtp_g_d%d" % d) +
                           ' tooltipText="dtp_g_d%d_tt" clicksound=interface shortcut="%d"}' % (d, d))
                out.append(B % ("dtp_g_q%d" % d, x, y, KW, "GFX_dtp_btn_key", "dtp_g_q%d" % d, "dtp_g_d%d" % d) +
                           ' tooltipText="dtp_g_d%d_tt" clicksound=interface}' % d)
                out.append('effectbuttonType={name="dtp_g_a%d" position={x=%d y=%d} size={x=1 y=1} quadTextureSprite="GFX_dtp_label" '
                           'effect="dtp_g_a%d" shortcut="alt+%d"}' % (d, x, y, d, d))
            x = KX0 + KSTEP * 10
            out.append(B % ("dtp_g_kneg", x, y, KW, "GFX_dtp_btn_key", "dtp_g_kneg", "dtp_g_kneg") + ' tooltipText="dtp_g_kneg_tt" clicksound=interface shortcut="KP_MINUS"}')
            out.append(B % ("dtp_g_kbs", x + 37, y, 50, "GFX_dtp_btn_key", "dtp_g_kbs", "dtp_g_kbs") + ' tooltipText="dtp_g_kbs_tt" clicksound=interface shortcut="BACKSPACE"}')
            out.append(B % ("dtp_g_kclr", x + 90, y, KW, "GFX_dtp_btn_danger", "dtp_g_kclr", "dtp_g_kclr") + ' tooltipText="dtp_g_kclr_tt" clicksound=interface shortcut="DEL"}')
            for k, _ in LABELS:
                out.append(B % (k, x + 128, y, 198 - (x + 128), "GFX_dtp_label", k, k) + ' alwaysTransparent=yes}')
        m = re.match(r'effectbuttonType=\{name="dtp_g_entry(\d+)" position=\{x=(-?\d+) y=(-?\d+)\} size=\{x=(\d+) y=(\d+)\}', ln)
        if m:
            i, x, y = int(m.group(1)), int(m.group(2)), int(m.group(3))
            side = 20 if compact else 24
            out.append('effectbuttonType={name="dtp_g_ico%d" position={x=%d y=%d} size={x=%d y=%d} quadTextureSprite="%s" '
                       'effect="dtp_g_entry%d" alwaysTransparent=yes}' % (i, x + 6, y + (int(m[5])-side)//2, side, side, sprite_of[i], i))
            icons += 1
    assert gone == {"dtp_g_refresh", "dtp_g_read", "dtp_g_none"}, gone
    assert icons == len(rows) == 511, icons
    wr(f, "\n".join(out))
    return icons


def drop_def(s, name):
    a = re.search(r"(?m)^%s = \{\n.*?^\}\n\n?" % name, s, re.S)
    assert a, name
    return s[:a.start()] + s[a.end():]


def apply(mods):
    m = mods[0]
    sys.path.insert(0, str(m / "tools"))
    from gifts70 import catalog
    assert not (m / "interface/dtp_gift_icons.gfx").exists(), "already 12.8.2"
    game = Path(sys.argv[sys.argv.index("--game") + 1]) if "--game" in sys.argv else None
    rows = catalog(m)
    # 1. textures for every row. Categories 6-7 use the game's own icon of that modifier.
    native = {}
    table = m / "tools/gift_icons.tsv"
    if not game and not table.exists(): table=HERE / "gift_icons.tsv"
    if game:
        native = native_icons(game)
        need = sorted({r.key for r in rows if r.cat >= 6})
        missing = [k for k in need if k not in native]
        assert not missing, missing
        wr(table, "# key = icon of the game's static modifier (Stellaris 4.6.2), read by tools/fix129.py\n" +
           "".join("%s = %s\n" % (k, native[k]) for k in need))
    else:
        native = dict(re.findall(r"(?m)^(\w+) = (\S+)$", rd(table)))
    tex = {r.i: icon_of(r, native) for r in rows}
    # 2. sprites: reuse DTP sprites of the same texture, add the rest.
    gi = rd(m / "interface/dtp_gameicons.gfx")
    known = {}
    for name, t in re.findall(r'name = "(GFX_dtp_\w+)"\s*textureFile = "([^"]+)"', gi):
        known.setdefault(t.lower(), name)
    new = {}
    for t in sorted(set(tex.values())):
        if t.lower() in known: continue
        stem = re.sub(r"\W", "_", Path(t).stem.lower())
        nm = "GFX_dtp_gi_" + stem
        assert nm not in new.values() and nm not in gi, nm
        new[t] = nm
    sprite_of = {i: known.get(t.lower()) or new[t] for i, t in tex.items()}
    body = "".join('\tcorneredTileSpriteType = {\n\t\tname = "%s"\n\t\ttextureFile = "%s"\n\t\tborderSize = { x = 0 y = 0 }\n'
                   '\t\teffectFile = "gfx/FX/buttonstate_onlydisable.shader"\n\t}\n' % (n, t) for t, n in sorted(new.items(), key=lambda q: q[1]))
    wr(m / "interface/dtp_gift_icons.gfx", "# Debug Toolpack 12.8.2 | icons of the grants catalogue (textures of the game and of DTP)\n"
       "spriteTypes = {\n" + body + "}\n")
    # 3. GUI in the base mod and the UIOD patch
    for mod in mods:
        f = mod / "interface/dtp_planet_editor.gui"
        if f.exists(): gui_pass(f, rows, sprite_of)
    # 4. buttons: three go, the calculator comes
    be = m / "common/button_effects/dtp_gifts.txt"
    s = rd(be)
    for k in ("dtp_g_refresh", "dtp_g_read", "dtp_g_none"): s = drop_def(s, k)
    guard = ("allow = { custom_tooltip = { fail_text = dtp_g_zero from = { OR = { check_variable = { which = dtp_g_mode value = 1 } "
             "check_variable = { which = dtp_g_cat value >= 6 } NOT = { check_variable = { which = dtp_g_amt value = 0 } } } } } custom_tooltip = { fail_text = dtp_g_need")
    s, c = re.subn(r"(?m)^(dtp_g_entry\d+ = \{\n    potential = .*\n    )allow = \{ custom_tooltip = \{ fail_text = dtp_g_need", lambda q: q.group(1) + guard, s)
    assert c == 511, c
    wr(be, s.rstrip("\n") + "\n" + keypad_effects())
    ws = m / "events/dtp_workshop.txt"
    wr(ws, once(rd(ws), "set_variable = { which = dtp_tab value = 19 } set_variable = { which = dtp_g_mode value = 0 } set_variable = { which = dtp_g_y value = 5 }",
                "set_variable = { which = dtp_tab value = 19 } set_variable = { which = dtp_g_mode value = 0 } set_variable = { which = dtp_g_y value = 5 } set_country_flag = dtp_g_fresh remove_country_flag = dtp_g_kneg"))
    # 5. script: commands 280-288, limits and totals; the read/refresh commands go
    se = m / "common/scripted_effects/dtp_gifts.txt"
    s = rd(se)
    s = re.sub(r"(?m)^    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = 189 \} \} dtp_g_scan = yes \}\n", "", s)
    s = re.sub(r"(?m)^    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = 193 \}.*\n", "", s)
    assert "dtp_u_cmd value = 189 }" not in s and "dtp_u_cmd value = 193 }" not in s
    # back to "Выдать": recount, the list may have changed while the window was open (expired timed effects)
    s = once(s, "check_variable = { which = dtp_u_cmd value = 187 } } set_variable = { which = dtp_g_mode value = 0 } }",
             "check_variable = { which = dtp_u_cmd value = 187 } } set_variable = { which = dtp_g_mode value = 0 } dtp_g_scan = yes }")
    anchor = "    else_if = { limit = { check_variable = { which = dtp_u_cmd value = 267 }"
    i = s.index(anchor); j = s.index("\n", i) + 1
    assert s[j:j + 2] == "}\n", s[j:j + 20]
    s = s[:j] + keypad_script() + "    dtp_g_calc_fix = yes\n" + s[j:]
    s = s.rstrip("\n") + "\n" + CALC_FIX
    wr(se, s)
    # 6. texts: RU EN ZH. Rows lose the inline resource glyph (the row icon replaces it).
    for folder in sorted((m / "localisation").iterdir()):
        lang = folder.name if folder.name in TXT else "english"
        f = folder / ("dtp_gifts_l_%s.yml" % folder.name)
        s = rd(f)
        for k in ("dtp_g_refresh", "dtp_g_refresh_tt", "dtp_g_read", "dtp_g_read_tt", "dtp_g_none"):
            s, c = re.subn(r"(?m)^ %s:\d* \".*\"\n" % k, "", s)
            assert c == 1, (lang, k, c)
        s, c = re.subn(r'(?m)^( dtp_g_entry\d+:\d* ")£\w+£\s+', r"\1", s)
        assert c == 38, (lang, c)
        t = TXT[lang]
        add = {k: v.replace("$LIM$", t["LIM"]) for k, v in t.items() if k not in ("LIM", "dtp_g_digit_tt")}
        for d in DIG:
            add["dtp_g_d%d" % d] = str(d)
            add["dtp_g_d%d_tt" % d] = t["dtp_g_digit_tt"].replace("$D$", str(d))
        s = s.rstrip("\n") + "\n" + "".join(' %s:0 "%s"\n' % (k, v) for k, v in add.items())
        wr(f, s, bom=True)
    # README
    rm = m / "README.md"
    if rm.is_file():
        s = rd(rm)
        s = once(s, "# Debug Toolpack 12.8.0 для Stellaris 4.6.x\n", "# Debug Toolpack 12.8.2 для Stellaris 4.6.x\n\n## 12.8.2\n"
                 "- «Выдачи»: у каждой из 511 строк каталога есть картинка. Для бонусов DTP — значки игровых модификаторов, для эффектов державы и столицы — родной значок этого модификатора из игры, для дохода и склада — значок ресурса.\n"
                 "- Величину теперь можно набрать как на панели «Число»: поле, цифры 0–9, минус, «Стереть», «C». Работает и клавиатура: цифры над буквами (или Alt+цифра), «-» на цифровом блоке, Backspace, Delete. Первая цифра после готового значения начинает число заново. Для ежемесячного дохода справа видно, сколько выйдет за год и за весь срок на одну державу.\n"
                 "- Убраны лишние кнопки: «Обновить» (список пересчитывается при каждом переключении категории, страницы и режима), «Из «Числа»» и строка-подсказка под сроком. Строки каталога не выдают нулевую величину.\n")
        s = once(s, "Можно взять положительное значение с панели «Число» в ресурсах.", "Точное значение набирается цифрами под сроком или с клавиатуры.")
        s = once(s, "Нажмите **«Обновить»** после хода игры или действий второго организатора.",
                 "Число пересчитывается при каждом переключении категории, страницы или режима («Выдать группе» / «Активные»).")
        wr(rm, s)
    # 7. tests: the simulator learns divide_variable; versions
    tq = m / "tools/test_quick_marks.py"
    if tq.is_file() and "elif k=='divide_variable':" not in rd(tq):
        s = rd(tq)
        s = once(s, "elif k in ('set_variable','change_variable','subtract_variable','multiply_variable'):",
                 "elif k in ('set_variable','change_variable','subtract_variable','multiply_variable','divide_variable'):")
        s = once(s, "                elif k=='subtract_variable':x.v[key]-=q\n",
                 "                elif k=='subtract_variable':x.v[key]-=q\n                elif k=='divide_variable':x.v[key]/=q\n")
        s = once(s, "            elif k=='set_global_flag':self.globalflags.add(v)\n",
                 "            elif k in ('floor_variable','ceiling_variable'):\n                import math\n                x.v[v]=(math.floor if k=='floor_variable' else math.ceil)(x.v[v])\n"
                 "            elif k=='set_global_flag':self.globalflags.add(v)\n")
        wr(tq, s)
    for f in (m / "tools").glob("test_*.py"):
        s = rd(f)
        if "'" + V_OLD + "'" in s: wr(f, s.replace("'" + V_OLD + "'", "'" + V_NEW + "'"))
    for lang in (m / "localisation").iterdir():
        for f in lang.glob("*.yml"):
            s = rd(f)
            if "§g" + V_OLD + "§!" in s: wr(f, s.replace("§g" + V_OLD + "§!", "§g" + V_NEW + "§!"), bom=True)
    for mod in mods:
        for f in [mod / "descriptor.mod", mod.parent / (mod.name + ".mod"), mod / "README.txt"]:
            if f.is_file(): wr(f, rd(f).replace(V_OLD, V_NEW))
    print(m, V_NEW, "| icons", len(tex), "rows,", len(set(tex.values())), "textures,", len(new), "new sprites | keypad: 10 digits, minus, erase, clear")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--game" in a: k = a.index("--game"); del a[k:k + 2]
    apply([Path(x) for x in a])
