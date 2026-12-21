# -*- coding: utf-8 -*-
# 11.2: РЕДАКТОР ДЕРЖАВЫ И ВИДА — отдельное окно (как редактор держав игры). Выполняется внутри gen3.py (exec):
# пользуется его button(), act(), B(), GUI/META/L. Окно встраивается в main_bottom.gui (нижняя панель игры всегда на экране),
# чтобы main.gui не превысил предел размера файла.
# Правила: всё, что игра обычно запрещает (условия potential/possible из файлов игры), помечено красным знаком.
# Без принудительного режима такое не нажимается; в принудительном — можно, пометка остаётся.
import eddata as _ed

EW, EH = 1120, 820
EX0, EXW = 220, EW - 220 - 14            # рабочая область
EY0 = 152                                # верх сетки карточек
ECOLS, ECW, ECH, EGAP = 3, (EXW - 12) // 3, 38, 6
EROWS = (EH - 104 - EY0) // (ECH + EGAP)
EPER = EROWS * ECOLS

EDOPEN = "has_country_flag = dtp_ed_open"
def EDP(tab=None, cat=None, pg=None, extra=""):
    c = [EDOPEN] + ([chk("dtp_edtab", tab)] if tab else []) + ([chk("dtp_edcat", cat)] if cat else []) + ([chk("dtp_edpg", pg)] if pg else [])
    return B("from", *c) + ("\n" + extra if extra else "")
def eb(name, ru, en, x, y, w, h=30, pot="", allow="", effect="", tt=None, sprite="GFX_dtp_btn", label=False, left=False, font="cg_16b", transp=False):
    tren(ru, en)
    if tt:
        tt = (tt[0].replace("\n", "\\n"), tt[1].replace("\n", "\\n"))      # в yml перевод строки пишется как \n
        tren(tt[0], tt[1])
    k = button("ed_" + name, ru, x, y, w, h, potential=pot, allow=allow, effect=effect, tt=tt[0] if tt else ("" if label else None), sprite=sprite, label=label, font=font, where="editor")
    if left: GUI[-1]["left"] = META[-1]["left"] = True
    if transp: GUI[-1]["transp"] = True
    return k
def elab(name, ru, en, x, y, w, pot="", h=24, font="cg_16b", sprite="GFX_dtp_label"):
    return eb(name, ru, en, x, y, w, h, pot=pot, sprite=sprite, label=True, font=font)

# ---- условия на державу A (у каждого игрока своя A) и на её основной вид
TRG.append(B("dtp_tcx", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "$T$ = yes"))))
# 11.2.10: условие на вид — выбранный вид игрока (если выбран), иначе основной вид державы A
TRG.append(B("dtp_spx", orchain(lambda k: B("OR", B("AND", "exists = event_target:dtp_tsp_%d" % k, B("event_target:dtp_tsp_%d" % k, "$T$ = yes")),
                                                  B("AND", "NOT = { exists = event_target:dtp_tsp_%d }" % k, B("event_target:dtp_tc_%d" % k, B("owner_species", "$T$ = yes")))))))
_OKN = {}
def okx(name, body, sp=False):
    """Именованное условие «игра это разрешает» (в области державы или её вида)."""
    nm = "dtp_ok_" + name
    if nm not in _OKN:
        _OKN[nm] = "trivial" if not (body or "").strip() else 1      # условий нет — красная метка не нужна
        TRG.append(B(nm, body or "always = yes"))
    return ("dtp_spx = { T = %s }" if sp else "dtp_tcx = { T = %s }") % nm
# 11.5.5: что даёт черта / модель / этика / перк / политика — строки модификаторов с названиями из самой игры ($mod_…$)
_BADM = ("crime", "upkeep", "cost", "usage", "devastation", "unemployment", "decline", "war_exhaustion", "_unrest", "deviancy", "_jobs_bonus_workforce_mult_neg")
def MODS(mods, head=""):
    out = []
    for kk, fv in mods:
        if fv == 0 or "attunement" in kk: continue         # служебные модификаторы покровителей Завесы — не показываем
        pct = abs(fv) < 5 and (kk.endswith(("_mult", "pop_happiness", "_tolerance", "_speed", "_chance", "approval")) or (abs(fv) < 1 and fv != round(fv) and not kk.endswith("_add")))
        good = (fv > 0) != any(b_ in kk for b_ in _BADM)
        val = ("%+g%%" % round(fv * 100, 1)) if pct else ("%+g" % round(fv, 2))
        nm = MODNAME(kk)
        if nm: out.append("%s%s§! %s" % ("§G" if good else "§R", val.replace("-", "−"), nm))
    return ("\n" + head + "\n".join(out)) if out else ""
FORCE_FROM = B("from", "dtp_force_active = yes")
# 12.1.6: «что это даёт» целиком — бонусы (и при каких условиях), ресурсы, активные действия. Данные — fxdesc.py (из файлов игры).
# Строки собираются сразу на трёх языках; китайские строки регистрируются в FXZH (gen3 добавляет их к i18n/zh_map.json).
import fxdesc as _FXM
from i18n_zh import tmpl as _fxtmpl
FXG = _FXM.Game(VC, os.environ.get("DTP_VLOC"))
FXZH = {}
def _fxz(en, zh):
    """Китайский перевод строки подсказки (шаблон: числа и $ключи$ — подстановки)."""
    _l1, te, ae = _fxtmpl(en); _l2, tz, az = _fxtmpl(zh)
    if ae == az: FXZH.setdefault(te, tz)
    return en
def _fxrow(ru, en, zh=None):
    _fxz(en, zh if zh is not None else en); return (ru, en)
def _yrs(d):
    if not d: return None
    if d % 360 == 0:
        y = int(d // 360); f = "год" if y % 10 == 1 and y % 100 != 11 else ("года" if 2 <= y % 10 <= 4 and not 12 <= y % 100 <= 14 else "лет")
        return ("на %d %s" % (y, f), "for %d year%s" % (y, "" if y == 1 else "s"), "持续%d年" % y)
    return ("на %d дн." % d, "for %d days" % d, "持续%d天" % d)
def _fxmodlines(mods):
    t = MODS(mods)
    return [_fxrow(x, x) for x in t.split("\n") if x] if t else []
def _fxcond(c):
    lab = _FXM.cond_label(c, FXG.has_loc)
    if lab[0] == "FE": return None
    if lab[0] == "?": lab = ("при особых условиях", "under special conditions", "特殊条件下")
    return _fxrow("§H%s:§!" % (lab[0][:1].upper() + lab[0][1:]),
                  "§H%s:§!" % (lab[1][:1].upper() + lab[1][1:]), "§H%s：§!" % lab[2])
def FX_MODS(groups, scaled_note=None):
    """Бонусы группами: сначала постоянные, затем «условие: бонусы». [(рус., англ.)]"""
    rows, plain, cnd, sc = [], [], [], False
    for c, mods, scaled in groups:
        sc = sc or scaled
        if c is None: plain += mods
        else: cnd.append((c, mods))
    rows += _fxmodlines(plain)
    # «при особых условиях» (условие игры не переводится в короткую подпись) — только если больше показать нечего
    lab = [(c, mods, _FXM.cond_label(c, FXG.has_loc)[0]) for c, mods in cnd]
    known = bool(rows) or any(l not in ("?", "FE") and _fxmodlines(m) for c, m, l in lab)
    for c, mods, l in lab:
        if l == "?" and known: continue
        h = _fxcond(c)
        if h is None: continue
        ml = _fxmodlines(mods)
        if ml: rows += [h] + ml
    if rows and sc and scaled_note: rows.append(_fxrow(*scaled_note))
    return rows
_FXRES = {"cost": ("Стоимость:", "Cost:", "费用："), "upkeep": ("Содержание в месяц:", "Monthly upkeep:", "每月维护费："),
          "produces": ("Производство в месяц:", "Monthly production:", "每月产出：")}
def FX_RES(res, kinds=("cost", "upkeep", "produces")):
    rows = []
    def line(kd, vals):
        bad = kd != "produces"
        vals = [(r, n) for r, n in vals if n and FXG.has_loc(r)]
        if not vals: return None
        t = "   ".join("£%s£ %s%g§!" % (r, "§Y" if kd == "cost" else ("§R" if (n > 0) == bad else "§G"), n) for r, n in vals)
        return _fxrow(t, t)
    for kd in kinds:
        grp = res.get(kd) or []
        if not grp: continue
        main = [v for c, v in grp if c is None]
        body = []
        if kd == "cost":                                    # цена — обычная (без условий) или первая из вариантов
            l = line(kd, [x for v in (main or [grp[0][1]]) for x in v])
            if l: body.append(l)
        else:
            l = line(kd, [x for v in main for x in v])
            if l: body.append(l)
            for c, v in grp:
                if c is None: continue
                h = _fxcond(c); l = line(kd, v)
                if h and l: body += [h, l]
        if body: rows += [_fxrow("§g%s§!" % _FXRES[kd][0], "§g%s§!" % _FXRES[kd][1], "§g%s§!" % _FXRES[kd][2])] + body
    return rows
def FX_EFF(items, depth=0):
    """Активные действия (эффект игры) — строки; скрытое игрой не показываем."""
    rows, other = [], 0
    for it in items:
        if it[0] == "tt":
            v = FXG.loc["russian"].get(it[1], "") + FXG.loc["english"].get(it[1], "")
            if "[" in v: continue                          # текст с [скриптом] вне окна игры не раскрывается
            rows.append(_fxrow("$%s$" % it[1], "$%s$" % it[1]))
        elif it[0] == "mod":
            y = _yrs(it[2])
            mods = FXG.smods.get(it[1], [])
            if FXG.has_loc(it[1]):
                rows.append(_fxrow("§H$%s$§!%s" % (it[1], (" (" + y[0] + ")") if y else ""), "§H$%s$§!%s" % (it[1], (" (" + y[1] + ")") if y else ""),
                                   "§H$%s$§!%s" % (it[1], ("（" + y[2] + "）") if y else "")))
            elif y:
                rows.append(_fxrow("§H%s:§!" % (y[0][:1].upper() + y[0][1:]), "§H%s:§!" % (y[1][:1].upper() + y[1][1:]), "§H%s：§!" % y[2]))
            rows += _fxmodlines(mods)
        elif it[0] == "res":
            line = "£%s£ %s%+g§!" % (it[1], "§G" if it[2] > 0 else "§R", it[2])
            if FXG.has_loc(it[1]): rows.append(_fxrow(line, line))
        elif it[0] == "mres":
            if FXG.has_loc(it[1]):
                n = ("%g" % it[2])
                rows.append(_fxrow("£%s£ §G+%s§! месячного дохода" % (it[1], n), "£%s£ §G+%s§! months of income" % (it[1], n), "£%s£ §G+%s§! 个月的收入" % (it[1], n)))
        elif it[0] == "cond" and depth < 2:
            sub = FX_EFF(it[2], depth + 1)
            if not sub: continue
            if it[1] == "else": h = _fxrow("§HИначе:§!", "§HOtherwise:§!", "§H否则：§!")
            else: h = _fxcond(it[1])
            if h is None: continue
            rows += [h] + sub
        else: other += 1
    if other and depth == 0 and rows:
        rows.append(_fxrow("§gи другие действия игры§!", "§gand other game actions§!", "§g以及游戏的其他行动§!"))
    return rows
def FX_JOIN(head, rows):
    """(рус., англ.) блока «заголовок + строки» или ("", "")."""
    if not rows: return ("", "")
    h = _fxrow(*head) if head else None
    rr = ([h] if h else []) + rows
    return ("\n" + "\n".join(r[0] for r in rr), "\n" + "\n".join(r[1] for r in rr))
_FXKB = {}
def FXK(folder, k, head=None, static_refs=False):
    """(рус., англ.) «что даёт» объект игры из папки folder (бонусы постоянные и при условиях). Пусто — ("", "")."""
    if folder not in _FXKB: _FXKB[folder] = _ed.top(os.path.join(VC, folder + "/*.txt"))
    b = _FXKB[folder].get(k)
    if not b: return ("", "")
    return FX_JOIN(head, FX_MODS(FXG.groups(b[0], static_refs=static_refs)))
loc("dtp_ed_lock", "§RИгра обычно это запрещает§! (этики, правление, другие модели, вид или происхождение). Включите §Yпринудительный режим§! внизу окна, чтобы поставить всё равно.")
tren(L["dtp_ed_lock"], "§RThe game normally forbids this§! (ethics, authority, other civics, species or origin). Turn on §Yforce mode§! at the bottom of the window to set it anyway.")
def LOCKED(ok):  # нажать можно, если: уже есть (снять можно всегда) / игра разрешает / принудительный режим
    return "custom_tooltip = { fail_text = dtp_ed_lock %s }" % B("OR", FORCE_FROM, ok)
GSPR = {}
def gspr(tex):
    if not tex: return None
    return GAME_SPR.setdefault(tex, "GFX_dtp_gi_" + re.sub(r"\W", "_", tex.split("/")[-1][:-4]))
def card(name, ru, en, x, y, w, pot, tex, has, ok, effect, p, tt_ru, tt_en, sp=False, need=None, soft=None, light=False, pad=None):
    """Карточка как в редакторе игры: значок игры + название; зелёная рамка — есть у A; красный знак — игра запрещает."""
    allow = need_perm(p) + "\n" + (need or N_TC())
    okall = B("AND", ok, soft) if soft else ok      # soft — правило только для обычного режима (очки этик): в принудительном не считается
    if ok is not None: allow += "\n" + LOCKED(B("OR", has, okall) if has else okall)
    pad = pad if pad is not None else ("              " if tex else "  ")        # 11.2.5: в русском шрифте пробел уже — отступ больше (текст наезжал на значок)
    k = eb(name, pad + ru, pad + en, x, y, w, ECH, pot=pot, allow=allow, effect=effect, tt=(tt_ru, tt_en), left=True, sprite=("GFX_dtp_ecl" if light else "GFX_dtp_ec") if tex else "GFX_dtp_btn")
    GUI[-1]["quiet"] = True              # карточек сотни — без звука щелчка файл окна меньше
    if tex:
        g = dict(GUI[-1]); m = dict(META[-1])
        GUI.append(dict(g, key=k + "_ic", x=x + 5, y=y + 4, w=30, h=30, sprite=gspr(tex), label=True, eff=k, left=False, transp=True, tt=None))
        META.append(dict(m, key=k + "_ic", x=x + 5, y=y + 4, w=30, h=30, sprite=gspr(tex), label=True, text=""))
        L[k + "_ic"] = ""
    # 11.7.4: рамка и метка — только картинка поверх карточки: alwaysTransparent пропускает щелчок и наведение к карточке
    # (проверено в 11.6 на плашке окна). Раньше они повторяли условия и действие карточки — 4,5 тыс. лишних копий (~100 МБ).
    if has:
        eb(name + "_h", "", "", x, y, w, ECH, pot=pot + "\n" + has, sprite="GFX_dtp_sg", transp=True, label=True); GUI[-1]["passthru"] = True
    if ok is not None and (soft or _OKN.get(re.search(r"T = (\w+)", ok).group(1)) != "trivial"):
        bad = ("NOT = { %s }" % ok) if not soft else B("OR", "NOT = { %s }" % ok, B("AND", "NOT = { %s }" % FORCE_FROM, "NOT = { %s }" % soft))
        eb(name + "_x", "", "", x + w - 20, y + 3, 17, 17, pot=pot + "\ndtp_has_tc = yes\n" + bad, sprite="GFX_dtp_sr", transp=True, label=True); GUI[-1]["passthru"] = True
    return k
def slot(i, cols=ECOLS, w=None, row0=0, x0=EX0, cw=None):
    w = w or ECW
    return x0 + (i % cols) * (w + EGAP), EY0 + (row0 + i // cols) * (ECH + EGAP), w
def pages(name, tab, cat, n):
    """Кнопки страниц внизу рабочей области."""
    if n <= 1: return
    y = EH - 96
    elab("%s_pl" % name, "Страница:", "Page:", EX0, y + 4, 100, pot=EDP(tab, cat))
    for p in range(1, n + 1):
        x = EX0 + 104 + (p - 1) * 46
        eb("%s_p%d_on" % (name, p), str(p), str(p), x, y, 42, 30, pot=EDP(tab, cat, p), sprite="GFX_dtp_btn_on",
           tt=("Открыта страница %d." % p, "Page %d is open." % p))
        eb("%s_p%d" % (name, p), str(p), str(p), x, y, 42, 30, pot=EDP(tab, cat, extra=B("from", "NOT = { %s }" % chk("dtp_edpg", p))),
           effect=B("from", setv("dtp_edpg", p)), tt=("Открыть страницу %d." % p, "Open page %d." % p))
def subtabs(tab, items, dy=0):
    """Подразделы (как вкладки «Обычные / Корпорации / …» в редакторе игры)."""
    w = (EXW - 6 * (len(items) - 1)) // len(items)
    for i, (c, ru, en) in enumerate(items):
        x = EX0 + i * (w + 6)
        eb("t%d_c%d_on" % (tab, c), ru, en, x, EY0 - 42 + dy, w, 34, pot=EDP(tab, c), sprite="GFX_dtp_tab_on", tt=("Открыт подраздел «%s»." % ru, "Sub-section '%s' is open." % en))
        eb("t%d_c%d" % (tab, c), ru, en, x, EY0 - 42 + dy, w, 34, pot=EDP(tab, extra=B("from", "NOT = { %s }" % chk("dtp_edcat", c))),
           effect=B("from", setv("dtp_edcat", c), setv("dtp_edpg", 1)), sprite="GFX_dtp_tab", tt=("Открыть подраздел «%s»." % ru, "Open the '%s' sub-section." % en))
def grid_items(tab, cat, items, mk, cols=ECOLS, w=None, dy=0):
    """Раскладка карточек по страницам: mk(i, item, x, y, w, pot)."""
    per = (EROWS - (dy + ECH + EGAP - 1) // (ECH + EGAP)) * cols
    for i, it in enumerate(items):
        pg, j = i // per + 1, i % per
        x, y, ww = slot(j, cols=cols, w=w); y += dy
        mk(i, it, x, y, ww, EDP(tab, cat, pg))
    pages("g%d_%s" % (tab, cat or 0), tab, cat, (len(items) + per - 1) // per)

HINT = ("§gзелёная рамка — есть у державы A · §R●§!§g — игра обычно запрещает (только в принудительном режиме)§!",
        "§ggreen frame — empire A has it · §R●§!§g — normally forbidden by the game (force mode only)§!")
SPX = SP   # основной вид A → event_target:dtp_sp

# ================================================================ КАРКАС ОКНА (в стиле главной панели: шапка, карточка A, навигация, баннер раздела, рамка группы)
lab("ed_bg", "", 0, 0, EW, h=EH, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_panel"
lab("ed_decor", "", EW - 186, 4, 180, h=90, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_decor"
lab("ed_logo", "", 16, 12, 34, h=34, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_ico9"
elab("title", "§YРЕДАКТОР§!", "§YEDITOR§!", 58, 8, 200, pot=EDP(), h=24, font="malgun_goth_24")
elab("title2", "§gдержавы и её вида§!", "§gempire & species§!", 60, 32, 200, pot=EDP(), h=20)
# карточка A — как в главной панели: значок «A», название, вид и форма правления
lab("ed_card", "", 268, 6, 520, h=52, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_card"
lab("ed_badge", "", 280, 18, 28, h=28, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_badge_a"
for k in range(1, MAXP + 1):
    pk = EDP(extra=B("from", chk("dtp_pidx", k)))
    elab("a_%d" % k, "§Y[dtp_tc_%d.GetName]§!" % k, "§Y[dtp_tc_%d.GetName]§!" % k, 318, 8, 350, pot=pk + "\nexists = event_target:dtp_tc_%d" % k, h=26, font="malgun_goth_24")
    elab("s_%d" % k, "§gдержава A ·§! [dtp_tc_%d.GetSpeciesName] §g·§! [dtp_tc_%d.GetGovernmentName]" % (k, k), "§gempire A ·§! [dtp_tc_%d.GetSpeciesName] §g·§! [dtp_tc_%d.GetGovernmentName]" % (k, k),
         318, 34, 360, pot=pk + "\nexists = event_target:dtp_tc_%d" % k, h=20)
    elab("a_%d_x" % k, "§gДержава A не выбрана: «Я» или выбор в панели DTP§!", "§gEmpire A not selected: 'Me' or pick in the DTP panel§!", 318, 18, 410,
         pot=pk + "\nNOT = { exists = event_target:dtp_tc_%d }" % k)
eb("me", "Я", "Me", 734, 14, 46, 36, pot=EDP(), effect=INIT + "\n" + B("from", "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }",
   tt=("Редактировать вашу собственную державу. Другую державу выберите в панели DTP (раздел «Держава») или кнопкой «Изменять эту державу» в окне планеты/флота.",
       "Edit your own empire. Pick another empire in the DTP panel (Empire section) or with 'Edit this empire' in a planet/fleet window."))
# 11.9: редактор — отдельное окно (событие с custom_gui), закрывается кнопкой «Закрыть» окна (вариант события, см. gen3 DTP_WIN).
eb("back", "Панель DTP", "DTP panel", EW - 282, 14, 166, 36, pot=EDP(), effect=B("from", "set_country_flag = dtp_open"),
   tt=("Показать главную панель Debug Toolpack (редактор остаётся открытым).", "Show the main Debug Toolpack panel (the editor stays open)."))
ETABS = [(1, "Этика и правление", "Ethics & authority"), (2, "Гражданские модели", "Civics"), (3, "Традиции", "Traditions"),
         (4, "Перки возвышения", "Ascension perks"), (5, "Политика", "Policies"), (6, "Черты вида", "Species traits"),
         (7, "Права вида", "Species rights"), (10, "Портрет вида", "Species portrait"), (8, "Облик и название", "Look & name"), (11, "Лидеры", "Leaders"),
         (12, "Технологии", "Technologies"), (13, "Указы", "Edicts"), (14, "Флот и армии", "Fleets & armies"), (9, "Модификаторы", "Modifiers")]
# 12.0 (4.6 «Corona Borealis», дополнение Willpower): вкладка «Идеология» — только если в игре есть идеологии
IDEO = os.path.isdir(os.path.join(VC, "ideologies"))
if IDEO: ETABS.insert(ETABS.index((13, "Указы", "Edicts")) + 1, (15, "Идеология", "Ideology"))
# 12.1: вкладка «Сенат» — все резолюции Галактического сообщества (принять сразу / на голосование / отменить)
SENATE = os.path.isdir(os.path.join(VC, "resolutions"))
if SENATE: ETABS.insert(ETABS.index((14, "Флот и армии", "Fleets & armies")), (16, "Сенат", "Senate"))
# 12.1.6: вкладка «Реликвии» — выдать или забрать любую реликвию игры (common/relics), сбросить перезарядку
RELICS = os.path.isdir(os.path.join(VC, "relics"))
if RELICS: ETABS.insert(ETABS.index((14, "Флот и армии", "Fleets & armies")), (17, "Реликвии и экспонаты", "Relics & specimens"))
ETT = {1: ("Этики державы (обычные и фанатичные), коллективное сознание и форма правления.", "Empire ethics (regular and fanatic), gestalt consciousness and authority."),
       2: ("Все гражданские модели игры: обычные, корпоративные, коллективного разума, машинные и особые.", "All civics in the game: regular, corporate, hive mind, machine and special."),
       3: ("Деревья традиций: принять целиком или убрать.", "Tradition trees: adopt fully or remove."),
       4: ("Перки возвышения: добавить или убрать.", "Ascension perks: add or remove."),
       5: ("Политики державы: выбрать вариант каждой политики.", "Empire policies: pick an option for each policy."),
       6: ("Черты основного вида державы A.", "Traits of empire A's main species."),
       7: ("Гражданство, уровень жизни, служба, рабство, чистки основного вида A.", "Citizenship, living standard, service, slavery, purge of A's main species."),
       10: ("Класс вида и все портреты класса — как в редакторе вида игры.", "Species class and all portraits of the class — like the game's species editor."),
       8: ("Облик кораблей и городов, флаг, название державы и вида.", "Ship and city style, flag, empire and species name."),
       9: ("Бонусы и штрафы державы A: свои модификаторы Toolpack и модификаторы самой игры.", "Bonuses and penalties for empire A: Toolpack modifiers and the game's own modifiers."),
       11: ("Лидеры державы A: выбрать лидера, изменить уровень, возраст, класс, черты; создать, передать или убить лидера.", "Leaders of empire A: pick a leader, change level, age, class, traits; create, give away or kill a leader."),
       12: ("Технологии державы A: изучить по одной или разом по областям и уровням, завершить текущие исследования.", "Technologies of empire A: research one by one or in bulk by area and tier, finish current research."),
       13: ("Указы державы A: включить любой указ, кампанию или амбицию бесплатно.", "Edicts of empire A: enact any edict, campaign or ambition for free."),
       14: ("Флоты и армии державы A: корабли по проектам A по номерам, копии корабля флота F, проекты получателя B, правка флота F, армии.",
            "Fleets and armies of empire A: ships by A's designs by number, copies of fleet F's ship, recipient B's designs, editing fleet F, armies.")}
ETT[16] = ("Все резолюции Галактического сообщества по разделам, как в окне сообщества игры: принять сразу, поставить на голосование или отменить. Инициатор — держава A, цель резолюций с целью — получатель B.",
           "All Galactic Community resolutions by section, as in the game's community window: pass now, propose for a vote or cancel. The proposer is empire A; targeted resolutions aim at recipient B.")
ETT[17] = ("Реликвии и экспонаты державы A: выдать или забрать любую реликвию игры (основные и Великого архива), любой экспонат Великого архива по типам, открыть витрину, сбросить перезарядку реликвий.",
           "Empire A's relics and specimens: give or take away any relic in the game (main and Grand Archive), any Grand Archive specimen by type, unlock an exhibit, reset the relic cooldown.")
ETT[15] = ("Идеология державы A (дополнение Willpower): создать, принять, отказаться, сила идеологии, переброс принципов, идеологический соперник.",
           "Empire A's ideology (Willpower DLC): create, adopt, abandon, ideological strength, reroll tenets, ideological rival.")
ESUB = {17: ("реликвии · экспонаты Великого архива", "relics · Grand Archive specimens"), 16: ("резолюции сообщества", "community resolutions"), 1: ("этики · коллективное сознание · правление", "ethics · gestalt · authority"), 2: ("как при создании державы", "as in empire creation"),
        3: ("деревья целиком", "whole trees"), 4: ("добавить или убрать", "add or remove"), 5: ("вариант каждой политики", "an option for each policy"),
        6: ("черты выбранного вида державы A", "traits of the selected species of A"), 7: ("права выбранного вида державы A", "rights of the selected species of A"), 10: ("класс · все портреты класса", "class · all portraits of the class"),
        8: ("корабли · города · флаг · название", "ships · cities · flag · name"), 9: ("бонусы и штрафы державы A", "bonuses and penalties of empire A"),
        11: ("лидер · черты · уровень · возраст", "leader · traits · level · age"),
        12: ("изучить по одной или разом", "one by one or in bulk"), 13: ("включить бесплатно", "enact for free"),
        14: ("корабли по проектам · флот F · армии", "ships by design · fleet F · armies"),
        15: ("создать · принять · сила · принципы", "create · adopt · strength · tenets")}
# 11.7: вкладка «Лидеры» — лидер в редакторе: общая цель dtp_lv (редактор открыт только у одного игрока; dtp_vsync сбрасывает её,
# если лидер не из державы A). При открытии вкладки без выбранного лидера выбирается правитель A.
LV_AUTO = B("if", B("limit", "NOT = { exists = event_target:dtp_lv }", "exists = event_target:dtp_t"),
            B("event_target:dtp_t", B("if", B("limit", "exists = ruler"), B("ruler", "save_global_event_target_as = dtp_lv"))))
lab("ed_navbg", "", 8, 64, 206, h=EH - 72, potential=B("from", EDOPEN), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_frame"
elab("navh", "§gРАЗДЕЛЫ§!", "§gSECTIONS§!", 22, 70, 180, pot=EDP(), h=22)
ED_TABFX = {}
for i, (t, ru, en) in enumerate(ETABS):
    y = 96 + i * 40                         # 11.8: 14 вкладок — шаг 40 (подпись «зелёная рамка» ниже, на EH-150)
    _fx = B("from", setv("dtp_edtab", t), setv("dtp_edcat", 1), setv("dtp_edpg", 1)) + ("\n" + INIT + "\ndtp_load = yes\ndtp_esl_fill = yes" if t in (6, 7, 10) else "") \
          + ("\n" + INIT + "\ndtp_load = yes\ndtp_esl_fill = yes\n" + LV_AUTO if t == 11 else "")
    if DTP_WIN:      # 11.9.9: вкладки — варианты события (у каждой вкладки своё окно, см. gen3 «окна вкладок»)
        ED_TABFX[t] = _fx
    else:
        eb("tab%d_on" % t, ru, en, 14, y, 194, 36, pot=EDP(t), sprite="GFX_dtp_ednav_on", tt=ETT[t])
        eb("tab%d" % t, ru, en, 14, y, 194, 36, pot=EDP(extra=B("from", "NOT = { %s }" % chk("dtp_edtab", t))), effect=_fx, sprite="GFX_dtp_ednav", tt=ETT[t])
    # шапка раздела — баннер, как в главной панели (значок раздела — значок самой игры)
    lab("ed_ban%d" % t, "", EX0, 62, EXW, h=40, potential=B("from", EDOPEN, chk("dtp_edtab", t)), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_ebanner_%d" % t
    elab("bt%d" % t, ru.upper(), en.upper(), EX0 + 50, 66, 500, pot=EDP(t), h=30, font="large_title_font")
    elab("bs%d" % t, "§g%s§!" % ESUB[t][0], "§g%s§!" % ESUB[t][1], EX0 + 560, 72, EXW - 570, pot=EDP(t), h=22)
lab("ed_grp", "", EX0 - 6, EY0 - 46, EXW + 12, h=EH - 104 - EY0 + 50, potential=B("from", EDOPEN, "NOT = { %s }" % chk("dtp_edtab", 1)), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_group"
# раздел 1: две отдельные рамки — «Этика» слева, «Форма правления» справа
# 12.0 (4.6): третья ступень этик — абсолютная (3 очка); если в игре её нет — две колонки, как раньше
ABS_ETH = os.path.exists(os.path.join(VC, "ethics", "00_ethics.txt")) and "ethic_absolute_" in open(os.path.join(VC, "ethics", "00_ethics.txt"), encoding="utf-8-sig", errors="ignore").read()
ECW_E = 186 if ABS_ETH else 280            # ширина карточки этики
ETW = (3 if ABS_ETH else 2) * ECW_E + (2 if ABS_ETH else 1) * EGAP      # ширина блока этик
AUX = EX0 + ETW + 26                      # левый край блока правления
AUW = EX0 + EXW - AUX
lab("ed_grp_e", "", EX0 - 6, EY0 - 46, ETW + 12, h=EH - 104 - EY0 + 50, potential=B("from", EDOPEN, chk("dtp_edtab", 1)), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_group"
lab("ed_grp_a", "", AUX - 6, EY0 - 46, AUW + 12, h=EH - 104 - EY0 + 50, potential=B("from", EDOPEN, chk("dtp_edtab", 1)), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_group"
_LGY = EH - 110 if DTP_WIN else EH - 150      # 11.9.9: под столбиком вкладок — кнопка «Закрыть»
_NOT16 = B("from", "NOT = { %s }" % chk("dtp_edtab", 16))
elab("lg1", "§Gзелёная рамка§! — есть у A", "§Ggreen frame§! — A has it", 18, _LGY, 190, pot=EDP() + "\n" + _NOT16)
elab("lg2", "§R●§! — игра обычно запрещает", "§R●§! — normally forbidden", 18, _LGY + 24, 190, pot=EDP())
elab("lg1s", "§Gзелёная рамка§! — действует", "§Ggreen frame§! — active", 18, _LGY - 24, 190, pot=EDP(16))
elab("lg1y", "§Yжёлтая рамка§! — голосуется", "§Yyellow frame§! — in vote", 18, _LGY, 190, pot=EDP(16))
# низ окна: итог действия и принудительный режим
for nm, ru, en, cond, spr in [("r_idle", "   §gИтог последнего действия появится здесь§!", "   §gThe result of your last action will appear here§!", "NOT = { is_variable_set = dtp_last_ok }", "GFX_dtp_res_idle"),
                              ("r_ok", "   §GГОТОВО§!  ·  изменение применено к державе A", "   §GDONE§!  ·  the change was applied to empire A", chk("dtp_last_ok", 1), "GFX_dtp_res_ok"),
                              ("r_deny", "   §RОТКАЗАНО§!  ·  нет права — его выдаёт ХОСТ в разделе «Доступ»", "   §RDENIED§!  ·  no permission — the HOST grants it in the Access section", chk("dtp_last_ok", 0), "GFX_dtp_res_bad"),
                              ("r_fail", "   §HНЕ ВЫПОЛНЕНО§!  ·  держава A не выбрана или исчезла", "   §HNOT DONE§!  ·  empire A is not selected or no longer exists", chk("dtp_last_ok", 2), "GFX_dtp_res_warn")]:
    elab(nm, ru, en, EX0, EH - 54, EXW - 330, pot=EDP(extra=B("from", cond)), h=44, sprite=spr)
eb("force_on", "Принудительный режим: ВЫКЛ", "Force mode: OFF", EW - 324, EH - 54, 310, 44, pot=EDP(extra=B("from", "NOT = { has_country_flag = dtp_force_mode }")),
   allow=need_perm("force"), effect=B("from", B("if", B("limit", "dtp_has_perm = { P = force }"), "set_country_flag = dtp_force_mode")) + "\ndtp_result = { CODE = 30 }",
   tt=("Сейчас действуют правила игры: помеченное §R●§! поставить нельзя. Нажмите, чтобы включить принудительный режим — тогда можно всё.",
       "The game's rules apply now: items marked §R●§! cannot be set. Click to turn on force mode — then everything is allowed."))
eb("force_off", "Принудительный режим: ВКЛ", "Force mode: ON", EW - 324, EH - 54, 310, 44, pot=EDP(extra=B("from", "has_country_flag = dtp_force_mode")),
   effect=B("from", "remove_country_flag = dtp_force_mode") + "\ndtp_result = { CODE = 30 }", sprite="GFX_dtp_btn_warn",
   tt=("Принудительный режим включён: можно ставить и то, что игра обычно запрещает (помечено §R●§!). Нажмите, чтобы выключить.",
       "Force mode is on: you can set things the game normally forbids (marked §R●§!). Click to turn it off."))
def head(tab, ru, en, y=EY0 - 40):
    elab("h%d" % tab, ru, en, EX0 + 6, y + 4, EXW - 12, pot=EDP(tab), h=28)

# ================================================================ 1. ЭТИКА И ПРАВЛЕНИЕ
AXES = [("militarist", "pacifist"), ("pacifist", "militarist"), ("xenophobe", "xenophile"), ("xenophile", "xenophobe"),
        ("authoritarian", "egalitarian"), ("egalitarian", "authoritarian"), ("spiritualist", "materialist"), ("materialist", "spiritualist")]
ETH_RU = dict(ETHICS)
_EMODS = _ed.ethic_mods(VC)
ETH_EN = {"militarist": "Militarist", "pacifist": "Pacifist", "xenophobe": "Xenophobe", "xenophile": "Xenophile", "authoritarian": "Authoritarian",
          "egalitarian": "Egalitarian", "spiritualist": "Spiritualist", "materialist": "Materialist"}
def _pts(excl, amount):
    """«очков этик у остальных осей не меньше amount» (фанатичная = 2, абсолютная = 3)."""
    ts = []
    for a, _o in AXES:
        if a in excl: continue
        ts += ["has_ethic = ethic_%s" % a, "has_ethic = ethic_fanatic_%s" % a, B("AND", "has_ethic = ethic_fanatic_%s" % a)]
        if ABS_ETH: ts += ["has_ethic = ethic_absolute_%s" % a] * 3
    return B("calc_true_if", "amount >= %d" % amount, *ts)        # «amount = N» у игры — ровно N; нужно «не меньше»
def _tiers(a):
    """ступени этики: (ключ, очки)."""
    return [("ethic_%s" % a, 1), ("ethic_fanatic_%s" % a, 2)] + ([("ethic_absolute_%s" % a, 3)] if ABS_ETH else [])
elab("e1h", "§YЭТИКА§!  §gвсего 3 очка · противоположные несовместимы§!", "§YETHICS§!  §g3 points total · opposites are incompatible§!", EX0 + 4, EY0 - 42, ETW - 8, pot=EDP(1), h=24)
_ECOLH = [("§gобычная — 1 очко§!", "§gregular — 1 point§!"), ("§gфанатичная — 2 очка§!", "§gfanatic — 2 points§!"), ("§gабсолютная — 3 очка§!", "§gabsolute — 3 points§!")]
for _c in range(3 if ABS_ETH else 2):
    elab("e1c%d" % (_c + 1), _ECOLH[_c][0], _ECOLH[_c][1], EX0 + _c * (ECW_E + EGAP) + 40, EY0 - 20, ECW_E - 40, pot=EDP(1), h=18)
elab("a1h", "§YФОРМА ПРАВЛЕНИЯ§!", "§YAUTHORITY§!", AUX + 4, EY0 - 42, AUW - 8, pot=EDP(1), h=24)
elab("a1c", "§gэтики подстроятся сами§!", "§gethics adjust automatically§!", AUX + 4, EY0 - 20, AUW - 8, pot=EDP(1), h=18)
_TIER_RU = {1: "добавить этику", 2: "сделать этику фанатичной (2 очка)", 3: "сделать этику абсолютной (3 очка — все очки державы)"}
_TIER_EN = {1: "add the ethic", 2: "make the ethic fanatic (2 points)", 3: "make the ethic absolute (3 points — all of the empire's points)"}
_TPFX = {1: ("", ""), 2: ("Фан. ", "Fan. "), 3: ("Абс. ", "Abs. ")}
for i, (a, o) in enumerate(AXES):
    y = EY0 + i * (ECH + EGAP) + (i // 2) * 10          # противоположные этики — парой, между парами промежуток
    base = ["NOT = { has_ethic = ethic_gestalt_consciousness }", "NOR = { %s }" % " ".join("has_ethic = %s" % k for k, _ in _tiers(o))]
    for n, (key, pts) in enumerate(_tiers(a)):
        tag = {1: "", 2: "f_", 3: "a_"}[pts]
        has = "has_ethic = %s" % key
        ok = okx("eth_%s%s" % (tag, a), "\n".join(base)); pt = okx("ethp_%s%s" % (tag, a), "NOT = { %s }" % _pts((a, o), 4 - pts))     # 11.2.7: очки — только в обычном режиме
        others = [k for k, _ in _tiers(a) if k != key]
        # 12.0: абсолютная этика — 3 очка, все очки державы; закрытая этика Гейм-мастера (1 очко) с ней не помещается —
        # игра отказывала правлению (error.log: «ethic_dtp_gamemaster cannot be added»), поэтому на время абсолютной этики её снимаем
        _gm = [B("if", B("limit", "has_ethic = ethic_dtp_gamemaster"), "country_remove_ethic = ethic_dtp_gamemaster")] if pts == 3 else []
        fx = B("event_target:dtp_t", B("if", B("limit", has), "country_remove_ethic = %s" % key),
               B("else", *_gm, *[B("if", B("limit", "has_ethic = %s" % k), "country_remove_ethic = %s" % k) for k in others], "country_add_ethic = %s" % key))
        TRG.append(B("dtp_has_e%s_%s" % ({1: "", 2: "f", 3: "a"}[pts], a), has))
        tex = "gfx/interface/icons/ethics/%s.dds" % key
        # 12.0: в три колонки — только название этики (ступень — в заголовке колонки): с приставкой текст наезжал на значок
        ru_n, en_n = ETH_RU[a], ETH_EN[a]
        if not ABS_ETH and pts == 2: ru_n, en_n = "Фанат. " + ETH_RU[a].lower(), "Fanatic " + ETH_EN[a].lower()
        card(("eth_" if pts == 1 else "ethf_" if pts == 2 else "etha_") + a, ru_n, en_n, EX0 + n * (ECW_E + EGAP), y, ECW_E, EDP(1), tex,
             "dtp_tcx = { T = dtp_has_e%s_%s }" % ({1: "", 2: "f", 3: "a"}[pts], a), ok, act("state", fx, 20), "state",
             "§Y$%s$§!\n$%s_desc$%s\n\n§gНажмите: %s; если уже есть — убрать.§!" % (key, key, FXK("ethics", key)[0], _TIER_RU[pts]),
             "§Y$%s$§!\n$%s_desc$%s\n\n§gClick: %s; if already present — remove it.§!" % (key, key, FXK("ethics", key)[1], _TIER_EN[pts]), soft=pt)
TRG.append(B("dtp_has_e_gestalt", "has_ethic = ethic_gestalt_consciousness"))
_REGULAR_ETH = [k for a, _o in AXES for k, _p in _tiers(a)]
ok_g = okx("eth_gestalt", "OR = { has_authority = auth_hive_mind has_authority = auth_machine_intelligence }")
elab("e1g", "§gили, для коллективного и машинного разума:§!", "§gor, for hive minds and machine intelligences:§!", EX0 + 4, EY0 + 8 * (ECH + EGAP) + 3 * 10 + 6, ETW - 8, pot=EDP(1), h=18)
card("eth_gestalt", "Коллективное сознание", "Gestalt Consciousness", EX0, EY0 + 8 * (ECH + EGAP) + 3 * 10 + 28, ETW, EDP(1), "gfx/interface/icons/ethics/ethic_gestalt_consciousness.dds",
     "dtp_tcx = { T = dtp_has_e_gestalt }", ok_g,
     act("state", B("event_target:dtp_t", B("if", B("limit", "has_ethic = ethic_gestalt_consciousness"), "country_remove_ethic = ethic_gestalt_consciousness"),
                     B("else", *[B("if", B("limit", "has_ethic = %s" % e), "country_remove_ethic = %s" % e) for e in _REGULAR_ETH], "country_add_ethic = ethic_gestalt_consciousness")), 20), "state",
     "§Y$ethic_gestalt_consciousness$§!\n$ethic_gestalt_consciousness_desc$\n\n§gНажмите: заменить все этики на коллективное сознание; если уже есть — убрать. Игра разрешает его только при коллективном или машинном разуме.§!",
     "§Y$ethic_gestalt_consciousness$§!\n$ethic_gestalt_consciousness_desc$\n\n§gClick: replace all ethics with gestalt consciousness; if present — remove it. The game allows it only for hive minds and machine intelligences.§!")
_AUTH_RU = dict(AUTHS); _AUTH_RU["auth_ancient_machine_intelligence"] = "Древний машинный разум"
_AUTH_EN = {"auth_democratic": "Democratic", "auth_oligarchic": "Oligarchic", "auth_dictatorial": "Dictatorial", "auth_imperial": "Imperial",
            "auth_corporate": "Corporate", "auth_hive_mind": "Hive Mind", "auth_machine_intelligence": "Machine Intelligence", "auth_ancient_machine_intelligence": "Ancient Machine Intelligence"}
TRG.append(B("dtp_has_auth_x", "has_authority = $A$"))
# 11.2.3: перед сменой правления снимаем гражданские модели, которые с ним заведомо несовместимы — иначе игра не может
# подобрать правительство (error.log: «change_government … ethic_gestalt_consciousness is excluded by restrictions» при имперском культе)
_CIV0 = _ed.civics(VC)
def _civ_bad(c, k):
    req = " ".join(c["req"])
    gest = k in ("auth_hive_mind", "auth_machine_intelligence")
    if c["cat"] == "special":
        if gest and "NOT = { has_ethic = ethic_gestalt_consciousness }" in req: return True
        if not gest and re.search(r"(?<!NOT = \{ )has_ethic = ethic_gestalt_consciousness", req) and "NOT = { has_ethic = ethic_gestalt_consciousness }" not in req: return True
        return False
    want = {"auth_hive_mind": "hive", "auth_machine_intelligence": "machine", "auth_corporate": "corp"}.get(k, "reg")
    if want == "corp" and c["cat"] == "reg": return "NOT = { has_authority = auth_corporate }" in req
    return c["cat"] != want
for _au in _ed.authorities(VC):
    _k = _au["key"]
    EFF.append(B("dtp_ed_civfix_%s" % _k[5:], *[B("if", B("limit", "has_civic = %s" % c["key"]), "force_remove_civic = %s" % c["key"]) for c in _CIV0 if _civ_bad(c, _k)] or ['log = "DTP civfix: nothing"']))
# 11.2.7: «Древний машинный разум» игра даёт только особому типу державы (ai_empire) — даже принудительно не ставится (error.log)
for i, au in enumerate([x for x in _ed.authorities(VC) if x["key"] != "auth_ancient_machine_intelligence"]):
    k = au["key"]
    y = EY0 + i * (ECH + EGAP)
    _req = [r.replace("owner_species = { is_archetype = MACHINE }", "owner_species = { dtp_sp_robotlook = yes }") for r in au["req"]]
    if k == "auth_hive_mind":      # вид-машину редактор сам переделает в органический — но это «обычно нельзя»: метка, если портрет машинный
        _req = ["NOT = { owner_species = { dtp_sp_robotlook = yes } }"]
    ok = okx(k, "\n".join(_req))
    hive = k == "auth_hive_mind"
    fx = [*gov_prep(k)]
    if hive:
        fx += [B("owner_species", B("if", B("limit", "NOT = { has_trait = trait_hive_mind }"), "change_species_characteristics = { add_trait = trait_hive_mind }"))]
    else:
        fx += [B("owner_species", B("if", B("limit", "has_trait = trait_hive_mind", "NOT = { is_archetype = MACHINE }"), "change_species_characteristics = { remove_trait = trait_hive_mind }"))] if k != "auth_machine_intelligence" else []
    if k in ("auth_hive_mind", "auth_machine_intelligence"):     # разумы: все этики → коллективное сознание
        fx = [*[B("if", B("limit", "has_ethic = %s" % e), "country_remove_ethic = %s" % e) for e in _REGULAR_ETH],
              B("if", B("limit", "NOT = { has_ethic = ethic_gestalt_consciousness }"), "country_add_ethic = ethic_gestalt_consciousness")] + fx[1:]
    if k == "auth_hive_mind":
        # 11.2.8: коллективный разум у вида-машины игра не даёт — делаем органический вид с тем же названием.
        # Класс и портрет — по текущему портрету (если его уже вернули на органический), иначе млекопитающие.
        _PRo = _ed.portraits(VC)
        _org = [c_ for c_ in ("MAM", "REP", "AVI", "ART", "MOL", "FUN", "PLANT", "LITHOID", "NECROID", "AQUATIC", "TOX", "HUM", "INF") if _PRo.get(c_)]
        def _mk(cls, portrait):
            return B("create_species", "name = this", "plural = this", "class = %s" % cls, "portrait = %s" % portrait, "homeworld = event_target:dtp_cap",
                     B("traits", "trait = trait_hive_mind"), B("effect", "save_event_target_as = dtp_newsp"))
        _chain = [B("if" if i_ == 0 else "else_if", B("limit", "OR = { %s }" % " ".join("species_portrait = %s" % p_ for p_ in _PRo[c_])), _mk(c_, "this"))
                  for i_, c_ in enumerate(_org)]
        _chain.append(B("else", _mk("MAM", '"%s"' % _PRo["MAM"][0])))
        fx = [B("if", B("limit", "owner_species = { OR = { is_archetype = MACHINE is_archetype = ROBOT } }"),
                B("capital_scope", "save_event_target_as = dtp_cap"),
                B("owner_species", B("if", B("limit", "exists = home_planet"), B("home_planet", "save_event_target_as = dtp_cap"))),
                B("owner_species", "save_event_target_as = dtp_oldsp", *_chain),
                B("if", B("limit", "exists = event_target:dtp_newsp"), B("event_target:dtp_newsp", "set_species_homeworld = event_target:dtp_cap"),
                  "change_dominant_species = { species = event_target:dtp_newsp change_all = yes }"))] + fx
    if k == "auth_machine_intelligence":
        # 11.2.7: игра даёт машинный разум только виду-МАШИНЕ (тип вида не меняется от портрета) — создаём машинный вид
        # с тем же названием и делаем его основным для всего населения; если портрет уже машинный — он сохраняется
        _mp = _ed.portraits(VC).get("MACHINE", ["default_robot"])[0]
        fx = [B("if", B("limit", "NOT = { owner_species = { is_archetype = MACHINE } }"),
                B("capital_scope", "save_event_target_as = dtp_cap"),
                B("owner_species", B("if", B("limit", "exists = home_planet"), B("home_planet", "save_event_target_as = dtp_cap"))),
                B("owner_species", "save_event_target_as = dtp_oldsp",
                  B("create_species", "name = this", "plural = this", "class = MACHINE", 'portrait = "%s"' % _mp, "homeworld = event_target:dtp_cap", B("traits", "trait = trait_machine_unit"),
                    B("effect", "save_event_target_as = dtp_newsp"))),
                B("if", B("limit", "exists = event_target:dtp_newsp"),
                  B("if", B("limit", B("event_target:dtp_oldsp", "dtp_pin_MACHINE = yes")), B("event_target:dtp_newsp", "change_species_portrait = event_target:dtp_oldsp")),
                  *[B("else_if", B("limit", B("event_target:dtp_oldsp", "dtp_pcls_%s = yes" % _c)), B("event_target:dtp_newsp", 'change_species_portrait = "%s"' % _p))
                    for _c, _p in [("MAM", "sd_mam_robot"), ("REP", "sd_rep_robot"), ("AVI", "sd_avi_robot"), ("ART", "sd_art_robot"), ("MOL", "sd_mol_robot"),
                                   ("FUN", "sd_fun_robot"), ("PLANT", "sd_pla_robot"), ("LITHOID", "lith_machine"), ("NECROID", "nec_machine"),
                                   ("AQUATIC", "aqu_machine"), ("TOX", "tox_machine"), ("HUM", "sd_hum_robot")] if _p in _ed.portraits(VC).get("MACHINE", [])],
                  B("event_target:dtp_newsp", "set_species_homeworld = event_target:dtp_cap"),
                  "change_dominant_species = { species = event_target:dtp_newsp change_all = yes }"))] + fx
    card(k, _AUTH_RU.get(k, k), _AUTH_EN.get(k, k), AUX, y, AUW, EDP(1), au["icon"], "dtp_tcx = { T = dtp_has_au_%s }" % k[5:], ok,
         act("state", B("event_target:dtp_t", B("if", B("limit", "NOT = { has_authority = %s }" % k), *fx,
                                                 "dtp_ed_civfix_%s = yes" % k[5:], "change_government = { authority = %s cooldown = no remove_invalid_civics = yes }" % k)), 39), "state",
         ("§Y$%s$§!\n$%s_desc$" % (k, k) + FXK("governments/authorities", k)[0] + "\n\n§gНажмите: сменить форму правления. Этики подстраиваются сами (разумы получают коллективное сознание, вид — черту коллективного разума), несовместимые гражданские модели снимаются.§!") + ("\n§gМашинный разум: если вид не машина, держава получает машинный вид с тем же названием и машинным портретом — всё население становится им.§!" if k == "auth_machine_intelligence" else "") + ("\n§gКоллективный разум: если вид — машины или роботы, держава получает органический вид с тем же названием (класс и портрет — по текущему портрету; сначала верните органический портрет в «Портрете вида»).§!" if k == "auth_hive_mind" else ""),
         ("§Y$%s$§!\n$%s_desc$" % (k, k) + FXK("governments/authorities", k)[1] + "\n\n§gClick: change the authority. Ethics adjust automatically (hive and machine minds get gestalt consciousness, the species gets the hive-mind trait), incompatible civics are removed.§!") + ("\n§gMachine intelligence: if the species is not a machine, the empire gets a machine species with the same name and a machine portrait — all pops become it.§!" if k == "auth_machine_intelligence" else "") + ("\n§gHive mind: if the species is machines or robots, the empire gets an organic species with the same name (class and portrait follow the current portrait — set an organic one in Species portrait first).§!" if k == "auth_hive_mind" else ""))
    TRG.append(B("dtp_has_au_%s" % k[5:], "has_authority = %s" % k))

# ================================================================ 2. ГРАЖДАНСКИЕ МОДЕЛИ
CIV_CATS = [(1, "reg", "Обычные", "Regular"), (2, "corp", "Корпорации", "Megacorp"), (3, "hive", "Разум-улей", "Hive mind"),
            (4, "machine", "Машинный разум", "Machine"), (5, "special", "Особые", "Special")]
subtabs(2, [(c, ru, en) for c, _k, ru, en in CIV_CATS])
_CIV = _ed.civics(VC)
for c, ck, ru, en in CIV_CATS:
    items = sorted([x for x in _CIV if x["cat"] == ck], key=lambda x: x["key"])
    def mk(i, it, x, y, w, pot):
        k = it["key"]
        TRG.append(B("dtp_has_cv_%s" % k[6:], "has_civic = %s" % k))
        card(k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_tcx = { T = dtp_has_cv_%s }" % k[6:], okx(k, "\n".join(it["req"])),
             act("state", B("event_target:dtp_t", B("if", B("limit", "has_civic = %s" % k), "force_remove_civic = %s" % k), B("else", "force_add_civic = %s" % k)), 40), "state",
             "§Y$%s$§!\n$%s_desc$%s\n\n§gНажмите: добавить гражданскую модель; если уже есть — убрать.§!" % (k, k, FXK("governments/civics", k)[0]),
             "§Y$%s$§!\n$%s_desc$%s\n\n§gClick: add the civic; if already present — remove it.§!" % (k, k, FXK("governments/civics", k)[1]))
    grid_items(2, c, items, mk)

# ================================================================ 3. ТРАДИЦИИ
_SPRT = _ed.sprite_textures(VI)
head(3, "§YДЕРЕВЬЯ ТРАДИЦИЙ§!  §gнажать — принять дерево целиком (все традиции и бонус завершения); если уже принято — убрать§!",
     "§YTRADITION TREES§!  §gclick — adopt the whole tree (all traditions and the finisher); if adopted — remove it§!")
# 12.1.6: что даёт дерево — бонус принятия, каждая традиция (название и бонусы) и бонус завершения
def _trtt(it):
    rows = []
    a_ = FXK("traditions", it["adopt"]); f_ = FXK("traditions", it["finish"]) if it["finish"] else ("", "")
    out_ru, out_en = [], []
    if a_[0]: out_ru.append("\n§gПринятие дерева:§!" + a_[0]); out_en.append("\n§gAdopting the tree:§!" + a_[1]); _fxz("§gAdopting the tree:§!", "§g采纳传统树：§!")
    tl = []
    for t in it["trads"]:
        m_ = FXK("traditions", t)
        tl.append(("§H$%s$§!%s" % (t, m_[0]), "§H$%s$§!%s" % (t, m_[1])))
    if tl:
        out_ru.append("\n§gТрадиции:§!\n" + "\n".join(x[0] for x in tl)); out_en.append("\n§gTraditions:§!\n" + "\n".join(x[1] for x in tl)); _fxz("§gTraditions:§!", "§g传统：§!")
    if f_[0]: out_ru.append("\n§gЗавершение дерева:§!" + f_[0]); out_en.append("\n§gFinishing the tree:§!" + f_[1]); _fxz("§gFinishing the tree:§!", "§g完成传统树：§!")
    return ("\n".join(out_ru), "\n".join(out_en))
def mk(i, it, x, y, w, pot):
    k = it["key"]
    TRG.append(B("dtp_has_tt_%s" % k, "has_tradition = %s" % it["adopt"]))
    add = ["add_tradition = %s" % it["adopt"]] + ["add_tradition = %s" % t for t in it["trads"]] + (["add_tradition = %s" % it["finish"]] if it["finish"] else [])
    card(k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_tcx = { T = dtp_has_tt_%s }" % k, okx(k, "\n".join(it["req"])),
         act("state", B("event_target:dtp_t", B("if", B("limit", "has_tradition = %s" % it["adopt"]), "remove_tradition_tree = %s" % k), B("else", *add)), 63), "state",
         "§Y$%s$§!%s\n\n§gНажмите: принять всё дерево традиций; если уже принято — убрать дерево.§!" % (k, _trtt(it)[0]),
         "§Y$%s$§!%s\n\n§gClick: adopt the whole tradition tree; if adopted — remove the tree.§!" % (k, _trtt(it)[1]))
grid_items(3, None, sorted(_ed.tradition_trees(VC, _SPRT), key=lambda x: x["key"]), mk)

# ================================================================ 4. ПЕРКИ ВОЗВЫШЕНИЯ
head(4, "§YПЕРКИ ВОЗВЫШЕНИЯ§!  §gнажать — добавить перк; если уже есть — убрать§!", "§YASCENSION PERKS§!  §gclick — add the perk; if present — remove it§!")
def mk(i, it, x, y, w, pot):
    k = it["key"]
    TRG.append(B("dtp_has_ap_%s" % k, "has_ascension_perk = %s" % k))
    card(k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_tcx = { T = dtp_has_ap_%s }" % k, okx(k, "\n".join(it["req"])),
         act("state", B("event_target:dtp_t", B("if", B("limit", "has_ascension_perk = %s" % k), "remove_ascension_perk = %s" % k), B("else", "add_ascension_perk = %s" % k)), 64), "state",
         "§Y$%s$§!\n$%s_desc$%s\n\n§gНажмите: добавить перк; если уже есть — убрать.§!" % (k, k, FXK("ascension_perks", k)[0]), "§Y$%s$§!\n$%s_desc$%s\n\n§gClick: add the perk; if present — remove it.§!" % (k, k, FXK("ascension_perks", k)[1]))
grid_items(4, None, sorted(_ed.perks(VC, _SPRT), key=lambda x: x["key"]), mk)

# ================================================================ 5. ПОЛИТИКА: слева название политики, справа её варианты
head(5, "§YПОЛИТИКА§!  §gвыбранный вариант — в зелёной рамке; без отката смены§!", "§YPOLICIES§!  §gthe active option has a green frame; no change cooldown§!")
_POL = _ed.policies(VC, _SPRT)
_PW, _OW = 230, (EXW - 236 - 2 * EGAP) // 3
rows, pg, r = [], 1, 0
for po in _POL:
    need_rows = (len(po["opts"]) + 2) // 3
    if r + need_rows > EROWS: pg += 1; r = 0
    rows.append((po, pg, r)); r += need_rows
_POL_SHORT = {"platform_defense_preference": ("Защита: оборон. платформы", "Defense: Def. Platforms"), "platform_weapon_preference": ("Оружие: оборон. платформы", "Weapons: Def. Platforms"),
              "starbase_weapon_preference": ("Оружие: космические базы", "Weapons: Starbases"), "starbase_defense_preference": ("Защита: космические базы", "Defense: Starbases"),
              "waystation_defense_preference": ("Защита: маршрутные станции", "Defense: Waystations"), "waystation_weapon_preference": ("Оружие: маршрутные станции", "Weapons: Waystations"),
              "arkship_weapon_preference": ("Оружие: корабли-ковчеги", "Weapons: Arkships"), "arkship_defense_preference": ("Защита: корабли-ковчеги", "Defense: Arkships"),
              "weapon_preference": ("Оружие: флотилии", "Weapons: Fleets"), "defense_preference": ("Защита: флотилии", "Defense: Fleets"),
              "computation_core_allocation": ("Вычислительные ядра", "Computation Core Focus"),
              "society_research_policy": ("Упор на социологию", "Society Research Focus"), "engineering_research_policy": ("Упор на инженерию", "Engineering Research Focus"),
              "physics_research_policy": ("Упор на физику", "Physics Research Focus")}
for po, pg, r in rows:
    k = po["key"]; pot = EDP(5, None, pg)
    _sn = _POL_SHORT.get(k)          # 11.8.2: длинные названия политик игры не помещались в заголовок строки
    elab("pl_" + k, "§Y%s§!" % (_sn[0] if _sn else "$policy_%s$" % k), "§Y%s§!" % (_sn[1] if _sn else "$policy_%s$" % k), EX0, EY0 + r * (ECH + EGAP) + 6, _PW, pot=pot, h=ECH - 8)
    for j, o in enumerate(po["opts"]):
        x = EX0 + 236 + (j % 3) * (_OW + EGAP); y = EY0 + (r + j // 3) * (ECH + EGAP)
        n = o["name"]
        has = None
        if o["flag"]:
            TRG.append(B("dtp_has_po_%s" % n, "has_policy_flag = %s" % o["flag"])); has = "dtp_tcx = { T = dtp_has_po_%s }" % n
        card("po_%s_%s" % (k, n), "$%s$" % n, "$%s$" % n, x, y, _OW, pot, o["icon"], has, okx("po_%s_%s" % (k, n), "can_set_policy = { policy = %s option = %s }" % (k, n)),
             act("state", B("event_target:dtp_t", "set_policy = { policy = %s option = %s cooldown = no }" % (k, n)), 65), "state",
             "§Y$%s$§!%s\n\n§gНажмите: выбрать этот вариант политики.§!" % (n, MODS(o.get("mods", []))), "§Y$%s$§!%s\n\n§gClick: choose this policy option.§!" % (n, MODS(o.get("mods", []))))
pages("g5", 5, None, pg)

# ================================================================ ВЫБОР ВИДА (общий для «Черт», «Прав» и «Портрета»)
# 11.2.10: список видов державы A — до 40, по 4 на странице со стрелками; выбранный вид у каждого игрока свой (dtp_tsp_<номер>)
ESL_N, ESL_PG = 40, 4
SPTABS = (6, 7, 10)
def EDPS(extra=""):
    return B("from", EDOPEN, B("OR", *[chk("dtp_edtab", t) for t in SPTABS])) + ("\n" + extra if extra else "")
_fill = [B("if", B("limit", "exists = event_target:dtp_esl_%d" % j), "clear_global_event_target = dtp_esl_%d" % j) for j in range(1, ESL_N + 1)]
_inner = [B("owner_species", "save_global_event_target_as = dtp_esl_1")]
for j in range(2, ESL_N + 1):
    _inner.append(B("if", B("limit", "exists = event_target:dtp_esl_%d" % (j - 1)),
                    B("random_owned_species", B("limit", *["NOT = { is_same_species = event_target:dtp_esl_%d }" % i for i in range(1, j)]), "save_global_event_target_as = dtp_esl_%d" % j)))
EFF.append(B("dtp_esl_fill", *_fill, B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", *_inner)),
             # выбранный вид не из этой державы (сменили A) — сбросить на основной; список — на первую страницу
             chain(lambda k: B("if", B("limit", "exists = event_target:dtp_tsp_%d" % k,
                                       B("event_target:dtp_tsp_%d" % k, B("NOR", *["AND = { exists = event_target:dtp_esl_%d is_same_species = event_target:dtp_esl_%d }" % (j, j) for j in range(1, ESL_N + 1)]))),
                               "clear_global_event_target = dtp_tsp_%d" % k), None),
             B("from", setv("dtp_espg", 1))))
EFF.append(B("dtp_sp_load", chain(lambda k: B("if", B("limit", "exists = event_target:dtp_tsp_%d" % k), B("event_target:dtp_tsp_%d" % k, "save_event_target_as = dtp_sp")) + "\n" +
                                            B("else", B("event_target:dtp_t", B("owner_species", "save_event_target_as = dtp_sp"))), None)))
TRG.append(B("dtp_esl_sel", orchain(lambda k: "exists = event_target:dtp_esl_$J$\n" + B("event_target:dtp_tsp_%d" % k, "is_same_species = event_target:dtp_esl_$J$"))))
TRG.append(B("dtp_tsp_none", orchain(lambda k: "NOT = { exists = event_target:dtp_tsp_%d }" % k)))
ESL_FILL = INIT + "\ndtp_load = yes\ndtp_esl_fill = yes"
_PY = EY0 - 42                                 # строка выбора вида
def _spk_row(pre, px, py, potf, tsel, tpick):
    """Строка выбора вида державы A: ‹ Основной [вид 1..4] › Обновить. potf(extra) — условие показа. 11.7.2: та же строка — во вкладке «Лидеры»."""
    pw = (EX0 + EXW - px - 2 * 40 - 120 - 124 - 6 * (ESL_PG + 3)) // ESL_PG
    eb(pre + "_prev", "‹", "‹", px, py, 40, 34, pot=potf(B("from", chk("dtp_espg", 1, ">"))), effect=B("from", "change_variable = { which = dtp_espg value = -1 }"),
       tt=("Предыдущие виды державы A.", "Previous species of empire A."))
    eb(pre + "_main_on", "Основной", "Main", px + 46, py, 120, 34, pot=potf("dtp_tsp_none = yes"), sprite="GFX_dtp_btn_on",
       tt=("Выбран основной вид державы A.", "Empire A's main species is selected."))
    eb(pre + "_main", "Основной", "Main", px + 46, py, 120, 34, pot=potf("NOT = { dtp_tsp_none = yes }"),
       effect=chain(lambda k: B("if", B("limit", "exists = event_target:dtp_tsp_%d" % k), "clear_global_event_target = dtp_tsp_%d" % k), None),
       tt=("Выбрать основной вид державы A.", "Pick empire A's main species."))
    for j in range(1, ESL_N + 1):
        pgj = (j - 1) // ESL_PG + 1
        x = px + 46 + 126 + ((j - 1) % ESL_PG) * (pw + 6)
        pe = "exists = event_target:dtp_esl_%d" % j
        pot_pg = B("from", chk("dtp_espg", pgj)) if pgj > 1 else B("from", B("OR", chk("dtp_espg", 1), "NOT = { is_variable_set = dtp_espg }"))
        eb(pre + "%d_on" % j, "[dtp_esl_%d.GetName]" % j, "[dtp_esl_%d.GetName]" % j, x, py, pw, 34, pot=potf(pot_pg + "\n" + pe + "\ndtp_esl_sel = { J = %d }" % j), sprite="GFX_dtp_btn_on", tt=tsel)
        eb(pre + "%d" % j, "[dtp_esl_%d.GetName]" % j, "[dtp_esl_%d.GetName]" % j, x, py, pw, 34, pot=potf(pot_pg + "\n" + pe + "\nNOT = { dtp_esl_sel = { J = %d } }" % j),
           effect=B("if", B("limit", pe), chain(lambda k, j=j: B("event_target:dtp_esl_%d" % j, "save_global_event_target_as = dtp_tsp_%d" % k), None)), tt=tpick)
    nx = px + 46 + 126 + ESL_PG * (pw + 6)
    eb(pre + "_next", "›", "›", nx, py, 40, 34, pot=potf(B("OR", *[B("AND", B("from", chk("dtp_espg", p_) if p_ > 1 else B("OR", chk("dtp_espg", 1), "NOT = { is_variable_set = dtp_espg }")),
                                                                     "exists = event_target:dtp_esl_%d" % (p_ * ESL_PG + 1)) for p_ in range(1, ESL_N // ESL_PG)])),
       effect=B("from", B("if", B("limit", "NOT = { is_variable_set = dtp_espg }"), setv("dtp_espg", 1)), "change_variable = { which = dtp_espg value = 1 }"),
       tt=("Следующие виды державы A.", "Next species of empire A."))
    eb(pre + "_refresh", "Обновить", "Refresh", nx + 46, py, EX0 + EXW - nx - 46, 34, pot=potf(""), effect=ESL_FILL, sprite="GFX_dtp_btn_go",
       tt=("Перечитать виды державы A (список заполняется сам при входе в раздел).", "Re-read empire A's species (the list fills itself when you open the section)."))
elab("spk_l", "§YВИД:§!", "§YSPECIES:§!", EX0, _PY + 8, 50, pot=EDPS(), h=22)
_spk_row("spk", EX0 + 52, _PY, EDPS, ("Выбран этот вид: черты, права и портрет меняются для него.", "This species is selected: traits, rights and portrait change for it."),
         ("Выбрать этот вид державы A: черты, права и портрет будут меняться для него.", "Pick this species of empire A: traits, rights and portrait will change for it."))

# ================================================================ 6. ЧЕРТЫ ВИДА
TR_CATS = [(1, "bio", "Органические и литоиды", "Organic & lithoid"), (2, "robot", "Роботы и машины", "Robots & machines"),
           (3, "ascend", "Возвышение и особые", "Ascension & special"), (4, "hab", "Пригодность", "Habitability")]
subtabs(6, [(c, ru, en) for c, _k, ru, en in TR_CATS], dy=40)
_TRS = _ed.traits(VC)
_PR0 = _ed.portraits(VC)
# 11.2: «облик робота» — портрет класса ROBOT/MACHINE (после смены портрета в редакторе вид считается роботом для черт)
TRG.append(B("dtp_sp_robotlook", B("OR", "is_archetype = ROBOT", "is_archetype = MACHINE", *["species_portrait = %s" % p for p in _PR0.get("ROBOT", []) + _PR0.get("MACHINE", [])])))
for c, ck, ru, en in TR_CATS:
    items = sorted([x for x in _TRS if x["grp"] == ck], key=lambda x: x["key"])
    def mk(i, it, x, y, w, pot):
        k = it["key"]
        TRG.append(B("dtp_has_tr_%s" % k[6:], "has_trait = %s" % k))
        cond = []
        if it["special"]: cond.append("always = no")
        robo = set(it["arch"]) & {"ROBOT", "MACHINE"}; bio = set(it["arch"]) & {"BIOLOGICAL", "LITHOID"}
        if it["arch"] and robo and not bio: cond.append("dtp_sp_robotlook = yes")
        elif it["arch"] and bio and not robo: cond += [B("OR", *["is_archetype = %s" % a for a in it["arch"]]), "dtp_sp_robotlook = no"]
        elif it["arch"]: cond.append(B("OR", *["is_archetype = %s" % a for a in it["arch"]]))
        if it["opp"]: cond.append(B("NOR", *["has_trait = %s" % o for o in it["opp"]]))
        card(k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_spx = { T = dtp_has_tr_%s }" % k[6:], okx("t_" + k, "\n".join(cond), sp=True),
             act("species", "dtp_sp_load = yes\n" + B("event_target:dtp_sp", B("if", B("limit", "has_trait = %s" % k), "change_species_characteristics = { remove_trait = %s }" % k),
                                              B("else", "change_species_characteristics = { add_trait = %s }" % k)), 22), "species",
             "§Y$%s$§!\n$%s_desc$" % (k, k) + FXK("traits", k)[0] + "\n\n§gНажмите: добавить черту всему виду; если уже есть — убрать. Игра разрешает черту только своему типу вида (органики, литоиды, роботы, машины) и без противоположных черт.§!",
             "§Y$%s$§!\n$%s_desc$" % (k, k) + FXK("traits", k)[1] + "\n\n§gClick: add the trait to the whole species; if present — remove it. The game allows a trait only for its species type (organic, lithoid, robot, machine) and without opposite traits.§!", sp=True)
    grid_items(6, c, items, mk, dy=40)

# ================================================================ 7. ПРАВА И ПОРТРЕТ
_RIGHTS_EN = {"citizenship_full": "Full citizenship", "citizenship_slavery": "Slavery", "citizenship_purge": "Purge",
              "living_standard_utopian": "Utopian abundance", "living_standard_good": "Social welfare", "living_standard_normal": "Stratified (normal)",
              "living_standard_academic_privilege": "Academic privilege", "living_standard_stratified": "Stratified economy", "living_standard_decadent": "Decadent lifestyle",
              "living_standard_subsistence": "Basic subsistence", "living_standard_none": "Living standard: none", "military_service_full": "Service: full",
              "military_service_limited": "Service: limited", "military_service_none": "Service: none", "slavery_normal": "Chattel slavery", "slavery_domestic": "Domestic servitude",
              "slavery_military": "Battle thralls", "slavery_indentured": "Indentured servitude", "slavery_livestock": "Livestock", "purge_normal": "Extermination",
              "purge_displacement": "Displacement", "purge_labor_camps": "Forced labor", "purge_neutering": "Neutering", "purge_processing": "Processing"}
for k in range(1, MAXP + 1):
    pk = EDP(7, extra=B("from", chk("dtp_pidx", k)))
    elab("sp_sel_%d" % k, "§YПРАВА ВИДА§!  §g[dtp_tsp_%d.GetName] · без отката; несовместимое с этиками игра может отменить§!" % k,
         "§YSPECIES RIGHTS§!  §g[dtp_tsp_%d.GetName] · no cooldown; the game may revert what conflicts with ethics§!" % k, EX0, EY0 - 2, EXW, pot=pk + "\nexists = event_target:dtp_tsp_%d" % k, h=24)
    elab("sp_sel_%d_x" % k, "§YПРАВА ВИДА§!  §gосновной вид державы A · без отката; несовместимое с этиками игра может отменить§!",
         "§YSPECIES RIGHTS§!  §gempire A's main species · no cooldown; the game may revert what conflicts with ethics§!", EX0, EY0 - 2, EXW,
         pot=pk + "\nNOT = { exists = event_target:dtp_tsp_%d }" % k, h=24)
_RFOLD = {"set_citizenship_type": "species_rights/citizenship_types", "set_living_standard": "species_rights/living_standards", "set_military_service_type": "species_rights/military_service_types",
          "set_slavery_type": "species_rights/slavery_types", "set_purge_type": "species_rights/purge_types"}
_r = 1
for lst, eff, code, nm_ru, nm_en in [(CITIZEN, "set_citizenship_type", 23, "Гражданство", "Citizenship"), (LIVING, "set_living_standard", 44, "Уровень жизни", "Living standard"),
                                     (MILSRV, "set_military_service_type", 45, "Военная служба", "Military service"), (SLAVE, "set_slavery_type", 46, "Рабство", "Slavery"),
                                     (PURGE, "set_purge_type", 47, "Чистка", "Purge")]:
    for j, (k, n) in enumerate(lst):
        x = EX0 + (j % 4) * ((EXW - 18) // 4 + EGAP); y = EY0 + 12 + (_r + j // 4) * 36
        eb("rt_" + k, n, _RIGHTS_EN.get(k, n), x, y, (EXW - 18) // 4, 32, pot=EDP(7), allow=need_perm("species") + "\n" + N_TC(),
           effect=act("species", "dtp_sp_load = yes\n" + B("if", B("limit", "exists = event_target:dtp_sp"), B("event_target:dtp_sp", "%s = { country = event_target:dtp_t type = %s cooldown = no }" % (eff, k))), code),
           sprite="GFX_dtp_btn_danger" if code == 47 else "GFX_dtp_btn",
           tt=("%s выбранного вида (выше) в державе A: «%s».%s" % (nm_ru, n, FXK(_RFOLD[eff], k)[0]), "%s of the selected species (above) in empire A: '%s'.%s" % (nm_en, _RIGHTS_EN.get(k, n), FXK(_RFOLD[eff], k)[1])))
    _r += (len(lst) + 3) // 4
_PR = _ed.portraits(VC)
CLS = [("MAM", "Млекопитающие", "Mammalian"), ("REP", "Рептилоиды", "Reptilian"), ("AVI", "Птицеподобные", "Avian"), ("ART", "Членистоногие", "Arthropoid"),
       ("MOL", "Моллюски", "Molluscoid"), ("FUN", "Грибовидные", "Fungoid"), ("PLANT", "Растениеподобные", "Plantoid"), ("LITHOID", "Литоиды", "Lithoid"),
       ("NECROID", "Некроиды", "Necroid"), ("AQUATIC", "Водные", "Aquatic"), ("TOX", "Токсоиды", "Toxoid"), ("HUM", "Люди", "Human"), ("INF", "Инферналы", "Infernal"),
       ("ROBOT", "Роботы", "Robot"), ("MACHINE", "Машины", "Machine")]
CLS = [c for c in CLS if _PR.get(c[0])]

# ================================================================ 8. ОБЛИК И НАЗВАНИЕ
_SHIP, _OTHER = _ed.graphical_cultures(VC)
GC_NAMES = {"mammalian_01": ("Млекопитающие", "Mammalian"), "reptilian_01": ("Рептилоиды", "Reptilian"), "avian_01": ("Птицеподобные", "Avian"),
            "arthropoid_01": ("Членистоногие", "Arthropoid"), "molluscoid_01": ("Моллюски", "Molluscoid"), "fungoid_01": ("Грибовидные", "Fungoid"),
            "plantoid_01": ("Растениеподобные", "Plantoid"), "humanoid_01": ("Люди", "Humanoid"), "lithoid_01": ("Литоиды", "Lithoid"), "necroid_01": ("Некроиды", "Necroid"),
            "aquatic_01": ("Водные", "Aquatic"), "toxoid_01": ("Токсоиды", "Toxoid"), "subterranean_01": ("Подземные", "Subterranean"), "solarpunk_01": ("Соларпанк", "Solarpunk"),
            "cybernetics_01": ("Кибернетика", "Cybernetic"), "synthetics_01": ("Синтетики", "Synthetic"), "biogenesis_01": ("Биокорабли", "Bio-ships"),
            "biogenesis_02": ("Биокорабли 2", "Bio-ships 2"), "wilderness_01": ("Дикая природа", "Wilderness"), "infernal_01": ("Инферналы", "Infernal"),
            "psionic_01": ("Псионики", "Psionic"), "mindwarden_01": ("Хранители разума", "Mindwarden"), "caravaneer_01": ("Караванщики", "Caravaneer"), "slaver_01": ("Работорговцы", "Slaver")}
head(8, "§YОБЛИК КОРАБЛЕЙ§!  §gтекущий — в рамке§!", "§YSHIP STYLE§!  §gthe current one has a frame§!")
_r = 0
for j, g in enumerate(_SHIP):
    x = EX0 + (j % 6) * ((EXW - 30) // 6 + EGAP); y = EY0 + (_r + j // 6) * 36
    ru, en = GC_NAMES.get(g, (g, g))
    TRG.append(B("dtp_has_gc_%s" % g, "graphical_culture = %s" % g))
    eb("gc_%s_on" % g, ru, en, x, y, (EXW - 30) // 6, 32, pot=EDP(8, extra="dtp_tcx = { T = dtp_has_gc_%s }" % g), sprite="GFX_dtp_btn_on", tt=("Текущий облик кораблей A: «%s»." % ru, "A's current ship style: '%s'." % en))
    eb("gc_" + g, ru, en, x, y, (EXW - 30) // 6, 32, pot=EDP(8, extra="NOT = { dtp_tcx = { T = dtp_has_gc_%s } }" % g), allow=need_perm("state") + "\n" + N_TC(),
       effect=act("state", B("event_target:dtp_t", "set_graphical_culture = %s" % g), 66), tt=("Облик кораблей и станций державы A: «%s»." % ru, "Ship and starbase style for empire A: '%s'." % en))
_r += (len(_SHIP) + 5) // 6
elab("cg_h", "§YОБЛИК ГОРОДОВ§!", "§YCITY STYLE§!", EX0, EY0 + _r * 36 + 4, EXW, pot=EDP(8), h=28); _r += 1
for j, g in enumerate(_SHIP):
    x = EX0 + (j % 6) * ((EXW - 30) // 6 + EGAP); y = EY0 + (_r + j // 6) * 36
    ru, en = GC_NAMES.get(g, (g, g))
    TRG.append(B("dtp_has_cg_%s" % g, "city_graphical_culture = %s" % g))
    eb("cg_%s_on" % g, ru, en, x, y, (EXW - 30) // 6, 32, pot=EDP(8, extra="dtp_tcx = { T = dtp_has_cg_%s }" % g), sprite="GFX_dtp_btn_on", tt=("Текущий облик городов A: «%s»." % ru, "A's current city style: '%s'." % en))
    eb("cg_" + g, ru, en, x, y, (EXW - 30) // 6, 32, pot=EDP(8, extra="NOT = { dtp_tcx = { T = dtp_has_cg_%s } }" % g), allow=need_perm("state") + "\n" + N_TC(),
       effect=act("state", B("event_target:dtp_t", "set_city_graphical_culture = %s" % g), 66), tt=("Облик городов на планетах державы A: «%s»." % ru, "City look on empire A's planets: '%s'." % en))
_r += (len(_SHIP) + 5) // 6
elab("nm_h", "§YФЛАГ И НАЗВАНИЕ§!  §gслучайно или из готовых названий§!", "§YFLAG & NAME§!  §grandom or from preset names§!", EX0, EY0 + _r * 36 + 4, EXW, pot=EDP(8), h=28); _r += 1
_w4 = (EXW - 18) // 4
ALLNAMES = [("Галактическая Империя", "Galactic Empire"), ("Объединённая Республика", "United Republic"), ("Звёздный Союз", "Stellar Union"),
            ("Свободная Конфедерация", "Free Confederacy"), ("Священный Доминион", "Holy Dominion"), ("Торговая Лига", "Trade League"),
            ("Вечная Гегемония", "Eternal Hegemony"), ("Содружество Миров", "Commonwealth of Worlds"), ("Звёздная Директория", "Stellar Directorate"),
            ("Великий Альянс", "Grand Alliance"), ("Солнечный Протекторат", "Solar Protectorate"), ("Народный Коллектив", "People's Collective"),
            ("Технократический Совет", "Technocratic Council"), ("Небесная Династия", "Celestial Dynasty"), ("Свободные Колонии", "Free Colonies"),
            ("Железный Легион", "Iron Legion"), ("Пограничный Синдикат", "Frontier Syndicate"), ("Орден Звёзд", "Order of the Stars"),
            ("Ассамблея Миров", "Assembly of Worlds"), ("Новая Империя", "New Empire"), ("Объединённые Системы", "United Systems"),
            ("Королевство Глубин", "Kingdom of the Deep"), ("Сияющая Гегемония", "Radiant Hegemony"), ("Вольная Федерация", "Free Federation"),
            ("Межзвёздная Корпорация", "Interstellar Corporation"), ("Верховный Конклав", "High Conclave"), ("Звёздная Республика", "Star Republic"),
            ("Космический Халифат", "Cosmic Caliphate"), ("Северная Конфедерация", "Northern Confederacy"), ("Тёмный Доминион", "Dark Dominion"),
            ("Галактический Консорциум", "Galactic Consortium"), ("Империя Рассвета", "Dawn Empire")]
for _j, (_ru, _en) in enumerate(ALLNAMES):
    loc("dtp_nm_%d" % (_j + 1), _ru); tren(_ru, _en)
for j, (k, ru, en, eff, tt_ru, tt_en, sp) in enumerate([
        ("flag", "Случайный флаг", "Random flag", "change_country_flag = random", "Новый случайный флаг державы A.", "A new random flag for empire A.", False),
        ("name", "Случайное название", "Random name", "RANDOM_NAME", "Новое случайное название державы A (из 32 готовых названий).", "A new random name for empire A (from 32 preset names).", False),
        ("spname", "Случайное имя вида", "Random species name", "rename_species = { name = random }", "Новое случайное название основного вида A.", "A new random name for A's main species.", True)]):
    x = EX0 + j * (_w4 + EGAP); y = EY0 + _r * 36
    if eff == "RANDOM_NAME":       # set_name = random у игры не работает для многих форм правления (error.log: «Failed to find name format»)
        eff = B("random_list", *[B("10", "set_name = dtp_nm_%d" % (n + 1)) for n in range(len(ALLNAMES))])
    body = (SPX + "\n" + B("event_target:dtp_sp", eff)) if sp else B("event_target:dtp_t", eff)
    eb(k, ru, en, x, y, _w4, 32, pot=EDP(8), allow=need_perm("species" if sp else "state") + "\n" + N_TC(), effect=act("species" if sp else "state", body, 66),
       sprite="GFX_dtp_btn_go", tt=(tt_ru, tt_en))
_r += 1
PRESETS = ALLNAMES[:8]
for j, (ru, en) in enumerate(PRESETS):
    lk = "dtp_nm_%d" % (j + 1)
    x = EX0 + (j % 4) * (_w4 + EGAP); y = EY0 + (_r + j // 4) * 36
    eb("nm%d" % (j + 1), ru, en, x, y, _w4, 32, pot=EDP(8), allow=need_perm("state") + "\n" + N_TC(), effect=act("state", B("event_target:dtp_t", "set_name = %s" % lk), 66),
       tt=("Назвать державу A: «%s»." % ru, "Rename empire A to '%s'." % en))

# ================================================================ 9. МОДИФИКАТОРЫ: подразделы «Свои» / «Из игры», справа калькулятор силы и срока
LW9 = EXW - 300                                  # ширина левой части
RX9, RW9 = EX0 + LW9 + 14, EXW - LW9 - 14        # калькулятор
_c3 = (LW9 - 12) // 3
for i, (c, ru, en) in enumerate([(1, "Свои модификаторы", "Toolpack modifiers"), (2, "Модификаторы игры", "Game modifiers")]):
    x = EX0 + i * ((LW9 - 6) // 2 + 6)
    eb("t9_c%d_on" % c, ru, en, x, EY0 - 42, (LW9 - 6) // 2, 34, pot=EDP(9, c), sprite="GFX_dtp_tab_on", tt=("Открыт подраздел «%s»." % ru, "Sub-section '%s' is open." % en))
    eb("t9_c%d" % c, ru, en, x, EY0 - 42, (LW9 - 6) // 2, 34, pot=EDP(9, extra=B("from", "NOT = { %s }" % chk("dtp_edcat", c))),
       effect=B("from", setv("dtp_edcat", c)), sprite="GFX_dtp_tab", tt=("Открыть подраздел «%s»." % ru, "Open the '%s' sub-section." % en))
# свои модификаторы: прежние 12 + новые (только в редакторе; значения — «за единицу силы»)
UM_EXTRA = [("energy", "Энергия", "Energy", "country_energy_produces_mult", 0.01, "%"), ("minerals", "Минералы", "Minerals", "country_minerals_produces_mult", 0.01, "%"),
            ("food", "Пища", "Food", "country_food_produces_mult", 0.01, "%"), ("alloys", "Сплавы", "Alloys", "country_alloys_produces_mult", 0.01, "%"),
            ("cg", "Товары", "Consumer goods", "country_consumer_goods_produces_mult", 0.01, "%"), ("unity", "Единство", "Unity", "country_unity_produces_mult", 0.01, "%"),
            ("phys", "Физика", "Physics", "country_physics_research_produces_mult", 0.01, "%"), ("soc", "Социология", "Society", "country_society_research_produces_mult", 0.01, "%"),
            ("eng", "Инженерия", "Engineering", "country_engineering_research_produces_mult", 0.01, "%"), ("speed", "Скорость кораблей", "Ship speed", "ship_speed_mult", 0.01, "%"),
            ("shield", "Щиты кораблей", "Ship shields", "ship_shield_mult", 0.01, "%"), ("armor", "Броня кораблей", "Ship armor", "ship_armor_mult", 0.01, "%"),
            ("range", "Дальность оружия", "Weapon range", "ship_weapon_range_mult", 0.01, "%"), ("upkeep", "Содержание флота", "Fleet upkeep", "ships_upkeep_mult", 0.01, "%"),
            ("army", "Урон армий", "Army damage", "army_damage_mult", 0.01, "%"), ("diplo", "Дипл. вес", "Diplomatic weight", "diplo_weight_mult", 0.01, "%"),
            ("wex", "Усталость от войны", "War exhaustion", "country_war_exhaustion_mult", 0.01, "%"), ("yard", "Скорость верфей", "Shipyard speed", "starbase_shipyard_build_speed_mult", 0.01, "%"),
            ("mega", "Стройка мегасооруж.", "Megastructure speed", "megastructure_build_speed_mult", 0.01, "%"), ("sbcap", "Лимит станций", "Starbase capacity", "country_starbase_capacity_add", 1, "ед."),
            ("leaders", "Лимит лидеров", "Leader capacity", "country_leader_cap_add", 1, "ед."), ("envoys", "Посланники", "Envoys", "envoys_add", 1, "ед."),
            ("crime", "Преступность", "Crime", "planet_crime_add", 1, "ед."), ("housing", "Жильё", "Housing", "planet_housing_add", 1, "ед.")]
_UMEN = {"research": "Research speed", "output": "Job output", "stab": "Stability", "naval": "Naval capacity", "fire": "Fleet fire rate", "hull": "Ship hull",
         "growth": "Pop growth", "build": "Build speed", "happy": "Approval", "amen": "Amenities", "habit": "Habitability", "storage": "Storage limit"}
_UMALL = [(k, UMSHORT.get(n, n), _UMEN.get(k, n), mk, unit, u) for k, n, mk, unit, u in UMODS["c"]]
for k, ru, en, mk, unit, u in UM_EXTRA:
    key = "dtp_uc_%s" % k
    UMOD_STATIC.append("%s = {\n\t%s = %s\n}" % (key, mk, unit))
    loc(key, "Toolpack: " + ru); tren("Toolpack: " + ru, "Toolpack: " + en)
    loc(key + "_desc", "Модификатор выдан через Debug Toolpack.")
    _UMALL.append((k, ru, en, mk, unit, u))
elab("um_h", "§YСИЛА 1 = 1%§!  §gу «%» · у «ед.» — 1 единица · минус — штраф · ещё раз — снять§!",
     "§YSTRENGTH 1 = 1%§!  §gfor '%' · for 'units' — 1 unit · minus is a penalty · click again to remove§!", EX0, EY0 - 4, LW9, pot=EDP(9, 1), h=26)
for i, (k, ru, en, mk, unit, u) in enumerate(_UMALL):
    key = "dtp_uc_%s" % k
    x = EX0 + (i % 3) * (_c3 + EGAP); y = EY0 + 26 + (i // 3) * 34
    hasT = "dtp_c_hasmod = { M = %s }" % key
    tag = " %" if u == "%" else " ед."; tag_en = " %" if u == "%" else " u."
    add = "\n".join([B("event_target:dtp_t", setv("dtp_tv", "from.dtp_val"), setv("dtp_ty", "from.dtp_years"), "remove_modifier = %s" % key),
                     B("if", B("limit", B("from", chk("dtp_years", 0, "<="))), B("event_target:dtp_t", "add_modifier = { modifier = %s days = -1 multiplier = dtp_tv }" % key)),
                     B("else", B("event_target:dtp_t", "add_modifier = { modifier = %s days = 360 time_multiplier = dtp_ty multiplier = dtp_tv }" % key))])
    expl = ("сила 10 = +10%%, сила −25 = −25%%" if u == "%" else "сила 10 = +10, сила −5 = −5")
    expl_en = ("strength 10 = +10%%, strength −25 = −25%%" if u == "%" else "strength 10 = +10, strength −5 = −5")
    eb("um_%s_on" % k, "● " + ru + tag, "● " + en + tag_en, x, y, _c3, 30, pot=EDP(9, 1, extra=hasT), allow=need_perm("res") + "\n" + N_TC(),
       effect=act("res", B("event_target:dtp_t", "remove_modifier = %s" % key), 6), sprite="GFX_dtp_btn_on",
       tt=("Действует у A. Нажмите, чтобы СНЯТЬ «%s»." % ru, "Active on A. Click to REMOVE '%s'." % en))
    eb("um_" + k, ru + tag, en + tag_en, x, y, _c3, 30, pot=EDP(9, 1, extra="NOT = { %s }" % hasT), allow=need_perm("res") + "\n" + N_TC(),
       effect=act("res", add, 5), tt=("«%s» для державы A: сила из калькулятора справа (%s). Отрицательная сила — штраф. Срок — там же." % (ru, expl.replace("%%", "%")),
                                      "'%s' for empire A: strength from the calculator on the right (%s). Negative strength is a penalty. Duration is set there too." % (en, expl_en.replace("%%", "%"))))
# модификаторы игры: прежние 12 + ещё 12 (у всех свои значки игры)
VM_EXTRA = [("c", "§YДЕРЖАВА A — БОНУСЫ ИГРЫ§!", "GFX_dtp_btn_go", [("sacrifice_bounty_mod", "Щедрость", "Bounty"), ("sacrifice_togetherness_mod", "Единение", "Togetherness"),
              ("food_abundance", "Изобилие пищи", "Food abundance"), ("rock_abundance", "Изобилие руды", "Ore abundance"), ("support_the_revolution", "Поддержка революции", "Revolution support"),
              ("singularity_situation_06", "Научный подъём", "Science surge")]),
            ("c", "§YДЕРЖАВА A — ШТРАФЫ ИГРЫ§!", "GFX_dtp_btn_danger", [("country_defaulted", "Дефолт", "Defaulted"), ("food_crisis", "Голод", "Food crisis"),
              ("rock_crisis", "Нехватка руды", "Ore crisis"), ("cost_of_freedom_11", "Цена свободы", "Cost of freedom"), ("nwo_situation_03", "Новый порядок", "New order"),
              ("art_is_dead", "Искусство мертво", "Art is dead")])]
_VEN = {"fleet_maneuvers": "Fleet maneuvers", "new_resonance_music_art": "New Resonance", "luminous_blades": "Luminous Blades", "gal_custodian": "Custodian",
        "manifesti_reflections_mod": "Manifesti", "hero_redivivus": "Hero Redivivus", "humiliated": "Humiliated", "maneuvers_no_protest": "Maneuver protests",
        "shroud_neg_influence": "Shroud: influence", "shroud_neg_unity": "Shroud: unity", "whisperers_psychosis": "Whisperers' psychosis", "left_galactic_community": "Outside the Community"}
_VGRP = {}
for c, hd, spr, lst in VMODS:
    if c == "c": _VGRP.setdefault("БОНУСЫ" in hd, []).extend([(k, n, _VEN.get(k, n)) for k, n in lst])
for c, hd, spr, lst in VM_EXTRA:
    _VGRP.setdefault("БОНУСЫ" in hd, []).extend(lst)
_r = EY0 - 4
for _bon in (True, False):
    elab("vm_h%d" % int(_bon), "§YМОДИФИКАТОРЫ ИГРЫ: %s§!  §gсила не нужна — только срок§!" % ("БОНУСЫ" if _bon else "ШТРАФЫ"),
         "§YGAME MODIFIERS: %s§!  §gno strength — duration only§!" % ("BONUSES" if _bon else "PENALTIES"), EX0, _r, LW9, pot=EDP(9, 2), h=26)
    _r += 30
    spr = "GFX_dtp_btn_go" if _bon else "GFX_dtp_btn_danger"
    items = [x for x in _VGRP[_bon] if x[0] in VSRC]
    for i, (key, n, n_en) in enumerate(items):
        n = {"Манифест: размышления": "Манифест", "Протесты против учений": "Протесты учений"}.get(n, n)
        x = EX0 + (i % 3) * (_c3 + EGAP); y = _r + (i // 3) * 34
        hasT = "dtp_c_hasmod = { M = %s }" % key
        eb("vm_%s_on" % key, "● " + n, "● " + n_en, x, y, _c3, 30, pot=EDP(9, 2, extra=hasT), allow=need_perm("res") + "\n" + N_TC(),
           effect=act("res", B("event_target:dtp_t", "remove_modifier = %s" % key), 6), sprite="GFX_dtp_btn_on",
           tt=("Действует: %s. Нажмите, чтобы СНЯТЬ." % vdesc(key), "Active (%s). Click to REMOVE." % key))
        eb("vm_" + key, n, n_en, x, y, _c3, 30, pot=EDP(9, 2, extra="NOT = { %s }" % hasT), allow=need_perm("res") + "\n" + N_TC(),
           effect=act("res", VAPPLY("dtp_t", key), 5), sprite=spr, tt=("Модификатор игры «%s» (%s): %s. Срок — калькулятор справа." % (n, key, vdesc(key)), "Game modifier '%s' (%s). Duration — calculator on the right." % (n_en, key)))
    _r += ((len(items) + 2) // 3) * 34 + 8
# ---- калькулятор (как панель «Число» в главном окне: то же число dtp_in, сила = число)
P9 = EDP(9)
lab("ed_kcard", "", RX9, EY0 - 42, RW9, h=EH - 104 - EY0 + 40, potential=B("from", EDOPEN, chk("dtp_edtab", 9)), where="editor"); GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_card"
elab("k_h", "§YСИЛА§!  §gсейчас: §Y[From.dtp_val]§!§!", "§YSTRENGTH§!  §gnow: §Y[From.dtp_val]§!§!", RX9 + 12, EY0 - 36, RW9 - 24, pot=P9, h=22)
eb("k_in", "  §Y[From.dtp_in]§!", "  §Y[From.dtp_in]§!", RX9 + 10, EY0 - 10, RW9 - 20, 40, pot=P9, sprite="GFX_dtp_field", label=True, font="malgun_goth_24")
_KW = (RW9 - 24 - 12) // 3
def _kx(c): return RX9 + 12 + c * (_KW + 6)
for i, dg in enumerate([7, 8, 9, 4, 5, 6, 1, 2, 3, 0]):
    digit = "\n".join([B("if", B("limit", KNEG), "multiply_variable = { which = dtp_in value = 10 }", "change_variable = { which = dtp_in value = %d }" % (-dg)),
                       B("else", "multiply_variable = { which = dtp_in value = 10 }", "change_variable = { which = dtp_in value = %d }" % dg)])
    c, r = (i % 3, i // 3) if dg != 0 else (1, 3)
    eb("k%d" % dg, str(dg), str(dg), _kx(c), EY0 + 38 + r * 36, _KW, 32, pot=P9, effect=B("from", digit, CAP, SYNC), sprite="GFX_dtp_btn_key",
       tt=("Цифра %d: число = число × 10 + %d. Сила модификаторов = это число." % (dg, dg), "Digit %d: number = number × 10 + %d. Modifier strength = this number." % (dg, dg)))
eb("k_neg", "−", "−", _kx(0), EY0 + 38 + 3 * 36, _KW, 32, pot=P9, effect=B("from", KMINUS, SYNC), sprite="GFX_dtp_btn_key",
   tt=(KMINUS_TT, ED_EN[KMINUS_TT]))
eb("k_bs", "←", "←", _kx(2), EY0 + 38 + 3 * 36, _KW, 32, pot=P9, effect=B("from", "divide_variable = { which = dtp_in value = 10 }",
   B("if", B("limit", chk("dtp_in", 0, "<")), "ceiling_variable = dtp_in"), B("else", "floor_variable = dtp_in"), SYNC), sprite="GFX_dtp_btn_key",
   tt=("Стереть последнюю цифру.", "Erase the last digit."))
eb("k_c", "Очистить", "Clear", _kx(0), EY0 + 38 + 4 * 36, RW9 - 24, 32, pot=P9, effect=B("from", setv("dtp_in", 0), "remove_country_flag = dtp_kneg", SYNC), sprite="GFX_dtp_btn_danger",
   tt=("Число = 0.", "Number = 0."))
_qy = EY0 + 38 + 5 * 36 + 4
_qw = (RW9 - 24 - 3 * 6) // 4
for j, v in enumerate([-50, -10, 25, 100]):
    eb("kq%d" % j, ("%+d" % v).replace("-", "−"), "%+d" % v, RX9 + 12 + j * (_qw + 6), _qy, _qw, 30, pot=P9,
       effect=B("from", setv("dtp_in", v), "set_country_flag = dtp_kneg" if v < 0 else "remove_country_flag = dtp_kneg", SYNC),
       sprite="GFX_dtp_btn_danger" if v < 0 else "GFX_dtp_btn_go", tt=("Число = %d." % v, "Number = %d." % v))
elab("k_y", "§YСРОК§!  §g[From.dtp_years] лет (0 — навсегда)§!", "§YDURATION§!  §g[From.dtp_years] years (0 — forever)§!", RX9 + 12, _qy + 40, RW9 - 24, pot=P9, h=22)
for j, (v, ru, en) in enumerate([(1, "1 год", "1 yr"), (5, "5 лет", "5 yrs"), (10, "10 лет", "10 yrs"), (0, "Всегда", "Forever")]):
    x = RX9 + 12 + j * (_qw + 6)
    eb("my%d" % j, ru, en, x, _qy + 64, _qw, 30, pot=EDP(9, extra=B("from", "NOT = { %s }" % chk("dtp_years", v))), effect=B("from", setv("dtp_years", v)),
       tt=("Срок модификатора: %s." % ru, "Modifier duration: %s." % en))
    eb("my%d_on" % j, ru, en, x, _qy + 64, _qw, 30, pot=EDP(9, extra=B("from", chk("dtp_years", v))), sprite="GFX_dtp_btn_on", tt=("Выбран срок: %s." % ru, "Selected duration: %s." % en))
eb("k_yr", "Срок = число (лет)", "Duration = number (years)", RX9 + 12, _qy + 100, RW9 - 24, 30, pot=P9,
   effect=B("from", setv("dtp_years", "dtp_in"), B("if", B("limit", chk("dtp_years", 0, "<")), setv("dtp_years", 0))), sprite="GFX_dtp_btn_go",
   tt=("Сделать число сроком модификаторов в годах.", "Use the number as the modifier duration in years."))

# ================================================================ 10. ПОРТРЕТ ВИДА: класс → все портреты этого класса
head(10, "§YКЛАСС ВИДА§!  §gвыберите класс — ниже появятся все его портреты; текущий портрет и его класс — в зелёной рамке§!",
     "§YSPECIES CLASS§!  §gpick a class — all its portraits appear below; the current portrait and its class have a green frame§!", y=EY0 - 6)
_cw5 = (EXW - 24) // 5
for j, (c, ru, en) in enumerate(CLS):
    x = EX0 + (j % 5) * (_cw5 + EGAP); y = EY0 + 34 + (j // 5) * 36
    # 11.2.8: у роботов и машин общие портреты — какой класс подсветить, решает тип вида (машина / не машина)
    _shared = set(_PR.get("ROBOT", [])) & set(_PR.get("MACHINE", []))
    _own = [p_ for p_ in _PR[c] if p_ not in _shared]; _sh = [p_ for p_ in _PR[c] if p_ in _shared]
    _cond = ["species_portrait = %s" % p_ for p_ in _own]
    if _sh and c in ("ROBOT", "MACHINE"):
        _cond.append(B("AND", B("OR", *["species_portrait = %s" % p_ for p_ in _sh]), "is_archetype = MACHINE" if c == "MACHINE" else "NOT = { is_archetype = MACHINE }"))
    TRG.append(B("dtp_pcls_%s" % c, B("OR", *_cond)))
    TRG.append(B("dtp_pin_%s" % c, B("OR", *["species_portrait = %s" % p_ for p_ in _PR[c]])))     # портрет из списка класса (без учёта типа вида)
    eb("cls_%s_on" % c, ru, en, x, y, _cw5, 32, pot=EDP(10, j + 1), sprite="GFX_dtp_btn_on", tt=("Открыты портреты класса «%s»." % ru, "Showing '%s' portraits." % en))
    eb("cls_" + c, ru, en, x, y, _cw5, 32, pot=EDP(10, extra=B("from", "NOT = { %s }" % chk("dtp_edcat", j + 1))),
       effect=B("from", setv("dtp_edcat", j + 1)), tt=("Показать все портреты класса «%s»." % ru, "Show all '%s' portraits." % en))
    # рамка лежит поверх кнопки класса — щелчок по ней делает то же самое (11.2.5: раньше рамка «съедала» щелчок)
    eb("cls_%s_h" % c, "", "", x, y, _cw5, 32, pot=EDP(10, extra="dtp_spx = { T = dtp_pcls_%s }" % c), effect=B("from", setv("dtp_edcat", j + 1)),
       sprite="GFX_dtp_sg", transp=True, tt=("Текущий портрет вида — из класса «%s». Нажмите, чтобы показать все портреты этого класса." % ru,
                                               "The species' current portrait is from the '%s' class. Click to show all portraits of this class." % en))
elab("pt_h2", "§YПОРТРЕТЫ КЛАССА§!  §gнажмите — портрет сменится у всего вида; виден в окнах игры (вид, правительство, дипломатия)§!",
     "§YCLASS PORTRAITS§!  §gclick — the whole species gets this portrait; it shows in the game windows (species, government, diplomacy)§!", EX0, EY0 + 34 + 3 * 36 + 4, EXW, pot=EDP(10), h=28)
_pw6 = (EXW - 5 * EGAP) // 6
_PTSEEN = set()
for j, (c, ru, en) in enumerate(CLS):
    for i, p_ in enumerate(_PR[c]):
        x = EX0 + (i % 6) * (_pw6 + EGAP); y = EY0 + 34 + 3 * 36 + 36 + (i // 6) * (ECH + EGAP)
        if p_ not in _PTSEEN: _PTSEEN.add(p_); TRG.append(B("dtp_pt_%s" % p_, "species_portrait = %s" % p_))
        card("pt_%s_%d" % (c, i), "%s %d" % (ru, i + 1), "%s %d" % (en, i + 1), x, y, _pw6, EDP(10, j + 1), None, "dtp_spx = { T = dtp_pt_%s }" % p_, None,
             act("species", "dtp_sp_load = yes\n" + B("if", B("limit", "exists = event_target:dtp_sp"), B("event_target:dtp_sp", "change_species_portrait = %s" % p_)), 67), "species",
             "Портрет «%s» (%s, №%d). Нажмите, чтобы поставить его основному виду A." % (p_, ru, i + 1), "Portrait '%s' (%s, #%d). Click to give it to A's main species." % (p_, en, i + 1))

# ---- кнопка «Открыть редактор» (главная панель) — эффект общий
ED_OPEN_EFF = INIT + "\n" + B("from", "set_country_flag = dtp_ed_open", "remove_country_flag = dtp_open",
                               B("if", B("limit", "NOT = { is_variable_set = dtp_edtab }"), setv("dtp_edtab", 1), setv("dtp_edcat", 1), setv("dtp_edpg", 1)), "country_event = { id = dtp.1995 scopes = { from = this } }")
print("редактор: элементов %d, условий «разрешено игрой» %d" % (sum(1 for g in GUI if g["where"] == "editor"), len(_OKN)))

# ================================================================ ЗНАЧКИ ИГРЫ на кнопках редактора (вкладки, подразделы, права, облик, модификаторы)
_SMI = {}
for _f in sorted(os.listdir(os.path.join(VC, "static_modifiers"))):
    _s = re.sub(r"#.*", "", open(os.path.join(VC, "static_modifiers", _f), encoding="utf-8-sig").read())
    for _m in re.finditer(r"^(\w+)\s*=\s*\{", _s, re.M):
        _i, _d = _m.end(), 1
        while _d and _i < len(_s): _d += {"{": 1, "}": -1}.get(_s[_i], 0); _i += 1
        _ic = re.search(r'icon\s*=\s*"([^"]+\.dds)"', _s[_m.end():_i])
        if _ic: _SMI[_m.group(1)] = _ic.group(1)
# ================================================================ 11. ЛИДЕРЫ (11.7)
# Лидер в редакторе — общая цель dtp_lv (см. LV_AUTO и dtp_vsync). Строка выбора лидера — над подразделами, на всех подразделах.
N_LV = lambda: need("dtp_need_lv", "Выберите лидера: «Следующий», «Правитель» или «Наследник» вверху раздела «Лидеры»", "exists = event_target:dtp_lv")
tren("Выберите лидера: «Следующий», «Правитель» или «Наследник» вверху раздела «Лидеры»", "Pick a leader: 'Next', 'Ruler' or 'Heir' at the top of the Leaders section")
TRG.append(B("dtp_lvx", "exists = event_target:dtp_lv", B("event_target:dtp_lv", "$T$ = yes")))
LVH = "AND = { exists = event_target:dtp_lv event_target:dtp_lv = { %s } }"     # условие на выбранного лидера (для рамок)
def LVOK(): return need_perm("state") + "\n" + N_TC() + "\n" + N_LV()
_LY = EY0 - 42
elab("lv_name", "§Y[dtp_lv.GetName]§!  §g·§! [dtp_lv.GetClass]  §g· уровень§! [dtp_lv.GetSkill]  §g· возраст§! [dtp_lv.GetAge]",
     "§Y[dtp_lv.GetName]§!  §g·§! [dtp_lv.GetClass]  §g· level§! [dtp_lv.GetSkill]  §g· age§! [dtp_lv.GetAge]", EX0, _LY, 470, pot=EDP(11) + "\nexists = event_target:dtp_lv", h=36)
elab("lv_none", "§gЛидер не выбран — «Следующий», «Правитель» или «Наследник»§!", "§gNo leader selected — 'Next', 'Ruler' or 'Heir'§!", EX0, _LY, 470,
     pot=EDP(11) + "\nNOT = { exists = event_target:dtp_lv }", h=36)
def _lv_next(cls=None):
    c = ["leader_class = %s" % cls] if cls else []
    unseen = B("limit", "NOT = { has_leader_flag = dtp_lseen }", *c)
    return B("event_target:dtp_t",
             B("if", B("limit", "NOT = { %s }" % B("any_owned_leader", "NOT = { has_leader_flag = dtp_lseen }", *c)),
               B("every_owned_leader", B("limit", *c) if c else "", "remove_leader_flag = dtp_lseen")),
             B("random_owned_leader", unseen, "set_leader_flag = dtp_lseen", "save_global_event_target_as = dtp_lv"))
_SELB = [("lv_next", "▶ Следующий", "▶ Next", 136, _lv_next(), "Выбрать следующего лидера державы A (по кругу, все классы).", "Pick the next leader of empire A (cycles through all classes)."),
         ("lv_ruler", "Правитель", "Ruler", 120, B("event_target:dtp_t", B("if", B("limit", "exists = ruler"), B("ruler", "save_global_event_target_as = dtp_lv"))),
          "Выбрать правителя державы A.", "Pick the ruler of empire A."),
         ("lv_heir", "Наследник", "Heir", 120, B("event_target:dtp_t", B("if", B("limit", "exists = heir"), B("heir", "save_global_event_target_as = dtp_lv"))),
          "Выбрать наследника державы A (если он есть).", "Pick the heir of empire A (if there is one).")]
_x = EX0 + 476
for nm, ru, en, w, body, tr, te in _SELB:
    eb(nm, ru, en, _x, _LY, w, 36, pot=EDP(11), allow=need_perm("state") + "\n" + N_TC(), effect=act("state", body, 90), tt=(tr, te))
    _x += w + 6
LCLS = [("official", "Чиновник", "Official"), ("scientist", "Учёный", "Scientist"), ("commander", "Командир", "Commander")]
LSUB = [(1, "Лидер", "Leader")] + [(i + 2, ru, en) for i, (_k, ru, en) in enumerate(LCLS)] + [(5, "Общие черты", "Shared traits"), (6, "Отрицательные", "Negative")]
subtabs(11, LSUB, dy=42)
# ---- подраздел 1: действия с лидером (строки: подпись слева, кнопки справа)
_RW = 44
def lrow(i, ru, en):
    elab("lr%d" % i, "§Y%s§!" % ru, "§Y%s§!" % en, EX0, EY0 + 44 + i * _RW + 6, 150, pot=EDP(11, 1), h=26)
    return EY0 + 44 + i * _RW
def lbtn(nm, ru, en, x, y, w, body, code, tr, te, has=None, sprite="GFX_dtp_btn", lead=True):
    eff = act("state", B("event_target:dtp_lv", body) if lead else body, code)
    allow = LVOK() if lead else need_perm("state") + "\n" + N_TC()
    eb(nm, ru, en, x, y, w, 38, pot=EDP(11, 1), allow=allow, effect=eff, tt=(tr, te), sprite=sprite)
    if has:
        eb(nm + "_h", "", "", x, y, w, 38, pot=EDP(11, 1) + "\n" + (LVH % has), sprite="GFX_dtp_sg", transp=True, label=True); GUI[-1]["passthru"] = True
def lbtns(y, items, x0=EX0 + 156, gap=6):
    x = x0
    for it in items:
        lbtn(*(it[:3] + (x, y, it[3]) + it[4:]))
        x += it[3] + gap
# 1) выбрать существующего по классу; 2) создать нового (вид — из строки «Вид» ниже)
y = lrow(0, "Выбрать", "Pick")
lbtns(y, [("lv_n_%s" % k, "▶ %s" % ru, "▶ %s" % en, 150, _lv_next(k), 90,
           "Выбрать для правки следующего лидера державы A класса «%s» (по кругу). Новых лидеров не создаёт." % ru,
           "Pick the next existing %s of empire A for editing (in a loop). Does not create anyone." % en.lower(), None, "GFX_dtp_btn", False)
          for k, ru, en in LCLS])
y = lrow(1, "Создать нового", "Create new")
lbtns(y, [("lv_c_%s" % k, "+ %s" % ru, "+ %s" % en, 150, "dtp_sp_load = yes\n" + B("event_target:dtp_t", B("create_leader", "class = %s" % k, "species = event_target:dtp_sp", "name = random", "skill = 1"),
                                                                             B("last_created_leader", "save_global_event_target_as = dtp_lv")), 50,
           "Создать НОВОГО лидера класса «%s» в державе A и сразу выбрать его. Вид — выбранный в строке «Вид» (по умолчанию — основной вид A)." % ru,
           "Create a NEW %s in empire A and select them. Species — the one picked in the Species row (A's main species by default)." % en.lower(), None, "GFX_dtp_btn", False) for k, ru, en in LCLS])
# 2) уровень
y = lrow(2, "Уровень", "Level")
lbtns(y, [("lv_lvl%d" % n, str(n), str(n), 44, "set_skill = %d" % n, 91,
           "Сразу поставить уровень %d. §HВыбора черт при этом не будет§! — чтобы выбирать черты на каждом уровне, давайте опыт (строка ниже)." % n,
           "Set level %d right away. §HNo trait picks this way§! — to pick traits on each level, give experience (row below)." % n) for n in range(1, 11)])
# 11.7.6: опыт — уровни растут как в игре, на каждом уровне игра предлагает черты (по замечанию: set_skill сразу на 10 — без выбора черт)
y = lrow(3, "Опыт", "Experience")
lbtns(y, [("lv_xp%d" % v, "+%s опыта" % lab_, "+%s XP" % lab_, w_, "add_experience = %d" % v, 91,
           "Добавить лидеру %s опыта. Уровни растут как в игре, и на каждом новом уровне игра предлагает выбрать черту.%s" % (lab_, extra_ru),
           "Give the leader %s experience. Levels go up as in the game, and on each new level the game offers a trait pick.%s" % (lab_, extra_en))
          for v, lab_, w_, extra_ru, extra_en in ((250, "250", 120, " Примерно +1 уровень в начале.", " About +1 level early on."),
                                                  (1000, "1000", 130, "", ""),
                                                  (5000, "5000", 130, "", ""),
                                                  (20000, "20 000", 150, " Хватает до 10 уровня с любого.", " Enough for level 10 from any level."))])
# 3) возраст и бессмертие
y = lrow(4, "Возраст", "Age")
lbtns(y, [("lv_age%d" % a, str(a), str(a), 44, "set_age = %d" % a, 91, "Возраст лидера: %d." % a, "Leader age: %d." % a) for a in (25, 35, 50, 70, 90)] +
         [("lv_imm1", "Бессмертен", "Immortal", 118, "set_immortal = yes", 91, "Сделать лидера бессмертным.", "Make the leader immortal.", "is_immortal = yes"),
          ("lv_imm0", "Смертен", "Mortal", 96, "set_immortal = no", 91, "Снять бессмертие, выданное скриптом (бессмертие вида не снимается).", "Remove script-granted immortality (species immortality stays).", "is_immortal = no"),
          ("lv_frz1", "Не стареет", "No aging", 112, "freeze_leader_age = yes", 91, "Остановить старение лидера.", "Stop the leader from aging."),
          ("lv_frz0", "Стареет", "Ages", 96, "freeze_leader_age = no", 91, "Вернуть старение лидера.", "Let the leader age again.")])
# 4) класс и пол
y = lrow(5, "Класс · пол", "Class · gender")
lbtns(y, [("lv_cl_%s" % k, ru, en, 112, "change_leader_class = %s" % k, 91, "Сменить класс лидера на «%s»." % ru, "Change the leader's class to %s." % en, "leader_class = %s" % k) for k, ru, en in LCLS] +
         [("lv_g_%s" % g, ru, en, 104, "set_gender = %s" % g, 91, "Пол лидера: %s." % ru.lower(), "Leader gender: %s." % en.lower(), "gender = %s" % g)
          for g, ru, en in (("male", "Мужской", "Male"), ("female", "Женский", "Female"), ("indeterminable", "Без пола", "None"))], gap=6)
# 5) ранг
y = lrow(6, "Ранг", "Rank")
lbtns(y, [("lv_t_%s" % k.split("_")[-1], ru, en, 150, "set_leader_tier = %s" % k, 91, "Ранг лидера: %s." % ru.lower(), "Leader rank: %s." % en.lower(), "is_leader_tier = %s" % k)
          for k, ru, en in (("leader_tier_default", "Обычный", "Regular"), ("leader_tier_renowned", "Прославленный", "Renowned"), ("leader_tier_legendary", "Легендарный", "Legendary"))])
# 6) должность
y = lrow(7, "Должность", "Post")
lbtns(y, [("lv_unas", "Снять с должности", "Unassign", 190, "unassign_leader = this", 91, "Снять лидера с флота, планеты, сектора или армии.", "Remove the leader from their fleet, planet, sector or army."),
          ("lv_uncl", "Убрать из совета", "Remove from council", 190, "remove_from_empire_council = yes", 91, "Убрать лидера из совета державы.", "Remove the leader from the empire council.")])
# 7) черты разом
y = lrow(8, "Черты", "Traits")
lbtns(y, [("lv_rc", "+ случайная", "+ random", 120, "add_trait = { trait = random_common show_message = no }", 92, "Добавить случайную обычную черту.", "Add a random common trait."),
          ("lv_rn", "+ отрицательная", "+ negative", 140, "add_trait = { trait = random_negative show_message = no }", 92, "Добавить случайную отрицательную черту.", "Add a random negative trait."),
          ("lv_xn", "− отрицательные", "− negative", 140, "remove_all_negative_traits = yes", 92, "Убрать все отрицательные черты.", "Remove all negative traits."),
          ("lv_xp2", "− положительные", "− positive", 140, "remove_all_positive_traits = yes", 92, "Убрать все положительные черты.", "Remove all positive traits."),
          ("lv_xa", "− все", "− all", 80, "remove_all_traits = yes", 92, "Убрать все черты лидера.", "Remove all of the leader's traits.")])
# 9) вид: тот же список видов державы A, что в «Чертах вида» (выбор общий)
y = lrow(9, "Вид", "Species")
_spk_row("lspk", EX0 + 156, y + 2, lambda extra="": EDP(11, 1, extra=extra),
         ("Выбран этот вид: из него создаются новые лидеры и его получает лидер по кнопке «Вид лидера → выбранный».",
          "This species is selected: new leaders are created of it, and «Leader species → picked» gives it to the leader."),
         ("Выбрать этот вид державы A для новых лидеров и для кнопки «Вид лидера → выбранный».", "Pick this species of empire A for new leaders and for «Leader species → picked»."))
# 10) прочее: вид, передача B, смерть
y = lrow(10, "Прочее", "Other")
lbtn("lv_sp", "Вид лидера → выбранный", "Leader species → picked", EX0 + 156, y, 210, "dtp_sp_load = yes\n" + B("event_target:dtp_lv", "change_species = event_target:dtp_sp"), 91,
     "Сменить вид лидера на вид, выбранный в строке «Вид» (по умолчанию — основной вид A).", "Change the leader's species to the one picked in the Species row (A's main species by default).", lead=False)
_gv = act("state", B("event_target:dtp_lv", "set_owner = event_target:dtp_r"), 93)
eb("lv_give", "Передать получателю B", "Give to recipient B", EX0 + 372, y, 220, 38, pot=EDP(11, 1), allow=LVOK() + "\n" + N_RCP(), effect=_gv,
   tt=("Передать лидера получателю B (выбирается в панели DTP, раздел «Держава»).", "Give the leader to recipient B (picked in the DTP panel, Empire section)."))
eb("lv_kill", "Убить лидера", "Kill leader", EX0 + 598, y, 180, 38, pot=EDP(11, 1), allow=LVOK(),
   effect=act("state", B("event_target:dtp_lv", "kill_leader = { show_notification = no }"), 94), sprite="GFX_dtp_btn_danger",
   tt=("Лидер умрёт. Это нельзя отменить.", "The leader dies. This cannot be undone."))
# ---- подразделы 2–6: черты (карточки: значок черты игры, зелёная рамка — есть у лидера, красная метка — не для класса лидера)
_LTS = _ed.leader_traits(VC, _SPRT)
_LKIND = {k: (ru, en) for k, ru, en in _ed.LT_MODS}
def _ltmods(it, lang):
    out = []
    for blk, mods in it["mods"]:
        txt = MODS(mods, "§g%s:§!\n" % _LKIND[blk][lang])
        if txt: out.append(txt)
    return "".join(out)
_CLSOK = {}
def _clsok(classes):
    key = "_".join(c[:3] for c in classes)
    if key not in _CLSOK:
        _CLSOK[key] = nm = "dtp_lc_" + key
        TRG.append(B(nm, B("OR", *["leader_class = %s" % c for c in classes])))
        _OKN[nm] = 1
    return "dtp_lvx = { T = %s }" % _CLSOK[key]
def _lt_cat(it):
    if it["cat"] == "negative": return 6
    if len(it["classes"]) == 1: return {"official": 2, "scientist": 3, "commander": 4}[it["classes"][0]]
    return 5
_CLSRU = dict((k, ru) for k, ru, en in LCLS); _CLSEN = dict((k, en) for k, ru, en in LCLS)
# у ступеней черт (_2, _3) своего названия в переводе игры нет — игра показывает название основной черты (replace_traits) со ступенью
_LTLOC = json.load(open(os.path.join(os.path.dirname(os.path.abspath(_ed.__file__)), "i18n", "game_ltrait_loc.json"), encoding="utf-8"))
_LTBY = {it["key"]: it for it in _LTS}
_ROMAN = {2: "II", 3: "III", 4: "IV", 5: "V"}
# 11.7.2: названия, собранные игрой из [скриптовой локализации] лидера — в окне державы дают «Wrong scope» в error.log; берём их обычный вариант
_LTNAME_FIX = {"leader_trait_backup_clone": "leader_trait_backup_clone_default", "trait_imperial_heir": "imperial_heir",
               "leader_trait_salvager": "leader_trait_salvager_regular", "leader_trait_chosen": "leader_trait_chosen_default", "leader_trait_ruler_hive_mind": "RULER"}
def _ltname(it):
    """(ключ названия, ключ описания или None, суффикс ступени)"""
    k, seen = it["key"], set()
    if k in _LTNAME_FIX:
        return _LTNAME_FIX[k], (k + "_desc" if _LTLOC.get(k, [True, True])[1] else None), ""
    base = k
    if not _LTLOC.get(k, [True, True])[0]:
        # нет своего названия: идём по цепочке replace_traits до корня (у _2 название уже содержит «II»)
        chain = [k]
        while _LTBY.get(chain[-1], {}).get("repl") and chain[-1] not in seen:
            seen.add(chain[-1]); chain.append(_LTBY[chain[-1]]["repl"][0])
        base = next((c for c in reversed(chain) if _LTLOC.get(c, [True, True])[0]), chain[-1])
    suf = ""
    if base != k:
        m = re.search(r"_(\d)$", k); n = int(m.group(1)) if m else (it["tier"] or 2)
        suf = " " + _ROMAN.get(n, str(n))
    desc_base = base
    base = _LTNAME_FIX.get(base, base)       # 11.7.4: и у ступеней II/III таких черт (backup_clone_2 → «Лидер-клон II»)
    name_ok = _LTLOC.get(base, [True, True])[0] if base == desc_base else True
    desc = desc_base + "_desc" if _LTLOC.get(desc_base, [True, True])[1] else None
    return (base if name_ok else None), desc, suf
def mk(i, it, x, y, w, pot):
    k = it["key"]
    nk, dk, suf = _ltname(it)
    nm = ("$%s$%s" % (nk, suf)) if nk else re.sub(r"^(leader_trait_|trait_ruler_|trait_|subclass_)", "", k).replace("_", " ").capitalize()
    desc = ("\n$%s$" % dk) if dk else ""
    has = LVH % ("has_trait = %s" % k)
    ok = _clsok(it["classes"]) if len(it["classes"]) < 3 else None
    # 11.8.2: игра молча не даёт черту, если у лидера есть противоположная — сначала снимаем противоположные
    opp = [B("if", B("limit", "has_trait = %s" % o), "remove_trait = %s" % o) for o in it.get("opp", [])]
    body = B("event_target:dtp_lv", B("if", B("limit", "has_trait = %s" % k), "remove_trait = %s" % k), B("else", *opp, "add_trait = { trait = %s show_message = no }" % k))
    oru = ("\n§gПротивоположные черты снимаются.§!" if opp else ""); oen = ("\n§gOpposite traits are removed.§!" if opp else "")
    cls_ru = ", ".join(_CLSRU[c] for c in it["classes"]); cls_en = ", ".join(_CLSEN[c] for c in it["classes"])
    card("lt_" + k, nm, nm, x, y, w, pot, it["icon"], has, ok, act("state", body, 92), "state",
         "§Y%s§!  §g(%s)§!%s%s\n\n§gНажмите: добавить черту лидеру; если уже есть — убрать.§!%s" % (nm, cls_ru, desc, _ltmods(it, 0), oru),
         "§Y%s§!  §g(%s)§!%s%s\n\n§gClick: add the trait to the leader; if present — remove it.§!%s" % (nm, cls_en, desc, _ltmods(it, 1), oen),
         need=N_TC() + "\n" + N_LV(), light="leader_trait_icons" in (it["icon"] or ""))
for _c in range(2, 7):
    _items = sorted([it for it in _LTS if _lt_cat(it) == _c], key=lambda it: (it["cat"] != "basic", it["key"]))
    grid_items(11, _c, _items, mk, dy=44)
print("редактор: черт лидеров %d (%s)" % (len(_LTS), ", ".join("%d: %d" % (c, sum(1 for it in _LTS if _lt_cat(it) == c)) for c in range(2, 7))))

# ================================================================ 12. ТЕХНОЛОГИИ (11.7): действия разом + карточки по областям; убрать технологию игра не умеет
_TCH = _ed.technologies(VC, _SPRT)
_TEL = json.load(open(os.path.join(os.path.dirname(os.path.abspath(_ed.__file__)), "i18n", "game_techedict_loc.json"), encoding="utf-8"))
TAREA = [("physics", "Физика", "Physics"), ("society", "Общество", "Society"), ("engineering", "Инженерия", "Engineering")]
_TAR = {k: (ru, en) for k, ru, en in TAREA}
TSUB = [(1, "Действия", "Actions")] + [(i + 2, ru, en) for i, (_k, ru, en) in enumerate(TAREA)] + [(5, "Повторяемые", "Repeatable"), (6, "Особые", "Special")]
subtabs(12, TSUB)
def _t_cat(it):
    if it["repeat"]: return 5
    if it["special"]: return 6
    return {"physics": 2, "society": 3, "engineering": 4}[it["area"]]
# разом: «уровни 0…N области» — общие эффекты на каждую пару (область, уровень); без принудительного режима — только то, что держава может получить
TFORCE = B("if", B("limit", B("from", "dtp_force_active = yes")), B("event_target:dtp_t", "set_country_flag = dtp_tforce"))
def _tg(k):
    return B("if", B("limit", "NOT = { has_technology = %s }" % k, B("OR", "has_country_flag = dtp_tforce", "can_research_technology = %s" % k)),
             "give_technology = { tech = %s message = no }" % k)
for _a, _ru, _en in TAREA:
    for _tr in range(0, 6):
        _ks = sorted(it["key"] for it in _TCH if it["area"] == _a and it["tier"] == _tr and not it["repeat"] and not it["special"])
        EFF.append(B("dtp_tgv_%s_%d" % (_a, _tr), *([_tg(k) for k in _ks] or ['log = "DTP: no techs"'])))
_TROW = 44
def trow(i, ru, en):
    elab("tr%d" % i, "§Y%s§!" % ru, "§Y%s§!" % en, EX0, EY0 + i * _TROW + 6, 150, pot=EDP(12, 1), h=26)
    return EY0 + i * _TROW
def tbtn(nm, ru, en, x, y, w, body, code, tr, te, extra_allow="", sprite="GFX_dtp_btn"):
    eb(nm, ru, en, x, y, w, 38, pot=EDP(12, 1), allow=need_perm("state") + "\n" + N_TC() + extra_allow, effect=act("state", body, code), tt=(tr, te), sprite=sprite)
def _tbulk(areas, n):
    calls = ["dtp_tgv_%s_%d = yes" % (a, tr) for tr in range(0, n + 1) for a in areas]
    return TFORCE + "\n" + B("event_target:dtp_t", *calls, "remove_country_flag = dtp_tforce")
y = trow(0, "Текущие", "Current")
_x = EX0 + 156
for nm, ru, en, w, e, tr, te in (("t_fin", "Завершить все", "Finish all", 170, "finish_all_researches = yes", "Мгновенно завершить все текущие исследования державы A.", "Instantly finish all current research of empire A."),
                                 ("t_p25", "+25%", "+25%", 90, "progress_all_researches = 0.25", "Продвинуть текущие исследования A на четверть.", "Advance A's current research by a quarter."),
                                 ("t_p50", "+50%", "+50%", 90, "progress_all_researches = 0.5", "Продвинуть текущие исследования A на половину.", "Advance A's current research by half.")):
    tbtn(nm, ru, en, _x, y, w, B("event_target:dtp_t", e), 97, tr, te); _x += w + 6
_TLV = [(1, "Ур. 0–1", "Tier 0–1"), (2, "До 2", "Up to 2"), (3, "До 3", "Up to 3"), (4, "До 4", "Up to 4"), (5, "Все уровни", "All tiers")]
for _i, (_areas, ru, en, gru, gen_) in enumerate([(["physics"], "Физика", "Physics", "области «Физика»", "Physics"), (["society"], "Общество", "Society", "области «Общество»", "Society"),
                                                  (["engineering"], "Инженерия", "Engineering", "области «Инженерия»", "Engineering"),
                                                  ([a for a, _r, _e in TAREA], "Все области", "All areas", "всех трёх областей", "all three areas")]):
    y = trow(1 + _i, ru, en)
    _x = EX0 + 156
    for n, lru, len_ in _TLV:
        w = 150 if n == 5 else 112
        tbtn("t_%d_%d" % (_i, n), lru, len_, _x, y, w, _tbulk(_areas, n), 96,
             "Изучить все обычные технологии %s уровней 0–%d (без повторяемых и особых), без затрат. Без принудительного режима — только те, что держава A может получить по правилам игры; в принудительном — все." % (gru, n),
             "Research all regular technologies of %s, tiers 0–%d (no repeatable or special ones), for free. Without force mode — only those empire A may get by the game's rules; in force mode — all." % (gen_, n))
        _x += w + 6
_REP = sorted(it["key"] for it in _TCH if it["repeat"])
y = trow(5, "Повторяемые", "Repeatable")
tbtn("t_rep1", "+1 уровень всех", "+1 level of all", EX0 + 156, y, 190, B("event_target:dtp_t", *["give_technology = { tech = %s message = no }" % k for k in _REP]), 96,
     "Дать державе A следующий уровень каждой повторяемой технологии (%d шт.)." % len(_REP), "Give empire A the next level of every repeatable technology (%d)." % len(_REP))
y = trow(6, "Чужие", "Others'")
tbtn("t_copy", "Все технологии получателя B", "All techs of recipient B", EX0 + 156, y, 290, B("event_target:dtp_t", "copy_techs_from = { target = event_target:dtp_r }"), 96,
     "A получает технологии, которые есть у получателя B (правила игры учитываются: недоступные A технологии не копируются).",
     "A gets the technologies recipient B has (the game's rules apply: techs A cannot have are not copied).", extra_allow="\n" + N_RCP())
elab("t_note", "§gИзученную технологию игра убрать не позволяет.§!", "§gThe game cannot remove a researched technology.§!", EX0, EY0 + 7 * _TROW + 10, EXW, pot=EDP(12, 1), h=26)
elab("t_note2", "§gОсобые технологии (Павших империй, событий) — по одной во вкладке «Особые».§!", "§gSpecial techs (Fallen Empires, events) — one by one in the Special tab.§!",
     EX0, EY0 + 7 * _TROW + 38, EXW, pot=EDP(12, 1), h=26)
# 12.1.6: что открывает технология (постройки, районы, компоненты, корабли, указы…) — названия из игры, до 10 штук
_TUNL = _FXM.tech_unlocks(FXG)
def _tunl(k):
    u = _TUNL.get(k, [])
    if not u: return ("", "")
    more = len(u) - 10
    ln = ", ".join("$%s$" % x for x in u[:10])
    r = FX_JOIN(("§gОткрывает:§!", "§gUnlocks:§!", "§g解锁：§!"), [_fxrow(ln, ln)] + ([_fxrow("§gи ещё %d§!" % more, "§gand %d more§!" % more, "§g以及另外%d项§!" % more)] if more > 0 else []))
    return r
# карточки
def mk(i, it, x, y, w, pot):
    k = it["key"]
    TRG.append(B("dtp_has_th_%s" % k, "has_technology = %s" % k))
    has = "dtp_tcx = { T = dtp_has_th_%s }" % k
    # 11.7.6: красная метка — только если у технологии есть своё условие (potential) и держава ему не подходит
    # (биокорабли без «Биогенезиса», кочевники, машины, DLC…). Предыдущие технологии не учитываются — их нехватка не запрет.
    ok = okx("th_" + k, "\n".join(it["req"]))
    nm = "$%s$" % k if _TEL.get(k, [True])[0] else k
    desc = ("\n$%s_desc$" % k) if _TEL.get(k, [True, True])[1] else ""
    # область и направление — названиями самой игры ($PHYSICS$, $computing$): строка подсказки одна на все технологии (и для перевода)
    cats = ", ".join("$%s$" % c_ for c_ in it["cats"])
    tags = [("§Mредкая технология§!", "§Mrare technology§!")] if it["rare"] else []
    tags += [("§Rопасная технология§!", "§Rdangerous technology§!")] if it["dangerous"] else []
    tags += [("§Hособая: обычно не выпадает в исследованиях§!", "§Hspecial: normally not offered for research§!")] if it["special"] else []
    def info(lang):
        head = "§g($%s$%s · %s %d)§!" % (it["area"].upper(), (" / " + cats) if cats else "", ("уровень", "tier")[lang], it["tier"])
        return head + "".join("\n" + tg[lang] for tg in tags)
    if it["repeat"]:
        body = B("event_target:dtp_t", "give_technology = { tech = %s message = no }" % k)
        hr, he = "§gНажмите: следующий уровень технологии (повторно — ещё уровень).§!", "§gClick: the next level of the technology (click again for one more).§!"
    else:
        body = B("event_target:dtp_t", B("if", B("limit", "NOT = { has_technology = %s }" % k), "give_technology = { tech = %s message = no }" % k))
        hr, he = "§gНажмите: изучить технологию. Убрать изученную игра не позволяет.§!", "§gClick: research the technology. The game cannot remove a researched one.§!"
    card("th_" + k, nm, nm, x, y, w, pot, it["icon"], has, ok, act("state", body, 95), "state",
         "§Y%s§!  %s%s%s%s\n\n%s" % (nm, info(0), desc, FXK("technology", k)[0], _tunl(k)[0], hr), "§Y%s§!  %s%s%s%s\n\n%s" % (nm, info(1), desc, FXK("technology", k)[1], _tunl(k)[1], he))
for _c in range(2, 7):
    _items = sorted([it for it in _TCH if _t_cat(it) == _c], key=lambda it: (it["tier"], it["key"]))
    grid_items(12, _c, _items, mk)
print("редактор: технологий %d (%s)" % (len(_TCH), ", ".join("%d: %d" % (c, sum(1 for it in _TCH if _t_cat(it) == c)) for c in range(2, 7))))

# ================================================================ 13. УКАЗЫ (11.7): включить бесплатно; выключить — в окне указов игры (команды «убрать указ» в игре нет)
_EDS = _ed.edicts(VC, _SPRT)
ESUB13 = [(1, "Указы", "Edicts"), (2, "Кампании", "Campaigns"), (3, "Амбиции и жертвы", "Ambitions & sacrifices"), (4, "Из дополнений", "From DLC")]
subtabs(13, ESUB13)
def mk(i, it, x, y, w, pot):
    k = it["key"]
    TRG.append(B("dtp_has_ed_%s" % k, "has_edict = %s" % k))
    has = "dtp_tcx = { T = dtp_has_ed_%s }" % k
    ok = okx("ed_" + k, "\n".join(it["req"]))
    lk = "edict_" + k
    nm = "$%s$" % lk if _TEL.get(lk, [True])[0] else k
    desc = ("\n$%s_desc$" % lk) if _TEL.get(lk, [True, True])[1] else ""
    ln = ("§g(постоянный)§!", "§g(permanent)§!") if it["perpetual"] else ("§g(на время)§!", "§g(timed)§!")
    body = B("event_target:dtp_t", B("if", B("limit", "NOT = { has_edict = %s }" % k), "add_edict = %s" % k))
    card("edc_" + k, nm, nm, x, y, w, pot, it["icon"], has, ok, act("state", body, 98), "state",
         "§Y%s§!  %s%s%s\n\n§gНажмите: включить указ бесплатно (без затрат единства и места). Выключить — в окне указов игры.§!" % (nm, ln[0], desc, FXK("edicts", it["key"])[0] or MODS(it["mods"])),
         "§Y%s§!  %s%s%s\n\n§gClick: enact the edict for free (no unity or capacity cost). Turn it off in the game's edicts window.§!" % (nm, ln[1], desc, FXK("edicts", it["key"])[1] or MODS(it["mods"])))
for _c in range(1, 5):
    grid_items(13, _c, sorted([it for it in _EDS if it["grp"] == _c], key=lambda it: it["key"]), mk)
print("редактор: указов %d (%s)" % (len(_EDS), ", ".join("%d: %d" % (c, sum(1 for it in _EDS if it["grp"] == c)) for c in range(1, 5))))

# ================================================================ 15. ИДЕОЛОГИЯ (12.0, игра 4.6 + дополнение Willpower)
# Эффекты — из документации игры 4.6 (script_documentation): create_ideology, adopt_ideology, abandon_adopted_ideology,
# add_ideological_strength, reroll_tenets (ступени 1–3: TENETS_TIER_MIN/MAX), declare_ideological_rival, destroy_ideology.
# Отдельного эффекта «добавить принцип» в игре нет: принципы даёт сила идеологии, их можно перебросить или взять у державы B.
if IDEO:
    _IT = _ed.top(os.path.join(VC, "ideologies/00_ideology_types.txt"))
    _ITYPES = [k for k in _IT if not k.startswith("#")]
    TRG.append(B("dtp_has_ideo", "adopted_ideology_level >= 0"))
    TRG.append(B("dtp_ideo_on", "ideologies_enabled = yes"))
    tren("У державы A нет идеологии — сначала создайте или примите её", "Empire A has no ideology — create or adopt one first")
    IDOK = lambda: need("dtp_need_ideo", "У державы A нет идеологии — сначала создайте или примите её", "dtp_tcx = { T = dtp_has_ideo }")
    def irow(i, ru, en):
        elab("i15r_%d" % i, "§Y%s§!" % ru, "§Y%s§!" % en, EX0, EY0 + i * 44 + 6, 150, pot=EDP(15), h=26)
        return EY0 + i * 44
    _ID = "gfx/interface/icons/"
    def ibtn(nm, ru, en, x, y, w, body, tr, te, extra_allow="", sprite="GFX_dtp_btn", ic=None):
        """Кнопка вкладки «Идеология»; ic — значок игры слева (как на карточках редактора)."""
        pad = "              " if ic else ""
        eb(nm, pad + ru, pad + en, x, y, w, 38, pot=EDP(15), allow=need_perm("state") + "\n" + N_TC() + extra_allow, effect=act("state", B("event_target:dtp_t", body), 20),
           tt=(tr, te), sprite=sprite, left=bool(ic))
        if ic:
            eb(nm + "_ic", "", "", x + 5, y + 4, 30, 30, pot=EDP(15), sprite=gspr(ic), transp=True, label=True); GUI[-1]["passthru"] = True
    T_ = "event_target:dtp_t"
    elab("i15_off", "§RИдеологии выключены в настройках этой партии — кнопки ничего не сделают.§!", "§RIdeologies are disabled in this game's setup — the buttons will do nothing.§!",
         EX0, EY0 - 40, EXW, pot=EDP(15, extra="NOT = { dtp_ideo_on = yes }"), h=26)
    elab("i15_st1", "§gУ державы A сейчас §Gесть§! идеология.§!", "§gEmpire A §Ghas§! an ideology now.§!", EX0, EY0 - 40, EXW, pot=EDP(15, extra="dtp_ideo_on = yes\ndtp_tcx = { T = dtp_has_ideo }"), h=26)
    elab("i15_st0", "§gУ державы A §Yнет§! идеологии.§!", "§gEmpire A has §Yno§! ideology.§!", EX0, EY0 - 40, EXW, pot=EDP(15, extra="dtp_ideo_on = yes\ndtp_has_tc = yes\nNOT = { dtp_tcx = { T = dtp_has_ideo } }"), h=26)
    # ряд 0–1: создать
    y = irow(0, "Создать", "Create")
    _IW = (EXW - 156 - 4 * EGAP) // 5      # ряд «Сила» — 5 кнопок
    _IW4 = (EXW - 156 - 3 * EGAP) // 4     # остальные ряды — 4 кнопки со значками
    ibtn("i15_new", "По этикам A", "From A's ethics", EX0 + 156, y, _IW4, "set_country_flag = ideology_initiated\ncreate_ideology = { auto_adopt = yes }",
         "Создать державе A новую идеологию по её этикам и сразу принять её (как это делает игра). Если у A уже есть идеология — новая её заменит.",
         "Create a new ideology for empire A from its ethics and adopt it right away (as the game does). If A already has an ideology, the new one replaces it.", ic=_ID + "diplomacy/diplomacy_ideology.dds")
    ibtn("i15_newb", "С принципами B", "With B's tenets", EX0 + 156 + (_IW4 + EGAP), y, _IW4, "set_country_flag = ideology_initiated\ncreate_ideology = { tenets = event_target:dtp_r auto_adopt = yes }",
         "Создать державе A новую идеологию с принципами идеологии получателя B и сразу принять её.",
         "Create a new ideology for empire A with the tenets of recipient B's ideology and adopt it right away.", extra_allow="\n" + N_RCP(), ic=_ID + "diplomacy/diplomacy_impose_ideology.dds")
    _ITN = {"xenophobe_militarist": ("Ксенофоб.+милит.", "Xenophobe+Milit."), "xenophobe_pacifist": ("Ксенофоб.+пациф.", "Xenophobe+Pacif.")}      # кнопка ~140 px
    _ITF = {"xenophobe_militarist": ("Ксенофобия + милитаризм", "Xenophobe + Militarist"), "xenophobe_pacifist": ("Ксенофобия + пацифизм", "Xenophobe + Pacifist")}      # в подсказке — полностью
    _IDH = ("§gЧто даёт идеология:§!", "§gWhat the ideology gives:§!", "§g意识形态效果：§!")
    for j, k in enumerate(_ITYPES):
        ru_, en_ = _ITN.get(k, (ETH_RU.get(k, k), ETH_EN.get(k, k)))
        rf_, ef_ = _ITF.get(k, (ru_, en_))
        x = EX0 + 156 + ((j + 2) % 4) * (_IW4 + EGAP); yy = y + ((j + 2) // 4) * 44
        _eth = "xenophobe" if k.startswith("xenophobe") else k        # значок фракции этой этики (как у идеологических фракций игры)
        ibtn("i15_t_%s" % k, ru_, en_, x, yy, _IW4, "set_country_flag = ideology_initiated\ncreate_ideology = { type = %s auto_adopt = yes }" % k,
             "Создать державе A идеологию типа «%s» и сразу принять её. Если у A уже есть идеология — новая её заменит.%s" % (rf_, FXK("ideologies", k, head=_IDH)[0]),
             "Create an ideology of type '%s' for empire A and adopt it right away. If A already has an ideology, the new one replaces it.%s" % (ef_, FXK("ideologies", k, head=_IDH)[1]),
             ic=_ID + "factions/types/faction_icons_ideological_%s.dds" % _eth)
    _r = (len(_ITYPES) + 2 + 3) // 4      # строк под «Создать»
    y = irow(_r, "Принять", "Adopt")
    ibtn("i15_adb", "Идеологию B", "B's ideology", EX0 + 156, y, _IW4, B("event_target:dtp_r", B("ideology", "save_event_target_as = dtp_ideo_b")) + "\nadopt_ideology = event_target:dtp_ideo_b",
         "Держава A принимает идеологию получателя B.", "Empire A adopts recipient B's ideology.", extra_allow="\n" + N_RCP() + "\n" + N_DIFF(), ic=_ID + "diplomacy/diplomacy_impose_ideology.dds")
    ibtn("i15_ab", "Отказаться", "Abandon", EX0 + 156 + (_IW4 + EGAP), y, _IW4, "abandon_adopted_ideology = yes",
         "Держава A отказывается от своей идеологии (сама идеология остаётся в игре).", "Empire A abandons its ideology (the ideology itself stays in the game).", extra_allow="\n" + IDOK(), sprite="GFX_dtp_btn_warn", ic=_ID + "alerts/alert_ideology.dds")
    ibtn("i15_del", "Уничтожить", "Destroy", EX0 + 156 + 2 * (_IW4 + EGAP), y, _IW4, B("ideology", "destroy_ideology = yes"),
         "Уничтожить идеологию державы A целиком — её потеряют все, кто её принял.", "Destroy empire A's ideology entirely — everyone who adopted it loses it.", extra_allow="\n" + IDOK(), sprite="GFX_dtp_btn_danger", ic=_ID + "diplomacy/diplomacy_force_ideology.dds")
    ibtn("i15_riv", "B — соперник", "B — rival", EX0 + 156 + 3 * (_IW4 + EGAP), y, _IW4, "declare_ideological_rival = event_target:dtp_r",
         "Объявить получателя B идеологическим соперником державы A (без ограничения на число соперников).",
         "Declare recipient B an ideological rival of empire A (ignores the rivalry limit).", extra_allow="\n" + N_RCP() + "\n" + N_DIFF() + "\n" + IDOK(), ic=_ID + "diplomacy/diplomacy_ideological_rival.dds")
    y = irow(_r + 1, "Сила", "Strength")
    for j, v in enumerate((100, 500, 1000, 5000, -500)):
        ibtn("i15_s%s" % str(v).replace("-", "m"), ("%+d" % v), ("%+d" % v), EX0 + 156 + j * (_IW + EGAP), y, _IW, "add_ideological_strength = %d" % v,
             ("Идеологическая сила державы A: %+d (растёт уровень идеологии — открываются принципы)." % v) if v > 0 else ("Идеологическая сила державы A: %+d (уровень идеологии может упасть — принципы закроются)." % v),
             ("Empire A's ideological strength: %+d (the ideology level grows — tenets unlock)." % v) if v > 0 else ("Empire A's ideological strength: %+d (the ideology level may drop — tenets lock)." % v), extra_allow="\n" + IDOK(), sprite="GFX_dtp_btn_warn" if v < 0 else "GFX_dtp_btn")
    y = irow(_r + 2, "Принципы", "Tenets")
    ibtn("i15_rr", "Перебросить все", "Reroll all", EX0 + 156, y, _IW4, B("ideology", B("reroll_tenets", "tier = 1", "tier = 2", "tier = 3")),
         "Перебросить принципы идеологии державы A на всех трёх ступенях (бесплатно, без ожидания).",
         "Reroll the tenets of empire A's ideology at all three tiers (free, no cooldown).", extra_allow="\n" + IDOK(), ic=_ID + "alerts/alert_ideology_authority_amendment.dds")
    for j in (1, 2, 3):
        ibtn("i15_rr%d" % j, "Ступень %d" % j, "Tier %d" % j, EX0 + 156 + j * (_IW4 + EGAP), y, _IW4, B("ideology", B("reroll_tenets", "tier = %d" % j)),
             "Перебросить принципы идеологии державы A на ступени %d." % j, "Reroll the tenets of empire A's ideology at tier %d." % j, extra_allow="\n" + IDOK())
    elab("i15_hint", "§gПринципы открываются с ростом силы идеологии. Добавить один принцип игра не даёт — только перебросить или взять у B.§!",
         "§gTenets unlock as ideological strength grows. The game can't add a single tenet — only reroll them or take B's.§!", EX0, EY0 + (_r + 3) * 44 + 6, EXW, pot=EDP(15), h=26)
    # 12.0: картинки событий игры внизу вкладки (иначе половина окна пустая): слева — совет идеологов, справа — по типу державы A
    TRG.append(B("dtp_is_hive", "is_hive_empire = yes")); TRG.append(B("dtp_is_mach", "is_machine_empire = yes"))
    _PY = EY0 + (_r + 3) * 44 + 40; _PW = (EXW - EGAP) // 2; _PH = min(_PW // 3, EH - 110 - _PY)
    eb("i15_pic1", "", "", EX0, _PY, _PW, _PH, pot=EDP(15), sprite=gspr("gfx/event_pictures/ideological_council.dds"), transp=True, label=True)
    for _n, (_tex, _cond) in enumerate((("hive_ideology", "dtp_tcx = { T = dtp_is_hive }"), ("machine_ideology", "dtp_tcx = { T = dtp_is_mach }"),
                                        ("spiritualist_ideology", "NOR = { dtp_tcx = { T = dtp_is_hive } dtp_tcx = { T = dtp_is_mach } }"))):
        eb("i15_pic2_%d" % _n, "", "", EX0 + _PW + EGAP, _PY, _PW, _PH, pot=EDP(15, extra=_cond), sprite=gspr("gfx/event_pictures/%s.dds" % _tex), transp=True, label=True)
    print("редактор: идеология — типов %d" % len(_ITYPES))

# ================================================================ 16. СЕНАТ (12.1): все резолюции Галактического сообщества
# Эффекты — документация игры 4.6: pass_resolution_no_cooldown / pass_targeted_resolution (принять сразу), propose_resolution
# (поставить в очередь голосования), cancel_resolution (снять действующую). Область эффектов — держава (страна-инициатор) = A;
# у резолюций с целью (санкции, осуждение, постоянное место) цель — получатель B. Режим — переменная dtp_resmode у игрока:
# не задана/1 — принять сразу, 2 — на голосование, 3 — отменить.
if SENATE:
    _RES = _ed.resolutions(VC, _SPRT)
    _RESB = _ed.top(os.path.join(VC, "resolutions/*.txt"))
    _RL = {}
    if os.environ.get("DTP_VLOC"):
        for _f in glob.glob(os.path.join(os.environ["DTP_VLOC"], "russian", "**", "*.yml"), recursive=True):
            for _m in re.finditer(r'^\s+(resolution_[\w.\-]+):\d*\s+"(.*)"[ \t]*(?:#.*)?$', open(_f, encoding="utf-8-sig", errors="replace").read(), re.M):
                _RL[_m.group(1)] = _m.group(2)
    RSUB = [(1, "Торговля", "Commerce"), (2, "Политика", "Politics"), (3, "Наука", "Science & ecology"),
            (4, "Оборона", "Defense"), (5, "Хранитель", "Custodian"), (6, "Империя", "Imperium")]
    subtabs(16, RSUB)
    RM = lambda v: B("from", chk("dtp_resmode", v)) if v > 1 else B("from", "NOT = { %s }" % chk("dtp_resmode", 2, ">="))
    _RMODES = [(1, "Принять сразу", "Pass now", "GFX_dtp_btn_go",
                "Нажатие на резолюцию — §Gпринять её сразу§! от имени державы A (без голосования и без ожидания категории).",
                "Clicking a resolution §Gpasses it at once§! on behalf of empire A (no vote, no category cooldown)."),
               (2, "На голосование", "Propose", "GFX_dtp_btn",
                "Нажатие на резолюцию — §Yпредложить её§! от имени державы A: она встаёт в очередь, сообщество голосует как обычно.",
                "Clicking a resolution §Yproposes it§! on behalf of empire A: it joins the queue and the community votes as usual."),
               (3, "Отменить", "Cancel", "GFX_dtp_btn_danger",
                "Нажатие на резолюцию — §Rснять её§!: действующая перестаёт действовать, предложенная или голосуемая — убирается.",
                "Clicking a resolution §Rcancels it§!: an active one stops working, a proposed or voted one is removed.")]
    _MX = EX0 + EXW - 3 * 150 - 2 * EGAP
    elab("rs_mode", "§gНажатие:§!", "§gClick:§!", _MX - 96, EH - 92, 92, pot=EDP(16), h=24)
    for _j, (_v, _ru, _en, _sp, _tr, _te) in enumerate(_RMODES):
        _x = _MX + _j * (150 + EGAP)
        eb("rs_m%d_on" % _v, _ru, _en, _x, EH - 96, 150, 32, pot=EDP(16) + "\n" + RM(_v), sprite="GFX_dtp_btn_on", tt=(_tr, _te))
        eb("rs_m%d" % _v, _ru, _en, _x, EH - 96, 150, 32, pot=EDP(16) + "\nNOT = { %s }" % RM(_v), sprite=_sp,
           effect=B("from", setv("dtp_resmode", _v)), tt=(_tr + "\n\n§gНажмите, чтобы выбрать этот режим.§!", _te + "\n\n§gClick to pick this mode.§!"))
    GCM_E = need("dtp_need_gc", "Галактическое сообщество ещё не создано", "is_galactic_community_formed = yes")
    elab("rs_nogc", "§RСообщество ещё не создано§!", "§RNo Galactic Community yet§!", EX0 + 200, 72, 340,
         pot=EDP(16, extra="NOT = { is_galactic_community_formed = yes }"), h=22)
    # 12.1.3: «На голосование» — предлагать может только член сообщества (иначе игра молча ничего не делает, а итог был бы «ГОТОВО»)
    TRG.append(B("dtp_ok_rs_member", "is_galactic_community_member = yes"))
    _RPROP = need("dtp_need_rs_member", "Режим «На голосование»: держава A должна состоять в Галактическом сообществе (вкладка «Сенат» в панели: «A — в сообщество»)",
                  "OR = { %s dtp_tcx = { T = dtp_ok_rs_member } }" % B("from", "NOT = { %s }" % chk("dtp_resmode", 2)))
    _RBR = {"resolution_galactic_focus_war_in_heaven_support_side_1": ("Приоритет: осудить 2-ю Пробуждённую империю", "Focus: denounce the 2nd Awakened Empire"),
            "resolution_galactic_focus_war_in_heaven_support_side_2": ("Приоритет: осудить 1-ю Пробуждённую империю", "Focus: denounce the 1st Awakened Empire")}
    def _rclean(s): return re.sub(r"\[[^\]]*\]", "…", s)
    def mk(i, it, x, y, w, pot):
        k = it["key"]
        has = "is_active_resolution = %s" % k
        ok = okx("rs_" + k, "\n".join(it["req"]))
        nm = "$%s$" % k if _RL.get(k, "").strip() else k
        nm_en = nm
        # 12.1.2: «Аннулировать резолюцию …» не влезает в карточку — коротко: «Отмена: <резолюция>» (полное — в подсказке)
        _rp = re.findall(r"\$(resolution_\w+)\$", _RL.get(k, ""))
        if "repeal" in k and len(_rp) == 1:
            nm, nm_en = "§RОтмена:§! $%s$" % _rp[0], "§RRepeal:§! $%s$" % _rp[0]
        dsc = _RL.get(k + "_desc", "")
        desc = ("\n$%s_desc$" % k) if dsc.strip() and "[" not in dsc else ""          # описания с [..] (имя сообщества) вне окна игры не раскрываются
        tgt = it["target"]
        T_ = "event_target:dtp_t"
        if tgt:
            p_now = "pass_targeted_resolution = { resolution = %s target = event_target:dtp_r }" % k
            p_prop = "propose_resolution = { resolution = %s target = event_target:dtp_r }" % k
        else:
            p_now = "pass_resolution_no_cooldown = %s" % k
            p_prop = "propose_resolution = { resolution = %s }" % k
        # режим проверяется в области игрока (from) снаружи; действие — в области державы A
        body = "\n".join([B("if", B("limit", B("from", chk("dtp_resmode", 3))), B(T_, "cancel_resolution = %s" % k), 'log = "DTP SENATE: cancel %s"' % k),
                           B("else_if", B("limit", B("from", chk("dtp_resmode", 2))), B(T_, p_prop), 'log = "DTP SENATE: propose %s"' % k),
                           B("else", B(T_, p_now), 'log = "DTP SENATE: pass %s"' % k)])
        need_ = GCM_E + "\n" + N_TC() + ("\n" + N_RCP() if tgt else "") + "\n" + _RPROP
        tg = ("\n§Hрезолюция с целью: цель — получатель B§!", "\n§Htargeted resolution: the target is recipient B§!") if tgt else ("", "")
        full = "$%s$" % k if _RL.get(k, "").strip() else k
        full_en = full
        # 12.1.4: в названии игры есть [FirstAwakened.GetName] — вне окна сообщества такой цели нет (error.log: Unknown promotion)
        if k in _RBR:
            nm, nm_en = _RBR[k]; full, full_en = nm, nm_en
        # 12.1.6: что даёт резолюция — её бонусы членам сообщества (статичные модификаторы игры раскрыты) и действия при принятии
        rb = _RESB.get(k, [[]])[0]
        fm = FX_JOIN(("§gПока действует:§!", "§gWhile in force:§!", "§g生效期间：§!"),
                     FX_MODS(FXG.groups(rb, keys=("modifier", "triggered_modifier"), static_refs=True),
                             scaled_note=("§g(часть бонусов игра меняет при особых условиях)§!", "§g(the game changes some bonuses under special conditions)§!", "§g（部分加成会在特殊条件下由游戏调整）§!")))
        fe = FX_JOIN(("§gПри принятии:§!", "§gWhen passed:§!", "§g通过时：§!"), FX_EFF(FXG.effects(_ed.get(rb, "effect"))))
        card("rs_" + k, nm, nm_en, x, y, w, pot, it["icon"], has, ok, act("gm", body, 62), "gm",
             "§Y%s§!%s%s%s%s\n\n§gНажмите — действие из режима внизу: принять сразу / на голосование / отменить. Инициатор — держава A.§!" % (full, tg[0], desc, fm[0], fe[0]),
             "§Y%s§!%s%s%s%s\n\n§gClick — the action of the mode below: pass now / propose / cancel. The proposer is empire A.§!" % (full_en, tg[1], desc, fm[1], fe[1]),
             need=need_)
        # жёлтая рамка — сейчас голосуется
        eb("rs_" + k + "_v", "", "", x, y, w, ECH, pot=pot + "\nis_voting_on_resolution = %s" % k, sprite="GFX_dtp_sy", transp=True, label=True); GUI[-1]["passthru"] = True
    for _c in range(1, 7):
        grid_items(16, _c, [it for it in _RES if it["grp"] == _c], mk, cols=2, w=(EXW - EGAP) // 2)
    print("редактор: резолюций %d (%s)" % (len(_RES), ", ".join("%d: %d" % (c, sum(1 for it in _RES if it["grp"] == c)) for c in range(1, 7))))

# ================================================================ 17. РЕЛИКВИИ (12.1.6)
# Карточка — переключатель: есть у A — забрать (remove_relic), нет — выдать (add_relic). Зелёная рамка — реликвия у A.
# Реликвии «Великого архива» — только с дополнением Grand Archive у хоста (иначе их нет в игре; host_has_dlc — одинаково у всех в сетевой игре).
if RELICS:
    _REL = _ed.relics(VC, _SPRT)
    _RELB = _ed.top(os.path.join(VC, "relics/*.txt"))
    RLSUB = [(1, "Реликвии", "Relics"), (2, "Реликвии архива", "Archive relics")]
    # 12.1.6: экспонаты Великого архива (common/specimens) — подразделы по типу витрины
    _SPC = _ed.specimens(VC, _SPRT) if os.path.isdir(os.path.join(VC, "specimens")) else []
    _SPB = _ed.top(os.path.join(VC, "specimens/*.txt")) if _SPC else {}
    SPTYPES = [(3, "aesthetic_wonder", "Эстет. чудеса", "Aesthetic wonders", "Эстетические чудеса"),
               (4, "historical_item", "Исторические", "Historical items", "Исторические предметы"),
               (5, "xeno_geology", "Ксеногеология", "Xeno-geology", "Ксеногеология")]
    SPTYPES = [t for t in SPTYPES if any(it["type"] == t[1] for it in _SPC)]
    RLSUB += [(c, ru, en) for c, _t, ru, en, _f in SPTYPES]
    subtabs(17, RLSUB)
    # рамка «есть у A» — у каждого игрока своя держава A (dtp_tcx-подобное условие с параметром K)
    # (dtp_tcx = { T = … } генератор заменяет одной проверкой общей цели редактора dtp_ev — без перебора 16 игроков, см. gen3 «11.5 (а)»)
    _GA = need("dtp_need_grand_archive", "Нужно дополнение Grand Archive (у хоста игры)", 'host_has_dlc = "Grand Archive"')
    def _rmk(i, it, x, y, w, pot):
        k = it["key"]
        TRG.append(B("dtp_has_rl_%s" % k, "has_relic = %s" % k))
        body = B("event_target:dtp_t", B("if", B("limit", "has_relic = %s" % k), "remove_relic = %s" % k, 'log = "DTP RELIC: remove %s"' % k),
                 B("else", "add_relic = %s" % k, 'log = "DTP RELIC: add %s"' % k))
        # 12.1.6: пассивно (бонусы по условиям, доход) + «Задействовать»: цена, срок и что делает (из файла реликвии)
        rb = _RELB.get(k, [[]])[0]
        res = FXG.resources(rb)
        p_ = FX_JOIN(("§gПассивно (пока реликвия у державы):§!", "§gPassive (while the empire has the relic):§!", "§g被动（持有遗珍时）：§!"),
                     FX_MODS(FXG.groups(rb, keys=("triggered_country_modifier", "country_modifier", "modifier"))) + FX_RES(res, ("produces",)))
        a_ = FX_JOIN(("§gЗадействовать (окно реликвий игры):§!", "§gActivate (in the game's relics window):§!", "§g激活（游戏的遗珍窗口）：§!"),
                     FX_RES(res, ("cost",)) + FX_EFF(FXG.effects(_ed.get(rb, "active_effect"))))
        card("rl_" + k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_tcx = { T = dtp_has_rl_%s }" % k, None, act("state", body, 103), "state",
             "§Y$%s$§!\n$%s_desc$%s%s\n\n§gНажмите — выдать реликвию державе A; если она уже у A — забрать.§!" % (k, k, ("\n" + p_[0]) if p_[0] else "", ("\n" + a_[0]) if a_[0] else ""),
             "§Y$%s$§!\n$%s_desc$%s%s\n\n§gClick to give the relic to empire A; if A already has it — take it away.§!" % (k, k, ("\n" + p_[1]) if p_[1] else "", ("\n" + a_[1]) if a_[1] else ""),
             need=N_TC() + ("\n" + _GA if it["grp"] == 2 else ""))
    for _c in (1, 2):
        grid_items(17, _c, [it for it in _REL if it["grp"] == _c], _rmk)
    # нижний ряд: все реликвии раздела выдать / забрать, сбросить перезарядку
    _RW = 200
    _RX = EX0 + EXW - 3 * _RW - 2 * EGAP            # справа: слева внизу — кнопки страниц (основных реликвий больше, чем влезает на страницу)
    for _j, (_c, _nm, _ru, _en, _sp, _fx, _tr, _te) in enumerate([
            (0, "rl_all", "Выдать все в разделе", "Give all in section", "GFX_dtp_btn_go", "add_relic",
             "Выдать державе A §Gвсе реликвии открытого раздела§!, которых у неё ещё нет.", "Give empire A §Gall relics of the open section§! it doesn't have yet."),
            (0, "rl_none", "Забрать все в разделе", "Take all in section", "GFX_dtp_btn_danger", "remove_relic",
             "§RЗабрать у державы A все реликвии открытого раздела§!.", "§RTake all relics of the open section away from empire A§!.")]):
        for _cat in (1, 2):
            _ks = [it["key"] for it in _REL if it["grp"] == _cat]
            _lim = "NOT = { has_relic = %s }" if _fx == "add_relic" else "has_relic = %s"
            _body = B("event_target:dtp_t", *[B("if", B("limit", _lim % k_), "%s = %s" % (_fx, k_)) for k_ in _ks], 'log = "DTP RELIC: %s section %d"' % (_nm, _cat))
            eb("%s_%d" % (_nm, _cat), _ru, _en, _RX + _j * (_RW + EGAP), EH - 96, _RW, 32, pot=EDP(17, _cat), sprite=_sp,
               allow=need_perm("state") + "\n" + N_TC() + ("\n" + _GA if _cat == 2 else ""), effect=act("state", _body, 103), tt=(_tr, _te))
    eb("rl_cd", "Сбросить перезарядку", "Reset cooldown", _RX + 2 * (_RW + EGAP), EH - 96, _RW, 32, pot=EDP(17, extra=B("from", B("OR", chk("dtp_edcat", 1), chk("dtp_edcat", 2)))),
       allow=need_perm("state") + "\n" + N_TC(),
       effect=act("state", B("event_target:dtp_t", B("if", B("limit", "has_modifier = relic_activation_cooldown"), "remove_modifier = relic_activation_cooldown"),
                              'log = "DTP RELIC: cooldown reset"'), 103),
       tt=("Сбросить перезарядку реликвий державы A: реликвию можно сразу снова «Задействовать» в окне реликвий игры.",
           "Reset empire A's relic cooldown: a relic can be activated again at once in the game's relics window."))
    print("редактор: реликвий %d (основные %d, Великий архив %d)" % (len(_REL), sum(1 for it in _REL if it["grp"] == 1), sum(1 for it in _REL if it["grp"] == 2)))
    # ---- экспонаты: есть у A — уничтожить (remove_specimen), нет — выдать (give_specimen), если на витрине этого типа есть место
    _RARN = {"common": ("§Wобычный§!", "§Wcommon§!"), "rare": ("§Bредкий§!", "§Brare§!"), "epic": ("§Mэпический§!", "§Mepic§!"), "exceptional": ("§Hисключительный§!", "§Hexceptional§!")}
    _SPL = {}
    if os.environ.get("DTP_VLOC"):
        for _f in glob.glob(os.path.join(os.environ["DTP_VLOC"], "russian", "**", "*.yml"), recursive=True):
            for _m in re.finditer(r'^\s+(\w+_desc_details):\d*\s+"(.*)"[ \t]*(?:#.*)?$', open(_f, encoding="utf-8-sig", errors="replace").read(), re.M):
                _SPL[_m.group(1)] = _m.group(2)
    _NSLOT = need("dtp_need_spec_slot", "Нет свободного места на витрине этого типа — нажмите «+1 витрина» внизу", "dtp_tcx = { T = dtp_ok_spg_$K$ }")
    def _smk(i, it, x, y, w, pot):
        k = it["key"]
        TRG.append(B("dtp_has_sp_%s" % k, "has_specimen = %s" % k))
        TRG.append(B("dtp_ok_spg_%s" % k, B("OR", "has_specimen = %s" % k, "can_give_specimen = %s" % k)))
        body = B("event_target:dtp_t", B("if", B("limit", "has_specimen = %s" % k), "remove_specimen = %s" % k, 'log = "DTP SPECIMEN: remove %s"' % k),
                 B("else_if", B("limit", "can_give_specimen = %s" % k), "give_specimen = { key = %s origin = origin_default }" % k, 'log = "DTP SPECIMEN: give %s"' % k))
        rr, re_ = _RARN.get(it["rarity"], ("", ""))
        dsc = ("\n$%s_desc_details$" % k) if _SPL.get(k + "_desc_details", "").strip() and "[" not in _SPL[k + "_desc_details"] else ""
        g_ = FX_JOIN(("§gБонусы державе:§!", "§gBonuses to the empire:§!", "§g给帝国的加成：§!"),
                     FX_MODS(FXG.groups(_SPB.get(k, [[]])[0], keys=("triggered_country_modifier", "country_modifier", "modifier")),
                             scaled_note=("§g(сила растёт с улучшением витрины этого типа)§!", "§g(grows as this exhibit type is upgraded)§!", "§g（随此类展柜升级而增强）§!")))
        mods, mods_en = g_[0].lstrip("\n"), g_[1].lstrip("\n")
        card("sp_" + k, "$%s$" % k, "$%s$" % k, x, y, w, pot, it["icon"], "dtp_tcx = { T = dtp_has_sp_%s }" % k, None, act("state", body, 103), "state",
             "§Y$%s$§! · %s%s%s\n\n§gНажмите — выдать экспонат державе A (нужно место на витрине); если он уже у A — §Rуничтожить§!§g.§!" % (k, rr, dsc, ("\n" + mods) if mods else ""),
             "§Y$%s$§! · %s%s%s\n\n§gClick to give the specimen to empire A (needs exhibit space); if A already has it — §Rdestroy§!§g it.§!" % (k, re_, dsc, ("\n" + mods_en) if mods_en else ""),
             need=N_TC() + "\n" + _GA + "\n" + _NSLOT.replace("$K$", k))
    for _c, _t, _ru, _en, _full in SPTYPES:
        _its = [it for it in _SPC if it["type"] == _t]
        grid_items(17, _c, _its, _smk)
        _al = need_perm("state") + "\n" + N_TC() + "\n" + _GA
        _gb = B("event_target:dtp_t", *[B("if", B("limit", "NOT = { has_specimen = %s }" % it["key"], "can_give_specimen = %s" % it["key"]),
                                          "give_specimen = { key = %s origin = origin_default }" % it["key"]) for it in _its], 'log = "DTP SPECIMEN: give all %s"' % _t)
        _rb = B("event_target:dtp_t", *[B("if", B("limit", "has_specimen = %s" % it["key"]), "remove_specimen = %s" % it["key"]) for it in _its], 'log = "DTP SPECIMEN: remove all %s"' % _t)
        eb("sp_all_%d" % _c, "Выдать, сколько влезет", "Give as many as fit", _RX, EH - 96, _RW, 32, pot=EDP(17, _c), sprite="GFX_dtp_btn_go", allow=_al,
           effect=act("state", _gb, 103), tt=("Выдать державе A экспонаты раздела «%s», которых у неё нет, — пока есть место на витринах этого типа (по порядку списка)." % _full,
                                             "Give empire A the '%s' specimens it doesn't have — while there is exhibit space of this type (in list order)." % _en))
        eb("sp_none_%d" % _c, "Уничтожить все", "Destroy all", _RX + _RW + EGAP, EH - 96, _RW, 32, pot=EDP(17, _c), sprite="GFX_dtp_btn_danger", allow=_al,
           effect=act("state", _rb, 103), tt=("§RУничтожить все экспонаты раздела «%s» у державы A§! — освобождает витрины этого типа." % _full,
                                             "§RDestroy all of empire A's '%s' specimens§! — frees exhibit space of this type." % _en))
        eb("sp_slot_%d" % _c, "+1 витрина", "+1 exhibit", _RX + 2 * (_RW + EGAP), EH - 96, _RW, 32, pot=EDP(17, _c), allow=_al,
           effect=act("state", B("event_target:dtp_t", "unlock_exhibit = %s" % _t, 'log = "DTP SPECIMEN: unlock exhibit %s"' % _t), 103),
           tt=("Открыть державе A ещё одно место на витрине «%s» в Великом архиве." % _full, "Unlock one more '%s' exhibit slot for empire A in the Grand Archive." % _en))
    print("редактор: экспонатов %d (%s)" % (len(_SPC), ", ".join("%s %d" % (t, sum(1 for it in _SPC if it["type"] == t)) for _c, t, _r, _e, _f in SPTYPES)))

# ================================================================ 14. ФЛОТ И АРМИИ (11.8): конструктор флота по проектам державы, правка флота F, армии
# Проекты кораблей перебираются скриптом (every_owned_design), но имя проекта игра в текст не отдаёт (проба 06.11: «Unknown property GetName»),
# поэтому проекты — по номерам. Номера — порядок, в котором игра хранит проекты; списки A и B заполняются при выборе типа.
FSUB = [(1, "Военные", "Military"), (2, "Биокорабли", "Bioships"), (3, "Прочие", "Other"), (4, "Флот F", "Fleet F"), (5, "Армии", "Armies")]
subtabs(14, FSUB)
FP13 = EDP(14, extra=B("from", B("OR", *[chk("dtp_edcat", c_) for c_ in (1, 2, 3)])))       # подразделы с кораблями (1–3)
def FPC(c): return EDP(14, c)
_FW = (EXW - 3 * EGAP) // 4
def _fsel(i, k):
    """Выбор типа: номер типа, сброс номера проекта, списки проектов A (dtp_fa_N) и B (dtp_fb_N) этого типа (dtp_ffill_*)."""
    body = B("if", B("limit", "exists = event_target:dtp_t"), act("fleet", B("event_target:dtp_t", "dtp_ffill_a = yes"), 102)) + "\n" + B("else", "dtp_fclr_a = yes")
    # получатель B может быть не выбран — его список заполняется вне проверки целей действия
    return "\n".join([B("from", setv("dtp_fz", i), setv("dtp_fn", 0)), body,
                      B("if", B("limit", "exists = event_target:dtp_r"), B("event_target:dtp_r", "dtp_ffill_b = yes")),
                      B("else", "dtp_fclr_b = yes")])
# 11.8.1: у державы A есть хоть один проект этого размера (= тип изучен и доступен ей)
# 11.9.6: как у остальных проверок редактора — по общей цели открытого редактора dtp_ev (а не перебором 16 игроков)
TRG.append(B("dtp_fhas", "exists = event_target:dtp_ev", B("event_target:dtp_ev", B("any_owned_design", "is_ship_size = $Z$"))))
_FT_X = ("\n\n§R●§! — у державы A нет ни одного проекта этого типа (не изучен или ей недоступен). Создать такие корабли можно только в §Yпринудительном режиме§!: "
         "по проекту другой державы, а если тип не изучен ни у кого — по готовому проекту DTP%s.",
         "\n\n§R●§! — empire A has no design of this type (not researched or unavailable to it). Such ships can be created only in §Yforce mode§!: "
         "from another empire's design, or, if nobody has researched the type, from a DTP prebuilt design%s.")
for i, (c, k) in enumerate(FTYPES):
    j = [k_ for c_, k_ in FTYPES if c_ == c].index(k)
    x, y = EX0 + (j % 4) * (_FW + EGAP), EY0 + (j // 4) * 40
    eff = _fsel(i, k)
    pre_ru, pre_en = ("", "") if k in FPRE else (" (для этого типа готового проекта нет)", " (there is no prebuilt design for this type)")
    xr, xe = _FT_X[0] % pre_ru, _FT_X[1] % pre_en
    # 11.9.1: значок типа корабля (тот же, что в окнах флота игры: icon из ship_sizes)
    _ic = _SZ[k][0] and _edf.get(_SZ[k][0], "icon")
    _pad = "              " if _ic else ""      # как у карточек: в русском шрифте пробел узкий
    eb("ft_%s_on" % k, _pad + "$%s$" % k, _pad + "$%s$" % k, x, y, _FW, 34, pot=FPC(c) + "\n" + B("from", chk("dtp_fz", i)), effect=eff, sprite="GFX_dtp_btn_on", left=bool(_ic),
       tt=("Выбран этот тип. Нажмите ещё раз, чтобы перечитать проекты державы A и получателя B." + xr, "This type is selected. Click again to re-read the designs of empire A and recipient B." + xe))
    eb("ft_%s" % k, _pad + "$%s$" % k, _pad + "$%s$" % k, x, y, _FW, 34, pot=FPC(c) + "\n" + B("from", "NOT = { %s }" % chk("dtp_fz", i)), effect=eff, left=bool(_ic),
       tt=("Выбрать этот тип корабля: ниже появятся проекты державы A и получателя B этого типа." + xr, "Pick this ship type: the designs of empire A and recipient B of this type appear below." + xe))
    if _ic:
        eb("ft_%s_ic" % k, "", "", x + 5, y + 3, 28, 28, pot=FPC(c), sprite="GFX_" + _ic.strip('"'), transp=True, label=True); GUI[-1]["passthru"] = True
    eb("ft_%s_x" % k, "", "", x + _FW - 20, y + 3, 17, 17, pot=FPC(c) + "\ndtp_has_tc = yes\nNOT = { dtp_fhas = { Z = %s } }" % k, sprite="GFX_dtp_sr", transp=True, label=True)
    GUI[-1]["passthru"] = True
_FY = EY0 + 4 * 40 + 6
def frow(i, ru, en, pot=None):
    elab("fr_%d" % i, "§Y%s§!" % ru, "§Y%s§!" % en, EX0, _FY + i * 42 + 6, 150, pot=pot or FP13, h=26)
    return _FY + i * 42
def fradio(nm, var, val, ru, en, x, y, w, pot, tr, te):
    eb(nm + "_on", ru, en, x, y, w, 36, pot=pot + "\n" + B("from", chk(var, val)), sprite="GFX_dtp_btn_on", tt=(tr, te))
    eb(nm, ru, en, x, y, w, 36, pot=pot + "\n" + B("from", "NOT = { %s }" % chk(var, val)), effect=B("from", setv(var, val)), tt=(tr, te))
# 1) проекты A по номерам
y = frow(0, "Проект A", "Design of A")
fradio("fp_any", "dtp_fn", 0, "Любой", "Any", EX0 + 156, y, 96, FP13,
       "Любой проект державы A этого типа.", "Any design of empire A of this type.")
for n in range(1, FSLOTS + 1):
    x = EX0 + 258 + (n - 1) * 52
    pe = "exists = event_target:dtp_fa_%d" % n
    fradio("fp_%d" % n, "dtp_fn", n, "№%d" % n, "#%d" % n, x, y, 48, FP13 + "\n" + pe,
           "Проект №%d державы A этого типа (порядок, в котором игра хранит проекты; название видно в окне созданного флота)." % n,
           "Design #%d of empire A of this type (the order the game stores designs in; the name shows in the created fleet's window)." % n)
elab("fp_none", "§gУ державы A нет проектов этого типа — выберите тип ещё раз после смены A§!", "§gEmpire A has no designs of this type — click the type again after changing A§!",
     EX0 + 258, y + 6, EXW - 258, pot=FP13 + "\nNOT = { exists = event_target:dtp_fa_1 }", h=26)
# 2) проекты B → скопировать державе A
y = frow(1, "Проект B → A", "B's design → A")
for n in range(1, FSLOTS + 1):
    x = EX0 + 156 + (n - 1) * 52
    copy = B("event_target:dtp_t", "add_ship_design = event_target:dtp_fb_%d" % n) + "\n" + \
        "\n".join(B("if" if m == 1 else "else_if", B("limit", "NOT = { exists = event_target:dtp_fa_%d }" % m), B("event_target:dtp_fb_%d" % n, "save_global_event_target_as = dtp_fa_%d" % m))
                  for m in range(1, FSLOTS + 1))
    eb("fb_%d" % n, "№%d" % n, "#%d" % n, x, y, 48, 36, pot=FP13 + "\nexists = event_target:dtp_fb_%d" % n, allow=need_perm("fleet") + "\n" + N_TC(),
       effect=act("fleet", copy, 99),
       tt=("Скопировать проект №%d получателя B этого типа в проекты державы A. Держава A сможет строить по нему сама; в списке A он появится последним." % n,
           "Copy recipient B's design #%d of this type into empire A's designs. Empire A can then build it; it appears last in A's list." % n))
elab("fb_none", "§gУ получателя B нет проектов этого типа (или B не выбран)§!", "§gRecipient B has no designs of this type (or B is not selected)§!",
     EX0 + 156, y + 6, EXW - 156, pot=FP13 + "\nNOT = { exists = event_target:dtp_fb_1 }", h=26)
# 3) количество (общее с окном флота игры: «+ N кораблей»)
FCAP = B("if", B("limit", chk("dtp_shn", 100, ">")), setv("dtp_shn", 100)) + "\n" + B("if", B("limit", chk("dtp_shn", 1, "<")), setv("dtp_shn", 1))
def fcount(pref, y, pot):
    x = EX0 + 156
    for k_, d in (("m10", -10), ("m1", -1)):
        eb("%s_%s" % (pref, k_), str(d), str(d), x, y, 60, 36, pot=pot, effect=B("from", "change_variable = { which = dtp_shn value = %d }" % d, FCAP)); x += 66
    elab("%s_n" % pref, "  §Y[From.dtp_shn]§!  шт.", "  §Y[From.dtp_shn]§!  pcs", x, y, 110, pot=pot, h=36, font="malgun_goth_24"); x += 116
    for k_, d in (("p1", 1), ("p10", 10)):
        eb("%s_%s" % (pref, k_), "+%d" % d, "+%d" % d, x, y, 60, 36, pot=pot, effect=B("from", "change_variable = { which = dtp_shn value = %d }" % d, FCAP)); x += 66
y = frow(2, "Количество", "Count")
fcount("fc", y, FP13)
# 4) место
y = frow(3, "Место", "Location")
for v, ru, en, w in ((0, "Столица A", "A's capital", 150), (1, "Планета P", "Planet P", 150), (2, "Система флота F", "Fleet F's system", 190), (3, "Столица B", "B's capital", 150)):
    fradio("fl_%d" % v, "dtp_shl", v, ru, en, EX0 + 156 + [0, 156, 312, 508][v], y, w, FP13,
           "Где появится новый флот: %s." % {0: "у столицы державы A", 1: "у выбранной планеты P", 2: "в системе выбранного флота F", 3: "у столицы получателя B"}[v],
           "Where the new fleet appears: %s." % {0: "at empire A's capital", 1: "at the selected planet P", 2: "in the selected fleet F's system", 3: "at recipient B's capital"}[v])
# 5) адмирал
y = frow(4, "Адмирал", "Admiral")
for v, ru, en, w in ((0, "Без адмирала", "None", 150), (1, "Выбранный лидер", "Selected leader", 170), (2, "Новый, ур. 1", "New, lvl 1", 130), (3, "Новый, ур. 5", "New, lvl 5", 130), (4, "Новый, ур. 10", "New, lvl 10", 140)):
    fradio("fa_%d" % v, "dtp_sha", v, ru, en, EX0 + 156 + [0, 156, 332, 468, 604][v], y, w, FP13,
           {0: "Флот без адмирала.", 1: "Адмиралом станет лидер, выбранный во вкладке «Лидеры» (если он из державы A).", 2: "Создать нового командира 1 уровня.", 3: "Создать нового командира 5 уровня.", 4: "Создать нового командира 10 уровня."}[v],
           {0: "No admiral.", 1: "The leader selected in the Leaders tab becomes the admiral (if they belong to empire A).", 2: "Create a new level 1 commander.", 3: "Create a new level 5 commander.", 4: "Create a new level 10 commander."}[v])
# место и адмирал: служебные цели — до и после основного действия (в действии проверяется только держава A)
FLOC = "\n".join(B("if" if v == 0 else "else_if", B("limit", B("from", chk("dtp_shl", v))), e) for v, e in (
    (0, B("event_target:dtp_t", B("capital_scope", "save_event_target_as = dtp_floc"))),
    (1, B("if", B("limit", "exists = event_target:dtp_p"), B("event_target:dtp_p", "save_event_target_as = dtp_floc"))),
    (2, B("if", B("limit", "exists = event_target:dtp_f"), B("event_target:dtp_f", B("solar_system", B("star", "save_event_target_as = dtp_floc"))))),
    (3, B("if", B("limit", "exists = event_target:dtp_r"), B("event_target:dtp_r", B("capital_scope", "save_event_target_as = dtp_floc"))))))
FADM = B("if", B("limit", "exists = event_target:dtp_fnew"),
         B("if", B("limit", B("from", chk("dtp_sha", 1)), "exists = event_target:dtp_lv", B("event_target:dtp_lv", "exists = owner", B("owner", "is_same_value = event_target:dtp_t"))),
           B("event_target:dtp_fnew", "assign_leader = event_target:dtp_lv")),
         *[B("if", B("limit", B("from", chk("dtp_sha", j))), B("event_target:dtp_t", B("owner_species", "save_event_target_as = dtp_fsp"),
                                                                 B("create_leader", "class = commander", "species = event_target:dtp_fsp", "name = random", "skill = %d" % lv)),
             B("event_target:dtp_fnew", "assign_leader = last_created_leader")) for j, lv in ((2, 1), (3, 5), (4, 10))])
def FBUILD(ships, need=""):
    """need — доп. условие (11.8.2: без образца корабля пустой флот не создаём)."""
    return B("if", B("limit", "exists = event_target:dtp_floc", need),
             B("event_target:dtp_t", setv("dtp_shc", "from.dtp_shn"),
               B("create_fleet", "name = random", B("effect", "set_owner = event_target:dtp_t", ships,
                                                    "set_location = { target = event_target:dtp_floc distance = 15 angle = random }", "save_event_target_as = dtp_fnew"))))
FWHILE = B("if", B("limit", "exists = event_target:dtp_fproto"),
           B("while", B("limit", B("event_target:dtp_t", chk("dtp_shc", 0, ">"))), B("create_ship", "name = random", "design = event_target:dtp_fproto", "graphical_culture = owner"),
             B("event_target:dtp_t", "change_variable = { which = dtp_shc value = -1 }")))
# 11.8.1: принудительный режим и у A нет проекта: образец — проект любой другой державы этого типа, иначе готовый проект DTP
FFORCE = B("if", B("limit", "NOT = { exists = event_target:dtp_fproto }", FORCE_FROM, "exists = event_target:dtp_t"),
           *[B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_fz", i))),
               B("if", B("limit", B("any_country", B("any_owned_design", "is_ship_size = %s" % k))),
                 B("random_country", B("limit", B("any_owned_design", "is_ship_size = %s" % k)),
                   B("random_owned_design", B("limit", "is_ship_size = %s" % k), "save_event_target_as = dtp_fproto")),
                 *([B("else", B("event_target:dtp_t", "set_country_flag = dtp_fpre", setv("dtp_fpz", i)))] if k in FPRE else [])))
             for i, (c, k) in enumerate(FTYPES)])
def _cs(design, gs=None): return B("create_ship", "name = random", "design = %s" % design, "graphical_culture = owner", *(["growth_stage = %d" % gs] if gs else []))
FPREB = B("else_if", B("limit", B("event_target:dtp_t", "has_country_flag = dtp_fpre")),
          *[B("if" if n == 0 else "else_if", B("limit", B("event_target:dtp_t", chk("dtp_fpz", i))),
              B("while", B("limit", B("event_target:dtp_t", chk("dtp_shc", 0, ">"))), _cs('"%s"' % FPRE[k]["name"], FPRE[k]["stage"] if (FPRE[k]["stage"] or 1) > 1 else None),
                B("event_target:dtp_t", "change_variable = { which = dtp_shc value = -1 }")))
            for n, (i, k) in enumerate([(i, k) for i, (c, k) in enumerate(FTYPES) if k in FPRE])])
# 11.9.1: этап роста биокорабля. Проект Мучителя/Ткача/… описывает все этапы, create_ship без growth_stage даёт этап 1 —
# для типов «Взрослый»/«Старейшина» передаём номер этапа (держава A хранит его в dtp_fgs на время нажатия).
import re as _re
_GS = {i: int(_re.search(r"_stage_(\d+)$", k).group(1)) for i, (c, k) in enumerate(FTYPES) if _re.search(r"_stage_(\d+)$", k)}
FGS = B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", setv("dtp_fgs", 1),
        *[B("if", B("limit", B("from", B("OR", *[chk("dtp_fz", i) for i, s in _GS.items() if s == st]))), setv("dtp_fgs", st)) for st in (2, 3)
          if any(s == st for s in _GS.values())]))
def _cs(design, gs=None): return B("create_ship", "name = random", "design = %s" % design, "graphical_culture = owner", *(["growth_stage = %d" % gs] if gs else []))
FWHILE_G = B("if", B("limit", "exists = event_target:dtp_fproto"),
             B("while", B("limit", B("event_target:dtp_t", chk("dtp_shc", 0, ">"))),
               B("if", B("limit", B("event_target:dtp_t", chk("dtp_fgs", 2))), _cs("event_target:dtp_fproto", 2)),
               B("else_if", B("limit", B("event_target:dtp_t", chk("dtp_fgs", 3))), _cs("event_target:dtp_fproto", 3)),
               B("else", _cs("event_target:dtp_fproto")),
               B("event_target:dtp_t", "change_variable = { which = dtp_shc value = -1 }")))
FWHILE_P = FWHILE_G + "\n" + FPREB          # только для «Создать N» (копиям флота F запасной проект не нужен)
# 11.9.3: гражданские корабли (научный, строитель, колонизатор) игра держит только по одному во флоте — второй и дальше
# не добавлялись («cannot add ship to fleet»). Для них — каждый корабль в своём флоте.
_CIV = [i for i, (c, k) in enumerate(FTYPES) if _SZ[k][0] and _edf.get(_SZ[k][0], "is_civilian") == "yes"]
def _one_ship():
    pre = [B("if" if n == 0 else "else_if", B("limit", B("event_target:dtp_t", chk("dtp_fpz", i))), _cs('"%s"' % FPRE[k]["name"]))
           for n, (i, k) in enumerate([(i, FTYPES[i][1]) for i in _CIV if FTYPES[i][1] in FPRE])]
    return B("if", B("limit", "exists = event_target:dtp_fproto"), _cs("event_target:dtp_fproto")) + "\n" + B("else_if", B("limit", B("event_target:dtp_t", "has_country_flag = dtp_fpre")), *pre)
FBUILD_CIV = B("if", B("limit", "exists = event_target:dtp_floc", B("OR", "exists = event_target:dtp_fproto", B("event_target:dtp_t", "has_country_flag = dtp_fpre"))),
               B("event_target:dtp_t", setv("dtp_shc", "from.dtp_shn"),
                 B("while", B("limit", chk("dtp_shc", 0, ">")),
                   B("create_fleet", "name = random", B("effect", "set_owner = event_target:dtp_t", _one_ship(),
                                                        "set_location = { target = event_target:dtp_floc distance = 15 angle = random }", "save_event_target_as = dtp_fnew")),
                   "change_variable = { which = dtp_shc value = -1 }")))
_ISCIV = B("from", B("OR", *[chk("dtp_fz", i) for i in _CIV])) if _CIV else "always = no"
_CIVSZ = [FTYPES[i][1] for i in _CIV]
def _civ_design(tgt): return B(tgt, B("OR", *["is_ship_size = %s" % s for s in _CIVSZ])) if _CIVSZ else "always = no"
FPRE_CLR = B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", "remove_country_flag = dtp_fpre"))
FEACH = "\n".join(B("if", B("limit", "exists = event_target:dtp_fa_%d" % n), B("create_ship", "name = random", "design = event_target:dtp_fa_%d" % n, "graphical_culture = owner"))
                  for n in range(1, FSLOTS + 1))
# 11.9.3: гражданские — каждый в своём флоте
FEACH_CIV = B("if", B("limit", "exists = event_target:dtp_floc"), B("event_target:dtp_t", *[
    B("if", B("limit", "exists = event_target:dtp_fa_%d" % n),
      B("create_fleet", "name = random", B("effect", "set_owner = event_target:dtp_t", _cs("event_target:dtp_fa_%d" % n),
                                           "set_location = { target = event_target:dtp_floc distance = 15 angle = random }", "save_event_target_as = dtp_fnew")))
    for n in range(1, FSLOTS + 1)]))
# 6) создать
y = frow(5, "Создать", "Create")
loc("dtp_need_fdes", "§RУ державы A нет проекта этого типа§! — тип не изучен или ей недоступен (§R●§! на кнопке типа). Включите §Yпринудительный режим§!, чтобы создать "
    "корабли по проекту другой державы или по готовому проекту DTP. Если вы сменили державу A — нажмите кнопку типа ещё раз.")
tren(L["dtp_need_fdes"], "§REmpire A has no design of this type§! — not researched or unavailable to it (§R●§! on the type button). Turn on §Yforce mode§! to create "
     "the ships from another empire's design or a DTP prebuilt design. If you changed empire A, click the type button again.")
loc("dtp_need_fdes1", "§RУ державы A нет проектов этого типа§! — создавать не из чего (в принудительном режиме используйте «Создать N кораблей»).")
tren(L["dtp_need_fdes1"], "§REmpire A has no designs of this type§! — nothing to build from (in force mode use 'Create N ships').")
eb("fgo", "Создать §Y[From.dtp_shn]§! кораблей", "Create §Y[From.dtp_shn]§! ships", EX0 + 156, y, 260, 38, pot=FP13, sprite="GFX_dtp_btn_go",
   allow=need_perm("fleet") + "\n" + N_TC() + "\n" + "custom_tooltip = { fail_text = dtp_need_fdes %s }" % B("OR", FORCE_FROM, "exists = event_target:dtp_fa_1"),
   effect="\n".join([FLOC, FPROTO("event_target:dtp_t"), FFORCE, FGS, act("fleet", B("if", B("limit", B("OR", _ISCIV, B("AND", "exists = event_target:dtp_fproto", _civ_design("event_target:dtp_fproto")))), FBUILD_CIV) + "\n" + B("else", FBUILD(FWHILE_P, B("OR", "exists = event_target:dtp_fproto", B("event_target:dtp_t", "has_country_flag = dtp_fpre")))), 17), FPRE_CLR, FADM]),
   tt=("Новый флот державы A: выбранный тип, проект (№ или любой), количество, место и адмирал.\nЕсли у A нет проекта этого типа (§R●§!) — только в принудительном режиме: "
       "по проекту другой державы, а если тип не изучен ни у кого — по готовому проекту DTP (обычные детали из дерева технологий; в списке проектов державы его не будет).",
       "A new fleet of empire A: the selected type, design (# or any), count, location and admiral.\nIf A has no design of this type (§R●§!) — force mode only: "
       "from another empire's design, or if nobody has researched the type, from a DTP prebuilt design (regular tech-tree components; it does not appear in the empire's design list)."))
eb("feach", "По 1 кораблю каждого проекта", "1 ship of each design", EX0 + 422, y, 250, 38, pot=FP13,
   allow=need_perm("fleet") + "\n" + N_TC() + "\n" + "custom_tooltip = { fail_text = dtp_need_fdes1 exists = event_target:dtp_fa_1 }", effect="\n".join([FLOC, act("fleet", B("if", B("limit", "exists = event_target:dtp_fa_1", _civ_design("event_target:dtp_fa_1")), FEACH_CIV) + "\n" + B("else", FBUILD(FEACH)), 17), FADM]),
   tt=("Один флот: по одному кораблю каждого проекта державы A этого типа — в окне флота видно, какой номер какой проект.",
       "One fleet: one ship of each of empire A's designs of this type — the fleet window shows which number is which design."))
FCOPYF = B("if", B("limit", "exists = event_target:dtp_f"), B("event_target:dtp_f", B("random_owned_ship", "save_event_target_as = dtp_fproto")))
eb("fcopy", "§Y[From.dtp_shn]§! копий корабля флота F", "§Y[From.dtp_shn]§! copies of fleet F's ship", EX0 + 678, y, EXW - 678, 38, pot=FP13,
   allow=need_perm("fleet") + "\n" + N_TC() + "\n" + N_TF(), effect="\n".join([FLOC, FCOPYF, act("fleet", B("if", B("limit", "exists = event_target:dtp_fproto", _civ_design("event_target:dtp_fproto")), FBUILD_CIV)
                                                 + "\n" + B("else", FBUILD(FWHILE, "exists = event_target:dtp_fproto")), 17), FADM]),
   tt=("Новый флот державы A из копий корабля выбранного флота F — проект любой державы, в том числе собранный вами в конструкторе кораблей игры. Флот F выбирается в окне флота: «Выбрать флот».",
       "A new fleet of empire A made of copies of the selected fleet F's ship — any empire's design, including one you built in the game's ship designer. Pick fleet F in the fleet window: 'Select fleet'."))
elab("fhint", "§gНомера проектов — в порядке, в котором их хранит игра; название проекта видно в окне созданного флота.§!",
     "§gDesign numbers follow the order the game stores them in; the design's name shows in the created fleet's window.§!", EX0, _FY + 6 * 42 + 4, EXW, pot=FP13, h=26)

# ---- подраздел 4: флот F
def fbtn(nm, ru, en, x, y, w, body, tr, te, extra_allow="", sprite="GFX_dtp_btn", pre=""):
    eb(nm, ru, en, x, y, w, 38, pot=FPC(4), allow=need_perm("fleet") + "\n" + N_TF() + extra_allow, effect=(pre + "\n" if pre else "") + act("fleet", body, 101), tt=(tr, te), sprite=sprite)
def frow4(i, ru, en):
    elab("f4r_%d" % i, "§Y%s§!" % ru, "§Y%s§!" % en, EX0, EY0 + i * 44 + 6, 150, pot=FPC(4), h=26)
    return EY0 + i * 44
F_ = "event_target:dtp_f"
y = frow4(0, "Стойка", "Stance")
for j, (v, ru, en) in enumerate((("aggressive", "Агрессивная", "Aggressive"), ("passive", "Пассивная", "Passive"), ("evasive", "Уклонение", "Evasive"))):
    fbtn("f4_st_%s" % v, ru, en, EX0 + 156 + j * 176, y, 170, B(F_, "set_fleet_stance = %s" % v), "Стойка флота F: %s." % ru.lower(), "Fleet F stance: %s." % en.lower())
y = frow4(1, "Маскировка", "Cloaking")
fbtn("f4_cl1", "Включить", "On", EX0 + 156, y, 170, B(F_, "set_cloaking_active = yes"), "Включить маскировку флота F (нужен маскировочный модуль на кораблях).", "Turn on fleet F's cloaking (the ships need a cloaking device).")
fbtn("f4_cl0", "Выключить", "Off", EX0 + 332, y, 170, B(F_, "set_cloaking_active = no"), "Выключить маскировку флота F.", "Turn off fleet F's cloaking.")
y = frow4(2, "Адмирал", "Admiral")
fbtn("f4_lv", "Выбранный лидер", "Selected leader", EX0 + 156, y, 170,
     B(F_, B("owner", "save_event_target_as = dtp_fown"),
       B("if", B("limit", B("event_target:dtp_lv", "exists = owner", B("owner", "is_same_value = event_target:dtp_fown"))), "assign_leader = event_target:dtp_lv")),
     "Назначить адмиралом флота F лидера, выбранного во вкладке «Лидеры» (лидер должен принадлежать владельцу флота).", "Make the leader selected in the Leaders tab fleet F's admiral (the leader must belong to the fleet's owner).", extra_allow="\n" + N_LV())
for j, lv in enumerate((1, 5, 10)):
    fbtn("f4_new%d" % lv, "Новый, ур. %d" % lv, "New, lvl %d" % lv, EX0 + 332 + j * 136, y, 130,
         B(F_, B("owner", B("owner_species", "save_event_target_as = dtp_fsp"), B("create_leader", "class = commander", "species = event_target:dtp_fsp", "name = random", "skill = %d" % lv)),
           "assign_leader = last_created_leader"),
         "Создать владельцу флота F нового командира %d уровня и назначить его адмиралом." % lv, "Create a new level %d commander for fleet F's owner and make them the admiral." % lv)
fbtn("f4_unl", "Снять адмирала", "Remove admiral", EX0 + 744, y, EXW - 744, B(F_, B("if", B("limit", "exists = leader"), B("leader", "unassign_leader = this"))),
     "Снять адмирала с флота F (лидер останется у державы).", "Remove fleet F's admiral (the leader stays with the empire).")
y = frow4(3, "Проект", "Design")
fbtn("f4_des", "Все корабли → выбранный проект A", "All ships → selected design of A", EX0 + 156, y, 330, B("if", B("limit", "exists = event_target:dtp_fproto"), B(F_, "set_ship_design = { design = event_target:dtp_fproto }")),
     "Перевести все корабли флота F на проект, выбранный в подразделах с кораблями (тип и №; «Любой» — любой проект A этого типа). Тип кораблей лучше совпадать.",
     "Switch every ship of fleet F to the design selected in the ship sub-sections (type and #; 'Any' — any design of A of that type). Ship types should match.",
     extra_allow="\n" + N_TC(), pre=FPROTO("event_target:dtp_t"))
fbtn("f4_cpy", "Скопировать проект корабля F державе A", "Copy fleet F's ship design to A", EX0 + 492, y, EXW - 492,
     B(F_, B("random_owned_ship", B("design", "save_event_target_as = dtp_fdes"))) + "\n" + B("event_target:dtp_t", "add_ship_design = event_target:dtp_fdes"),
     "Проект корабля флота F (любой державы — например, собранный вами в конструкторе кораблей игры) появится в проектах державы A: она сможет строить и менять его сама.",
     "Fleet F's ship design (any empire's — e.g. one you built in the game's ship designer) is added to empire A's designs: A can build and edit it.", extra_allow="\n" + N_TC())
y = frow4(4, "Корабли", "Ships")
for j, (nm, ru, en, body, tr, te, sp) in enumerate((
        ("rep", "Ремонт", "Repair", B(F_, "repair_percentage = 1", "repair_armor_percentage = 1", "repair_shield_percentage = 1"), "Полностью отремонтировать флот F (корпус, броня и щиты).", "Fully repair fleet F (hull, armor and shields).", "GFX_dtp_btn"),
        ("dmg", "Повредить 50%", "Damage 50%", B(F_, B("every_owned_ship", "reduce_hp_percent = 0.5")), "Снять половину прочности корпуса каждому кораблю флота F.", "Remove half of each ship's hull points in fleet F.", "GFX_dtp_btn_warn"),
        ("mia", "Вернуть из MIA", "Return from MIA", B(F_, "return_from_mia = yes"), "Если флот F пропал без вести (MIA) — вернуть его сразу.", "If fleet F is missing in action, bring it back now.", "GFX_dtp_btn"),
        ("home", "Домой", "Go home", B(F_, "order_forced_return = yes"), "Отправить флот F на дружественную территорию.", "Send fleet F back to friendly territory.", "GFX_dtp_btn"))):
    fbtn("f4_" + nm, ru, en, EX0 + 156 + j * 182, y, 176, body, tr, te, sprite=sp)
y = frow4(5, "Передать B", "Give to B")
for j, (d, ru, en) in enumerate(((360, "1 год", "1 year"), (1800, "5 лет", "5 years"), (3600, "10 лет", "10 years"))):
    fbtn("f4_lease%d" % d, ru, en, EX0 + 156 + j * 136, y, 130, B(F_, "give_fleet = { controller = event_target:dtp_r days = %d }" % d),
         "Отдать флот F получателю B в аренду на %s (владелец не меняется)." % ru, "Lease fleet F to recipient B for %s (the owner stays)." % en, extra_allow="\n" + N_RCP())
# 11.9.2: передать флот насовсем (как в главной панели «Флот»)
fbtn("f4_give", "Навсегда", "Permanently", EX0 + 156 + 3 * 136, y, 170, B(F_, "set_owner = event_target:dtp_r"),
     "Передать флот F получателю B насовсем: B становится владельцем флота. Слева — аренда на срок (владелец не меняется).",
     "Give fleet F to recipient B permanently: B becomes the fleet's owner. On the left — a lease for a term (the owner stays).", extra_allow="\n" + N_RCP(), sprite="GFX_dtp_btn_warn")
elab("f4_hint", "§gФлот F выбирается в окне флота игры: «Выбрать флот». Создание копий его корабля — в подразделах с кораблями.§!",
     "§gPick fleet F in the game's fleet window: 'Select fleet'. Copies of its ship are made in the ship sub-sections.§!", EX0, EY0 + 6 * 44 + 6, EXW, pot=FPC(4), h=26)

# ---- подраздел 5: армии
_ARM = _ed.top(os.path.join(VC, "armies/*.txt"))
_ARMORD = {"01_assault_armies.txt": 0, "00_defense_armies.txt": 1, "03_occupation_armies.txt": 2}
ARMIES = sorted(((k, b, f) for k, (b, f) in _ARM.items()), key=lambda x: (_ARMORD.get(x[2], 3), x[0]))
y = EY0
elab("f5r_cnt", "§YКоличество§!", "§YCount§!", EX0, y + 6, 150, pot=FPC(5), h=26)
fcount("ac", y, FPC(5))
y = EY0 + 44
elab("f5r_where", "§YГде§!", "§YWhere§!", EX0, y + 6, 150, pot=FPC(5), h=26)
fradio("aw0", "dtp_atr", 0, "На планете P", "On planet P", EX0 + 156, y, 200, FPC(5), "Армии появятся на выбранной планете P.", "The armies appear on the selected planet P.")
fradio("aw1", "dtp_atr", 1, "В транспортах у P", "In transports near P", EX0 + 362, y, 220, FPC(5),
       "Армии появятся в транспортах на орбите планеты P (оборонительные армии — всё равно на планете).", "The armies appear in transports orbiting planet P (defensive armies — still on the planet).")
elab("f5_hint", "§gВладелец — держава A, вид — выбранный вид A (строка «Вид» во вкладке «Лидеры» или в «Чертах вида»).§!",
     "§gOwner — empire A, species — A's selected species (the Species row in the Leaders tab or in Species traits).§!", EX0, EY0 + 88 + 4, EXW, pot=FPC(5), h=26)
def mk(i, it, x, y, w, pot):
    k, b, f = it
    defensive = _ed.get(b, "defensive") == "yes"
    sp = _ed.get(b, "has_species") != "no"
    spl = ["species = event_target:dtp_sp"] if sp else []
    onp = B("event_target:dtp_p", setv("dtp_ac", "from.dtp_shn"),
            B("while", B("limit", chk("dtp_ac", 0, ">")), B("create_army", "name = random", "owner = event_target:dtp_t", "type = %s" % k, *spl),
              "change_variable = { which = dtp_ac value = -1 }"))
    if defensive:
        body = onp
    else:
        tr = B("event_target:dtp_t", setv("dtp_shc", "from.dtp_shn"),
               B("create_fleet", "name = random", B("effect", "set_owner = event_target:dtp_t",
                 B("while", B("limit", B("event_target:dtp_t", chk("dtp_shc", 0, ">"))),
                   B("create_army_transport", "ship_name = random", "army_name = random", "army_type = %s" % k, *spl), B("event_target:dtp_t", "change_variable = { which = dtp_shc value = -1 }")),
                 "set_location = { target = event_target:dtp_p distance = 10 angle = random }")))
        body = B("if", B("limit", B("from", chk("dtp_atr", 1))), tr) + "\n" + B("else", onp)
    ic = _ed.get(b, "icon")
    tex = _SPRT.get(ic.strip('"')) if isinstance(ic, str) else None
    kind = ("оборонительная", "defensive") if defensive else ("штурмовая", "assault")
    card("ar_" + k, "$%s$" % k, "$%s$" % k, x, y, w, pot, tex, None, None, act("fleet", body, 100), "fleet",
         "§Y$%s$§!  §g(%s)§!\n\n§gНажмите: создать армии этого типа державе A — на планете P или в транспортах у неё.§!" % (k, kind[0]),
         "§Y$%s$§!  §g(%s)§!\n\n§gClick: create armies of this type for empire A — on planet P or in transports near it.§!" % (k, kind[1]), need=N_TC() + "\n" + N_TP())
grid_items(14, 5, ARMIES, mk, dy=132)
print("редактор: флот — типов кораблей %d (%s), армий %d" % (len(FTYPES), ", ".join("%d: %d" % (c, sum(1 for c_, k_ in FTYPES if c_ == c)) for c in (1, 2, 3)), len(ARMIES)))

_GI = "gfx/interface/icons/"
_TRI = {g: next((x["icon"] for x in _TRS if x["grp"] == g and x["icon"].startswith(_GI + "traits/")), None) for g in ("bio", "robot", "ascend", "hab")}
_TRI["bio"] = _GI + "traits/trait_intelligent.dds"
NAVTEX = {1: _GI + "governments/authorities/auth_imperial.dds", 2: _GI + "governments/civics/civic_technocracy.dds", 3: _GI + "resources/unity.dds",
          4: _GI + "ascension_perks/slot_available.dds", 5: _GI + "resources/influence.dds", 6: _GI + "traits/trait_intelligent.dds",
          7: _GI + "species_right_living_standards.dds", 10: _GI + "species_right_citizenship.dds", 8: _GI + "resources/alloys.dds", 9: _GI + "resources/society_research.dds",
          11: _GI + "icon_council.dds", 12: _GI + "resources/physics_research.dds", 13: _GI + "menu_icon_edicts.dds", 14: _GI + "resources/alloys.dds",
          15: _GI + "diplomacy/diplomacy_ideology.dds", 16: _GI + "resolutions/resolution_create_council.dds",
          17: _GI + "resources/minor_artifacts.dds"}
CIVTEX = {1: _GI + "governments/authorities/auth_democratic.dds", 2: _GI + "governments/authorities/auth_corporate.dds", 3: _GI + "governments/authorities/auth_hive_mind.dds",
          4: _GI + "governments/authorities/auth_machine_intelligence.dds", 5: _GI + "resources/minor_artifacts.dds"}
TRTEX = {1: _TRI["bio"], 2: _TRI["robot"], 3: _TRI["ascend"], 4: _TRI["hab"]}
RIGHTTEX = {"citizenship": "species_right_citizenship", "living_standard": "species_right_living_standards", "military_service": "species_right_military_service",
            "slavery": "species_right_slavery_type", "purge": "species_right_purge_type"}
UMTEX = {"research": "physics_research", "output": "minerals", "stab": "unity", "naval": "alloys", "fire": "alloys", "hull": "alloys", "growth": "food",
         "build": "minerals", "happy": "unity", "amen": "consumer_goods", "habit": "food", "storage": "energy"}
UMTEX.update({"energy": "energy", "minerals": "minerals", "food": "food", "alloys": "alloys", "cg": "consumer_goods", "unity": "unity", "phys": "physics_research",
              "soc": "society_research", "eng": "engineering_research", "speed": "alloys", "shield": "alloys", "armor": "alloys", "range": "alloys", "upkeep": "energy",
              "army": "alloys", "diplo": "diplomatic_weight", "wex": "influence", "yard": "alloys", "mega": "minerals", "sbcap": "influence", "leaders": "unity",
              "envoys": "influence", "crime": "trade_value", "housing": "consumer_goods"})
def _etex(nm):
    m = re.match(r"tab(\d+)(_on)?$", nm)
    if m: return NAVTEX.get(int(m.group(1)))
    m = re.match(r"t2_c(\d)(_on)?$", nm)
    if m: return CIVTEX.get(int(m.group(1)))
    m = re.match(r"t6_c(\d)(_on)?$", nm)
    if m: return TRTEX.get(int(m.group(1)))
    m = re.match(r"rt_(citizenship|living_standard|military_service|slavery|purge)_", nm)
    if m: return _GI + RIGHTTEX[m.group(1)] + ".dds"
    if re.match(r"gc_", nm): return _GI + "resources/alloys.dds"
    if re.match(r"cg_", nm): return _GI + "resources/consumer_goods.dds"
    if nm in ("flag", "name") or re.match(r"nm\d$", nm): return _GI + "resources/influence.dds"
    if nm in ("spname", "pt_prev", "pt_next") or re.match(r"cls_", nm): return _GI + "species_right_citizenship.dds"
    m = re.match(r"um_(\w+?)(_on)?$", nm)
    if m and m.group(1) in UMTEX: return _GI + "resources/%s.dds" % UMTEX[m.group(1)]
    m = re.match(r"vm_(\w+?)(_on)?$", nm)
    if m: return _SMI.get(m.group(1))
    return None
_n_ic = 0
for _g, _m in list(zip(GUI, META)):
    if _g["where"] != "editor" or _g["label"] or not _g["key"].startswith("dtp_b_ed_"): continue
    _tex = _etex(_g["key"][9:])
    if not _tex: continue
    _pad = "            "
    _ru = L[_g["key"]]; _en = ED_EN.get(_ru, _ru)
    L[_g["key"]] = _m["text"] = _pad + _ru.lstrip(" "); ED_EN[_pad + _ru.lstrip(" ")] = _pad + _en.lstrip(" ")
    _g["left"] = _m["left"] = True
    _sz = 22 if _g["h"] < 36 else 26
    _dx = 6
    if re.match(r"dtp_b_ed_tab\d+", _g["key"]): _sz, _dx = 20, 9             # навигация: значок игры внутри гекса
    GUI.append(dict(_g, key=_g["key"] + "_ic", x=_g["x"] + _dx, y=_g["y"] + (_g["h"] - _sz) // 2, w=_sz, h=_sz, sprite=gspr(_tex), label=True, eff=_g["key"], left=False, transp=True, tt=None))
    META.append(dict(_m, key=_g["key"] + "_ic", x=_g["x"] + _dx, y=_g["y"] + (_g["h"] - _sz) // 2, w=_sz, h=_sz, sprite=gspr(_tex), label=True, text=""))
    L[_g["key"] + "_ic"] = ""; _n_ic += 1
for _t in NAVTEX:                                                     # значок раздела в гексе баннера
    lab("ed_ban%d_ic" % _t, "", EX0 + 13, 62 + 9, 22, h=22, potential=B("from", EDOPEN, chk("dtp_edtab", _t)), where="editor")
    GUI[-1]["sprite"] = META[-1]["sprite"] = gspr(NAVTEX[_t]); GUI[-1]["transp"] = True
ED_TABIC = {_t: gspr(_etex("tab%d" % _t)) for _t, _, _ in ETABS}      # 11.9.9: значки вкладок-вариантов события
print("редактор: значков игры на кнопках %d" % _n_ic)
