#!/usr/bin/env python3
"""DTP 12.8.0. Run once after upgrade70.py on a 12.7.0 build:
    python3 -B dtp_toolpack/tools/fix128.py dtp_toolpack [dtp_toolpack_uiod]
1. Red map marks come back. 12.7 hid them for the whole game when "Circles" was pressed
   (global flag dtp_starhide + removal of every marker megastructure). Now "Circles" leaves them alone,
   and a game hidden that way gets them back once (one-time, monthly pulse). The manual switch
   "Red marks over systems" in Systems still works.
2. "Map tool" (DTP Pointer ship) removed: HUD buttons, orders, events, effects, triggers. The ship
   component and design stay as inert definitions so old saves with a pointer ship load cleanly;
   such ships are removed on the next monthly pulse.
3. No "[...]" inside scripted_effects: the game reads "[" there as a macro ("Invalid macro entry").
4. Glyph rules of gen3 applied to all texts (12.2-12.7 strings skipped them): the game font lacks them.
"""
from pathlib import Path
import re, sys

V_OLD, V_NEW = "12.7.0", "12.8.0"
def rd(p): return p.read_text(encoding="utf-8-sig")
def wr(p, s, bom=None):
    if bom is None: bom = p.read_bytes()[:3] == b"\xef\xbb\xbf" if p.exists() else False
    p.write_bytes(("\ufeff" if bom else "").encode("utf-8") + s.encode("utf-8"))
def once(s, a, b):
    assert s.count(a) == 1, (a[:80], s.count(a)); return s.replace(a, b)

def apply(mods):
    m = mods[0]
    assert not (m / "events/dtp_fix128.txt").exists(), "already 12.8.0"
    # ---- 1. markers: Circles no longer hides them
    p = m / "events/dtp_quick_marks.txt"; s = rd(p)
    old = '''            if = {
                limit = { NOT = { has_global_flag = dtp_starhide } }
                set_global_flag = dtp_starhide
                every_system = { limit = { has_star_flag = dtp_marked } dx8ptj4 = yes }
            }
'''
    s = once(s, old, "            # 12.8.0: red map marks stay visible (12.7 hid them for the whole game here)\n")
    wr(p, s)
    # one-time restore + removal of pointer ships, on the monthly pulse
    p = m / "common/on_actions/dtp_on_actions.txt"; s = rd(p)
    s = once(s, "on_monthly_pulse = {\n\tevents = {\n\t\tdtp.1207\n", "on_monthly_pulse = {\n\tevents = {\n\t\tdtp.1207\n\t\tdtpfix.1\n")
    wr(p, s)
    wr(m / "events/dtp_fix128.txt", '''# Debug Toolpack 12.8.0 | one-time repairs for games saved with 12.6-12.7
namespace = dtpfix
event = {
\tid = dtpfix.1
\thide_window = yes
\tis_triggered_only = yes
\ttrigger = {
\t\tOR = {
\t\t\tNOT = { has_global_flag = dtp_fix128 }
\t\t\tany_country = { has_country_flag = dtp_pick_on }
\t\t}
\t}
\timmediate = {
\t\tdtp_fix128_marks = yes
\t\t# the removed "Map tool": its service ships go away
\t\tevery_country = {
\t\t\tlimit = { has_country_flag = dtp_pick_on }
\t\t\tremove_country_flag = dtp_pick_on
\t\t\tremove_country_flag = dtp_pick_busy
\t\t\tevery_owned_fleet = { limit = { has_fleet_flag = dtp_pick_tool } destroy_fleet = this }
\t\t}
\t}
}
''', bom=False)
    # the same one-time restore also runs on the first marks-panel command (no month to wait)
    qm = m / "common/scripted_effects/dtp_quick_marks.txt"      # same file as the quick marks effects (the offline tests read it)
    wr(qm, rd(qm).rstrip("\n") + "\n\n" + '''# Debug Toolpack 12.8.0 | red marks hidden by "Circles" in 12.7: show them again, once per game
dtp_fix128_marks = {
\toptimize_memory
\tif = {
\t\tlimit = { NOT = { has_global_flag = dtp_fix128 } }
\t\tset_global_flag = dtp_fix128
\t\tif = {
\t\t\tlimit = { has_global_flag = dtp_starhide }
\t\t\tremove_global_flag = dtp_starhide
\t\t\tevery_system = { limit = { has_star_flag = dtp_marked } dxiknko = yes }
\t\t\tlog = "DTP 12.8.0: red map marks restored"
\t\t}
\t}
}
''', bom=False)
    p = m / "events/dtp_quick_marks.txt"; s = rd(p)
    s = once(s, "    immediate = {\n\t\tdxxohrp = yes\n", "    immediate = {\n\t\tdtp_fix128_marks = yes\n\t\tdxxohrp = yes\n")
    wr(p, s)
    # ---- 2. remove "Map tool"
    for rel in ["common/scripted_actions/dtp_map_pick.txt", "common/on_actions/dtp_map_pick.txt", "common/button_effects/dtp_map_pick.txt",
                "events/dtp_map_pick.txt", "common/scripted_effects/dtp_map_pick.txt", "common/scripted_triggers/dtp_map_pick.txt"]:
        f = m / rel
        if f.exists(): f.unlink()
    d = m / "common/scripted_actions"
    if d.exists() and not any(d.iterdir()): d.rmdir()
    p = m / "common/component_templates/dtp_map_pick.txt"; s = rd(p)
    s = re.sub(r"\n\s*scripted_action = \{[^}]*\}", "", s)
    s = s.replace("# Debug Toolpack 12.6.0 | System targeting on the galaxy map",
                  "# Debug Toolpack 12.8.0 | the removed Map tool: inert definition kept for old saves")
    wr(p, s)
    for mod in mods:
        g = mod / "interface/dtp_planet_editor.gui"; s = rd(g)
        s2 = re.sub(r'(?m)^\s*effectbuttonType=\{name="dtp_pick_[a-z]+"[^\n]*\n', "", s)
        assert s2.count('name="dtp_pick_') == 0 and s.count('name="dtp_pick_') == 6, mod
        wr(g, s2)
    tips = 0
    for f in (m / "localisation").rglob("*.yml"):
        s = rd(f); t = s
        # the hint appended to three tooltips by 12.6.0
        t = re.sub(r'\\n(?:Для выбора звезды на карте нажмите «Прицел»[^"\\]*|To target a star on the map, use Map tool[^"\\]*|要在星图上直接选择恒星[^"\\]*)(?=")', "", t)
        tips += (s != t)
        t = t.replace("§g" + V_OLD + "§!", "§g" + V_NEW + "§!")
        if t != s: wr(f, t)
    # circles tooltip: no longer hides the red marks
    CIRC = {"Скрывает общие красные значки для всех до включения в «Системах». ": "Красные метки над системами остаются видны. ",
            "Hides public red markers for everyone until restored in Systems. ": "Red marks over systems stay visible. ",
            "公共红色图标将对所有人隐藏，可在“星系”中恢复。": "星系上方的红色标记保持可见。"}
    for f in (m / "localisation").rglob("*.yml"):
        s = rd(f); t = s
        for a, b in CIRC.items(): t = t.replace(a, b)
        if t != s: wr(f, t)
    # the Map tool texts: only the ship/part names stay (old saves show them until the ship is removed)
    KEEP = {"russian": ("Прицел DTP (удалён)", "Служебный корабль удалённого «Прицела» DTP. Исчезнет сам в начале месяца."),
            "simp_chinese": ("DTP 标记器（已移除）", "已移除的 DTP 标记器的服务舰船。将在月初自动消失。")}
    for f in (m / "localisation").rglob("dtp_map_pick_l_*.yml"):
        lang = f.parent.name
        nm, ds = KEEP.get(lang, ("DTP Pointer (removed)", "Service ship of the removed DTP Map tool. It disappears by itself at the start of a month."))
        wr(f, "l_%s:\n DTP_PICK_SENSOR:0 \"%s\"\n DTP_PICK_SENSOR_DESC:0 \"%s\"\n DTP_MapPointer:0 \"%s\"\n dtp_pick_fleet:0 \"%s\"\n" % (lang, nm, ds, nm, nm), bom=True)
    # README: the Map tool section goes, a 12.8.0 note comes
    p = m / "README.md"
    if p.exists():
        s = rd(p)
        s = re.sub(r"### Прицел DTP\n.*?(?=\n## )", "", s, flags=re.S)
        s = s.replace("**Видимость.** При нажатии «Кружки • орг.» общие красные значки отключаются для всей партии. Раздел «Системы» позволяет вернуть их переключателем «Красные метки над системами».",
                      "**Видимость.** Красные метки над системами видны на галактической карте; «Кружки • орг.» их больше не выключают (12.8.0). Скрыть их можно переключателем «Красные метки над системами» в разделе «Системы».")
        s = s.replace("# Debug Toolpack 12.7.0 для Stellaris 4.6.x", "# Debug Toolpack 12.8.0 для Stellaris 4.6.x\n\n## 12.8.0\n- Красные метки над отмеченными системами снова видны на галактической карте. В 12.7 кнопка «Кружки • орг.» выключала их для всей партии — больше не выключает, а в партиях, где они уже были скрыты так, метки вернутся сами в начале следующего месяца.\n- Раздел «Прицел» (служебный корабль для выбора звезды) убран. Если корабль «Прицел DTP» уже есть в партии, он исчезнет сам в начале месяца.\n- Записи в журнал игры из общих эффектов больше не содержат квадратных скобок: игра читала их там как макрос («Invalid macro entry»).", 1)
        wr(p, s)
    # ---- 3. no "[" in scripted_effects log lines
    nb = 0
    for f in (m / "common/scripted_effects").glob("*.txt"):
        s = rd(f)
        t = re.sub(r'(log = "[^"\n]*")', lambda q: re.sub(r"\s*\S*\[[^\]]*\]", "", q.group(1)), s)
        if t != s: wr(f, t); nb += s.count("[") - t.count("[")
    for f in (m / "common/scripted_effects").glob("*.txt"):
        assert "[" not in rd(f), f
    # ---- 4. glyphs: the same rules as gen3 (screenshots 22.10: missing glyphs show as "?" or squares).
    # 12.2-12.7 texts were written past gen3 and never went through them.
    LATIN = [("—", "-"), ("–", "-"), ("−", "-"), ("…", "..."), ("●", "*"), ("○", "o"), ("•", "|"), ("·", "|"), ("’", "'"), ("‘", "'"),
             ("“", "'"), ("”", "'"), ("«", "<"), ("»", ">"), ("‹", "<"), ("›", ">"), ("→", "->"), ("←", "<-"), ("±", "+/-"), ("▶", ">")]
    GLY = {"russian": [("·", "•"), ("●", "•"), ("○", "o"), ("‹", "<"), ("›", ">"), ("→", "»"), ("←", "«"), ("±", "~"), ("▶", "»"), ("…", "...")],
           "simp_chinese": [("●", "*"), ("○", "o"), ("‹", "<"), ("›", ">"), ("«", "<"), ("»", ">"), ("−", "-"), ("→", "->"), ("←", "<-"), ("±", "~"), ("▶", ">")]}
    ng = 0
    for f in (m / "localisation").rglob("*.yml"):
        s = rd(f); t = s
        for a, b in GLY.get(f.parent.name, LATIN): t = t.replace(a, b)
        if t != s: wr(f, t); ng += 1
    # ---- offline tests: the Map tool ones go, version checks follow
    for t in ["test_map_pick.py", "test_map70.py"]:
        f = m / "tools" / t
        if f.exists(): f.unlink()
    for f in (m / "tools").glob("test_*.py"):
        s = rd(f)
        if "'" + V_OLD + "'" in s: wr(f, s.replace("'" + V_OLD + "'", "'" + V_NEW + "'"))
    # ---- version
    for mod in mods:
        for f in [mod / "descriptor.mod", mod.parent / (mod.name + ".mod"), mod / "README.txt"]:
            if f.is_file(): wr(f, rd(f).replace(V_OLD, V_NEW))
    print(m, V_NEW, "| marks back, Map tool removed, tips", tips, "| brackets removed", nb, "| glyph files", ng)

if __name__ == "__main__":
    apply([Path(x) for x in sys.argv[1:]])
