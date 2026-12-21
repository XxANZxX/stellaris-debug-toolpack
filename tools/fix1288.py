#!/usr/bin/env python3
"""DTP 12.8.8. Run once on a 12.8.7 build:
    python3 -B dtp_toolpack/tools/fix1288.py dtp_toolpack [dtp_toolpack_uiod]
"Быстрые выдачи": everything through the calculator.
  - the preset rows (-500 ... 1000, 1 ... 100 years, "Бессрочно") are gone;
  - left: "Величина" and "Срок" fields (a click chooses what is typed), right: a 7x2 keypad
        1 2 3 4 5 - <-
        6 7 8 9 0 000 C
  - the line below carries the note of the category and the totals of monthly income.
"""
from pathlib import Path
import sys, re

V_OLD, V_NEW = "12.8.7", "12.8.8"
def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=False): p.write_text(("\ufeff" if bom else "") + s, encoding="utf-8", newline="\n")
def once(s, a, b):
    assert s.count(a) == 1, (a[:90], s.count(a))
    return s.replace(a, b)
def cv(w, op, v): return "check_variable = { which = %s value %s %s }" % (w, op, v)

BASE = "dtp_g_view = yes from = { check_variable = { which = dtp_g_mode value = 0 } }"
TERM = "OR = { %s AND = { has_country_flag = dtp_g_term NOT = { %s } } }" % (cv("dtp_g_cat", ">=", 6), cv("dtp_g_cat", "=", 5))
PRESET = re.compile(r"dtp_g_(?:v\d_\d+|y\d)$")
# keypad: two rows of seven, right of the fields
KX, KS, KW, KH = -350, 79, 74, 32
GRID = {"k1": (0, 0), "k2": (1, 0), "k3": (2, 0), "k4": (3, 0), "k5": (4, 0), "kneg": (5, 0), "kbs": (6, 0),
        "k6": (0, 1), "k7": (1, 1), "k8": (2, 1), "k9": (3, 1), "k0": (4, 1), "k000": (5, 1), "kclr": (6, 1)}
ROWS = (234, 272)
FX, FW = -564, 206          # fields
NOTE_W = 600                # notes in the line below (left), totals and the capital warning on the right

TXT = {
    "russian": {
        "dtp_g_k000": "000", "dtp_g_k000_tt": "Дописать три нуля: 15 и «000» дают 15000.",
        "dtp_g_noamt": "Величина:  §gзадана игрой§!", "dtp_g_once": "Срок:  §Yразово§!",
        "dtp_g_field_tt": "Величина. Пока поле подсвечено, цифры справа и клавиатура набирают её: цифры над буквами (или Alt+цифра), «-» на цифровом блоке — минус, Backspace — стереть, Delete — очистить. Нажмите на поле срока, чтобы набирать срок. Первая цифра после смены категории или поля начинает число заново.$LIM$",
        "dtp_g_fieldo_tt": "Величина. Нажмите, чтобы набирать её цифрами справа или с клавиатуры.",
        "dtp_g_khint": "§gНажмите на поле величины или срока и наберите число справа или с клавиатуры.§!",
        "LIM": " Пределы: бонусы от -1000 до 1000, доход от -10000 до 10000 в месяц, склад от 1 до 1000000."},
    "english": {
        "dtp_g_k000": "000", "dtp_g_k000_tt": "Append three zeros: 15 and '000' give 15000.",
        "dtp_g_noamt": "Amount:  §gset by the game§!", "dtp_g_once": "Term:  §Yone-off§!",
        "dtp_g_field_tt": "Amount. While the field is lit, the digits on the right and the keyboard type it: digits above the letters (or Alt+digit), '-' on the numpad for minus, Backspace to erase, Delete to clear. Click the term field to type the term. The first digit after a category or field switch starts a new number.$LIM$",
        "dtp_g_fieldo_tt": "Amount. Click to type it with the digits on the right or on the keyboard.",
        "dtp_g_khint": "§gClick the amount or term field and type the number on the right or on the keyboard.§!",
        "LIM": " Limits: bonuses -1000 to 1000, income -10000 to 10000 a month, stock 1 to 1000000."},
    "simp_chinese": {
        "dtp_g_k000": "000", "dtp_g_k000_tt": "追加三个零：15 加“000”得到 15000。",
        "dtp_g_noamt": "数值：§g由游戏设定§!", "dtp_g_once": "期限：§Y一次性§!",
        "dtp_g_field_tt": "数值。该栏高亮时，右侧数字和键盘输入数值：字母上方的数字键（或 Alt+数字），小键盘“-”为负号，Backspace 删除，Delete 清空。点击期限栏可改为输入期限。切换类别或输入栏后，第一个数字会重新开始输入。$LIM$",
        "dtp_g_fieldo_tt": "数值。点击后可用右侧数字或键盘输入。",
        "dtp_g_khint": "§g点击数值栏或期限栏，然后用右侧数字或键盘输入。§!",
        "LIM": "范围：加成 -1000 至 1000，收入每月 -10000 至 10000，库存 1 至 1000000。"}}
TF_TT = {"russian": [("цифры ниже", "цифры справа"), ("цифрами ниже", "цифрами справа")],
         "english": [("digits below", "digits on the right")], "simp_chinese": [("下方数字", "右侧数字")]}


def fire(cmd): return "effect = { hidden_effect = { from = { set_variable = { which = dtp_u_cmd value = %d } country_event = { id = dtpu.1 } } } }" % cmd
def bdef(name, pot, cmd):
    return "%s = {\n    potential = { %s %s }\n    allow = { always = yes }\n    %s\n}\n" % (name, BASE, pot, fire(cmd) if cmd else "effect = {  }")
def set_potential(s, name, pot):
    s2, c = re.subn(r"(?m)^(%s = \{\n    potential = \{ ).*( \}\n)" % name, lambda q: q.group(1) + BASE + " " + pot + q.group(2), s)
    assert c == 1, name
    return s2


def place(ln, x, y, w, h):
    ln2, c = re.subn(r"position=\{x=-?\d+ y=-?\d+\} size=\{x=\d+ y=\d+\}", "position={x=%d y=%d} size={x=%d y=%d}" % (x, y, w, h), ln, count=1)
    assert c == 1, ln[:80]
    return ln2


def gui_pass(f):
    out = []; gone = []; moved = set()
    for ln in rd(f).split("\n"):
        n = re.search(r'effectbuttonType=\{name="(dtp_g_\w+)"', ln)
        name = n.group(1)[6:] if n else None
        if name and PRESET.match("dtp_g_" + name):
            gone.append(ln); continue
        if name in GRID or (name and re.fullmatch(r"[qa]\d", name)):
            k = name if name in GRID else "k" + name[1]
            col, row = GRID[k]
            x, y = KX + KS * col, ROWS[row]
            ln = place(ln, x, y, 1, 1) if name.startswith("a") else place(ln, x, y, KW, KH)
            moved.add(name)
            out.append(ln)
            if name == "kclr":      # the new key goes next to C
                c0, r0 = GRID["k000"]
                out.append('effectbuttonType={name="dtp_g_k000" position={x=%d y=%d} size={x=%d y=%d} quadTextureSprite="GFX_dtp_btn_key" '
                           'effect="dtp_g_k000" font="cg_16b" buttonText="dtp_g_k000" tooltipText="dtp_g_k000_tt" clicksound=interface}'
                           % (KX + KS * c0, ROWS[r0], KW, KH))
            continue
        if name in ("field", "fieldo"):
            ln = place(ln, FX, 234, FW, 32); moved.add(name)
        elif name in ("tf", "tf0", "tfo", "tfo0"):
            ln = place(ln, FX, 272, FW, 32); moved.add(name)
        elif name in ("khint", "stock_note", "vanilla", "capital_info"):
            ln = place(ln, -668, 309, NOTE_W, 28); moved.add(name)
        elif name in ("sum4", "sum4i", "sum4b", "cap_warn"):
            ln = place(ln, -48, 309, 246, 28); moved.add(name)
        out.append(ln)
        if name == "force":
            out.append('effectbuttonType={name="dtp_g_noamt" position={x=-668 y=234} size={x=310 y=32} quadTextureSprite="GFX_dtp_label" '
                       'effect="dtp_g_noamt" font="cg_16b" buttonText="dtp_g_noamt" alwaysTransparent=yes}')
        if name == "time":
            out.append('effectbuttonType={name="dtp_g_once" position={x=-668 y=272} size={x=310 y=32} quadTextureSprite="GFX_dtp_label" '
                       'effect="dtp_g_once" font="cg_16b" buttonText="dtp_g_once" alwaysTransparent=yes}')
    want = set(GRID) - {"k000"} | {"q%d" % d for d in range(10)} | {"a%d" % d for d in range(10)} | \
        {"field", "fieldo", "tf", "tf0", "tfo", "tfo0", "khint", "stock_note", "vanilla", "capital_info", "sum4", "sum4i", "sum4b", "cap_warn"}
    assert moved == want, want ^ moved
    assert len(gone) == 36, len(gone)
    wr(f, "\n".join(out))
    return gone


def apply(mods):
    m = mods[0]
    be = m / "common/button_effects/dtp_gifts.txt"
    s = rd(be)
    assert "dtp_g_k000" not in s, "already 12.8.8"
    # 1. buttons: presets go, "000" and two labels come
    cmds = []
    for mm in list(re.finditer(r"(?m)^(dtp_g_(?:v\d_\d+|y\d)) = \{\n.*?^\}\n\n?", s, re.S)):
        cmds.append(int(re.search(r"dtp_u_cmd value = (\d+)", mm.group(0)).group(1)))
    s, n = re.subn(r"(?m)^dtp_g_(?:v\d_\d+|y\d) = \{\n.*?^\}\n\n?", "", s, flags=re.S)
    assert n == 36 and len(cmds) == 36, n
    s = set_potential(s, "dtp_g_khint", "from = { %s }" % cv("dtp_g_cat", "<=", 4))
    s = s.rstrip("\n") + "\n\n# 12.8.8: everything through the calculator\n" + \
        bdef("dtp_g_k000", "", 295) + "\n" + \
        bdef("dtp_g_noamt", "from = { %s }" % cv("dtp_g_cat", ">=", 6), 0) + "\n" + \
        bdef("dtp_g_once", "from = { %s }" % cv("dtp_g_cat", "=", 5), 0)
    wr(be, s)
    # 2. script: preset commands go, "000" comes; it counts as typing (no fresh start after it)
    se = m / "common/scripted_effects/dtp_gifts.txt"
    s = rd(se)
    for c in cmds:
        s, k = re.subn(r"(?m)^    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = %d \} .*\n" % c, "", s)
        assert k == 1, c
    k000 = ("    else_if = { limit = { check_variable = { which = dtp_u_cmd value = 295 } check_variable = { which = dtp_g_mode value = 0 } } "
            "if = { limit = { %s } if = { limit = { has_country_flag = dtp_g_fresh } set_variable = { which = dtp_g_y value = 0 } remove_country_flag = dtp_g_fresh } "
            "if = { limit = { check_variable = { which = dtp_g_y value > 0 } } set_variable = { which = dtp_g_y value = 500 } } } "
            "else = { if = { limit = { has_country_flag = dtp_g_fresh } set_variable = { which = dtp_g_amt value = 0 } remove_country_flag = dtp_g_fresh } "
            "if = { limit = { check_variable = { which = dtp_g_amt value <= 2000 } check_variable = { which = dtp_g_amt value >= -2000 } } "
            "multiply_variable = { which = dtp_g_amt value = 1000 } } "
            "else_if = { limit = { check_variable = { which = dtp_g_amt value > 0 } } set_variable = { which = dtp_g_amt value = 1000000 } } "
            "else = { set_variable = { which = dtp_g_amt value = -1000000 } } } }\n" % TERM)
    s = re.sub(r"(?m)^(    else_if = \{ limit = \{ check_variable = \{ which = dtp_u_cmd value = 294 \} .*\n)", lambda q: q.group(1) + k000, s, count=1)
    assert "value = 295 }" in s
    s = once(s, "NOT = { AND = { check_variable = { which = dtp_u_cmd value >= 280 } check_variable = { which = dtp_u_cmd value <= 292 } } }",
             "NOT = { OR = { AND = { check_variable = { which = dtp_u_cmd value >= 280 } check_variable = { which = dtp_u_cmd value <= 292 } } check_variable = { which = dtp_u_cmd value = 295 } } }")
    wr(se, s)
    # 3. GUI
    gone = []
    for mod in mods:
        f = mod / "interface/dtp_planet_editor.gui"
        if f.exists(): gone += gui_pass(f)
    # 4. texts: keys only the presets used go
    keys = set()
    for ln in gone: keys |= set(re.findall(r'(?:buttonText|tooltipText)="(\w+)"', ln))
    used = set()
    for mod in mods:
        for g in (mod / "interface").glob("*.gui"): used |= set(re.findall(r'(?:buttonText|tooltipText)="(\w+)"', rd(g)))
    drop = sorted(keys - used)
    assert "dtp_g_value_tt" in drop and "dtp_g_y7" in drop, drop
    for folder in sorted((m / "localisation").iterdir()):
        lang = folder.name if folder.name in TXT else "english"
        t = TXT[lang]
        f = folder / ("dtp_gifts_l_%s.yml" % folder.name)
        s = rd(f)
        for k in drop + ["dtp_g_field_tt", "dtp_g_fieldo_tt", "dtp_g_khint"]:
            s, n = re.subn(r"(?m)^ %s:\d* \".*\"\n" % k, "", s)
            assert n == 1, (folder.name, k, n)
        for k in ("dtp_g_tf_tt", "dtp_g_tfo_tt"):
            line = re.search(r'(?m)^ %s:.*$' % k, s).group(0); new = line
            for a, b in TF_TT[lang]: new = new.replace(a, b)
            assert new != line, (folder.name, k)
            s = s.replace(line, new)
        s = s.rstrip("\n") + "\n" + "".join(' %s:0 "%s"\n' % (k, v.replace("$LIM$", t["LIM"])) for k, v in t.items() if k != "LIM")
        wr(f, s, bom=True)
    # 5. README and version
    rm = m / "README.md"
    s = rd(rm)
    s = once(s, "# Debug Toolpack %s для Stellaris 4.6.x\n" % V_OLD,
             "# Debug Toolpack %s для Stellaris 4.6.x\n\n## %s\n"
             "- «Быстрые выдачи» целиком через калькулятор. Слева поля «Величина» и «Срок», справа цифры: 1–5, минус, «Стереть», 6–0, «000», «C». "
             "Нажмите на поле — и цифры (или клавиатура) набирают его. Ряды готовых значений убраны. Срок 0 — бессрочно, до 500 лет. "
             "Под калькулятором — пояснение категории и итог дохода за год и за срок.\n" % (V_NEW, V_NEW))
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
            wr(r, rd(r).replace("%s  ·" % V_OLD, "%s  ·" % V_NEW).replace("Debug Toolpack %s с модами" % V_OLD, "Debug Toolpack %s с модами" % V_NEW))
    print(m, V_NEW, "| presets removed:", len(cmds), "commands,", len(drop), "texts | keypad 7x2 with 000")


if __name__ == "__main__":
    apply([Path(x) for x in sys.argv[1:]])
