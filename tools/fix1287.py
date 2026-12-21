#!/usr/bin/env python3
"""DTP 12.8.7. Run once on a 12.8.6 build:
    python3 -B dtp_toolpack/tools/fix1287.py dtp_toolpack [dtp_toolpack_uiod]
"Быстрые выдачи": the term is typed like everywhere else (GM: field + digits, 0..500 years).
  - a term field next to "Срок"; clicking a field chooses what the keypad (and the keyboard) types:
    the amount or the term. Game effects and capitals (no amount) always type the term;
  - presets 1, 5, 10, 50, 100 years and "Бессрочно" stay, 3 and 20 go (they are typed now);
  - the yearly/term total of monthly income works for any term.
"""
from pathlib import Path
import sys, re

V_OLD, V_NEW = "12.8.6", "12.8.7"
def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=False): p.write_text(("\ufeff" if bom else "") + s, encoding="utf-8", newline="\n")
def once(s, a, b):
    assert s.count(a) == 1, (a[:90], s.count(a))
    return s.replace(a, b)
def cv(w, op, v): return "check_variable = { which = %s value %s %s }" % (w, op, v)

BASE = "dtp_g_view = yes from = { check_variable = { which = dtp_g_mode value = 0 } }"
TERM = "OR = { %s AND = { has_country_flag = dtp_g_term NOT = { %s } } }" % (cv("dtp_g_cat", ">=", 6), cv("dtp_g_cat", "=", 5))
FOCUSABLE = cv("dtp_g_cat", "<=", 4)          # categories with both an amount and a term
DIG = [1, 2, 3, 4, 5, 6, 7, 8, 9, 0]
# row 272: label, term field, six presets
TF_X, TF_W = -564, 118
PRESETS = [("y0", 0), ("y2", 1), ("y3", 2), ("y5", 3), ("y6", 4), ("y7", 5)]
PX0, PSTEP, PW = -440, 106, 101

TXT = {
    "russian": {
        "dtp_g_tf": "  §Y[From.dtp_g_y]§! г.", "dtp_g_tf0": "  §Yбессрочно§!",
        "dtp_g_tf_tt": "Срок в годах. Сейчас цифры ниже и клавиатура набирают срок. Чтобы набирать величину (если она есть), нажмите на её поле. 0 — бессрочно, больше 500 лет нельзя. Год — 360 игровых дней.",
        "dtp_g_tfo_tt": "Срок в годах. Нажмите, чтобы набирать его цифрами ниже или с клавиатуры. 0 — бессрочно, больше 500 лет нельзя. Год — 360 игровых дней.",
        "dtp_g_fieldo_tt": "Величина. Нажмите, чтобы набирать её цифрами ниже или с клавиатуры.",
        "FIELD_ADD": " Чтобы набрать срок, нажмите на поле срока выше.",
        "CLR_ADD": " Для срока 0 означает «бессрочно».",
        "dtp_g_khint": "§gклавиатура тоже работает§!", "CAP": "§YОдна столица на державу§!"},
    "english": {
        "dtp_g_tf": "  §Y[From.dtp_g_y]§! y", "dtp_g_tf0": "  §Ypermanent§!",
        "dtp_g_tf_tt": "Term in years. The digits below and the keyboard type the term now. Click the amount field (if there is one) to type the amount. 0 means permanent, 500 years at most. A year is 360 game days.",
        "dtp_g_tfo_tt": "Term in years. Click to type it with the digits below or on the keyboard. 0 means permanent, 500 years at most. A year is 360 game days.",
        "dtp_g_fieldo_tt": "Amount. Click to type it with the digits below or on the keyboard.",
        "FIELD_ADD": " To type the term, click the term field above.",
        "CLR_ADD": " For the term, 0 means permanent.",
        "dtp_g_khint": "§gthe keyboard works too§!", "CAP": "§YOne capital per empire§!"},
    "simp_chinese": {
        "dtp_g_tf": "  §Y[From.dtp_g_y]§! 年", "dtp_g_tf0": "  §Y永久§!",
        "dtp_g_tf_tt": "期限（年）。下方数字和键盘现在输入期限。如有数值栏，点击它可改为输入数值。0 表示永久，最多 500 年。一年为 360 个游戏日。",
        "dtp_g_tfo_tt": "期限（年）。点击后可用下方数字或键盘输入。0 表示永久，最多 500 年。一年为 360 个游戏日。",
        "dtp_g_fieldo_tt": "数值。点击后可用下方数字或键盘输入。",
        "FIELD_ADD": "要输入期限，请点击上方的期限栏。",
        "CLR_ADD": "对于期限，0 表示永久。",
        "dtp_g_khint": "§g也可以用键盘输入§!", "CAP": "§Y每个帝国仅一颗首都§!"}}


def fire(cmd): return "effect = { hidden_effect = { from = { set_variable = { which = dtp_u_cmd value = %d } country_event = { id = dtpu.1 } } } }" % cmd
def bdef(name, pot, cmd):
    return "%s = {\n    potential = { %s %s }\n    allow = { always = yes }\n    %s\n}\n" % (name, BASE, pot, fire(cmd) if cmd else "effect = {  }")


def drop_def(s, name):
    a = re.search(r"(?m)^%s = \{\n.*?^\}\n\n?" % name, s, re.S)
    assert a, name
    return s[:a.start()] + s[a.end():]


def set_potential(s, name, pot):
    s2, c = re.subn(r"(?m)^(%s = \{\n    potential = \{ ).*( \}\n)" % name, lambda q: q.group(1) + BASE + " " + pot + q.group(2), s)
    assert c == 1, name
    return s2


def script_lines():
    def br(cmd, body, extra=""):
        return ("    else_if = { limit = { check_variable = { which = dtp_u_cmd value = %d } check_variable = { which = dtp_g_mode value = 0 }%s } %s }"
                % (cmd, extra, body))
    amount_digit = ("if = { limit = { has_country_flag = dtp_g_fresh } "
                    "if = { limit = { check_variable = { which = dtp_g_amt value < 0 } } set_country_flag = dtp_g_kneg } "
                    "set_variable = { which = dtp_g_amt value = 0 } remove_country_flag = dtp_g_fresh } "
                    "if = { limit = { check_variable = { which = dtp_g_amt value <= 200000 } check_variable = { which = dtp_g_amt value >= -200000 } } "
                    "multiply_variable = { which = dtp_g_amt value = 10 } "
                    "if = { limit = { OR = { check_variable = { which = dtp_g_amt value < 0 } AND = { check_variable = { which = dtp_g_amt value = 0 } has_country_flag = dtp_g_kneg } } } "
                    "change_variable = { which = dtp_g_amt value = -%d } } else = { change_variable = { which = dtp_g_amt value = %d } } }")
    term_digit = ("if = { limit = { has_country_flag = dtp_g_fresh } set_variable = { which = dtp_g_y value = 0 } remove_country_flag = dtp_g_fresh } "
                  "if = { limit = { check_variable = { which = dtp_g_y value <= 99 } } multiply_variable = { which = dtp_g_y value = 10 } change_variable = { which = dtp_g_y value = %d } } "
                  "if = { limit = { check_variable = { which = dtp_g_y value > 500 } } set_variable = { which = dtp_g_y value = 500 } }")
    out = {}
    for d in range(10):
        out[280 + d] = br(280 + d, "if = { limit = { %s } %s } else = { %s }" % (TERM, term_digit % d, amount_digit % (d, d)))
    out[290] = br(290, "if = { limit = { NOT = { check_variable = { which = dtp_g_amt value = 0 } } } multiply_variable = { which = dtp_g_amt value = -1 } } "
                       "else_if = { limit = { has_country_flag = dtp_g_kneg } remove_country_flag = dtp_g_kneg } else = { set_country_flag = dtp_g_kneg }",
                  " %s NOT = { %s }" % (cv("dtp_g_cat", "<=", 4), TERM))
    out[291] = br(291, "remove_country_flag = dtp_g_fresh if = { limit = { %s } divide_variable = { which = dtp_g_y value = 10 } floor_variable = dtp_g_y } "
                       "else = { divide_variable = { which = dtp_g_amt value = 10 } "
                       "if = { limit = { check_variable = { which = dtp_g_amt value < 0 } } ceiling_variable = dtp_g_amt } else = { floor_variable = dtp_g_amt } }" % TERM)
    out[292] = br(292, "remove_country_flag = dtp_g_fresh if = { limit = { %s } set_variable = { which = dtp_g_y value = 0 } } "
                       "else = { set_variable = { which = dtp_g_amt value = 0 } remove_country_flag = dtp_g_kneg }" % TERM)
    focus = ("    else_if = { limit = { check_variable = { which = dtp_u_cmd value = 293 } check_variable = { which = dtp_g_mode value = 0 } } remove_country_flag = dtp_g_term }\n"
             "    else_if = { limit = { check_variable = { which = dtp_u_cmd value = 294 } check_variable = { which = dtp_g_mode value = 0 } %s } set_country_flag = dtp_g_term }"
             % FOCUSABLE)
    return out, focus


# Totals: variables are fixed point (about +/-2.1 million), so the term total is shown only when |year| * term fits.
BIG_OLD = re.compile(r"(?m)^    if = \{ limit = \{ check_variable = \{ which = dtp_g_y value = 100 \}.*\n    else_if = \{ limit = \{ check_variable = \{ which = dtp_g_y value = 50 \}.*\n    else_if = \{ limit = \{ check_variable = \{ which = dtp_g_y value = 20 \}.*\n")
BIG_NEW = ("    if = { limit = { check_variable = { which = dtp_g_y value > 0 } } "
           "set_variable = { which = dtp_g_ck value = 2000000 } divide_variable = { which = dtp_g_ck value = dtp_g_y } "
           "set_variable = { which = dtp_g_cd value = dtp_g_cy } subtract_variable = { which = dtp_g_cd value = dtp_g_ck } "
           "if = { limit = { check_variable = { which = dtp_g_cd value > 0 } } set_variable = { which = dtp_g_big value = 1 } } "
           "set_variable = { which = dtp_g_cd value = dtp_g_cy } change_variable = { which = dtp_g_cd value = dtp_g_ck } "
           "if = { limit = { check_variable = { which = dtp_g_cd value < 0 } } set_variable = { which = dtp_g_big value = 1 } } }\n")


def gui_pass(f):
    s = rd(f)
    out = []; seen = set()
    for ln in s.split("\n"):
        n = re.search(r'effectbuttonType=\{name="(dtp_g_\w+)"', ln)
        name = n.group(1) if n else None
        if name in ("dtp_g_y1", "dtp_g_y4"):
            seen.add(name); continue
        for k, j in PRESETS:
            if name == "dtp_g_" + k:
                ln, c = re.subn(r"position=\{x=-?\d+ y=272\} size=\{x=\d+ y=32\}",
                                "position={x=%d y=272} size={x=%d y=32}" % (PX0 + PSTEP * j, PW if k != "y7" else 198 - (PX0 + PSTEP * j)), ln)
                assert c == 1, name
                seen.add(name)
        if name == "dtp_g_cap_warn":
            ln = once(ln, 'position={x=-668 y=309} size={x=866 y=28}', 'position={x=-48 y=309} size={x=246 y=28}')
            ln = once(ln, 'buttonText="dtp_g_cap_warn" alwaysTransparent=yes}', 'buttonText="dtp_g_cap_warn" tooltipText="dtp_g_cap_warn_tt"}')
            seen.add(name)
        if name == "dtp_g_field":
            out.append(ln.replace('quadTextureSprite="GFX_dtp_field"', 'quadTextureSprite="GFX_dtp_btn_on"'))
            out.append(re.sub(r'name="dtp_g_field" (.*?) quadTextureSprite="GFX_dtp_field" effect="dtp_g_field" (.*?) tooltipText="dtp_g_field_tt"',
                              r'name="dtp_g_fieldo" \1 quadTextureSprite="GFX_dtp_field" effect="dtp_g_fieldo" \2 tooltipText="dtp_g_fieldo_tt" clicksound=interface', ln))
            assert 'dtp_g_fieldo_tt' in out[-1] and 'GFX_dtp_btn_on' in out[-2]
            seen.add(name); continue
        out.append(ln)
        if name == "dtp_g_time":
            for nm, spr, txt, tt in (("dtp_g_tf", "GFX_dtp_btn_on", "dtp_g_tf", "dtp_g_tf_tt"), ("dtp_g_tf0", "GFX_dtp_btn_on", "dtp_g_tf0", "dtp_g_tf_tt"),
                                     ("dtp_g_tfo", "GFX_dtp_field", "dtp_g_tf", "dtp_g_tfo_tt"), ("dtp_g_tfo0", "GFX_dtp_field", "dtp_g_tf0", "dtp_g_tfo_tt")):
                out.append('effectbuttonType={name="%s" position={x=%d y=272} size={x=%d y=32} quadTextureSprite="%s" effect="%s" font="cg_16b" '
                           'buttonText="%s" tooltipText="%s"%s}' % (nm, TF_X, TF_W, spr, nm, txt, tt, " clicksound=interface" if "o" in nm[8:] else ""))
            seen.add(name)
    want = {"dtp_g_y1", "dtp_g_y4", "dtp_g_field", "dtp_g_time", "dtp_g_cap_warn"} | {"dtp_g_" + k for k, _ in PRESETS}
    assert seen == want, want ^ seen
    wr(f, "\n".join(out))


def apply(mods):
    m = mods[0]
    be = m / "common/button_effects/dtp_gifts.txt"
    assert "dtp_g_tfo0" not in rd(be), "already 12.8.7"
    # 1. buttons
    s = rd(be)
    for k in ("dtp_g_y1", "dtp_g_y4"): s = drop_def(s, k)
    s = set_potential(s, "dtp_g_field", "from = { %s NOT = { %s } }" % (cv("dtp_g_cat", "<=", 5), TERM))
    for d in DIG:
        s = set_potential(s, "dtp_g_k%d" % d, "from = { NOT = { has_country_flag = dtp_kbd_off } }")
        s = set_potential(s, "dtp_g_q%d" % d, "from = { has_country_flag = dtp_kbd_off }")
        s = set_potential(s, "dtp_g_a%d" % d, "")
    s = set_potential(s, "dtp_g_kneg", "from = { %s NOT = { %s } }" % (cv("dtp_g_cat", "<=", 4), TERM))
    s = set_potential(s, "dtp_g_kbs", "")
    s = set_potential(s, "dtp_g_kclr", "")
    s = set_potential(s, "dtp_g_khint", "from = { NOT = { %s } NOT = { %s } }" % (cv("dtp_g_cat", "=", 4), cv("dtp_g_cat", "=", 7)))
    yz = cv("dtp_g_y", "=", 0)
    s = s.rstrip("\n") + "\n\n# 12.8.7: term field (typed like the GM years field); a click on a field chooses what the keypad types\n" + \
        bdef("dtp_g_fieldo", "from = { %s has_country_flag = dtp_g_term }" % FOCUSABLE, 293) + "\n" + \
        bdef("dtp_g_tf", "from = { %s NOT = { %s } }" % (TERM, yz), 0) + "\n" + \
        bdef("dtp_g_tf0", "from = { %s %s }" % (TERM, yz), 0) + "\n" + \
        bdef("dtp_g_tfo", "from = { %s NOT = { has_country_flag = dtp_g_term } NOT = { %s } }" % (FOCUSABLE, yz), 294) + "\n" + \
        bdef("dtp_g_tfo0", "from = { %s NOT = { has_country_flag = dtp_g_term } %s }" % (FOCUSABLE, yz), 294)
    wr(be, s)
    # 2. script
    se = m / "common/scripted_effects/dtp_gifts.txt"
    s = rd(se)
    for c in (261, 264):
        s, n = re.subn(r"(?m)^    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = %d \} .*\n" % c, "", s)
        assert n == 1, c
    new, focus = script_lines()
    for cmd, line in new.items():
        s, n = re.subn(r"(?m)^    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = %d \} check_variable = \{ which = dtp_g_cat .*$" % cmd,
                       lambda q: line + ("\n" + focus if cmd == 292 else ""), s)
        assert n == 1, cmd
    s, n = BIG_OLD.subn(BIG_NEW, s)
    assert n == 1
    wr(se, s)
    ws = m / "events/dtp_workshop.txt"
    t = rd(ws); a = "set_country_flag = dtp_g_fresh remove_country_flag = dtp_g_kneg"
    assert t.count(a) == 2      # both ways into the section start with the amount
    wr(ws, t.replace(a, a + " remove_country_flag = dtp_g_term"))
    # 3. GUI (base and UIOD)
    for mod in mods:
        f = mod / "interface/dtp_planet_editor.gui"
        if f.exists(): gui_pass(f)
    # 4. texts in every language folder (EN for the copies)
    for folder in sorted((m / "localisation").iterdir()):
        lang = folder.name if folder.name in TXT else "english"
        t = TXT[lang]
        f = folder / ("dtp_gifts_l_%s.yml" % folder.name)
        s = rd(f)
        for k in ("dtp_g_y1", "dtp_g_y4"):
            s, n = re.subn(r"(?m)^ %s:\d* \".*\"\n" % k, "", s)
            assert n == 1, (folder.name, k)
        for k, add in (("dtp_g_field_tt", t["FIELD_ADD"]), ("dtp_g_kclr_tt", t["CLR_ADD"])):
            s, n = re.subn(r'(?m)^( %s:\d* ".*)"$' % k, lambda q: q.group(1) + add + '"', s)
            assert n == 1, (folder.name, k)
        s, n = re.subn(r'(?m)^ dtp_g_cap_warn:\d* "(.*)"$', lambda q: ' dtp_g_cap_warn:0 "%s"\n dtp_g_cap_warn_tt:0 "%s"' % (t["CAP"], q.group(1)), s)
        assert n == 1, folder.name
        s, n = re.subn(r'(?m)^ dtp_g_khint:\d* ".*"$', ' dtp_g_khint:0 "%s"' % t["dtp_g_khint"], s)
        assert n == 1
        s = s.rstrip("\n") + "\n" + "".join(' %s:0 "%s"\n' % (k, v) for k, v in t.items()
                                           if k.startswith("dtp_g_") and k != "dtp_g_khint")
        wr(f, s, bom=True)
    # 5. README, version
    rm = m / "README.md"
    s = rd(rm)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % V_OLD,
             "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- «Быстрые выдачи»: срок набирается так же, как в остальных разделах, — цифрами или с клавиатуры, от 0 (бессрочно) до 500 лет. "
             "Нажмите на поле срока рядом со словом «Срок», и цифры начнут набирать срок; нажмите на поле величины, чтобы вернуться к величине. "
             "Для игровых эффектов и столиц (у них нет величины) цифры всегда набирают срок. Готовые кнопки 1, 5, 10, 50, 100 лет и «Бессрочно» остались.\n"
             "- Итог дохода за срок считается для любого срока.\n" % (V_NEW, V_NEW))
    s = s.replace("Убедитесь, что в окне DTP указана версия %s." % V_OLD, "Убедитесь, что в окне DTP указана версия %s." % V_NEW)
    wr(rm, s)
    for lang in (m / "localisation").iterdir():
        for f in lang.glob("*.yml"):
            t = rd(f)
            if "§g%s§!" % V_OLD in t: wr(f, t.replace("§g%s§!" % V_OLD, "§g%s§!" % V_NEW), bom=True)
    f = m / "tools/test_native_icons.py"
    wr(f, once(rd(f), "'%s' in labels['dqoi186k']" % V_OLD, "'%s' in labels['dqoi186k']" % V_NEW))
    for mod in mods:
        for f in (mod / "descriptor.mod", mod.parent / (mod.name + ".mod")):
            if f.is_file(): wr(f, rd(f).replace('version="%s"' % V_OLD, 'version="%s"' % V_NEW))
        r = mod / "README.txt"
        if r.is_file():
            t = rd(r).replace("%s  ·" % V_OLD, "%s  ·" % V_NEW).replace("Debug Toolpack %s с модами" % V_OLD, "Debug Toolpack %s с модами" % V_NEW)
            wr(r, t)
    print(m, V_NEW, "| term typed 0-500 years, field focus, presets 1 5 10 50 100 permanent")


if __name__ == "__main__":
    apply([Path(x) for x in sys.argv[1:]])
