# -*- coding: utf-8 -*-
"""Debug Toolpack 12.2.0 для Stellaris 4.6.x.

Что выяснено в игре (зонд DTP Probe, 21.10.2026):
  * кнопки на верхней/нижней панелях получают This = страна игрока, а не выделение;
  * текст из scripted loc (defined_text) в этих местах мигает — в 3.0 он не используется,
    состояние показывается видимостью надписей (potential), имена — через [X.GetName];
  * potential с from и нажатия (From = нажавший) работают надёжно.
Поэтому:
  * объект выбирается кнопками в ОКНЕ ПЛАНЕТЫ/ЗВЕЗДЫ и ОКНЕ ФЛОТА (там This = объект);
  * цели игрока хранятся в глобальных целях по номеру игрока (dtp_tc_K, dtp_tp_K, …);
  * быстрые метки собираются после сокращения имён в quick_marks.py.
    Обычные метки не меняют классы звёзд.
  * главное окно — dropDownBoxType (открывается значком, перетаскивается).

python3 gen3.py <мод> <vanilla interface> <vanilla common> <vanilla gfx/models/map>"""
import shutil
import zlib, os, sys, re, json, glob

OUT, VI, VC, VMAP = sys.argv[1:5]
VERSION = "12.2.0"
UIOD = os.environ.get("DTP_LAYOUT") == "uiod"   # раскладка под UI Overhaul Dynamic (ставит make_uiod_patch.py)
DTP_WIN = os.environ.get("DTP_WIN", "1") != "0"      # 11.9: редакторы — окна-события (см. ниже); DTP_WIN=0 — как раньше, в maingui
MAXP = 16
L, BTN, GUI, META, EFF, TRG, EVENTS = {}, [], [], [], [], [], []
DEFTXT = []   # 11.1: common/scripted_loc

def loc(k, v): L[k] = v; return k
ED_EN = {}                               # 11.2: русская строка → английская (новые строки, без i18n/en_map.json)
def tren(ru, en):
    ED_EN[ru] = en; return ru
def B(head, *body): return head + " = {\n" + "\n".join(b for b in body if b) + "\n}"
def chk(var, val, op="="): return "check_variable = { which = %s value %s %s }" % (var, op, val)
def setv(var, val): return "set_variable = { which = %s value = %s }" % (var, val)
def pretty(text):
    out, depth = [], 0
    for raw in text.split("\n"):
        line = raw.strip()
        if not line: continue
        s = re.sub(r'"[^"]*"', '""', line)
        lead = len(s) - len(s.lstrip("}"))
        out.append("\t" * max(depth - lead, 0) + line)
        depth = max(depth + s.count("{") - s.count("}"), 0)
    return "\n".join(out) + "\n"
def chain(fn, kbody):
    """if/else_if по номеру игрока (from.dtp_pidx) — плоско, без вложенных scripted effects."""
    return "\n".join(B("if" if k == 1 else "else_if", B("limit", B("from", chk("dtp_pidx", k))), fn(k)) for k in range(1, MAXP + 1))
def orchain(fn):
    """OR по номеру игрока. Перед обращением к цели игрока проверяется, что она существует —
    иначе игра пишет в error.log ошибку на каждом кадре, пока окно открыто."""
    def guarded(k):
        body = fn(k)
        tg = sorted(set(re.findall(r"event_target:(dtp_[a-z]+_\d+)\b", body)))
        pre = "\n".join("exists = event_target:%s" % t for t in tg if "exists = event_target:%s" % t not in body)
        return (pre + "\n" + body) if pre else body
    return B("OR", *[B("AND", B("from", chk("dtp_pidx", k)), guarded(k)) for k in range(1, MAXP + 1)])

# ================================================================ ДАННЫЕ
PERMS = [("res", "Ресурсы и бонусы"), ("planet", "Планеты и системы"), ("state", "Государства"), ("species", "Расы"),
         ("diplo", "Дипломатия"), ("fleet", "Флоты"), ("event", "Ивенты"), ("force", "Принудительный режим"), ("gm", "Мастер игры")]
PSHORT = {"res": "Ресурсы", "planet": "Планеты", "state": "Государства", "species": "Расы", "diplo": "Дипломатия",
          "fleet": "Флоты", "event": "Ивенты", "force": "Принуд.", "gm": "Мастер"}
RES = [("energy", "Энергия", 1), ("minerals", "Минералы", 1), ("food", "Пища", 1), ("alloys", "Сплавы", 1),
       ("consumer_goods", "Товары", 1), ("influence", "Влияние", 1), ("unity", "Единство", 1),
       ("physics_research", "Физика", 0), ("society_research", "Социология", 0), ("engineering_research", "Инженерия", 0),
       ("exotic_gases", "Экзот. газы", 1), ("rare_crystals", "Кристаллы", 1), ("volatile_motes", "Летучая пыль", 1),
       ("sr_dark_matter", "Тёмная материя", 1), ("sr_living_metal", "Живой металл", 1), ("sr_zro", "Зро", 1),
       ("nanites", "Наниты", 1), ("minor_artifacts", "Артефакты", 1), ("astral_threads", "Астр. нити", 1)]
UMSHORT = {"Скорость исследований": "Исследования", "Выработка работ": "Выработка", "Флотский лимит": "Лимит флота",
           "Скорострельность флота": "Скорострельн.", "Скорострельность": "Скорострельн.", "Корпус кораблей": "Корпус",
           "Рост населения": "Рост насел.", "Скорость стройки": "Стройка", "Лимит складов": "Склады", "Дальность оружия": "Дальность"}
# Модификаторы «на единицу»: итог = значение × введённое число (поддерживаются отрицательные)
UMODS = {
    "c": [("research", "Скорость исследований", "all_technology_research_speed", 0.01, "%"),
          ("output", "Выработка работ", "planet_jobs_produces_mult", 0.01, "%"),
          ("stab", "Стабильность", "planet_stability_add", 1, "ед."),
          ("naval", "Флотский лимит", "country_naval_cap_add", 1, "ед."),
          ("fire", "Скорострельность флота", "ship_fire_rate_mult", 0.01, "%"),
          ("hull", "Корпус кораблей", "ship_hull_mult", 0.01, "%"),
          ("growth", "Рост населения", "logistic_growth_mult", 0.01, "%"),
          ("build", "Скорость стройки", "planet_building_build_speed_mult", 0.01, "%"),
          ("happy", "Одобрение", "pop_happiness", 0.01, "%"),
          ("amen", "Удобства", "planet_amenities_add", 1, "ед."),
          ("habit", "Пригодность", "pop_environment_tolerance", 0.01, "%"),
          ("storage", "Лимит складов", "country_resource_max_add", 1, "ед.")],
    "p": [("stab", "Стабильность", "planet_stability_add", 1, "ед."),
          ("habit", "Пригодность", "pop_environment_tolerance", 0.01, "%"),
          ("output", "Выработка работ", "planet_jobs_produces_mult", 0.01, "%"),
          ("amen", "Удобства", "planet_amenities_add", 1, "ед."),
          ("crime", "Преступность", "planet_crime_add", 1, "ед."),
          ("growth", "Рост населения", "logistic_growth_mult", 0.01, "%"),
          ("build", "Скорость стройки", "planet_building_build_speed_mult", 0.01, "%")],
    "f": [("fire", "Скорострельность", "ship_fire_rate_mult", 0.01, "%"),
          ("hull", "Корпус", "ship_hull_mult", 0.01, "%"),
          ("shield", "Щиты", "ship_shield_mult", 0.01, "%"),
          ("armor", "Броня", "ship_armor_mult", 0.01, "%"),
          ("speed", "Скорость", "ship_speed_mult", 0.01, "%"),
          ("evasion", "Уклонение", "ship_evasion_add", 1, "ед."),
          ("range", "Дальность оружия", "ship_weapon_range_mult", 0.01, "%")],
}
UCAT = {"c": ("dtp_t", "res", "державы"), "p": ("dtp_p", "planet", "планеты"), "f": ("dtp_f", "fleet", "флота")}
PC_NORMAL = [("pc_desert", "Пустынная"), ("pc_arid", "Засушливая"), ("pc_savannah", "Саванна"), ("pc_tropical", "Тропическая"),
             ("pc_continental", "Континент."), ("pc_ocean", "Океаническая"), ("pc_tundra", "Тундра"), ("pc_arctic", "Арктическая"),
             ("pc_alpine", "Альпийская"), ("pc_gaia", "Гайя")]
PC_SPECIAL = [("pc_nuked", "Гробница"), ("pc_city", "Экуменополис"), ("pc_hive", "Улей"), ("pc_machine", "Машинный"),
              ("pc_relic", "Реликвия"), ("pc_barren", "Бесплодная"), ("pc_barren_cold", "Хол. бесплодная"), ("pc_molten", "Расплавленная"),
              ("pc_frozen", "Замёрзшая"), ("pc_toxic", "Токсичная"), ("pc_gas_giant", "Газ. гигант")]
STARS = [("sc_b", "Голубая B"), ("sc_a", "Белая A"), ("sc_f", "Жёлто-белая F"), ("sc_g", "Жёлтая G"), ("sc_k", "Оранжевая K"),
         ("sc_m", "Красная M"), ("sc_m_giant", "Красный гигант"), ("sc_t", "Коричневый карлик"), ("sc_black_hole", "Чёрная дыра"),
         ("sc_neutron_star", "Нейтронная"), ("sc_pulsar", "Пульсар")]
ETHICS = [("militarist", "Милитаризм"), ("pacifist", "Пацифизм"), ("xenophobe", "Ксенофобия"), ("xenophile", "Ксенофилия"),
          ("authoritarian", "Авторитаризм"), ("egalitarian", "Эгалитаризм"), ("spiritualist", "Спиритуализм"), ("materialist", "Материализм")]
TRAITS = [("trait_intelligent", "Интеллектуальные"), ("trait_natural_engineers", "Инженеры"), ("trait_natural_physicists", "Физики"),
          ("trait_natural_sociologists", "Социологи"), ("trait_industrious", "Трудолюбивые"), ("trait_strong", "Сильные"),
          ("trait_rapid_breeders", "Быстрорастущие"), ("trait_thrifty", "Бережливые"), ("trait_adaptive", "Адаптивные"),
          ("trait_charismatic", "Харизматичные"), ("trait_talented", "Талантливые"), ("trait_venerable", "Долгоживущие")]
CITIZEN = [("citizenship_full", "Полное гражданство"), ("citizenship_slavery", "Рабство"), ("citizenship_purge", "Чистка")]
LIVING = [("living_standard_utopian", "Жизнь: утопия"), ("living_standard_good", "Жизнь: высокий"), ("living_standard_normal", "Жизнь: обычный"), ("living_standard_academic_privilege", "Академ. привил."),
          ("living_standard_stratified", "Жизнь: стратиф."), ("living_standard_decadent", "Декадентский"), ("living_standard_subsistence", "Жизнь: выживание"), ("living_standard_none", "Жизнь: нет")]
MILSRV = [("military_service_full", "Служба: полная"), ("military_service_limited", "Служба: ограничена"), ("military_service_none", "Служба: нет")]
SLAVE = [("slavery_normal", "Рабы: труд"), ("slavery_domestic", "Рабы: домашние"), ("slavery_military", "Рабы: боевые"), ("slavery_indentured", "Рабы: кабала"), ("slavery_livestock", "Рабы: скот")]
PURGE = [("purge_normal", "Чистка: обычная"), ("purge_displacement", "Выселение"), ("purge_labor_camps", "Трудлагеря"), ("purge_neutering", "Стерилизация"), ("purge_processing", "Переработка")]
CODES = {1: "ресурсы добавлены", 2: "ресурсы вычтены", 3: "запас установлен", 5: "модификатор добавлен", 6: "модификатор снят",
         7: "системы переданы", 8: "планета передана", 9: "тип планеты изменён", 10: "залежи/препятствия изменены",
         11: "размер планеты изменён", 12: "население добавлено", 13: "событие вызвано", 14: "флот передан", 15: "флот удалён",
         16: "флоты отремонтированы", 17: "флот создан", 18: "флот перемещён", 19: "дипломатия изменена", 20: "этика изменена",
         21: "скопированы технологии/традиции/перки", 22: "признак вида изменён", 23: "права вида изменены", 24: "права игрока изменены",
         25: "статус ХОСТа изменён", 28: "откаты сняты", 29: "цель выбрана", 30: "принудительный режим переключён",
         31: "модификаторы Toolpack сняты", 32: "системы освобождены", 33: "колония уничтожена", 34: "заставы созданы",
         36: "отметки систем изменены", 57: "нарушение правил закрыто", 58: "правило войн изменено", 59: "сводка игроков обновлена", 60: "таймер сессии изменён", 61: "кризис: команда отправлена", 62: "сенат: команда выполнена", 56: "самопроверка пройдена — смотрите строку теста в журнале", 37: "класс звезды изменён", 38: "претензии выставлены",
         48: "монстры появились у выбранной планеты", 49: "карта и разведка обновлены", 50: "лидер создан", 51: "столица перенесена",
         52: "держава уничтожена", 53: "колония основана", 54: "станция системы изменена", 55: "галактика изменена",
         39: "правление изменено", 40: "гражданская модель изменена", 41: "указ включён", 42: "район изменён", 43: "здание изменено",
         44: "уровень жизни изменён", 45: "военная служба изменена", 46: "вид рабства изменён", 47: "вид чистки изменён",
         63: "традиции изменены", 64: "перк возвышения изменён", 65: "политика изменена", 66: "облик или название изменены", 67: "портрет вида изменён",
         90: "лидер выбран", 91: "лидер изменён", 92: "черта лидера изменена", 93: "лидер передан получателю", 94: "лидер убит",
         95: "технология изучена", 96: "технологии изучены", 97: "исследования продвинуты", 98: "указ включён",
         99: "проект корабля скопирован", 100: "армии созданы", 101: "флот изменён", 102: "тип корабля выбран"}   # 11.7: 68–77 — у редактора планеты
CODES_EN = {63: "traditions changed", 64: "ascension perk changed", 65: "policy changed", 66: "look or name changed", 67: "species portrait changed",
            90: "leader selected", 91: "leader changed", 92: "leader trait changed", 93: "leader given to the recipient", 94: "leader killed",
            95: "technology researched", 96: "technologies researched", 97: "research advanced", 98: "edict enacted",
            99: "ship design copied", 100: "armies created", 101: "fleet changed", 102: "ship type selected"}
# 12.1.6: коды редактора планет (68–77) объявлялись в planet3.py уже ПОСЛЕ сборки строки итога и журнала — там их текста не было
for _c, _ru, _en in [(68, "зона изменена", "zone changed"), (69, "аномалия добавлена", "anomaly added"), (70, "раскопки добавлены", "dig site added"),
                     (71, "специализация изменена", "designation changed"), (72, "особенность планеты изменена", "planet feature changed"),
                     (73, "население изменено", "population changed"), (74, "уровень возвышения планеты изменён", "planetary ascension changed"),
                     (75, "станция создана", "station created"), (76, "планета изменена", "planet changed"), (77, "гиперкоридоры изменены", "hyperlanes changed"),
                     (103, "реликвия или экспонат изменены", "relic or specimen changed")]:
    CODES[_c] = _ru; CODES_EN[_c] = _en
CATALOG = [(1, "Проверка связи", "Тестовое окно, ничего не меняет.", "country"),
           (2, "Дар Хранителей", "Выбор: энергия, сплавы или единство.", "country"),
           (3, "Волнения в столице", "Подавить (−стабильность) или откупиться.", "country"),
           (4, "Геологическое открытие", "Новая залежь на выбранной планете.", "planet"),
           (5, "Ремонтная бригада", "Полный ремонт выбранного флота.", "fleet"),
           (6, "Научный прорыв", "+2000 всех исследований.", "country"),
           (7, "Мирное предложение", "Держава решает, принять ли перемирие с вами.", "country"),
           (8, "Объявление администратора", "Уведомление всем игрокам.", "all")] + [(k, None, None, "custom") for k in range(9, 17)]
TABS = [(1, "Системы", "planet"), (2, "Держава", None), (3, "Ресурсы", "res"), (4, "Модификаторы", None), (5, "Планета", "planet"),
        (6, "Флот", "fleet"), (7, "Дипломатия", "diplo"), (8, "Государство", "state"), (9, "Расы", "species"), (10, "Ивенты", "event"),
        (11, "Доступ", None), (12, "Журнал", None), (13, "Правление", "state"), (14, "Постройки", "planet"), (15, "Главная", None), (16, "Мастер игры", "gm")]

# ================================================================ ОТМЕЧЕННЫЕ КЛАССЫ ЗВЁЗД
sc_src = open(os.path.join(VC, "star_classes/00_star_classes.txt"), encoding="utf-8-sig").read()
sc_nc = re.sub(r"#.*", "", sc_src)
STARCLS, MARKED_SC = [], []
star_tex_dir = os.path.join(VMAP, "star_classes")
for m in re.finditer(r"^(sc_\w+)\s*=\s*\{", sc_nc, re.M):
    i, d = m.end(), 1
    while d:
        d += {"{": 1, "}": -1}.get(sc_nc[i], 0); i += 1
    key, body = m.group(1), sc_nc[m.end():i - 1]
    cls = re.search(r"\bclass\s*=\s*(\w+)", body).group(1)
    ic = re.search(r"\bicon\s*=\s*(\w+)", body)
    icon = ic.group(1) if ic else (key if os.path.exists(os.path.join(star_tex_dir, key + ".dds")) else cls)
    if not os.path.exists(os.path.join(star_tex_dir, icon + ".dds")):
        continue                                 # значок не найден — систему можно отметить, но без кольца
    nb = re.sub(r"\bspawn_odds\s*=\s*[\d.]+", "spawn_odds = 0", body, count=1)
    nb = re.sub(r"\bicon\s*=\s*\w+", "", nb)
    isc = re.search(r"\bicon_scale\s*=\s*([\d.]+)", nb)
    nb = re.sub(r"\bicon_scale\s*=\s*[\d.]+", "", nb)
    nb = "\ticon_scale = %.2f\n" % (float(isc.group(1)) * 1.6 if isc else 1.6) + nb
    nb = nb.replace("{", "{", 1)
    MARKED_SC.append("dtp_mk_%s = {\n\ticon = dtp_mk_%s\n%s\n}" % (key, icon, nb.strip("\n")))
    # «режим отметки»: та же звезда с серым кольцом — так на большой карте видно все системы, которые можно отметить
    MARKED_SC.append("dtp_gy_%s = {\n\ticon = dtp_gy_%s\n%s\n}" % (key, icon, nb.strip("\n")))
    STARCLS.append((key, icon))
    loc("dtp_mk_" + key, "Отмечено в Toolpack")
    loc("dtp_mk_%s_desc" % key, "Система отмечена в Debug Toolpack. Снимите отметку, чтобы вернуть исходный класс звезды.")
    loc("dtp_gy_" + key, "Не отмечено (режим отметки)")
    loc("dtp_gy_%s_desc" % key, "Включён режим отметки Debug Toolpack: серое кольцо — систему можно отметить, красное — уже отмечена. Выключите режим во вкладке «Системы», чтобы вернуть обычные звёзды.")
# 10.7.6: исходный класс звезды запоминается ФЛАГОМ системы (dtp_oc_<класс>) и возвращается по нему.
# В 4.5.2 is_star_class не узнаёт классы-копии мода (dtp_gy_/dtp_mk_): серые кольца не снимались (game.log 22.10, «DTP GRAY off» без эффекта).
OCK = lambda k: "dtp_oc_" + k
REMEMBER = B("if", B("limit", "NOT = { has_star_flag = dtp_oc_known }"),
    *[B("if" if j == 0 else "else_if", B("limit", "is_star_class = %s" % k), "set_star_flag = dtp_oc_known", "set_star_flag = %s" % OCK(k)) for j, (k, ic) in enumerate(STARCLS)])
def BY_ORIG(fmt):
    return [B("if" if j == 0 else "else_if", B("limit", "has_star_flag = %s" % OCK(k)), fmt % k) for j, (k, ic) in enumerate(STARCLS)]
# 10.9.5: возврат звезды в ДВА шага — сначала другой класс игры, потом исходный. Похоже, игра считала систему всё ещё
# «исходного» класса (is_star_class не видит копии мода) и пропускала set_star_class как «без изменений» — круг оставался (22.10).
def RESTORE():
    return [B("if" if j == 0 else "else_if", B("limit", "has_star_flag = %s" % OCK(k)),
              "set_star_class = %s" % ("sc_m" if k != "sc_m" else "sc_k"), "set_star_class = %s" % k) for j, (k, ic) in enumerate(STARCLS)]
# 10.8.4: запасной способ узнать исходный класс — по звёздам системы (классы планет-звёзд). Нужен, когда флага dtp_oc_ нет:
# система покраснела в старой версии мода или флаг потерялся — раньше такие красные звёзды не снимались никогда.
def _sc_keys():
    out = {}
    for _f in sorted(os.listdir(os.path.join(VC, "star_classes"))):
        _p = os.path.join(VC, "star_classes", _f)
        if not os.path.isfile(_p): continue
        _s = re.sub(r"#.*", "", open(_p, encoding="utf-8-sig").read())
        for _m in re.finditer(r"(?m)^(\w+) = \{", _s):
            _i, _d = _m.end(), 1
            while _d: _d += {"{": 1, "}": -1}.get(_s[_i], 0); _i += 1
            out[_m.group(1)] = re.findall(r"\bkey = (\w+)", _s[_m.end():_i])
    return out
_SCK = _sc_keys()
_GUESS = sorted([(k, _SCK[k]) for k, ic in STARCLS if _SCK.get(k)], key=lambda t: (-len(t[1]), "crisis" in t[0], t[0]))
def GUESS(fmt):
    """Цепочка if/else_if: класс звезды по набору звёзд системы (сначала тройные, потом двойные, потом одиночные)."""
    out = []
    for j, (k, keys) in enumerate(_GUESS):
        conds = ["count_system_planet = { limit = { is_planet_class = %s } count >= %d }" % (pk, keys.count(pk)) for pk in sorted(set(keys))]
        out.append(B("if" if j == 0 else "else_if", B("limit", *conds), fmt % k))
    return out
ORIG_ANY = "OR = { %s }" % " ".join("is_star_class = %s" % k for k, ic in STARCLS)
_RG = GUESS("set_star_flag = dtp_oc_known set_star_flag = dtp_oc_%s")
# 11.0.12: без перекраски звёзд (STARCLS пуст) — пустые if давали сотни предупреждений в error.log
EFF.append(B("dtp_remember_class", *([REMEMBER] if STARCLS else []),
    *([B("if", B("limit", "NOT = { has_star_flag = dtp_oc_known }"), *_RG)] if _RG else []), "set_star_flag = dtp_oc_known"))
# починка: звезда-копия мода (красная/серая), а система не отмечена — вернуть исходный класс
EFF.append(B("dtp_star_fix", B("if", B("limit", "NOT = { has_star_flag = dtp_marked }", "NOT = { %s }" % ORIG_ANY),
    "dtp_remember_class = yes", *RESTORE(), "remove_star_flag = dtp_gray", 'log = "DTP STARFIX restored"')))
# Навигатор (10.7.7): курсор = система; соседи по гиперлиниям — в dtp_nb_1..12. Работает для любых систем, и ничьих.
NB_N = 12
EFF.append(B("dtp_nav_set", "save_global_event_target_as = dtp_cur",
    *[B("if", B("limit", "exists = event_target:dtp_nb_%d" % k), "clear_global_event_target = dtp_nb_%d" % k) for k in range(1, NB_N + 1)],
    setv("dtp_nbn", 0),
    B("every_neighbor_system", B("prev", "change_variable = { which = dtp_nbn value = 1 }"),
      *[B("if", B("limit", B("prev", chk("dtp_nbn", k))), "save_global_event_target_as = dtp_nb_%d" % k) for k in range(1, NB_N + 1)])))
EFF.append(B("dtp_mark_sys", 'log = "DTP MARK start"',
    B("if", B("limit", "NOT = { has_star_flag = dtp_marked }"), "set_star_flag = dtp_marked", 'log = "DTP MARK flag set"',
      "dtp_flag_add = yes")))
# 10.9.8: КРАСНАЯ МЕТКА НАД СИСТЕМОЙ — своё мегасооружение мода с невидимой моделью: на большой карте над системой
# появляется значок с надписью «● ОТМЕЧЕНО». Снять — remove_megastructure (объект удаляется по-настоящему, значок пропадает).
# Перекраска звезды больше не используется: игра не перерисовывала звезду обратно до перезагрузки (22.10).
EFF.append(B("dtp_flag_add", B("if", B("limit", "NOT = { has_global_flag = dtp_starhide }", "exists = star",
      "NOT = { any_system_megastructure = { is_megastructure_type = dtp_mark_mega } }"),
    B("star", "save_global_event_target_as = dtp_mm_loc"),
    'spawn_megastructure = { type = dtp_mark_mega name = "dtp_mark_mega_name" planet = event_target:dtp_mm_loc orbit_distance = 0 }',
    'log = "DTP MARK: red marker placed"')))
EFF.append(B("dtp_flag_del", B("every_system_megastructure", B("limit", "is_megastructure_type = dtp_mark_mega"), "remove_megastructure = this")))
# 10.9.2: «маяк» — невидимый для других (маскировка 1000) корабль ХОСТа в каждой отмеченной системе: видит только ХОСТ.
EFF.append(B("dtp_beacon_add", B("if", B("limit", "exists = event_target:dtp_host", "NOT = { has_global_flag = dtp_nobeacon }",
      "NOT = { any_fleet_in_system = { has_fleet_flag = dtp_beacon } }"),
    "save_global_event_target_as = dtp_bc_sys", B("if", B("limit", "exists = star"), B("star", "save_global_event_target_as = dtp_bc_sys")),
    B("event_target:dtp_host", B("create_fleet", 'name = "dtp_beacon_fleet"', B("effect", "set_owner = event_target:dtp_host",
        B("create_ship", 'name = "dtp_beacon_ship"', 'design = "DTP_Marker"'),
        "set_location = { target = event_target:dtp_bc_sys distance = 6 angle = random }",
        "set_fleet_flag = dtp_beacon", "set_fleet_stance = passive", "set_cloaking_active = yes",
        B("every_owned_ship", "add_modifier = { modifier = dtp_beacon_ship days = -1 }")))))))
EFF.append(B("dtp_beacon_del", B("every_fleet_in_system", B("limit", "has_fleet_flag = dtp_beacon"), "delete_fleet = this")))
EFF.append(B("dtp_unmark_sys", 'log = "DTP UNMARK"', "dtp_beacon_del = yes", "dtp_flag_del = yes",
    B("if", B("limit", "has_star_flag = dtp_marked"), "remove_star_flag = dtp_marked",
      B("if", B("limit", "has_global_flag = dtp_graymode"), *BY_ORIG("set_star_class = dtp_gy_%s"), "set_star_flag = dtp_gray"),
      B("else", "dtp_remember_class = yes", *RESTORE(), B("else", 'log = "DTP UNMARK: original class unknown"'), "remove_star_flag = dtp_gray",
        B("if", B("limit", "NOT = { %s }" % ORIG_ANY), 'log = "DTP UNMARK: star still NOT original after set_star_class"'),
        B("else", 'log = "DTP UNMARK: star restored"')),
      B("if", B("limit", "has_star_flag = dtp_renamed"), "remove_star_flag = dtp_renamed",
        B("star", "save_event_target_as = dtp_star"), "set_name = event_target:dtp_star", 'log = "DTP UNMARK name restored"'))))
# имя отмеченной системы на карте: значок + имя её звезды (звезда носит исходное имя системы — им же имя и возвращается)
loc("dtp_mk_sysname", "»» [This.GetStarName] ««")
TRG.append(B("dtp_sys_marked", "has_star_flag = dtp_marked"))
EFF.append(B("dtp_gray_on", "set_global_flag = dtp_graymode", B("every_system", B("limit", "NOT = { has_star_flag = dtp_marked }"),
    "dtp_remember_class = yes", *BY_ORIG("set_star_class = dtp_gy_%s"), "set_star_flag = dtp_gray"), 'log = "DTP GRAY on"'))
EFF.append(B("dtp_gray_off", "remove_global_flag = dtp_graymode", B("every_system", B("limit", "has_star_flag = dtp_gray", "NOT = { has_star_flag = dtp_marked }"),
    *RESTORE(), "remove_star_flag = dtp_gray"), 'log = "DTP GRAY off"'))
# список отмеченных (глобальный, общий для администраторов) — 10 строк
# 10.7.8: внутри every_system — только prev (держава на шаг выше). Временные цели (save_event_target_as) там игра не видит:
# error.log 22.10 — «Undefined event target: dtp_me / dtp_poi_who / dtp_cm», 615 тыс. строк, счётчик отметок всегда 0.
def _mlist(name, sc):
  EFF.append(B(name, *[B("if", B("limit", "exists = event_target:dtp_ml_%d" % j), "clear_global_event_target = dtp_ml_%d" % j) for j in range(1, 11)],
    B(sc, setv("dtp_mcount", 0),
      B("every_system", B("limit", "has_star_flag = dtp_marked"),
        B("prev", "change_variable = { which = dtp_mcount value = 1 }"),
        *[B("if", B("limit", B("prev", chk("dtp_mcount", j))), "save_global_event_target_as = dtp_ml_%d" % j) for j in range(1, 11)])),
    "dtp_poi_sync_all = yes",
    'log = "DTP MLIST done"'))
_mlist("dtp_mlist", "from")
_mlist("dtp_mlist_root", "root")      # 10.8.5: из событий корабля-метки (root = держава-владелец)
# Метки «только для меня»: точки интереса (видит только их владелец) над отмеченными системами, до 30 штук.
POI_N = 30
EFF.append(B("dtp_poi_sync",
    *[B("if", B("limit", "has_point_of_interest = { poi = dtp_mk_poi.%d }" % k), "remove_point_of_interest = dtp_mk_poi.%d" % k) for k in range(1, POI_N + 1)],
    B("if", B("limit", "NOT = { has_country_flag = dtp_poi_off }", "dtp_has_any_perm = yes"),
      B("if", B("limit", "NOT = { has_event_chain = dtp_marks_chain }"), "begin_event_chain = { event_chain = dtp_marks_chain target = this }"),
      setv("dtp_poi_n", 0),
      B("every_system", B("limit", "has_star_flag = dtp_marked"),
        B("prev", "change_variable = { which = dtp_poi_n value = 1 }"),
        *[B("if", B("limit", B("prev", chk("dtp_poi_n", k))),
            B("prev", "create_point_of_interest = { id = dtp_mk_poi.%d name = dtp_mk_poi_name desc = dtp_mk_poi_desc event_chain = dtp_marks_chain location = prev }" % k))
          for k in range(1, POI_N + 1)]),
      'log = "DTP POI sync done"'),
    B("else", B("if", B("limit", "has_event_chain = dtp_marks_chain"), "end_event_chain = dtp_marks_chain"))))
LOCK_C = "NOT = { has_global_flag = dtp_war_soft } OR = { AND = { OR = { is_ai = no has_global_flag = dtp_war_ai } has_global_flag = dtp_rule_nopvp } has_country_flag = dtp_rule_np }"
SHLD_C = "NOT = { has_global_flag = dtp_war_soft } has_country_flag = dtp_rule_prot"
# 10.8.2: жёсткий режим запрета войн — видимые модификаторы державам (сам запрет — правило игры can_declare_war + действие «Объявить войну»)
EFF.append(B("dtp_war_sync", *[B("every_country", B("limit", "OR = { has_modifier = %s AND = { %s } }" % (m, c)),
    B("if", B("limit", c), B("if", B("limit", "NOT = { has_modifier = %s }" % m), "add_modifier = { modifier = %s days = -1 }" % m)),
    B("else", "remove_modifier = %s" % m)) for m, c in (("dtp_war_lock", LOCK_C), ("dtp_war_shield", SHLD_C))]))
def _all_techs():
    out, n = [], 0
    for _f in sorted(os.listdir(os.path.join(VC, "technology"))):
        _p = os.path.join(VC, "technology", _f)
        if not _f.endswith(".txt") or not os.path.isfile(_p): continue
        _s = re.sub(r"#[^\n]*", "", open(_p, encoding="utf-8-sig").read())
        for _m in re.finditer(r"(?m)^(tech_\w+)\s*=\s*\{", _s):
            _i, _d = _m.end(), 1
            while _d: _d += {"{": 1, "}": -1}.get(_s[_i], 0); _i += 1
            _b, k = _s[_m.end():_i - 1], _m.group(1)
            if re.search(r"\blevels\s*=\s*-1", _b) or "repeatable" in k or k.startswith("tech_fe_") or k == "tech_lgate_activation" or "$" in _b or "@" in _b.split("potential")[-1][:0]: continue
            pm = re.search(r"(?m)^\s*potential\s*=\s*\{", _b)
            pot = ""
            if pm:
                _j, _d = pm.end(), 1
                while _d: _d += {"{": 1, "}": -1}.get(_b[_j], 0); _j += 1
                pot = _b[pm.end():_j - 1].strip()
                if "@" in pot or "$" in pot or "always = no" in pot: continue
            out.append(B("if", B("limit", "NOT = { has_technology = %s }" % k, *( [pot] if pot else [] )), "give_technology = { tech = %s message = no }" % k)); n += 1
    return out, n
_AT, _ATN = _all_techs()
EFF.append(B("dtp_all_techs", *_AT, 'log = "DTP GM: all technologies (%d)"' % _ATN))
EFF.append(B("dtp_poi_sync_all", B("every_country", B("limit", "is_ai = no", "OR = { dtp_has_any_perm = yes has_event_chain = dtp_marks_chain }"), "dtp_poi_sync = yes")))
loc("dtp_mk_poi_name", "Отмечено (Debug Toolpack)")
loc("dtp_mk_poi_desc", "Система отмечена в Debug Toolpack. Эту метку видите только вы. Снять отметку — во вкладке «Системы».")
loc("dtp_marks_chain_title", "Отметки ведущего")
loc("dtp_marks_chain_desc", "Системы, отмеченные в Debug Toolpack (видны только вам). Метки обновляются при каждой отметке или снятии.")

# ================================================================ ТРИГГЕРЫ
TRG.append(B("dtp_has_perm", B("OR", "has_country_flag = dtp_host", B("AND", "is_ai = no", "has_country_flag = dtp_perm_$P$"))))
TRG.append(B("dtp_has_any_perm", B("OR", *["dtp_has_perm = { P = %s }" % p for p, _ in PERMS])))
TRG.append(B("dtp_is_host", "has_country_flag = dtp_host"))
TRG.append(B("dtp_force_active", "has_country_flag = dtp_force_mode", "dtp_has_perm = { P = force }"))
TRG.append(B("dtp_military_fleet", B("any_owned_ship", "is_ship_class = shipclass_military")))
for nm, par, tr in [("dtp_tc_has_auth", "A", "has_authority"), ("dtp_tc_has_civic", "C", "has_civic"), ("dtp_tc_has_edict", "E", "has_edict")]:
    TRG.append(B(nm, orchain(lambda k, tr=tr, par=par: B("event_target:dtp_tc_%d" % k, "%s = $%s$" % (tr, par)))))
TRG.append(B("dtp_cl_is", orchain(lambda k: "exists = event_target:dtp_$T$_%d\n" % k + B("event_target:dtp_cl_$J$", "is_same_value = event_target:dtp_$T$_%d" % k))))
TRG.append(B("dtp_tc_ai", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "is_ai = yes"))))
TRG.append(B("dtp_target_country", B("OR", "dtp_listed_country = yes", "is_primitive = yes")))
TRG.append(B("dtp_listed_country", B("OR", "is_country_type = default", "is_country_type = fallen_empire", "is_country_type = awakened_fallen_empire", "is_country_type = dtp_gamemaster")))
for t in ("tc", "rcp", "tp", "tf"):
    TRG.append(B("dtp_has_%s" % t, orchain(lambda k, t=t: "exists = event_target:dtp_%s_%d" % (t, k))))
TRG.append(B("dtp_tr_differs", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "NOT = { is_same_value = event_target:dtp_rcp_%d }" % k))))
for c, (obj, p, n) in UCAT.items():
    tgt = {"c": "tc", "p": "tp", "f": "tf"}[c]
    TRG.append(B("dtp_%s_hasmod" % c, orchain(lambda k, tgt=tgt: B("event_target:dtp_%s_%d" % (tgt, k), "has_modifier = $M$"))))
TRG.append(B("dtp_tp_star", orchain(lambda k: B("event_target:dtp_tp_%d" % k, "is_star = yes"))))
TRG.append(B("dtp_tp_colony", orchain(lambda k: B("event_target:dtp_tp_%d" % k, "is_colony = yes"))))
TRG.append(B("dtp_tp_marked", orchain(lambda k: B("event_target:dtp_tp_%d" % k, B("solar_system", "has_star_flag = dtp_marked")))))
TRG.append(B("dtp_sp_hastrait", orchain(lambda k: B("event_target:dtp_tc_%d" % k, B("owner_species", "has_trait = $T$")))))
TRG.append(B("dtp_tc_human", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "is_ai = no"))))
TRG.append(B("dtp_tc_hasperm", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "has_country_flag = dtp_perm_$P$"))))
TRG.append(B("dtp_tc_hasflag", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "has_country_flag = $F$"))))

# ================================================================ ЭФФЕКТЫ
EFF.append(B("dtp_pidx_ensure", B("if", B("limit", "NOT = { is_variable_set = dtp_pidx }"),
    "set_country_flag = dtp_pidx_self", setv("dtp_pidx", 1),
    B("every_country", B("limit", "is_variable_set = dtp_pidx", "NOT = { has_country_flag = dtp_pidx_self }"),
      B("prev", "change_variable = { which = dtp_pidx value = 1 }")),
    "remove_country_flag = dtp_pidx_self",
    B("if", B("limit", chk("dtp_pidx", MAXP, ">")), setv("dtp_pidx", MAXP)),
    setv("dtp_amount", 1000), setv("dtp_val", 10), setv("dtp_years", 0), setv("dtp_res", 1), setv("dtp_tab", 15), setv("dtp_in", 0), setv("dtp_cpage", 0),
    setv("dtp_cn", 0), setv("dtp_coff", 0), setv("dtp_shn", 1), setv("dtp_shz", 0), setv("dtp_fz", 0), setv("dtp_fn", 0), setv("dtp_shl", 0), setv("dtp_sha", 0), setv("dtp_atr", 0), setv("dtp_amt", 0), setv("dtp_stock", 0), *[setv("dtp_log%s_%d" % (n, k), 0) for n in ("code", "res") for k in range(1, 9)]),
    # 11.1: счётчик отмеченных систем показывается на «Главной» сразу — без него error.log: «Unknown property dtp_mcount»
    B("if", B("limit", "NOT = { is_variable_set = dtp_mcount }"), setv("dtp_mcount", 0))))  # без пустых переменных — чище error.log
# назначение целей (вызывается в области объекта; номер игрока — из from)
for t in ("tc", "rcp", "tp", "tf"):
    EFF.append(B("dtp_set_%s" % t, chain(None, None) if False else "\n".join(
        B("if" if k == 1 else "else_if", B("limit", B("from", chk("dtp_pidx", k))), "save_global_event_target_as = dtp_%s_%d" % (t, k)) for k in range(1, MAXP + 1)),
        B("from", "set_country_flag = dtp_ok_%s" % t),
        # 11.8.2: списки проектов конструктора флота — по новой державе (номер проекта A сбрасывается на «Любой»)
        {"tc": B("from", setv("dtp_fn", 0)) + "\ndtp_ffill_a = yes", "rcp": "dtp_ffill_b = yes"}.get(t, "")))
EFF.append(B("dtp_init_targets", "\n".join(B("if" if k == 1 else "else_if", B("limit", chk("dtp_pidx", k)),
    B("if", B("limit", "NOT = { exists = event_target:dtp_tc_%d }" % k), "save_global_event_target_as = dtp_tc_%d" % k),
    B("if", B("limit", "NOT = { exists = event_target:dtp_rcp_%d }" % k), "save_global_event_target_as = dtp_rcp_%d" % k)) for k in range(1, MAXP + 1))))
# загрузка целей игрока в event targets текущего нажатия: dtp_t, dtp_r, dtp_p, dtp_f, dtp_s
EFF.append(B("dtp_load", "\n".join(B("if" if k == 1 else "else_if", B("limit", B("from", chk("dtp_pidx", k))),
    B("if", B("limit", "exists = event_target:dtp_tc_%d" % k), B("event_target:dtp_tc_%d" % k, "save_event_target_as = dtp_t")),
    B("if", B("limit", "exists = event_target:dtp_rcp_%d" % k), B("event_target:dtp_rcp_%d" % k, "save_event_target_as = dtp_r")),
    B("if", B("limit", "exists = event_target:dtp_tp_%d" % k), B("event_target:dtp_tp_%d" % k, "save_event_target_as = dtp_p", B("solar_system", "save_event_target_as = dtp_s"))),
    B("if", B("limit", "exists = event_target:dtp_tf_%d" % k), B("event_target:dtp_tf_%d" % k, "save_event_target_as = dtp_f"))) for k in range(1, MAXP + 1))))
# журнал (8 строк, актор = From, цель = dtp_t)
def log_effect():
    shift = []
    for k in range(7, 0, -1):
        shift.append(B("event_target:dtp_log%d_actor" % k, "save_global_event_target_as = dtp_log%d_actor" % (k + 1),
                       setv("dtp_logcode_%d" % (k + 1), "dtp_logcode_%d" % k), setv("dtp_logres_%d" % (k + 1), "dtp_logres_%d" % k)))
        shift.append(B("event_target:dtp_log%d_tgt" % k, "save_global_event_target_as = dtp_log%d_tgt" % (k + 1)))
    init = B("if", B("limit", "NOT = { exists = event_target:dtp_log8_actor }"), B("from", *["save_global_event_target_as = dtp_log%d_actor\nsave_global_event_target_as = dtp_log%d_tgt\n%s\n%s"
             % (k, k, setv("dtp_logcode_%d" % k, 0), setv("dtp_logres_%d" % k, 0)) for k in range(1, 9)]))
    return B("dtp_log", init, *shift,
             B("from", "save_global_event_target_as = dtp_log1_actor", setv("dtp_logcode_1", "$CODE$"), setv("dtp_logres_1", "$RES$"),
               setv("dtp_last_code", "$CODE$"), setv("dtp_last_ok", "$RES$")),
             B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", "save_global_event_target_as = dtp_log1_tgt")),
             B("else", B("from", "save_global_event_target_as = dtp_log1_tgt")),
             'log = "DTP | code $CODE$ | result $RES$"')
EFF.append(log_effect())
EFF.append(B("dtp_result", B("hidden_effect", "dtp_log = { CODE = $CODE$ RES = 1 }")))
EFF.append(B("dtp_deny", B("hidden_effect", "dtp_log = { CODE = $CODE$ RES = 0 }")))
EFF.append(B("dtp_fail", B("hidden_effect", "dtp_log = { CODE = $CODE$ RES = 2 }")))
ARMS = ["cr_pre", "cr_unb", "cr_con", "cr_cet", "cr_khan", "gm_kill", "m_tr", "m_free", "pl_tr", "colony_rm", "fl_tr", "fl_del", "mass_fl", "subj", "fed", "war", "m_free2", "bd_clrb", "bd_clrd"]
EFF.append(B("dtp_auto_host", B("if", B("limit", "NOT = { has_global_flag = dtp_host_set }"),
    "remove_global_flag = dtp_auto_pick",
    B("every_country", B("limit", "is_ai = no", "is_country_type = default"),
      B("if", B("limit", "NOT = { has_global_flag = dtp_auto_pick }"), "set_global_flag = dtp_auto_pick", "dtp_make_host = yes",
        'log = "DTP HOST: auto -> first player country"')),
    "remove_global_flag = dtp_auto_pick",
    B("if", B("limit", "has_global_flag = dtp_host_set"), B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.18 }")))))
EFF.append(B("dtp_disarm", B("from", *["remove_country_flag = dtp_arm_%s" % a for a in ARMS])))
# ресурсы
EFF.append(B("dtp_res_do", *[B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_res", i + 1))), "dtp_res_op_$OP$ = { RES = %s }" % k)
                             for i, (k, n, s) in enumerate(RES)]))
cp = setv("dtp_amt", "from.dtp_amount")
EFF.append(B("dtp_res_op_add", B("event_target:dtp_t", cp, "add_resource = { $RES$ = 1 mult = dtp_amt }")))
EFF.append(B("dtp_res_op_sub", B("event_target:dtp_t", cp, "export_resource_stockpile_to_variable = { resource = $RES$ variable = dtp_stock }",
    B("if", B("limit", "check_variable = { which = dtp_amt value > dtp_stock }"), setv("dtp_amt", "dtp_stock")),
    "multiply_variable = { which = dtp_amt value = -1 }", "add_resource = { $RES$ = 1 mult = dtp_amt }")))
EFF.append(B("dtp_res_op_set", B("event_target:dtp_t", cp, "export_resource_stockpile_to_variable = { resource = $RES$ variable = dtp_stock }",
    "subtract_variable = { which = dtp_amt value = dtp_stock }", "add_resource = { $RES$ = 1 mult = dtp_amt }")))
# списки держав (страница по 10) — глобальные строки dtp_cl_1..10
EFF.append(B("dtp_clist", *[B("if", B("limit", "exists = event_target:dtp_cl_%d" % j), "clear_global_event_target = dtp_cl_%d" % j) for j in range(1, 11)],
    B("from", setv("dtp_cn", 0), setv("dtp_coff", "dtp_cpage"), "multiply_variable = { which = dtp_coff value = 10 }"),
    B("every_country", B("limit", "dtp_listed_country = yes"),
      B("from", "change_variable = { which = dtp_cn value = 1 }", setv("dtp_crel", "dtp_cn"), "subtract_variable = { which = dtp_crel value = dtp_coff }"),
      *[B("if", B("limit", B("from", chk("dtp_crel", j))), "save_global_event_target_as = dtp_cl_%d" % j) for j in range(1, 11)]),
    B("from", setv("dtp_cmore", "dtp_cn"), "subtract_variable = { which = dtp_cmore value = dtp_coff }", "subtract_variable = { which = dtp_cmore value = 10 }")))
# ХОСТ
# 11.0: РОЛЬ ГЕЙМ-МАСТЕРА. Держава ведущего получает свой тип dtp_gamemaster (копия обычного, но «неигровой», как у угасших империй):
# Галактическое сообщество её не учитывает (не запускает голосование о создании, не принимает в члены), рост населения выключен.
# Плюс закрытая этика «Гейм-мастер» (её нельзя выбрать при создании державы), огромные бонусы, разведка/шифровка 1000,
# полный обзор сенсорами (правило игры has_full_sensor_range), вся карта и контакт со всеми; войну, гарантии и закрытие границ — нельзя.
# 12.0 (4.6): при абсолютной этике (3 очка — все очки) закрытая этика Гейм-мастера не помещается — её не добавляем
_ABSE = sorted(set(re.findall(r"^(ethic_absolute_\w+)\s*=", open(os.path.join(VC, "ethics", "00_ethics.txt"), encoding="utf-8-sig", errors="ignore").read(), re.M))) if os.path.exists(os.path.join(VC, "ethics", "00_ethics.txt")) else []
_GM_NOABS = ["NOR = { %s }" % " ".join("has_ethic = %s" % e for e in _ABSE)] if _ABSE else []
EFF.append(B("dtp_gm_on", B("if", B("limit", "NOT = { has_country_flag = dtp_gm_role }"),
    "set_country_flag = dtp_gm_role", "set_country_type = dtp_gamemaster",
    B("if", B("limit", "NOT = { has_ethic = ethic_gestalt_consciousness }", *_GM_NOABS), "country_add_ethic = ethic_dtp_gamemaster"),
    "add_modifier = { modifier = dtp_gm_role days = -1 }",
    B("if", B("limit", "is_galactic_community_member = yes"), "remove_from_galactic_community = yes"),
    B("every_owned_planet", B("limit", "has_branch_office = yes"), "close_branch_office = yes"),
    B("every_system", B("prev", "set_visited = prev")),
    B("every_country", B("limit", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"), "establish_communications_no_message = prev",
      "set_closed_borders = { who = prev status = no }", B("prev", "set_closed_borders = { who = prev status = no }")),
    'log = "DTP GM ROLE: on"')))
EFF.append(B("dtp_gm_off", B("if", B("limit", "has_country_flag = dtp_gm_role"),
    "remove_country_flag = dtp_gm_role", "set_country_type = default",
    B("if", B("limit", "has_ethic = ethic_dtp_gamemaster"), "country_remove_ethic = ethic_dtp_gamemaster"),
    "remove_modifier = dtp_gm_role", 'log = "DTP GM ROLE: off"')))
EFF.append(B("dtp_make_host", B("every_country", B("limit", "has_country_flag = dtp_host"), "remove_country_flag = dtp_host", "dtp_gm_off = yes"),
    B("every_country", B("limit", "has_country_flag = dtp_host_seat"), "remove_country_flag = dtp_host_seat"),
    "set_country_flag = dtp_host_seat", "set_country_flag = dtp_host", "set_global_flag = dtp_host_set", "save_global_event_target_as = dtp_host",
    B("if", B("limit", "is_ai = no", "NOT = { has_country_flag = dtp_gm_role }"), "country_event = { id = dtp.19 }")))
# 11.0.7: окно «Роль Гейм-мастера» — только после ЯВНОГО действия игрока (кнопка «Стать ХОСТом», «Назначить», победа в голосовании,
# принятие передачи статуса), а не при автоматическом назначении на старте партии.
GM_OFFER = ""  # 11.0.10: предложение снова шлёт сам dtp_make_host
EFF.append(B("dtp_close_vote", "remove_global_flag = dtp_vote_open",
    B("every_country", B("limit", "has_country_flag = dtp_vote_pending"), "remove_country_flag = dtp_vote_pending")))
# пользовательский каталог событий
fire = []
for c, n, d, t in CATALOG:
    eff = {"country": "event_target:dtp_t = { country_event = { id = dtp.%d } }" % (1000 + c),
           "planet": "event_target:dtp_p = { planet_event = { id = dtp.%d } }" % (1000 + c),
           "fleet": "event_target:dtp_f = { fleet_event = { id = dtp.%d } }" % (1000 + c),
           "all": "every_country = { limit = { is_ai = no } country_event = { id = dtp.%d } }" % (1000 + c),
           "custom": "dtp_custom_fire_%d = yes" % c}[t]
    ok = {"country": "exists = event_target:dtp_t", "planet": "event_target:dtp_p = { exists = owner }", "fleet": "exists = event_target:dtp_f",
          "all": "always = yes", "custom": "dtp_custom_valid_%d = yes" % c}[t]
    fire.append(B("if", B("limit", B("from", chk("dtp_cat", c)), ok), eff, setv("dtp_fired", 1)))
EFF.append(B("dtp_fire_catalog", B("from", "save_global_event_target_as = dtp_last_actor"), setv("dtp_fired", 0), *fire,
             B("if", B("limit", chk("dtp_fired", 1)), "dtp_result = { CODE = 13 }"), B("else", "dtp_fail = { CODE = 13 }")))
for c, n, d, t in CATALOG:
    if n: loc("dtp_cat_%d_name" % c, n); loc("dtp_cat_%d_desc" % c, d)

# ================================================================ ОКНО И КНОПКИ
def need(key, text, trig):
    loc(key, text)
    return "custom_tooltip = { fail_text = %s %s }" % (key, trig)
def need_perm(p):
    return need("dtp_need_perm_%s" % p, "Нужно право «%s» — его выдаёт ХОСТ во вкладке «Доступ»" % dict(PERMS)[p], B("from", "dtp_has_perm = { P = %s }" % p))
N_TC = lambda: need("dtp_need_tc", "Выберите державу: вкладка «Держава» или кнопка в окне планеты/флота", "dtp_has_tc = yes")
N_RCP = lambda: need("dtp_need_rcp", "Выберите получателя: вкладка «Держава» → «Получатель» или кнопка в окне планеты/флота", "dtp_has_rcp = yes")
N_TP = lambda: need("dtp_need_tp", "Выберите планету: откройте окно планеты или звезды и нажмите «Выбрать»", "dtp_has_tp = yes")
N_TF = lambda: need("dtp_need_tf", "Выберите флот: откройте окно флота и нажмите «Выбрать флот»", "dtp_has_tf = yes")
N_FORCE = lambda: need("dtp_need_force", "Нужен принудительный режим (вкладка «Государство»)", B("from", "dtp_force_active = yes"))
N_DIFF = lambda: need("dtp_need_diff", "Держава и получатель совпадают", "dtp_tr_differs = yes")

OPEN = B("from", "has_country_flag = dtp_open")
GMPG_TT = {1: "Монстры, карта и разведка, лидеры, планета и система, судьбы держав, ситуации игры. «Все угрозы…» — левиафаны, чудища и бури в редакторе планеты.",
           2: "Объявления всем игрокам, пакеты поддержки, технологии, восстановление после сбоя.",
           3: "Запрет войн для игроков: на всю галактику или для одной державы, срок, нарушения и санкции.",
           4: "Державы: флот, ресурсы, сила относительно A, порядок по показателю; настройки партии, кризисы конца игры, таймер сессии.",
           5: "Сенат — Галактическое сообщество: кто Хранитель и Император, досрочное голосование, все резолюции, Совет, Силы обороны."}
PF_TT = {"pf_dep": "Добавить случайную залежь ресурса на выбранную планету.", "pf_reroll": "Перегенерировать залежи выбранной планеты.",
         "pf_clear": "Убрать все препятствия (блокираторы) на выбранной планете.", "pf_pmods": "Перегенерировать особенности выбранной планеты.",
         "pf_size_p": "Увеличить размер выбранной планеты на 1.", "pf_size_m": "Уменьшить размер выбранной планеты на 1.",
         "pf_pop": "Добавить население на выбранную колонию.", "pf_terra": "Мгновенно завершить идущее терраформирование выбранной планеты.",
         "fl_rep": "Полностью отремонтировать выбранный флот.", "fl_mrep": "Отремонтировать все флоты державы.",
         "mb_mrefresh": "Перечитать список отмеченных систем.", "cl_prev": "Предыдущая страница списка держав.", "cl_next": "Следующая страница списка держав.",
         "cl_me": "Сделать вашу империю и целью A, и получателем B.", "pl_sys": "Отметить на карте систему выбранной планеты.",
         "pl_sys_x": "Снять отметку с системы выбранной планеты.", "dp_contact": "Установить контакт между A и B.",
         "dp_op_p": "Мнение A о B +100 (затухает со временем).", "dp_op_m": "Мнение A о B −100 (затухает со временем).", "dp_op_0": "Сбросить отношения A и B.",
         "dp_trust": "Доверие A к B +25.", "dp_truce": "Перемирие между A и B, как после войны.", "dp_untruce": "Снять перемирие между A и B.",
         "dp_close": "A закрывает границы для B.", "dp_open": "A открывает границы для B.", "dp_guar": "A гарантирует независимость B.",
         "st_tech": "A получает все технологии, которые есть у B.", "st_trad": "A получает все традиции, которые есть у B.", "st_perk": "A получает перки возвышения, которые есть у B.",
         "st_pol": "Снять откаты смены политик у державы A.", "st_gov": "Снять откат смены правительства у державы A.",
         "st_force_off": "Принудительный режим выключен. Нажмите, чтобы включить: снимаются проверки игры — особые типы планет, класс звезды, этики, правление, война.",
         "hm_f_off": "Выключить принудительный режим — игра снова проверяет ограничения.", "bd_rep": "Починить все повреждённые здания выбранной планеты.",
         "hm_log": "Открыть журнал действий всех игроков.", "hm_sys": "Открыть раздел «Системы» со списком отмеченных систем.",
         "gm_l_xp": "Дать всем лидерам державы A по 1000 опыта.", "ac_solo": "Если вы единственный живой игрок — стать ХОСТом сразу, без голосования.",
         "ac_resign": "Отказаться от статуса ХОСТа: инструменты закроются для всех, пока не будет нового ХОСТа.",
         "um_pg1": "Модификаторы Toolpack: свои бонусы и штрафы с выбранным сроком.", "um_pg2": "Настоящие модификаторы игры: бонусы и штрафы для державы и планеты."}
def auto_tt(name, text):
    """Подсказка по умолчанию для кнопок без своей подсказки — чтобы ни одна кнопка не была «немой»."""
    t = re.sub(r"§.", "", text or "").strip()
    m = re.match(r"tab(\d+)(_on)?$", name)
    if m and int(m.group(1)) in TABD_FULL: return ("Открыт раздел «%s». %s" if m.group(2) else "Открыть раздел «%s». %s") % (t, TABD_FULL[int(m.group(1))])
    m = re.match(r"gm_pg(\d)(_on)?$", name)
    if m: return "Страница «%s»: %s" % (t, GMPG_TT[int(m.group(1))])
    if name in PF_TT: return PF_TT[name]
    if re.match(r"r\d+_on$", name): return "Выбран ресурс «%s» — кнопки ниже действуют на него." % t
    if re.match(r"r\d+$", name): return "Выбрать ресурс «%s»: кнопки ниже будут добавлять, вычитать или задавать именно его." % t
    if name.startswith("hm_rr_"): return "Повторить последнее действие с ресурсом для державы A с тем же числом, что в прошлый раз."
    if re.match(r"eth_5_", name): return "Добавить державе A этику «%s» (принудительный режим, игра может снять несовместимое)." % t[2:]
    if re.match(r"eth_7_", name): return "Добавить державе A фанатичную этику «%s» (принудительный режим)." % t[3:]
    if re.match(r"eth_9_", name): return "Убрать у державы A этику «%s» — обычную и фанатичную (принудительный режим)." % t[2:]
    if re.match(r"cl\d+_t(_on)?$", name): return "Эта держава — цель A." if name.endswith("_on") else "Сделать эту державу целью A: на неё будут действовать инструменты."
    if re.match(r"cl\d+_r(_on)?$", name): return "Эта держава — получатель B." if name.endswith("_on") else "Сделать эту державу получателем B: ей передаются планеты, флоты и системы."
    if re.match(r"ml\d+_x$", name): return "Снять отметку с этой системы."
    if name.endswith("_ok_x"): return "Отменить — ничего не менять."
    if name.endswith("_ok") or re.search(r"_ok$", name): return "Подтвердить и выполнить действие, указанное на кнопке. «Отмена» справа — ничего не менять."
    if re.match(r"um_pg\d_on$", name): return "Открыта эта страница модификаторов."
    if name.startswith("tr_trait_"): return "Добавить виду державы A признак «%s»." % t.lstrip("+ ")
    if name.startswith("cit_"): return "Установить основному виду державы A: «%s»." % t
    if name.startswith("sr_living_standard_"): return "Уровень жизни основного вида державы A: «%s»." % t
    if name.startswith("sr_military_service_"): return "Военная служба основного вида державы A: «%s»." % t
    if name.startswith("sr_slavery_"): return "Вид рабства для основного вида державы A: «%s»." % t
    if name.startswith("sr_purge_"): return "Вид чистки для основного вида державы A: «%s»." % t
    if name.startswith("au_auth_") and name.endswith("_on"): return "Это текущая форма правления державы A."
    if name.startswith("ed_") and name.endswith("_on"): return "Этот указ сейчас действует у державы A."
    if re.match(r"(kp|kq|gr_k|gr_q)\d$", name): return "Цифра %s. На клавиатуре: %s (ряд над буквами) или Alt+%s." % (t, t, t)
    return None
# Кнопки, которые действуют ТОЛЬКО на живых игроков (ИИ не трогают) — в подсказке отдельная строка об этом.
HUMANS_NOTE = {k: "dtp_note_humans" for k in ("ri_all", "res_all", "go_pack_all", "go_rep_all", "go_truce", "go_contact", "go_open", "go_relmax", "sb_refresh", "go_t_finall", "go_t_allpl", "se_join")}
HUMANS_NOTE.update({k: "dtp_note_pvp" for k in ("gr_onv", "gr_on0", "gr_off", "gr_p_np", "gr_p_prot", "gr_p_clr")})
def button(name, text, x, y, w, h=30, potential="", allow="", effect="", tt=None, sprite="GFX_dtp_btn", label=False, font="cg_16b", where="main", shortcut=None):
    key = "dtp_b_%s" % name
    if tt is None and not label: tt = auto_tt(name, text)
    if tt and name in HUMANS_NOTE: tt = tt + "\\n\\n$%s$" % HUMANS_NOTE[name]
    if where == "main":                      # всё окно видно только у игрока, открывшего его
        potential = OPEN + ("\n" + potential if potential else "")
    loc(key, text)
    tkey = loc(key + "_tt", tt) if tt else None
    # 10.7.6: у каждой кнопки своя подсказка (tt); автоматический разбор эффекта игрой показывал служебное
    # («Устанавливает переменную dtp_tab…») — эффект целиком скрыт от подсказки, работает так же.
    # 12.1.6: кнопка открывает другое окно (редактор держав / планеты) — свой стиль «окно»: синий цвет и значок окна справа,
    # чтобы не путать с обычным действием (скриншот: «Все резолюции…» выглядела как соседние команды)
    if where == "main" and not label and sprite == "GFX_dtp_btn_go" and re.search(r"id = dtp\.199[56] ", effect): sprite = "GFX_dtp_btn_win"
    if effect.strip(): effect = effect + "\n" + B("from", "dtp_vsync = yes")      # 11.5: цель открытого редактора — общая (см. dtp_vsync)
    BTN.append(B(key, B("potential", potential or "always = yes"), B("allow", allow or "always = yes"), B("effect", B("hidden_effect", effect) if effect.strip() else effect)))
    GUI.append(dict(key=key, x=x, y=y, w=w, h=h, sprite=sprite, tt=tkey, label=label, font=font, where=where, shortcut=shortcut))
    META.append(dict(key=key, x=x, y=y, w=w, h=h, sprite=sprite, text=text, pot=potential or "", label=label, where=where, font=font))
    return key
def lab(name, text, x, y, w, potential="", h=24, where="main", font="cg_16b"):
    return button(name, text, x, y, w, h, potential=potential, sprite="GFX_dtp_label", label=True, where=where, font=font)

INIT = B("from", "dtp_pidx_ensure = yes", "dtp_init_targets = yes", "dtp_host_check = yes")
# 11.2.6: на старте ХОСТ назначается через день игры (dtp.1251) — пока игра на паузе, первые нажатия давали «ОТКАЗАНО».
# Теперь любое нажатие в DTP сразу назначает ХОСТа, если его ещё нет (то же правило: первая держава игроков).
EFF.append(B("dtp_host_check", B("if", B("limit", "NOT = { has_global_flag = dtp_host_set }", "NOT = { any_country = { has_country_flag = dtp_host_seat } }"), "dtp_auto_host = yes")))
# открыть «Редактор держав и вида» на нужном разделе
def ED_OPEN_AT(tab=None, cat=1):
    # 11.9: редактор — отдельное окно-событие (dtp.1995): кнопки редактора существуют только пока окно открыто (FPS)
    return B("from", "dtp_pidx_ensure = yes", "dtp_init_targets = yes", "dtp_host_check = yes") + "\n" + B("from", "set_country_flag = dtp_ed_open", "remove_country_flag = dtp_open",
        *([setv("dtp_edtab", tab), setv("dtp_edcat", cat), setv("dtp_edpg", 1)] if tab else
          [B("if", B("limit", "NOT = { is_variable_set = dtp_edtab }"), setv("dtp_edtab", 1), setv("dtp_edcat", 1), setv("dtp_edpg", 1))]),
        "country_event = { id = dtp.1995 scopes = { from = this } }")      # 11.9.9: событие — последним (dtp.1995 открывает окно вкладки dtp_edtab)
# 11.3: открыть «Редактор планеты и системы» (на нужном разделе); второй редактор при этом закрывается
def PE_OPEN_AT(tab=None, cat=1, reuse=False):
    """reuse — кнопка в окне планеты: если окно редактора планеты уже открыто, только меняем планету (без второго окна)."""
    # 11.9.9: событие — последним (dtp.1996 открывает окно вкладки dtp_petab); «было ли окно открыто» запоминается до установки флага
    pre = B("if", B("limit", "NOT = { has_country_flag = dtp_pe_open }"), "set_country_flag = dtp_pe_fire") if reuse else ""
    fire = B("if", B("limit", "has_country_flag = dtp_pe_fire"), "remove_country_flag = dtp_pe_fire", "country_event = { id = dtp.1996 scopes = { from = this } }") if reuse else "country_event = { id = dtp.1996 scopes = { from = this } }"
    return B("from", "dtp_pidx_ensure = yes", "dtp_init_targets = yes", "dtp_host_check = yes") + "\n" + B("from", pre, "set_country_flag = dtp_pe_open", "remove_country_flag = dtp_open",
        *([setv("dtp_petab", tab), setv("dtp_pecat", cat), setv("dtp_pepg", 1)] if tab else
          [B("if", B("limit", "NOT = { is_variable_set = dtp_petab }"), setv("dtp_petab", 1), setv("dtp_pecat", 1), setv("dtp_pepg", 1))]), fire)
def act(p, body, code, need_load=True):
    """Тело действия: загрузка целей, проверка прав и наличия целей В МОМЕНТ выполнения, журнал.
    Если выбранная цель исчезла (планета уничтожена, флот погиб, держава пала) — «НЕ ВЫПОЛНЕНО», а не ложное «ГОТОВО»."""
    used = sorted(set(re.findall(r"event_target:(dtp_[ptrfs]|dtp_lv)\b", body))) if need_load else []     # 11.7: dtp_lv — лидер в редакторе держав
    # расчёты на переменных прячем от подсказки: игра просчитывает её при наведении мыши, когда переменные ещё не заданы
    # (error.log: «Variable … is not set»), и выводит служебные строки «Устанавливает переменную …»
    if re.search(r"\b(set_variable|change_variable|multiply_variable|divide_variable|export_trigger_value_to_variable|dtp_res_do|while)\b", body):
        body = B("hidden_effect", body)
    ok = B("if", B("limit", *["exists = event_target:%s" % u for u in used]), body, "dtp_result = { CODE = %d }" % code) + "\n" + \
         B("else", "dtp_fail = { CODE = %d }" % code) if used else body + "\ndtp_result = { CODE = %d }" % code
    return "\n".join([B("hidden_effect", INIT, "dtp_load = yes" if need_load else "", "dtp_disarm = yes"),
        B("if", B("limit", B("from", "dtp_has_perm = { P = %s }" % p)), ok),
        B("else", "dtp_deny = { CODE = %d }" % code)])

W, H = 1100, 720                # окно 8.0: навигация · раздел (цель сверху, инструменты, итог снизу) · параметры
NX, NW = 12, 196                # навигация
CX0, CWF = 222, 866             # рабочая область во всю ширину
CWN = 596                       # ширина, когда справа открыта панель параметров
PX, PW = 832, 256               # панель параметров (только в разделах с числами)
NUMTABS = (3, 4, 15)
CX, CY, CW, ROW = CX0, 176, CWF, 36
BAR_Y = H - 58                  # строка итога
def area(t):
    """Ширина рабочей области раздела: уже, если справа панель параметров."""
    global CX, CW
    CX, CW = CX0, (CWN if t in NUMTABS else CWF)
def grid(i, cols=3, gap=6, row0=0, w=None):
    w = w or (CW - gap * (cols - 1)) // cols
    return CX + (i % cols) * (w + gap), CY + (row0 + i // cols) * ROW, w
def T(t, extra=""):
    return B("from", chk("dtp_tab", t)) + ("\n" + extra if extra else "")
def per_k_label(name, fmt, x, y, w, pot_extra="", none_text=None, tgt=None, font="cg_16b", h=24):
    """Надпись с именем глобальной цели игрока: 16 вариантов, видим только свой."""
    for k in range(1, MAXP + 1):
        lab("%s_%d" % (name, k), fmt.replace("#", str(k)), x, y, w, font=font, h=h,
            potential=B("from", chk("dtp_pidx", k)) + ("\nexists = event_target:%s_%d" % (tgt, k) if tgt else "") + ("\n" + pot_extra if pot_extra else ""))
        if none_text and tgt:
            lab("%s_%d_x" % (name, k), none_text, x, y, w, font=font, h=h,
                potential=B("from", chk("dtp_pidx", k)) + "\nNOT = { exists = event_target:%s_%d }" % (tgt, k) + ("\n" + pot_extra if pot_extra else ""))
def TS(tabs, extra=""):
    """Видимость в нескольких разделах."""
    return B("from", B("OR", *[chk("dtp_tab", t) for t in tabs])) + ("\n" + extra if extra else "")

# ---------- шапка (координаты внутри перетаскиваемого окна)
button("bg", "", 0, 0, W, H, sprite="GFX_dtp_panel", label=True)
HW, HH = 210, 52                            # ручка перетаскивания со значком
# 10.8.2: значок и ручка Debug Toolpack видны только тем, у кого есть доступ (ХОСТ или права от ХОСТа),
# а пока живого ХОСТа нет — всем живым игрокам (чтобы кто-то мог им стать). Фон окна-ручки прозрачный,
# сама картинка ручки — кнопка-надпись с условием; под ней 10 px прозрачной полосы — за неё окно тоже тянется.
ACC = B("from", B("OR", "dtp_has_any_perm = yes", B("AND", "is_ai = no", "has_country_flag = dtp_host_seat", "NOT = { any_country = { has_country_flag = dtp_host is_ai = no } }"), B("AND", "is_ai = no", "count_country = { limit = { is_ai = no } count = 1 }")))
HDRAG = 0
button("handle_img", "", 0, 0, HW, HH, where="handle", sprite="GFX_dtp_handle", label=True, potential=ACC)
GUI[-1]["passthru"] = True                     # 11.6: значок DTP тянут за плашку (клик проходит к перетаскиваемому корню)
button("toggle", "", HW - 50, 2, 48, 48, where="handle", sprite="GFX_dtp_toggle", potential=ACC,
       effect=INIT + "\n" + B("from", B("if", B("limit", "has_country_flag = dtp_open"), "remove_country_flag = dtp_open"),
                               B("else", "set_country_flag = dtp_open")),
       tt="Debug Toolpack: открыть или закрыть окно.")
# ---------- точки на карте: проверка, какой объект игра даёт кнопкам в значках карты
# (в значке звезды — только империю игрока; проверяем остальные значки: станции, флоты, планеты, мегасооружения...)
MP_TT = "Точки на карте. Включите и посмотрите на галактическую карту: на значках станций, флотов, планет и т. п. появятся метки с названием. Клик по метке пытается отметить систему этого объекта."
# Проверено в 3.7 (game.log): во ВСЕХ значках карты (звезда, флоты, планеты...) игра даёт кнопке только империю игрока,
# а не объект. Поэтому кнопок в значках карты нет; список оставлен пустым для истории.
MAP_ICONS = []   # 4.5.2, game.log 22.10: «DTP MAPCLICK | this=from=root=держава игрока» — система кнопке недоступна
TOG = B("if", B("limit", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes") + "\n" + B("else", "dtp_mark_sys = yes")
# 10.7: значок системы на большой карте. Если игра даёт кнопке систему — серая/красная точка, клик ставит/снимает отметку.
# Если даёт только державу игрока (так было в 3.7) — жёлтый «?»: кнопка сама показывает, что клик по карте не работает.
MAPON = "has_global_flag = dtp_graymode"
MCLICK = "\n".join(['log = "DTP MAPCLICK | this=[This.GetName] | from=[From.GetName] | root=[Root.GetName]"',
    B("if", B("limit", "is_scope_type = galactic_object"), TOG, 'log = "DTP MAPCLICK -> system toggled"'),
    B("else", 'log = "DTP MAPCLICK -> not a system (engine gives country)"')])
if MAP_ICONS: button("mp_off", "", -112, 10, 22, 22, where="map:star_mapicon", sprite="GFX_dtp_dot_off", potential=MAPON + "\nis_scope_type = galactic_object\nNOT = { has_star_flag = dtp_marked }",
       effect=MCLICK, tt="Debug Toolpack: [This.GetName] — не отмечена. Клик — отметить.")
if MAP_ICONS: button("mp_on", "", -112, 10, 22, 22, where="map:star_mapicon", sprite="GFX_dtp_dot_on", potential=MAPON + "\nis_scope_type = galactic_object\nhas_star_flag = dtp_marked",
       effect=MCLICK, tt="Debug Toolpack: [This.GetName] — отмечена. Клик — снять отметку.")
if MAP_ICONS: button("mp_q", "§Y?§!", -112, 10, 22, 22, where="map:star_mapicon", sprite="GFX_dtp_field", potential=MAPON + "\nNOT = { is_scope_type = galactic_object }",
       effect=MCLICK, tt="Debug Toolpack: игра не передаёт этой кнопке систему, поэтому отмечать кликом по карте нельзя. Отмечайте через окно звезды или планеты (Alt+M). Пришлите автору game.log (строки DTP MAPCLICK).")

# ======================================================================= КОМПОЗИЦИЯ 8.0
# [заголовок окна                                                               ]
# [навигация] [НАЗВАНИЕ РАЗДЕЛА                                  ] [параметры: число,]
# [ разделы ] [карточка цели: имя крупно · владелец · «Сменить»   ] [ срок — только в  ]
# [ со      ] [группы инструментов: заголовок + крупные кнопки    ] [ Ресурсах, Модифи-]
# [ значками] [строка итога (ГОТОВО / ОТКАЗАНО / НЕ ВЫПОЛНЕНО)    ] [ каторах, Главной ]
button("nav_bg", "", 8, 52, NW + 8, H - 60, sprite="GFX_dtp_band", label=True)
CARD_SLOT = len(GUI)                                # сюда вставляются линии-разделители групп (под кнопками)
button("decor", "", W - 196, 6, 180, 90, sprite="GFX_dtp_decor", label=True)
button("logo", "", 16, 12, 30, 30, sprite="GFX_dtp_logo", label=True)
lab("title", "DEBUG TOOLPACK", 54, 12, 290, h=30, font="large_title_font")   # 12.1.6: 240 мало для шрифта UIOD ("DEBUG TOOLPA")
lab("ver", "§g%s§!" % VERSION, 350, 18, 70)
lab("role_h", "§Y« ХОСТ »§!", 425, 18, 120, potential=B("from", "dtp_is_host = yes"))
lab("role_p", "§Gдоступ по правам ХОСТа§!", 425, 18, 220, potential=B("from", "NOT = { dtp_is_host = yes }\ndtp_has_any_perm = yes"))
lab("role_n", "§Rнет доступа — раздел «Доступ»§!", 425, 18, 280, potential=B("from", "NOT = { dtp_has_any_perm = yes }"))
lab("mode_f", "§R!! ПРИНУДИТЕЛЬНЫЙ РЕЖИМ !!§!", 660, 18, 240, potential=B("from", "dtp_force_active = yes"))

# ---------------- навигация
NAV = [("ГЛАВНОЕ", [15, 16]), ("ЦЕЛИ", [2, 1]), ("ЭКОНОМИКА", [3, 4]), ("МИРЫ", [5, 6]), ("ДЕРЖАВА", [8, 7]), ("СЛУЖЕБНОЕ", [11, 12])]
TABD = {16: "для ведущего",
        15: "цель, разделы, быстрые действия",
        1: "отметки и действия над отмеченными",
        2: "A — над кем действуем, B — кому передаём",
        3: "склад державы A",
        4: "бонусы и штрафы",
        5: "редактор планеты и системы",
        6: "ремонт, перенос, передача, создание",
        7: "отношения и договоры A и B",
        8: "редактор, технологии, указы",
        9: "признаки и права вида A",
        10: "события для цели или всех",
        11: "ХОСТ и права игроков",
        12: "последние действия",
        13: "правление, модели, указы",
        14: "районы и здания планеты"}
for _t in (9, 13, 14): TABD.pop(_t, None)          # 11.2.6: «Расы» и «Правление» — в «Государстве» и редакторе
tren("§gредактор, технологии, указы§!", "§geditor, technologies, edicts§!")
tren("Открыт раздел «Государство». Редактор держав и вида (этики, правление, цивики, традиции, перки, политика, вид, облик, модификаторы), технологии, указы, откаты, принудительный режим.", "The State section is open. The Empire & Species Editor (ethics, authority, civics, traditions, perks, policies, species, look, modifiers), technologies, edicts, cooldowns, force mode.")
tren("Открыть раздел «Государство». Редактор держав и вида (этики, правление, цивики, традиции, перки, политика, вид, облик, модификаторы), технологии, указы, откаты, принудительный режим.", "Open the State section. The Empire & Species Editor (ethics, authority, civics, traditions, perks, policies, species, look, modifiers), technologies, edicts, cooldowns, force mode.")
tren("§gредактор планеты и системы§!", "§gplanet & system editor§!")
tren("Открыт раздел «Планета». Редактор планеты и системы: тип, размер, звезда, залежи, районы, зоны, здания, аномалии, раскопки, специализация, природа, население.", "The Planet section is open. The Planet & System Editor: type, size, star, deposits, districts, zones, buildings, anomalies, dig sites, designation, features, population.")
tren("Открыть раздел «Планета». Редактор планеты и системы: тип, размер, звезда, залежи, районы, зоны, здания, аномалии, раскопки, специализация, природа, население.", "Open the Planet section. The Planet & System Editor: type, size, star, deposits, districts, zones, buildings, anomalies, dig sites, designation, features, population.")
TN = {t: n for t, n, p in TABS}
TABD_FULL = {1: "Отметки систем на карте, список отмеченных, передача, освобождение и претензии.", 2: "Выбор державы A и получателя B для всех инструментов.",
             3: "Ресурсы державы A: добавить, вычесть, задать запас, доход каждый месяц на срок.", 4: "Бонусы и штрафы: свои модификаторы Toolpack и настоящие модификаторы игры.",
             5: "Редактор планеты и системы: тип, размер, звезда, залежи, районы, зоны, здания, аномалии, раскопки, специализация, природа, население.", 6: "Выбранный флот: ремонт, перемещение, передача, удаление, новые флоты.",
             7: "Дипломатия между A и B: отношения, договоры, перемирие, война, вассалитет.", 8: "Редактор держав и вида (этики, правление, цивики, традиции, перки, политика, вид, облик, модификаторы), технологии, указы, откаты, принудительный режим.",
             9: "Вид державы A: признаки и права.", 10: "Настоящие события игры и свои события для цели или для всех.",
             11: "ХОСТ, голосование за ХОСТа и права игроков.", 12: "Журнал действий всех игроков и самопроверки мода.",
             13: "Правление державы A: форма правления, цивики, политики, уровень жизни, рабство.", 14: "Районы и здания выбранной планеты.",
             15: "Быстрые действия, число, принудительный режим.", 16: "Инструменты ведущего: угрозы, объявления, правила партии, сводка, кризисы."}
y = 58
for _gi, (grp, ids) in enumerate(NAV):
    lab("nav_g%d" % _gi, "§g%s§!" % grp, NX + 10, y, 170, h=18)
    y += 19
    for t in ids:
        button("tab%d_on" % t, TN[t], NX, y, NW, 30, potential=B("from", chk("dtp_tab", t)), sprite="GFX_dtp_nav%d_on" % t)
        eff = INIT + "\n" + B("from", setv("dtp_tab", t)) + "\ndtp_disarm = yes" + ("\ndtp_mlist = yes" if t in (1, 15) else "") + ("\ndtp_clist = yes" if t == 2 else "")
        button("tab%d" % t, TN[t], NX, y, NW, 30, potential=B("from", "NOT = { %s }" % chk("dtp_tab", t)), effect=eff, sprite="GFX_dtp_nav%d" % t)
        y += 32
    y += 3

# ---------------- заголовок раздела
for t, d in TABD.items():
    cw = CWN if t in NUMTABS else CWF
    # 11.1: шапка раздела — картинка-баннер со значком раздела (art3.py: GFX_dtp_banner_<раздел>)
    button("tta%d" % t, "", CX0, 50, cw, 40, sprite="GFX_dtp_banner_%d" % t, label=True, potential=T(t))
    lab("tt%d" % t, TN[t].upper(), CX0 + 50, 54, 240, potential=T(t), h=30, font="large_title_font")
    if t != 4:
        if t != 16:                     # 11.8.2: у «Мастера игры» справа кнопки страниц — подзаголовок не помещался (70 px)
            lab("ts%d" % t, "§g%s§!" % d, CX0 + 290, 60, cw - 290, potential=T(t), h=22)

# ---------------- карточка цели: кого изменят инструменты раздела
GOTO = lambda t: INIT + "\n" + B("from", setv("dtp_tab", t)) + "\ndtp_disarm = yes" + ("\ndtp_clist = yes" if t == 2 else "")
CARD_Y, CARD_H = 92, 70
def tcard(tabs, cw):
    button("tcard_%d" % cw, "", CX0, CARD_Y, cw, CARD_H, sprite="GFX_dtp_card", label=True, potential=TS(tabs))
A_TABS = [2, 3, 4, 8, 11, 12, 15, 16, 7]          # 11.2.6: разделов 9 и 13 больше нет   # главная цель — держава A
B_TABS = [2, 7, 1, 5, 6, 16]                          # нужен ещё получатель B
P_TABS = [5]; F_TABS = [6]; S_TABS = [1]
for cw in (CWF, CWN):
    tabs = [t for t in set(A_TABS + P_TABS + F_TABS + S_TABS) if (t in NUMTABS) == (cw == CWN)]
    if tabs: tcard(tabs, cw)
def a_block(tabs, x, w, suffix):
    button("ca_badge" + suffix, "", x + 12, CARD_Y + 22, 28, 28, sprite="GFX_dtp_badge_a", label=True, potential=TS(tabs))
    per_k_label("ca_name" + suffix, "§Y[dtp_tc_#.GetName]§!", x + 48, CARD_Y + 8, w - 220, pot_extra=TS(tabs), none_text="§gДержава не выбрана§!", tgt="dtp_tc", font="malgun_goth_24", h=32)
    # 11.1: под именем — вид и форма правления (флаг державы игра в текст подставлять не умеет)
    if w > 600:
        per_k_label("ca_role" + suffix, "§gдержава A ·§! [dtp_tc_#.GetSpeciesName] §g·§! [dtp_tc_#.GetGovernmentName]", x + 48, CARD_Y + 42, w - 220,
                    pot_extra=TS(tabs), none_text="§gдержава A — на неё подействуют инструменты§!", tgt="dtp_tc", h=20)
    else:
        per_k_label("ca_role" + suffix, "§gдержава A ·§! [dtp_tc_#.GetSpeciesName]", x + 48, CARD_Y + 42, w - 220,
                    pot_extra=TS(tabs), none_text=tren("§gдержава A — цель инструментов§!", "§gempire A - the tools' target§!"), tgt="dtp_tc", h=20)   # 11.8.2: узкая карточка
    button("ca_me" + suffix, "Я", x + w - 166, CARD_Y + 20, 50, 32, potential=TS(tabs), sprite="GFX_dtp_btn_key",
           effect=INIT + "\n" + B("from", "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }", tt="A = ваша империя")
    button("ca_chg" + suffix, "Сменить →", x + w - 110, CARD_Y + 20, 100, 32, potential=TS(tabs), sprite="GFX_dtp_btn_go",
           effect=GOTO(2), tt="Открыть список держав и выбрать A")
def b_block(tabs, x, w, suffix):
    button("cb_badge" + suffix, "", x + 12, CARD_Y + 22, 28, 28, sprite="GFX_dtp_badge_b", label=True, potential=TS(tabs))
    per_k_label("cb_name" + suffix, "§B[dtp_rcp_#.GetName]§!", x + 48, CARD_Y + 10, w - 170, pot_extra=TS(tabs), none_text="§gПолучатель не выбран§!", tgt="dtp_rcp")
    lab("cb_role" + suffix, "§gполучатель B — кому передаём§!", x + 48, CARD_Y + 38, w - 170, potential=TS(tabs), h=20)
    button("cb_chg" + suffix, "Сменить →", x + w - 110, CARD_Y + 20, 100, 32, potential=TS(tabs), effect=GOTO(2), tt="Открыть список держав и выбрать B")
# держава A: на всю карточку там, где B не нужен; в половину — где нужен
a_full = [t for t in A_TABS if t not in B_TABS]
for cw in (CWF, CWN):
    tabs = [t for t in a_full if (t in NUMTABS) == (cw == CWN)]
    if tabs: a_block(tabs, CX0, cw, "_f%d" % cw)
a_half = [t for t in A_TABS if t in B_TABS]                 # 2, 7, 16
a_block(a_half, CX0, CWF // 2, "_h")
b_block([2, 7, 1, 5, 6, 16], CX0 + CWF // 2, CWF // 2, "_h")
# планета
pt = P_TABS
button("cp_badge", "", CX0 + 12, CARD_Y + 21, 30, 30, sprite="GFX_dtp_ico5", label=True, potential=TS(pt))
per_k_label("cp_name", "§Y[dtp_tp_#.GetName]§!", CX0 + 50, CARD_Y + 8, 360, pot_extra=TS(pt), none_text="§gПланета не выбрана§!", tgt="dtp_tp", font="malgun_goth_24", h=32)
for k in range(1, MAXP + 1):                       # владелец есть не у каждой планеты — два варианта надписи
    base = B("from", chk("dtp_pidx", k)) + "\nexists = event_target:dtp_tp_%d\n" % k + TS(pt)
    # 11.1.4: тип объекта (например «Токсичный мир», «Звезда класса K») — видно, что именно выбрано
    lab("cp_sub_%d" % k, "§Y[dtp_tp_%d.GetClassName]§! §g· [dtp_tp_%d.System.GetName] ·§! [dtp_tp_%d.Owner.GetName]" % (k, k, k), CX0 + 50, CARD_Y + 42, 380,
        potential=base + "\n" + B("event_target:dtp_tp_%d" % k, "exists = owner"))
    lab("cp_sub_%d_n" % k, "§Y[dtp_tp_%d.GetClassName]§! §g· [dtp_tp_%d.System.GetName] · без владельца§!" % (k, k), CX0 + 50, CARD_Y + 42, 380,
        potential=base + "\n" + B("event_target:dtp_tp_%d" % k, "NOT = { exists = owner }"))
    lab("cp_sub_%d_x" % k, "§gоткройте окно планеты или звезды → «Выбрать»§!", CX0 + 50, CARD_Y + 42, 380,
        potential=B("from", chk("dtp_pidx", k)) + "\nNOT = { exists = event_target:dtp_tp_%d }\n" % k + TS(pt))
# флот
button("cf_badge", "", CX0 + 12, CARD_Y + 21, 30, 30, sprite="GFX_dtp_ico6", label=True, potential=TS(F_TABS))
per_k_label("cf_name", "§Y[dtp_tf_#.GetName]§!", CX0 + 50, CARD_Y + 8, 360, pot_extra=TS(F_TABS), none_text="§gФлот не выбран§!", tgt="dtp_tf", font="malgun_goth_24", h=32)
per_k_label("cf_sub", "§gвладелец§! [dtp_tf_#.Owner.GetName]", CX0 + 50, CARD_Y + 42, 380, pot_extra=TS(F_TABS), none_text="§gоткройте окно флота → «Выбрать флот»§!", tgt="dtp_tf")
# системы
button("cs_badge", "", CX0 + 12, CARD_Y + 21, 30, 30, sprite="GFX_dtp_ico1", label=True, potential=TS(S_TABS))
lab("cs_name", "§YОтмечено систем: [From.dtp_mcount]§!", CX0 + 50, CARD_Y + 8, 380, potential=TS(S_TABS), h=32, font="malgun_goth_24")
lab("cs_sub", "§gотметить: окно планеты, звезды или станции → Alt+M§!", CX0 + 50, CARD_Y + 42, 380, potential=TS(S_TABS), h=20)
# планета в разделе «Постройки» на всю ширину; в «Планете» и «Флоте» справа — получатель B
# ---------------- панель параметров (Ресурсы, Модификаторы, Главная)
PP = TS(NUMTABS)
button("card_num", "", PX, 52, PW, 330, sprite="GFX_dtp_card", label=True, potential=PP)
lab("i_num", "§YЧИСЛО§!  §gколичество и значение§!", PX + 12, 60, PW - 24, h=22, potential=PP)
button("in", "  §Y[From.dtp_in]§!", PX + 10, 86, PW - 20, 40, sprite="GFX_dtp_field", label=True, font="malgun_goth_24", potential=PP,
       tt="Количество ресурса и значение модификатора. Печатайте цифры на клавиатуре (ряд над буквами): Backspace — стереть, Delete — очистить, «-» на NumPad — знак.")
SYNC = "\n".join([setv("dtp_val", "dtp_in"), setv("dtp_amount", "dtp_in"),
                  B("if", B("limit", chk("dtp_amount", 0, "<")), "multiply_variable = { which = dtp_amount value = -1 }")])
CAP = B("if", B("limit", chk("dtp_in", 999999999, ">")), setv("dtp_in", 999999999)) + "\n" + B("if", B("limit", chk("dtp_in", -999999999, "<")), setv("dtp_in", -999999999))
KW, KH = 74, 32
# 11.2.4: кнопка «−» (а не «±»): число становится отрицательным; нажатая при нуле — следующие цифры набираются со знаком минус
KNEG = B("OR", chk("dtp_in", 0, "<"), B("AND", chk("dtp_in", 0), "has_country_flag = dtp_kneg"))
KMINUS = "\n".join(["set_country_flag = dtp_kneg", B("if", B("limit", chk("dtp_in", 0, ">")), "multiply_variable = { which = dtp_in value = -1 }")])
KMINUS_TT = tren("Минус: число станет отрицательным (для модификаторов — штраф). Если число ещё 0 — следующие цифры наберутся с минусом. Вернуть плюс — «C» (очистить).",
                 "Minus: the number becomes negative (for modifiers — a penalty). If the number is still 0, the next digits are typed as negative. Back to plus — 'C' (clear).")
def kx(c): return PX + 12 + c * (KW + 6)
for i, d in enumerate([7, 8, 9, 4, 5, 6, 1, 2, 3, 0]):
    digit = "\n".join([B("if", B("limit", KNEG), "multiply_variable = { which = dtp_in value = 10 }", "change_variable = { which = dtp_in value = %d }" % (-d)),
                       B("else", "multiply_variable = { which = dtp_in value = 10 }", "change_variable = { which = dtp_in value = %d }" % d)])
    c, r = (i % 3, i // 3) if d != 0 else (1, 3)
    KON = PP + "\n" + B("from", "NOT = { has_country_flag = dtp_kbd_off }")
    KOFF = PP + "\n" + B("from", "has_country_flag = dtp_kbd_off")
    # цифры ряда над буквами — только пока включён «ввод с клавиатуры» (иначе срабатывают и горячие клавиши игры)
    button("kp%d" % i, str(d), kx(c), 136 + r * 38, KW, KH, shortcut=str(d), effect=B("from", digit, CAP, SYNC), sprite="GFX_dtp_btn_key", potential=KON)
    button("kq%d" % i, str(d), kx(c), 136 + r * 38, KW, KH, effect=B("from", digit, CAP, SYNC), sprite="GFX_dtp_btn_key", potential=KOFF)
    # Alt+цифра работает всегда (у игры таких горячих клавиш нет) и пробные имена клавиш NumPad
    button("ka%d" % i, "", kx(c), 136 + r * 38, 1, 1, shortcut="alt+%d" % d, effect=B("from", digit, CAP, SYNC), sprite="GFX_dtp_label", label=True, potential=PP)
button("kp_neg", "−", kx(0), 136 + 3 * 38, KW, KH, shortcut="KP_MINUS", effect=B("from", KMINUS, SYNC), sprite="GFX_dtp_btn_key", potential=PP, tt=KMINUS_TT)
button("kp_000", "000", kx(2), 136 + 3 * 38, KW, KH, effect=B("from", "multiply_variable = { which = dtp_in value = 1000 }", CAP, SYNC), sprite="GFX_dtp_btn_key", potential=PP, tt="Умножить на 1000")
button("kp_bs", "← Стереть", kx(0), 288, KW * 2 + 6, KH, shortcut="BACKSPACE", effect=B("from", "divide_variable = { which = dtp_in value = 10 }",
       B("if", B("limit", chk("dtp_in", 0, "<")), "ceiling_variable = dtp_in"), B("else", "floor_variable = dtp_in"), SYNC), sprite="GFX_dtp_btn_key", potential=PP, tt="Backspace")
button("kp_c", "C", kx(2), 288, KW, KH, shortcut="DEL", effect=B("from", setv("dtp_in", 0), "remove_country_flag = dtp_kneg", SYNC), sprite="GFX_dtp_btn_danger", potential=PP, tt="Очистить (Delete)")
for i, (k, n, v) in enumerate([("q1k", "1к", 1000), ("q10k", "10к", 10000), ("q100k", "100к", 100000), ("q1m", "1 млн", 1000000)]):
    button("rq_" + k, n, PX + 12 + i * 58, 334, 54, 32, effect=B("from", setv("dtp_in", v), "remove_country_flag = dtp_kneg", SYNC), potential=PP, tt="Число = %d" % v)
PY2 = PP + "\n" + T(4) if False else T(4)
button("card_yr", "", PX, 390, PW, 112, sprite="GFX_dtp_card", label=True, potential=PP)
lab("yr_l", "§YСРОК§!  §g[From.dtp_years] лет (0 = вечно)§!", PX + 12, 398, PW - 24, h=22, potential=PP)
for i, (k, n, v) in enumerate([("y0", "вечно", 0), ("y1", "1 год", 1), ("y5", "5 лет", 5), ("y10", "10 лет", 10)]):
    button("uy_" + k, n, PX + 12 + i * 58, 426, 54, 32, effect=B("from", setv("dtp_years", v)), potential=PP, tt="Срок модификаторов")
button("kp_yr", "Срок = число", PX + 12, 464, PW - 24, 30, effect=B("from", setv("dtp_years", "dtp_in"), B("if", B("limit", chk("dtp_years", 0, "<")), setv("dtp_years", 0))),
       sprite="GFX_dtp_btn_go", potential=PP, tt="Сделать число сроком модификаторов в годах.")
button("kbd_on", "Клавиатура: цифры ВКЛ", PX + 12, 512, PW - 24, 30, potential=PP + "\n" + B("from", "NOT = { has_country_flag = dtp_kbd_off }"),
       effect=B("from", "set_country_flag = dtp_kbd_off"), sprite="GFX_dtp_btn_on",
       tt="Цифры 0–9 над буквами набирают число. Игра при этом тоже видит нажатия (свои горячие клавиши она не отдаёт моду). Нажмите, чтобы выключить — тогда набирайте Alt+цифра или мышью.")
button("kbd_off", "Клавиатура: только Alt+цифра", PX + 12, 512, PW - 24, 30, potential=PP + "\n" + B("from", "has_country_flag = dtp_kbd_off"),
       effect=B("from", "remove_country_flag = dtp_kbd_off"), tt="Сейчас число набирается Alt+цифра (игра на это не реагирует). Нажмите, чтобы снова набирать просто цифрами.")
lab("p_hint", tren("§gAlt+цифра — не мешает игре§!", "§gAlt+digit - no game hotkeys§!"), PX + 12, 548, PW - 24, potential=PP)

# ---------------- строка итога под рабочей областью
button("bar_idle", "   §gИтог последнего действия появится здесь§!", CX0, BAR_Y, CWF, 44, sprite="GFX_dtp_res_idle", label=True,
       potential=B("from", "NOT = { is_variable_set = dtp_last_ok }"))
button("bar_deny", "   §RОТКАЗАНО§!  ·  у вас нет права на это действие — его выдаёт ХОСТ в разделе «Доступ»", CX0, BAR_Y, CWF, 44, sprite="GFX_dtp_res_bad", label=True,
       potential=B("from", chk("dtp_last_ok", 0)))
button("bar_fail", "   §OНЕ ВЫПОЛНЕНО§!  ·  цель не выбрана или исчезла — выберите её в карточке сверху", CX0, BAR_Y, CWF, 44, sprite="GFX_dtp_res_warn", label=True,
       potential=B("from", chk("dtp_last_ok", 2)))
for c, t in CODES.items():
    button("bar_ok_%d" % c, "   §GГОТОВО§!  ·  " + t, CX0, BAR_Y, CWF, 44, sprite="GFX_dtp_res_ok", label=True,
           potential=B("from", chk("dtp_last_ok", 1), chk("dtp_last_code", c)))
for t, name, p in TABS:
    if p:
        cw = CWN if t in NUMTABS else CWF
        lab("noperm%d" % t, "§RНет права «%s».§! Его выдаёт ХОСТ в разделе «Доступ»." % dict(PERMS)[p], CX0, BAR_Y - 30, cw,
            potential=T(t, B("from", "NOT = { dtp_has_perm = { P = %s } }" % p)))

def armed(a): return B("from", "has_country_flag = dtp_arm_%s" % a)
ARMS_USED = set()
def arm_btn(name, text, x, y, w, pot, allow, a, tt, sprite="GFX_dtp_btn"):
    ARMS_USED.add(a)
    button(name, text, x, y, w, potential=pot + "\nNOT = { %s }" % armed(a), allow=allow, sprite=sprite,
           effect="dtp_disarm = yes\n" + B("from", "set_country_flag = dtp_arm_%s" % a), tt=tt + " Нужно подтверждение.")
def confirm(name, text, row, pot, allow, a, body, p, code):
    """Подтверждение опасного действия — на месте строки итога, во всю ширину."""
    button(name, "§YПОДТВЕРДИТЬ:§! " + text, CX0, BAR_Y, CWF - 186, 44, potential=pot + "\n" + armed(a), allow=allow, effect=act(p, body, code), sprite="GFX_dtp_btn_danger")
    button(name + "_x", "Отмена", CX0 + CWF - 180, BAR_Y, 180, 44, potential=pot + "\n" + armed(a), effect="dtp_disarm = yes")

# ---------- 1. Отмеченное
area(1)
x, y, w = grid(0, cols=1)
pass  # подсказка перенесена в карточку цели
LISTP = B("from", "NOT = { %s }" % chk("dtp_spage", 1))
NAVP = B("from", chk("dtp_spage", 1))
for j in range(1, 11):
    x, y, w = grid((j - 1) % 2, cols=2, row0=(j - 1) // 2)
    lab("ml%d_o" % j, "§R●§! §Y[dtp_ml_%d.GetName]§! §g· [dtp_ml_%d.Owner.GetName]§!" % (j, j), x + 4, y + 3, w - 100,
        potential=T(1, LISTP + "\nexists = event_target:dtp_ml_%d\nevent_target:dtp_ml_%d = { exists = owner }" % (j, j)))
    lab("ml%d_n" % j, "§R●§! §Y[dtp_ml_%d.GetName]§! §g· ничья§!" % j, x + 4, y + 3, w - 100,
        potential=T(1, LISTP + "\nexists = event_target:dtp_ml_%d\nevent_target:dtp_ml_%d = { NOT = { exists = owner } }" % (j, j)))
    button("ml%d_x" % j, "Снять", x + w - 92, y, 92, potential=T(1, LISTP + "\nexists = event_target:dtp_ml_%d" % j), allow=need_perm("planet"),
           effect=act("planet", B("event_target:dtp_ml_%d" % j, "dtp_unmark_sys = yes"), 36, False) + "\ndtp_mlist = yes")
x, y, w = grid(0, cols=1, row0=5)
lab("ml_more", "§g…и ещё системы — показаны первые 10§!", x, y, w - 300, potential=T(1, LISTP + "\n" + B("from", chk("dtp_mcount", 10, ">"))))
lab("ml_empty", tren("§gНичего не отмечено. Откройте окно планеты, звезды или станции и нажмите Alt+M — или включите навигатор (справа внизу).§!",
                     "§gNothing is marked yet. Open a planet, star or station window and press Alt+M — or turn on the navigator (bottom right).§!"), x, CY, w, potential=T(1, LISTP + "\n" + B("from", chk("dtp_mcount", 0))))
NAVHOME = B("from", B("capital_star", B("solar_system", "dtp_nav_set = yes")))
button("nav_open", "Навигатор по карте →", x + w - 290, y, 290, potential=T(1, LISTP), sprite="GFX_dtp_btn_go",
       effect=B("from", setv("dtp_spage", 1)) + "\n" + B("if", B("limit", "NOT = { exists = event_target:dtp_cur }"), NAVHOME),
       tt="Навигатор: курсор на системе и кнопки всех соседних систем по гиперлиниям. Переходите от системы к системе и отмечайте любую — и ничью — прямо из окна.")
button("nav_close", "← Список отметок", x + w - 290, y, 290, potential=T(1, NAVP), effect=B("from", setv("dtp_spage", 0)) + "\ndtp_mlist = yes",
       tt="Вернуться к списку отмеченных систем.")
# --- навигатор
x, y, w = grid(0, cols=1, row0=0)
lab("nav_cur_o", "§YКУРСОР:§! §Y[dtp_cur.GetName]§! §g· [dtp_cur.Owner.GetName]§!", x + 4, y + 3, w - 200, potential=T(1, NAVP + "\nexists = event_target:dtp_cur\nevent_target:dtp_cur = { exists = owner }"))
lab("nav_cur_n", "§YКУРСОР:§! §Y[dtp_cur.GetName]§! §g· ничья§!", x + 4, y + 3, w - 200, potential=T(1, NAVP + "\nexists = event_target:dtp_cur\nevent_target:dtp_cur = { NOT = { exists = owner } }"))
NAVTOG = B("event_target:dtp_cur", B("if", B("limit", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes"), B("else", "dtp_mark_sys = yes"))
button("nav_tog", "§R●§! Отметить / снять", x + w - 190, y, 190, potential=T(1, NAVP + "\nexists = event_target:dtp_cur"),
       allow=need_perm("planet"), sprite="GFX_dtp_btn_warn", effect=act("planet", NAVTOG, 36, False) + "\ndtp_mlist = yes",
       tt="Отметить систему под курсором (и ничью), а если уже отмечена — снять отметку.")
x, y, w = grid(0, cols=1, row0=1)
lab("nav_h", "§gСоседние системы (клик — перейти курсором):§!", x + 4, y + 3, w - 200, potential=T(1, NAVP))
lab("nav_st1", "§R● СИСТЕМА ОТМЕЧЕНА§!", x + w - 200, y + 3, 200, potential=T(1, NAVP + "\nexists = event_target:dtp_cur\nevent_target:dtp_cur = { has_star_flag = dtp_marked }"))
lab("nav_st0", "§gне отмечена§!", x + w - 200, y + 3, 200, potential=T(1, NAVP + "\nexists = event_target:dtp_cur\nevent_target:dtp_cur = { NOT = { has_star_flag = dtp_marked } }"))
for k in range(1, NB_N + 1):
    x, y, w = grid((k - 1) % 4, cols=4, row0=2 + (k - 1) // 4)
    pe = NAVP + "\nexists = event_target:dtp_nb_%d" % k
    button("nav_nb%d" % k, "→ [dtp_nb_%d.GetName]" % k, x, y, w, potential=T(1, pe + "\nevent_target:dtp_nb_%d = { NOT = { has_star_flag = dtp_marked } }" % k),
           effect=B("event_target:dtp_nb_%d" % k, "dtp_nav_set = yes"), tt="Перевести курсор в эту систему.")
    button("nav_nm%d" % k, "§R●§! [dtp_nb_%d.GetName]" % k, x, y, w, potential=T(1, pe + "\nevent_target:dtp_nb_%d = { has_star_flag = dtp_marked }" % k),
           effect=B("event_target:dtp_nb_%d" % k, "dtp_nav_set = yes"), tt="Перевести курсор в эту систему (она уже отмечена).")
x, y, w = grid(0, cols=5, row0=5)
button("nav_home", "⌂ К моей столице", x, y, w, potential=T(1, NAVP), effect=NAVHOME, tt="Курсор — в систему вашей столицы.")
x, y, w = grid(1, cols=5, row0=5)
button("nav_tc", "К столице A", x, y, w, potential=T(1, NAVP), allow=N_TC(), effect="dtp_load = yes\n" + B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", B("capital_star", B("solar_system", "dtp_nav_set = yes")))),
       tt="Курсор — в столичную систему державы A (выбранной цели).")
x, y, w = grid(2, cols=5, row0=5)
button("nav_p", "К системе планеты P", x, y, w, potential=T(1, NAVP), allow=N_TP(), effect="dtp_load = yes\n" + B("if", B("limit", "exists = event_target:dtp_p"), B("event_target:dtp_p", B("solar_system", "dtp_nav_set = yes"))),
       tt="Курсор — в систему выбранной планеты P (окно планеты → «Выбрать»).")
MK = "every_system = { limit = { has_star_flag = dtp_marked } %s }"
# как make_system_ownerless_effect игры 4.5: орбитальные станции разобрать, все станции в системе уничтожить
FREE = "\n".join(['log = "DTP FREE system"', "every_system_planet = { limit = { exists = orbital_station } orbital_station = { dismantle = yes } }",
                  "every_starbase_in_system = { ship = { destroy_fleet = this } }"])
bulk = [
    ("mrefresh", "Обновить список", "", 36, "", ""),
    ("mall_t", "Все системы A", B("event_target:dtp_t", B("every_system_within_border", "dtp_mark_sys = yes")), 36, N_TC(), "Отметить все системы выбранной державы."),
    ("mgrow", "Расширить на соседние", "\n".join(["every_system = { limit = { has_star_flag = dtp_marked } set_star_flag = dtp_grow }",
        "every_system = { limit = { has_star_flag = dtp_grow } every_neighbor_system = { dtp_mark_sys = yes } remove_star_flag = dtp_grow }"]), 36, "", "Отметить все системы, соседние с уже отмеченными (по гиперкоридорам)."),
    ("mclaim", "Претензии B", MK % "add_claims = { who = event_target:dtp_r num_of_claims = 1 show_notification = no }", 38, N_RCP(), "Получатель получает претензии на все отмеченные системы."),
    ("mop", "Заставы B", MK % "if = { limit = { NOT = { exists = starbase } } create_starbase = { owner = event_target:dtp_r size = starbase_outpost } }", 34, N_RCP(), "Построить заставы получателя во всех ничьих отмеченных системах."),
    ("mclear", "Снять все отметки", MK % "dtp_unmark_sys = yes" + "\ndtp_gray_off = yes\n" + B("every_system", "dtp_star_fix = yes"), 36, "", "Вернуть всем отмеченным системам исходный класс звезды. Заодно чинит «застрявшие» красные и серые звёзды по всей галактике."),
]
x, y, w = grid(0, cols=1, row0=6)
lab("mb_h", "§YСО ВСЕМИ ОТМЕЧЕННЫМИ§!", x, y, w, potential=T(1))
for i, (k, n, body, code, al, tt) in enumerate(bulk):
    x, y, w = grid(i, row0=7)
    button("mb_" + k, n, x, y, w, potential=T(1), allow=need_perm("planet") + ("\n" + al if al else ""),
           effect=(act("planet", body, code) if body else "") + "\ndtp_mlist = yes\n" + B("from", 'log = "DTP MLIST count=[This.dtp_mcount]"'), tt=tt or None, sprite="GFX_dtp_btn_danger" if k == "mclear" else "GFX_dtp_btn")
x, y, w = grid(0, row0=9)
arm_btn("m_tr", "Передать отмеченные → B", x, y, w, T(1), need_perm("planet") + "\n" + N_RCP(), "m_tr", "Передать получателю все отмеченные системы со станциями и планетами (до 100).")
x, y, w = grid(1, row0=9)
arm_btn("m_free", "Сделать ничьими", x, y, w, T(1), need_perm("planet"), "m_free", "Снести станции во всех отмеченных системах — они станут ничьими. Если в системе есть колония, игра оставит систему за владельцем колонии — для этого есть «Ничьи + снести колонии».")
MTR = "\n".join([setv("dtp_n", 0), B("every_system", B("limit", "has_star_flag = dtp_marked", chk("dtp_n", 100, "<")), "change_variable = { which = dtp_n value = 1 }"
    if False else "", "prev = { change_variable = { which = dtp_n value = 1 } }" if False else "",
    B("if", B("limit", "exists = starbase"), B("starbase", "set_owner = event_target:dtp_r")),
    B("else", "create_starbase = { owner = event_target:dtp_r size = starbase_outpost }"),
    B("every_system_planet", B("limit", "exists = owner"), "set_owner = event_target:dtp_r", B("if", B("limit", "is_colony = yes"), "set_controller = event_target:dtp_r")))])
MTR = "every_system = { limit = { has_star_flag = dtp_marked } %s }" % "\n".join([
    B("if", B("limit", "exists = starbase"), B("starbase", "set_owner = event_target:dtp_r")),
    B("else", "create_starbase = { owner = event_target:dtp_r size = starbase_outpost }"),
    B("every_system_planet", B("limit", "exists = owner"), "set_owner = event_target:dtp_r", B("if", B("limit", "is_colony = yes"), "set_controller = event_target:dtp_r"))])
confirm("m_tr_ok", "передать ВСЕ отмеченные системы получателю", 15, T(1), need_perm("planet") + "\n" + N_RCP(), "m_tr", MTR, "planet", 7)
confirm("m_free_ok", "снести станции во всех отмеченных системах", 15, T(1), need_perm("planet"), "m_free",
        MK % FREE, "planet", 32)
x, y, w = grid(1, cols=2, row0=10)
# 10.9.5: красные звёзды с кольцом вернулись (по умолчанию ВКЛ; их видят все игроки). Метки «только для меня» (точки интереса) работают фоном.
button("m_star_on", "Красные метки над системами: ВКЛ", x, y, w, potential=T(1, "NOT = { has_global_flag = dtp_starhide }"), allow=need_perm("planet"), sprite="GFX_dtp_btn_on",
       effect=act("planet", "set_global_flag = dtp_starhide\n" + MK % "dtp_flag_del = yes" + "\n" + B("every_system", "dtp_star_fix = yes"), 36, False) + "\ndtp_mlist = yes",
       tt="Сейчас над каждой отмеченной системой на большой карте — красная метка «● ОТМЕЧЕНО». Её видят ВСЕ игроки. Снял отметку — метка пропадает. Нажмите, чтобы убрать метки (отметки останутся в списке).")
button("m_star_off", "Красные метки над системами: ВЫКЛ", x, y, w, potential=T(1, "has_global_flag = dtp_starhide"), allow=need_perm("planet"),
       effect=act("planet", "remove_global_flag = dtp_starhide\n" + MK % "dtp_flag_add = yes", 36, False) + "\ndtp_mlist = yes",
       tt="Включить: над каждой отмеченной системой на большой карте появится красная метка «● ОТМЕЧЕНО» (видят все игроки).")
x, y, w = grid(0, cols=3, row0=11)
# 10.8.8: перекраска звёзд убрана — её видели все, а после снятия отметки красный круг на карте оставался до перезагрузки (22.10).
x, y, w = grid(1, cols=3, row0=11)
button("m_reveal", "Открыть мне всю карту", x, y, w, potential=T(1), allow=need_perm("planet"), sprite="GFX_dtp_btn_go",
       effect=act("planet", B("every_system", B("from", "set_visited = prev")), 36, False),
       tt="Все системы галактики становятся для вашей державы посещёнными: пропадает «неизведанное пространство», видны звёзды, гиперлинии и владельцы. Это игровое действие — только для вас.")
x, y, w = grid(2, cols=3, row0=11)
button("m_survey", "Изучить мне все планеты", x, y, w, potential=T(1), allow=need_perm("planet"),
       effect=act("planet", B("from", B("every_system", B("every_system_planet", "set_surveyed = { surveyed = yes surveyor = prevprev }"))), 36, False),
       tt="Все планеты галактики становятся исследованными для вашей державы (видны ресурсы и пригодность). Это игровое действие — только для вас.")
# 10.8.5: КОРАБЛЬ-МЕТКА ведущего. Невидимый для других (маскировка 1000), очень быстрый, с пси-прыжковым двигателем.
# Выделить корабль → ПКМ по любой системе (и ничьей) на большой карте → долетает почти сразу → через день после остановки
# система отмечается; привести снова в отмеченную — отметка снимется. События: on_entering_system_fleet → dtp.1280 → dtp.1281.
HASM = B("from", "any_owned_fleet = { has_fleet_flag = dtp_marker }")
MSPAWN = B("from", "save_event_target_as = dtp_mk_own", B("capital_scope", "save_event_target_as = dtp_mk_cap"),
    B("create_fleet", 'name = "dtp_marker_fleet"', B("effect", "set_owner = event_target:dtp_mk_own",
        B("create_ship", 'name = "dtp_marker_ship"', 'design = "DTP_Marker"', "graphical_culture = owner"),
        "set_location = { target = event_target:dtp_mk_cap distance = 20 angle = random }",
        "set_fleet_flag = dtp_marker", "set_fleet_stance = passive", "set_cloaking_active = yes",
        B("every_owned_ship", "add_modifier = { modifier = dtp_marker_ship days = -1 }"),
        "fleet_event = { id = dtp.1281 days = 1 }")),
    'log = "DTP MARKER: ship created"')
MKILL = B("from", B("every_owned_fleet", B("limit", "has_fleet_flag = dtp_marker"), "destroy_fleet = this"), 'log = "DTP MARKER: ship removed"')
x, y, w = grid(0, cols=2, row0=10)
UNMODE = B("from", "has_country_flag = dtp_mk_unmode")
button("mk_mode_m", "Корабль: §RОТМЕЧАЕТ§! системы", x, y, w, potential=T(1, HASM + "\nNOT = { %s }" % UNMODE), sprite="GFX_dtp_btn_warn",
       effect=B("from", "set_country_flag = dtp_mk_unmode"),
       tt="Сейчас корабль-метка ОТМЕЧАЕТ системы: залетел — система отмечена (уже отмеченные не трогает). Нажмите — режим СНИМАТЬ отметки.")
button("mk_mode_u", "Корабль: §GСНИМАЕТ§! отметки", x, y, w, potential=T(1, HASM + "\n" + UNMODE), sprite="GFX_dtp_btn_on",
       effect=B("from", "remove_country_flag = dtp_mk_unmode"),
       tt="Сейчас корабль-метка СНИМАЕТ отметки: залетел в отмеченную систему — отметка снята (неотмеченные не трогает). Нажмите — режим ОТМЕЧАТЬ.")
lab("mk_how0", "§gКорабль-метка — отмечать системы прямо на карте§!", x, y + 4, w, potential=T(1, "NOT = { %s }" % HASM))
x, y, w = grid(0, cols=3, row0=12)
button("mk_new", "Корабль-метка: создать", x, y, w, potential=T(1, "NOT = { %s }" % HASM), allow=need_perm("planet"), sprite="GFX_dtp_btn_go",
       effect=act("planet", MSPAWN, 36, False),
       tt="Создать у вашей столицы корабль-метку. Его видите только вы: маскировка 1000 — ни игроки, ни ИИ его не обнаружат. Скорость ×5000, прыжок без разгона и перезарядки, дальность прыжка ×1000. Как отмечать: выделите корабль, ПКМ по любой системе на большой карте (и ничьей) — отмечается каждая система, в которую корабль входит, — весь путь (лишнее снимается кнопкой «Снять все отметки» или режимом «СНИМАЕТ»). Режим «СНИМАЕТ» (кнопка слева сверху) — корабль, наоборот, убирает отметки.")
button("mk_del", "Корабль-метка: убрать", x, y, w, potential=T(1, HASM), allow=need_perm("planet"), sprite="GFX_dtp_btn_danger",
       effect=act("planet", MKILL, 36, False), tt="Убрать корабль-метку. Отметки систем останутся.")
x, y, w = grid(1, cols=3, row0=12)
button("mk_cur", "Корабль → к курсору навигатора", x, y, w, potential=T(1, HASM), allow=need_perm("planet") + "\n" + need("dtp_need_cur", "Сначала выберите систему в навигаторе", "exists = event_target:dtp_cur"),
       effect=act("planet", B("from", B("every_owned_fleet", B("limit", "has_fleet_flag = dtp_marker"), "set_timed_fleet_flag = { flag = dtp_mk_tp days = 1 }", "set_location = { target = event_target:dtp_cur distance = 25 angle = random }")), 36, False),
       tt="Мгновенно перенести корабль-метку в систему под курсором навигатора (без отметки).")
x, y, w = grid(2, cols=3, row0=12)
button("mk_home", "Корабль → к моей столице", x, y, w, potential=T(1, HASM), allow=need_perm("planet"),
       effect=act("planet", B("from", B("capital_scope", "save_event_target_as = dtp_mk_cap"),
                  B("every_owned_fleet", B("limit", "has_fleet_flag = dtp_marker"), "set_timed_fleet_flag = { flag = dtp_mk_tp days = 1 }", "set_location = { target = event_target:dtp_mk_cap distance = 20 angle = random }")), 36, False),
       tt="Мгновенно вернуть корабль-метку к вашей столице (без отметки).")
x, y, w = grid(2, row0=9)
arm_btn("m_free2", "Ничьи + снести колонии", x, y, w, T(1), need_perm("planet") + "\n" + N_FORCE(), "m_free2",
        "Уничтожить колонии в отмеченных системах и снести станции: системы станут полностью ничьими (принудительный режим).")
confirm("m_free2_ok", "УНИЧТОЖИТЬ колонии и станции в отмеченных системах", 15, T(1), need_perm("planet") + "\n" + N_FORCE(), "m_free2",
        MK % ("every_system_planet = { limit = { is_colony = yes } destroy_colony = yes }\n" + FREE), "planet", 32)

# ---------- 2. Держава (список)
area(2)
x, y, w = grid(0, cols=1)
pass  # подсказка перенесена в карточку цели
for j in range(1, 11):
    x, y, w = grid(0, cols=1, row0=j - 1)
    pe = T(2, "exists = event_target:dtp_cl_%d" % j)
    lab("cl%d" % j, "[dtp_cl_%d.GetName]" % j, x, y, w - 250, potential=pe + "\nevent_target:dtp_cl_%d = { is_ai = yes }" % j)
    lab("cl%d_h" % j, "[dtp_cl_%d.GetName] §G(игрок)§!" % j, x, y, w - 250, potential=pe + "\nevent_target:dtp_cl_%d = { is_ai = no NOT = { has_country_flag = dtp_host } }" % j)
    lab("cl%d_x" % j, "[dtp_cl_%d.GetName] §Y— ХОСТ§!" % j, x, y, w - 250, potential=pe + "\nevent_target:dtp_cl_%d = { has_country_flag = dtp_host }" % j)
    isA = "dtp_cl_is = { J = %d T = tc }" % j
    isB = "dtp_cl_is = { J = %d T = rcp }" % j
    button("cl%d_t_on" % j, "§Yэто A§!", x + w - 244, y, 120, potential=pe + "\n" + isA, sprite="GFX_dtp_btn_on")
    button("cl%d_r_on" % j, "§Bэто B§!", x + w - 118, y, 118, potential=pe + "\n" + isB, sprite="GFX_dtp_btn_on")
    pa, pb = pe + "\nNOT = { %s }" % isA, pe + "\nNOT = { %s }" % isB
    button("cl%d_t" % j, "Сделать A", x + w - 244, y, 120, potential=pa, effect=B("event_target:dtp_cl_%d" % j, "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }")
    button("cl%d_r" % j, "Сделать B", x + w - 118, y, 118, potential=pb, effect=B("event_target:dtp_cl_%d" % j, "dtp_set_rcp = yes") + "\ndtp_result = { CODE = 29 }")
x, y, w = grid(0, row0=11)
button("cl_prev", "‹ Назад", x, y, w, potential=T(2, B("from", chk("dtp_cpage", 0, ">"))), effect=B("from", "change_variable = { which = dtp_cpage value = -1 }") + "\ndtp_clist = yes")
x, y, w = grid(1, row0=11)
button("cl_me", "A и B = моя империя", x, y, w, potential=T(2), effect=B("from", "dtp_set_tc = yes", "dtp_set_rcp = yes") + "\ndtp_result = { CODE = 29 }")
x, y, w = grid(2, row0=11)
button("cl_next", "Вперёд ›", x, y, w, potential=T(2, B("from", chk("dtp_cmore", 0, ">"))), effect=B("from", "change_variable = { which = dtp_cpage value = 1 }") + "\ndtp_clist = yes")

# ---------- 3. Ресурсы
area(3)
x, y, w = grid(0, cols=1)
lab("r_h0", "§YРЕСУРС§!  §gвыбранный подсвечен§!", x, y, w, potential=T(3))
for i, (k, n, s) in enumerate(RES):
    x, y, w = grid(i, cols=4, row0=1)
    n = {"Тёмная материя": "Тёмн. материя", "Живой металл": "Жив. металл"}.get(n, n)   # 11.1: короче — помещается рядом со значком
    button("r%d_on" % (i + 1), n, x, y, w, potential=T(3, B("from", chk("dtp_res", i + 1))), sprite="GFX_dtp_btn_on")
    button("r%d" % (i + 1), n, x, y, w, potential=T(3, B("from", "NOT = { %s }" % chk("dtp_res", i + 1))), effect=B("from", setv("dtp_res", i + 1)))
x, y, w = grid(0, cols=1, row0=6)
lab("r_hint", "§YДЕЙСТВИЕ§!  §gколичество §Y[From.dtp_amount]§! — из панели «Число» справа§!", x, y, w, potential=T(3))
stockable = B("from", "OR = { %s }" % " ".join(chk("dtp_res", i + 1) for i, (k, n, s) in enumerate(RES) if s))
for i, (k, n, e, code, ex, tt) in enumerate([
        ("add", "+ Добавить [From.dtp_amount]", "dtp_res_do = { OP = add }", 1, "", "Добавить выбранной державе."),
        ("sub", "− Вычесть [From.dtp_amount]", "dtp_res_do = { OP = sub }", 2, stockable, "Вычесть, но не больше, чем на складе."),
        ("set", "= Сделать ровно [From.dtp_amount]", "dtp_res_do = { OP = set }", 3, stockable, "Сделать запас ровно равным числу (в пределах лимита).")]):
    x, y, w = grid(i, row0=7)
    al = "\n".join([need_perm("res"), N_TC()] + ([need("dtp_need_stock", "У исследований нет склада", ex)] if ex else []))
    button("res_" + k, n, x, y, w, potential=T(3), allow=al, tt=tt, sprite="GFX_dtp_btn_go",
           effect=B("from", setv("dtp_lastop", i + 1), setv("dtp_lastres", "dtp_res"), setv("dtp_lastamt", "dtp_amount")) + "\n" + act("res", e, code))
x, y, w = grid(1, row0=8)
for oi, (op, sign) in enumerate([("add", "+"), ("sub", "−"), ("set", "=")]):
    for ri, (rk, rn, rs) in enumerate(RES):
        button("rr_%s_%d" % (op, ri + 1), "↻ Повторить: %s [From.dtp_lastamt] %s" % (sign, rn), x, y, 2 * w + 6,
               potential=T(3, B("from", chk("dtp_lastop", oi + 1), chk("dtp_lastres", ri + 1))), allow=need_perm("res") + "\n" + N_TC(),
               effect=B("from", setv("dtp_res", ri + 1), setv("dtp_amount", "dtp_lastamt")) + "\n" + act("res", "dtp_res_do = { OP = %s }" % op, oi + 1),
               tt="Повторить последнее действие с ресурсом для державы A.")
for oi, (op, inv) in enumerate([("add", "sub"), ("sub", "add")]):
    for ri, (rk, rn, rs) in enumerate(RES):
        x2, y2, w2 = grid(2, row0=9)
        button("ru_%s_%d" % (op, ri + 1), "↶ Отменить: %s" % rn, x2, y2, w2, potential=T(3, B("from", chk("dtp_lastop", oi + 1), chk("dtp_lastres", ri + 1))),
               allow=need_perm("res") + "\n" + N_TC(), sprite="GFX_dtp_btn_warn",
               effect=B("from", setv("dtp_res", ri + 1), setv("dtp_amount", "dtp_lastamt"), "remove_variable = dtp_lastop" if False else setv("dtp_lastop", 9)) + "\n" + act("res", "dtp_res_do = { OP = %s }" % inv, 2 if op == "add" else 1),
               tt="Вернуть склад: обратное действие на [From.dtp_lastamt] (%s). Отменить можно один раз." % rn)
# ---- доход в месяц на срок: модификатор «+N ресурса в месяц», срок — из панели «Срок»
INC_STATIC = []
x, y, w = grid(0, cols=1, row0=10)
lab("ri_h", "§YДОХОД В МЕСЯЦ§!  §gвыбранный ресурс, §Y[From.dtp_amount]§! в месяц, срок §Y[From.dtp_years]§! лет (0 — навсегда)§!", x, y, w, potential=T(3))
for ri, (rk, rn, rs) in enumerate(RES):
    INC_STATIC.append("dtp_inc_%s = {\n\tcountry_base_%s_produces_add = 1\n}" % (rk, rk))
    loc("dtp_inc_%s" % rk, "Toolpack: доход — %s" % rn); loc("dtp_inc_%s_desc" % rk, "Ежемесячный доход, выданный через Debug Toolpack.")
INC_CHAIN = lambda sign: "\n".join(B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_res", i + 1))),
    B("event_target:dtp_t", "remove_modifier = dtp_inc_%s" % rk, setv("dtp_amt", "from.dtp_amount"), setv("dtp_ty", "from.dtp_years"),
      "multiply_variable = { which = dtp_amt value = %d }" % sign,
      B("if", B("limit", chk("dtp_ty", 0, "<=")), "add_modifier = { modifier = dtp_inc_%s days = -1 multiplier = dtp_amt }" % rk),
      B("else", "add_modifier = { modifier = dtp_inc_%s days = 360 time_multiplier = dtp_ty multiplier = dtp_amt }" % rk)))
    for i, (rk, rn, rs) in enumerate(RES))
INC_DEL = "\n".join(B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_res", i + 1))), B("event_target:dtp_t", "remove_modifier = dtp_inc_%s" % rk))
    for i, (rk, rn, rs) in enumerate(RES))
for i, (k, n, eff, code, spr, tt) in enumerate([
        ("p", "+ [From.dtp_amount] в месяц", INC_CHAIN(1), 5, "GFX_dtp_btn_go", "Держава A каждый месяц получает выбранный ресурс в количестве «Числа», пока не кончится срок. Повторное нажатие заменяет прежний доход по этому ресурсу."),
        ("m", "− [From.dtp_amount] в месяц", INC_CHAIN(-1), 5, "GFX_dtp_btn_danger", "Штраф: держава A каждый месяц теряет выбранный ресурс."),
        ("x", "Убрать доход", INC_DEL, 6, "GFX_dtp_btn", "Снять ежемесячный доход/штраф Toolpack по выбранному ресурсу у A."),
        ("all", "+ в месяц всем игрокам", B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes"), "save_event_target_as = dtp_t", INC_CHAIN(1)), 5, "GFX_dtp_btn_go",
         "Каждый живой игрок получает выбранный ресурс в количестве «Числа» каждый месяц на заданный срок.")]):
    x, y, w = grid(i, cols=4, row0=11)
    button("ri_" + k, n, x, y, w, potential=T(3), allow=need_perm("res") + ("" if k == "all" else "\n" + N_TC()), effect=act("res", eff, code), sprite=spr, tt=tt)
x, y, w = grid(0, row0=8)
button("res_all", "Добавить всем игрокам", x, y, w, potential=T(3), allow=need_perm("res"),
       effect=act("res", B("every_country", B("limit", "is_ai = no"), "save_event_target_as = dtp_t", "dtp_res_do = { OP = add }"), 1), tt="Добавить количество выбранного ресурса каждому живому игроку.")

# ---------- 4. Модификаторы
area(4)
M1 = T(4, B("from", "NOT = { check_variable = { which = dtp_modpage value = 2 } }"))
M2 = T(4, B("from", chk("dtp_modpage", 2)))
x, y, w = grid(0, cols=1)
lab("um_hint", "§YСВОИ МОДИФИКАТОРЫ§!  §gзначение §Y[From.dtp_val]§!, срок §Y[From.dtp_years]§! лет — панель справа§!", x, y, w, potential=M1)
UMOD_STATIC = []
row = 1
# 11.2.6: модификаторы державы — в редакторе держав и вида (их там 36); здесь — кнопка туда, планеты и флоты
ED_MOD_TT = tren("Модификаторы державы A — в «Редакторе держав и вида», раздел «Модификаторы»: 36 своих и 24 модификатора игры, калькулятор силы и срока. Панель DTP закроется.",
                 "Empire A's modifiers are in the Empire & Species Editor, Modifiers section: 36 Toolpack and 24 game modifiers, with a strength and duration calculator. The DTP panel closes.")
for c, lst in UMODS.items():
    obj, p, nm = UCAT[c]
    if c == "c":
        for k, n, mk, unit, u in lst:          # сами модификаторы нужны редактору
            key = "dtp_uc_%s" % k
            UMOD_STATIC.append("%s = {\n\t%s = %s\n}" % (key, mk, unit))
            loc(key, "Toolpack: " + n); loc(key + "_desc", "Модификатор выдан через Debug Toolpack.")
        x, y, w = grid(0, cols=1, row0=row)
        button("um_ed", tren("Модификаторы державы → в редакторе держав и вида", "Empire modifiers → in the empire & species editor"), x, y, w, 34,
               potential=M1, effect=ED_OPEN_AT(9, 1), sprite="GFX_dtp_btn_go", tt=ED_MOD_TT)
        row += 1
        continue
    if c == "p":                                # 11.3: модификаторы планеты — в «Редакторе планеты и системы»
        for k, n, mk, unit, u in lst:
            key = "dtp_up_%s" % k
            UMOD_STATIC.append("%s = {\n\t%s = %s\n}" % (key, mk, unit))
            loc(key, "Toolpack: " + n); loc(key + "_desc", "Модификатор выдан через Debug Toolpack.")
        x, y, w = grid(0, cols=1, row0=row)
        button("um_ped", tren("Модификаторы планеты → в редакторе планеты и системы", "Planet modifiers → in the planet & system editor"), x, y, w, 34,
               potential=M1, effect=PE_OPEN_AT(12, 1), sprite="GFX_dtp_btn_go",
               tt=tren("Открыть «Редактор планеты и системы» → «Модификаторы»: 36 своих модификаторов планеты и сотни модификаторов игры, калькулятор силы и срока.",
                       "Open the 'Planet & System Editor' → 'Modifiers': 36 Toolpack planet modifiers and hundreds of game modifiers, strength and duration calculator."))
        row += 1
        continue
    x, y, w = grid(0, cols=1, row0=row)
    lab("um_h_" + c, {"c": "§HДержава§! (выбранная во вкладке «Держава»):", "p": "§HПланета§! (выбранная в окне планеты):", "f": "§HФлот§! (выбранный в окне флота):"}[c], x, y, w, potential=M1)
    row += 1
    need_obj = {"c": N_TC(), "p": N_TP(), "f": N_TF()}[c]
    for i, (k, n, mk, unit, u) in enumerate(lst):
        key = "dtp_u%s_%s" % (c, k)
        UMOD_STATIC.append("%s = {\n\t%s = %s\n}" % (key, mk, unit))
        loc(key, "Toolpack: " + n); loc(key + "_desc", "Модификатор выдан через Debug Toolpack.")
        x, y, w = grid(i, cols=4, row0=row)
        hasT = "dtp_%s_hasmod = { M = %s }" % (c, key)
        nb = UMSHORT.get(n, n)                          # 11.1.2: короткая подпись — рядом помещается значок
        add = "\n".join([B("event_target:%s" % obj, setv("dtp_tv", "from.dtp_val"), setv("dtp_ty", "from.dtp_years"), "remove_modifier = %s" % key),
                         B("if", B("limit", B("from", chk("dtp_years", 0, "<="))), B("event_target:%s" % obj, "add_modifier = { modifier = %s days = -1 multiplier = dtp_tv }" % key)),
                         B("else", B("event_target:%s" % obj, "add_modifier = { modifier = %s days = 360 time_multiplier = dtp_ty multiplier = dtp_tv }" % key))])
        button("um_%s_%s_on" % (c, k), "✔ " + nb, x, y, w, potential=T(4, hasT + "\n" + B("from", "NOT = { check_variable = { which = dtp_modpage value = 2 } }")), allow=need_perm(p) + "\n" + need_obj,
               effect=act(p, B("event_target:%s" % obj, "remove_modifier = %s" % key), 6), sprite="GFX_dtp_btn_on",
               tt="Действует. Нажмите, чтобы СНЯТЬ «%s»." % n)
        button("um_%s_%s" % (c, k), nb, x, y, w, potential=T(4, "NOT = { %s }" % hasT + "\n" + B("from", "NOT = { check_variable = { which = dtp_modpage value = 2 } }")), allow=need_perm(p) + "\n" + need_obj,
               effect=act(p, add, 5), tt="Добавить «%s»: значение × %s %s (%s за единицу)." % (n, unit, u, mk))
    row += (len(lst) + 3) // 4


# страницы раздела: свои модификаторы / баффы и дебаффы из самой игры
for pg, n in [(1, "Свои"), (2, "Из игры")]:
    cond = B("from", chk("dtp_modpage", 2)) if pg == 2 else B("from", "NOT = { check_variable = { which = dtp_modpage value = 2 } }")
    xx = CX0 + CWN - (2 - pg + 1) * 126
    button("um_pg%d_on" % pg, n, xx, 54, 120, 30, potential=T(4, cond), sprite="GFX_dtp_btn_on")
    button("um_pg%d" % pg, n, xx, 54, 120, 30, potential=T(4, "NOT = { %s }" % cond), effect=B("from", setv("dtp_modpage", pg)), sprite="GFX_dtp_btn")
# ---- страница 2: настоящие модификаторы игры (со своими значками и описаниями в игре)
VSRC = {}
for _f in sorted(os.listdir(os.path.join(VC, "static_modifiers"))):
    _s = re.sub(r"#.*", "", open(os.path.join(VC, "static_modifiers", _f), encoding="utf-8-sig").read())
    for _m in re.finditer(r"^(\w+)\s*=\s*\{", _s, re.M):
        _i, _d = _m.end(), 1
        while _d and _i < len(_s):
            _d += {"{": 1, "}": -1}.get(_s[_i], 0); _i += 1
        VSRC[_m.group(1)] = re.findall(r"^\s*([a-z_]+)\s*=\s*(-?[\d.]+)\s*$", _s[_m.end():_i - 1], re.M)
MODRU = {"ship_fire_rate_mult": "скорострельность кораблей", "country_unity_produces_mult": "единство", "army_damage_mult": "урон армий",
         "country_commander_cap_add": "лимит командиров", "commander_initial_skill": "уровень новых командиров", "country_custodian_influence_produces_add": "влияние",
         "diplo_weight_mult": "дипломатический вес", "country_society_research_produces_mult": "социология", "pop_happiness": "счастье населения",
         "pop_ethic_pacifist_attraction_mult": "привлекательность пацифизма", "country_influence_produces_mult": "влияние", "pop_ethics_shift_speed_mult": "скорость смены этик",
         "pop_government_ethic_attraction": "привлекательность этики правительства", "pop_amenities_usage_mult": "потребление удобств",
         "planet_resettlement_unemployed_destination_mult": "приток переселенцев", "logistic_growth_mult": "рост населения", "planet_stability_add": "стабильность",
         "planet_jobs_produces_mult": "выработка рабочих мест", "species_empire_size_mult": "размер империи от видов", "pop_environment_tolerance": "пригодность",
         "planet_crime_add": "преступность", "planet_crime_mult": "преступность", "planet_building_build_speed_mult": "скорость строительства",
         "country_engineering_research_produces_mult": "инженерия", "biological_pop_happiness": "счастье органиков", "lithoid_pop_happiness": "счастье литоидов"}
def vdesc(key):
    parts = []
    for k, v in VSRC.get(key, []):
        if k in ("icon", "icon_frame"): continue
        fv = float(v); pct = k.endswith(("_mult", "pop_happiness", "_tolerance")) and abs(fv) < 5
        parts.append("%s %s%s" % (MODRU.get(k, k), ("+" if fv > 0 else "−"), ("%d%%" % round(abs(fv) * 100)) if pct else ("%g" % abs(fv))))
    return ", ".join(parts) or "эффект модификатора игры"
VMODS = [("c", "§YДЕРЖАВА A — БОНУСЫ ИГРЫ§!", "GFX_dtp_btn_go", [("fleet_maneuvers", "Учения флота"), ("new_resonance_music_art", "Новый резонанс"), ("luminous_blades", "Сияющие клинки"),
                                                       ("gal_custodian", "Кустодиан"), ("manifesti_reflections_mod", "Манифест: размышления"), ("hero_redivivus", "Возрождённый герой")]),
         ("c", "§YДЕРЖАВА A — ШТРАФЫ ИГРЫ§!", "GFX_dtp_btn_danger", [("humiliated", "Унижение"), ("maneuvers_no_protest", "Протесты против учений"), ("shroud_neg_influence", "Пустота: влияние"),
                                                        ("shroud_neg_unity", "Пустота: единство"), ("whisperers_psychosis", "Психоз шепчущих"), ("left_galactic_community", "Вне сообщества")]),
         ("p", "§YПЛАНЕТА — БОНУСЫ ИГРЫ§!", "GFX_dtp_btn_go", [("friendly_trees", "Дружелюбные деревья"), ("shooting_stars", "Звездопад"), ("food_rich_planet", "Плодородие"),
                                                   ("natural_beauty", "Природная красота"), ("free_at_last", "Свобода!"), ("great_schism_01", "Духовный подъём")]),
         ("p", "§YПЛАНЕТА — ШТРАФЫ ИГРЫ§!", "GFX_dtp_btn_danger", [("damaged_ecology", "Разрушенная экология"), ("hostile_environment", "Враждебная среда"), ("pyramid_wars", "Пирамидные войны"),
                                                     ("pop_disappearances", "Исчезновения"), ("corrupt_administration", "Коррупция"), ("planet_culture_shock", "Культурный шок")])]
VAPPLY = lambda obj, key: "\n".join([B("event_target:%s" % obj, setv("dtp_ty", "from.dtp_years"), "remove_modifier = %s" % key),
                                     B("if", B("limit", B("from", chk("dtp_years", 0, "<="))), B("event_target:%s" % obj, "add_modifier = { modifier = %s days = -1 }" % key)),
                                     B("else", B("event_target:%s" % obj, "add_modifier = { modifier = %s days = 360 time_multiplier = dtp_ty }" % key))])
x, y, w = grid(0, cols=1, row0=0)
button("vm_ed", tren("Бонусы и штрафы державы → в редакторе держав и вида", "Empire bonuses and penalties → in the empire & species editor"), x, y, w, 34,
       potential=M2, effect=ED_OPEN_AT(9, 2), sprite="GFX_dtp_btn_go", tt=ED_MOD_TT)
_vrow = 1
x, y, w = grid(0, cols=1, row0=_vrow)
button("vm_ped", tren("Бонусы и штрафы планеты → в редакторе планеты и системы", "Planet bonuses and penalties → in the planet & system editor"), x, y, w, 34,
       potential=M2, effect=PE_OPEN_AT(12, 2), sprite="GFX_dtp_btn_go",
       tt=tren("Открыть «Редактор планеты и системы» → «Модификаторы»: бонусы и штрафы самой игры для выбранной планеты, со сроком.",
               "Open the 'Planet & System Editor' → 'Modifiers': the game's own bonuses and penalties for the selected planet, with a duration."))
_vrow += 1
for gi, (c, head, spr, lst) in enumerate(VMODS):
    if c in ("c", "p"): continue               # 11.2.6: державные — в редакторе держав; 11.3: планетные — в редакторе планеты
    x, y, w = grid(0, cols=1, row0=_vrow); _vrow += 3
    lab("vm_h%d" % gi, head + "  §g%s, срок — панель справа§!" % ("держава A" if c == "c" else "выбранная планета"), x, y, w, potential=M2)
    obj, p = ("dtp_t", "res") if c == "c" else ("dtp_p", "planet")
    need_obj = N_TC() if c == "c" else N_TP()
    for i, (key, n) in enumerate(lst):
        x, y, w = grid(i, cols=3, row0=_vrow - 2)
        if key not in VSRC:
            continue                                          # модификатора нет в этой версии игры — кнопку не делаем
        hasT = "dtp_%s_hasmod = { M = %s }" % (c, key)
        button("vm_%s_on" % key, "✔ " + n, x, y, w, potential=T(4, hasT + "\n" + B("from", chk("dtp_modpage", 2))), allow=need_perm(p) + "\n" + need_obj,
               effect=act(p, B("event_target:%s" % obj, "remove_modifier = %s" % key), 6), sprite="GFX_dtp_btn_on",
               tt="Действует: %s. Нажмите, чтобы СНЯТЬ." % vdesc(key))
        button("vm_" + key, n, x, y, w, potential=T(4, "NOT = { %s }" % hasT + "\n" + B("from", chk("dtp_modpage", 2))), allow=need_perm(p) + "\n" + need_obj,
               effect=act(p, VAPPLY(obj, key), 5), sprite=spr, tt="Модификатор из игры «%s» (%s): %s." % (n, key, vdesc(key)))
# ---------- 5. Планета (выбранная в окне планеты/звезды)
# 11.3: всё про планету и систему — в «Редакторе планеты и системы» (своё окно, свой файл интерфейса)
area(5)
TP = "dtp_has_tp = yes"
PE_TT = tren("Открыть «Редактор планеты и системы»: тип и размер планеты, звезда, все залежи, районы, зоны, здания, аномалии, раскопки, специализация, природа и население — значками самой игры, с правилами игры (красная метка — обычно нельзя, ставится в принудительном режиме). Работает с любой планетой: выберите её в окне планеты кнопкой «Редактор планеты».",
             "Open the 'Planet & System Editor': planet type and size, star, every deposit, district, zone, building, anomaly, dig site, designation, natural features and population — with the game's own icons and rules (a red mark — normally forbidden, can be set in force mode). Works with any planet: pick it in the planet window with 'Planet editor'.")
x, y, w = grid(0, cols=1, row0=0)
button("pl_ed", tren("Открыть редактор планеты и системы", "Open the planet & system editor"), x, y, w, 40, potential=T(5), effect=PE_OPEN_AT(), sprite="GFX_dtp_btn_go", tt=PE_TT)
x, y, w = grid(0, cols=1, row0=1)
lab("pl_ed_d", tren("§YВ РЕДАКТОРЕ:§! тип планеты · размер и колония · звезда и система · залежи · районы · зоны районов · здания",
                    "§YIN THE EDITOR:§! planet type · size & colony · star & system · deposits · districts · district zones · buildings"), x, y + 8, w, potential=T(5))
x, y, w = grid(0, cols=1, row0=2)
lab("pl_ed_d2", tren("аномалии и места раскопок · специализация колонии · природа планеты · население — для любой планеты, не только своей",
                     "anomalies and dig sites · colony designation · planet features · population — for any planet, not only your own"), x, y + 2, w, potential=T(5))
x, y, w = grid(0, cols=1, row0=4)
lab("pl_empty", tren("§YКак выбрать планету:§! клик по любой планете или звезде → на полосе Toolpack под окном — «Редактор планеты».",
                    "§YHow to pick a planet:§! click any planet or star → on the Toolpack strip under its window — 'Planet editor'."), x, y, w,
    potential=T(5))
x, y, w = grid(0, cols=1, row0=5)
lab("pl_empty2", "§gС галактической карты: клик по значку станции → полоса Toolpack → «Выбрать звезду».§!", x, y, w, potential=T(5))
x, y, w = grid(0, cols=2, row0=7)
button("pl_mods", tren("Модификаторы планеты →", "Planet modifiers →"), x, y, w, 34, potential=T(5), sprite="GFX_dtp_btn_go",
       effect=PE_OPEN_AT(12, 1), tt=tren("Открыть редактор планеты на разделе «Модификаторы»: свои бонусы и штрафы планеты и модификаторы игры.", "Open the planet editor on 'Modifiers': Toolpack planet bonuses and penalties and the game's modifiers."))
x, y, w = grid(1, cols=2, row0=7)
_qw_ = (w - 12) // 3
for _j_, (_pt_, _pr_, _pe_) in enumerate([(1, "Тип планеты →", "Planet type →"), (4, "Залежи →", "Deposits →"), (7, "Здания →", "Buildings →")]):
    button("pl_q%d" % _pt_, tren(_pr_, _pe_), x + _j_ * (_qw_ + 6), y, _qw_, 34, potential=T(5), effect=PE_OPEN_AT(_pt_), sprite="GFX_dtp_btn_go",
           tt=tren("Открыть редактор планеты сразу на этом разделе.", "Open the planet editor right on this section."))

# ---------- 6. Флот
area(6)
TF = "dtp_has_tf = yes"
x, y, w = grid(0, cols=1)
pass  # подсказка перенесена в карточку цели
for i, (k, n, e, code, al, tt) in enumerate([
        ("rep", "Ремонт флота", B("event_target:dtp_f", "repair_percentage = 1", "repair_armor_percentage = 1", "repair_shield_percentage = 1"), 16, N_TF(), None),
        ("move", "Перенести к планете", B("event_target:dtp_f", "set_location = event_target:dtp_p"), 18, N_TF() + "\n" + N_TP(), "Мгновенно перенести флот к выбранной планете.")]):
    x, y, w = grid(i, row0=1)
    button("fl_" + k, n, x, y, w, potential=T(6), allow=need_perm("fleet") + "\n" + al, effect=act("fleet", e, code), tt=tt)
x, y, w = grid(2, row0=1)
arm_btn("fl_tr", "Передать флот → B", x, y, w, T(6), need_perm("fleet") + "\n" + N_TF() + "\n" + N_RCP(), "fl_tr", "Передать флот получателю.")
x, y, w = grid(0, row0=2)
arm_btn("fl_del", "Удалить флот", x, y, w, T(6), need_perm("fleet") + "\n" + N_TF(), "fl_del", "Удалить флот без обломков.")
for i, (fr, n) in enumerate([("0.1", "10%"), ("0.25", "25%"), ("0.5", "50%")]):
    x, y, w = grid(i, row0=3)
    button("fl_new%d" % i, "Новый флот державы: %s" % n, x, y, w, potential=T(6), allow=need_perm("fleet") + "\n" + N_TC(),
           effect=act("fleet", B("event_target:dtp_t", "create_fleet_from_naval_cap = { fraction = %s }" % fr), 17), tt="Флот из актуальных проектов кораблей державы (доля флотского лимита).")
x, y, w = grid(0, cols=2, row0=4)
button("fl_mrep", "Ремонт всех флотов державы", x, y, w, potential=T(6), allow=need_perm("fleet") + "\n" + N_TC(),
       effect=act("fleet", B("event_target:dtp_t", B("every_owned_fleet", "repair_percentage = 1", "repair_armor_percentage = 1", "repair_shield_percentage = 1")), 16))
x, y, w = grid(1, cols=2, row0=4)
arm_btn("mass_fl", "Все военные флоты державы → B", x, y, w, T(6), need_perm("fleet") + "\n" + N_TC() + "\n" + N_RCP() + "\n" + N_DIFF(), "mass_fl", "Передать все военные флоты.")
# 11.8: КОНСТРУКТОР ФЛОТА И АРМИЙ — во вкладке «Флот и армии» редактора держав (editor3.py). Здесь — кнопка открытия,
# список типов кораблей (из файлов игры) и общие куски для окна флота игры («+ N кораблей»).
import eddata as _edf
_edf.INLINE_ROOT = os.path.join(VC, "inline_scripts")      # 12.0: разворачивать inline_script в файлах игры
_SZ = _edf.top(os.path.join(VC, "ship_sizes/*.txt"))
FTYPES = [(c, k) for c, ks in (
    (1, ("corvette", "frigate", "destroyer", "cruiser", "battleship", "titan", "juggernaut", "colossus")),
    (2, tuple("%s_stage_%d" % (b, s) for b in ("mauler", "weaver", "harbinger", "stinger") for s in (1, 2, 3)) + ("bio_titan",)),
    (3, ("offspring_corvette", "offspring_destroyer", "offspring_cruiser", "offspring_battleship", "offspring_mauler_stage_1", "offspring_weaver_stage_1",
         "offspring_harbinger_stage_1", "offspring_stinger_stage_1", "ember_cruiser", "ember_battleship", "paladin_ship", "star_eater",
         "science", "constructor", "colonizer", "transport"))) for k in ks if k in _SZ]
# 11.8.1: свои готовые проекты (global_ship_designs, is_event_design — в списках проектов держав не видны) — запасной образец
# в принудительном режиме, если тип не изучен ни у кого. Детали — лучшие обычные из дерева технологий, подходящие размеру.
FPRE = _edf.prebuilt_designs(VC, [k for c, k in FTYPES])
for _d in {v["name"]: v for v in FPRE.values()}.values(): loc(_d["name"], "DTP: $%s$" % _d["first"])
FSLOTS = 12                  # проектов одного типа на выбор (по номерам: имя проекта игра в текст не отдаёт — проверено 06.11)
# 11.8.2: общие куски конструктора — scripted effects (раньше цепочка по 49 типам копировалась в каждую кнопку)
# dtp_fpany: область — держава-владелец; from — игрок: любой проект владельца выбранного типа → dtp_fproto
EFF.append(B("dtp_fpany", *[B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_fz", i))),
                              B("random_owned_design", B("limit", "is_ship_size = %s" % k), "save_event_target_as = dtp_fproto")) for i, (c, k) in enumerate(FTYPES)]))
# dtp_ffill_a / dtp_ffill_b: область — держава A / получатель B: список её проектов выбранного типа → dtp_fa_N / dtp_fb_N.
# Вызываются при выборе типа и при смене A/B (раньше после смены A список оставался от прежней державы).
def _ffill(s):
    clr = ["if = { limit = { exists = event_target:dtp_f%s_%d } clear_global_event_target = dtp_f%s_%d }" % (s, n, s, n) for n in range(1, FSLOTS + 1)]
    slots = "\n".join(B("if" if n == 1 else "else_if", B("limit", "NOT = { exists = event_target:dtp_f%s_%d }" % (s, n)), "save_global_event_target_as = dtp_f%s_%d" % (s, n))
                      for n in range(1, FSLOTS + 1))
    EFF.append(B("dtp_fclr_" + s, *clr))
    return B("dtp_ffill_" + s, "dtp_fclr_%s = yes" % s, *[B("if" if i == 0 else "else_if", B("limit", B("from", chk("dtp_fz", i))),
                                         B("every_owned_design", B("limit", "is_ship_size = %s" % k), slots)) for i, (c, k) in enumerate(FTYPES)])
EFF.append(_ffill("a")); EFF.append(_ffill("b"))
def FPROTO(owner):
    """Образец для новых кораблей → event_target:dtp_fproto: выбранный проект №N (dtp_fn) или любой проект владельца выбранного типа (dtp_fz)."""
    by_n = [B("if" if n == 1 else "else_if", B("limit", B("from", chk("dtp_fn", n)), "exists = event_target:dtp_fa_%d" % n),
              B("event_target:dtp_fa_%d" % n, "save_event_target_as = dtp_fproto")) for n in range(1, FSLOTS + 1)]
    return "\n".join(by_n) + "\n" + B("if", B("limit", "NOT = { exists = event_target:dtp_fproto }"), B(owner, "dtp_fpany = yes"))
x, y, w = grid(0, cols=1, row0=5)
button("sh_open", tren("Открыть конструктор флота и армий", "Open the fleet & army builder"), x, y, w, 40, potential=T(6), effect=ED_OPEN_AT(14, 1), sprite="GFX_dtp_btn_go",
       tt=tren("Редактор держав → «Флот и армии»: любой тип корабля, любой проект державы A по номеру, проекты получателя B, копии корабля флота F, место, адмирал, правка флота F и армии.",
               "Empire editor → Fleets & armies: any ship type, any design of empire A by number, recipient B's designs, copies of fleet F's ship, location, admiral, editing fleet F and armies."))
confirm("fl_tr_ok", "передать флот получателю", 15, T(6), need_perm("fleet") + "\n" + N_RCP(), "fl_tr", B("event_target:dtp_f", "set_owner = event_target:dtp_r"), "fleet", 14)
confirm("fl_del_ok", "удалить флот", 15, T(6), need_perm("fleet"), "fl_del", B("event_target:dtp_f", "delete_fleet = this"), "fleet", 15)
confirm("mass_fl_ok", "все военные флоты державы → получатель", 15, T(6), need_perm("fleet") + "\n" + N_RCP(), "mass_fl",
        B("event_target:dtp_t", B("every_owned_fleet", B("limit", "dtp_military_fleet = yes"), "set_owner = event_target:dtp_r")), "fleet", 14)

# ---------- 7. Дипломатия (A = держава, B = получатель)
area(7)
R = "event_target:dtp_r"
DIPLO = [("contact", "Установить контакт", "establish_communications = %s" % R),
         ("op_p", "Отношение A→B +100", "add_opinion_modifier = { modifier = dtp_opinion_good who = %s }" % R),
         ("op_m", "Отношение A→B −100", "add_opinion_modifier = { modifier = dtp_opinion_bad who = %s }" % R),
         ("op_0", "Сбросить отношения", "remove_opinion_modifier = { modifier = dtp_opinion_good who = %s }\nremove_opinion_modifier = { modifier = dtp_opinion_bad who = %s }" % (R, R)),
         ("trust", "Доверие A→B +25", "add_trust = { amount = 25 who = %s }" % R),
         ("truce", "Перемирие A↔B", "set_truce = { target = %s type = war }" % R),
         ("untruce", "Снять перемирие", "end_truce = %s" % R),
         ("close", "Закрыть границы для B", "set_closed_borders = { who = %s status = yes }" % R),
         ("open", "Открыть границы для B", "set_closed_borders = { who = %s status = no }" % R),
         ("guar", "A гарантирует B", "guarantee_country = %s" % R)]
x, y, w = grid(0, cols=1)
pass  # подсказка перенесена в карточку цели
for i, (k, n, e) in enumerate(DIPLO):
    x, y, w = grid(i, row0=1)
    button("dp_" + k, n, x, y, w, potential=T(7), allow=need_perm("diplo") + "\n" + N_TC() + "\n" + N_RCP() + "\n" + N_DIFF(),
           effect=act("diplo", B("event_target:dtp_t", e), 19))
for i, (a, n, al, tt) in enumerate([("subj", "A → субъект B", N_DIFF(), "Сделать A вассалом B."), ("fed", "A выходит из федерации", "", "Убрать A из федерации."),
                                    ("war", "Война A → B", N_DIFF() + "\n" + N_FORCE(), "Объявить войну (цель — унижение), принудительный режим.")]):
    x, y, w = grid(i, row0=5)
    arm_btn(a, n, x, y, w, T(7), need_perm("diplo") + "\n" + N_TC() + ("\n" + N_RCP() if a != "fed" else "") + ("\n" + al if al else ""), a, tt)
# 10.9.0: БЕЛЫЙ МИР — как в игре при «статус-кво»: война A и B завершается без передачи систем, всем её участникам — выход из войны,
# A и B получают перемирие; всем игрокам — окно ведущего. Механика та же, что у резолюций сообщества (remove_war_participant).
WARSIDE = "OR = { AND = { is_war_participant = { who = event_target:dtp_t side = attackers } is_war_participant = { who = event_target:dtp_r side = defenders } } AND = { is_war_participant = { who = event_target:dtp_t side = defenders } is_war_participant = { who = event_target:dtp_r side = attackers } } }"
x, y, w = grid(0, row0=6)
button("dp_wpeace", "Белый мир A ↔ B", x, y, w, potential=T(7), sprite="GFX_dtp_btn_go",
       allow=need_perm("diplo") + "\n" + N_TC() + "\n" + N_RCP() + "\n" + N_DIFF() + "\n" + need("dtp_need_atwar", "A и B сейчас не воюют друг с другом", orchain(lambda k: B("event_target:dtp_tc_%d" % k, "is_at_war_with = event_target:dtp_rcp_%d" % k))),
       effect=act("diplo", "\n".join([
           B("event_target:dtp_t", "save_global_event_target_as = dtp_wp_a"), B("event_target:dtp_r", "save_global_event_target_as = dtp_wp_b"),
           B("event_target:dtp_t", B("every_war", B("limit", WARSIDE), B("every_war_participant", B("prev", "remove_war_participant = prev"))),
             "set_truce = { target = event_target:dtp_r type = war }"),
           'log = "DTP DIPLO: white peace"',
           B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes"), "country_event = { id = dtp.1009 }")]), 19),
       tt="Завершить войну между A и B белым миром (статус-кво): никто ничего не получает, все участники этой войны выходят из неё, A и B получают перемирие. Всем игрокам придёт окно ведущего. Работает и между игроками, и с ИИ.")
x, y, w = grid(1, cols=3, row0=6)
lab("dp_lim", "§gдержава A и получатель B — в карточке сверху§!", x + 4, y + 4, 2 * w + 6, potential=T(7))
confirm("subj_ok", "A становится субъектом B", 15, T(7), need_perm("diplo") + "\n" + N_RCP(), "subj", B("event_target:dtp_t", "set_subject_of = { who = %s }" % R), "diplo", 19)
confirm("fed_ok", "A выходит из федерации", 15, T(7), need_perm("diplo"), "fed", B("event_target:dtp_t", "remove_from_federation = yes"), "diplo", 19)
confirm("war_ok", "объявить войну A → B", 15, T(7), need_perm("diplo") + "\n" + N_FORCE(), "war",
        B("event_target:dtp_t", "declare_war = { target = %s attacker_war_goal = wg_humiliation }" % R), "diplo", 19)

# ---------- 8. Государство
area(8)
for i, (k, n, e, code, al) in enumerate([
        ("tech", "Копировать технологии у B", "copy_techs_from = { target = %s }" % R, 21, N_RCP()),
        ("trad", "Копировать традиции у B", "copy_traditions_from = { target = %s }" % R, 21, N_RCP()),
        ("perk", "Копировать перки у B", "copy_ascension_perks_from = { target = %s }" % R, 21, N_RCP()),
        ("pol", "Сбросить откаты политик", "reset_policy_cooldowns = yes", 28, ""),
        ("gov", "Разблокировать правительство", "set_government_cooldown = no", 28, "")]):
    x, y, w = grid(i, row0=4)
    button("st_" + k, n, x, y, w, potential=T(8), allow=need_perm("state") + "\n" + N_TC() + ("\n" + al if al else ""),
           effect=act("state", B("event_target:dtp_t", e), code))
x, y, w = grid(5, row0=4)
button("st_force_on", "Принуд. режим: ВКЛ", x, y, w, potential=T(8, B("from", "NOT = { has_country_flag = dtp_force_mode }")), allow=need_perm("force"),
       effect=B("from", B("if", B("limit", "dtp_has_perm = { P = force }"), "set_country_flag = dtp_force_mode")) + "\ndtp_result = { CODE = 30 }", sprite="GFX_dtp_btn_warn",
       tt="Действия в обход правил игры: особые типы планет, класс звезды, этики без проверок, война, уничтожение колоний.")
button("st_force_off", "Принуд. режим: ВЫКЛ", x, y, w, potential=T(8, B("from", "has_country_flag = dtp_force_mode")),
       effect=B("from", "remove_country_flag = dtp_force_mode") + "\ndtp_result = { CODE = 30 }", sprite="GFX_dtp_btn_on")
# 11.2: этики, форма правления, гражданские модели и всё о виде — в отдельном окне «Редактор держав и вида»
ED_OPEN = ED_OPEN_AT()
ED_TT = tren("Открыть «Редактор держав и вида» — окно как в редакторе держав игры: этики, форма правления, гражданские модели, традиции, перки, политика, черты и права вида, портрет, облик кораблей и городов, флаг, название, модификаторы. Редактируется держава A. Панель DTP при этом закроется.", "Open the Empire & Species Editor — a window like the game's empire designer: ethics, authority, civics, traditions, perks, policies, species traits and rights, portrait, ship and city style, flag, name, modifiers. Empire A is edited. The DTP panel closes.")
def ed_open_btn(tab, name, row0, tabset=None):
    x, y, w = grid(0, cols=1, row0=row0)
    button(name, tren("Открыть редактор держав и вида", "Open the empire & species editor"), x, y, w, 40, potential=T(tab), effect=ED_OPEN, sprite="GFX_dtp_btn_go", tt=ED_TT)
    x, y, w = grid(0, cols=1, row0=row0 + 1)
    lab(name + "_d", tren("§YВ РЕДАКТОРЕ:§! этики и правление · гражданские модели · традиции · перки возвышения · политика",
                        "§YIN THE EDITOR:§! ethics & authority · civics · traditions · ascension perks · policies"), x, y + 8, w, potential=T(tab))
    x, y, w = grid(0, cols=1, row0=row0 + 2)
    lab(name + "_d2", tren("черты, права и портрет вида (любого вида державы) · облик кораблей и городов · флаг и название · модификаторы державы",
                         "species traits, rights and portrait (any species of the empire) · ship and city style · flag and name · empire modifiers"), x, y + 2, w, potential=T(tab))
ed_open_btn(8, "st_ed", 0)
x, y, w = grid(0, cols=1, row0=3)
lab("st_hdr", tren("§YДЕРЖАВА A§!  §gтехнологии, традиции, перки, откаты и принудительный режим§!", "§YEMPIRE A§!  §gtechnologies, traditions, perks, cooldowns and force mode§!"), x, y + 6, w, potential=T(8))

x, y, w = grid(0, cols=1, row0=11)
for i, (k, n, e, tt) in enumerate([("fin", "Завершить исследования A", "finish_all_researches = yes", "Мгновенно завершить все текущие исследования державы A."),
                                   ("half", "Исследования A +50%", "progress_all_researches = 0.5", "Продвинуть текущие исследования A на половину."),
                                   ("inc_e", "A: +год дохода энергии", "add_monthly_resource_mult = { resource = energy value = 12 min = 0 max = 1000000 }", "Единовременно — 12 месячных доходов энергии."),
                                   ("inc_a", "A: +год дохода сплавов", "add_monthly_resource_mult = { resource = alloys value = 12 min = 0 max = 1000000 }", "Единовременно — 12 месячных доходов сплавов.")]):
    x, y, w = grid(i, cols=4, row0=6)
    button("st2_" + k, n, x, y, w, potential=T(8), allow=need_perm("state") + "\n" + N_TC(), effect=act("state", B("event_target:dtp_t", e), 21 if i < 2 else 1),
           sprite="GFX_dtp_btn_go", tt=tt)

# ---------- 9. Расы
area(9)
SP = B("event_target:dtp_t", B("owner_species", "save_event_target_as = dtp_sp"))

# ---------- 10. Ивенты — 10.9.0: раздел убран. Его кнопки дублировали другие разделы: залежь — «Планета», ремонт — «Флот»,
# ресурсы/наука — «Ресурсы», стабильность — «Модификаторы», объявления — «Мастер игры»; «Мирное предложение» стало
# настоящим «Белым миром» в «Дипломатии». События каталога (dtp.1001…) остаются в файлах для старых сохранений.


# ---------- 13. Правление (форма правления, гражданские модели, указы)
area(13)
AUTHS = [("auth_democratic", "Демократия"), ("auth_oligarchic", "Олигархия"), ("auth_dictatorial", "Диктатура"), ("auth_imperial", "Империя"),
         ("auth_corporate", "Корпорация"), ("auth_hive_mind", "Коллективный разум"), ("auth_machine_intelligence", "Машинный разум")]
CIVICS = [("civic_technocracy", "Технократия"), ("civic_meritocracy", "Меритократия"), ("civic_mining_guilds", "Гильдии шахтёров"), ("civic_agrarian_idyll", "Аграрная идиллия"),
          ("civic_beacon_of_liberty", "Маяк свободы"), ("civic_imperial_cult", "Имперский культ"), ("civic_police_state", "Полицейское государство"), ("civic_warrior_culture", "Культура воинов"),
          ("civic_distinguished_admiralty", "Адмиралтейство"), ("civic_citizen_service", "Гражданская служба"), ("civic_efficient_bureaucracy", "Эффект. бюрократия"), ("civic_parliamentary_system", "Парламент"),
          ("civic_slaver_guilds", "Гильдии работорговцев"), ("civic_exalted_priesthood", "Жречество"), ("civic_philosopher_king", "Король-философ"), ("civic_merchant_guilds", "Гильдии торговцев"),
          ("civic_inwards_perfection", "Внутр. совершенство"), ("civic_fanatic_purifiers", "Фанатичные очистители"), ("civic_barbaric_despoilers", "Варвары-грабители"), ("civic_functional_architecture", "Функц. архитектура")]
EDICTS = [("map_the_stars", "Карта звёзд"), ("research_subsidies", "Субс. науке"), ("mining_subsidies", "Субс. добыче"), ("farming_subsidies", "Субс. фермам"),
          ("industrial_subsidies", "Субс. промышл."), ("capacity_subsidies", "Субс. энергии"), ("fleet_supremacy", "Флот превыше"), ("diplomatic_grants", "Диплом. гранты")]
def gov_prep(k):
    """10.8.2: change_government молча не срабатывает, если этики запрещены формой правления (possible в authorities) —
    сначала приводим этики к допустимым (замена с тем же числом очков)."""
    def swap(pairs): return [B("if", B("limit", "has_ethic = %s" % a), "country_remove_ethic = %s" % a, "country_add_ethic = %s" % b) for a, b in pairs]
    if k in ("auth_hive_mind", "auth_machine_intelligence"):
        return [B("if", B("limit", "NOT = { has_ethic = ethic_gestalt_consciousness }"), "shift_ethic = ethic_gestalt_consciousness")]
    out = [B("if", B("limit", "has_ethic = ethic_gestalt_consciousness"), "country_remove_ethic = ethic_gestalt_consciousness",
             "country_add_ethic = ethic_fanatic_pacifist", "country_add_ethic = ethic_materialist")]
    # 12.0 (4.6): абсолютные этики (3 очка) — тоже меняются на допустимые
    if k == "auth_democratic":
        out += swap([("ethic_absolute_authoritarian", "ethic_absolute_egalitarian"), ("ethic_fanatic_authoritarian", "ethic_fanatic_egalitarian"), ("ethic_authoritarian", "ethic_egalitarian")])
    elif k in ("auth_dictatorial", "auth_imperial"):
        out += swap([("ethic_absolute_egalitarian", "ethic_absolute_authoritarian"), ("ethic_fanatic_egalitarian", "ethic_fanatic_authoritarian"), ("ethic_egalitarian", "ethic_authoritarian")])
    else:   # олигархия, корпорация: нельзя фанатичные и абсолютные эгалитаризм/авторитаризм
        out += swap([("ethic_absolute_egalitarian", "ethic_egalitarian"), ("ethic_absolute_authoritarian", "ethic_authoritarian"),
                     ("ethic_fanatic_egalitarian", "ethic_egalitarian"), ("ethic_fanatic_authoritarian", "ethic_authoritarian")])
    return out
# 11.2.6: указы — в разделе «Государство» (разделы «Правление» и «Расы» убраны: всё это теперь в редакторе)
area(8)
x, y, w = grid(0, cols=1, row0=7)
lab("gv_h3", "§YУКАЗЫ§!  §gвключить у A бесплатно; выключаются в окне указов игры§!", x, y + 6, w, potential=T(8))
for i, (k, n) in enumerate(EDICTS):
    x, y, w = grid(i, cols=4, row0=8)
    button("ed_%s_on" % k, "✔ " + n, x, y, w, potential=T(8, "dtp_tc_has_edict = { E = %s }" % k), sprite="GFX_dtp_btn_on")
    button("ed_" + k, "+ " + n, x, y, w, potential=T(8, "NOT = { dtp_tc_has_edict = { E = %s } }" % k), allow=need_perm("state") + "\n" + N_TC(),
           effect=act("state", B("event_target:dtp_t", "add_edict = %s" % k), 41), tt="Включить указ «%s» державе A." % n)


# ---------- 14. Постройки — 11.3: в «Редакторе планеты и системы»


# ---------- 15. Главная: стартовая точка — цель (карточка сверху), разделы, быстрые и недавние действия
area(15)
RI = {k: i + 1 for i, (k, n, s) in enumerate(RES)}
x, y, w = grid(0, cols=1, row0=0)
lab("hm_h0", "§YРАЗДЕЛЫ§!  §gкуда перейти§!", x, y, w, potential=T(15))
CATS = [(3, "Экономика", "ресурсы и бонусы"), (5, "Миры", "планеты, постройки"), (6, "Флоты", "ремонт и передача"),
        (8, "Держава", "этики, правление, виды"), (1, "Системы", "отметки на карте"), (16, "Мастер игры", "для ведущего")]
for i, (t, n, d) in enumerate(CATS):
    x, y, w = grid(i, cols=3, row0=1)
    button("hm_cat%d" % t, n, x, y, w, 32, potential=T(15), effect=GOTO(t) + ("\ndtp_mlist = yes" if t == 1 else ""),
           sprite="GFX_dtp_tile%d" % t, tt="«%s» — %s" % (n, d))
x, y, w = grid(0, cols=1, row0=3)
lab("hm_h1", "§YБЫСТРО: + РЕСУРСЫ ДЕРЖАВЕ A§!  §gколичество — в панели «Число» справа§!", x, y, w, potential=T(15))
for i, rk in enumerate(["energy", "minerals", "alloys", "influence", "unity", "consumer_goods"]):
    x, y, w = grid(i, cols=3, row0=4)
    rn = dict((k, n) for k, n, s in RES)[rk]
    button("hm_r_" + rk, "+ " + rn, x, y, w, potential=T(15), allow=need_perm("res") + "\n" + N_TC(), sprite="GFX_dtp_btn_go",
           effect=B("from", setv("dtp_res", RI[rk]), setv("dtp_lastop", 1), setv("dtp_lastres", RI[rk]), setv("dtp_lastamt", "dtp_amount")) + "\n" + act("res", "dtp_res_do = { OP = add }", 1),
           tt="Добавить державе A: %s × число из панели «Число» (сейчас [From.dtp_amount])." % rn)
x, y, w = grid(0, cols=1, row0=6)
lab("hm_h4", "§YНЕДАВНЕЕ§!", x, y, w, potential=T(15))
x, y, w = grid(0, cols=1, row0=7)
lab("hm_rr0", "§gВы ещё ничего не делали с ресурсами — здесь появится кнопка повтора.§!", x, y, w, potential=T(15, B("from", "NOT = { is_variable_set = dtp_lastop }")))
for oi, (op, sign) in enumerate([("add", "+"), ("sub", "−"), ("set", "=")]):
    for ri, (rk, rn, rs) in enumerate(RES):
        button("hm_rr_%s_%d" % (op, ri + 1), "↻ Повторить: %s [From.dtp_lastamt] %s для A" % (sign, rn), x, y, w,
               potential=T(15, B("from", chk("dtp_lastop", oi + 1), chk("dtp_lastres", ri + 1))), allow=need_perm("res") + "\n" + N_TC(),
               effect=B("from", setv("dtp_res", ri + 1), setv("dtp_amount", "dtp_lastamt")) + "\n" + act("res", "dtp_res_do = { OP = %s }" % op, oi + 1), sprite="GFX_dtp_btn_go")
x, y, w = grid(0, cols=3, row0=8)
button("hm_log", "Журнал действий →", x, y, w, potential=T(15), effect=GOTO(12))
x, y, w = grid(1, cols=3, row0=8)
button("hm_sys", "Отмечено: [From.dtp_mcount] →", x, y, w, potential=T(15), effect=GOTO(1) + "\ndtp_mlist = yes")
x, y, w = grid(2, cols=3, row0=8)
button("hm_rules", "Правила партии", x, y, w, potential=T(15), effect=B("from", "country_event = { id = dtp.1240 }"), sprite="GFX_dtp_btn_go",
       tt="Открыть окно с правилами, которые сейчас действуют: запрет войн и срок, таймер сессии, личные запрет или защита вашей державы. Доступно всем игрокам, права не нужны.")
x, y, w = grid(0, cols=1, row0=9)
lab("hm_h5", "§YРЕЖИМ§!", x, y, w, potential=T(15))
x, y, w = grid(0, cols=1, row0=10)
button("hm_f_on", "Принудительный режим: выключен — включить", x, y, w, potential=T(15, B("from", "NOT = { has_country_flag = dtp_force_mode }")), allow=need_perm("force"),
       effect=B("from", B("if", B("limit", "dtp_has_perm = { P = force }"), "set_country_flag = dtp_force_mode")) + "\ndtp_result = { CODE = 30 }", sprite="GFX_dtp_btn_warn",
       tt="Снимает проверки игры: особые типы планет, класс звезды, этики, правление, война.")
button("hm_f_off", "Принудительный режим ВКЛЮЧЁН — выключить", x, y, w, potential=T(15, B("from", "has_country_flag = dtp_force_mode")),
       effect=B("from", "remove_country_flag = dtp_force_mode") + "\ndtp_result = { CODE = 30 }", sprite="GFX_dtp_btn_on")
x, y, w = grid(0, cols=1, row0=11)
lab("hm_noacc", "§RУ вас нет прав.§! Раздел «Доступ»: станьте ХОСТом или попросите права у ХОСТа.", x, y, w, potential=T(15, B("from", "NOT = { dtp_has_any_perm = yes }")))


# ---------- 16. Мастер игры: инструменты ведущего партии (право «Мастер игры», у ХОСТа — всегда)
area(16)
G1 = T(16, B("from", "NOT = { check_variable = { which = dtp_gmpage value >= 2 } }"))
G2 = T(16, B("from", chk("dtp_gmpage", 2)))
GM = lambda: need_perm("gm")
P = "event_target:dtp_p"
# 12.1.3: держава чудищ создаётся эффектом самой игры (create_amoeba_country и т.п. из leviathan_scripted_effects):
# раньше при выключенных в настройках галактики монстрах кнопка ничего не создавала, но писала «ГОТОВО»
VCREATE = {"amoeba_country": "create_amoeba_country", "crystal_country": "create_crystal_country", "tiyanki_country": "create_tiyanki_country",
           "drone_country": "create_drone_country", "cloud_country": "create_cloud_country"}
def monster(country, fleetname, ships):
    """Флот монстров как в игре (spawn_from_location_* из grand_archive_effects), у выбранной планеты."""
    body = "\n".join(B("while", "count = %d" % n, B("create_ship", 'design = "%s"' % d)) if n > 1 else B("create_ship", 'design = "%s"' % d) for d, n in ships)
    mk = ("%s = yes\n" % VCREATE[country]) if country in VCREATE else ""
    return mk + B("if", B("limit", "exists = event_target:%s" % country),
             B("event_target:%s" % country, B("create_fleet", 'name = "%s"' % fleetname,
               B("effect", "set_owner = event_target:%s" % country, body, "set_location = %s" % P))), 'log = "DTP GM: spawned %s"' % fleetname) + "\n" + \
           B("else", 'log = "DTP GM: no %s in this galaxy"' % country)
MON = [("amoeba", "Космические амёбы", monster("amoeba_country", "NAME_Space_Amoeba_plural", [("NAME_Small_Space_Organism_Orange", 2), ("NAME_Large_Space_Organism_Orange", 4)])),
       ("crystal", "Кристаллические сущности", monster("crystal_country", "NAME_Sapphire_Lurkers", [("NAME_Small_Crystal_Entity_Blue", 1), ("NAME_Medium_Crystal_Entity_Blue", 2), ("NAME_Large_Crystal_Entity_Blue", 4)])),
       ("tiyanki", "Стадо тиянки", monster("tiyanki_country", "NAME_Tiyanki_Space_Whale", [("NAME_Tiyanki_Cow", 1), ("NAME_Tiyanki_Bull", 2), ("NAME_Tiyanki_Calf", 4)])),
       ("afleet", "Флот державы A", B("create_military_fleet", "owner = event_target:dtp_t", "scaled_size = 0.5", B("effect", "set_location = %s" % P)))]
x, y, w = grid(0, cols=1)
lab("gm_h1", "§YУГРОЗЫ И ФЛОТЫ§!  §gпоявятся у выбранной планеты (окно планеты → «Выбрать»)§!", x, y, w - 236, potential=G1)
button("gm_allthreats", "Все угрозы…", x + w - 230, y - 2, 230, 30, potential=G1, effect=PE_OPEN_AT(14), sprite="GFX_dtp_btn_go",
       tt="Открыть вкладку «Угрозы» редактора планеты: стаи чудищ, левиафаны (драконы, звезданит, межпространственный ужас, призрак…), космические бури и ситуации игры (нехватки ресурсов, восстание на планете) — с картинками игры, ×1 / ×3 / ×10 флотов за нажатие. Место — выбранная планета.")
for i, (k, n, body) in enumerate(MON):
    x, y, w = grid(i, cols=4, row0=1)
    button("gm_m_" + k, n, x, y, w, potential=G1, allow=GM() + "\n" + N_TP() + ("\n" + N_TC() if k == "afleet" else ""),
           effect=act("gm", body, 48), sprite="GFX_dtp_btn_warn" if k != "afleet" else "GFX_dtp_btn",
           tt="Создать у выбранной планеты: %s. Монстры появляются, только если такие существа есть в этой галактике (настройки при создании партии)." % n)
x, y, w = grid(0, cols=1, row0=2)
lab("gm_h2", "§YКАРТА И РАЗВЕДКА§!", x, y, w, potential=G1)
for i, (k, n, body, al, tt) in enumerate([
        ("map", "Открыть карту для A", B("event_target:dtp_t", "clear_uncharted_space = event_target:dtp_s"), N_TC() + "\n" + N_TP(), "Убрать «неизведанное» для A вокруг системы выбранной планеты."),
        ("intel", "Разведка A о B +100", B("event_target:dtp_t", "add_intel = { amount = 100 who = event_target:dtp_r }"), N_TC() + "\n" + N_RCP(), "A узнаёт о B: +100 разведданных."),
        ("comm", "Контакт A со всеми", B("event_target:dtp_t", B("every_country", B("limit", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"),
            "establish_communications = prev")), N_TC(), "A устанавливает контакт со всеми державами галактики."),
        ("nebula", "Туманность у системы", B("event_target:dtp_s", B("create_nebula", "radius = 60")), N_TP(), "Создать туманность радиусом 60 вокруг системы выбранной планеты.")]):
    x, y, w = grid(i, cols=4, row0=3)
    button("gm_c_" + k, n, x, y, w, potential=G1, allow=GM() + "\n" + al, effect=act("gm", body, 49 if k != "nebula" else 55), tt=tt)
x, y, w = grid(0, cols=1, row0=4)
lab("gm_h3", "§YЛИДЕРЫ ДЕРЖАВЫ A§!", x, y, w, potential=G1)
LSP = B("event_target:dtp_t", B("owner_species", "save_event_target_as = dtp_lsp"))
for i, (k, n) in enumerate([("official", "Чиновник"), ("commander", "Командир"), ("scientist", "Учёный")]):
    x, y, w = grid(i, cols=4, row0=5)
    button("gm_l_" + k, "+ " + n + " (ур. 5)", x, y, w, potential=G1, allow=GM() + "\n" + N_TC(),
           effect=act("gm", LSP + "\n" + B("event_target:dtp_t", B("create_leader", "class = %s" % k, "species = event_target:dtp_lsp", "name = random", "skill = 5")), 50),
           tt="Создать державе A лидера класса «%s» 5-го уровня." % n)
x, y, w = grid(3, cols=4, row0=5)
button("gm_l_xp", "Опыт всем лидерам +1000", x, y, w, potential=G1, allow=GM() + "\n" + N_TC(),
       effect=act("gm", B("event_target:dtp_t", B("every_owned_leader", "add_experience = 1000")), 50))
x, y, w = grid(0, cols=1, row0=6)
lab("gm_h4", "§YПЛАНЕТА И СИСТЕМА§!  §gвыбранная планета§!", x, y, w, potential=G1)
for i, (k, n, body, al, code, tt) in enumerate([
        ("col", "Колония державы A здесь", LSP + "\n" + B(P, B("if", B("limit", "NOT = { exists = owner }"), "create_colony = { owner = event_target:dtp_t species = event_target:dtp_lsp }")),
            N_TC() + "\n" + N_TP(), 53, "Основать колонию A на выбранной незаселённой планете (основной вид A)."),
        ("cap", "Сделать столицей A", B(P, B("if", B("limit", "exists = owner", "owner = { is_same_value = event_target:dtp_t }"), "set_capital = yes")),
            N_TC() + "\n" + N_TP(), 51, "Перенести столицу A на выбранную планету (она должна принадлежать A)."),
        ("sb_up", "Станция системы → цитадель", B("event_target:dtp_s", B("if", B("limit", "exists = starbase"), B("starbase", "set_starbase_size = starbase_citadel"))),
            N_TP(), 54, "Поднять главную станцию системы выбранной планеты до цитадели."),
        ("sb_new", "Застава державы A", B("event_target:dtp_s", B("if", B("limit", "NOT = { exists = starbase }"), "create_starbase = { owner = event_target:dtp_t size = starbase_outpost }")),
            N_TC() + "\n" + N_TP(), 54, "Построить заставу A в ничьей системе выбранной планеты.")]):
    x, y, w = grid(i, cols=4, row0=7)
    button("gm_p_" + k, n, x, y, w, potential=G1, allow=GM() + "\n" + al, effect=act("gm", body, code), tt=tt)
x, y, w = grid(0, cols=1, row0=8)
lab("gm_h5", "§YСУДЬБЫ ДЕРЖАВ§!  §gнеобратимо — с подтверждением§!", x, y, w, potential=G1)
x, y, w = grid(0, cols=4, row0=9)
button("gm_storm", "Космический шторм", x, y, w, potential=G1, allow=GM(), effect=act("gm", "spawn_random_storm_weighted = yes", 55),
       tt="Запустить случайный космический шторм (нужно дополнение Cosmic Storms; без него ничего не произойдёт).")
x, y, w = grid(1, cols=4, row0=9)
button("gm_peace", "Сбросить отношения A со всеми", x, y, w, potential=G1, allow=GM() + "\n" + N_TC(),
       effect=act("gm", B("every_country", B("limit", "NOT = { is_same_value = event_target:dtp_t }"),
                          "clear_relations = { target = event_target:dtp_t relations = { defensive_pact migration_access } }"), 19),
       tt="Разорвать оборонительные пакты и миграционные договоры державы A со всеми.")
x, y, w = grid(2, cols=4, row0=9)
arm_btn("gm_kill", "Уничтожить державу A", x, y, 2 * w + 6, G1, GM() + "\n" + N_TC() + "\n" + N_FORCE() + "\n" +
        need("dtp_need_ai", "Нельзя уничтожить державу живого игрока", B("event_target:dtp_t", "is_ai = yes") if False else "dtp_tc_ai = yes"),
        "gm_kill", "Полностью удалить державу A из игры (только ИИ, принудительный режим).", sprite="GFX_dtp_btn_danger")
confirm("gm_kill_ok", "УНИЧТОЖИТЬ державу A — это необратимо", 15, G1, GM() + "\n" + N_FORCE(), "gm_kill",
        B("event_target:dtp_t", B("if", B("limit", "is_ai = yes"), "destroy_country = yes")), "gm", 52)
x, y, w = grid(0, cols=1, row0=10)
lab("gm_h6", "§YСИТУАЦИИ ИГРЫ§!  §gнастоящие ситуации Stellaris — появятся в журнале ситуаций державы§!", x, y, w, potential=G1)
for i, (k, n, body, al, tt) in enumerate([
        ("energy", "Энергетический кризис A", B("event_target:dtp_t", "start_situation = { type = situation_energy_deficit target = event_target:dtp_t }"), N_TC(), "Запустить у A ситуацию «дефицит энергии»."),
        ("food", "Голод у A", B("event_target:dtp_t", "start_situation = { type = situation_food_deficit target = event_target:dtp_t }"), N_TC(), "Запустить у A ситуацию «дефицит пищи»."),
        ("minerals", "Нехватка минералов A", B("event_target:dtp_t", "start_situation = { type = situation_mineral_deficit target = event_target:dtp_t }"), N_TC(), "Запустить у A ситуацию «дефицит минералов»."),
        ("revolt", "Восстание на планете", B(P, B("if", B("limit", "exists = owner"), B("owner", "start_situation = { type = situation_planetary_revolt target = %s }" % P))), N_TP(),
            "Запустить восстание на выбранной планете (у её владельца).")]):
    x, y, w = grid(i, cols=4, row0=11)
    button("gm_s_" + k, n, x, y, w, potential=G1, allow=GM() + "\n" + al, effect=act("gm", body, 55), sprite="GFX_dtp_btn_danger", tt=tt)


# страницы раздела
GMP = lambda pg: B("from", "NOT = { check_variable = { which = dtp_gmpage value >= 2 } }") if pg == 1 else B("from", chk("dtp_gmpage", pg))
for pg, n in [(1, "Угрозы"), (2, "Организатор"), (3, "Правила"), (4, "Сводка"), (5, "Сенат")]:
    xx = CX0 + CWF - (5 - pg + 1) * 100
    button("gm_pg%d_on" % pg, n, xx, 54, 96, 30, potential=T(16, GMP(pg)), sprite="GFX_dtp_btn_on")
    button("gm_pg%d" % pg, n, xx, 54, 96, 30, potential=T(16, "NOT = { %s }" % GMP(pg)), sprite="GFX_dtp_btn",
           effect=B("from", setv("dtp_gmpage", pg), B("if", B("limit", "NOT = { is_variable_set = dtp_ry }"), setv("dtp_ry", 5)) if pg == 3 else
           B("if", B("limit", "NOT = { is_variable_set = dtp_cst }"), setv("dtp_cst", 1)) if pg == 4 else "") + ("\ndtp_gc_scan = yes" if pg == 5 else ""))
# ---- страница 2: организатор партии
PLAYERS = lambda body: B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes"), body)
ANN = [(1101, "Перерыв", "Перерыв в игре", "Ведущий объявил перерыв. Игра на паузе — вернёмся примерно через 10 минут."),
       (1102, "Сохраняемся", "Сохранение и перезапуск", "Ведущий сохраняет партию и перезапускает сессию. Не выходите из лобби."),
       (1103, "Войны разрешены", "Войны игроков разрешены", "С этого момента игроки могут объявлять войны. Правило запрета войн больше не действует."),
       (1104, "Войны запрещены", "Войны игроков запрещены", "Войны игроков запрещены до особого объявления ведущего. §RПравило работает:§! кнопка «Объявить войну» заблокирована; если война всё же начнётся, все получат оповещение, а ведущий может наказать нарушителя."),
       (1105, "Предупреждение", "Предупреждение ведущего", "Ведущий напоминает о правилах партии. Повторное нарушение может привести к санкциям."),
       (1106, "Скоро конец сессии", "Сессия скоро закончится", "До конца сегодняшней сессии осталось немного времени. Завершайте дела."),
       (1107, "Следующая сессия", "Сессия окончена", "Сессия окончена. Сохранение у ХОСТа, продолжим в следующий раз в то же время."),
       (1108, "Игра окончена", "Игра окончена", "Партия завершена. Спасибо всем за игру!"),
       (1109, "Созыв сообщества", "Созыв Галактического сообщества", "Созывается Галактическое сообщество! Делегаты всех держав — к столу переговоров: обсуждаем резолюции и голосуем."),
       (1110, "Зайдите в войс", "Все в голосовой канал", "Ведущий просит всех игроков зайти в голосовой канал. Нужно обсудить важное."),
       (1111, "Голосование", "Голосование игроков", "Ведущий проводит голосование. Ответьте в голосовом канале или в чате партии."),
       (1112, "Саммит держав", "Дипломатический саммит", "Лидеры держав, соберитесь на саммит в голосовом канале для переговоров."),
       (1113, "Кризис близко", "Надвигается кризис", "Ведущий предупреждает: надвигается кризис галактического масштаба. Готовьте флоты и союзы."),
       (1114, "Ведущий отошёл", "Ведущий отошёл", "Ведущий ненадолго отошёл. Не начинайте войн и крупных операций до его возвращения."),
       (1115, "Ведущий вернулся", "Ведущий вернулся", "Ведущий снова в игре. Партия продолжается."),
       (1116, "Проверка готовности", "Проверка готовности", "Ведущий проверяет, все ли готовы продолжать. Ответьте кнопкой ниже — ведущий увидит ваш ответ.")]
x, y, w = grid(0, cols=1)
lab("go_h1", "§YОБЪЯВЛЕНИЯ ВСЕМ ИГРОКАМ§!  §gокно с текстом откроется у каждого игрока§!", x, y, w, potential=G2)
for i, (eid, n, t, d) in enumerate(ANN):
    x, y, w = grid(i, cols=4, row0=1)
    _rule = {1103: "remove_global_flag = dtp_rule_nopvp\nremove_global_flag = dtp_rule_forever\nremove_global_flag = dtp_rule_was",
             1104: "set_global_flag = dtp_rule_nopvp\nset_global_flag = dtp_rule_forever\nset_global_flag = dtp_rule_was"}.get(eid, "")
    _rtt = ""
    button("go_a%d" % eid, n, x, y, w, potential=G2, allow=GM(), effect=act("gm", (_rule + "\n" if _rule else "") + PLAYERS("country_event = { id = dtp.%d }" % eid), 13, False),
           sprite="GFX_dtp_ann_%d" % eid, tt="Показать всем игрокам окно «%s»: %s%s" % (t, d, _rtt))
x, y, w = grid(0, cols=1, row0=5)
lab("go_h2", "§YБАЛАНС ИГРОКОВ§!", x, y, w, potential=G2)
PACK = "add_resource = { energy = 5000 minerals = 5000 alloys = 2000 influence = 300 unity = 1000 }"
for i, (k, n, body, al, code, tt) in enumerate([
        ("pack_a", "Пакет поддержки A", B("event_target:dtp_t", PACK), N_TC(), 1, "A получает: 5000 энергии, 5000 минералов, 2000 сплавов, 300 влияния, 1000 единства."),
        ("pack_all", "Пакет поддержки всем игрокам", PLAYERS(PACK), "", 1, "Каждый живой игрок получает тот же пакет."),
        ("rep_all", "Ремонт всех флотов игроков", PLAYERS(B("every_owned_fleet", "repair_percentage = 1", "repair_armor_percentage = 1", "repair_shield_percentage = 1")), "", 16, "Полный ремонт всех флотов всех живых игроков."),
        ("tech_a", "A: технологии получателя B", B("event_target:dtp_t", "copy_techs_from = { target = event_target:dtp_r }"), N_TC() + "\n" + N_RCP(), 21, "Догоняющий: A получает все технологии, которые есть у B.")]):
    x, y, w = grid(i, cols=5, row0=6)
    button("go_" + k, n, x, y, w, potential=G2, allow=GM() + ("\n" + al if al else ""), effect=act("gm", body, code), tt=tt, sprite="GFX_dtp_btn_go")
# 10.9.1: все технологии игры — каждая со своим условием доступности (potential из файлов игры), без повторяемых и спецтехнологий
x, y, w = grid(4, cols=5, row0=6)
button("go_techall", "A: все технологии", x, y, w, potential=G2, allow=GM() + "\n" + N_TC(), effect=act("gm", B("event_target:dtp_t", "dtp_all_techs = yes"), 21), sprite="GFX_dtp_btn_warn",
       tt="Державе A — сразу все технологии игры, которые ей вообще доступны (как в её дереве исследований: машинам — машинные, биокораблям — био и т. п.). Без повторяемых, технологий павших империй и L-врат. Чтобы получить самому — в карточке сверху нажмите «Я».")
# 12.1: ТЕХНОЛОГИИ — строки 7–8 страницы «Организатор» (раньше пустые: «Между всеми игроками» живёт в «Дипломатии»)
x, y, w = grid(0, cols=1, row0=7)
lab("go_ht", "§YТЕХНОЛОГИИ§!  §gдогнать отстающих, ускорить партию; по одной технологии — в редакторе§!", x, y, w, potential=G2)
for i, (k, n, body, al, tt, spr) in enumerate([
        ("t_fin", "A: финиш науки", B("event_target:dtp_t", "finish_all_researches = yes"), N_TC(),
         "Державе A — сразу завершить все три текущих исследования (физика, социология, инженерия), как будто они готовы.", "GFX_dtp_btn_go"),
        ("t_finall", "Всем: финиш науки", PLAYERS("finish_all_researches = yes"), "",
         "Каждому живому игроку — сразу завершить все текущие исследования.", "GFX_dtp_btn_go"),
        ("t_rnd", "A: +3 техн. от B", B("event_target:dtp_t", *["copy_random_tech_from = { who = event_target:dtp_r }"] * 3), N_TC() + "\n" + N_RCP(),
         "Державе A — 3 случайные технологии получателя B, которые A может изучить по правилам игры (у B должны быть технологии, которых нет у A).", "GFX_dtp_btn"),
        ("t_allpl", "Всем: все техн.", PLAYERS("dtp_all_techs = yes"), "",
         "Каждому живому игроку — все технологии игры, доступные ему по правилам (как кнопка «A: все технологии», но сразу для всех). Без повторяемых и особых.", "GFX_dtp_btn_warn")]):
    x, y, w = grid(i, cols=5, row0=8)
    button("go_" + k, n, x, y, w, potential=G2, allow=GM() + ("\n" + al if al else ""), effect=act("gm", body, 21), tt=tt, sprite=spr)
x, y, w = grid(4, cols=5, row0=8)
button("go_t_ed", "Технологии A…", x, y, w, potential=G2, effect=ED_OPEN_AT(12, 1), sprite="GFX_dtp_btn_go",
       tt="Открыть вкладку «Технологии» редактора держав: любая технология державы A по одной (со значками игры), разом по областям и уровням, повторяемые.")
x, y, w = grid(0, cols=1, row0=7)
lab("go_h3", "§YМЕЖДУ ВСЕМИ ИГРОКАМИ§!  §gперемирие, знакомство, границы, отношения — сразу для всех живых игроков§!", x, y, w, potential=T(7))   # 10.7.9: перенесено в «Дипломатию»
for i, (k, n, body, code, tt) in enumerate([
        ("truce", "Перемирие всем игрокам", PLAYERS(B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"),
            "set_truce = { target = prev type = war }")), 19, "Каждая пара живых игроков получает перемирие (как после войны)."),
        ("contact", "Все игроки знакомы", PLAYERS(B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"),
            "establish_communications = prev")), 19, "Все живые игроки устанавливают контакт друг с другом."),
        ("open", "Открыть границы игрокам", PLAYERS(B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"),
            "set_closed_borders = { who = prev status = no }")), 19, "Все игроки открывают границы друг для друга."),
        ("relmax", "Отношения игроков +100", PLAYERS(B("every_country", B("limit", "is_ai = no", "dtp_listed_country = yes", "NOT = { is_same_value = prev }"),
            "add_opinion_modifier = { modifier = dtp_opinion_good who = prev }")), 19, "Все игроки получают +100 к мнению друг о друге (затухает).")]):
    x, y, w = grid(i, cols=4, row0=8)
    button("go_" + k, n, x, y, w, potential=T(7), allow=GM() + "\n" + need("dtp_need_2pl", "Нужно минимум 2 живых игрока: эти кнопки действуют только МЕЖДУ игроками (в одиночной игре делать нечего)",
           "count_country = { limit = { is_ai = no dtp_listed_country = yes } count >= 2 }"), effect=act("gm", body, code), tt=tt)
x, y, w = grid(0, cols=1, row0=9)
lab("go_h4", "§YВОССТАНОВЛЕНИЕ ПОСЛЕ СБОЯ§!  §gдержава A§!", x, y, w, potential=G2)
for i, (k, n, body, al, code, tt) in enumerate([
        ("fix_rep", "Флоты A: полный ремонт", B("event_target:dtp_t", B("every_owned_fleet", "repair_percentage = 1", "repair_armor_percentage = 1", "repair_shield_percentage = 1")), N_TC(), 16, "Отремонтировать все флоты A."),
        ("fix_cd", "A: снять все откаты", B("event_target:dtp_t", "reset_policy_cooldowns = yes", "set_government_cooldown = no"), N_TC(), 28, "Снять откаты политик и правительства у A."),
        ("fix_mods", "A: снять бонусы Toolpack", B("event_target:dtp_t", *["remove_modifier = dtp_uc_%s" % k2 for k2, *_ in UMODS["c"]]), N_TC(), 31, "Убрать у A все модификаторы, выданные Toolpack."),
        ("fix_marks", "Снять все отметки систем", MK % "dtp_unmark_sys = yes" + "\n" + B("every_system", "dtp_star_fix = yes"), "", 36, "Вернуть всем отмеченным системам имя и звезду. Заодно чинит «застрявшие» красные и серые звёзды по всей галактике.")]):
    x, y, w = grid(i, cols=4, row0=10)
    button("go_" + k, n, x, y, w, potential=G2, allow=GM() + ("\n" + al if al else ""), effect=act("gm", body, code) + ("\ndtp_mlist = yes" if k == "fix_marks" else ""), tt=tt)
# ---- страница 2, последняя строка: состояние правила войн и переход на страницу «Правила партии»
RULE, VOPEN = "has_global_flag = dtp_rule_nopvp", "has_global_flag = dtp_viol_open"
G3 = T(16, B("from", chk("dtp_gmpage", 3)))
TOP3 = B("from", setv("dtp_gmpage", 3))
x, y, w = grid(0, cols=4, row0=11)
lab("go_r_off", "§gЗапрет войн для игроков:§! §Oне действует§!", x, y, 3 * w + 12, potential=G2 + "\nNOT = { %s }\nNOT = { %s }" % (RULE, VOPEN))
lab("go_r_on", "§gЗапрет войн для игроков:§! §GДЕЙСТВУЕТ — мод следит за войнами§!", x, y, 3 * w + 12, potential=G2 + "\n%s\nNOT = { %s }" % (RULE, VOPEN))
lab("go_r_v", "§RНАРУШЕНИЕ запрета войн — решите на странице «Правила партии»§!", x, y, 3 * w + 12, potential=G2 + "\n" + VOPEN)
x, y, w = grid(3, cols=4, row0=11)
button("go_r_go", "Правила партии →", x, y, w, potential=G2, effect=TOP3 + "\n" + B("from", B("if", B("limit", "NOT = { is_variable_set = dtp_ry }"), setv("dtp_ry", 5))), sprite="GFX_dtp_btn_go",
       tt="Срок запрета войн, его состояние и нарушения.")


# ---------- 16, страница 3: ПРАВИЛА ПАРТИИ — запрет войн для игроков со сроком
OWN = "exists = event_target:dtp_rule_owner"
x, y, w = grid(0, cols=1)
lab("gr_h1", "§YЗАПРЕТ ВОЙН§!  §gЖЁСТКИЙ — объявить войну нельзя, кнопка серая · МЯГКИЙ — можно, но это нарушение и ведущий наказывает§!", x, y, w, potential=G3)
x, y, w = grid(0, cols=1, row0=1)
lab("gr_st_off", "§gСейчас:§! §Oне действует§! §g— игроки могут воевать друг с другом§!", x, y, w - 430, potential=G3 + "\nNOT = { %s }" % RULE)
lab("gr_st_inf", "§gСейчас:§! §GДЕЙСТВУЕТ бессрочно§! §g— пока ведущий не снимет запрет§!", x, y, w - 430, potential=G3 + "\n%s\nhas_global_flag = dtp_rule_forever" % RULE)
lab("gr_st_t", "§gСейчас:§! §GДЕЙСТВУЕТ до [dtp_rule_owner.dtp_rule_endy] г.§! §g(лет: [dtp_rule_owner.dtp_rule_len]), потом снимется сам§!", x, y, w - 430,
    potential=G3 + "\n%s\nNOT = { has_global_flag = dtp_rule_forever }\n%s" % (RULE, OWN))
lab("gr_st_t2", tren("§gСейчас:§! §GДЕЙСТВУЕТ§! §g— на срок ведущего; потом снимется сам§!", "§gNow:§! §GIN EFFECT§! §g- for the GM's term; then it ends by itself§!"), x, y, w - 430,
    potential=G3 + "\n%s\nNOT = { has_global_flag = dtp_rule_forever }\nNOT = { %s }" % (RULE, OWN))
button("gr_soft1", "Режим: МЯГКИЙ", x + w - 384, y, 220, potential=G3 + "\nhas_global_flag = dtp_war_soft", allow=GM(), sprite="GFX_dtp_btn_warn",
       effect=act("gm", "remove_global_flag = dtp_war_soft", 58, False) + "\ndtp_war_sync = yes",
       tt="§YСейчас МЯГКИЙ режим.§! Кнопка «Объявить войну» работает как обычно. Если держава под запретом всё-таки объявит войну — это нарушение: всем игрокам придёт окно, а ведущий на этой странице решает — наказать («Унижение» на 5 лет) или простить. Модификаторов запрета нет. §gНажмите — включить ЖЁСТКИЙ режим.§!")
button("gr_soft0", "Режим: ЖЁСТКИЙ", x + w - 384, y, 220, potential=G3 + "\nNOT = { has_global_flag = dtp_war_soft }", allow=GM(), sprite="GFX_dtp_btn_on",
       effect=act("gm", "set_global_flag = dtp_war_soft", 58, False) + "\ndtp_war_sync = yes",
       tt="§YСейчас ЖЁСТКИЙ режим.§! Как политика «Оборонительные войны», только политику менять не нужно: держава под запретом не может объявить войну никому — кнопка «Объявить войну» серая, причина — в подсказке. Запрет вписан в правило игры «можно ли объявить войну», его не обходят ни игроки, ни ИИ. Держава под запретом получает модификатор §R«Запрет войн ведущего»§!, держава под защитой — §G«Защита ведущего»§! (видны в модификаторах державы). §gНажмите — включить МЯГКИЙ режим.§!")
button("gr_ai1", "ИИ: тоже под запретом", x + w - 160, y, 160, potential=G3 + "\nhas_global_flag = dtp_war_ai", allow=GM(), sprite="GFX_dtp_btn_warn",
       effect=act("gm", "remove_global_flag = dtp_war_ai", 58, False),
       tt="Сейчас общий запрет касается и держав ИИ: они тоже не могут объявлять войны, а нападать на защищённые державы им тоже нельзя. Нажмите — запрет только для живых игроков.")
button("gr_ai0", "ИИ: не касается", x + w - 160, y, 160, potential=G3 + "\nNOT = { has_global_flag = dtp_war_ai }", allow=GM(),
       effect=act("gm", "set_global_flag = dtp_war_ai", 58, False),
       tt="Сейчас общий запрет касается только живых игроков: они не могут объявить войну никому — ни игрокам, ни ИИ. Державы ИИ воюют как обычно. Нажмите — запрет и для держав ИИ.")
x, y, w = grid(0, cols=1, row0=2)
lab("gr_h2", "§YВВЕСТИ ЗАПРЕТ НА СРОК§!  §gнаберите число лет — мышью или цифрами на клавиатуре (Backspace — стереть, Delete — очистить)§!", x, y, w, potential=G3)
def rule_on(n):
    """Ввести запрет. n = 0 — бессрочно; n = "var" — на число лет из поля ввода (переменная dtp_ry нажавшего).
    Таймер — сам флаг: истечёт без участия ведущего."""
    common = ["remove_global_flag = dtp_rule_nopvp", "set_global_flag = dtp_rule_was",
              B("from", "save_global_event_target_as = dtp_rule_owner")]
    if n == "var":
        body = common + ["remove_global_flag = dtp_rule_forever",
                         B("from", setv("dtp_ryd", "dtp_ry"), "multiply_variable = { which = dtp_ryd value = 360 }",
                           "set_timed_global_flag = { flag = dtp_rule_nopvp days = dtp_ryd }",
                           "export_trigger_value_to_variable = { trigger = years_passed variable = dtp_rule_endy }",
                           "change_variable = { which = dtp_rule_endy value = 2200 }", "change_variable = { which = dtp_rule_endy value = dtp_ry }",
                           setv("dtp_rule_len", "dtp_ry")),
                         PLAYERS("country_event = { id = dtp.1205 }")]
        return act("gm", B("if", B("limit", B("from", chk("dtp_ry", 1, ">="))), *body), 58, False) + "\ndtp_war_sync = yes"
    else:
        body = common + ["set_global_flag = dtp_rule_forever", "set_global_flag = dtp_rule_nopvp", PLAYERS("country_event = { id = dtp.1104 }")]
    return act("gm", "\n".join(body), 58, False) + "\ndtp_war_sync = yes"
# поле ввода срока + цифры (свои, на этой странице нет общей панели «Число»)
RY_MAX = 500
y3 = CY + 3 * ROW
button("gr_in", "  §Y[From.dtp_ry]§!  §gг.§!", CX0, y3 - 3, 170, 36, sprite="GFX_dtp_field", label=True, font="malgun_goth_24", potential=G3,
       tt="Срок запрета в годах (1–%d). Цифры на клавиатуре: ряд над буквами или Alt+цифра." % RY_MAX)
RYCAP = B("if", B("limit", chk("dtp_ry", RY_MAX, ">")), setv("dtp_ry", RY_MAX))
for i, d in enumerate([1, 2, 3, 4, 5, 6, 7, 8, 9, 0]):
    xx = CX0 + 178 + i * 46
    dig = B("from", "multiply_variable = { which = dtp_ry value = 10 }", "change_variable = { which = dtp_ry value = %d }" % d, RYCAP)
    button("gr_k%d" % d, str(d), xx, y3, 42, 30, shortcut=str(d), effect=dig, sprite="GFX_dtp_btn_key", potential=G3 + "\n" + B("from", "NOT = { has_country_flag = dtp_kbd_off }"))
    button("gr_q%d" % d, str(d), xx, y3, 42, 30, effect=dig, sprite="GFX_dtp_btn_key", potential=G3 + "\n" + B("from", "has_country_flag = dtp_kbd_off"))
    button("gr_a%d" % d, "", xx, y3, 1, 1, shortcut="alt+%d" % d, effect=dig, sprite="GFX_dtp_label", label=True, potential=G3)
xx = CX0 + 178 + 10 * 46
button("gr_bs", "← Стереть", xx, y3, 104, 30, shortcut="BACKSPACE", sprite="GFX_dtp_btn_key", potential=G3, tt="Backspace",
       effect=B("from", "divide_variable = { which = dtp_ry value = 10 }", "floor_variable = dtp_ry"))
button("gr_c", "C", xx + 110, y3, 46, 30, shortcut="DEL", sprite="GFX_dtp_btn_danger", potential=G3, tt="Очистить (Delete)", effect=B("from", setv("dtp_ry", 0)))
x, y, w = grid(0, cols=4, row0=4)
NRY = need("dtp_need_ry", "Наберите срок: от 1 до %d лет" % RY_MAX, B("from", chk("dtp_ry", 1, ">=")))
button("gr_onv", "Вся галактика: запрет на §Y[From.dtp_ry]§! г.", x, y, 2 * w + 6, potential=G3, allow=GM() + "\n" + NRY, effect=rule_on("var"), sprite="GFX_dtp_btn_go",
       tt="Запретить войны игроков на набранное число лет. По истечении срока запрет снимется сам и все игроки получат окно. Повторное нажатие задаёт новый срок с сегодняшнего дня.")
x, y, w = grid(2, cols=4, row0=4)
button("gr_on0", "Вся галактика: бессрочно", x, y, w, potential=G3, allow=GM(), effect=rule_on(0), sprite="GFX_dtp_btn_go",
       tt="Запретить войны игроков бессрочно — до тех пор, пока ведущий не снимет запрет.")
x, y, w = grid(3, cols=4, row0=4)
button("gr_off", "Снять общий запрет", x, y, w, potential=G3 + "\n" + RULE, allow=GM(), sprite="GFX_dtp_btn_danger",
       effect=act("gm", "\n".join(["remove_global_flag = dtp_rule_nopvp", "remove_global_flag = dtp_rule_forever", "remove_global_flag = dtp_rule_was",
                                   PLAYERS("country_event = { id = dtp.1103 }")]), 58, False) + "\ndtp_war_sync = yes",
       tt="Снять запрет сейчас — войны разрешены. Всем игрокам придёт окно «Войны игроков разрешены».")
lab("gr_off_x", "§gобщего запрета нет§!", x + 10, y + 3, w - 10, potential=G3 + "\nNOT = { %s }" % RULE)
# ---- личные правила для державы A: «не нападает на игроков» и «защита от нападения» (срок — из того же поля)
x, y, w = grid(0, cols=1, row0=5)
lab("gr_h4", "§YДЕРЖАВА A — ЛИЧНО§!  §gсрок — из поля выше, держава A — в карточке сверху; общий запрет при этом не нужен§!", x, y, w, potential=G3)
y6 = CY + 6 * ROW
per_k_label("gr_a", "§YA:§! [dtp_tc_#.GetName]", CX0, y6, 230, pot_extra=G3, tgt="dtp_tc", none_text="§gдержава A не выбрана§!")
for fl, xx, on_t, off_t in [("np", CX0 + 236, "§Rобъявлять войну нельзя§! §gдо [dtp_tc_#.dtp_np_endy]§!", "§gобъявлять войну: можно§!"),
                            ("prot", CX0 + 552, "§Gпод защитой§! §gдо [dtp_tc_#.dtp_prot_endy]§!", "§gзащиты от нападения нет§!")]:
    per_k_label("gr_%s_on" % fl, on_t, xx, y6, 310, pot_extra=G3 + "\ndtp_tc_hasflag = { F = dtp_rule_%s }" % fl, tgt="dtp_tc")
    lab("gr_%s_off" % fl, off_t, xx, y6, 310, potential=G3 + "\nNOT = { dtp_tc_hasflag = { F = dtp_rule_%s } }" % fl)
def personal(fl, ev):
    """Личное правило державе A на dtp_ry лет: временный флаг страны + год окончания для надписи."""
    return act("gm", B("if", B("limit", B("from", chk("dtp_ry", 1, ">="))),
        B("event_target:dtp_t", setv("dtp_ryd", "from.dtp_ry"), "multiply_variable = { which = dtp_ryd value = 360 }",
          "remove_country_flag = dtp_rule_%s" % fl, "set_timed_country_flag = { flag = dtp_rule_%s days = dtp_ryd }" % fl, "set_country_flag = dtp_rule_%s_was" % fl,
          "export_trigger_value_to_variable = { trigger = years_passed variable = dtp_%s_endy }" % fl,
          "change_variable = { which = dtp_%s_endy value = 2200 }" % fl, "change_variable = { which = dtp_%s_endy value = from.dtp_ry }" % fl,
          "save_global_event_target_as = dtp_rule_subj"),
        PLAYERS("country_event = { id = dtp.%d }" % ev)), 58) + "\ndtp_war_sync = yes"
for i, (fl, n, ev, tt) in enumerate([
        ("np", "A не объявляет войн: §Y[From.dtp_ry]§! г.", 1211, "Держава A не может объявлять войну никому на набранный срок. Если объявит — это нарушение: всем окно, здесь кнопки санкций. Все игроки получат окно о запрете."),
        ("prot", "Защита A: §Y[From.dtp_ry]§! г.", 1212, "На державу A нельзя нападать игрокам на набранный срок (например, защита новичка). Нападение — нарушение. Все игроки получат окно о защите.")]):
    x, y, w = grid(i, cols=3, row0=7)
    button("gr_p_" + fl, n, x, y, w, potential=G3, allow=GM() + "\n" + N_TC() + "\n" + NRY, effect=personal(fl, ev), sprite="GFX_dtp_btn_go", tt=tt)
x, y, w = grid(2, cols=3, row0=7)
button("gr_p_clr", "Снять с A личные правила", x, y, w, potential=G3 + "\nOR = { dtp_tc_hasflag = { F = dtp_rule_np } dtp_tc_hasflag = { F = dtp_rule_prot } }",
       allow=GM() + "\n" + N_TC(), sprite="GFX_dtp_btn_danger",
       effect=act("gm", B("event_target:dtp_t", *["remove_country_flag = dtp_rule_%s" % f for f in ("np", "prot", "np_was", "prot_was")],
                          "save_global_event_target_as = dtp_rule_subj") + "\n" + PLAYERS("country_event = { id = dtp.1215 }"), 58) + "\ndtp_war_sync = yes",
       tt="Снять с державы A запрет нападать и защиту. Всем игрокам придёт окно.")
lab("gr_p_clr_x", "§gу A нет личных правил§!", x + 10, y + 3, w - 10, potential=G3 + "\nNOT = { dtp_tc_hasflag = { F = dtp_rule_np } }\nNOT = { dtp_tc_hasflag = { F = dtp_rule_prot } }")
x, y, w = grid(0, cols=1, row0=8)
lab("gr_h3", "§YНАРУШЕНИЯ§!  §gкто напал на игрока вопреки общему запрету, личному запрету или защите§!", x, y, w, potential=G3)
x, y, w = grid(0, cols=4, row0=9)
VT = "exists = event_target:dtp_violator\nexists = event_target:dtp_victim"
lab("gr_none", "§gНарушений нет.§!", x, y, w * 4 + 18, potential=G3 + "\nNOT = { %s }" % VOPEN)
lab("go_r_viol", "§RНАРУШЕНИЕ:§! §Y[dtp_violator.GetName]§! → [dtp_victim.GetName] §g· раз: [dtp_violator.dtp_viol]§!", x, y, 2 * w + 6, potential=G3 + "\n%s\n%s" % (VOPEN, VT))
lab("go_r_viol2", "§RНАРУШЕНИЕ записано§! §g— держава уже не существует§!", x, y, 2 * w + 6, potential=G3 + "\n%s\nNOT = { AND = { %s } }" % (VOPEN, VT.replace("\n", " ")))
NVIOL = need("dtp_need_viol", "Нарушитель больше не существует", "exists = event_target:dtp_violator")
x, y, w = grid(2, cols=4, row0=9)
button("go_r_punish", "Унизить нарушителя (5 лет)", x, y, w, potential=G3 + "\n" + VOPEN, allow=GM() + "\n" + NVIOL, sprite="GFX_dtp_btn_danger",
       effect=act("gm", B("if", B("limit", "exists = event_target:dtp_violator"),
                          B("event_target:dtp_violator", "add_modifier = { modifier = humiliated days = 1800 }", "country_event = { id = dtp.1203 }"),
                          B("every_country", B("limit", "is_ai = no", "NOT = { is_same_value = event_target:dtp_violator }"), "country_event = { id = dtp.1208 }")) +
                  "\nremove_global_flag = dtp_viol_open", 5, False),
       tt="Наложить на нарушителя модификатор игры «Унижение» на 5 лет (влияние −33%, дипломатический вес −25%, одобрение −10%). Нарушитель получит окно с объяснением, остальные игроки — окно «Нарушитель наказан».")
x, y, w = grid(3, cols=4, row0=9)
button("go_r_forgive", "Простить и закрыть", x, y, w, potential=G3 + "\n" + VOPEN, allow=GM(),
       effect=act("gm", "remove_global_flag = dtp_viol_open\n" + B("if", B("limit", "exists = event_target:dtp_violator"), PLAYERS("country_event = { id = dtp.1209 }")), 57, False),
       tt="Закрыть нарушение без санкций — всем игрокам придёт окно «Нарушение прощено». Счётчик нарушений державы сохраняется.")
for i, t in enumerate([tren("§gЖёсткий режим: кнопка «Объявить войну» серая. Мягкий: объявить можно, но это нарушение — всем окно, здесь санкции.§!",
                            "§gHard mode: «Declare war» is greyed out. Soft: war can be declared, but it is a violation - everyone gets a window, sanctions are here.§!"),
                       tren("§gВойны с ИИ — не нарушение, пока справа сверху не выбрано «ИИ: тоже под запретом». Начатую войну скрипт не прервёт.§!",
                            "§gWars with the AI are not violations unless «AI: also banned» is chosen at the top right. Script can't stop a started war.§!")]):
    x, y, w = grid(0, cols=1, row0=10 + i)
    lab("gr_how%d" % (i + 2), t, x, y, w, potential=G3)

# ---------- 16, страница 4: СВОДКА ИГРОКОВ (снимок по кнопке), НАСТРОЙКИ ПАРТИИ, КРИЗИСЫ, ТАЙМЕР СЕССИИ
G4 = T(16, B("from", chk("dtp_gmpage", 4)))
SB_N, SB_H = 7, 26
SBVIS = lambda k: B("from", chk("dtp_sbv", k)) if k else "NOT = { %s }" % B("from", chk("dtp_sbv", 1, ">="))
SBFIX = [("fp", "Флот", "fleet_power", ""), ("dw", "Дип. вес", "diplomacy_weight", "")]      # видны всегда
INC = lambda v, n, r: (v, n, "has_monthly_income", "resource = %s" % r)
STK = lambda v, n, r: (v, n, "has_resource", "resource = %s" % r)
SBCOLS = [("tech", "Техн.", "num_researched_techs", ""), ("ap", "Перки", "num_ascension_perks", ""), ("col", "Колонии", "num_owned_planets", ""),
          ("sys", "Системы", "num_starbases", ""), ("nav", "Лимит", "used_naval_capacity_integer", ""), ("size", "Размер", "empire_size", ""),
          ("comm", "Конт.", "num_communications", "")]
SBCOLS2 = [INC("en", "Энергия", "energy"), INC("i_mi", "Минер.", "minerals"), INC("i_fo", "Пища", "food"), INC("al", "Сплавы", "alloys"),
           INC("i_cg", "Товары", "consumer_goods"), INC("inf", "Влияние", "influence"), INC("un", "Единство", "unity")]
SBCOLS3 = [("sc", "Наука", None, ""), INC("i_vm", "Пыль", "volatile_motes"), INC("i_eg", "Газы", "exotic_gases"), INC("i_rc", "Крист.", "rare_crystals"),
           INC("i_dm", "Т.мат.", "sr_dark_matter"), INC("i_zr", "Зро", "sr_zro"), INC("i_lm", "Ж.мет.", "sr_living_metal")]
SBCOLS4 = [STK("s_en", "Энергия", "energy"), STK("s_mi", "Минер.", "minerals"), STK("s_fo", "Пища", "food"), STK("s_al", "Сплавы", "alloys"),
           STK("s_cg", "Товары", "consumer_goods"), STK("s_in", "Влияние", "influence"), STK("s_un", "Единство", "unity")]
# 12.1: пятый набор — «Сила»: корабли, армии, население, виды и сила относительно державы A (как оценка в дипломатии игры)
SBCOLS5 = [("ships", "Корабли", "num_ships", ""), ("arm", "Армии", "num_armies", ""), ("pop", "Насел.", None, ""), ("spc", "Виды", "num_species", ""),
           ("rf", "Флот·A", None, ""), ("re", "Экон.·A", None, ""), ("rt", "Техн.·A", None, "")]
SBSETS = [SBCOLS, SBCOLS2, SBCOLS3, SBCOLS4, SBCOLS5]
SBFULL = {"fp": "Мощь всех военных флотов (как в игре)", "dw": "Дипломатический вес державы", "tech": "Изучено технологий", "ap": "Взято перков возвышения",
          "col": "Колоний (планеты и корабли-колонии)", "sys": "Систем: станций и застав", "nav": "Занятый флотский лимит", "size": "Размер империи (разрастание)",
          "comm": "Установлено контактов", "sc": "Наука в месяц: физика + социология + инженерия", "i_vm": "Летучая пыль в месяц", "i_eg": "Экзотические газы в месяц",
          "i_rc": "Редкие кристаллы в месяц", "i_dm": "Тёмная материя в месяц", "i_zr": "Зро в месяц", "i_lm": "Живой металл в месяц",
          "ships": "Кораблей всего (военных и гражданских)", "arm": "Армий всего", "pop": "Население: сумма всех групп населения державы", "spc": "Видов в державе",
          "rf": "Флот этой державы по сравнению с державой A (как оценка «Сила флота» в дипломатии игры)",
          "re": "Экономика этой державы по сравнению с державой A (оценка игры)", "rt": "Технологии этой державы по сравнению с державой A (оценка игры)"}
SBNAMES = ["Развитие", "Доход в месяц", "Наука и редкие в месяц", "Запасы на складе", "Сила относительно A"]
SBSHORT = ["Развитие", "Доход/мес", "Наука, редкие", "Запасы", "Сила vs A"]
SBN = len(SBSETS)
# порядок строк: ordered_country по выбранному показателю (переменная dtp_sb_key у каждой державы)
SBSORT = [("fp", "по флоту"), ("dw", "по дип. весу"), ("tech", "по технологиям"), ("col", "по колониям"), ("pop", "по населению"), ("ships", "по кораблям"), ("en", "по энергии/мес")]
SBSHORT_S = {"tech": "по техн.", "en": "по энергии", "dw": "по дип. весу"}
SBREL = [("pathetic", 1), ("inferior", 2), ("equivalent", 3), ("superior", 4), ("overwhelming", 5)]
SBRELT = {1: "§Gничтож.§!", 2: "§Gслабее§!", 3: "§Yравна§!", 4: "§Rсильнее§!", 5: "§Rподавл.§!"}
TRG.append(B("dtp_sb_in", "OR = { is_ai = no has_global_flag = dtp_sb_ai }", "dtp_listed_country = yes", "is_country_type = default"))
SB_PAGES = 12                               # до 12 страниц по 7 держав (84) — больше держав в сводке не бывает
def sb_export(v, trig, par, var=None):
    return "export_trigger_value_to_variable = { trigger = %s %svariable = %s rounded = yes }" % (trig, ("parameters = { %s } " % par) if par else "", var or "dtp_sb_" + v)
SCI = [sb_export("", "has_monthly_income", "resource = %s_research" % r, "dtp_sb_t%d" % k) for k, r in enumerate(("physics", "society", "engineering"))] + \
      [setv("dtp_sb_sc", "dtp_sb_t0"), "change_variable = { which = dtp_sb_sc value = dtp_sb_t1 }", "change_variable = { which = dtp_sb_sc value = dtp_sb_t2 }"]
POP = ["save_event_target_as = dtp_sbc", setv("dtp_sb_pop", 0),
       B("every_owned_pop_group", sb_export("", "pop_group_size", "", "dtp_pgs"), B("event_target:dtp_sbc", "change_variable = { which = dtp_sb_pop value = prev.dtp_pgs }"))]
REL = [B("if" if j == 0 else "else_if", B("limit", "relative_power = { who = event_target:dtp_sbref category = %s value = %s }" % (cat, rv)), setv("dtp_sb_" + v, n))
       for v, cat in (("rf", "fleet"), ("re", "economy"), ("rt", "technology")) for j, (rv, n) in enumerate(SBREL)]
REL = [setv("dtp_sb_rf", 0), setv("dtp_sb_re", 0), setv("dtp_sb_rt", 0), B("if", B("limit", "NOT = { is_same_value = event_target:dtp_sbref }"), *REL)]
KEY = [B("if" if j == 0 else "else_if", B("limit", B("event_target:dtp_sb_owner", chk("dtp_sbs", j))), setv("dtp_sb_key", "dtp_sb_" + v)) for j, (v, _) in enumerate(SBSORT)]
_ROWS = []
for pg in range(SB_PAGES):
    blk = []
    for i in range(1, SB_N + 2):
        pos = pg * SB_N + i - 1
        blk.append(B("ordered_country", B("limit", "dtp_sb_in = yes"), "position = %d" % pos, "order_by = dtp_sb_key", "save_global_event_target_as = dtp_sb_%d" % i, setv("dtp_sb_no", pos + 1)))
    _ROWS.append(B("if" if pg == 0 else "else_if", B("limit", B("event_target:dtp_sb_owner", chk("dtp_sbo", pg * SB_N))), *blk))
SB_REFRESH = "\n".join(
    [B("if", B("limit", "exists = event_target:dtp_sb_%d" % i), "clear_global_event_target = dtp_sb_%d" % i) for i in range(1, SB_N + 2)] +
    ["dtp_load = yes",
     B("from", "save_global_event_target_as = dtp_sb_owner", "save_global_event_target_as = dtp_sbref",
       B("if", B("limit", "NOT = { is_variable_set = dtp_sbs }"), setv("dtp_sbs", 0)),
       "export_trigger_value_to_variable = { trigger = years_passed variable = dtp_sb_y }", "change_variable = { which = dtp_sb_y value = 2200 }",
       "get_galaxy_setup_value = { which = dtp_g_end setting = end_game_year }", "get_galaxy_setup_value = { which = dtp_g_vic setting = victory_year }",
       "get_galaxy_setup_value = { which = dtp_g_cs setting = crisis_strength_scale }"),
     B("if", B("limit", "exists = event_target:dtp_t"), B("event_target:dtp_t", "save_global_event_target_as = dtp_sbref")),
     B("every_country", B("limit", "dtp_sb_in = yes"),
       setv("dtp_sb_t0", 0), setv("dtp_sb_t1", 0), setv("dtp_sb_t2", 0),
       *[sb_export(v, t_, pr) for v, _, t_, pr in SBFIX + SBCOLS + SBCOLS2 + SBCOLS3 + SBCOLS4 + SBCOLS5 if t_], *SCI, *POP, *REL, *KEY),
     *_ROWS])
# 12.1: снимок сводки — один общий эффект (optimize_memory): раньше его тело (~90 блоков) копировалось в каждую из 12 кнопок
EFF.append(B("dtp_sb_refresh", SB_REFRESH))
SB_REFRESH = "hidden_effect = { dtp_sb_refresh = yes }"
SB_TOP = B("from", setv("dtp_sbo", 0))
x, y, w = grid(0, cols=1)
lab("sb_h", "§YДЕРЖАВЫ§!", x, y, 110, potential=G4)
for j, (v, n) in enumerate(SBSORT):
    nj = (j + 1) % len(SBSORT)
    vis_ = B("from", chk("dtp_sbs", j)) if j else "NOT = { %s }" % B("from", chk("dtp_sbs", 1, ">="))
    button("sb_s%d" % j, "Порядок: %s" % SBSHORT_S.get(v, n), x + 112, y - 2, 196, potential=G4 + "\n" + vis_, allow=GM(),
           effect=act("gm", B("from", setv("dtp_sbs", nj), setv("dtp_sbo", 0)) + "\n" + SB_REFRESH, 59, False),
           tt="Сейчас строки идут %s: сверху — самая сильная держава. Нажмите — %s (сводка обновится). Порядки: %s." % (n, SBSORT[nj][1], ", ".join(x_[1] for x_ in SBSORT)))
lab("sb_when", "§gснимок: [dtp_sb_owner.dtp_sb_y] г.§!", x + w - 456, y, 130, potential=G4 + "\nexists = event_target:dtp_sb_owner")
for k in range(SBN):
    nk = (k + 1) % SBN
    button("sb_v%d" % k, "⇄ %s" % SBSHORT[nk], x + w - 322, y - 2, 158, potential=G4 + "\n" + SBVIS(k), effect=B("from", setv("dtp_sbv", nk)),
           tt="Сейчас: «%s». Нажмите, чтобы показать «%s». Флот и дипломатический вес видны всегда; наборы: развитие → доход в месяц → наука и редкие ресурсы → запасы на складе → сила относительно державы A." % (SBNAMES[k], SBNAMES[nk]))
button("sb_refresh", "↻ Обновить", x + w - 160, y - 2, 160, potential=G4, allow=GM(), effect=act("gm", SB_TOP + "\n" + SB_REFRESH, 59, False), sprite="GFX_dtp_btn_go",
       tt="Собрать свежие цифры по всем живым игрокам (все пять наборов столбцов) и настройки партии. Сила «·A» — по сравнению с державой A (если A не выбрана — с вашей державой).")
CXN, CWN_ = CX0 + 4, 190
FXW, COLW = 74, 66
CX1 = CXN + CWN_ + len(SBFIX) * FXW + 6          # начало сменных столбцов
yh = CY + ROW
lab("sb_c_name", "§gДержава§! §g(место)§!", CXN, yh, CWN_, potential=G4)
for j, (v, n, _, _) in enumerate(SBFIX):
    button("sb_c_" + v, "§Y%s§!" % n, CXN + CWN_ + j * FXW, yh, FXW - 4, 24, potential=G4, sprite="GFX_dtp_label", label=True, tt=SBFULL.get(v))
for cols, vis in ((c_, SBVIS(k)) for k, c_ in enumerate(SBSETS)):
    for j, (v, n, _, _) in enumerate(cols):
        button("sb_c_" + v, "§g%s§!" % n, CX1 + j * COLW, yh, COLW - 4, 24, potential=G4 + "\n" + vis, sprite="GFX_dtp_label", label=True, tt=SBFULL.get(v))
_RELV = {"rf", "re", "rt"}
for i in range(1, SB_N + 1):
    yy = CY + ROW + 30 + (i - 1) * SB_H
    pe = G4 + "\nexists = event_target:dtp_sb_%d" % i
    lab("sb_%d_n" % i, "[dtp_sb_%d.dtp_sb_no]. §Y[dtp_sb_%d.GetName]§!" % (i, i), CXN, yy, CWN_ - 6, potential=pe)
    for j, (v, n, _, _) in enumerate(SBFIX):
        lab("sb_%d_%s" % (i, v), "§Y[dtp_sb_%d.dtp_sb_%s]§!" % (i, v), CXN + CWN_ + j * FXW, yy, FXW - 4, potential=pe)
    for cols, vis in ((c_, SBVIS(k)) for k, c_ in enumerate(SBSETS)):
        for j, (v, n, _, _) in enumerate(cols):
            if v in _RELV:          # оценка игры словами: 5 надписей, видна одна
                for rv, rn in SBRELT.items():
                    lab("sb_%d_%s%d" % (i, v, rv), rn, CX1 + j * COLW, yy, COLW - 4,
                        potential=pe + "\n" + vis + "\n" + B("event_target:dtp_sb_%d" % i, chk("dtp_sb_" + v, rv)))
                lab("sb_%d_%s0" % (i, v), "§g—§!", CX1 + j * COLW, yy, COLW - 4, potential=pe + "\n" + vis + "\n" + B("event_target:dtp_sb_%d" % i, chk("dtp_sb_" + v, 0)))
                continue
            lab("sb_%d_%s" % (i, v), "[dtp_sb_%d.dtp_sb_%s]" % (i, v), CX1 + j * COLW, yy, COLW - 4, potential=pe + "\n" + vis)
    button("sb_%d_a" % i, "→ A", CX1 + 7 * COLW + 2, yy - 2, 52, 24, potential=pe,
           effect=INIT + "\n" + B("event_target:dtp_sb_%d" % i, "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }",
           tt="Сделать эту державу целью A (карточка сверху) — например, чтобы дать пакет поддержки или взять под защиту.")

lab("sb_empty", "§gНажмите «Обновить», чтобы собрать цифры по игрокам.§!", CXN, CY + ROW + 30, 600, potential=G4 + "\nNOT = { exists = event_target:dtp_sb_1 }")
x, y, w = grid(0, cols=1, row0=7)
lab("sb_galaxy", "§gкризис§! §Y[dtp_sb_owner.dtp_g_end]§! §g· победа§! §Y[dtp_sb_owner.dtp_g_vic]§! §g· сила§! ×§Y[dtp_sb_owner.dtp_g_cs]§!",
    x, y + 4, 314, potential=G4 + "\nexists = event_target:dtp_sb_owner")
button("sb_up", "← Выше", x + 318, y, 76, 30, potential=G4 + "\n" + B("from", chk("dtp_sbo", 0, ">")), allow=GM(),
       effect=act("gm", B("from", "subtract_variable = { which = dtp_sbo value = %d }" % SB_N, B("if", B("limit", chk("dtp_sbo", 0, "<")), setv("dtp_sbo", 0))) + "\n" + SB_REFRESH, 59, False),
       tt="Показать предыдущие %d держав." % SB_N)
button("sb_down", "Ниже →", x + 398, y, 76, 30, potential=G4 + "\nexists = event_target:dtp_sb_%d" % (SB_N + 1), allow=GM(),
       effect=act("gm", B("from", "change_variable = { which = dtp_sbo value = %d }" % SB_N) + "\n" + SB_REFRESH, 59, False),
       tt="Показать следующие %d держав." % SB_N)
button("sb_ai_on", "ИИ в сводке: показаны", x + w - 392, y, 180, potential=G4 + "\nhas_global_flag = dtp_sb_ai", allow=GM(), sprite="GFX_dtp_btn_on",
       effect=act("gm", "remove_global_flag = dtp_sb_ai\n" + SB_TOP + "\n" + SB_REFRESH, 59, False), tt="Сейчас в сводке игроки и ИИ-державы. Нажмите, чтобы оставить только игроков (сводка обновится).")
button("sb_ai_off", "ИИ в сводке: скрыты", x + w - 392, y, 180, potential=G4 + "\nNOT = { has_global_flag = dtp_sb_ai }", allow=GM(),
       effect=act("gm", "set_global_flag = dtp_sb_ai\n" + SB_TOP + "\n" + SB_REFRESH, 59, False), tt="Сейчас в сводке только живые игроки. Нажмите, чтобы добавить и ИИ-державы (удобно для проверки в одиночной игре; сводка обновится).")
button("sb_meet", "Ведущий: контакт со всеми", x + w - 206, y, 206, potential=G4, allow=GM(),
       effect=act("gm", B("every_country", B("limit", "is_country_type = default", "NOT = { is_same_value = from }"), "establish_communications_no_message = from"), 59, False),
       tt="Вместо «Неизвестная держава» будут видны названия: держава ведущего устанавливает контакт со всеми державами галактики. Это игровое действие — откроет ведущему знакомство со всеми.")
# ---- кризисы конца игры: запуск (с подтверждением, через 2 дня — проверка) и сила кризиса
x, y, w = grid(0, cols=1, row0=8)
lab("cr_h", "§YКРИЗИСЫ КОНЦА ИГРЫ§!  §gнеобратимо — с подтверждением; через 2 дня ведущему придёт окно: начался ли кризис§!", x, y, w, potential=G4)
_CR_EV = []
CRISES = [("pre", "Преторины", "crisis.10", "OR = { has_global_flag = prethoryn_invasion_happened has_global_flag = ongoing_prethoryn_invasion any_country = { is_country_type = swarm } }", 1221, ""),
          ("unb", "Незваные", "crisis.1000", "OR = { has_global_flag = extradimensional_invasion_happened any_country = { is_country_type = extradimensional } }", 1223, ""),
          ("con", "Контингенция", "crisis.2005", "OR = { has_global_flag = ai_invasion_happened any_country = { is_country_type = ai_empire } }", 1225, ""),
          ("cet", "Цетана", "crisis.8005", "OR = { has_global_flag = synth_queen_happened any_country = { is_country_type = synth_queen } any_country = { is_country_type = awakened_synth_queen } }", 1227, ""),
          ("khan", "Великий хан", "marauder.500", "OR = { has_global_flag = marauder_crisis_started has_global_flag = marauder_crisis_ongoing any_country = { is_country_type = awakened_marauders } }", 1229,
           "dormant_marauders")]
for i, (k, n, ev, flag, chk_ev, scope_type) in enumerate(CRISES):
    x, y, w = CX0 + i * 122, CY + 9 * ROW, 118
    arm_btn("cr_" + k, n, x, y, w, G4, GM() + ("\n" + need("dtp_need_khan", "В галактике нет спящих мародёров", "any_country = { is_country_type = dormant_marauders }") if scope_type else "")
            + "\n" + need("dtp_need_cr_started", "Этот кризис уже запущен — второй раз игра его не запускает", "NOT = { %s }" % flag)
            + ("\n" + need("dtp_need_dlc_ma", "Нужно дополнение The Machine Age — без него игра этот кризис не запускает", "has_machine_age_dlc = yes") if k == "cet" else "")
            + ("" if ev else "\n" + need("dtp_need_cr_ev", "Номер события этого кризиса в этой версии игры ещё не найден — кнопка временно выключена. Пришлите автору мода файлы events/*.txt, где упоминается этот кризис.", "always = no")),
            "cr_" + k, ("Запустить кризис «%s» (событие игры %s%s). Работает так же, как консольная команда «event %s»." % (n, ev, ", от имени спящих мародёров" if scope_type else "", ev)) if ev else "Кризис «%s»: номер события в этой версии игры ещё не найден — кнопка временно выключена." % n, sprite="GFX_dtp_btn_danger")
    confirm("cr_%s_ok" % k, "запустить кризис «%s» — его нельзя отменить" % n, 0, G4, GM(), "cr_" + k,
            "\n".join(['log = "DTP CRISIS: firing %s (%s)"' % (ev, k)] + ([] if not ev else [
                       ("set_global_flag = horde_triggered   # как в самой игре (marauder_events.txt): иначе marauder.500 молча не сработает до середины партии\n" +
                         B("random_country", B("limit", "is_country_type = %s" % scope_type), "country_event = { id = %s }" % ev) if scope_type
                        else B("from", "country_event = { id = %s }" % ev)),
                       B("from", "country_event = { id = dtp.%d days = 2 }" % chk_ev, "country_event = { id = dtp.%d days = 2 }" % (chk_ev + 1))])), "gm", 61)
    _CR_EV.append(B("country_event", "id = dtp.%d" % chk_ev, "title = %s" % loc("dtp.%d.name" % chk_ev, "§Y«ВЕДУЩИЙ»§! Кризис запущен"),
        "desc = %s" % loc("dtp.%d.desc" % chk_ev, "Проверка Debug Toolpack: кризис «%s» §Gначался§! — в игре появились его признаки.\\n\\n§gСообщение видит только ведущий.§!" % n),
        "picture = GFX_evt_dtp_ann_1113", "is_triggered_only = yes", B("trigger", flag),
        B("immediate", 'log = "DTP CRISIS: %s OK"' % k), B("option", "name = %s" % loc("dtp.%d.o0" % chk_ev, "Понятно"))))
    _CR_EV.append(B("country_event", "id = dtp.%d" % (chk_ev + 1), "title = %s" % loc("dtp.%d.name" % (chk_ev + 1), "§Y«ВЕДУЩИЙ»§! Кризис не обнаружен"),
        "desc = %s" % loc("dtp.%d.desc" % (chk_ev + 1), "Проверка Debug Toolpack: признаков кризиса «%s» пока §Oнет§!. Возможно, игра не разрешает его сейчас (условия события, настройки партии, уже был другой кризис) или номер события в этой версии другой.\\n\\nПришлите автору мода game.log (строки DTP CRISIS) и файлы events/crisis_*.txt из папки игры.\\n\\n§gСообщение видит только ведущий.§!" % n),
        "picture = GFX_evt_dtp_ann_1105", "is_triggered_only = yes", B("trigger", "NOT = { %s }" % flag),
        B("immediate", 'log = "DTP CRISIS: %s NOT DETECTED"' % k), B("option", "name = %s" % loc("dtp.%d.o0" % (chk_ev + 1), "Понятно"))))
CSU = lambda f: act("gm", "\n".join([B("if", B("limit", "NOT = { exists = event_target:dtp_cs_owner }"), B("from", "save_global_event_target_as = dtp_cs_owner", setv("dtp_cs_mult", 1))),
    "multiply_crisis_strength = %s" % f,
    B("event_target:dtp_cs_owner", "multiply_variable = { which = dtp_cs_mult value = %s }" % f,
      "get_galaxy_setup_value = { which = dtp_cs_base setting = crisis_strength_scale }", setv("dtp_cs_eff", "dtp_cs_base"), "multiply_variable = { which = dtp_cs_eff value = dtp_cs_mult }")]), 61, False)
# сила кризиса: ведущий выбирает желаемую ИТОГОВУЮ силу (как в настройках партии: 1 = обычная), мод подбирает множитель.
# Игра умеет только умножать силу (multiply_crisis_strength), поэтому шаги ×2/×0.5, затем ×1.25/×0.8 — итог около ±10% от цели.
def cs_apply(des_from_field):
    own = ["get_galaxy_setup_value = { which = dtp_cs_base setting = crisis_strength_scale }",
           (setv("dtp_cs_des", "from.dtp_cst") + "\ndivide_variable = { which = dtp_cs_des value = dtp_cs_base }") if des_from_field else setv("dtp_cs_des", 1)]
    def step(f, cmp_f, op, rel):
        # пока mult*f [op] des*rel: умножить силу на f
        return B("while", "count = 40",
                 setv("dtp_cs_t", "dtp_cs_mult"), "multiply_variable = { which = dtp_cs_t value = %s }" % cmp_f,
                 setv("dtp_cs_d", "dtp_cs_des"), "multiply_variable = { which = dtp_cs_d value = %s }" % rel,
                 B("if", B("limit", "check_variable = { which = dtp_cs_t value %s dtp_cs_d }" % op),
                   "multiply_crisis_strength = %s" % f, "multiply_variable = { which = dtp_cs_mult value = %s }" % f))
    own += [step("2", "2", "<=", "1"), step("0.5", "1", ">=", "2"), step("1.25", "1.25", "<=", "1.1"), step("0.8", "1", ">=", "1.125"),
            setv("dtp_cs_eff", "dtp_cs_base"), "multiply_variable = { which = dtp_cs_eff value = dtp_cs_mult }"]
    return act("gm", "\n".join([B("if", B("limit", "NOT = { exists = event_target:dtp_cs_owner }"), B("from", "save_global_event_target_as = dtp_cs_owner", setv("dtp_cs_mult", 1))),
                                 B("from", B("if", B("limit", "NOT = { is_variable_set = dtp_cst }"), setv("dtp_cst", 1))),
                                 B("event_target:dtp_cs_owner", *own), 'log = "DTP CRISIS: strength set"']), 61, False)
CSX = CX0 + 5 * 122
CSTI = B("from", B("if", B("limit", "NOT = { is_variable_set = dtp_cst }"), setv("dtp_cst", 1)))
button("cr_m", "−", CSX, CY + 9 * ROW, 30, potential=G4, sprite="GFX_dtp_btn_key", tt="Уменьшить желаемую силу кризиса на 0.25.",
       effect=CSTI + "\n" + B("from", "change_variable = { which = dtp_cst value = -0.25 }", B("if", B("limit", chk("dtp_cst", 0.25, "<")), setv("dtp_cst", 0.25))))
button("cr_v", "§Y×[From.dtp_cst]§!", CSX + 34, CY + 9 * ROW, 66, 30, sprite="GFX_dtp_field", label=True, potential=G4,
       tt="Желаемая итоговая сила кризиса: 1 — как в обычной игре, 2 — вдвое сильнее, 0.5 — вдвое слабее. Меняйте кнопками − и +, затем «Задать силу».")
button("cr_p", "+", CSX + 104, CY + 9 * ROW, 30, potential=G4, sprite="GFX_dtp_btn_key", tt="Увеличить желаемую силу кризиса на 0.25.",
       effect=CSTI + "\n" + B("from", "change_variable = { which = dtp_cst value = 0.25 }", B("if", B("limit", chk("dtp_cst", 10, ">")), setv("dtp_cst", 10))))
button("cr_set", "Задать силу", CSX + 138, CY + 9 * ROW, CWF - 5 * 122 - 138, potential=G4, allow=GM(), effect=cs_apply(True), sprite="GFX_dtp_btn_warn",
       tt="Сделать итоговую силу кризиса примерно равной выбранному числу (точность около ±10%: игра умеет только умножать силу). Действует на текущий и будущие кризисы.")
x, y, w = grid(0, cols=1, row0=10)
CRNOW = [("swarm", "Преторины"), ("extradimensional", "Незваные"), ("ai_empire", "Контингенция"), ("synth_queen", "Цетана"), ("awakened_synth_queen", "Цетана"),
         ("gray_goo", "Серая буря"), ("awakened_marauders", "Великий хан")]
seen = set()
for ct, n in CRNOW:
    if n in seen: continue
    seen.add(n); cts = [c for c, nn in CRNOW if nn == n]
    lab("cr_now_" + ct, "§gСейчас:§! §Rидёт кризис «%s»§!" % n, x, y + 2, 330, potential=G4 + "\n" + B("OR", *["any_country = { is_country_type = %s }" % c for c in cts]))
lab("cr_now_none", "§gСейчас:§! §Gкризисов нет§!", x, y + 2, 330, potential=G4 + "\nNOT = { any_country = { OR = { %s } } }" % " ".join("is_country_type = %s" % c for c, _ in CRNOW))
button("cr_reset", "↺ Как в настройках", x + w - 150, y, 150, potential=G4 + "\nexists = event_target:dtp_cs_owner", allow=GM(), effect=cs_apply(False),
       tt="Вернуть силу кризиса к значению из настроек партии (снять множитель Toolpack).")
lab("cr_str", "§gСила:§! ×[dtp_cs_owner.dtp_cs_base] настр. · ×[dtp_cs_owner.dtp_cs_mult] Toolpack = §Y×[dtp_cs_owner.dtp_cs_eff]§!", x + 336, y + 2, w - 336 - 156,
    potential=G4 + "\nexists = event_target:dtp_cs_owner")
lab("cr_str0", "§gСила кризиса:§! как в настройках партии §g(Toolpack не менял)§!", x + 336, y + 2, w - 336, potential=G4 + "\nNOT = { exists = event_target:dtp_cs_owner }")

# ---- таймер сессии: «через N лет — конец сессии», за месяц — предупреждение
ys = CY + 11 * ROW
button("ss_h", "§YТАЙМЕР СЕССИИ§!", CX0, ys + 3, 150, 24, potential=G4, sprite="GFX_dtp_label", label=True,
       tt="Конец сессии через выбранный срок игрового времени. За месяц до конца всем игрокам — предупреждение, в конце — окно «Сессия окончена: ставим паузу и сохраняемся».")
SX0 = CX0 + 152
SESS = "has_global_flag = dtp_sess"
def sess_on(months):
    return act("gm", "\n".join(["remove_global_flag = dtp_sess", "remove_global_flag = dtp_sess_warn",
        "set_timed_global_flag = { flag = dtp_sess days = %d }" % (months * 30),
        "set_timed_global_flag = { flag = dtp_sess_warn days = %d }" % (months * 30 - 30), "set_global_flag = dtp_sess_was", "set_global_flag = dtp_sess_warn_was",
        B("from", "save_global_event_target_as = dtp_sess_owner", "export_trigger_value_to_variable = { trigger = years_passed variable = dtp_sess_y }",
          "change_variable = { which = dtp_sess_y value = %d }" % (2200 + months // 12), setv("dtp_sess_m", months)),
        PLAYERS("country_event = { id = dtp.1216 }")]), 60, False)
for i, (mo, n) in enumerate([(12, "1 год"), (24, "2 года"), (36, "3 года"), (48, "4 года"), (60, "5 лет")]):
    button("ss_%d" % mo, n, SX0 + i * 96, ys, 90, 30, potential=G4, allow=GM(), effect=sess_on(mo), sprite="GFX_dtp_btn_go",
           tt="Сессия закончится через %s игрового времени. Всем игрокам придёт окно с годом окончания." % n)
button("ss_off", "✕ Отменить (до [dtp_sess_owner.dtp_sess_y] г.)", SX0 + 5 * 96, ys, CWF - 152 - 5 * 96, 30, potential=G4 + "\n" + SESS + "\nexists = event_target:dtp_sess_owner", allow=GM(), sprite="GFX_dtp_btn_danger",
       tt="Таймер идёт: сессия закончится примерно в указанном году. Нажмите, чтобы отменить.",
       effect=act("gm", "\n".join(["remove_global_flag = dtp_sess", "remove_global_flag = dtp_sess_warn", "remove_global_flag = dtp_sess_was", "remove_global_flag = dtp_sess_warn_was"]), 60, False))
lab("ss_st_off", "§gтаймер не запущен§!", SX0 + 5 * 96 + 10, ys + 3, 300, potential=G4 + "\nNOT = { %s }" % SESS)

# ---------- 16, страница 5: СЕНАТ — Галактическое сообщество
# Игра сама ведёт заседания и голосования (команды «начать голосование» в 4.5 нет). Ведущий объявляет начало/конец заседания,
# может сразу принять текущую резолюцию (тип ищется перебором всех резолюций игры) и управляет Советом и Хранителем.
G5 = T(16, B("from", chk("dtp_gmpage", 5)))
RES_KEYS = []
for _f in sorted(glob.glob(os.path.join(VC, "resolutions", "*.txt"))):
    if "README" in _f: continue
    RES_KEYS += re.findall(r"^([a-z][a-z0-9_]*) = \{", open(_f, encoding="utf-8-sig").read(), re.M)
RES_KEYS = [k for k in dict.fromkeys(RES_KEYS) if k.startswith("resolution_")]   # «any = {» в 00_resolutions — не резолюция
_pc = [B("if" if i == 0 else "else_if", B("limit", "is_voting_on_resolution = %s" % r), "pass_resolution = %s" % r, 'log = "DTP SENATE: passed %s"' % r)
       for i, r in enumerate(RES_KEYS)]
EFF.append(B("dtp_gc_pass_current", *_pc))
_cc = [B("if" if i == 0 else "else_if", B("limit", "is_voting_on_resolution = %s" % r), "cancel_resolution = %s" % r, 'log = "DTP SENATE: rejected %s"' % r)
       for i, r in enumerate(RES_KEYS)]
EFF.append(B("dtp_gc_reject_current", *_cc))
GCM = lambda: need("dtp_need_gc", "Галактическое сообщество ещё не создано", "is_galactic_community_formed = yes")
GCV = lambda: need("dtp_need_gcvote", "Сейчас в Галактическом сообществе нет голосования", "is_voting_on_resolution = any")
SESS_ON = "has_global_flag = dtp_gc_session"
# 12.1: кто сейчас Хранитель / Император, сколько членов в сообществе и в Совете — снимок при открытии страницы и после каждой команды
GC_SCAN_E = "\n".join([B("if", B("limit", "exists = event_target:%s" % t), "clear_global_event_target = %s" % t) for t in ("dtp_gc_cus", "dtp_gc_emp")] +
    [B("random_country", B("limit", "is_galactic_custodian = yes"), "save_global_event_target_as = dtp_gc_cus"),
     B("random_country", B("limit", "is_galactic_emperor = yes"), "save_global_event_target_as = dtp_gc_emp"),
     B("from", "save_global_event_target_as = dtp_gc_own", setv("dtp_gc_n", 0), setv("dtp_gc_cn", 0)),
     B("every_country", B("limit", "is_galactic_community_member = yes"), B("event_target:dtp_gc_own", "change_variable = { which = dtp_gc_n value = 1 }")),
     B("every_country", B("limit", "is_part_of_galactic_council = yes"), B("event_target:dtp_gc_own", "change_variable = { which = dtp_gc_cn value = 1 }"))])
EFF.append(B("dtp_gc_scan", GC_SCAN_E))
x, y, w = grid(0, cols=1)
lab("se_h", "§YСЕНАТ — ГАЛАКТИЧЕСКОЕ СООБЩЕСТВО§!", x, y, w - 306, potential=G5)
for i, (k, on, off, cond) in enumerate([("gc", "§gСообщество:§! §Gсоздано§!", "§gСообщество:§! §Oнет§!", "is_galactic_community_formed = yes"),
                                        ("v", "§gГолосование:§! §Yидёт§!", "§gГолосование:§! §gнет§!", "is_voting_on_resolution = any"),
                                        ("c", "§gСовет:§! §Gсоздан§!", "§gСовет:§! §gнет§!", "is_galactic_council_established = yes"),
                                        ("d", "§gСилы обороны:§! §Gесть§!", "§gСилы обороны:§! §gнет§!", "galactic_defense_force_exists = yes")]):
    x, y, w = grid(i, cols=4, row0=1)
    lab("se_s_%s1" % k, on, x, y + 2, w, potential=G5 + "\n" + cond)
    lab("se_s_%s0" % k, off, x, y + 2, w, potential=G5 + "\nNOT = { %s }" % cond)
# ряд 2: кто есть кто (снимок) + обновить; 12.1.2: имена держав длинные — по полтора столбца, счётчики — справа в заголовке
x, y, w = grid(0, cols=4, row0=2)
_W15 = (3 * w + 12) // 2 - 3
lab("se_wcus1", "§gХранитель:§! §Y[dtp_gc_cus.GetName]§!", x, y + 2, _W15, potential=G5 + "\nexists = event_target:dtp_gc_cus")
lab("se_wcus0", "§gХранитель:§! нет", x, y + 2, _W15, potential=G5 + "\nNOT = { exists = event_target:dtp_gc_cus }")
lab("se_wemp1", "§gИмператор:§! §Y[dtp_gc_emp.GetName]§!", x + _W15 + 6, y + 2, _W15, potential=G5 + "\nexists = event_target:dtp_gc_emp")
lab("se_wemp0", "§gИмператор:§! нет", x + _W15 + 6, y + 2, _W15, potential=G5 + "\nNOT = { exists = event_target:dtp_gc_emp }")
x3, _, w3 = grid(3, cols=4, row0=2)
# 12.1.6: счётчик — в ряду «кто есть кто»; в шапке справа — заметная кнопка-окно «Все резолюции сообщества»
lab("se_cnt", "§gЧленов:§! §Y[dtp_gc_own.dtp_gc_n]§! §g· в Совете:§! §Y[dtp_gc_own.dtp_gc_cn]§!", x3, y + 2, w3, potential=G5 + "\nexists = event_target:dtp_gc_own")
x, y, w = grid(0, cols=1)
button("se_allres", "Все резолюции сообщества", x + w - 300, y - 2, 300, 30, potential=G5, effect=ED_OPEN_AT(16, 1), sprite="GFX_dtp_btn_go",
       tt="Открыть окно «Сенат» редактора: все %d резолюций сообщества по разделам, со значками игры. Любую можно §Gпринять сразу§!, §Yпоставить на голосование§! или §Rотменить§!. Зелёная рамка — резолюция действует, жёлтая — голосуется." % len(RES_KEYS))
x, y, w = grid(0, cols=1, row0=3)
lab("se_h2", "§YГОЛОСОВАНИЕ И РЕЗОЛЮЦИИ§!  §gдосрочно завершить голосование · любая резолюция — кнопка «Все резолюции сообщества» вверху§!", x, y, w, potential=G5)
SE = []   # (ключ, подпись, тело, условие, код, подсказка, нужна ли цель A)
SE += [
       ("pass", "Досрочно: принять", B("from", "dtp_gc_pass_current = yes") + "\n" + PLAYERS("country_event = { id = dtp.1261 }"), GCM() + "\n" + GCV(), 62,
        "По-настоящему завершить текущее голосование досрочно: резолюция принимается сразу (как будто голосование закончилось «за»). Всем игрокам — окно «Резолюция принята».", False),
       ("reject", "Досрочно: отклонить", B("from", "dtp_gc_reject_current = yes") + "\n" + PLAYERS("country_event = { id = dtp.1263 }"), GCM() + "\n" + GCV(), 62,
        "По-настоящему завершить текущее голосование досрочно: резолюция снимается и не принимается. Всем игрокам — окно «Резолюция отклонена».", False),
       ("join", "Все — в сообщество", PLAYERS(B("if", B("limit", "NOT = { is_galactic_community_member = yes }"), "add_to_galactic_community = yes")), GCM(), 62,
        "Принять в Галактическое сообщество всех живых игроков, которые ещё не в нём.", False)]
TA = lambda eff: B("event_target:dtp_t", eff)
SE += [("a_in", "A — в сообщество", TA("add_to_galactic_community = yes"), GCM() + "\n" + N_TC(), 62, "Принять державу A в Галактическое сообщество.", True),
       ("a_out", "A — из сообщества", TA("remove_from_galactic_community = yes"), GCM() + "\n" + N_TC(), 62, "Исключить державу A из Галактического сообщества.", True),
       None,      # 12.1.6: место кнопки «Обновить» («Все резолюции» — в шапке страницы)
       ("gdf1", "Силы обороны: создать", "set_galactic_defense_force = yes", GCM(), 62,
        "Создать Силы обороны Галактики (у Императора — Имперскую армаду), как после резолюции сообщества. Флоты в них передают сами державы.", False),
       ("gdf0", "Силы обороны: роспуск", "set_galactic_defense_force = no", GCM(), 62,
        "Распустить Силы обороны Галактики (Имперскую армаду).", False)]
GCC = lambda: need("dtp_need_gcc", "Галактический совет ещё не создан (он появляется позже сообщества)", "is_galactic_council_established = yes")
SE2 = [("c_in", "A — в Совет", TA("add_to_galactic_council = yes"), GCM() + "\n" + N_TC(), "Добавить державу A в Галактический совет."),
       ("c_out", "A — из Совета", TA("remove_from_galactic_council = yes"), GCM() + "\n" + N_TC(), "Убрать державу A из Галактического совета."),
       ("c_perm", "A — постоянный член", TA("add_permanent_councillor = yes"), GCM() + "\n" + N_TC(), "Дать державе A постоянное место в Совете."),
       ("c_unperm", "Снять постоянное место", TA("remove_permanent_councillor = yes"), GCM() + "\n" + N_TC(), "Забрать у державы A постоянное место в Совете."),
       ("sz_p", "Совет: +1 место", "increase_council_size = yes", GCM(), "Добавить одно место в Галактическом совете."),
       ("sz_m", "Совет: −1 место", "decrease_council_size = yes", GCM(), "Убрать одно место в Галактическом совете."),
       ("veto1", "Вето: включить", "set_council_veto = yes\nset_global_flag = galactic_council_veto", GCM() + "\n" + GCC(), "Члены Галактического совета смогут накладывать вето на резолюции (как после резолюции «Право вето»). Нужен созданный Совет."),
       ("veto0", "Вето: выключить", "set_council_veto = no\nremove_global_flag = galactic_council_veto", GCM() + "\n" + GCC(), "Члены Галактического совета больше не смогут накладывать вето. Нужен созданный Совет."),
       ("em1", "Чрезв. меры: вкл", "set_council_emergency_measures = yes", GCM() + "\n" + GCC(), "Члены Совета смогут предлагать чрезвычайные меры. Нужен созданный Совет."),
       ("em0", "Чрезв. меры: выкл", "set_council_emergency_measures = no", GCM() + "\n" + GCC(), "Члены Совета не смогут предлагать чрезвычайные меры. Нужен созданный Совет."),
       ("cus1", "A — Хранитель", TA("set_galactic_custodian = yes"), GCM() + "\n" + N_TC(), "Сделать державу A Хранителем Галактики (Кастодианом)."),
       ("cus0", "Снять Хранителя", TA("set_galactic_custodian = no"), GCM() + "\n" + N_TC(), "Лишить державу A статуса Хранителя."),
       ("cus_t", "Хранитель +10 лет", "add_custodian_term_days = 3600", GCM(), "Продлить срок текущего Хранителя на 10 лет."),
       ("cus_inf", "Хранитель навсегда", "set_custodian_term_days = -1", GCM(), "Сделать полномочия текущего Хранителя бессрочными."),
       ("emp1", "A — Император", TA("set_galactic_emperor = yes") + "\n" + B("event_target:dtp_t", "save_global_event_target_as = dtp_emp_new") + "\n" + PLAYERS("country_event = { id = dtp.1264 }"),
        N_TC(), "Провозгласить державу A Галактическим императором. Всем игрокам придёт окно."),
       ("emp0", "Снять Императора", TA("set_galactic_emperor = no"), N_TC(), "Лишить державу A титула Галактического императора."),
       ("auth_p", "Авторитет +25", "add_imperial_authority = 25", "", "Имперский авторитет +25 (влияет на власть императора над членами империи)."),
       ("auth_m", "Авторитет −25", "add_imperial_authority = -25", "", "Имперский авторитет −25."),
       ("ecc1", "Имп. меняет Совет: да", "set_emperor_can_change_council_members = yes", "", "Император сможет менять членов Имперского совета."),
       ("ecc0", "Имп. меняет Совет: нет", "set_emperor_can_change_council_members = no", "", "Император не сможет менять членов Имперского совета.")]
for i, it in enumerate(SE):
    x, y, w = grid(i, cols=4, row0=4)
    if it is None:
        button("se_scan", "↻ Обновить", x, y, w, potential=G5, effect="dtp_gc_scan = yes", sprite="GFX_dtp_btn",
               tt="Обновить: кто сейчас Хранитель и Император, сколько держав в сообществе и в Совете. Обновляется и сама — при открытии страницы и после каждой команды «Сената».")
        continue
    k, n, body, al, code, tt, needs_t = it
    button("se_" + k, n, x, y, w, potential=G5, allow=GM() + ("\n" + al if al else ""), effect=act("gm", body + "\ndtp_gc_scan = yes", code, needs_t), sprite="GFX_dtp_si_" + k, tt=tt)
x, y, w = grid(0, cols=1, row0=6)
lab("se_h3", "§YСОВЕТ, ХРАНИТЕЛЬ, ИМПЕРАТОР§!  §gдержава A — в карточке сверху§!", x, y, w, potential=G5)
for i, (k, n, body, al, tt) in enumerate(SE2):
    x, y, w = grid(i, cols=4, row0=7)
    button("se_" + k, n, x, y, w, potential=G5, allow=GM() + ("\n" + al if al else ""), effect=act("gm", body + "\ndtp_gc_scan = yes", 62, "dtp_t" in body), tt=tt, sprite="GFX_dtp_si_" + k)

# ---------- 11. Доступ
area(11)
humans = "count_country = { limit = { is_ai = no } count %s }"
x, y, w = grid(0, cols=1)
lab("ac_h", "ХОСТ партии: §Y[dtp_host.GetName]§!", x, y, w, potential=T(11, "has_global_flag = dtp_host_set\nexists = event_target:dtp_host"))
lab("ac_0", "§RХОСТ не назначен§! — инструменты закрыты для всех.", x, y, w, potential=T(11, "NOT = { has_global_flag = dtp_host_set }"))
x, y, w = grid(0, row0=1)
button("ac_solo", "Стать ХОСТом", x, y, w, potential=T(11, "NOT = { has_global_flag = dtp_host_set }"),
       allow=need("dtp_need_solo", "Только если вы единственный живой игрок", humans % "= 1"),
       effect=B("if", B("limit", "NOT = { has_global_flag = dtp_host_set }", humans % "= 1"), B("from", "dtp_make_host = yes"), GM_OFFER, "dtp_result = { CODE = 25 }"))
x, y, w = grid(1, cols=3, row0=1)
button("ac_claim", "Запросить статус (голосование)", x, y, 2 * w + 6, potential=T(11, "NOT = { has_global_flag = dtp_host_set }"),
       allow=need("dtp_need_multi", "В партии один игрок — используйте «Стать ХОСТом»", humans % "> 1") + "\n" + need("dtp_need_novote", "Голосование уже идёт", "NOT = { has_global_flag = dtp_vote_open }"),
       effect=B("from", B("if", B("limit", "NOT = { has_global_flag = dtp_host_set }", "NOT = { has_global_flag = dtp_vote_open }"),
                "set_global_flag = dtp_vote_open", "save_global_event_target_as = dtp_claimant", setv("dtp_votes_yes", 0), setv("dtp_votes_need", 0),
                "set_country_flag = dtp_claimant_self",
                B("every_country", B("limit", "is_ai = no", "NOT = { has_country_flag = dtp_claimant_self }"), "set_country_flag = dtp_vote_pending",
                  B("prev", "change_variable = { which = dtp_votes_need value = 1 }"), "country_event = { id = dtp.13 }"),
                "remove_country_flag = dtp_claimant_self", "country_event = { id = dtp.14 days = 30 }")),
       tt="Статус подтверждают все игроки: каждому придёт окно «За/Против».")
x, y, w = grid(0, row0=1)
button("ac_resign", "Сложить полномочия", x, y, w, potential=T(11, B("from", "dtp_is_host = yes")),
       effect=B("from", "remove_country_flag = dtp_host", "dtp_gm_off = yes") + "\nremove_global_flag = dtp_host_set\ndtp_result = { CODE = 25 }", sprite="GFX_dtp_btn_danger",
       tt="Сложить статус ХОСТа. Если у вас роль Гейм-мастера — она тоже снимается, держава становится обычной.")
x, y, w = grid(0, cols=1, row0=2)
button("ac_auto", "Назначить ХОСТом первую державу игроков (держава хоста)", x, y, w, potential=T(11, "NOT = { has_global_flag = dtp_host_set }"),
       effect="dtp_auto_host = yes\n" + GM_OFFER + "\ndtp_result = { CODE = 25 }", sprite="GFX_dtp_btn_go",
       tt="ХОСТом станет держава игрока с самым маленьким номером. В новой сетевой партии это держава хоста (номер 0) — даже если нажал другой игрок, статус получит хост, а не он. В загруженном сохранении проверьте имя в окне «Назначен ХОСТ»: если это не хост, он может передать статус.")
per_k_label("ac_who", "Права державы-цели: §Y[dtp_tc_#.GetName]§!", CX, CY + 2 * ROW, CW, pot_extra=T(11, B("from", "dtp_is_host = yes")), tgt="dtp_tc")
HOST = need("dtp_need_host", "Права выдаёт только ХОСТ", B("from", "dtp_is_host = yes")) + "\n" + need("dtp_need_human", "Выбранная держава — не живой игрок", "dtp_tc_human = yes")
for i, (p, n) in enumerate(PERMS):
    x, y, w = grid(i, cols=4, row0=3)
    hp = "dtp_tc_hasperm = { P = %s }" % p
    button("pm_%s_on" % p, "✔ " + PSHORT[p], x, y, w, potential=T(11, B("from", "dtp_is_host = yes") + "\n" + hp), allow=HOST,
           effect=act("force", B("event_target:dtp_t", "remove_country_flag = dtp_perm_%s" % p), 24).replace("dtp_has_perm = { P = force }", "dtp_is_host = yes"),
           sprite="GFX_dtp_btn_on", tt="Право «%s» выдано. Нажмите, чтобы ОТОЗВАТЬ." % n)
    button("pm_" + p, "– " + PSHORT[p], x, y, w, potential=T(11, B("from", "dtp_is_host = yes") + "\nNOT = { %s }" % hp), allow=HOST,
           effect=act("force", B("event_target:dtp_t", "set_country_flag = dtp_perm_%s" % p), 24).replace("dtp_has_perm = { P = force }", "dtp_is_host = yes"),
           tt="Право «%s» не выдано. Нажмите, чтобы ВЫДАТЬ." % n)
x, y, w = grid(0, cols=1, row0=6)
button("ac_transfer", "Передать статус ХОСТа державе-цели", x, y, w, potential=T(11, B("from", "dtp_is_host = yes")), allow=HOST,
       effect="dtp_load = yes\n" + B("from", "save_global_event_target_as = dtp_offer_from") + "\n" + B("event_target:dtp_t", "country_event = { id = dtp.15 }"),
       tt="Игроку придёт запрос; статус перейдёт после его согласия.")
x, y, w = grid(0, cols=2, row0=7)
GMR = B("from", "has_country_flag = dtp_gm_role")
button("ac_gm_on", "Принять роль Гейм-мастера", x, y, w, potential=T(11, B("from", "dtp_is_host = yes") + "\nNOT = { %s }" % GMR), sprite="GFX_dtp_btn_go",
       allow=need("dtp_need_host2", "Роль Гейм-мастера может взять только ХОСТ", B("from", "dtp_is_host = yes")),
       effect=B("from", "dtp_gm_on = yes") + "\ndtp_result = { CODE = 25 }",
       tt="Ваша держава становится державой Гейм-мастера: видит всю галактику и все державы, разведка и шифровка 1000, огромные бонусы к науке и ресурсам, население не растёт. Галактическое сообщество вас не учитывает (как угасшую империю) и не принимает. Вам нельзя объявить войну и закрыть для вас границы (все открывают их вам и вы — им); филиалы мегакорпораций и синдикатов на ваших планетах запрещены (имеющиеся закрываются). Сами вы можете всё. Снимается кнопкой «Сложить роль».")
button("ac_gm_off", "Сложить роль Гейм-мастера", x, y, w, potential=T(11, GMR), sprite="GFX_dtp_btn_danger",
       effect=B("from", "dtp_gm_off = yes") + "\ndtp_result = { CODE = 25 }",
       tt="Держава снова становится обычной: этика, бонусы и особые правила Гейм-мастера снимаются.")
x, y, w = grid(1, cols=2, row0=7)
lab("ac_gm_st1", "§YРоль Гейм-мастера: ВЗЯТА§!", x + 4, y + 4, w, potential=T(11, GMR))
lab("ac_gm_st0", "§gРоль Гейм-мастера: не взята§!", x + 4, y + 4, w, potential=T(11, "NOT = { %s }" % GMR))
x, y, w = grid(0, cols=1, row0=8)
lab("ac_note", "Проверка прав настоящая: игра сообщает кнопке, кто её нажал, права проверяются при выполнении.", x, y, w, potential=T(11))
for i, t in enumerate(["§YКАК НАЗНАЧАЕТСЯ ХОСТ§!  §gтолько хост партии, без голосования§!",
                       "§g1. Новая партия: через день после старта ХОСТом сам становится хост — его держава первая (номер 0).§!",
                       "§g2. Загруженное сохранение: «Назначить ХОСТом первую державу игроков» или заранее в одиночной игре «Стать ХОСТом».§!",
                       "§g3. Дальше ХОСТ сам выдаёт права (кнопки выше) и может передать статус. Голосование — только если ХОСТа нет.§!"]):
    x, y, w = grid(0, cols=1, row0=9 + i)
    lab("ac_how%d" % i, t, x, y, w, potential=T(11))

# ---------- 12. Журнал
area(12)
for k in range(1, 9):
    x, y, w = grid(0, cols=1, row0=k - 1)
    pe = T(12, "exists = event_target:dtp_log%d_actor" % k)
    lab("log%d" % k, "%d. §Y[dtp_log%d_actor.GetName]§! → [dtp_log%d_tgt.GetName]" % (k, k, k), x, y, 300, potential=pe + "\nexists = event_target:dtp_log%d_tgt" % k)
    lab("log%d_nt" % k, "%d. §Y[dtp_log%d_actor.GetName]§!" % (k, k), x, y, 300, potential=pe + "\nNOT = { exists = event_target:dtp_log%d_tgt }" % k)
    for c, t in CODES.items():
        lab("log%d_c%d" % (k, c), t, x + 306, y, w - 450, potential=pe + "\n" + B("event_target:dtp_log%d_actor" % k, chk("dtp_logcode_%d" % k, c)))
    for r, rt in [(1, "§GОК§!"), (0, "§RОТКАЗ§!"), (2, "§OНЕ ВЫПОЛНЕНО§!")]:
        lab("log%d_r%d" % (k, r), rt, x + w - 140, y, 140, potential=pe + "\n" + B("event_target:dtp_log%d_actor" % k, chk("dtp_logres_%d" % k, r)))

# ---- самопроверка: тест ставит и сразу убирает изменение, итог — в строке итога и в журнале
x, y, w = grid(0, cols=1, row0=8)
lab("ts_h", "§YПРОВЕРКА РАБОТЫ МОДА§!  §gтесты, а не инструменты: каждый сам всё возвращает; итог — в строке снизу§!", x, y, w, potential=T(12))
def selftest(name, p, setup, check, undo, need_obj):
    eff = "\n".join([INIT, "dtp_load = yes", "dtp_disarm = yes",
        B("if", B("limit", B("from", "dtp_has_perm = { P = %s }" % p)), setup,
          B("if", B("limit", check), 'log = "DTP TEST %s: OK"' % name, "dtp_result = { CODE = 56 }"),
          B("else", 'log = "DTP TEST %s: FAIL"' % name, "dtp_fail = { CODE = 56 }"), undo),
        B("else", "dtp_deny = { CODE = 56 }")])
    return eff
TESTS = [("pmod", "Тест: бонус планеты", "planet", N_TP(),
          B("event_target:dtp_p", "add_modifier = { modifier = dtp_up_stab days = 30 }"), B("event_target:dtp_p", "has_modifier = dtp_up_stab"),
          B("event_target:dtp_p", "remove_modifier = dtp_up_stab"), "Ставит выбранной планете модификатор Toolpack, проверяет, что он есть, и убирает."),
         ("cmod", "Тест: бонус державы A", "res", N_TC(),
          B("event_target:dtp_t", "add_modifier = { modifier = fleet_maneuvers days = 30 }"), B("event_target:dtp_t", "has_modifier = fleet_maneuvers"),
          B("event_target:dtp_t", "remove_modifier = fleet_maneuvers"), "Ставит державе A модификатор игры «Учения флота», проверяет и убирает."),
         ("mark", "Тест: отметка системы", "planet", N_TP(),
          B("event_target:dtp_s", "set_variable = { which = dtp_wasm value = 0 }", B("if", B("limit", "has_star_flag = dtp_marked"), "set_variable = { which = dtp_wasm value = 1 }"),
            B("if", B("limit", "NOT = { has_star_flag = dtp_marked }"), "dtp_mark_sys = yes")),
          B("event_target:dtp_s", "has_star_flag = dtp_marked"),
          B("event_target:dtp_s", B("if", B("limit", chk("dtp_wasm", 0)), "dtp_unmark_sys = yes")),
          "Отмечает систему выбранной планеты, проверяет отметку и снимает её (если система не была отмечена). Строки DTP MARK в game.log покажут, сменились ли звезда и имя."),
         ("res", "Тест: ресурсы A", "res", N_TC(),
          B("event_target:dtp_t", "export_resource_stockpile_to_variable = { resource = energy variable = dtp_e0 }", "add_resource = { energy = 1 }",
            "export_resource_stockpile_to_variable = { resource = energy variable = dtp_e1 }", "subtract_variable = { which = dtp_e1 value = dtp_e0 }"),
          B("event_target:dtp_t", chk("dtp_e1", 0, ">")),
          B("event_target:dtp_t", "add_resource = { energy = -1 }"), "Добавляет державе A 1 энергию, проверяет склад и возвращает обратно.")]
for i, (k, n, p, need_obj, setup, check, undo, tt) in enumerate(TESTS):
    x, y, w = grid(i, cols=4, row0=9)
    button("st_" + k, n, x, y, w, potential=T(12), allow=need_perm(p) + "\n" + need_obj, effect=selftest(k, p, setup, check, undo, need_obj), tt=tt, sprite="GFX_dtp_btn_go")

# ================================================================ ПОЛОСЫ В ОКНАХ ОБЪЕКТОВ
ANY = B("from", "dtp_has_any_perm = yes")
SPL = "is_scope_type = planet\n" + ANY
lab("ps_title", "§YDEBUG TOOLPACK§! · [This.GetName] §g— полосу можно тянуть§!", 0, 0, 510 if UIOD else 600, potential=SPL, where="planet")
# 11.1.3: видно, что объект уже выбран — «✔ Выбрана» (нажатие выбирает снова)
IS_TP = orchain(lambda k: "is_same_value = event_target:dtp_tp_%d" % k)
button("ps_pick", "Выбрать", 0, 26, 130, potential=SPL + "\nNOT = { %s }" % IS_TP, effect="dtp_set_tp = yes\ndtp_result = { CODE = 29 }", where="planet", sprite="GFX_dtp_btn_go",
       tt="Сделать эту планету (или звезду) выбранной в Toolpack — вкладка «Планета».")
button("ps_picked", "✔ Выбрана", 0, 26, 130, potential=SPL + "\n" + IS_TP, effect="dtp_set_tp = yes\ndtp_result = { CODE = 29 }", where="planet", sprite="GFX_dtp_btn_on",
       tt="Эта планета (или звезда) уже выбрана в Toolpack — с ней работает вкладка «Планета».")
button("ps_tc", "Изменять эту державу", 136, 26, 170, potential=SPL + "\nexists = owner\n" + B("owner", "dtp_target_country = yes"), effect=B("owner", "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }", where="planet")
button("ps_rcp", "Передавать этой державе", 312, 26, 190, potential=SPL + "\nexists = owner\n" + B("owner", "dtp_target_country = yes"), effect=B("owner", "dtp_set_rcp = yes") + "\ndtp_result = { CODE = 29 }", where="planet")
DIAG = "\n".join(['log = "DTP STRIP click | this=[This.GetName]"', B("solar_system", 'log = "DTP STRIP system=[This.GetName]"',
    B("if", B("limit", "has_star_flag = dtp_marked"), 'log = "DTP STRIP system now MARKED"'), B("else", 'log = "DTP STRIP system NOT marked"'))])
MKTOG = B("solar_system", B("if", B("limit", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes"), B("else", "dtp_mark_sys = yes"))
button("ps_mark", "§R●§! ОТМЕТИТЬ систему   Alt+M", 0, 60, 250 if UIOD else 300, shortcut="alt+m", potential=SPL + "\n" + B("solar_system", "NOT = { has_star_flag = dtp_marked }"), allow=need_perm("planet"),
       effect=act("planet", MKTOG, 36, False) + "\n" + DIAG + "\ndtp_mlist = yes", where="planet", sprite="GFX_dtp_btn_warn",
       tt="Отметить эту систему (Alt+M, пока открыто окно планеты или звезды). На галактической карте звезда станет красной с кольцом, в подсказке системы — строка «Отмечено». Все отметки — во вкладке «Отмеченное».")
button("ps_unmark", "✕ Снять отметку   Alt+M", 0, 60, 250 if UIOD else 300, shortcut="alt+m", potential=SPL + "\n" + B("solar_system", "has_star_flag = dtp_marked"), allow=need_perm("planet"),
       effect=act("planet", MKTOG, 36, False) + "\ndtp_mlist = yes", where="planet", sprite="GFX_dtp_btn_on",
       tt="Снять отметку с этой системы (Alt+M). Звезда вернёт свой обычный вид.")
lab("ps_st_on", tren("§R● ОТМЕЧЕНА§!", "§R● MARKED§!"), 256 if UIOD else 306, 62, 110 if UIOD else 130, potential=SPL + "\n" + B("solar_system", "has_star_flag = dtp_marked"), where="planet")
lab("ps_st_off", tren("§gне отмечена§!", "§gnot marked§!"), 256 if UIOD else 306, 62, 110 if UIOD else 130, potential=SPL + "\n" + B("solar_system", "NOT = { has_star_flag = dtp_marked }"), where="planet")
# 11.3: открыть «Редактор планеты и системы» прямо из окна планеты (планета сразу становится выбранной)
# 11.9.1: редактор планеты — окно-событие. Пока он открыт: «В редактор» только меняет планету (без второго окна),
# «»» открывает окно заново (если его закрыли не кнопкой «Закрыть» или загрузили сохранение).
_PEX, _PEW = (370, 140) if UIOD else (440, 160)
_PEO = B("from", "has_country_flag = dtp_pe_open")
button("ps_edr", tren("В редактор", "To editor"), _PEX, 60, _PEW - 38, potential=SPL + "\n" + _PEO, effect=PE_OPEN_AT(reuse=True) + "\ndtp_set_tp = yes", where="planet", sprite="GFX_dtp_btn_go",
       tt=tren("Сделать эту планету выбранной в открытом «Редакторе планеты и системы».", "Make this planet the selected one in the open 'Planet & System Editor'."))
button("ps_edo", "»", _PEX + _PEW - 34, 60, 34, potential=SPL + "\n" + _PEO, effect=PE_OPEN_AT() + "\ndtp_set_tp = yes", where="planet", sprite="GFX_dtp_btn_go",
       tt=tren("Окна редактора планеты нет на экране? Открыть его заново для этой планеты.", "The planet editor window isn't on screen? Open it again for this planet."))
button("ps_ed", tren("Редактор планеты", "Planet editor"), _PEX, 60, _PEW, potential=SPL + "\nNOT = { %s }" % _PEO, effect=PE_OPEN_AT() + "\ndtp_set_tp = yes", where="planet", sprite="GFX_dtp_btn_go",
       tt=tren("Открыть «Редактор планеты и системы» для этой планеты (или звезды): тип, размер, звезда, залежи, районы, зоны, здания, аномалии, раскопки, специализация, природа, население.",
               "Open the 'Planet & System Editor' for this planet (or star): type, size, star, deposits, districts, zones, buildings, anomalies, dig sites, designation, features, population."))
SFL = "OR = { is_scope_type = fleet is_scope_type = ship }\n" + ANY
lab("fs_title", "§YDEBUG TOOLPACK§! · флот", 0, 0, 260, potential=SFL, where="fleet")
FLSAVE = B("if", B("limit", "is_scope_type = ship"), B("fleet", "dtp_set_tf = yes")) + "\n" + B("else", "dtp_set_tf = yes")
IS_TF = orchain(lambda k: "OR = { is_same_value = event_target:dtp_tf_%d AND = { is_scope_type = ship fleet = { is_same_value = event_target:dtp_tf_%d } } }" % (k, k))
button("fs_pick", "Выбрать флот", 0, 26, 140, potential=SFL + "\nNOT = { %s }" % IS_TF, effect=FLSAVE + "\ndtp_result = { CODE = 29 }", where="fleet", sprite="GFX_dtp_btn_go",
       tt="Сделать этот флот выбранным в Toolpack — вкладка «Флот».")
button("fs_picked", "✔ Выбран", 0, 26, 140, potential=SFL + "\n" + IS_TF, effect=FLSAVE + "\ndtp_result = { CODE = 29 }", where="fleet", sprite="GFX_dtp_btn_on",
       tt="Этот флот уже выбран в Toolpack — с ним работает вкладка «Флот».")
button("fs_tc", "Изменять эту державу", 146, 26, 170, potential=SFL + "\nexists = owner\n" + B("owner", "dtp_target_country = yes"), effect=B("owner", "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }", where="fleet")
button("fs_rep", "Ремонт", 322, 26, 100, potential=SFL, allow=need_perm("fleet"), effect=act("fleet", "repair_percentage = 1\nrepair_armor_percentage = 1\nrepair_shield_percentage = 1", 16, False), where="fleet")
button("fs_mark", "§R●§! Отметить систему флота", 0, 60, 260, potential=SFL + "\nexists = solar_system\n" + B("solar_system", "NOT = { has_star_flag = dtp_marked }"), allow=need_perm("planet"),
       effect=act("planet", B("solar_system", "dtp_mark_sys = yes"), 36, False) + "\ndtp_mlist = yes", where="fleet", sprite="GFX_dtp_btn_warn")
SH_ADD = "\n".join([FPROTO("owner"),
    B("owner", setv("dtp_shc", "from.dtp_shn")),
    B("if", B("limit", "exists = event_target:dtp_fproto"),
      B("while", B("limit", B("owner", chk("dtp_shc", 0, ">"))), B("create_ship", "name = random", "design = event_target:dtp_fproto", "graphical_culture = owner"),
        B("owner", "change_variable = { which = dtp_shc value = -1 }"))),
    'log = "DTP FLEET: ships added to fleet"'])
button("fs_add", "+ §Y[From.dtp_shn]§! кораблей", 266, 60, 166, potential="is_scope_type = fleet\n" + ANY + "\n" + B("from", "is_variable_set = dtp_shn"), allow=need_perm("fleet"), sprite="GFX_dtp_btn_go",
       effect=act("fleet", SH_ADD, 17, False), where="fleet",
       tt="Добавить в ЭТОТ флот корабли: тип, проект и количество — как выбрано в редакторе держав, вкладка «Флот и армии». Проект — выбранный там номер, иначе любой проект владельца флота этого типа.")
button("fs_unmark", "✕ Снять отметку системы", 0, 60, 260, potential=SFL + "\nexists = solar_system\n" + B("solar_system", "has_star_flag = dtp_marked"), allow=need_perm("planet"),
       effect=act("planet", B("solar_system", "dtp_unmark_sys = yes"), 36, False) + "\ndtp_mlist = yes", where="fleet", sprite="GFX_dtp_btn_on")


# ---------- полоса в окне станции (открывается кликом по значку станции прямо на галактической карте)
# 11.1.5: game.log 25.10 (DTP STARBASE PROBE): окну станции игра даёт ФЛОТ станции — его тоже принимаем
SSB = "OR = { is_scope_type = starbase is_scope_type = ship is_scope_type = fleet }\nexists = solar_system\n" + ANY
SBOWN = "\nexists = owner\n" + B("owner", "dtp_target_country = yes")
lab("sb_title", "§YDEBUG TOOLPACK§! · [This.GetName] §g— полосу можно тянуть§!", 0, 0, 520, potential=SSB, where="starbase")
SBTOG = B("solar_system", B("if", B("limit", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes"), B("else", "dtp_mark_sys = yes"))
button("sb_mark", "§R●§! ОТМЕТИТЬ систему   Alt+M", 0, 26, 260, shortcut="alt+m", potential=SSB + "\n" + B("solar_system", "NOT = { has_star_flag = dtp_marked }"), allow=need_perm("planet"),
       effect=act("planet", SBTOG, 36, False) + "\n" + DIAG + "\ndtp_mlist = yes", where="starbase", sprite="GFX_dtp_btn_warn",
       tt="Отметить систему этой станции. Окно станции открывается кликом по значку станции на галактической карте — в систему заходить не нужно.")
button("sb_unmark", "✕ Снять отметку   Alt+M", 0, 26, 260, shortcut="alt+m", potential=SSB + "\n" + B("solar_system", "has_star_flag = dtp_marked"), allow=need_perm("planet"),
       effect=act("planet", SBTOG, 36, False) + "\ndtp_mlist = yes", where="starbase", sprite="GFX_dtp_btn_on")
lab("sb_st_on", "§R● СИСТЕМА ОТМЕЧЕНА§!", 268, 28, 250, potential=SSB + "\n" + B("solar_system", "has_star_flag = dtp_marked"), where="starbase")
lab("sb_st_off", "§gсистема не отмечена§!", 268, 28, 250, potential=SSB + "\n" + B("solar_system", "NOT = { has_star_flag = dtp_marked }"), where="starbase")
# 11.1.6: звезда системы — через поиск планеты-звезды (без exists = star и вложенного from — в окне станции кнопка пропадала)
IS_TS = orchain(lambda k: B("event_target:dtp_tp_%d" % k, "is_star = yes", B("solar_system", "is_same_value = root.solar_system")))
STAR_X = B("solar_system", "any_system_planet = { is_star = yes }")
STAR_DO = lambda body: B("solar_system", B("random_system_planet", B("limit", "is_star = yes"), body))
button("sb_pick", "Выбрать звезду", 0, 60, 150, potential=SSB + "\n" + STAR_X, effect=STAR_DO("dtp_set_tp = yes") + "\ndtp_result = { CODE = 29 }", where="starbase", sprite="GFX_dtp_btn_go",
       tt="Звезда этой системы станет выбранной планетой Toolpack (вкладка «Планета»: класс звезды и т. п.).")
button("sb_tc", "Изменять эту державу", 156, 60, 170, potential=SSB + SBOWN, effect=B("owner", "dtp_set_tc = yes") + "\ndtp_result = { CODE = 29 }", where="starbase")
button("sb_rcp", "Передавать этой державе", 332, 60, 188, potential=SSB + SBOWN, effect=B("owner", "dtp_set_rcp = yes") + "\ndtp_result = { CODE = 29 }", where="starbase")

# ================================================================ СОБЫТИЯ (голосование + каталог)
def event(eid, title, desc, opts, immediate="", extra="", kind="country_event", pic="access"):
    tk = loc("dtp.%d.name" % eid, title); dk = loc("dtp.%d.desc" % eid, desc)
    body = ["id = dtp.%d" % eid, "title = %s" % tk, "desc = %s" % dk, "picture = GFX_evt_dtp_%s" % pic, "is_triggered_only = yes"]
    if extra: body.append(extra)
    if immediate: body.append(B("immediate", immediate))
    for j, (t, e) in enumerate(opts):
        body.append(B("option", "name = %s" % loc("dtp.%d.o%d" % (eid, j), t), e))
    EVENTS.append(B(kind, *body))
event(13, "Запрос статуса ХОСТа", "Игрок §Y[dtp_claimant.GetName]§! запрашивает статус §YХОСТа§! Debug Toolpack.\\n\\nХОСТ получит полный доступ к инструментам для всех государств, включая ваше. Голосуйте «За», только если это действительно хост партии.", [
    ("Против", B("if", B("limit", "has_global_flag = dtp_vote_open", "has_country_flag = dtp_vote_pending"), "dtp_close_vote = yes",
                 B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.17 }"))),
    ("За — это хост партии", B("if", B("limit", "has_global_flag = dtp_vote_open", "has_country_flag = dtp_vote_pending"), "remove_country_flag = dtp_vote_pending",
        B("event_target:dtp_claimant", "change_variable = { which = dtp_votes_yes value = 1 }",
          B("if", B("limit", "check_variable = { which = dtp_votes_yes value >= dtp_votes_need }"), "dtp_make_host = yes", "dtp_close_vote = yes",
            B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.18 }")))))])
event(14, "Голосование истекло", "Не все игроки ответили за 30 дней. Запрос отменён.", [("Понятно", "")],
      immediate=B("if", B("limit", "has_global_flag = dtp_vote_open", "NOT = { has_global_flag = dtp_host_set }"), "dtp_close_vote = yes"), extra="trigger = { has_global_flag = dtp_vote_open }")
event(15, "Передача статуса ХОСТа", "ХОСТ §Y[dtp_offer_from.GetName]§! предлагает передать вам статус §YХОСТа§! Debug Toolpack.", [
    ("Отказаться", ""), ("Принять", B("if", B("limit", "event_target:dtp_offer_from = { dtp_is_host = yes }", "is_ai = no"), "dtp_make_host = yes",
        B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.18 }")))])
event(19, "Роль Гейм-мастера", "Вы стали §YХОСТОМ§! партии. Debug Toolpack предлагает взять §YРОЛЬ ГЕЙМ-МАСТЕРА§! — ведущего, который управляет партией, а не соревнуется с игроками.\\n\\n§YЧТО ДАЁТ РОЛЬ§!\\n§G+§! вы видите всю галактику: все системы, флоты и державы (полный обзор, вся карта, контакт со всеми)\\n§G+§! разведка, шифровка и дешифровка 1000 — от вас ничего не скрыто, вас не разведать\\n§G+§! наука и все ресурсы ×1000, склады +1 000 000, стабильность +50\\n§G+§! закрытая этика «Гейм-мастер» — её нельзя выбрать при создании державы\\n§G+§! вам нельзя объявить войну и закрыть для вас границы; филиалы мегакорпораций и синдикатов на ваших планетах запрещены\\n§G+§! сами вы можете всё: войны, договоры, границы\\n\\n§RВАЖНО: ИГРАТЬ КАК ОБЫЧНАЯ ДЕРЖАВА ВЫ НЕ СМОЖЕТЕ§!\\n§R−§! ваша держава становится особым типом «Гейм-мастер», как угасшая империя: население не растёт\\n§R−§! в Галактическое сообщество вас не примут, и вы не участвуете в его создании\\n§R−§! часть обычных механик (политики, дипломатические позиции, специализации планет) может быть недоступна\\n§R−§! это роль ведущего: соревноваться с игроками за победу вы не будете\\n\\nРоль можно сложить в любой момент: Debug Toolpack → «Доступ» → «Сложить роль Гейм-мастера» — держава снова станет обычной.", [
    ("Принять роль Гейм-мастера", B("if", B("limit", "has_country_flag = dtp_host"), "dtp_gm_on = yes")), ("Не сейчас", "")])
event(17, "Статус ХОСТа не подтверждён", "Запрос отклонён одним из игроков.", [("Понятно", "")])
event(18, "Назначен ХОСТ", "Новый §YХОСТ§! Debug Toolpack: §Y[dtp_host.GetName]§!.", [("Понятно", "")])
CAT = list(_CR_EV)
def cev(eid, kind, title, desc, opts, pic="GFX_evt_dtp_events"):
    body = ["id = dtp.%d" % eid, "title = %s" % loc("dtp.%d.name" % eid, title), "desc = %s" % loc("dtp.%d.desc" % eid, desc), "picture = %s" % pic, "is_triggered_only = yes"]
    for j, (t, e) in enumerate(opts):
        body.append(B("option", "name = %s" % loc("dtp.%d.o%d" % (eid, j), t), e))
    CAT.append(B(kind, *body))
cev(1001, "country_event", "Проверка связи", "Тестовое событие Debug Toolpack от §Y[dtp_last_actor.GetName]§!.", [("Связь есть", "")])
cev(1002, "country_event", "Дар Хранителей", "Хранители предлагают вашей империи дар.", [("Энергия (+5000)", "add_resource = { energy = 5000 }"), ("Сплавы (+2000)", "add_resource = { alloys = 2000 }"), ("Единство (+1000)", "add_resource = { unity = 1000 }")])
cev(1003, "country_event", "Волнения в столице", "В столице вспыхнули волнения.", [("Подавить силой", "capital_scope = { add_modifier = { modifier = dtp_up_stab days = 360 multiplier = -20 } }"), ("Откупиться (−1000 энергии)", "add_resource = { energy = -1000 }")])
cev(1004, "planet_event", "Геологическое открытие", "На планете §Y[Root.GetName]§! найдены новые залежи.", [("Отлично", "add_random_non_blocker_deposit = yes")])
cev(1005, "fleet_event", "Ремонтная бригада", "К флоту §Y[Root.GetName]§! прибыла ремонтная бригада.", [("Приступить", "repair_percentage = 1\nrepair_armor_percentage = 1\nrepair_shield_percentage = 1")])
cev(1006, "country_event", "Научный прорыв", "Учёные совершили прорыв.", [("Превосходно", "add_resource = { physics_research = 2000 society_research = 2000 engineering_research = 2000 }")])
cev(1007, "country_event", "Мирное предложение", "§Y[dtp_last_actor.GetName]§! предлагает перемирие.", [("Отклонить", ""), ("Принять", "set_truce = { target = event_target:dtp_last_actor type = war }")])
TOHOST = lambda eid: B("if", B("limit", "exists = event_target:dtp_host"), B("event_target:dtp_host", "country_event = { id = dtp.%d }" % eid))
for _eid, _n, _t, _d in ANN:
    _opts = [("Понятно", "")] if _eid != 1116 else [("§GГотов!§!", TOHOST(1117)), ("§OНужно ещё время§!", TOHOST(1118))]
    cev(_eid, "country_event", "§Y«ВЕДУЩИЙ»§! " + _t, _d + "\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!", _opts, pic="GFX_evt_dtp_ann_%d" % _eid)
cev(1117, "country_event", "Игрок готов", "§Y[From.GetName]§! §Gготов продолжать§!.", [("Хорошо", "")], pic="GFX_evt_dtp_ann_1116")
cev(1118, "country_event", "Игроку нужно время", "§Y[From.GetName]§! §Oпросит ещё немного времени§!.", [("Хорошо", "")], pic="GFX_evt_dtp_ann_1114")
# контроль правил: on_war_beginning вызывается для каждой страны в войне (Root = страна, From = война)
WHUM = "OR = { AND = { is_ai = no from = { is_ai = no } } AND = { has_global_flag = dtp_war_ai OR = { is_ai = no from = { is_ai = no } } } }"
CAT.append(B("country_event", "id = dtp.1201", "hide_window = yes", "is_triggered_only = yes",
    # нарушение: нападает игрок, и (общий запрет или личный запрет нападающему) и среди защищающихся есть игрок, либо защищающийся под защитой
    B("trigger", "NOT = { has_global_flag = dtp_viol_cd }",
      B("from", "is_war_participant = { who = root side = attackers }"),
      # 10.8.3: нарушение — держава под запретом объявила войну кому угодно, или напали на защищённую
      B("OR", "AND = { OR = { is_ai = no has_global_flag = dtp_war_ai } has_global_flag = dtp_rule_nopvp }",
              "has_country_flag = dtp_rule_np",
              "AND = { OR = { is_ai = no has_global_flag = dtp_war_ai } from = { any_defender = { has_country_flag = dtp_rule_prot } } }")),
    B("immediate", B("if", B("limit", "exists = event_target:dtp_victim"), "clear_global_event_target = dtp_victim"),   # 11.6.1: жертва прошлого нарушения не должна остаться
      "set_timed_global_flag = { flag = dtp_viol_cd days = 3 }", "set_global_flag = dtp_viol_open", "save_global_event_target_as = dtp_violator",
      B("from", B("random_defender", B("limit", "is_ai = no"), "save_global_event_target_as = dtp_victim"),
                B("random_defender", B("limit", "has_country_flag = dtp_rule_prot"), "save_global_event_target_as = dtp_victim"),
                B("if", B("limit", "NOT = { exists = event_target:dtp_victim }"), B("random_defender", "save_global_event_target_as = dtp_victim"))),
      "change_variable = { which = dtp_viol value = 1 }", 'log = "DTP RULES: a player declared war on a player while wars are forbidden"',
      B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.1202 }"))))
cev(1202, "country_event", "§R«ВЕДУЩИЙ»§! Нарушение правил партии",
    "§Y[dtp_violator.GetName]§! объявил войну державе §Y[dtp_victim.GetName]§! вопреки запрету ведущего (общий запрет войн, личный запрет нападать или защита державы).\\n\\nВедущий решит, будут ли санкции.\\n\\n§gКонтроль правил Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1104")
cev(1203, "country_event", "§R«ВЕДУЩИЙ»§! Санкции ведущего",
    "За нарушение запрета войн для игроков ведущий наложил на вашу державу «Унижение» на 5 лет.\\n\\n§gКонтроль правил Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1105")
cev(1208, "country_event", "§R«ВЕДУЩИЙ»§! Нарушитель наказан",
    "Ведущий наказал §Y[dtp_violator.GetName]§! за нарушение запрета войн для игроков: «Унижение» на 5 лет (влияние −33%, дипломатический вес −25%, одобрение −10%).\\n\\n§gКонтроль правил Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1105")
cev(1209, "country_event", "§Y«ВЕДУЩИЙ»§! Нарушение прощено",
    "Ведущий простил §Y[dtp_violator.GetName]§! нарушение запрета войн для игроков — без санкций. Запрет войн продолжает действовать.\\n\\n§gКонтроль правил Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1115")
# старт новой партии: через день ХОСТом становится первая держава игроков (держава хоста, номер 0)
CAT.append(B("event", "id = dtp.1250", "hide_window = yes", "is_triggered_only = yes",
    B("immediate", B("random_country", B("limit", "is_ai = no"), "country_event = { id = dtp.1251 days = 1 }"))))
CAT.append(B("country_event", "id = dtp.1251", "hide_window = yes", "is_triggered_only = yes",
    B("trigger", "NOT = { has_global_flag = dtp_host_set }"), B("immediate", "dtp_auto_host = yes")))
# окно «Правила партии» для любого игрока: описание — одно из 6 сочетаний (общий запрет × таймер сессии),
# личные правила зрителя — отдельными вариантами ответа (показываются только те, что относятся к нему)
G_RULES = [("none", "NOT = { has_global_flag = dtp_rule_nopvp }", "§GВойны игроков разрешены.§! Общего запрета сейчас нет."),
           ("inf", "has_global_flag = dtp_rule_nopvp\nhas_global_flag = dtp_rule_forever", "§RВойны игроков запрещены бессрочно§! — пока ведущий не снимет запрет. Кнопка «Объявить войну» заблокирована."),
           ("t", "has_global_flag = dtp_rule_nopvp\nNOT = { has_global_flag = dtp_rule_forever }", "§RВойны игроков запрещены§! до §Y[dtp_rule_owner.dtp_rule_endy]§! года. Кнопка «Объявить войну» заблокирована, потом запрет снимется сам.")]
S_RULES = [("s0", "NOT = { has_global_flag = dtp_sess }", "Таймер сессии не запущен."),
           ("s1", "has_global_flag = dtp_sess", "Сессия закончится примерно в §Y[dtp_sess_owner.dtp_sess_y]§! году — за месяц до конца придёт напоминание.")]
R_OPTS = [("np", "has_country_flag = dtp_rule_np", "Понятно. Вам лично запрещено объявлять войну до [Root.dtp_np_endy] г."),
          ("prot", "has_country_flag = dtp_rule_prot", "Понятно. Ваша держава под защитой ведущего до [Root.dtp_prot_endy] г."),
          ("ok", "NOT = { has_country_flag = dtp_rule_np }\nNOT = { has_country_flag = dtp_rule_prot }", "Понятно. Личных запретов и защиты у вашей державы нет.")]
R_BLK = []
for gk, gt, gtx in G_RULES:
    for sk, st, stx in S_RULES:
        key = loc("dtp.1240.desc_%s_%s" % (gk, sk), "§YПРАВИЛА ПАРТИИ§!\\n\\n" + gtx + "\\n\\n" + stx +
                  "\\n\\nНарушения видят все игроки, решение о санкциях принимает ведущий.\\n\\n§gDebug Toolpack · ниже — ваши личные правила, если есть.§!")
        R_BLK.append(B("desc", B("trigger", gt, st), "text = %s" % key))
CAT.append(B("country_event", "id = dtp.1240", "title = %s" % loc("dtp.1240.name", "§Y«ВЕДУЩИЙ»§! Правила партии"), *R_BLK,
    "picture = GFX_evt_dtp_ann_1105", "is_triggered_only = yes",
    *[B("option", "name = %s" % loc("dtp.1240.o_%s" % k_, t_), B("trigger", tr_)) for k_, tr_, t_ in R_OPTS]))
cev(1260, "country_event", "§Y«ВЕДУЩИЙ»§! Заседание закрыто",
    "Заседание Галактического сообщества закрыто. Принятые решения вступают в силу; следующие голосования — по расписанию сообщества.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1109")
cev(1262, "country_event", "§Y«ВЕДУЩИЙ»§! Заседание открыто",
    "Ведущий открыл заседание сената Галактического сообщества. Делегаты держав, ваше слово: предлагайте резолюции и голосуйте.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1111")
cev(1263, "country_event", "§Y«ВЕДУЩИЙ»§! Резолюция отклонена",
    "Ведущий снял с голосования резолюцию Галактического сообщества — она §Rне принята§!.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1105")
cev(1264, "country_event", "§Y«ВЕДУЩИЙ»§! Новый Галактический император",
    "Ведущий провозгласил §Y[dtp_emp_new.GetName]§! Галактическим императором.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Да здравствует Император", "")], pic="GFX_evt_dtp_ann_1112")
cev(1261, "country_event", "§Y«ВЕДУЩИЙ»§! Резолюция принята",
    "Ведущий завершил голосование: резолюция, за которую голосовало Галактическое сообщество, §Gпринята§! и вступает в силу.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1109")
cev(1205, "country_event", "§Y«ВЕДУЩИЙ»§! Войны игроков запрещены",
    "Ведущий запретил войны игроков до §Y[dtp_rule_owner.dtp_rule_endy]§! года (лет: §Y[dtp_rule_owner.dtp_rule_len]§!).\\n\\n§RПравило работает:§! кнопка «Объявить войну» заблокирована; если война всё же начнётся, все получат оповещение, а ведущий может наказать нарушителя. По истечении срока запрет снимется сам.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1104")
cev(1206, "country_event", "§Y«ВЕДУЩИЙ»§! Срок запрета войн истёк",
    "Срок запрета войн для игроков закончился. С этого момента игроки снова могут объявлять войны.\\n\\n§gКонтроль правил Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1103")
# раз в месяц: запрет с таймером истёк → сообщить всем (on_monthly_pulse — без области)
# 10.8.5: корабль-метка (Scope = флот, From = система). Отметка — через день после остановки, один раз за остановку.
# 10.8.6: on_entering_system_fleet в игре не сработал (game.log 22.10) — вместо него ежедневная проверка корабля.
# Корабль летит (есть приказ движения/прыжка) → флаг dtp_mk_moving; приказа больше нет, а флаг есть → остановился: отметить/снять.
MOVING = "OR = { has_fleet_order = move_to_system_point_order has_fleet_order = jumpdrive_order has_fleet_order = jumpdrive_windup }"
# 10.8.7: отметка СРАЗУ при входе в систему (on_entering_system_fleet, From = система) — «предварительная».
# Пролетел дальше, не остановившись → в следующей системе предварительная отметка прежней откатывается.
# Остановился (ежедневная проверка: нет приказа движения) → отметка подтверждается. Если вход в систему игра не сообщила —
# запасной путь как в 10.8.6: отметить по остановке.
CAT.append(B("fleet_event", "id = dtp.1280", "hide_window = yes", "is_triggered_only = yes",
    B("trigger", "has_fleet_flag = dtp_marker"),
    B("immediate", "set_fleet_flag = dtp_mk_entered",
      B("if", B("limit", "has_fleet_flag = dtp_mk_tp"), "remove_fleet_flag = dtp_mk_tp", 'log = "DTP MARKER: teleport - no mark"'),
      # 10.9.7: корабль отмечает ВЕСЬ путь — без отката промежуточных систем (по просьбе: лишнее снимается «Снять все отметки»)
      B("else",
        # 10.9.1: режим корабля — ОТМЕЧАЕТ (только ставит) или СНИМАЕТ (только убирает), без переключения туда-обратно
        B("from", B("if", B("limit", "prev = { owner = { has_country_flag = dtp_mk_unmode } }", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes", 'log = "DTP MARKER: entered [This.GetName] - unmarked"'),
          B("else_if", B("limit", "NOT = { prev = { owner = { has_country_flag = dtp_mk_unmode } } }", "NOT = { has_star_flag = dtp_marked }"), "dtp_mark_sys = yes", 'log = "DTP MARKER: entered [This.GetName] - marked"')),
        B("owner", "country_event = { id = dtp.1282 }")))))
CAT.append(B("fleet_event", "id = dtp.1281", "hide_window = yes", "is_triggered_only = yes",
    B("trigger", "has_fleet_flag = dtp_marker"),
    B("immediate", "set_timed_fleet_flag = { flag = dtp_mk_alive days = 5 }", "fleet_event = { id = dtp.1281 days = 1 }",
      B("if", B("limit", MOVING), "set_fleet_flag = dtp_mk_moving"),
      # 12.1.3: ветка «предварительной отметки» (dtp_mk_tent_sys) убрана — с 10.9.7 цель не сохраняется, ветка не срабатывала
      B("else_if", B("limit", "has_fleet_flag = dtp_mk_moving", "NOT = { has_fleet_flag = dtp_mk_entered }", "exists = solar_system", "exists = owner",
                     "NOT = { AND = { exists = event_target:dtp_mk_last_sys solar_system = { is_same_value = event_target:dtp_mk_last_sys } } }"),
        "remove_fleet_flag = dtp_mk_moving", B("solar_system", "save_global_event_target_as = dtp_mk_last_sys"),
        B("solar_system", B("if", B("limit", "prev = { owner = { has_country_flag = dtp_mk_unmode } }", "has_star_flag = dtp_marked"), "dtp_unmark_sys = yes", 'log = "DTP MARKER: (fallback) unmarked [This.GetName]"'),
          B("else_if", B("limit", "NOT = { prev = { owner = { has_country_flag = dtp_mk_unmode } } }", "NOT = { has_star_flag = dtp_marked }"), "dtp_mark_sys = yes", 'log = "DTP MARKER: (fallback) marked [This.GetName]"')),
        B("owner", "country_event = { id = dtp.1282 }")),
      B("else", "remove_fleet_flag = dtp_mk_moving", "remove_fleet_flag = dtp_mk_entered"))))
CAT.append(B("country_event", "id = dtp.1282", "hide_window = yes", "is_triggered_only = yes", B("immediate", "dtp_mlist_root = yes")))
# правило игры «можно ли поставить претензию»: для ведущего в режиме отметки — можно всегда и везде (в т. ч. на ничьи системы);
# для всех остальных — правило игры без изменений (копируется из файлов игры при сборке).
# 11.7: сборщик патчей подставляет файл другого мода с тем же именем (DTP_VC_OVR) — правка встраивается в его версию
VC_OVR = os.environ.get("DTP_VC_OVR", "")
def vc_file(*parts):
    _p = os.path.join(VC_OVR, *parts) if VC_OVR else ""
    return _p if _p and os.path.exists(_p) else os.path.join(VC, *parts)
_rules = open(vc_file("game_rules", "00_rules.txt"), encoding="utf-8-sig").read()
_m = re.search(r"(?m)^can_add_claim = \{", _rules); _i = _m.end(); _d = 1
while _d:
    _d += {"{": 1, "}": -1}.get(_rules[_i], 0); _i += 1
CLAIM_RULE = "can_add_claim = {\n\tOR = {\n\t\troot = { has_country_flag = dtp_claimmark }\n\t\tAND = {" + _rules[_m.end():_i - 1] + "\t\t}\n\t}\n}"
# 10.7.5: у правил игры при совпадении имени файл zz_ НЕ побеждает (в error.log нет «already exists», а претензии не заработали) —
# поэтому мод заменяет весь файл правил игры 00_rules.txt: копия игры, где изменено только правило can_add_claim.
RULES_FILE = _rules      # 10.8.5: отметка претензией убрана — can_add_claim как в игре
# 11.0: тип Гейм-мастера в правилах игры считается обычной державой — кроме сообщества/совета/империи (там он не участвует)
def _gm_regular(text, skip):
    out, pos = [], 0
    for _m in re.finditer(r"(?m)^(\w+) = \{", text):
        if _m.start() < pos: continue
        _i, _d = _m.end(), 1
        while _d: _d += {"{": 1, "}": -1}.get(text[_i], 0); _i += 1
        blk = text[_m.start():_i]
        if _m.group(1) not in skip:
            blk = blk.replace("is_country_type = default", "OR = { is_country_type = default is_country_type = dtp_gamemaster }")
        out.append(text[pos:_m.start()] + blk); pos = _i
    return "".join(out) + text[pos:]
RULES_FILE = _gm_regular(RULES_FILE, {"can_be_part_of_galactic_community", "can_be_part_of_galactic_council", "can_be_part_of_galactic_empire"})
assert RULES_FILE.count("can_see_galactic_community = {\n\tOR = {\n") == 1   # 11.0.6: Гейм-мастер видит окно сообщества (не член — голосовать не может)
RULES_FILE = RULES_FILE.replace("can_see_galactic_community = {\n\tOR = {\n", "can_see_galactic_community = {\n\tOR = {\n\t\thas_country_flag = dtp_gm_role\t# Debug Toolpack: the Game Master sees the Community\n", 1)
assert RULES_FILE.count("can_support_branch_offices = {\n") == 1
RULES_FILE = RULES_FILE.replace("can_support_branch_offices = {\n", "can_support_branch_offices = {\n\tcustom_tooltip = { fail_text = dtp_gm_nobranch NOT = { has_country_flag = dtp_gm_role } }\t# Debug Toolpack\n", 1)
assert RULES_FILE.count("has_full_sensor_range = {\n\tOR = {\n") == 1
RULES_FILE = RULES_FILE.replace("has_full_sensor_range = {\n\tOR = {\n", "has_full_sensor_range = {\n\tOR = {\n\t\thas_country_flag = dtp_gm_role\t# Debug Toolpack: Game Master sees everything\n", 1)
# 10.8.2: жёсткий запрет войн — и в правиле игры can_declare_war (root = нападающий, this = цель): кнопка серая везде, ИИ тоже не обходит
_RH = "OR = { AND = { root = { is_ai = no } is_ai = no } AND = { has_global_flag = dtp_war_ai OR = { root = { is_ai = no } is_ai = no } } }"
_SOFT = "NOT = { has_global_flag = dtp_war_soft }"
assert RULES_FILE.count("can_declare_war = {\n") == 1
RULES_FILE = RULES_FILE.replace("can_declare_war = {\n", "can_declare_war = {\n\t# --- Debug Toolpack: game master war ban, hard mode ---\n\tif = {\n\t\tlimit = { exists = root }\n" + "\n".join([
    # 11.0.3: Гейм-мастеру войну объявлять НЕЛЬЗЯ (this = цель); сам Гейм-мастер может всё
    "\t\tcustom_tooltip = { fail_text = dtp_gm_nowar NOT = { has_country_flag = dtp_gm_role } }",
    "\t\tcustom_tooltip = { fail_text = dtp_war_banned NOT = { AND = { root = { OR = { is_ai = no has_global_flag = dtp_war_ai } } has_global_flag = dtp_rule_nopvp %s } } }" % _SOFT,
    "\t\tcustom_tooltip = { fail_text = dtp_war_np NOT = { AND = { root = { has_country_flag = dtp_rule_np } %s } } }" % _SOFT,
    "\t\tcustom_tooltip = { fail_text = dtp_war_prot NOT = { AND = { OR = { root = { is_ai = no } has_global_flag = dtp_war_ai } has_country_flag = dtp_rule_prot %s } } }" % _SOFT]) + "\n\t}\n", 1)
CAT.append(B("event", "id = dtp.1207", "hide_window = yes", "is_triggered_only = yes",
    B("immediate", "dtp_war_sync = yes",
      B("every_country", B("limit", "has_country_flag = dtp_gm_role"),
        B("every_country", B("limit", "has_closed_borders = prev"), "set_closed_borders = { who = prev status = no }")),
      B("every_country", B("limit", "has_country_flag = dtp_claimmark"), "remove_country_flag = dtp_claimmark", "remove_modifier = dtp_claimfree"),
      B("every_country", B("limit", "is_ai = no"), B("every_owned_fleet", B("limit", "has_fleet_flag = dtp_beacon"), "delete_fleet = this")),
      B("every_country", B("limit", "is_ai = no"), B("every_owned_fleet", B("limit", "has_fleet_flag = dtp_marker", "NOT = { has_fleet_flag = dtp_mk_alive }"),
        "fleet_event = { id = dtp.1281 }", B("every_owned_ship", "add_modifier = { modifier = dtp_marker_ship days = -1 }"))),
      B("every_country", B("limit", "has_country_flag = dtp_open", "NOT = { dtp_has_any_perm = yes }", "NOT = { has_country_flag = dtp_host_seat }", "NOT = { count_country = { limit = { is_ai = no } count = 1 } }"),
        "remove_country_flag = dtp_open"),
      B("every_country", B("limit", "has_country_flag = dtp_ed_open", "NOT = { dtp_has_any_perm = yes }"), "remove_country_flag = dtp_ed_open"),
      B("if", B("limit", "NOT = { has_global_flag = dtp_host_set }", "NOT = { any_country = { has_country_flag = dtp_host_seat } }"), "dtp_auto_host = yes"),
      B("if", B("limit", "has_global_flag = dtp_rule_was", "NOT = { has_global_flag = dtp_rule_nopvp }"),
        "remove_global_flag = dtp_rule_was", 'log = "DTP RULES: war ban expired"', B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.1206 }")),
      B("if", B("limit", "has_global_flag = dtp_sess_warn_was", "NOT = { has_global_flag = dtp_sess_warn }"), "remove_global_flag = dtp_sess_warn_was",
        'log = "DTP SESSION: one month left"', B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.1217 }")),
      B("if", B("limit", "has_global_flag = dtp_sess_was", "NOT = { has_global_flag = dtp_sess }"), "remove_global_flag = dtp_sess_was",
        'log = "DTP SESSION: time is up"', B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.1218 }")),
      *[B("every_country", B("limit", "has_country_flag = dtp_rule_%s_was" % fl, "NOT = { has_country_flag = dtp_rule_%s }" % fl),
          "remove_country_flag = dtp_rule_%s_was" % fl, "save_global_event_target_as = dtp_rule_subj", 'log = "DTP RULES: personal rule %s expired"' % fl,
          B("every_country", B("limit", "is_ai = no"), "country_event = { id = dtp.%d }" % ev)) for fl, ev in (("np", 1213), ("prot", 1214))])))
cev(1216, "country_event", "§Y«ВЕДУЩИЙ»§! Таймер сессии",
    "Ведущий поставил таймер: сегодняшняя сессия закончится примерно в §Y[dtp_sess_owner.dtp_sess_y]§! году (через §Y[dtp_sess_owner.dtp_sess_m]§! мес. игрового времени). За месяц до конца придёт напоминание.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1106")
cev(1217, "country_event", "§Y«ВЕДУЩИЙ»§! Сессия скоро закончится",
    "До конца сессии остался §Yодин месяц§! игрового времени. Завершайте дела, не начинайте крупных операций.\\n\\n§gТаймер сессии Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1106")
cev(1218, "country_event", "§Y«ВЕДУЩИЙ»§! Сессия окончена",
    "Время сессии вышло. §YСтавим паузу и сохраняемся§! — ХОСТ сохранит игру, продолжим в следующий раз.\\n\\n§gТаймер сессии Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1107")
cev(1211, "country_event", "§Y«ВЕДУЩИЙ»§! Личный запрет на войну",
    "Ведущий запретил державе §Y[dtp_rule_subj.GetName]§! объявлять войну до §Y[dtp_rule_subj.dtp_np_endy]§! года.\\n\\n§RПравило работает:§! её кнопка «Объявить войну» заблокирована; если война всё же начнётся, все получат оповещение, а ведущий может наказать нарушителя.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1104")
cev(1212, "country_event", "§Y«ВЕДУЩИЙ»§! Держава под защитой",
    "Ведущий взял державу §Y[dtp_rule_subj.GetName]§! под защиту до §Y[dtp_rule_subj.dtp_prot_endy]§! года: игрокам нельзя объявлять ей войну.\\n\\n§RПравило работает:§! кнопка «Объявить войну» против неё у игроков заблокирована; если война всё же начнётся, все получат оповещение, а ведущий может наказать нарушителя.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1104")
cev(1213, "country_event", "§Y«ВЕДУЩИЙ»§! Личный запрет истёк",
    "Срок личного запрета на войну для державы §Y[dtp_rule_subj.GetName]§! закончился.\\n\\n§gКонтроль правил Debug Toolpack.§!", [("Понятно", "")], pic="GFX_evt_dtp_ann_1103")
cev(1214, "country_event", "§Y«ВЕДУЩИЙ»§! Защита истекла",
    "Срок защиты державы §Y[dtp_rule_subj.GetName]§! закончился — на неё снова можно нападать.\\n\\n§gКонтроль правил Debug Toolpack.§!", [("Понятно", "")], pic="GFX_evt_dtp_ann_1103")
cev(1215, "country_event", "§Y«ВЕДУЩИЙ»§! Личные правила сняты",
    "Ведущий снял с державы §Y[dtp_rule_subj.GetName]§! личный запрет на войну и защиту.\\n\\n§gКонтроль правил Debug Toolpack.§!", [("Понятно", "")], pic="GFX_evt_dtp_ann_1103")
cev(1009, "country_event", "§Y«ВЕДУЩИЙ»§! Белый мир",
    "Ведущий завершил войну между §Y[dtp_wp_a.GetName]§! и §Y[dtp_wp_b.GetName]§! белым миром: никто ничего не получает, стороны заключают перемирие.\\n\\n§gОбъявление ведущего партии через Debug Toolpack.§!",
    [("Понятно", "")], pic="GFX_evt_dtp_ann_1115")
cev(1008, "country_event", "Объявление администратора", "Администратор §Y[dtp_last_actor.GetName]§! вносит изменения через Debug Toolpack.", [("Понятно", "")])


# 11.1: заголовки верхних групп там, где их не было (для рамок групп)
lab("fl_h0", "§YВЫБРАННЫЙ ФЛОТ§!  §gремонт, перенос, передача, удаление§!", CX0, CY, CWF, potential=T(6))
lab("dp_h0", "§YДИПЛОМАТИЯ A ↔ B§!  §gдержава A и получатель B — в карточке сверху§!", CX0, CY, CWF, potential=T(7))
# ======================================================================= КАРТОЧКИ (автоматически по рядам каждого раздела)
_HEAD_SHIFTED = set()
def build_cards():
    """8.0: без рамок вокруг групп — только оранжевая метка и тонкая линия под заголовком группы.
    9.2: метка видна только на той странице раздела, где стоит заголовок (Мастер игры, Модификаторы)."""
    out = []
    PG = re.compile(r"NOT = \{ check_variable = \{ which = dtp_(?:gm|mod)page value >?= \d \} \}|check_variable = \{ which = dtp_(?:gm|mod)page value = \d \}")
    for t, name, p in TABS:
        tag = "which = dtp_tab value = %d }" % t
        cw = CWN if t in NUMTABS else CWF
        heads = {}
        for g_ in GUI:
            m_ = META[GUI.index(g_)]
            if g_["where"] == "main" and g_["label"] and g_["w"] >= cw - 4 and CY <= g_["y"] < BAR_Y - 40 and "noperm" not in g_["key"] \
                    and m_["pot"].find(tag) >= 0 and m_["text"].startswith("§Y"):
                pm = PG.search(m_["pot"]); heads[((g_["y"] - CY) // ROW, pm.group(0) if pm else "")] = 1
                if g_["key"] not in _HEAD_SHIFTED and g_["x"] <= CX0 + 2:     # 12.1.6: текст заголовка — правее оранжевой метки (метка закрывала первую букву)
                    _HEAD_SHIFTED.add(g_["key"]); g_["x"] += 10; g_["w"] -= 10; m_["x"] = g_["x"]; m_["w"] = g_["w"]
        hs = sorted(heads)
        for hr, cond in hs:
            suf = "" if not cond else "_p" + re.sub(r"\D", "", cond.split("value")[1]) + ("n" if cond.startswith("NOT") else "")
            pot = OPEN + "\n" + T(t) + ("\n" + B("from", cond) if cond else "")
            # 11.1: рамка группы — от заголовка до последней кнопки перед следующим заголовком той же страницы
            nxt = [h for h, c in hs if c == cond and h > hr]
            y0 = CY + hr * ROW; y1 = CY + nxt[0] * ROW if nxt else BAR_Y - 6
            bot = 0
            for g_, m_ in zip(GUI, META):
                if g_["where"] != "main" or g_["key"].startswith("dtp_b_tt") or m_["pot"].find(tag) < 0: continue
                if "noperm" in g_["key"] or re.search(r"_ok(_x)?$", g_["key"]) or g_["y"] >= BAR_Y - 40: continue
                if not (CX0 - 2 <= g_["x"] < CX0 + cw) or not (y0 + 20 <= g_["y"] < y1): continue
                pm_ = PG.search(m_["pot"]); gc = pm_.group(0) if pm_ else ""
                if gc != cond: continue
                bot = max(bot, g_["y"] + g_["h"])
            if bot:
                out.append(dict(key="dtp_b_hfr_%d_%d%s" % (t, hr, suf), x=CX0 - 6, y=y0 - 2, w=cw + 12, h=bot - y0 + 6, sprite="GFX_dtp_group", tt=None,
                                label=True, font="cg_16b", where="main", shortcut=None, text="", pot=pot))
                BTN.append(B(out[-1]["key"], B("potential", pot), B("allow", "always = yes"), B("effect", "")))
                L[out[-1]["key"]] = ""
            for kind, x, y, w, h, spr in [("acc", CX0, CY + hr * ROW + 6, 3, 18, "GFX_dtp_accent"), ("line", CX0, CY + hr * ROW + 28, cw, 2, "GFX_dtp_divider")]:
                out.append(dict(key="dtp_b_h%s_%d_%d%s" % (kind, t, hr, suf), x=x, y=y, w=w, h=h, sprite=spr, tt=None, label=True, font="cg_16b", where="main", shortcut=None, text="", pot=pot))
                BTN.append(B(out[-1]["key"], B("potential", pot), B("allow", "always = yes"), B("effect", "")))
                L[out[-1]["key"]] = ""
    return out
_cards = build_cards()
GUI[CARD_SLOT:CARD_SLOT] = _cards
META[CARD_SLOT:CARD_SLOT] = [dict(c, text="") for c in _cards]
for _c in _cards: _c.pop("pot", None); _c.pop("text", None)

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_extract import norm as _nrm0
_ENM0 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "en_map.json"), encoding="utf-8"))
# ======================================================================= 11.1.3: ПОНЯТНЫЕ ПОДСКАЗКИ
# Подсказки, по которым было неясно, что именно даёт кнопка. (ключ кнопки без dtp_b_) → (русский, английский)
_UNIT_N = {"c": ("державе A", "empire A"), "p": ("выбранной планете", "the selected planet"), "f": ("выбранному флоту", "the selected fleet")}
TT_FIX = {
    "res_add": ("Добавить державе A выбранный ресурс — столько, сколько в панели «Число».", "Give empire A the selected resource — as much as the «Number» panel shows."),
    "res_sub": ("Забрать у державы A выбранный ресурс — столько, сколько в панели «Число» (не больше, чем есть на складе).", "Take the selected resource from empire A — as much as the «Number» panel shows (not more than it has)."),
    "res_set": ("Сделать запас выбранного ресурса у державы A ровно равным «Числу» (в пределах лимита склада).", "Set empire A's stock of the selected resource to exactly the «Number» (within the storage limit)."),
    "ri_m": ("Штраф: держава A каждый месяц теряет выбранный ресурс в количестве «Числа», пока не кончится срок.", "Penalty: empire A loses the selected resource every month, as much as the «Number», until the term ends."),
    "res_all": ("Каждый живой игрок получает выбранный ресурс — столько, сколько в панели «Число».", "Every human player gets the selected resource — as much as the «Number» panel shows."),
    "pf_pop": ("Добавить на выбранную колонию 100 жителей основного вида её владельца (одна «пачка» населения, как в игре).", "Add 100 pops of the owner's main species to the selected colony (one pop batch, as in the game)."),
    "sh_m10": ("Количество кораблей −10.", "Ship count −10."), "sh_m1": ("Количество кораблей −1.", "Ship count −1."),
    "sh_p1": ("Количество кораблей +1.", "Ship count +1."), "sh_p10": ("Количество кораблей +10.", "Ship count +10."),
    "gm_m_afleet": ("Создать у выбранной планеты военный флот державы A из её проектов кораблей (половина обычного размера).", "Create a military fleet of empire A at the selected planet from its ship designs (half the usual size)."),
    "go_pack_all": ("Каждый живой игрок получает: 5000 энергии, 5000 минералов, 2000 сплавов, 300 влияния, 1000 единства.", "Every human player gets: 5000 energy, 5000 minerals, 2000 alloys, 300 influence, 1000 unity."),
    "go_fix_marks": ("Снять отметки со всех систем — красные метки над ними на карте тоже пропадут.", "Unmark all systems — their red map labels disappear too."),
    "mb_mclear": ("Снять отметки со всех систем — красные метки над ними на карте тоже пропадут.", "Unmark all systems — their red map labels disappear too."),
    "ps_mark": ("Отметить эту систему (Alt+M, пока открыто окно планеты или звезды). Над системой на галактической карте появится красная метка «● ОТМЕЧЕНО» (если метки включены). Все отметки — во вкладке «Системы».",
                "Mark this system (Alt+M while the planet or star window is open). A red «* MARKED» label appears over the system on the galaxy map (if labels are on). All marks — in the «Systems» tab."),
    "ps_unmark": ("Снять отметку с этой системы (Alt+M) — красная метка над ней пропадёт.", "Unmark this system (Alt+M) — its red label disappears."),
    "sb_unmark": ("Снять отметку с этой системы (Alt+M) — красная метка над ней пропадёт.", "Unmark this system (Alt+M) — its red label disappears."),
    "fs_unmark": ("Снять отметку с системы, где стоит этот флот, — красная метка над ней пропадёт.", "Unmark the system this fleet is in — its red label disappears."),
    "fs_mark": ("Отметить систему, в которой стоит этот флот.", "Mark the system this fleet is in."),
    "fs_rep": ("Полностью отремонтировать этот флот.", "Fully repair this fleet."),
    "ps_tc": ("Сделать владельца этой планеты державой A (над ней работают инструменты).", "Make this planet's owner empire A (the tools act on it)."),
    "ps_rcp": ("Сделать владельца этой планеты получателем B (ему передаются планеты, флоты, системы).", "Make this planet's owner recipient B (planets, fleets, systems go to it)."),
    "fs_tc": ("Сделать владельца этого флота державой A (над ней работают инструменты).", "Make this fleet's owner empire A (the tools act on it)."),
    "sb_tc": ("Сделать владельца этой станции державой A (над ней работают инструменты).", "Make this starbase's owner empire A (the tools act on it)."),
    "sb_rcp": ("Сделать владельца этой станции получателем B (ему передаются планеты, флоты, системы).", "Make this starbase's owner recipient B (planets, fleets, systems go to it)."),
    "st2_inc_e": ("Держава A сразу получает энергию, равную её доходу энергии за 12 месяцев.", "Empire A instantly gets energy equal to 12 months of its energy income."),
    "st2_inc_a": ("Держава A сразу получает сплавы, равные её доходу сплавов за 12 месяцев.", "Empire A instantly gets alloys equal to 12 months of its alloy income."),
    "gm_pg5": ("Страница «Сенат»: Галактическое сообщество — кто Хранитель и Император, досрочное голосование, окно всех резолюций, Совет, Силы обороны.", "«Senate» page: Galactic Community — who is Custodian and Emperor, early vote decisions, the all-resolutions window, Council, Defense Force."),
}
TT_FIX.update({
    'ps_tc': ('Все кнопки панели DTP (ресурсы, этики, технологии, флот…) будут действовать на владельца этой планеты. Он станет «державой A» в карточке сверху.', "All DTP panel buttons (resources, ethics, tech, fleet…) will act on this planet's owner. It becomes «empire A» in the card at the top."),
    'fs_tc': ('Все кнопки панели DTP (ресурсы, этики, технологии, флот…) будут действовать на владельца этого флота. Он станет «державой A» в карточке сверху.', "All DTP panel buttons (resources, ethics, tech, fleet…) will act on this fleet's owner. It becomes «empire A» in the card at the top."),
    'sb_tc': ('Все кнопки панели DTP (ресурсы, этики, технологии, флот…) будут действовать на владельца этой станции. Он станет «державой A» в карточке сверху.', "All DTP panel buttons (resources, ethics, tech, fleet…) will act on this starbase's owner. It becomes «empire A» in the card at the top."),
    'ps_rcp': ('Кнопки «Передать → B» (планету, флот, системы) будут отдавать всё владельцу этой планеты. Он станет «получателем B». Сама кнопка ничего не передаёт.', "«Transfer → B» buttons (planet, fleet, systems) will give everything to this planet's owner. It becomes «recipient B». This button transfers nothing by itself."),
    'sb_rcp': ('Кнопки «Передать → B» (планету, флот, системы) будут отдавать всё владельцу этой станции. Он станет «получателем B». Сама кнопка ничего не передаёт.', "«Transfer → B» buttons (planet, fleet, systems) will give everything to this starbase's owner. It becomes «recipient B». This button transfers nothing by itself."),
})
for _i, (_fr, _n) in enumerate([("0.1", "10%"), ("0.25", "25%"), ("0.5", "50%")]):
    TT_FIX["fl_new%d" % _i] = ("Создать державе A новый военный флот из её текущих проектов кораблей — размером %s её флотского лимита." % _n,
                               "Create a new military fleet for empire A from its current ship designs — %s of its naval capacity." % _n)
for _k, (_y, _ru, _enx) in {"uy_y0": (0, "навсегда", "forever"), "uy_y1": (1, "1 год", "1 year"), "uy_y5": (5, "5 лет", "5 years"), "uy_y10": (10, "10 лет", "10 years")}.items():
    TT_FIX[_k] = ("Срок: %s — для своих модификаторов (вкладка «Модификаторы») и дохода в месяц (вкладка «Ресурсы»)." % _ru,
                  "Term: %s — for own modifiers («Modifiers» tab) and monthly income («Resources» tab)." % _enx)
for _c, _lst in UMODS.items():
    for _k, _n, _mk, _unit, _u in _lst:
        _ne = _ENM0.get(_nrm0(_n), _n)
        if _u == "%":
            TT_FIX["um_%s_%s" % (_c, _k)] = ("Свой бонус %s: «%s» +%g%% за каждую единицу «Числа» (число 20 → +%g%%, отрицательное — штраф). Срок — «Срок» в панели справа." % (_UNIT_N[_c][0], _n, _unit * 100, 20 * _unit * 100),
                                             "Own bonus for %s: «%s» +%g%% per unit of the «Number» (20 → +%g%%, negative = penalty). Duration — the «Term» panel." % (_UNIT_N[_c][1], _ne, _unit * 100, 20 * _unit * 100))
        else:
            TT_FIX["um_%s_%s" % (_c, _k)] = ("Свой бонус %s: «%s» +%g за каждую единицу «Числа» (число 5 → +%g, отрицательное — штраф). Срок — «Срок» в панели справа." % (_UNIT_N[_c][0], _n, _unit, 5 * _unit),
                                             "Own bonus for %s: «%s» +%g per unit of the «Number» (5 → +%g, negative = penalty). Duration — the «Term» panel." % (_UNIT_N[_c][1], _ne, _unit, 5 * _unit))
for _k, _n in PC_NORMAL + PC_SPECIAL:
    _ne = _ENM0.get(_nrm0(_n), _n); _sp = (_k, _n) in PC_SPECIAL
    TT_FIX["pc_" + _k] = ("Сменить тип выбранной планеты на «%s»%s." % (_n, " (особый тип — нужен принудительный режим)" if _sp else ""),
                          "Change the selected planet's type to «%s»%s." % (_ne, " (special type — needs force mode)" if _sp else ""))
for _k, _n in ETHICS:
    _ne = re.sub(r"^(→|->) ", "", _ENM0.get(_nrm0("→ " + _n), _ENM0.get(_nrm0("+ " + _n), "+ " + _n)).lstrip("+ "))
    TT_FIX["eth_s_" + _k] = ("Сдвинуть этику державы A на один шаг к «%s» — обычным способом игры, без принудительного режима." % _n,
                             "Shift empire A's ethics one step towards «%s» — the normal game way, without force mode." % _ne)
for _g in GUI:
    _nm = _g["key"][6:]
    if _nm in TT_FIX:
        _ru, _enx = TT_FIX[_nm]
        _note = "\\n\\n$%s$" % HUMANS_NOTE[_nm] if _nm in HUMANS_NOTE else ""
        _g["tt"] = loc(_g["key"] + "_tt", _ru + _note)
        _ENM0[_nrm0(_ru)] = _enx
TT_EN_EXTRA = {_nrm0(r): e for r, e in TT_FIX.values()}

# ======================================================================= 11.1: ЗНАЧКИ НА КНОПКАХ
# Значок рисуется в текстуре кнопки слева (art3.py: GFX_dtp_ib_<стиль>_<значок>), лишних элементов окна нет.
# Значок ставится, только если текст кнопки не наезжает на него (оценка ширины текста).
RESK = ["energy", "minerals", "food", "alloys", "goods", "influence", "unity", "physics", "society", "engineering",
        "gases", "crystals", "motes", "dark_matter", "living_metal", "zro", "nanites", "artifacts", "threads"]
SHK = {"corvette": "ship1", "destroyer": "ship2", "cruiser": "ship3", "battleship": "ship4", "titan": "ship5", "juggernaut": "ship6",
       "colossus": "ship7", "science": "ship8", "constructor": "ship9"}
ETHK = {"militarist": "swords", "pacifist": "dove", "xenophobe": "shield", "xenophile": "heart", "authoritarian": "crown",
        "egalitarian": "people", "spiritualist": "star", "materialist": "chip"}
ICON_RULES = [
    (r"r(\d+)(_on)?$", lambda m: RESK[int(m.group(1)) - 1]),
    (r"(hm_)?rr_(add|sub|set)_\d+$", "repeat"), (r"ru_(add|sub)_\d+$", "undo"),
    (r"hm_r_(\w+)$", lambda m: {"consumer_goods": "goods"}.get(m.group(1), m.group(1))),
    (r"res_add$", "plus"), (r"res_sub$", "minus"), (r"res_set$", "equal"), (r"res_all$", "people"),
    (r"ri_p$", "plus"), (r"ri_m$", "minus"), (r"ri_x$", "trash"), (r"ri_all$", "people"),
    (r"kp_yr$", "clock"), (r"kbd_(on|off)$", "keyboard"),
    (r"um_\w_research", "physics"), (r"um_\w_output", "gear"), (r"um_\w_stab", "stab"), (r"um_\w_naval", "anchor"),
    (r"um_\w_fire", "swords"), (r"um_\w_hull", "wrench"), (r"um_\w_growth", "growth"), (r"um_\w_build", "build"),
    (r"um_\w_happy", "happy"), (r"um_\w_amen", "heart"), (r"um_\w_habit", "planet"), (r"um_\w_storage", "goods"),
    (r"um_\w_crime", "crime"), (r"um_\w_shield", "shield"), (r"um_\w_armor", "armor"), (r"um_\w_speed", "speed"),
    (r"um_\w_evasion", "jump"), (r"um_\w_range", "range"),
    (r"nav_open$", "map"), (r"nav_close$", "arrow_l"), (r"nav_tog$", "mark"), (r"nav_home$", "home"), (r"nav_tc$", "target"), (r"nav_p$", "planet"),
    (r"mb_mrefresh$", "refresh"), (r"mb_mall_t$", "hex"), (r"mb_mgrow$", "growth"), (r"mb_mclaim$", "flag"), (r"mb_mop$", "station"),
    (r"mb_mclear$", "trash"), (r"m_tr$", "give"), (r"m_free2?$", "unmark"), (r"m_star_(on|off)$", "mark"), (r"m_reveal$", "map"),
    (r"m_survey$", "eye"), (r"mk_mode_m$", "mark"), (r"mk_mode_u$", "unmark"), (r"mk_new$", "ship1"), (r"mk_del$", "trash"),
    (r"mk_cur$", "jump"), (r"mk_home$", "home"),
    (r"cl_me$", "target"), (r"cl_prev$", "arrow_l"), (r"cl_next$", "arrow_r"),
    (r"pl_mods$", "growth"), (r"pl_tr$", "give"), (r"pl_sys$", "mark"), (r"pl_sys_x$", "unmark"), (r"colony_rm$", "skull"),
    (r"pc_pc_\w+$", "planet"), (r"pf_dep$", "minerals"), (r"pf_reroll$", "refresh"), (r"pf_clear$", "build"), (r"pf_pmods$", "refresh"),
    (r"pf_size_p$", "plus"), (r"pf_size_m$", "minus"), (r"pf_pop$", "people"), (r"pf_terra$", "planet"), (r"sc_sc_\w+$", "sun"),
    (r"fl_rep$", "wrench"), (r"fl_move$", "jump"), (r"fl_tr$", "give"), (r"fl_del$", "trash"), (r"fl_new\d$", "fleet"),
    (r"fl_mrep$", "wrench"), (r"mass_fl$", "give"),
    (r"sh_(\w+?)(_on)?$", lambda m: SHK.get(m.group(1))), (r"sh_go_(\w+)$", lambda m: SHK.get(m.group(1))),
    (r"sh_loc_c$", "home"), (r"sh_loc_p$", "planet"),
    (r"dp_contact$", "eye"), (r"dp_op_p$", "heart"), (r"dp_op_m$", "heart_broken"), (r"dp_op_0$", "refresh"), (r"dp_trust$", "handshake"),
    (r"dp_truce$", "dove"), (r"dp_untruce$", "unmark"), (r"dp_close$", "gate_closed"), (r"dp_open$", "gate"), (r"dp_guar$", "shield"),
    (r"subj$", "chain"), (r"fed$", "unmark"), (r"war$", "swords"), (r"dp_wpeace$", "dove"),
    (r"st_tech$", "chip"), (r"st_trad$", "book"), (r"st_perk$", "star"), (r"st_pol$", "clock"), (r"st_gov$", "unlock"), (r"st_force_(on|off)$", "warn"),
    (r"eth_\w_(\w+)$", lambda m: ETHK.get(m.group(1))),
    (r"st2_fin$", "flask"), (r"st2_half$", "flask"), (r"st2_inc_e$", "energy"), (r"st2_inc_a$", "alloys"),
    (r"tr_trait_\w+$", "dna"), (r"cit_citizenship_full$", "people"), (r"cit_citizenship_slavery$", "chain"), (r"cit_citizenship_purge$", "skull"),
    (r"sr_living_\w+$", "happy"), (r"sr_military_\w+$", "swords"), (r"sr_slavery_\w+$", "chain"), (r"sr_purge_\w+$", "skull"),
    (r"au_auth_\w+$", "crown"), (r"cv_civic_\w+$", "book"), (r"ed_\w+$", "gavel"),
    (r"di_a_\w+$", "district"), (r"di_r_\w+$", "district"), (r"bu_a_\w+$", "build"), (r"bd_rep$", "wrench"), (r"bd_clr[bd]$", "trash"),
    (r"hm_log$", "log"), (r"hm_sys$", "mark"), (r"hm_rules$", "gavel"), (r"hm_f_(on|off)$", "warn"),
    (r"gm_m_(amoeba|crystal|tiyanki)$", "tentacle"), (r"gm_m_afleet$", "fleet"), (r"gm_c_map$", "map"), (r"gm_c_intel$", "eye"),
    (r"gm_c_comm$", "people"), (r"gm_c_nebula$", "cloud"), (r"gm_l_\w+$", "leader"), (r"gm_p_col$", "colony"), (r"gm_p_cap$", "crown"),
    (r"gm_p_sb_\w+$", "station"), (r"gm_storm$", "storm"), (r"gm_peace$", "dove"), (r"gm_kill$", "skull"),
    (r"gm_s_energy$", "energy"), (r"gm_s_food$", "food"), (r"gm_s_minerals$", "minerals"), (r"gm_s_revolt$", "warn"),
    (r"gm_allthreats$", "tentacle"), (r"se_allres$", "ballot"), (r"se_scan$", "refresh"), (r"go_t_fin(all)?$", "flask"), (r"go_t_(rnd|allpl|ed)$", "chip"),
    (r"sb_s\d$", "power"), (r"sb_v\d$", "grid"),
    (r"go_pack_\w+$", "goods"), (r"go_rep_all$", "wrench"), (r"go_tech\w*$", "chip"), (r"go_truce$", "dove"), (r"go_contact$", "eye"),
    (r"go_open$", "gate"), (r"go_relmax$", "heart"), (r"go_fix_rep$", "wrench"), (r"go_fix_cd$", "clock"), (r"go_fix_mods$", "refresh"),
    (r"go_fix_marks$", "unmark"), (r"go_r_go$", "gavel"), (r"go_r_punish$", "warn"), (r"go_r_forgive$", "dove"),
    (r"gr_soft[01]$", "gavel"), (r"gr_ai[01]$", "chip"), (r"gr_on[v0]$", "dove"), (r"gr_off$", "unmark"), (r"gr_p_np$", "dove"),
    (r"gr_p_prot$", "shield"), (r"gr_p_clr$", "unmark"), (r"sb_refresh$", "refresh"), (r"sb_ai_(on|off)$", "chip"), (r"sb_meet$", "eye"),
    (r"cr_(pre|unb|con|cet|khan)$", "skull"), (r"cr_set$", "power"), (r"cr_reset$", "refresh"), (r"ss_off$", "unmark"),
    (r"ac_solo$", "crown"), (r"ac_claim$", "ballot"), (r"ac_resign$", "unmark"), (r"ac_auto$", "crown"), (r"ac_transfer$", "give"),
    (r"ac_gm_on$", "gm"), (r"ac_gm_off$", "unmark"), (r"pm_(\w+?)(_on)?$", lambda m: {"res": "energy", "planet": "planet", "state": "crown",
        "species": "dna", "diplo": "handshake", "fleet": "fleet", "event": "star", "force": "warn", "gm": "gm"}.get(m.group(1))),
    (r"st_(pmod|cmod|mark|res)$", "test"),
    (r"ps_pick$", "target"), (r"fs_pick$", "target"), (r"sb_pick$", "target"), (r"(ps|fs|sb)_tc$", "crown"), (r"(ps|sb)_rcp$", "give"),
    (r"(ps|sb)_mark$", "mark"), (r"(ps|sb)_unmark$", "unmark"), (r"fs_mark$", "mark"), (r"fs_unmark$", "unmark"), (r"fs_rep$", "wrench"),
    (r"fs_add$", "plus"), (r"ca_chg\w*$", "arrow_r"), (r"cb_chg\w*$", "arrow_r"),
]
_ICON_RE = [(re.compile(r"^" + p), k) for p, k in ICON_RULES]
_STYLES = {"GFX_dtp_btn": "n", "GFX_dtp_btn_on": "on", "GFX_dtp_btn_go": "go", "GFX_dtp_btn_warn": "warn", "GFX_dtp_btn_danger": "dng", "GFX_dtp_btn_win": "win"}
try:
    from PIL import ImageFont as _IF
    _FNT = _IF.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", 14)
    _tw = lambda t: _FNT.getlength(t)
except Exception:
    _tw = lambda t: len(t) * 8.5
def _plain(t):
    t = re.sub(r"§.", "", t); t = re.sub(r"\[[^\]]*\]", "1 000 000", t); return t.strip()
# 11.1.1: текст не сдвигается — значок помещается за счёт пробелов в начале текста (центр текста уходит вправо).
# Ширина текста оценивается по DejaVu Condensed Bold 14 × 0.9 (шрифт игры ~0.87 — по снимку из игры).
_ICON_SPW = _tw(" ") * 0.9
ICON_PAD = {}                                   # ключ → ширина кнопки: в yml() перед текстом ставятся пробелы
WIN_KEYS = set()                                # 12.1.6: кнопки-окна со значками с двух сторон (текст по центру, место проверено)
def _pad_n(w, text):
    tw = _tw(_plain(text)) * 0.9
    if tw > w - 34: return None                  # не помещается даже со сдвигом
    need = 62 - w + tw                           # (w - tw + p)/2 >= 31: текст начинается правее значка (значок 7..25 px); 12.1.4: было 28 —
                                                 # на снимке «Силы обороны: распустить» начиналась вплотную к значку
    return max(0, int(-(-need // _ICON_SPW)))
# 11.1.2: короткие подписи там, где значок иначе не помещается (подсказки кнопок — прежние, полные)
LBL_SHORT = {"st2_fin": ("Завершить науку A", "Finish A's research"), "st2_inc_e": ("A: +год энергии", "A: +1 yr energy"),
             "st2_inc_a": ("A: +год сплавов", "A: +1 yr alloys"), "cv_civic_police_state": ("+ Полиц. государство", "+ Police State"),
             "gm_m_crystal": ("Кристаллоиды", "Crystal entities"), "gm_p_sb_up": ("Станция → цитадель", "Starbase → citadel"),
             "gm_peace": ("Разорвать пакты A", "Break A's pacts"), "go_pack_all": ("Пакет всем игрокам", "Aid to all players"),
             "go_rep_all": ("Ремонт игрокам", "Repair players"), "go_tech_a": ("A: технологии B", "A: B's technologies"),
             "go_fix_mods": ("A: снять бонусы DTP", "A: remove DTP bonuses"), "go_r_punish": ("Унизить (5 лет)", "Humiliate (5 yrs)"),
             "vm_manifesti_reflections_mod": ("Манифест", "Manifesti"), "vm_maneuvers_no_protest": ("Протесты учений", "Maneuver protests"),
             "vm_friendly_trees": ("Друж. деревья", "Friendly Trees"), "vm_damaged_ecology": ("Разруш. экология", "Damaged Ecology"),
             "pf_terra": ("Терраформировать", "Terraform"), "ri_all": ("+ в месяц всем", "+ monthly to all")}
LBL_EN = {}
for _g, _m in zip(GUI, META):
    _nm = _g["key"][6:]; _on = _nm.endswith("_on") and _nm[:-3] in LBL_SHORT
    _base = _nm[:-3] if _on else _nm
    if _base in LBL_SHORT:
        _ru, _enx = LBL_SHORT[_base]
        _t = ("✔ " if _on else "") + _ru
        _m["text"] = _t; L[_g["key"]] = _t
        _ENM0[_nrm0(_t)] = LBL_EN[_nrm0(_t)] = ("✔ " if _on else "") + _enx
VMK = {k: ("growth" if spr == "GFX_dtp_btn_go" else "warn") for _o, _h, spr, _ks in VMODS for k, _n in _ks}
ICON_RULES += [(r"vm_(\w+?)(_on)?$", lambda m: VMK.get(m.group(1)))]
_ICON_RE = [(re.compile(r"^" + p), k) for p, k in ICON_RULES]
ICONS_USED = set(); _skipped = []; _todo = []; _skip_rows = set()
ETH_GAME = {}                                   # ключ кнопки → текстура значка из файлов игры
def _game_tex(nm):
    m = re.match(r"eth_(\w)_(\w+)$", nm)
    if m: return "gfx/interface/icons/ethics/ethic_%s%s.dds" % ("fanatic_" if m.group(1) == "7" else "", m.group(2))
    m = re.match(r"cv_(civic_\w+?)(_on)?$", nm)
    if m: return "gfx/interface/icons/governments/civics/%s.dds" % m.group(1)
    m = re.match(r"au_(auth_\w+?)(_on)?$", nm)
    if m: return "gfx/interface/icons/governments/authorities/%s.dds" % m.group(1)
    m = re.match(r"tr_(trait_\w+?)(_on)?$", nm)
    if m: return "gfx/interface/icons/traits/%s.dds" % m.group(1)
    m = re.match(r"r(\d+)(_on)?$", nm)                       # 11.2: ресурсы — значками самой игры
    if m and 0 < int(m.group(1)) <= len(RES): return _RES_TEX.get(RES[int(m.group(1)) - 1][0])
    m = re.match(r"vm_(\w+?)(_on)?$", nm)                     # модификаторы игры — их собственные значки
    if m: return _SM_ICON.get(m.group(1))
    return None
_RES_TEX = {k: "gfx/interface/icons/resources/%s.dds" % v for k, v in [("energy", "energy"), ("minerals", "minerals"), ("food", "food"), ("alloys", "alloys"),
            ("consumer_goods", "consumer_goods"), ("influence", "influence"), ("unity", "unity"), ("physics_research", "physics_research"),
            ("society_research", "society_research"), ("engineering_research", "engineering_research"), ("exotic_gases", "exotic_gases"),
            ("rare_crystals", "rare_crystals"), ("volatile_motes", "volatile_motes"), ("sr_dark_matter", "dark_matter_large"), ("sr_living_metal", "sr_living_metal_large"),
            ("sr_zro", "sr_zro"), ("minor_artifacts", "minor_artifacts"), ("astral_threads", "astral_threads")]}
_SM_ICON = {}
for _f in sorted(os.listdir(os.path.join(VC, "static_modifiers"))):
    _s = re.sub(r"#.*", "", open(os.path.join(VC, "static_modifiers", _f), encoding="utf-8-sig").read())
    for _mm in re.finditer(r"^(\w+)\s*=\s*\{", _s, re.M):
        _i, _d = _mm.end(), 1
        while _d and _i < len(_s): _d += {"{": 1, "}": -1}.get(_s[_i], 0); _i += 1
        _icm = re.search(r'icon\s*=\s*"([^"]+\.dds)"', _s[_mm.end():_i])
        if _icm: _SM_ICON[_mm.group(1)] = _icm.group(1)
GAME_SPR = {}                                   # текстура игры → наш спрайт (растягивается до размера кнопки-значка)
for _g, _m in zip(GUI, META):
    if _g["label"] or _g["sprite"] not in _STYLES or _g["h"] != 30 or _g["where"] != "main": continue     # текстура значка — ровно 30 px; полосы в окнах игры — без значков (у UIOD другая ширина)
    _nm = _g["key"][6:]; _kind = None; _fam = None
    for _fi, (_rx, _k) in enumerate(_ICON_RE):
        _mm = _rx.match(_nm)
        if _mm:
            _kind = _k(_mm) if callable(_k) else _k; _fam = _fi
            break
    if not _kind and _g["sprite"] == "GFX_dtp_btn_win": _kind, _fam = "window", -1     # 12.1.6: кнопка-окно без своего значка — значок «окно»
    if not _kind: continue
    _clean = re.sub(r"^(↻ |↶ |⌂ )", "", _m["text"])     # значок уже показывает смысл — убираем дублирующие знаки
    _en_t = _ENM0.get(_nrm0(_m["text"])) or _ENM0.get(_nrm0(_clean)) or _clean
    _en_t = re.sub(r"^(↻ |↶ |⌂ )", "", _en_t)
    if _g["sprite"] == "GFX_dtp_btn_win":       # 12.1.6: у кнопки-окна значки с двух сторон (слева — смысл, справа — «окно»): текст по центру, без сдвига
        if max(_tw(_plain(_clean)), _tw(_plain(_en_t))) * 0.9 > _g["w"] - 64:
            _skipped.append(_nm); continue
        _todo.append((_g, _m, _kind, _fam, _clean, _nm)); continue
    if _pad_n(_g["w"], _clean) is None or _pad_n(_g["w"], _en_t) is None:
        _skipped.append(_nm); _skip_rows.add((_g["y"], _fam)); continue
    _todo.append((_g, _m, _kind, _fam, _clean, _nm))
for _g, _m, _kind, _fam, _clean, _nm in _todo:
    if (_g["y"], _fam) in _skip_rows: continue          # в одном ряду одинаковых кнопок — значки у всех или ни у кого
    _gt = _game_tex(_nm)
    if _gt:                                      # этики, цивики, правление, черты — значок самой игры поверх кнопки
        ETH_GAME[_g["key"]] = _gt
    else:
        _spr = "GFX_dtp_ib_%s_%s" % (_STYLES[_g["sprite"]], _kind)
        _g["sprite"] = _m["sprite"] = _spr; ICONS_USED.add(_spr)
    if _clean != _m["text"]:
        _m["text"] = _clean; L[_g["key"]] = _clean
    if _g["sprite"].startswith("GFX_dtp_ib_win_"): WIN_KEYS.add(_g["key"]); _m["pad"] = 0; continue
    ICON_PAD[_g["key"]] = _g["w"]; _m["pad"] = _pad_n(_g["w"], _m["text"]) or 0
for _k, _tex in ETH_GAME.items():
    _spr = GAME_SPR.setdefault(_tex, "GFX_dtp_gi_" + re.sub(r"\W", "_", _tex.split("/")[-1][:-4]))
    _p = next(g for g in GUI if g["key"] == _k); _pm = META[GUI.index(_p)]
    GUI.append(dict(_p, key=_k + "_ic", x=_p["x"] + 5, y=_p["y"] + 4, w=22, h=22, sprite=_spr, label=True, eff=_k, tt=_p["tt"], font="cg_16b"))
    META.append(dict(_pm, key=_k + "_ic", x=_p["x"] + 5, y=_p["y"] + 4, w=22, h=22, sprite=_spr, label=True, text=""))
    L[_k + "_ic"] = ""
# 12.1.6: кнопки «Сената» и объявлений рисуют значок прямо в своей текстуре (левые 36 px) — текст тоже сдвигаем вправо от значка
_SI_LONG = []
for _g, _m in zip(GUI, META):
    if _g["where"] != "main" or _g["label"] or not re.match(r"GFX_dtp_(si|ann)_", _g["sprite"]) or _g["key"] in ICON_PAD: continue
    _en_t = _ENM0.get(_nrm0(_m["text"])) or _m["text"]
    _wsi = _g["w"] - 10                          # значок здесь шире (10..30 px): считаем, будто кнопка на 10 px уже → текст начинается с ~36 px
    if _pad_n(_wsi, _m["text"]) is None or _pad_n(_wsi, _en_t) is None: _SI_LONG.append(_g["key"][6:]); continue
    ICON_PAD[_g["key"]] = _wsi; _m["pad"] = _pad_n(_wsi, _m["text"]) or 0
if _SI_LONG: print("кнопки «Сената»/объявлений: текст длиннее места рядом со значком: %s" % ", ".join(_SI_LONG))
print("кнопки без значка (текст не помещается даже со сдвигом): %s" % ", ".join(_skipped))
print("значков на кнопках: %d (спрайтов %d)" % (sum(1 for g in GUI if g["sprite"].startswith("GFX_dtp_ib_")), len(ICONS_USED)))

# ================================================================ РЕДАКТОР ДЕРЖАВЫ И ВИДА (11.2)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
# 11.5.6: названия бонусов (модификаторов) — по настоящим ключам локализации игры (i18n/game_modloc_keys.json снят с русской
# локализации 4.5.2): у игры они бывают MOD_X, mod_x, x или MOD_COUNTRY_X. Ссылка на несуществующий ключ даёт пустую строку.
_GMK = set(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "game_modloc_keys.json"), encoding="utf-8")))
_MODFB = {"all_technology_research_speed": ("Скорость исследований", "Research speed"), "arkship_fire_rate": ("Скорострельность ковчега", "Arkship fire rate"),
          "country_election_cost_mult": ("Стоимость выборов", "Election cost"), "dangerous_tech_draw_chance_mult": ("Шанс опасных технологий", "Dangerous tech chance"),
          "external_leader_pool_add": ("Внешние лидеры для найма", "External recruitable leaders"), "monthly_loyalty_from_subjects": ("Лояльность подданных в месяц", "Monthly subject loyalty"),
          "pop_ethics_shift_speed_mult": ("Скорость смены этик населения", "Pop ethics shift speed"), "rare_tech_draw_chance_mult": ("Шанс редких технологий", "Rare tech chance"),
          "science_ship_survey_speed": ("Скорость исследования систем", "Survey speed"), "ship_emergency_ftl_mult": ("Аварийный сверхсветовой прыжок", "Emergency FTL"),
          "slave_market_cost_mult": ("Цена на рынке рабов", "Slave market cost"), "specialist_subject_conversion_time_mult": ("Время смены специализации подданного", "Subject specialization time"),
          "species_leader_exp_gain": ("Опыт лидеров вида", "Species leader experience")}
_MODNO = set()
def MODNAME(kk):
    """$ключ$ названия бонуса из локализации игры; свой перевод, если у игры его нет; None — бонус не показываем."""
    for c in ("MOD_" + kk.upper(), "mod_" + kk, kk, "MOD_COUNTRY_" + kk.upper()):
        if c in _GMK: return "$%s$" % c
    if kk in _MODFB:
        return "$%s$" % loc("dtp_mod_" + kk, tren(*_MODFB[kk]))
    _MODNO.add(kk); return None
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "editor3.py"), encoding="utf-8").read())
# 11.3: «Редактор планеты и системы» — своё окно в своём файле интерфейса
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "planet3.py"), encoding="utf-8").read())
for _c, _t in CODES_EN.items():
    ED_EN[CODES[_c]] = _t; ED_EN["   §GГОТОВО§!  ·  " + CODES[_c]] = "   §GDONE§!  ·  " + _t

# ================================================================ ФАЙЛЫ
SKIN = {}   # 7.1: все текстуры окна рисует сам мод (art3.py) в стиле интерфейса Stellaris
def gui_el(g, extra=()):
    """11.2: элемент одной строкой в сжатой записи (как местами в файлах игры: name="x" position={ x=1 y=2 }) — main.gui меньше.
    У элементов без текста (рамки, значки, фон) нет font/buttonText."""
    txt = L.get(g["key"], "x") != ""
    parts = ['name="%s"' % g["key"], "position={x=%d y=%d}" % (g["x"], g["y"]), "size={x=%d y=%d}" % (g["w"], g["h"]),
             'quadTextureSprite="%s"' % SKIN.get(g["sprite"], g["sprite"])]
    if txt: parts += ['font="%s"' % g["font"], 'buttonText="%s"' % g["key"]]
    if g.get("scale"): parts.append("scale=%s" % g["scale"])          # 11.3.3: значки-кадры игры (типы планет) рисуются в своём размере — уменьшаем
    parts.append('effect="%s"' % g.get("eff", g["key"]))
    if g["tt"]: parts.append('tooltipText="%s"' % g["tt"])
    if g.get("passthru"): parts.append("alwaysTransparent=yes")      # 11.6: клик проходит сквозь элемент к окну — за него можно тянуть окно
    if g.get("shortcut"): parts.append('shortcut="%s"' % g["shortcut"])
    # 11.2.3: alwaysTransparent не пишем — у рамок и значков то же действие, что у карточки (экономия размера файла)
    parts += (["format=left"] if txt else []) if g["label"] else (["format=left"] if g.get("left") else []) + ([] if g.get("transp") or g.get("quiet") else ["clicksound=interface"])     # 11.2: без oversound — main.gui меньше
    return "effectbuttonType={" + " ".join(list(parts) + list(extra)) + "}"
main_children = [gui_el(g) for g in GUI if g["where"] == "main"]
# Главное окно: dropDownBoxType. Значок = expandButton (открыть/закрыть без скрипта),
# expandedWindow = перетаскиваемое окно с фоном. Отдельная невидимая кнопка-эффект поверх значка
# при первом нажатии выдаёт игроку номер и цели по умолчанию.
# Окно: маленькая перетаскиваемая ручка (как корень окна флота в игре: корень 45 px, содержимое выше).
# Само окно — кнопки-эффекты, видимые по флагу dtp_open, висят под ручкой за её границами (clipping = no).
DX, DY = HW - W, HH + 4
dtp_root = B("containerWindowType", 'name = "dtp_root"', ("position = { x = -360 y = 50 }" if UIOD else "position = { x = -360 y = 40 }"), "size = { width = %d height = %d }" % (HW, HH + HDRAG),
    "orientation = UPPER_RIGHT", "origo = UPPER_RIGHT", "moveable = yes", "respect_parent_boundaries = no", "clipping = no",
    B("background", 'name = "bg"', 'quadTextureSprite = "GFX_dtp_label"'),
    *[gui_el(g) for g in GUI if g["where"] == "handle"],
    *[gui_el(dict(g, x=g["x"] + DX, y=g["y"] + DY)) for g in GUI if g["where"] == "main"])
loc("dtp_toggle_tt", "Debug Toolpack: открыть или закрыть окно. Окно перетаскивается за шапку.")
for _nm, _cond, _w in (("planet", SPL, 520 if UIOD else 620), ("fleet", SFL, 440), ("starbase", SSB, 536)):
    lab("%s_bg" % _nm[:2], "", -8, -2, _w, h=96, where=_nm, potential=_cond)
    GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_panel"; GUI[-1]["passthru"] = True      # 11.6: полоску тянут за фон
    GUI.insert(0, GUI.pop()); META.insert(0, META.pop())      # первым — рисуется под кнопками полосы
planet_strip = B("containerWindowType", 'name = "dtp_planet_strip"', ("position = { x = 362 y = 112 }" if UIOD else "position = { x = 14 y = 686 }"), ("size = { width = 520 height = 96 }" if UIOD else "size = { width = 620 height = 96 }"), "moveable = yes", "respect_parent_boundaries = no",
    B("background", 'name = "bg"', 'quadTextureSprite = "GFX_dtp_label"'), *[gui_el(dict(g, x=g["x"] + 8, y=g["y"] + 2)) for g in GUI if g["where"] == "planet"])
fleet_strip = B("containerWindowType", 'name = "dtp_fleet_strip"', ("position = { x = 606 y = -60 }" if UIOD else "position = { x = 516 y = -60 }"), "size = { width = 440 height = 96 }", "moveable = yes", "respect_parent_boundaries = no",
    B("background", 'name = "bg"', 'quadTextureSprite = "GFX_dtp_label"'), *[gui_el(dict(g, x=g["x"] + 8, y=g["y"] + 2)) for g in GUI if g["where"] == "fleet"])

starbase_strip = B("containerWindowType", 'name = "dtp_starbase_strip"', *(["position = { x = 62 y = 134 }"] if UIOD else ["position = { x = 14 y = 124 }"]), "size = { width = 536 height = 96 }", "moveable = yes", "respect_parent_boundaries = no",
    B("background", 'name = "bg"', 'quadTextureSprite = "GFX_dtp_label"'), *[gui_el(dict(g, x=g["x"] + 8, y=g["y"] + 2)) for g in GUI if g["where"] == "starbase"])
# 11.2: короткие ключи кнопок в файлах игры (dtp_b_длинное_имя → dtp_z<хэш>): файлы окон меньше, загрузка быстрее
# (предел ~900 КБ, ради которого это делалось, не подтвердился — см. проверку 05.11). Хэш не зависит от раскладки (ваниль/UIOD), поэтому патч UIOD совпадает с модом.
_SHORT = {}
def _short(m):
    k = m.group(0)
    if k not in _SHORT:
        n, s = zlib.crc32(k.encode()) % 36 ** 6, ""
        for _ in range(6): n, r = divmod(n, 36); s = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + s
        v = ("GFX_dtp_g" if k.startswith("GFX") else "dq") + s           # 11.2.3: «dq» короче «dtp_z» — файлы окон меньше
        assert v not in _SHORT.values(), "коллизия коротких ключей: " + k
        _SHORT[k] = v
    return _SHORT[k]
def shorten(text): return re.sub(r"\bdtp_b_\w+|\bGFX_dtp_gi_\w+", _short, text)
# 11.2: редактор держав — в нижней панели игры (maingui_bottombar всегда на экране; main.gui и так большой).
# Корневой контейнер крошечный (не перекрывает карту, пока редактор закрыт), элементы — за его границами (clipping = no).
# 11.6: перетаскивание как в игре (вложенные окна флота/планеты): moveable + respect_parent_boundaries = no + площадь, за которую тянут.
# Корень окна — «язычок» над левым верхним углом редактора (GRIP_W × GRIP_H, невидимый фон); надпись на нём видна только при
# открытом редакторе и пропускает клик к корню. Всё содержимое — ниже язычка (сдвиг на GRIP_H).
GRIP_W, GRIP_H = 260, 30
ED_GRIP = ("size = { width = %d height = %d }" % (GRIP_W, GRIP_H), "moveable = yes", "respect_parent_boundaries = no",
           B("background", 'name = "grip_bg"', 'quadTextureSprite = "GFX_invisible"'))
for _w, _flag in (("editor", "dtp_ed_open"), ("peditor", "dtp_pe_open")):      # 11.9.2: «язычок» и в окне-событии (за него тянут)
    lab("%s_grip" % _w, tren("   §Y:::§!  Перетащить окно", "   §Y:::§!  Drag the window"), 0, -GRIP_H, GRIP_W, h=GRIP_H, where=_w, potential=B("from", "has_country_flag = %s" % _flag))
    GUI[-1]["sprite"] = META[-1]["sprite"] = "GFX_dtp_tab"; GUI[-1]["passthru"] = True
def _ed_els(where):
    return [gui_el(dict(g, y=g["y"] + GRIP_H)) for g in GUI if g["where"] == where]
dtp_editor = B("containerWindowType", 'name = "dtp_editor"', "position = { x = %d y = %d }" % (-EW // 2, -EH // 2 - 20 - GRIP_H), *ED_GRIP,
    "orientation = CENTER", "clipping = no", *_ed_els("editor"))
# 11.3: редактор планеты — в главном окне игры «maingui» (всегда на экране, во весь экран). Окно переносится из main.gui
# в отдельный файл dtp_planet_editor.gui (тогда считали, что игра читает файл до ~1 МБ — неверно: проверено тестом 05.11 (4.5.3): окна, события, эффекты и условия по 3,6 МБ читаются целиком; отдельный файл оставлен —
# моды, заменяющие main.gui, не задевают редактор планеты).
dtp_peditor = B("containerWindowType", 'name = "dtp_peditor"', "position = { x = %d y = %d }" % (-EW // 2, -EH // 2 - 20 - GRIP_H), *ED_GRIP,
    "orientation = CENTER", "clipping = no", *_ed_els("peditor"))
# 11.9: FPS. Всё, что лежит в maingui, игра обходит КАЖДЫЙ кадр — и проверяет условие видимости каждой кнопки, даже при закрытом
# редакторе (≈19 300 кнопок: −23 FPS у игроков). Редакторы держав и планеты (≈16 800 кнопок) теперь — отдельные окна, которые
# игра создаёт только на время показа: событие с custom_gui (как окна анклавов игры). Окно — копия окна дипломатического события
# игры (элементы игры нельзя удалять — они спрятаны за экран), в него добавлено содержимое редактора.
# Закрытие — вариант события «Закрыть» (снимает флаг открытого редактора); ESC окно не закрывает (иначе флаг остался бы).
def _blk_end(s, i):
    d = 0
    for k in range(i, len(s)):
        if s[k] == "{": d += 1
        elif s[k] == "}":
            d -= 1
            if d == 0: return k
    raise ValueError("нет закрывающей скобки")
def _kids(s, a, b):
    """Блоки «тип = { … }» первого уровня в s[a:b] → [(тип, начало, конец включительно)]."""
    out, k, rx = [], a, re.compile(r"([A-Za-z_]+)\s*=\s*\{")
    while True:
        m = rx.search(s, k, b)
        if not m: return out
        e = _blk_end(s, m.end() - 1); out.append((m.group(1), m.start(), e)); k = e + 1
def _set_attr(blk, attr, val):
    """Заменить у блока его собственный атрибут «attr = { … }» (первый на верхнем уровне) или добавить после «{»."""
    o = blk.index("{")
    for typ, s0, e0 in _kids(blk, o + 1, len(blk) - 1):
        if typ == attr: return blk[:s0] + "%s = %s" % (attr, val) + blk[e0 + 1:]
    return blk[:o + 1] + "\n\t\t%s = %s" % (attr, val) + blk[o + 1:]
OFF = "{ x = -6000 y = -6000 }"
def _win_tpl():
    src = re.sub(r"#[^\n]*", "", read_gui(os.path.join(VI, "diplomacy_event_view.gui")))
    def top(nm):
        i = src.index('name = "%s"' % nm); s0 = src.rindex("containerWindowType", 0, i); return src[s0:_blk_end(src, src.index("{", s0)) + 1]
    return top("event_option_entry"), top("DiplomaticEventWindow")
def dtp_window(wname, where, ox, oy, w_, h_, tab=None, listsz=(120, 40)):
    """Окно-событие: шаблон игры (всё лишнее спрятано за экран).
    11.9.5: само окно-событие игра двигать не даёт, а кнопку варианта («Закрыть») ищет строго в контейнере EVENT_DIPLO окна
    (в 11.9.4 он был вложен глубже — вместо «Закрыть» появилась нерабочая «OK»). Поэтому подвижный контейнер — сам EVENT_DIPLO:
    в нём язычок, всё содержимое редактора и список вариантов; его тянут за язычок и пустые места, можно увести за край экрана."""
    _, win = _win_tpl()
    win = win.replace('name = "DiplomaticEventWindow"', 'name = "%s"' % wname, 1)
    o = win.index("{"); kids = _kids(win, o + 1, len(win) - 1)
    els = "\n".join("\t\t\t" + gui_el(dict(g, y=g["y"] + GRIP_H, **({"passthru": True} if re.search(r"_(bg|decor)$", g["key"]) else {})))
                     for g in GUI if g["where"] == where and (tab is None or tab_shows(g["key"], where, tab)))
    for typ, s0, e0 in reversed(kids):
        blk = win[s0:e0 + 1]
        nm = (re.search(r'name\s*=\s*"([^"]+)"', blk) or [None, ""])[1]
        if typ == "size": blk = "size = { width = %d height = %d }\n\t\trespect_parent_boundaries = no\n\t\tclipping = no" % (w_, h_ + GRIP_H)
        elif typ == "background": blk = re.sub(r'quadTextureSprite\s*=\s*"[^"]*"', 'quadTextureSprite = "GFX_invisible"', blk)
        elif nm == "EVENT_DIPLO":
            blk = _set_attr(_set_attr(blk, "position", "{ x = 0 y = 0 }"), "size", "{ width = %d height = %d }" % (w_, h_ + GRIP_H))
            blk = re.sub(r"moveable\s*=\s*no", "moveable = yes\n\t\t\trespect_parent_boundaries = no\n\t\t\tclipping = no", blk, 1)
            if "moveable = yes" not in blk:
                blk = blk[:blk.index("{") + 1] + "\n\t\t\tmoveable = yes\n\t\t\trespect_parent_boundaries = no\n\t\t\tclipping = no" + blk[blk.index("{") + 1:]
            o2 = blk.index("{")
            for t2, a2, b2 in reversed(_kids(blk, o2 + 1, len(blk) - 1)):
                sub = blk[a2:b2 + 1]; n2 = (re.search(r'name\s*=\s*"([^"]+)"', sub) or [None, ""])[1]
                if n2 == "option_list":
                    sub = _set_attr(_set_attr(sub, "position", "{ x = %d y = %d }" % (ox, oy + GRIP_H)), "size", "{ x = %d y = %d }" % listsz)
                    sub = re.sub(r"spacing\s*=\s*\d+", "spacing = 0", sub)
                elif t2 not in ("position", "size"): sub = _set_attr(sub, "position", OFF)
                blk = blk[:a2] + sub + blk[b2 + 1:]
            # содержимое — первым в контейнере (под списком вариантов, чтобы «Закрыть» было поверх)
            k2 = _kids(blk, o2 + 1, len(blk) - 1)
            first = next((a2 for t2, a2, b2 in k2 if t2 not in ("position", "size")), len(blk) - 1)
            # 12.0: у подвижного контейнера должен быть свой фон, ловящий мышь, иначе игра его не тянет (совет автора Custom UI:
            # «для moveable нужен background, доступный событиям указателя») — тогда тянется EVENT_DIPLO (respect_parent_boundaries = no),
            # а не само окно-событие, которое игра держит в пределах экрана
            blk = blk[:first] + 'background = { name = "dtp_drag_bg" quadTextureSprite = "GFX_invisible" }\n\t\t\t### DEBUG TOOLPACK (DTP)\n' + els + "\n\t\t\t" + blk[first:]
        elif typ not in ("position", "size", "orientation", "origo"):
            # всё прочее окна игры — за экран (в т.ч. «OK» confirm_button); их клавиши не работают: ESC не закрывает окно
            # (флаг редактора снимается только вариантом «Закрыть»), Q/T не срабатывают
            blk = _set_attr(blk, "position", OFF)
            blk = re.sub(r'(?i)shortcut\s*=\s*"[^"]*"', "", blk)
        win = win[:s0] + blk + win[e0 + 1:]
    if os.environ.get("DTP_DRAGTEST") == "1":       # проба 12.0: внешнее окно-событие не тянется — тянется только EVENT_DIPLO
        _h = win.index("background")
        win = win[:_h].replace("moveable = yes", "moveable = no", 1) + win[_h:]
    return win
# 11.9.9: на какой вкладке элемент может быть виден — разбор его условия (potential) в трёхзначной логике: проверка номера
# вкладки (dtp_edtab/dtp_petab) известна, всё прочее — «неизвестно». Элемент попадает в окно вкладки, если условие не ложно наверняка.
_TRGD = {}
def _trgd():
    if not _TRGD:
        for t in TRG:
            m = re.match(r"(\w+) = \{\n", t)
            if m: _TRGD[m.group(1)] = t[m.end():t.rindex("}")]
    return _TRGD
def _cw_parse(s):
    toks = re.findall(r'\{|\}|[<>!]?=|[<>]|"[^"]*"|[^\s{}=<>!]+', s)
    def block(i):
        out = []
        while i < len(toks):
            k = toks[i]
            if k == "}": return out, i + 1
            if i + 1 < len(toks) and toks[i + 1] in ("=", "<", ">", "<=", ">=", "!="):
                op = toks[i + 1]
                if toks[i + 2] == "{": v, i = block(i + 3)
                else: v, i = toks[i + 2], i + 3
                out.append((k, op, v))
            else: out.append((k, None, None)); i += 1
        return out, i
    return block(0)[0]
def _and(vals):
    if any(v is False for v in vals): return False
    return True if all(v is True for v in vals) else None
def _or(vals):
    if any(v is True for v in vals): return True
    return False if all(v is False for v in vals) else None
def _neg(v): return None if v is None else (not v)
def _cw_eval(items, var, t, d=0):
    return _and([_cw_item(it, var, t, d) for it in items])
def _cw_item(it, var, t, d):
    k, op, v = it
    if isinstance(v, list):
        if k == "check_variable":
            kv = {a: (o, b) for a, o, b in v if not isinstance(b, list)}
            if kv.get("which", (0, ""))[1] == var and kv.get("value", ("", ""))[0] == "=" and re.fullmatch(r"-?\d+", kv["value"][1]):
                return int(kv["value"][1]) == t
            return None
        sub = [_cw_item(x, var, t, d) for x in v]
        if k == "OR": return _or(sub)
        if k in ("NOT", "NOR"):
            a, b = _neg(_or(sub)), _neg(_and(sub))
            return a if (a == b or k == "NOR") else None
        if k == "NAND": return _neg(_and(sub))
        return _and(sub)
    if v in ("yes", "no") and k in _trgd() and d < 8:
        r = _cw_eval(_cw_parse(_trgd()[k]), var, t, d + 1)
        return r if v == "yes" else _neg(r)
    return None
_POTS = {}
def tab_shows(key, where, t):
    if not _POTS:
        for m in META: _POTS[m["key"]] = m.get("pot", "")
    return _cw_eval(_cw_parse(_POTS.get(key, "")), TABWIN[where]["var"], t) is not False
def dtp_tab_option(name, w_, h_, bh, sprite, icon=None):
    """Вариант события в столбике вкладок: кнопка вкладки (как прежняя кнопка навигации) и значок игры."""
    opt, _ = _win_tpl()
    opt = opt.replace('name = "event_option_entry"', 'name = "%s"' % name, 1)
    o = opt.index("{"); kids = _kids(opt, o + 1, len(opt) - 1)
    for typ, s0, e0 in reversed(kids):
        blk = opt[s0:e0 + 1]; nm = (re.search(r'name\s*=\s*"([^"]+)"', blk) or [None, ""])[1]
        if typ == "size": blk = "size = { width = %d height = %d }" % (w_, h_)
        elif nm == "option_button":
            blk = re.sub(r'(quadTextureSprite|spriteType)\s*=\s*"[^"]*"', 'quadTextureSprite = "%s"' % sprite, blk)
            blk = _set_attr(_set_attr(blk, "size", "{ x = %d y = %d }" % (w_, bh)), "position", "{ x = 0 y = 0 }")
            if icon: blk = blk[:-1] + '\tformat = left\n\t\t}'
            if icon: blk += '\n\t\tbuttonType = { name = "dtp_tab_icon" position = { x = 9 y = %d } size = { x = 20 y = 20 } quadTextureSprite = "%s" alwaysTransparent = yes }' % ((bh - 20) // 2, icon)
        elif typ not in ("position", "size"): blk = _set_attr(blk, "position", OFF)
        opt = opt[:s0] + blk + opt[e0 + 1:]
    return opt
def dtp_win_option():
    opt, _ = _win_tpl()
    opt = opt.replace('name = "event_option_entry"', 'name = "dtp_win_option"', 1)
    opt = re.sub(r"size = \{ width = \d+ height = \d+ \}", "size = { width = 104 height = 36 }", opt, 1)
    opt = opt.replace('quadTextureSprite = "GFX_event_button_452"', 'quadTextureSprite = "GFX_dtp_btn_danger"\n\t\t\tsize = { x = 104 y = 36 }', 1)
    opt = opt.replace("position = { x=0 y=8 }", "position = { x=0 y=0 }", 1)
    return opt
# 11.9.9: ОКНО НА ВКЛАДКУ. Окно-событие игра создаёт целиком при открытии: в редакторе держав это было 11 800 кнопок
# (на экране ~150) — лаг 1–2 с при открытии и проверка всех кнопок каждый кадр, пока окно открыто. Теперь у каждой вкладки
# своё окно-событие с одинаковой рамкой на том же месте; вкладки — варианты события в столбике слева (вариант события —
# единственная кнопка, которая закрывает окно, — сразу открывает окно другой вкладки). dtp.1995/dtp.1996 — скрытые события:
# открывают окно вкладки, номер которой записан в dtp_edtab/dtp_petab. Кнопка «Закрыть» — последний вариант.
# FROM в этих событиях задан явно (scopes = { from = this } — сама держава игрока): варианты и загрузка списков вкладок ждут from = игрок.
TABWIN = {"editor": dict(ev=1995, base=1960, var="dtp_edtab", cat="dtp_edcat", pg="dtp_edpg", flag="dtp_ed_open", pref="ed", step=40, bh=36,
                         ru="Редактор держав и вида", en="Empire & species editor"),
          "peditor": dict(ev=1996, base=1980, var="dtp_petab", cat="dtp_pecat", pg="dtp_pepg", flag="dtp_pe_open", pref="pe", step=42, bh=38,
                          ru="Редактор планеты и системы", en="Planet & system editor")}
if DTP_WIN:
    TABWIN["editor"].update(tabs=ETABS, tt=ETT, fx=ED_TABFX, ic=ED_TABIC)
    if len(ETABS) > 14: TABWIN["editor"].update(step=37, bh=34)      # 12.0: 15 вкладок + «Закрыть» — столбик плотнее (подписи внизу не задеваются)
    if len(ETABS) > 15: TABWIN["editor"].update(step=34, bh=31)      # 12.1: 16 вкладок («Сенат») + «Закрыть»: низ столбика 671 < подписей (686)
    if len(ETABS) > 16: TABWIN["editor"].update(step=32, bh=29)      # 12.1.6: 17 вкладок («Реликвии») + «Закрыть»: низ столбика 96+17*32+29 = 669 < подписей (686)
    TABWIN["peditor"].update(tabs=PTABS, tt=PTT, fx=PE_TABFX, ic=PE_TABIC)
    if len(PTABS) > 13: TABWIN["peditor"].update(step=40, bh=36)    # 12.1: 14 вкладок («Угрозы») + «Закрыть»: низ столбика 696 < подписей (710)
    tren("Закрыть", "Close")
    for _where, _c in TABWIN.items():
        _tk = loc("dtp_%s_title" % _c["pref"], "Debug Toolpack: " + _c["ru"]); tren(L[_tk], "Debug Toolpack: " + _c["en"])
        _dk = loc("dtp_%s_desc" % _c["pref"], ""); _ck = loc("dtp_%sopt_close" % _c["pref"], "Закрыть")
        _pad = "            "
        for _t, _ru, _en in _c["tabs"]:
            loc("dtp_%sopt_%d" % (_c["pref"], _t), _pad + _ru); tren(_pad + _ru, _pad + _en)
            _tr, _te = (x.replace("\n", "\\n") for x in _c["tt"][_t]); loc("dtp_%sopt_%d_tt" % (_c["pref"], _t), _tr); tren(_tr, _te)
        # скрытое событие: открыть окно текущей вкладки
        _chain = []
        for _n, (_t, _, _) in enumerate(_c["tabs"]):
            _chain.append(B("if" if _n == 0 else "else_if", B("limit", chk(_c["var"], _t)), "country_event = { id = dtp.%d scopes = { from = this } }" % (_c["base"] + _t)))
        _chain.append(B("else", setv(_c["var"], 1), setv(_c["cat"], 1), setv(_c["pg"], 1), "country_event = { id = dtp.%d scopes = { from = this } }" % (_c["base"] + _c["tabs"][0][0])))
        EVENTS.append(B("country_event", "id = dtp.%d" % _c["ev"], "hide_window = yes", "is_triggered_only = yes", B("immediate", *_chain)))
        for _t, _, _ in _c["tabs"]:
            _opts = []
            for _u, _, _ in _c["tabs"]:
                # переменные — в самой державе (scope варианта); загрузка списков (виды, лидер, гиперкоридоры) — как у прежней кнопки вкладки
                _fx = _c["fx"][_u].replace(B("from", setv(_c["var"], _u), setv(_c["cat"], 1), setv(_c["pg"], 1)), "")
                _opts.append(B("option", "name = dtp_%sopt_%d" % (_c["pref"], _u), 'custom_gui = "dtp_%sopt_%d%s"' % (_c["pref"], _u, "_on" if _u == _t else ""),
                               "custom_tooltip = dtp_%sopt_%d_tt" % (_c["pref"], _u),
                               B("hidden_effect", "set_country_flag = %s" % _c["flag"], setv(_c["var"], _u), setv(_c["cat"], 1), setv(_c["pg"], 1), _fx, B("from", "dtp_vsync = yes"), "country_event = { id = dtp.%d scopes = { from = this } }" % _c["ev"])))
            _opts.append(B("option", "name = %s" % _ck, 'custom_gui = "dtp_%sopt_close"' % _c["pref"], B("hidden_effect", "remove_country_flag = %s" % _c["flag"])))
            EVENTS.append(B("country_event", "id = dtp.%d" % (_c["base"] + _t), "title = %s" % _tk, "desc = %s" % _dk, "picture = GFX_evt_dtp_access", "is_triggered_only = yes",
                            "diplomatic = yes", 'custom_gui = "dtp_%s_win_%d"' % (_c["pref"], _t), *_opts))
# 11.6.4: только символы, которые есть в переводах самой игры (шрифт/кодировка игры знает их). Символов «· ● → ← ±» в переводах
# игры нет — в error.log «Failed conversion of utf8 string» при показе окон DTP. Замены — на символы, которые игра использует сама.
SAFE_CHARS = {"russian": (("·", "•"), ("●", "•"), ("→", "»"), ("←", "«"), ("±", "~"), ("▶", "»")),
              "english": (("·", "|"), ("●", "*"), ("→", "->"), ("←", "<-"), ("±", "+/-"), ("«", "<"), ("»", ">"), ("▶", ">")),
              "simp_chinese": (("●", "*"), ("→", "->"), ("←", "<-"), ("±", "~"), ("«", "<"), ("»", ">"), ("▶", ">"), ("「", "“"), ("」", "”"), ("【", "（"), ("】", "）"))}      # «·» в китайском переводе игры есть
def w(path, text, bom=False):
    p = os.path.join(OUT, path); os.makedirs(os.path.dirname(p), exist_ok=True)
    text = shorten(text)
    text = text.replace("§O", "§H")                              # §O в игре нет (error.log: «no coloring for 'O'») — оранжевый это §H
    if path.endswith(".yml"):                                    # 10.7.9: этих значков нет в шрифте игры — на экране квадратики (скриншоты 22.10)
        for _a, _b in (("✔ ", "§G●§! "), ("✔", "§G●§!"), ("↻ ", ""), ("↻", ""), ("⇄ ", "→ "), ("⇄", "→"), ("↶", "←"), ("✕", "×"),
                       ("⌂ ", ""), ("⌂", ""), ("‹", "<"), ("›", ">"), ("↔", "/"), ("↺ ", ""), ("↺", ""), ("◎ ", ""), ("◎", "")):
            text = text.replace(_a, _b)
        if "english" in path:                                    # 10.9.9: в английском шрифте игры нет этих знаков — на экране «?» (22.10)
            for _a, _b in (("—", "-"), ("–", "-"), ("→", "->"), ("←", "<-"), ("−", "-"), ("…", "..."), ("●", "*")):
                text = text.replace(_a, _b)
    if path.endswith(".yml"):                                    # 11.6.4: только символы из переводов самой игры на этом языке
        for _lg in SAFE_CHARS:
            if "/%s/" % _lg in path:
                for _a, _b in SAFE_CHARS[_lg]: text = text.replace(_a, _b)
    # 11.9.6: optimize_memory (документация игры, common/scripted_effects/99_advanced_documentation.txt): по умолчанию игра
    # КОПИРУЕТ тело scripted trigger/effect в память на КАЖДОМ месте вызова; с этим тегом — хранит один раз. Это и было
    # «используемые общие условия/эффекты стоят памяти» из замеров 11.7. Цена — менее точные строки в error.log.
    # Копии файлов игры (00_/02_/zz_dtp_game_) не трогаем — они как у игры.
    if re.search(r"common/scripted_(triggers|effects)/dtp_", path) and os.environ.get("DTP_NO_OPTMEM") != "1":
        text = re.sub(r"^([A-Za-z0-9_]+) = \{\n(?![ \t]*optimize_memory)", r"\1 = {\n\toptimize_memory\n", text, flags=re.M)
    with open(p, "w", encoding="utf-8-sig" if bom else "utf-8", newline="\n") as f: f.write(text)
GUI_REPORT = []
# 11.7: СБОРЩИК ПАТЧЕЙ (tools/make_compat_patch.py). Окно игры может объявить не «свой» файл, а файл другого мода
# (BPV — zzzzzz_….gui, SpeedDial/Giga — Ω_uiod_main_bottom_….gui). Если одно окно объявлено в нескольких файлах, игра берёт
# то, что читает ПОЗЖЕ (по имени файла: так устроены UIOD «Ω_…» и патчи сообщества). Поэтому окно DTP встраивается в тот файл,
# который победит, а не всегда в игровой. Файлы читаются с любым оформлением (пробелы, name="x", комментарии со скобками).
MODDED = set(filter(None, os.environ.get("DTP_MODDED", "").split("|")))   # файлы интерфейса, взятые из других модов (ставит сборщик)
GUI_TARGETS = []                                                          # какие файлы интерфейса изменены встраиванием
from gen3_scan import read_gui, top_windows                       # разбор окон — общий с make_compat_patch.py
def gui_owner(window, default):
    """Файл, чьё объявление окна `window` победит в игре (читается последним); если окна нигде нет — default."""
    import gen3_scan
    return gen3_scan.owner(VI, window, default)
def end_of_window(src, name):
    """Позиция перед закрывающей скобкой окна верхнего уровня `name` (вставка поверх его содержимого)."""
    tw = top_windows(src).get(name)
    if not tw: return None
    close = tw[1]
    ls = src.rindex("\n", 0, close) + 1
    return ls if not src[ls:close].strip() else close
def inject(fname, rx, block, indent, window, modded_end=False):
    """Вставка окна мода в файл интерфейса, чьё окно `window` победит в игре. Сначала — в привычное место (rx);
    если файл другой (UI Overhaul Dynamic, другой мод) и места нет — в конец окна `window`. Если нет и его — сборка останавливается.
    modded_end: в файле другого мода — сразу в конец окна (поверх всего: у UIOD картинка планеты перекрывала полосу)."""
    fname = gui_owner(window, fname)
    src = read_gui(os.path.join(VI, fname))
    ins = "\n".join(l.lstrip("\t") for l in pretty(block).splitlines()) + "\n"     # 11.1.3: без отступов — файл меньше
    m = re.search(rx, src, re.S) if rx and not (modded_end and fname in MODDED) else None
    if m:
        pos, how = m.end(), "обычное место"
        ins = "\n" + indent + "### DEBUG TOOLPACK (DTP) — добавлено модом\n" + ins
    else:
        pos, how = end_of_window(src, window), "конец окна %s" % window
        assert pos is not None, "%s: нет окна %s — нужен ручной патч" % (fname, window)
        ins = indent + "### DEBUG TOOLPACK (DTP) — добавлено модом\n" + ins
    GUI_REPORT.append("%s → %s" % (fname, how))
    if fname not in GUI_TARGETS: GUI_TARGETS.append(fname)
    w("interface/" + fname, src[:pos] + ins + src[pos:])
    return fname
# 11.6.6: значок и панель DTP — НЕ в окне флага (maingui_flag): Better Colony Automation объявляет это окно заново своим файлом
# (zz_bca_global_settings_flag_entry.gui), и значок DTP пропадал. Теперь панель — в главном окне maingui (наш файл
# dtp_planet_editor.gui, перед редактором планеты). Оба окна во весь экран с началом в 0,0 (в игре и в UIOD) — координаты те же.
# 11.3: окно «maingui» — из main.gui в dtp_planet_editor.gui (вместе с переменными файла), в его конец — редактор планеты.
# Имя файла раньше «main.gui» по алфавиту: если main.gui подменит другой мод (например UIOD без патча), победит его окно — ничего не сломается.
# 11.7: если окно maingui объявил другой файл (другой мод) — переносится из него, а редактор кладётся в «<имя>_dtp.gui» (читается сразу после).
def _split_maingui():
    own = gui_owner("maingui", "main.gui")
    pth = os.path.join(OUT, "interface", own)
    src = read_gui(pth if own in GUI_TARGETS else os.path.join(VI, own))     # из сборки — только если файл уже изменён в этом запуске
    tw = top_windows(src).get("maingui")
    assert tw, "%s: нет окна maingui" % own
    st = src.rindex("\n", 0, tw[0]); i = tw[1] + 1
    blk = src[st:i]
    rest = src[:st] + src[i:]
    vars_ = re.findall(r"(?m)^(?:\t| {1,4})@\w+\s*=\s*[^\n]+$", src[:st])
    head = "guiTypes = {\n" + "\n".join(vars_) + "\n"
    pe = head + blk + "\n}\n"
    end = end_of_window(pe, "maingui")
    ins = ("\t\t### DEBUG TOOLPACK (DTP) — значок и панель (11.6.6: раньше — в окне флага maingui_flag)\n" + "\n".join(l.lstrip("\t") for l in pretty(dtp_root).splitlines()) + "\n"
           + ("" if DTP_WIN else
           "\t\t### DEBUG TOOLPACK (DTP) — редактор держав и вида (11.6.7: раньше — в нижней панели maingui_bottombar)\n" + "\n".join(l.lstrip("\t") for l in pretty(dtp_editor).splitlines()) + "\n"
           "\t\t### DEBUG TOOLPACK (DTP) — редактор планеты и системы\n" + "\n".join(l.lstrip("\t") for l in pretty(dtp_peditor).splitlines()) + "\n"))
    pef = "dtp_planet_editor.gui" if own == "main.gui" else own[:-4] + "_dtp.gui"
    w("interface/" + own, rest)
    w("interface/" + pef, pe[:end] + ins + pe[end:])
    for f in (own, pef):
        if f not in GUI_TARGETS: GUI_TARGETS.append(f)
    GUI_REPORT.append("%s → окно maingui перенесено в %s (+ панель DTP, редакторы держав и планеты)" % (own, pef))
_split_maingui()
if DTP_WIN:      # 11.9: окна редакторов — свой файл (игра создаёт их только при открытии события)
    # 12.0: окна редакторов — по файлу на редактор (на 4.6 общий файл перерос 3,5 МБ, дальше не проверяли в игре)
    _WFILE = {"editor": "dtp_editor_windows.gui", "peditor": "dtp_planet_windows.gui"}
    for _where, _c in TABWIN.items():
        _parts = []
        _n = len(_c["tabs"]) + 1
        for _t, _, _ in _c["tabs"]:
            _parts.append(dtp_tab_option("dtp_%sopt_%d" % (_c["pref"], _t), 194, _c["step"], _c["bh"], SKIN.get("GFX_dtp_ednav", "GFX_dtp_ednav"), _c["ic"].get(_t)))
            _parts.append(dtp_tab_option("dtp_%sopt_%d_on" % (_c["pref"], _t), 194, _c["step"], _c["bh"], SKIN.get("GFX_dtp_ednav_on", "GFX_dtp_ednav_on"), _c["ic"].get(_t)))
        _parts.append(dtp_tab_option("dtp_%sopt_close" % _c["pref"], 194, _c["step"], _c["bh"], SKIN.get("GFX_dtp_btn_danger", "GFX_dtp_btn_danger")))
        _cnt = []
        for _t, _, _ in _c["tabs"]:
            _parts.append(dtp_window("dtp_%s_win_%d" % (_c["pref"], _t), _where, 14, 96, EW, EH, tab=_t, listsz=(194, _n * _c["step"] + 4)))
            _cnt.append(sum(1 for g in GUI if g["where"] == _where and tab_shows(g["key"], _where, _t)))
        print("окна вкладок %s: элементов на вкладку %s (всего в редакторе %d)" % (_where, _cnt, sum(1 for g in GUI if g["where"] == _where)))
    # 11.9.9: новое имя файла — старая копия dtp_windows.gui (в папке патча UIOD 11.9.x) не перекроет эти окна, а её окна просто не используются
        w("interface/" + _WFILE[_where], "guiTypes = {\n" + "\n".join(_parts) + "\n}\n")
        if _WFILE[_where] not in GUI_TARGETS: GUI_TARGETS.append(_WFILE[_where])
# 11.1.1: в UIOD картинка планеты рисуется поверх полосы, вставленной сразу после фона, — полосу кладём в конец окна (поверх всего)
# 12.0: полоса — в конец окна и без UIOD (раньше — сразу после фона, и боковые панели окна планеты, например «Сведения о мире», её перекрывали)
inject("planet_view.gui", None, planet_strip, "\t\t", "planet_view", modded_end=True)
if MAP_ICONS:
    _mif = {}
    for ic in MAP_ICONS: _mif.setdefault(gui_owner(ic, "mapicons.gui"), []).append(ic)
    for _f, _ics in _mif.items():
        _mi = read_gui(os.path.join(VI, _f))
        for ic in _ics:
            els = [gui_el(g) for g in GUI if g["where"] == "map:" + ic]
            end = end_of_window(_mi, ic); assert end, ic
            _mi = _mi[:end] + "\t\t### DEBUG TOOLPACK (DTP)\n" + "\n".join("\t\t" + l for l in pretty("\n".join(els)).splitlines()) + "\n" + _mi[end:]
        w("interface/" + _f, _mi); GUI_TARGETS.append(_f)
# UIOD не меняет main_bottom.gui, а переопределяет окно maingui_bottombar своим файлом Ω_uiod_main_bottom.gui (читается позже) —
# с UIOD редактор встраивается в его файл, иначе окно UIOD перекрыло бы наше (11.7: этот файл находит gui_owner)
# 11.6.7: редактор держав — тоже в главном окне maingui (наш файл dtp_planet_editor.gui), а не в нижней панели: нижнюю панель
# заново объявляют многие моды (UIOD, SpeedDial, Gigastructures, Playable Kaiser…), и редактор пропадал без патча. Предела ~1 МБ на файл
# нет (тест 05.11: 3,6 МБ читаются целиком), поэтому всё DTP главного экрана — в одном окне. Нижняя панель (main_bottom.gui) больше не трогается.
for _old in ("interface/main_bottom.gui",):
    if os.path.exists(os.path.join(OUT, _old)): os.remove(os.path.join(OUT, _old))       # файл из прошлых версий
inject("starbase_view.gui", None, starbase_strip, "\t\t", "starbase_view")     # окно станции: в конец корневого контейнера (поверх содержимого)
inject("fleet_view.gui", None, fleet_strip, "\t\t", "fleet_view")     # 12.0: тоже в конец окна — поверх всего
print("встраивание в окна игры: " + "; ".join(GUI_REPORT))
# 10.8.0: каждая кнопка с подтверждением должна сбрасываться dtp_disarm (иначе бар «ПОДТВЕРДИТЬ» висит — так было у Цетаны и Хана)
assert not (ARMS_USED - set(ARMS)), "кнопки с подтверждением не сбрасываются dtp_disarm: %s" % sorted(ARMS_USED - set(ARMS))
HDR = "# Debug Toolpack %s - generated by tools/gen3.py. Edit the generator, not this file.\n" % VERSION      # 11.8.2: только ASCII (без BOM кириллица в файлах скрипта — лишний риск «Failed conversion of utf8 string»)
# (Раньше считали, что игра читает из файла не больше ~1 МБ — неверно: проверено тестом 05.11 (4.5.3): окна, события, эффекты и условия по 3,6 МБ читаются целиком. Вероятно, тогда
# игра споткнулась на ошибке в одной кнопке и бросила остаток файла — поэтому файлы кнопок по-прежнему небольшие.)
# Кнопки раскладываются по файлам до ~120 КБ: если игра споткнётся на одной кнопке, она теряет только хвост своего файла.
# 11.5.1: ЭФФЕКТЫ КНОПОК — В СОБЫТИЯХ. Замер (11.5, тест «пустые скрипты»): игра подставляет каждый общий эффект
# (dtp_load, журнал, цели игрока…) копией на каждом месте вызова — 9 651 кнопка × ~30 КБ ≈ 200 МБ скрипта и ~9 ГБ памяти.
# Теперь кнопка окна DTP/редакторов только запоминает номер действия и вызывает скрытое событие; общая часть
# (номер игрока, цели, загрузка, сброс подтверждения, журнал, цель редактора) записана в каждом событии ОДИН раз,
# а «тело» каждой кнопки — один раз в своём событии (по 100 действий на событие).
import optimize as _opt0
_WHERE = {g["key"]: g["where"] for g in GUI}
_DISP_N, _DISP_EV, _DISP_BODIES, _DISP_SZ, _DISP_SEEN = 0, [], {}, [0, 0, 30000], {}
_PRO_INIT = {"dtp_pidx_ensure", "dtp_init_targets", "dtp_host_check"}
def _is_init_from(n):
    return n[0] == "from" and isinstance(n[2], list) and n[2] and all(c[0] in _PRO_INIT and c[2] == "yes" for c in n[2])
def _strip_body(nodes, top=True, st=None):
    """Убирает из тела общую часть (она в событии) и заменяет записи журнала переменными."""
    out = []
    for n in nodes:
        k, op, v = n
        if k in ("dtp_load", "dtp_sp_load") and v == "yes": continue
        if _is_init_from(n): continue
        if k == "from" and isinstance(v, list) and len(v) == 1 and v[0][0] == "dtp_vsync": continue
        if k == "dtp_disarm" and v == "yes" and top and not st.get("keep"):   # сброс подтверждения — в начале события
            st["dis"] = True; continue
        if k in ("dtp_result", "dtp_deny", "dtp_fail", "dtp_log") and isinstance(v, list):
            a = {c[0]: c[2] for c in v}
            res = {"dtp_result": "1", "dtp_deny": "0", "dtp_fail": "2"}.get(k, a.get("RES"))
            out.append(["from", "=", [["set_variable", "=", [["which", "=", "dtp_rc"], ["value", "=", a["CODE"]]]],
                                      ["set_variable", "=", [["which", "=", "dtp_rr"], ["value", "=", res]]]]])
            continue
        if k == "hidden_effect" and isinstance(v, list):
            inner = _strip_body(v, top, st)
            if inner: out.append([k, op, inner])
            continue
        if isinstance(v, list) and k not in ("limit",):
            out.append([k, op, _strip_body(v, False, st)])
        else:
            out.append(n)
    return out
_NEW_BTN = []
for _b in BTN:
    _key = re.match(r"(\w+) = \{", _b).group(1)
    _tree = _opt0.parse(_b)[0]
    _eff = [sec for sec in _tree[2] if sec[0] == "effect"]
    if _WHERE.get(_key) not in ("main", "editor", "peditor") or not _eff or not _eff[0][2]:
        _NEW_BTN.append(_b); continue
    _txt0 = _opt0.ser(_eff[0][2])
    _st = {"dis": False}
    _body = _strip_body(_eff[0][2], True, _st)
    _bt = _opt0.ser(_body)
    _dpos, _apos = _txt0.find("dtp_disarm = yes"), _txt0.find("dtp_arm_")
    if _st["dis"] and _apos != -1 and _apos < _dpos:          # флаг подтверждения читается ДО сброса — оставить сброс в теле
        _st = {"dis": False, "keep": True}
        _bt = _opt0.ser(_strip_body(_eff[0][2], True, _st))
    # 11.7.2: одинаковые действия — один номер. Рамка «есть у A» и красная метка поверх карточки делают то же, что карточка,
    # и раньше каждая получала свою копию тела в событиях (×2–3 на каждую из ~2 700 карточек)
    _dk = (_bt, _st["dis"]) if not os.environ.get("DTP_NODEDUP") else object()   # DTP_NODEDUP=1 — замер памяти без объединения
    if _dk in _DISP_SEEN:
        _an = _DISP_SEEN[_dk]
    else:
        _DISP_N += 1; _an = _DISP_SEEN[_dk] = _DISP_N
        if _DISP_N == 1 or _DISP_SZ[0] + len(_bt) > 250000 or _DISP_SZ[1] >= 100:   # событие — до ~100 действий и ~250 КБ
            _DISP_SZ[:] = [0, 0, 30000 + len(_DISP_BODIES)]
        _ev = _DISP_SZ[2]; _DISP_SZ[0] += len(_bt); _DISP_SZ[1] += 1
        _DISP_BODIES.setdefault(_ev, []).append((_DISP_N, _bt))
    _eff[0][2][:] = [["hidden_effect", "=", [["from", "=", [["set_variable", "=", [["which", "=", "dtp_act"], ["value", "=", str(_an)]]],   # 11.5.4: скрыто от подсказки
                                    ["set_variable", "=", [["which", "=", "dtp_dis"], ["value", "=", "1" if _st["dis"] else "0"]]],
                                    ["country_event", "=", [["id", "=", "dtp.29999"]]]]]]]]
    _NEW_BTN.append(_opt0.ser([_tree]))
BTN = _NEW_BTN
def _log_vars():
    t = log_effect()
    t = t[t.index("{") + 1:t.rindex("}")]
    return t.replace("$CODE$", "dtp_rc").replace("$RES$", "dtp_rr").replace('log = "DTP | code dtp_rc | result dtp_rr"', 'log = "DTP | code [From.dtp_rc] | result [From.dtp_rr]"')
_LOGV = _log_vars()
# 11.7.4: обвязка действия (права, наличие целей, итог) — один раз на событие, а не в каждом действии.
# Замер 05.11 (главное меню): события DTP ≈ 350 МБ памяти; у типичного действия обвязка — около половины текста.
# Действие из act(): «если права → [если цели есть → тело, итог 1; иначе итог 2]; иначе итог 0» разбирается на
# (права, цели, код, тело). В событии: (1) по номеру действия — код и номер сочетания «права+цели»; (2) одна общая
# проверка сочетания → dtp_ok (0 нет прав, 1 можно, 2 нет цели); (3) тело по номеру действия, только при dtp_ok = 1.
def _is_res(n, rr):
    return (n[0] == "from" and isinstance(n[2], list) and len(n[2]) == 2 and n[2][0][0] == "set_variable" and n[2][1][0] == "set_variable"
            and _opt0.ser([n[2][0]], True) == _opt0.ser([["set_variable", "=", [["which", "=", "dtp_rc"], n[2][0][2][1]]]], True)
            and _opt0.ser([n[2][1]], True) == _opt0.ser([["set_variable", "=", [["which", "=", "dtp_rr"], ["value", "=", rr]]]], True))
def _res_code(n):
    return n[2][0][2][1][2]
def _canon(bt):
    """(P, цели, код, тело) или None, если действие не по образцу act()."""
    try: nodes = _opt0.parse(bt)
    except Exception: return None
    while len(nodes) == 1 and nodes[0][0] == "hidden_effect" and isinstance(nodes[0][2], list): nodes = nodes[0][2]   # обёртка кнопки
    if len(nodes) != 2 or nodes[0][0] != "if" or nodes[1][0] != "else" or not isinstance(nodes[0][2], list): return None
    a, b = nodes
    if not a[2] or a[2][0][0] != "limit" or len(a[2][0][2]) != 1: return None
    f = a[2][0][2][0]
    if f[0] != "from" or not isinstance(f[2], list) or len(f[2]) != 1 or f[2][0][0] != "dtp_has_perm" or not isinstance(f[2][0][2], list): return None
    P = {c[0]: c[2] for c in f[2][0][2]}.get("P")
    if not P or not isinstance(b[2], list) or len(b[2]) != 1 or not _is_res(b[2][0], "0"): return None
    code = _res_code(b[2][0]); rest = a[2][1:]
    if len(rest) == 2 and rest[0][0] == "if" and rest[1][0] == "else" and isinstance(rest[0][2], list) and rest[0][2] and rest[0][2][0][0] == "limit" \
            and isinstance(rest[1][2], list) and len(rest[1][2]) == 1 and _is_res(rest[1][2][0], "2") and _res_code(rest[1][2][0]) == code:
        lim = rest[0][2][0][2]
        if not lim or not all(x[0] == "exists" and isinstance(x[2], str) for x in lim): return None
        used = tuple(x[2] for x in lim); body = rest[0][2][1:]
    else:
        used, body = (), rest
    if not body or not _is_res(body[-1], "1") or _res_code(body[-1]) != code: return None
    flat = []
    for n in body[:-1]:                      # события скрыты — hidden_effect в теле не нужен
        if n[0] == "hidden_effect" and isinstance(n[2], list): flat.extend(n[2])
        else: flat.append(n)
    return P, used, code, _opt0.ser(flat), _opt0.ser([body[-1]])
_DISP_STAT = [0, 0]
def _chain(items):
    return "\n".join(B("if" if i == 0 else "else_if", c, *e) for i, (c, e) in enumerate(items))
for _ev, _items in sorted(_DISP_BODIES.items()):
    _can, _raw, _combo = [], [], {}
    for n, bt in _items:
        c = _canon(bt or "")
        if c: _can.append((n,) + c); _DISP_STAT[0] += 1
        else: _raw.append((n, bt)); _DISP_STAT[1] += 1
    _parts = []
    if _can:
        for n, P, used, code, body, res in _can: _combo.setdefault((P, used), len(_combo) + 1)
        # заголовок: подряд идущие номера с одним кодом и сочетанием — одним диапазоном
        _runs = []
        for n, P, used, code, body, res in _can:
            k_ = (code, _combo[(P, used)])
            if _runs and _runs[-1][2] == k_ and _runs[-1][1] == n - 1: _runs[-1][1] = n
            else: _runs.append([n, n, k_])
        _parts.append(_chain([(B("limit", B("from", chk("dtp_act", a_)) if a_ == b_ else B("from", chk("dtp_act", a_, ">="), chk("dtp_act", b_, "<="))),
                               [B("from", setv("dtp_rc0", k_[0]), setv("dtp_rc", k_[0]), setv("dtp_rk", k_[1]))]) for a_, b_, k_ in _runs]))
        _chk_items = []
        for (P, used), K in sorted(_combo.items(), key=lambda x: x[1]):
            ok = (B("if", B("limit", *["exists = %s" % u for u in used]), B("from", setv("dtp_ok", 1))) + "\n" + B("else", B("from", setv("dtp_ok", 2)))) if used \
                 else B("from", setv("dtp_ok", 1))
            _chk_items.append((B("limit", B("from", chk("dtp_rk", K), "dtp_has_perm = { P = %s }" % P)), [ok]))
        _parts.append(B("if", B("limit", B("from", chk("dtp_rk", 0, ">"))), B("from", setv("dtp_ok", 0)), _chain(_chk_items),
                        B("if", B("limit", B("from", chk("dtp_ok", 0))), B("from", setv("dtp_rr", 0))),
                        B("if", B("limit", B("from", chk("dtp_ok", 2))), B("from", setv("dtp_rr", 2)))))
        _parts.append(B("if", B("limit", B("from", chk("dtp_rk", 0, ">"), chk("dtp_ok", 1))),
                        _chain([(B("limit", B("from", chk("dtp_act", n))), [body]) for n, P, used, code, body, res in _can]),
                        B("from", "set_variable = { which = dtp_rc value = dtp_rc0 }", setv("dtp_rr", 1))))     # итог «готово» — после тела, как раньше
    if _raw:
        _parts.append(_chain([(B("limit", B("from", chk("dtp_act", n))), [bt or ""]) for n, bt in _raw]))
    _sw = "\n".join(_parts)
    _DISP_EV.append(B("country_event", "id = dtp.%d" % _ev, "hide_window = yes", "is_triggered_only = yes", B("immediate",
        B("from", "dtp_pidx_ensure = yes", "dtp_init_targets = yes", "dtp_host_check = yes", setv("dtp_rr", -1), setv("dtp_rk", 0)),
        "dtp_load = yes", "dtp_sp_load = yes",
        *[B("if", B("limit", "exists = event_target:dtp_%s" % _l), "set_country_flag = dtp_ok_%s" % _f) + "\n" + B("else", "remove_country_flag = dtp_ok_%s" % _f)
          for _l, _f in (("t", "tc"), ("r", "rcp"), ("p", "tp"), ("f", "tf"))],
        B("if", B("limit", B("from", chk("dtp_dis", 1))), "dtp_disarm = yes"),
        _sw,
        B("from", "dtp_vsync = yes"),
        B("if", B("limit", B("from", chk("dtp_rr", -1, ">"))), _LOGV))))
# 11.5.2: маршрутизатор. FROM события = ROOT места вызова; у кнопки, нажатой при открытом окне планеты, ROOT — планета
# (error.log 01.11: «Wrong scope … Current Scope: planet»). Поэтому кнопка вызывает dtp.29999 (его ROOT — игрок), а уже он
# вызывает нужное событие: у того и ROOT, и FROM — игрок, как у прежних кнопок.
_rt, _prev = [], 0
for _ev, _items in sorted(_DISP_BODIES.items()):
    _hi = _items[-1][0]
    _rt.append(B("if" if not _rt else "else_if", B("limit", chk("dtp_act", _hi, "<=")), "country_event = { id = dtp.%d }" % _ev))
_DISP_EV.insert(0, B("country_event", "id = dtp.29999", "hide_window = yes", "is_triggered_only = yes", B("immediate", *_rt)))
print("кнопки → события: действий %d (по образцу act — %d, прочих %d), событий %d" % (_DISP_N, _DISP_STAT[0], _DISP_STAT[1], len(_DISP_EV)))
# 11.5 (а): условия редакторов. Раньше каждое условие «у выбранной планеты/державы/вида есть X» было вызовом с параметром
# (dtp_tpx = { T = X }), а игра при загрузке разворачивает КАЖДЫЙ такой вызов в 16 копий (по копии на номер игрока) —
# десятки мегабайт скрипта. Теперь у открытого редактора одна общая цель (dtp_pv — планета, dtp_ev — держава, dtp_evs — вид):
# её выставляет dtp_vsync после каждого нажатия игроком, у которого редактор открыт. Каждый редактор одновременно открыт
# только у одного игрока (открывший закрывает его у остальных).
_PVX = {"tpx": "dtp_pv", "tcx": "dtp_ev", "spx": "dtp_evs", "lvx": "dtp_lv"}
def _rw_ed(s_):
    return re.sub(r"dtp_(tpx|tcx|spx|lvx) = \{\s*T = (\w+)\s*\}", lambda m: "AND = { exists = event_target:%s event_target:%s = { %s = yes } }" % (_PVX[m.group(1)], _PVX[m.group(1)], m.group(2)), s_)
def _lock(s_):
    for _f in ("dtp_pe_open", "dtp_ed_open"):
        s_ = s_.replace("set_country_flag = %s" % _f, B("every_country", B("limit", "has_country_flag = %s" % _f), "remove_country_flag = %s" % _f) + "\nset_country_flag = %s" % _f)
    return s_
# 11.5.2: «выбрана ли держава/планета/флот/получатель» в подсказках кнопок — флаг игрока (ставится при каждом нажатии и при выборе цели),
# а не перебор 16 номеров игроков в каждой кнопке
BTN = [re.sub(r"\bdtp_has_(tc|rcp|tp|tf) = yes", lambda m: "from = { has_country_flag = dtp_ok_%s }" % m.group(1), b) for b in BTN]
BTN = [_lock(_rw_ed(b)) for b in BTN]
_DISP_EV = [_lock(_rw_ed(e)) for e in _DISP_EV]
TRG = [t for t in TRG if not re.match(r"dtp_(tpx|tcx|spx|lvx) = \{", t)]
def _vs_chain(fn):
    return "\n".join(B("if" if k == 1 else "else_if", B("limit", chk("dtp_pidx", k)), fn(k)) for k in range(1, MAXP + 1))
EFF.append(B("dtp_vsync",                                   # область — страна игрока, нажавшего кнопку
    B("if", B("limit", "has_country_flag = dtp_pe_open"), _vs_chain(lambda k:
        B("if", B("limit", "exists = event_target:dtp_tp_%d" % k), B("event_target:dtp_tp_%d" % k, "save_global_event_target_as = dtp_pv")) + "\n" +
        B("else_if", B("limit", "exists = event_target:dtp_pv"), "clear_global_event_target = dtp_pv")), "set_global_flag = dtp_pv_on"),
    B("if", B("limit", "has_country_flag = dtp_ed_open"), _vs_chain(lambda k:
        B("if", B("limit", "exists = event_target:dtp_tc_%d" % k), B("event_target:dtp_tc_%d" % k, "save_global_event_target_as = dtp_ev")) + "\n" +
        B("else_if", B("limit", "exists = event_target:dtp_ev"), "clear_global_event_target = dtp_ev") + "\n" +
        B("if", B("limit", "exists = event_target:dtp_tsp_%d" % k), B("event_target:dtp_tsp_%d" % k, "save_global_event_target_as = dtp_evs")) + "\n" +
        B("else_if", B("limit", "exists = event_target:dtp_tc_%d" % k), B("event_target:dtp_tc_%d" % k, B("owner_species", "save_global_event_target_as = dtp_evs"))) + "\n" +
        B("else_if", B("limit", "exists = event_target:dtp_evs"), "clear_global_event_target = dtp_evs")),
      # 11.7: лидер в редакторе (dtp_lv) — только лидер державы A; сменили A или лидер погиб/ушёл — выбор сбрасывается
      B("if", B("limit", "exists = event_target:dtp_lv", B("OR", "NOT = { exists = event_target:dtp_ev }",
                                                             B("event_target:dtp_lv", "NOT = { exists = owner }"),
                                                             B("event_target:dtp_lv", B("owner", "NOT = { is_same_value = event_target:dtp_ev }")))),
        "clear_global_event_target = dtp_lv"))))
# 11.5 (б): вызовы с постоянными параметрами (dtp_has_perm = { P = state }, dtp_result = { CODE = 65 } …) — тоже разворачивались
# игрой на каждом месте вызова (dtp_result внутри ещё и dtp_log на 4 КБ). Теперь для каждого набора значений — своё готовое
# определение без параметров (разбирается один раз), вызов — «dwXXXXXX = yes». Исходные определения остаются.
def _materialize():
    global BTN
    made = {}
    for _it in range(8):
        pdefs = {}
        for _lst in (TRG, EFF):
            for _i, _d in enumerate(_lst):
                _m = re.match(r"(\w+) = \{\n", _d)
                if _m and "$" in _d and _d.endswith("\n}"): pdefs[_m.group(1)] = (_lst is TRG, _d[_m.end():-2])
        if not pdefs: break
        rx = re.compile(r"(?<![\w:.$])(%s) = \{\s*((?:[A-Z][A-Z_]* = [^\s{}$\"]+\s+)+)\}" % "|".join(map(re.escape, sorted(pdefs, key=len, reverse=True))))
        new = []
        def rep(m):
            nm, args = m.group(1), dict(re.findall(r"([A-Z][A-Z_]*) = (\S+)", m.group(2)))
            key = nm + "|" + "|".join("%s=%s" % kv for kv in sorted(args.items()))
            if key not in made:
                body = re.sub(r"\$(\w+)\|([^$]*)\$", lambda q: args.get(q.group(1), q.group(2)), pdefs[nm][1])
                body = re.sub(r"\$(\w+)\$", lambda q: args.get(q.group(1), q.group(0)), body)
                if "$" in body: return m.group(0)
                h, sn = zlib.crc32(key.encode()), None
                while sn is None or sn in _MAT_NAMES:
                    n_, r_ = h % 36 ** 6, ""
                    for _ in range(6): n_, d_ = divmod(n_, 36); r_ = "0123456789abcdefghijklmnopqrstuvwxyz"[d_] + r_
                    sn, h = "dw" + r_, h + 1
                _MAT_NAMES.add(sn); made[key] = sn
                new.append((pdefs[nm][0], B(sn, body)))
            return made[key] + " = yes"
        TRG[:] = [rx.sub(rep, t) for t in TRG]; EFF[:] = [rx.sub(rep, e) for e in EFF]
        BTN = [rx.sub(rep, b) for b in BTN]
        for _istrg, _d in new: (TRG if _istrg else EFF).append(rx.sub(rep, _d))
        if not new: break
    return made
_MAT_NAMES = set()
_mat = _materialize()
print("вызовы с параметрами → готовые определения: %d" % len(_mat))
# 11.5: общие куски кнопок → общие scripted_triggers/effects без параметров (см. optimize.py)
import optimize as _opt
_EDEF = {}
for _e in EFF:
    _m = re.match(r"(\w+) = \{", _e)
    if _m: _EDEF[_m.group(1)] = set(re.findall(r"(?<![:\w])(\w+)\s*=\s*(?:yes|\{)", _e[_m.end():]))
_DCACHE = {}
def _edepth_name(n, seen=()):
    if n in _DCACHE: return _DCACHE[n]
    if n in seen: return 0
    d = 1 + max([_edepth_name(c, seen + (n,)) for c in _EDEF.get(n, ()) if c in _EDEF] or [0])
    _DCACHE[n] = d; return d
def _edepth(text):
    return max([_edepth_name(c) for c in re.findall(r"(?<![:\w])(\w+)\s*=\s*(?:yes|\{)", text) if c in _EDEF] or [0])
_nb0 = sum(len(b) for b in BTN)
BTN, _itrg, _ieff = _opt.intern(BTN, _edepth)
TRG.extend(_itrg); EFF.extend(_ieff)
# 11.7.3: замер в главном меню — 3075 мелких общих эффектов (11.7.2) стоили ~1,5 ГБ памяти (4 → 5,5 ГБ); без них 3,8 ГБ.
# Каждое определение scripted_effect игре обходится очень дорого, поэтому новых общих эффектов почти не должно появляться.
# замеры памяти: DTP_DUMMY_T=N / DTP_DUMMY_E=N — N неиспользуемых определений (цена одного определения)
for _i in range(int(os.environ.get("DTP_DUMMY_T", "0"))):
    TRG.append(B("dtp_dummy_t%d" % _i, B("from", "check_variable = { which = dtp_act value = %d }" % _i, "has_country_flag = dtp_dummy")))
for _i in range(int(os.environ.get("DTP_DUMMY_E", "0"))):
    EFF.append(B("dtp_dummy_e%d" % _i, B("from", "set_variable = { which = dtp_act value = %d }" % _i, "set_variable = { which = dtp_dis value = 1 }", "country_event = { id = dtp.29999 }")))
if len(_ieff) > 50:
    print("!! ВНИМАНИЕ: общих эффектов %d (норма — единицы): каждое определение scripted_effect стоит игре много памяти" % len(_ieff))
print("общие куски: условий %d, эффектов %d · кнопки %d → %d КБ" % (len(_itrg), len(_ieff), _nb0 // 1024, sum(len(b) for b in BTN) // 1024))
# замеры памяти: DTP_DUMMY_B=N — N неиспользуемых кнопок; DTP_DUMMY_BIG=1 — каждая ~2 КБ (как три настоящие), иначе крошечная
for _i in range(int(os.environ.get("DTP_DUMMY_B", "0"))):
    if os.environ.get("DTP_DUMMY_BIG"):
        _chk = "\n".join(B("check_variable", "which = dtp_ed%s" % w_, "value = %d" % (_i % 97 + j_)) for j_, w_ in enumerate(("tab", "cat", "pg")))
        BTN.append(B("dtp_dummy_b%d" % _i, B("potential", B("from", "has_country_flag = dtp_ed_open", _chk), B("AND", "exists = event_target:dtp_ev", B("event_target:dtp_ev", "has_country_flag = dtp_dummy_%d" % _i))),
                     B("allow", B("custom_tooltip", "fail_text = dtp_need_tc", B("from", B("OR", "has_country_flag = dtp_host", B("AND", "is_ai = no", "has_country_flag = dtp_perm_state")))),
                       B("custom_tooltip", "fail_text = dtp_need_tc", B("from", "has_country_flag = dtp_ok_tc")), B("custom_tooltip", "fail_text = dtp_need_tc", B("from", _chk))),
                     B("effect", B("hidden_effect", B("from", "set_variable = { which = dtp_act value = %d }" % _i, "set_variable = { which = dtp_dis value = 1 }",
                                                      "country_event = { id = dtp.29999 }"), B("from", _chk.replace("check_variable", "set_variable"))))))
    else:
        BTN.append(B("dtp_dummy_b%d" % _i, B("potential", "always = no")))
_parts, _cur, _sz = [], [], 0
for _b in BTN:
    _t = pretty(_b) + "\n"
    if _cur and _sz + len(_t.encode()) > 120000:
        _parts.append(_cur); _cur, _sz = [], 0
    _cur.append(_t); _sz += len(_t.encode())
_parts.append(_cur)
for _old in glob.glob(os.path.join(OUT, "common/button_effects/dtp_buttons_*.txt")):   # 11.2.10: старые части (их могло быть больше) — иначе кнопки дважды
    os.remove(_old)
for _i, _c in enumerate(_parts, 1):
    w("common/button_effects/dtp_buttons_%02d.txt" % _i, HDR + "".join(_c))
# 11.3: скриптовые эффекты и условия — тоже частями до ~400 КБ (порядок сохраняется: части читаются по алфавиту)
def _wparts(folder, base, items, lim=400000):
    for _old in glob.glob(os.path.join(OUT, folder, base + "*.txt")): os.remove(_old)
    parts, cur, sz = [], [], 0
    for it in items:
        t = pretty(it) + "\n"
        if cur and sz + len(t.encode()) > lim: parts.append(cur); cur, sz = [], 0
        cur.append(t); sz += len(t.encode())
    parts.append(cur)
    for i, c in enumerate(parts, 1):
        w("%s/%s%s.txt" % (folder, base, "" if i == 1 else "_%02d" % i), HDR + "".join(c))      # первая часть — прежнее имя файла
_wparts("common/scripted_effects", "dtp_scripted_effects", EFF)
_wparts("common/scripted_triggers", "dtp_scripted_triggers", TRG)
if DEFTXT: w("common/scripted_loc/dtp_scripted_loc.txt", HDR + pretty("\n".join(DEFTXT)))
# 11.1.3: значки из файлов самой игры (этики, цивики, правление, черты) — растягиваются до размера элемента
# 12.1.6: значки ресурсов — свои копии по своему пути. Файл игры icons/resources/food.dds в игре доставался кнопкам
# чёрным силуэтом (игра использует этот файл и для своих нужд); со своей копией значок всегда цветной.
_VRES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vanilla_gfx", "resources")
def _gtex(tex):
    b = os.path.basename(tex)
    if tex.startswith("gfx/interface/icons/resources/") and os.path.isfile(os.path.join(_VRES, b)):
        os.makedirs(os.path.join(OUT, "gfx/interface/dtp/res"), exist_ok=True)
        shutil.copyfile(os.path.join(_VRES, b), os.path.join(OUT, "gfx/interface/dtp/res", b))
        return "gfx/interface/dtp/res/" + b
    return tex
w("interface/dtp_gameicons.gfx", HDR + "spriteTypes = {\n" + "\n".join(
    '\tcorneredTileSpriteType = {\n\t\tname = "%s"\n\t\ttextureFile = "%s"\n\t\tborderSize = { x = 0 y = 0 }\n\t\teffectFile = "gfx/FX/buttonstate_onlydisable.shader"\n\t}' % (spr, _gtex(tex)) for tex, spr in sorted(GAME_SPR.items())) + "\n}\n")
def _top_defs(s):
    """[(имя, текст)] определений верхнего уровня файла скриптов (комментарии со скобками не мешают)."""
    c = re.sub(r"#[^\n]*", lambda m: " " * len(m.group(0)), s); out = []; pos = 0
    rx = re.compile(r"(?m)^([A-Za-z_]\w*)\s*=\s*\{")
    while True:
        m = rx.search(c, pos)
        if not m: break
        j = c.index("{", m.start()) + 1; d = 1
        while d: d += {"{": 1, "}": -1}.get(c[j], 0); j += 1
        out.append((m.group(1), s[m.start():j])); pos = j
    return out
# 11.6.3: правила игры — не копия файла целиком. Тест в 4.5.3 (правило в файлах «!», «zz_», «￦~»): игра берёт правило из файла,
# который читает ПОСЛЕДНИМ, — как Merger of Rules и StarNet AI. Копия 00_rules.txt из 4.5.2 отменяла исправления 4.5.3
# (обитаемость вулканических планет, черта киборгов), поэтому в свой файл кладутся только изменённые DTP правила (16 из ~218).
# Имя «zz_…» читается после игры, но до «~…»/«￦~…» (StarNet, Merger of Rules): при пересечении побеждают они — их не ломаем.
_rv = dict(_top_defs(_rules)); _rm = _top_defs(RULES_FILE)
_rch = [(k, v) for k, v in _rm if _rv.get(k) != v]
assert 10 <= len(_rch) <= 40 and "can_declare_war" in dict(_rch), [k for k, v in _rch]
RULES_OUT = "common/game_rules/zz_dtp_rules.txt"
w(RULES_OUT, "# Debug Toolpack " + VERSION + ": only the game rules changed by Debug Toolpack (Game Master country type, war ban,\n"
  "# Game Master vision). The game uses the last loaded definition of a rule; every other rule stays as the game or other mods define it.\n\n"
  + "\n\n".join(v for k, v in _rch) + "\n")
if os.path.exists(os.path.join(OUT, "common/game_rules/00_rules.txt")): os.remove(os.path.join(OUT, "common/game_rules/00_rules.txt"))   # копия целого файла из старых версий
# 11.7: общие условия игры — НЕ копии файлов целиком. В 4.5.3 в 00_scripted_triggers.txt появились новые условия
# (притяжение этик, кратные звёзды, «Океанский рай»), а копия файла из 4.5.2 их стирала — error.log «cannot find».
# Игра берёт условие из файла, который читает ПОСЛЕДНИМ (проверено тестом в 4.5.3: «already exists, using the one at zzz_…»),
# поэтому в свой файл (читается после файлов игры) кладутся только изменённые условия; остальные остаются за игрой и модами.
_st = open(vc_file("scripted_triggers", "00_scripted_triggers.txt"), encoding="utf-8-sig").read()
_st_mod = [(k, v.replace("is_country_type = default", "OR = { is_country_type = default is_country_type = dtp_gamemaster }"))
           for k, v in _top_defs(_st) if "is_country_type = default" in v]
assert "is_regular_empire" in dict(_st_mod) and len(_st_mod) >= 10, len(_st_mod)
# 11.5.2: места раскопок видны только державам типа default — держава Гейм-мастера (dtp_gamemaster) их не видела
_sa = dict(_top_defs(open(vc_file("scripted_triggers", "02_scripted_triggers_archaeology.txt"), encoding="utf-8-sig").read()))["default_site_visible_trigger"]
_sa = re.sub(r"(default_site_visible_trigger = \{\s*)is_country_type = default", r"\1OR = { is_country_type = default is_country_type = dtp_gamemaster }", _sa, count=1)
assert "is_country_type = dtp_gamemaster" in _sa
GAME_TRIGGERS_FILE = "common/scripted_triggers/zz_dtp_game_triggers.txt"
w(GAME_TRIGGERS_FILE, "# Debug Toolpack " + VERSION + ": game scripted triggers where the Game Master country type (dtp_gamemaster)\n"
  "# counts as a regular empire, and dig sites are visible to it. Only these triggers are replaced (the game uses the last loaded\n"
  "# definition); every other game trigger stays as the game or other mods define it.\n\n" + "\n\n".join(v for k, v in _st_mod) + "\n\n" + _sa + "\n")
for _old in ("common/scripted_triggers/00_scripted_triggers.txt", "common/scripted_triggers/02_scripted_triggers_archaeology.txt"):
    if os.path.exists(os.path.join(OUT, _old)): os.remove(os.path.join(OUT, _old))    # копии целых файлов из старых версий
COMMON_TARGETS = {"scripted_triggers/00_scripted_triggers.txt": GAME_TRIGGERS_FILE, "scripted_triggers/02_scripted_triggers_archaeology.txt": GAME_TRIGGERS_FILE,
                  "game_rules/00_rules.txt": RULES_OUT}
# тип державы Гейм-мастера: копия обычного (default), «неигровой» как у угасших, без роста населения и без дипломатических войн
_ct = open(os.path.join(VC, "country_types", "00_country_types.txt"), encoding="utf-8-sig").read()
_m = re.search(r"(?m)^default = \{", _ct); _i, _d = _m.end(), 1
while _d: _d += {"{": 1, "}": -1}.get(_ct[_i], 0); _i += 1
_gm = "dtp_gamemaster" + _ct[_m.start() + len("default"):_i]
for _a, _b in (("playable = yes", "playable = no"), ("pop_growth = yes", "pop_growth = no"), ("counts_for_victory = yes", "counts_for_victory = no"), ("needs_survey = yes", "needs_survey = yes")):
    assert _gm.count("\t" + _a) == 1, _a; _gm = _gm.replace("\t" + _a, "\t" + _b, 1)
_ctv = "\n".join(sorted(set(v for v in re.findall(r"^@\w+ = .*$", _ct, re.M) if v.split()[0] in _gm)))
w("common/country_types/dtp_country_types.txt", "# Debug Toolpack " + VERSION + ": Game Master country type (copy of 'default', not playable like Fallen Empires)\n" + (_ctv + "\n\n" if _ctv else "") + _gm + "\n")
# закрытая этика: выбрать при создании нельзя, выдаётся только ролью Гейм-мастера
w("common/ethics/dtp_ethics.txt", "# Debug Toolpack " + VERSION + ": closed Game Master ethic (only via the Game Master role)\n" + pretty(B("ethic_dtp_gamemaster",
    "cost = 1", 'category = "hive"', "category_value = 1", "use_for_pops = no", B("playable", "always = no"),      # 0 игра не принимает (error.log 4.6: «Non-positive cost»)
    B("country_modifier", "intel_encryption_add = 5"), B("random_weight", "base = 0"))))
w("common/event_chains/dtp_event_chains.txt", HDR + pretty(B("dtp_marks_chain", 'icon = "gfx/interface/icons/situation_log/situation_log_quest.dds"',
    "picture = GFX_evt_dtp_events", "situation_log_category = developments")))
w("common/star_classes/dtp_marked_star_classes.txt", HDR + "# Копии классов звёзд игры 4.5.2 со значком «отмечено» (красное кольцо) для галактической карты.\n"
  "# spawn_odds = 0: при генерации галактики не выпадают. Свет, звезда, модификаторы — как у исходного класса.\n" + pretty("\n".join(MARKED_SC)))
MARKER_STATIC = ["dtp_gm_role = {\n" + "\n".join("\t%s = %s" % kv for kv in [
        ("country_physics_research_produces_mult", 999), ("country_society_research_produces_mult", 999), ("country_engineering_research_produces_mult", 999),
        ("country_energy_produces_mult", 999), ("country_minerals_produces_mult", 999), ("country_food_produces_mult", 999), ("country_alloys_produces_mult", 999),
        ("country_consumer_goods_produces_mult", 999), ("country_unity_produces_mult", 999), ("country_influence_produces_mult", 999),
        ("add_base_country_intel", 1000), ("intel_encryption_add", 1000), ("intel_decryption_add", 1000),
        ("planet_stability_add", 50), ("country_resource_max_add", 10000000), ("logistic_growth_mult", -1), ("planet_pop_assembly_mult", -1), ("bonus_pop_growth_mult", -1)]) + "\n}",
                 "dtp_marker_ship = {\n\tship_speed_mult = 5000\n\tship_interstellar_speed_mult = 5000\n\tship_base_speed_mult = 50\n\tship_windup_mult = -0.999\n\tship_cloaking_strength_add = 1000\n\tship_ftl_jumpdrive_range_mult = 1000\n\tship_jumpdrive_cooldown_mult = -0.999\n\tship_emergency_ftl_min_days_mult = -0.999\n\tship_evasion_add = 90\n}",
                 "dtp_beacon_ship = {\n\tship_cloaking_strength_add = 1000\n\tship_evasion_add = 90\n}",
                 "dtp_war_lock = {\n\ticon = \"gfx/interface/icons/modifiers/mod_war_economy_offensive.dds\"\n}",
                 "dtp_war_shield = {\n\ticon = \"gfx/interface/icons/modifiers/mod_war_economy_defensive.dds\"\n}",
                 "dtp_claimfree = {\n\tcountry_claim_influence_cost_mult = -1\n\tcountry_hostile_claim_influence_cost_mult = -1\n}"]
loc("dtp_claimfree", "Отметка претензией (Debug Toolpack)")
loc("dtp_war_lock", "Запрет войн ведущего")
loc("dtp_marker_ship", "Корабль-метка Debug Toolpack")
loc("dtp_marker_ship_desc", "Служебный корабль ведущего для отметки систем: маскировка 1000, очень высокая скорость.")
loc("dtp_marker_fleet", "Метка ведущего")
loc("dtp_marker_ship_name", "Метка DTP")
loc("dtp_beacon_fleet", "● Отмечено")
loc("dtp_mark_mega", "§R●  ОТМЕЧЕНО§!")
loc("dtp_mark_mega_name", "§R●  ОТМЕЧЕНО§!")
loc("dtp_mark_mega_MEGASTRUCTURE_DETAILS", "Метка ведущего партии (Debug Toolpack). Ничего не делает.")
loc("dtp_mark_mega_DESC", "Метка ведущего партии (Debug Toolpack): система отмечена. Ничего не делает, снимается кнопкой мода.")
w("common/megastructures/dtp_mark_megastructure.txt", "# Debug Toolpack " + VERSION + ": red map marker over a marked system (invisible model, only the galaxy map label)\n" + pretty(B("dtp_mark_mega",
    'entity = "invisible_turret_entity"', 'portrait = "GFX_megastructure_construction_background"', "show_in_outliner = no",
    "place_entity_on_planet_plane = no", B("potential", "always = no"), B("possible", "always = no"))))
loc("dtp_beacon_ship", "Маяк DTP")
loc("dtp_beacon_ship_desc", "Маяк отметки ведущего: маскировка 1000 — виден только ХОСТу.")
loc("DTP_Marker", "Метка DTP")
w("common/global_ship_designs/dtp_marker_design.txt", "# Debug Toolpack " + VERSION + ": generated by tools/gen3.py\n# 10.8.5: marker ship of the game master (science hull, psi jump drive, psi cloak)\n" + pretty(B("ship_design", 'name = "DTP_Marker"', "ship_size = science",
    B("section", 'template = "DEFAULT_SCIENCESHIP_SECTION"', 'slot = "mid"'),
    'required_component = "SHIP_THRUSTER_4"', 'required_component = "SENSOR_1"', 'required_component = "PSI_JUMP_DRIVE_1"', 'required_component = "SCIENCE_CLOAKING_PSI"')))
loc("dtp_war_lock_desc", "Ведущий партии запретил этой державе объявлять войну (Debug Toolpack, жёсткий режим). Кнопка «Объявить войну» недоступна, пока действует запрет; модификатор снимется сам, когда запрет закончится или ведущий его снимет.")
loc("dtp_war_shield", "Защита ведущего")
loc("dtp_war_shield_desc", "Ведущий партии взял эту державу под защиту (Debug Toolpack, жёсткий режим): игроки не могут объявить ей войну, пока действует защита.")
loc("dtp_claimfree_desc", "Пока включён режим отметки претензией, претензии ведущего бесплатны: каждая сразу превращается в отметку системы и убирается.")
w("common/static_modifiers/dtp_static_modifiers.txt", HDR + pretty("\n".join(UMOD_STATIC + INC_STATIC + MARKER_STATIC)))
w("common/system_tooltips/dtp_system_tooltips.txt", HDR + "# root = система, from = смотрящий игрок\n" + pretty(B("dtp_marked_tooltip", B("custom_tooltip", "success_text = dtp_marked_tt", "has_star_flag = dtp_marked"))))
loc("dtp_marked_tt", "§R●§! Отмечено в Debug Toolpack")
w("common/global_ship_designs/dtp_prebuilt_designs.txt", HDR + "".join(v["text"] + "\n" for v in {FPRE[k]["name"]: FPRE[k] for c, k in FTYPES if k in FPRE}.values()))
w("common/opinion_modifiers/dtp_opinion_modifiers.txt", HDR + "dtp_opinion_good = {\n\topinion = { base = 100 }\n\tdecay = { base = 1 }\n}\ndtp_opinion_bad = {\n\topinion = { base = -100 }\n\tdecay = { base = 1 }\n}\n")
loc("dtp_opinion_good", "Toolpack: улучшение отношений"); loc("dtp_opinion_bad", "Toolpack: ухудшение отношений")
w("events/dtp_events.txt", HDR + "namespace = dtp\n\n" + pretty("\n".join(EVENTS)))
w("common/on_actions/dtp_on_actions.txt", HDR + "on_game_start = {\n\tevents = {\n\t\tdtp.1250\n\t}\n}\non_war_beginning = {\n\tevents = {\n\t\tdtp.1201\n\t}\n}\non_monthly_pulse = {\n\tevents = {\n\t\tdtp.1207\n\t}\n}\non_entering_system_fleet = {\n\tevents = {\n\t\tdtp.1280\n\t}\n}\n")
# 9.4: запрет блокирует саму кнопку «Объявить войну». Игровой файл дипломатических действий копируется целиком
# (тот же путь — заменяет оригинал) и в action_declare_war → possible дописываются проверки правил партии.
loc("dtp_note_humans", "§Y● Только живые игроки§! §g— державы ИИ не затрагиваются.§!")
loc("dtp_note_pvp", "§Y● Только между живыми игроками§! §g— войны с ИИ и между ИИ идут как обычно.§!")
loc("dtp_gm_nowar", "§RЭто держава Гейм-мастера:§! ей нельзя объявить войну (Debug Toolpack).")
loc("dtp_gm_noclose", "§RЭто держава Гейм-мастера:§! закрывать для неё границы нельзя (Debug Toolpack).")
loc("dtp_gm_nobranch", "§RЭто держава Гейм-мастера:§! филиалы мегакорпораций и синдикатов на её планетах запрещены (Debug Toolpack).")
loc("ethic_dtp_gamemaster", "Гейм-мастер")
loc("ethic_dtp_gamemaster_desc", "Закрытая этика ведущего партии (Debug Toolpack). Её нельзя выбрать при создании державы — только взять роль Гейм-мастера.")
loc("dtp_gm_role", "Роль Гейм-мастера")
loc("dtp_gm_role_desc", "Держава ведущего партии (Debug Toolpack): видит всю галактику, огромные бонусы к науке и ресурсам, население не растёт, в Галактическом сообществе не участвует.")
loc("dtp_gamemaster", "Гейм-мастер")
loc("dtp_war_banned", "§RЗапрещено ведущим партии:§! сейчас объявлять войну нельзя никому — как при политике «Оборонительные войны» (Debug Toolpack → «Правила партии»).")
loc("dtp_war_np", "§RЗапрещено ведущим партии:§! вашей державе лично запрещено объявлять войну (Debug Toolpack).")
loc("dtp_war_prot", "§RЗапрещено ведущим партии:§! эта держава под защитой ведущего — на неё нельзя нападать (Debug Toolpack).")
DA = os.path.join(VC, "diplomatic_actions", "00_actions.txt")
def _gm_action(key, tip, cond="NOT = { has_country_flag = dtp_gm_role }"):
    """11.0: копия действия игры + запрет для Гейм-мастера (root = тот, кто действует)."""
    _t = open(DA, encoding="utf-8-sig").read()
    _a = _t.index("%s = {" % key); _b, _d = _t.index("{", _a) + 1, 1
    while _d: _d += {"{": 1, "}": -1}.get(_t[_b], 0); _b += 1
    blk = _t[_a:_b]; _p = blk.index("possible = {") + len("possible = {")
    return "\n" + blk[:_p] + "\n\t\tcustom_tooltip = { fail_text = %s %s }" % (tip, cond) + blk[_p:] + "\n"
_da = open(DA, encoding="utf-8-sig").read()
_i = _da.index("action_declare_war = {")
_k, _depth = _da.index("{", _i), 0                       # конец блока по балансу скобок
for _e in range(_k, len(_da)):
    _depth += {"{": 1, "}": -1}.get(_da[_e], 0)
    if _depth == 0: break
_blk = _da[_i:_e + 1]
_j = _blk.index("possible = {") + len("possible = {")
_ins = "\n".join(["", "\t\t# --- Debug Toolpack: game master war rules (dtp_rule_nopvp / dtp_rule_np / dtp_rule_prot) ---",
    "\t\tcustom_tooltip = { fail_text = dtp_gm_nowar NOT = { from = { has_country_flag = dtp_gm_role } } }",
    # 10.7.9: «мягкий» режим (dtp_war_soft) — кнопка доступна, нарушение фиксируется и решает ведущий; dtp_war_ai — правило и для войн с ИИ
    # 10.8.3: жёсткий запрет — как политика «Оборонительные войны»: держава под запретом не объявляет войну НИКОМУ (root = actor, from = recipient)
    "\t\tcustom_tooltip = { fail_text = dtp_war_banned NOT = { AND = { OR = { is_ai = no has_global_flag = dtp_war_ai } has_global_flag = dtp_rule_nopvp NOT = { has_global_flag = dtp_war_soft } } } }",
    "\t\tcustom_tooltip = { fail_text = dtp_war_np NOT = { AND = { has_country_flag = dtp_rule_np NOT = { has_global_flag = dtp_war_soft } } } }",
    "\t\tcustom_tooltip = { fail_text = dtp_war_prot NOT = { AND = { OR = { is_ai = no has_global_flag = dtp_war_ai } from = { has_country_flag = dtp_rule_prot } NOT = { has_global_flag = dtp_war_soft } } } }"])
_vars = "\n".join(sorted(set(re.findall(r"^@\w+ = .*$", _da, re.M))))   # переменные @..., если блок их использует
w("common/diplomatic_actions/zz_dtp_declare_war.txt",
  "# Debug Toolpack %s: action_declare_war from the game (4.5) + game master war rules in possible.\n"
  "# diplomatic_actions are LIOS: this later-loaded file replaces only this one action, the rest of the game file stays untouched.\n" % VERSION +
  (_vars + "\n\n" if "@" in _blk else "") + _blk[:_j] + _ins + _blk[_j:] + "\n" +
  _gm_action("action_close_borders", "dtp_gm_noclose", "NOT = { from = { has_country_flag = dtp_gm_role } }"))   # 11.0.4: закрыть границы ДЛЯ Гейм-мастера нельзя
# 10.0: режим карты «Правила партии» — раскраска держав по правилам ведущего (this = держава, from = смотрящий игрок)
MMC = [("dtp_mm_viol", "rgb { 255 140 30 255 }", "has_global_flag = dtp_viol_open\nexists = event_target:dtp_violator\nis_same_value = event_target:dtp_violator",
        "§O[This.GetName]§! — нарушил запрет войн, ведущий решает о санкциях"),
       ("dtp_mm_prot", "rgb { 60 220 110 255 }", "has_country_flag = dtp_rule_prot", "§G[This.GetName]§! — под защитой ведущего: игрокам нельзя нападать"),
       ("dtp_mm_np", "rgb { 230 50 50 255 }", "has_country_flag = dtp_rule_np", "§R[This.GetName]§! — ведущий лично запретил объявлять войну"),
       ("dtp_mm_ban", "rgb { 70 140 255 255 }", "is_ai = no\nhas_global_flag = dtp_rule_nopvp", "§B[This.GetName]§! — игрок, действует общий запрет войн"),
       ("dtp_mm_pl", "rgb { 220 220 235 255 }", "is_ai = no", "§Y[This.GetName]§! — игрок, войны разрешены"),
       ("dtp_mm_ai", "rgb { 70 70 80 255 }", "always = yes", "[This.GetName] — держава ИИ")]
for k_, _, _, t_ in MMC: loc(k_, t_)
loc("dtp_rules_map_mode", "Правила партии (Debug Toolpack)")
loc("dtp_rules_map_mode_desc", "Режим карты ведущего: §Oоранжевый§! — нарушитель, §Gзелёный§! — под защитой, §Rкрасный§! — лично запрещено нападать, §Bсиний§! — игрок при общем запрете войн, светлый — игрок, тёмный — ИИ.")
w("common/map_modes/dtp_map_modes.txt", HDR + pretty(B("dtp_rules_map_mode", 'icon = "GFX_dtp_map_mode"', "enable_terra_incognita = yes", "can_change_point_of_view = no",
    "display_claims = no", *[B("color", "type = country_and_borders", "value = %s" % c_, "custom_tooltip = %s" % k_, B("condition", cond_)) for k_, c_, cond_, _ in MMC])) + "\n")
w("events/dtp_catalog_events.txt", HDR + "namespace = dtp\n\n" + pretty("\n".join(CAT)))
for _old in glob.glob(os.path.join(OUT, "events/dtp_dispatch*.txt")): os.remove(_old)
_dp, _cur, _sz = [], [], 0                                     # 11.5.1: события кнопок — частями до ~400 КБ
for _e in _DISP_EV:
    _t = pretty(_e) + "\n"
    if _cur and _sz + len(_t.encode()) > 400000: _dp.append(_cur); _cur, _sz = [], 0
    _cur.append(_t); _sz += len(_t.encode())
if _cur: _dp.append(_cur)
for _i, _c in enumerate(_dp, 1):
    w("events/dtp_dispatch_%02d.txt" % _i, HDR + "namespace = dtp\n\n" + "".join(_c))
CUSTOM = ["# Перезаписывается редактором шаблонов (tools/event_template_editor.html).",
          "# Контекст: кнопка в окне Toolpack. From = нажавший игрок; event_target:dtp_t — выбранная держава,",
          "# dtp_p — выбранная планета, dtp_f — выбранный флот, dtp_r — получатель."]
CUSTOM_T, CUSTOM_L = [], {}
for k in range(9, 17):
    CUSTOM.append('dtp_custom_fire_%d = {\n\tlog = "DTP: custom slot %d is empty"\n}' % (k, k - 8))
    CUSTOM_T.append("dtp_custom_valid_%d = {\n\talways = no\n}" % k)
    CUSTOM_L["dtp_cat_%d_name" % k] = "Слот %d" % (k - 8); CUSTOM_L["dtp_cat_%d_desc" % k] = "Пустой пользовательский слот."
w("common/scripted_effects/dtp_custom_catalog.txt", pretty("\n".join(CUSTOM)))
w("common/scripted_triggers/dtp_custom_triggers.txt", pretty("\n".join(CUSTOM_T)))
w("descriptor.mod", 'version="%s"\ntags={\n\t"Utilities"\n\t"Gameplay"\n\t"Graphics"\n}\nname="Debug Toolpack (DTP)"\npicture="thumbnail.png"\nsupported_version="v4.6.*"\n' % VERSION)
import re as _re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from i18n_extract import norm as _norm, digits as _digits, denorm as _denorm
_ENMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "en_map.json"), encoding="utf-8"))
_EN_MISS = []
def _en(v):
    """Русская строка → английская по словарю i18n/en_map.json (цифры в [...] и отступ сохраняются)."""
    m_note = _re.match(r"^(.*?)(\\n\\n\$dtp_note_\w+\$)$", v, _re.S)
    if m_note: return _en(m_note.group(1)) + m_note.group(2)      # пометка «только игроки» — отдельный ключ перевода
    if v in ED_EN: return ED_EN[v]
    if not _re.search(r"[А-Яа-яЁё]", v): return v
    n = _norm(v)
    t = _ENMAP.get(n) or TT_EN_EXTRA.get(n) or LBL_EN.get(n)
    if t is None:
        for _pf in ("↻ ", "↶ ", "⌂ "):                       # 11.1: знак заменён значком кнопки — перевод ищем со знаком
            if _ENMAP.get(_norm(_pf + v)) is not None:
                return _en(_pf + v)[len(_pf):] if _en(_pf + v).startswith(_pf) else _re.sub(r"^\S+ ", "", _en(_pf + v), 1)
        m = _re.match(r"^Слот (\d+)$", v)
        if m: return "Slot %s" % m.group(1)
        if v == "Пустой пользовательский слот.": return "Empty custom slot."
        _EN_MISS.append(v); return v
    lead = v[:len(v) - len(v.lstrip(" "))]
    return lead + _denorm(t.lstrip(" "), _digits(v))
# 11.2.11: державы — настоящее название (GetRealName), видно и без контакта
_RN_RE = re.compile(r"\[((?:dtp_(?:tc|rcp|cl|sb)_\d+|dtp_log\d+_actor|dtp_(?:rule_subj|violator|victim|last_actor|host|wp_a|wp_b|offer_from|emp_new|claimant)|[A-Za-z_0-9.]*\.Owner))\.GetName\]")
_RN_THIS = ("dtp_mm_", "dtp.1117.", "dtp.1118.")
def _realname(k, v):
    v = _RN_RE.sub(r"[\1.GetRealName]", v)
    if k.startswith(_RN_THIS):
        v = v.replace("[This.GetName]", "[This.GetRealName]").replace("[From.GetName]", "[From.GetRealName]")
    return v
# 11.9.9: в подсказке окна игра не подставляет переменные ([From.dtp_amount] — на экране сырой текст; скриншот 11.9.7, «+ Влияние»).
# Скобки «(сейчас [From.x])» из подсказок убираются, оставшаяся переменная заменяется словами (в надписи кнопки число остаётся).
_TT_WORD = {"russian": "последнее количество", "english": "the last amount", "simp_chinese": "上次的数量"}
_TTK = None
def _ttclean(lang, k, v):
    global _TTK
    if _TTK is None: _TTK = {g["tt"] for g in GUI if g.get("tt")}
    if k not in _TTK or "[From." not in v: return v
    v = re.sub(r"\s*[(（][^()（）]*\[From\.\w+\][^()（）]*[)）]", "", v)
    return re.sub(r"\[From\.\w+\]", _TT_WORD.get(lang, "the last amount"), v)
def yml(lang, d, clean=True):
    rows = []
    for k, v in d.items():
        v = v.replace('"', "'")
        if lang == "english":
            v = _en(v)
            for _a, _b in (("—", "-"), ("–", "-"), ("→", "->"), ("←", "<-"), ("−", "-"), ("…", "..."), ("●", "*")):
                v = v.replace(_a, _b)
        v = _realname(k, v)
        if k in ICON_PAD:                                  # 11.1.1: сдвиг текста вправо от значка
            v = " " * (_pad_n(ICON_PAD[k], v) or 0) + v
        if clean: v = _ttclean(lang, k, v)
        if lang in ("russian", "english") and clean: v = _fit(lang, k, v)
        rows.append(' %s:0 "%s"' % (k, v))
    return "l_%s:\n" % lang + "\n".join(rows) + "\n"
# 11.8.2: у нескольких объектов игры нет названия (ключа нет в переводах или он пустой) — на карточке был бы «$ключ$»/пусто.
# Подставляем свои ключи dtp_fx_* (ключи игры не трогаем: если в обновлении игры название появится — конфликта не будет).
_FIXN = {"pc_crystal_habitat": ("Кристальное поселение", "Crystal Habitat"), "pc_warden_guardian": ("Поселение Стража", "Warden Guardian Habitat"),
         "trait_cyborg_climate_adjustment_volcanic": ("Модификации для вулканического климата", "Volcanic Climate Mods"),
         "civic_caravaneer_caravansary": ("Караван-сарай (Караванщики)", "Caravansary (Caravaneers)"),
         "d_rockworm_hive_volcanic": ("Улей каменных червей", "Rockworm Hive")}      # 12.1.2: в английском переводе игры 4.6 нет этого ключа
for _k, (_ru, _en_) in _FIXN.items():
    loc("dtp_fx_" + _k, _ru); tren(_ru, _en_)
# 11.9.1: модификаторы, которые DTP использует, а у игры нет их названий (error.log: «modifier is used but not localized»)
for _mk, _ru, _ena in (("physics", "Физические исследования", "Physics Research"), ("society", "Общественные исследования", "Society Research"),
                       ("engineering", "Инженерные исследования", "Engineering Research")):
    if "mod_country_base_%s_research_produces_add" % _mk not in _GMK:      # 12.0: в 4.6 у игры эти названия появились — свои не нужны
        loc("mod_country_base_%s_research_produces_add" % _mk, _ru + " (база)"); tren(_ru + " (база)", _ena + " (base)")
if "mod_country_base_minor_artifacts_produces_add" not in _GMK:
    loc("mod_country_base_minor_artifacts_produces_add", "Малые артефакты (база)"); tren("Малые артефакты (база)", "Minor Artifacts (base)")
_FIXD = ("pc_crystal_habitat_desc", "pc_warden_guardian_desc", "trait_cyborg_climate_adjustment_volcanic_desc")   # описаний нет в игре
def _fixnames(text):
    """Подмена — уже в готовом файле перевода (иначе ломается сопоставление русских строк с английскими/китайскими)."""
    for _k in _FIXN: text = text.replace("$%s$" % _k, "$dtp_fx_%s$" % _k)
    for _k in _FIXD: text = text.replace("\\n$%s$" % _k, "").replace("$%s$" % _k, "")
    return text
def safe_chars(lang, text):
    text = _fixnames(text)
    for _a, _b in SAFE_CHARS[lang]: text = text.replace(_a, _b)
    return text
# 12.0: одинаковые названия на одной странице редактора (у игры несколько объектов с одним названием: районы зон для
# экуменополиса/улья/нексуса/кольца, залежи разного размера, категории аномалий предтеч …) — дописываем различие из ключа.
# Названия игры берутся из её перевода: папка localisation игры — переменная окружения DTP_VLOC.
_DUPW = {   # слово ключа → (рус., англ., кит.); пустое — слово не показывать
    "arcology": ("экуменополис", "ecumenopolis", "生态城"), "hive": ("улей", "hive", "蜂巢"), "nexus": ("нексус", "nexus", "枢纽"), "ring": ("кольцо", "ring", "环形"),
    "ringworld": ("кольцо", "ring world", "环形世界"), "world": ("", "", ""), "mind": ("", "", ""), "habitat": ("поселение", "habitat", "栖息地"),
    "small": ("малые", "small", "小型"), "planet": ("планета", "planet", "行星"), "planet2": ("планета 2", "planet 2", "行星2"), "mining": ("добыча", "mining", "采矿"),
    "cat": ("", "", ""), "category": ("", "", ""), "age": ("", "", ""), "asteroid": ("астероид", "asteroid", "小行星"), "barren": ("бесплодная", "barren", "贫瘠"),
    "frozen": ("замёрзшая", "frozen", "冰冻"), "gasgiant": ("газовый гигант", "gas giant", "气态巨行星"), "toxic": ("токсичная", "toxic", "有毒"),
    "molten": ("раскалённая", "molten", "熔岩"), "cold": ("холодная", "cold", "寒冷"), "steam": ("пар", "steam", "蒸汽"), "industrial": ("индустрия", "industrial", "工业"),
    "machine": ("машины", "machine", "机械"), "atomic": ("атом", "atomic", "原子"), "renaissance": ("Возрождение", "renaissance", "文艺复兴"),
    "stone": ("камень", "stone", "石器"), "iron": ("железо", "iron", "铁器"), "late": ("позднее", "late", "晚期"), "medieval": ("средневековье", "medieval", "中世纪"),
    "early": ("ранняя", "early", "早期"), "space": ("космос", "space", "太空"), "clock": ("часы", "clock", "钟"),
    "cybrex": ("Сайбрекс", "Cybrex", "赛博雷克斯"), "irassian": ("Ирассийцы", "Irassians", "伊拉西亚"), "vultaum": ("Вультаум", "Vultaum", "瓦尔托姆"),
    "yuht": ("Юхт", "Yuht", "尤赫特"), "league": ("Лига", "League", "联盟"), "zroni": ("Зрони", "Zroni", "兹罗尼"), "baol": ("Баол", "Baol", "巴欧"),
    "wilderness": ("дикая природа", "wilderness", "荒野"), "nomadic": ("кочевники", "nomadic", "游牧"), "nomad": ("кочевники", "nomad", "游牧"),
    "drone": ("дроны", "drones", "无人机"), "robot": ("роботы", "robots", "机器人"), "capital": ("столица", "capital", "首都"), "gestalt": ("гештальт", "gestalt", "格式塔"),
    "shattered": ("разбитое", "shattered", "破碎"), "tech": ("техн.", "tech", "科技"), "seam": ("шов", "seam", "接缝"), "damaged": ("повреждённое", "damaged", "受损"),
    "exotic": ("экзотические", "exotic", "奇异"), "gases": ("газы", "gases", "气体"), "volatile": ("летучие", "volatile", "挥发"), "motes": ("пылинки", "motes", "微尘"),
    "rare": ("редкие", "rare", "稀有"), "crystals": ("кристаллы", "crystals", "晶体"), "engineering": ("инженерия", "engineering", "工程学"), "physics": ("физика", "physics", "物理学"),
    "society": ("общество", "society", "社会学"), "admiral": ("адмирал", "admiral", "舰队司令"), "general": ("генерал", "general", "将军"), "scientist": ("учёный", "scientist", "科学家"),
    "commander": ("командир", "commander", "指挥官"), "ruler": ("правитель", "ruler", "统治者"), "wipe": ("", "", ""), "assimilator": ("ассимилятор", "assimilator", "同化者"),
    "xenophile": ("ксенофилы", "xenophile", "亲外"), "xenophobe": ("ксенофобы", "xenophobe", "排外"), "museum": ("музей", "museum", "博物馆"), "sanctuary": ("заповедник", "sanctuary", "保护区"),
    "betharian": ("бетарит", "betharian", "贝塔里安"), "energy": ("энергия", "energy", "能量"), "debris": ("обломки", "debris", "残骸"), "field": ("поле", "field", "区域"), "ast": ("", "", ""),
    "m": ("машины", "machines", "机械"), "study": ("изучить", "study", "研究"), "deify": ("обожествить", "deify", "神化"), "civic": ("цивик", "civic", "国民理念"),
    "research": ("наука", "research", "研究"), "stability": ("стабильность", "stability", "稳定度"), "growth": ("рост", "growth", "增长"), "colony": ("колония", "colony", "殖民地"),
    "upgrade": ("улучшение", "upgrade", "升级"), "robots": ("роботы", "robots", "机器人"), "pest": ("вредители", "pest", "害虫"), "control": ("контроль", "control", "控制"),
    "seal": ("печать", "seal", "封印"), "factory": ("фабрика", "factory", "工厂"), "bureau": ("бюро", "bureau", "局"), "pre": ("пред", "pre", "前"), "sapients": ("разумные", "sapients", "智慧"),
    "disconnected": ("отключённые", "disconnected", "断开"), "drones": ("дроны", "drones", "无人机"), "imperial": ("имперская", "imperial", "帝国"),
    "harvester": ("сборщики", "harvester", "收割者"), "nanites": ("наниты", "nanites", "纳米机器"), "volcanic": ("вулканическая", "volcanic", "火山"),
    "metal": ("металл", "metal", "金属"), "broken": ("сломанные", "broken", "破碎"), "shackles": ("оковы", "shackles", "枷锁"), "payback": ("расплата", "payback", "报复"),
    "slaves": ("рабы", "slaves", "奴隶"), "defected": ("бежали", "defected", "叛逃"), "free": ("свобода", "free", "自由"), "at": ("", "", ""), "last": ("", "", "")}
_DUP_ZH = {}
def _dup_pass():
    vl = os.environ.get("DTP_VLOC")
    if not vl: return 0
    vru = {}
    for f in glob.glob(os.path.join(vl, "russian", "**", "*.yml"), recursive=True):
        for m in re.finditer(r'^\s+([\w.\-]+):\d*\s+"(.*)"\s*$', open(f, encoding="utf-8-sig", errors="replace").read(), re.M): vru[m.group(1)] = m.group(2)
    pots = {m["key"]: m.get("pot", "") for m in META}
    grp = collections.defaultdict(list)
    for g in GUI:
        if g["where"] not in ("editor", "peditor") or g.get("label") or g["key"].startswith("dtp_b_ed_po_"): continue      # политики: варианты стоят в строке своей политики
        t = L.get(g["key"], "")
        mm = re.fullmatch(r"(\s*)\$([\w.\-]+)\$", t)
        if not mm: continue
        grp[(g["where"], pots.get(g["key"], ""), vru.get(mm.group(2), mm.group(2)).strip())].append((g["key"], mm.group(1), mm.group(2)))
    n = 0
    for (_w, _p, name), items in grp.items():
        refs = sorted({r for _k, _pad, r in items})
        if len(refs) < 2 or not name: continue
        toks = [r.split("_") for r in refs]
        pre = 0
        while all(len(t) > pre for t in toks) and len({t[pre] for t in toks}) == 1: pre += 1
        suf = 0
        while all(len(t) > pre + suf for t in toks) and len({t[len(t) - 1 - suf] for t in toks}) == 1: suf += 1
        for key, pad, ref in items:
            t = ref.split("_"); diff = t[pre:len(t) - suf] if suf else t[pre:]
            ru, en, zh = (re.sub(r"\s+", " ", " ".join(_DUPW.get(x, (x, x, x))[i] for x in diff)).strip() for i in (0, 1, 2))
            ru, en, zh = ru or "обычная", en or "regular", zh or "普通"
            old = L[key]; new_ru = "%s §g(%s)§!" % (old, ru); new_en = "%s §g(%s)§!" % (ED_EN.get(old, old), en)
            tren(new_ru, new_en); L[key] = new_ru; n += 1
            from i18n_zh import tmpl as _zt
            _DUP_ZH[_zt(new_en)[1]] = _zt("%s §g(%s)§!" % (ED_EN.get(old, old), zh))[1]
    return n
import collections
# 12.1.2: ТЕКСТ НЕ ВЫЛЕЗАЕТ. Подпись кнопки/карточки, которая шире своего места (длинные названия игры в русском:
# технологии, черты, здания, резолюции), в файле перевода этого языка сокращается с «…»; полное название — в подсказке.
# Ширина — по шрифтам игры: русский cg_16b = TTF 13 (≈ DejaVu Condensed Bold 14 × 0.9, сверено по снимкам), китайский — TTF 14.
_FITW = {g["key"]: (g["w"], g.get("font") or "cg_16b") for g in GUI if g["h"] >= 20 and g["w"] >= 30}
_FITG = {}
def _fit_game(lang):
    if lang not in _FITG:
        d = {}; vl = os.environ.get("DTP_VLOC")
        if vl:
            for f in glob.glob(os.path.join(vl, lang, "**", "*.yml"), recursive=True):
                for m in re.finditer(r'^\s+([\w.\-]+):\d*\s+"(.*)"[ \t]*(?:#.*)?$', open(f, encoding="utf-8-sig", errors="replace").read(), re.M): d[m.group(1)] = m.group(2)
        _FITG[lang] = d
    return _FITG[lang]
try:
    from PIL import ImageFont as _IF2
    _FL = _IF2.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", 14)
    _FB = _IF2.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", 20)
    _cj = glob.glob("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc") or glob.glob("/usr/share/fonts/opentype/noto/NotoSansCJK-*.ttc")
    _FC = _IF2.truetype(_cj[0], 14) if _cj else None
except Exception:
    _FL = None
def _chw(ch, big):
    if ord(ch) > 0x2e80: return _FC.getlength(ch) if _FC else 14
    return (_FB if big else _FL).getlength(ch) * 0.9
_FIT_N = collections.Counter()
def _fit(lang, k, v):
    """v — готовая строка перевода; если видимый текст шире места — сократить (цветовые коды сохраняются)."""
    if _FL is None or k not in _FITW or "[" in v or "\\n" in v: return v
    if k in ICON_PAD or k in WIN_KEYS: return v  # 12.1.6: кнопка со значком — значок ставится только если текст помещается (_pad_n); пробелы-отступ не считаем
    w_, font = _FITW[k]; big = font in ("malgun_goth_24", "large_title_font")
    g = _fit_game(lang)
    def ex(t, d=0):
        return t if d > 4 else re.sub(r"\$([\w.\-]+)\$", lambda m: ex(g.get(m.group(1), m.group(0)) if not m.group(1).startswith("dtp_") else m.group(0), d + 1), t)
    full = ex(v)
    if "$" in full or "[" in full: return v
    room = w_ - 8
    vis = re.sub(r"§[A-Za-z!]", "", full)
    if sum(_chw(c, big) for c in vis) <= room: return v
    ell = "..." if lang == "english" else "…"
    out, wsum, i, opened = [], _chw(ell[0], big) * len(ell), 0, False
    while i < len(full):
        if full[i] == "§" and i + 1 < len(full):
            out.append(full[i:i + 2]); opened = full[i + 1] != "!"; i += 2; continue
        cw = _chw(full[i], big)
        if wsum + cw > room: break
        out.append(full[i]); wsum += cw; i += 1
    _FIT_N[lang] += 1
    return "".join(out).rstrip() + ell + ("§!" if opened else "")
import collections
print("одинаковые названия на странице редактора — с пометкой различия: %d" % _dup_pass())
for lang in ("russian", "english"):
    w("localisation/%s/dtp_l_%s.yml" % (lang, lang), safe_chars(lang, yml(lang, L)), True)
    w("localisation/%s/dtp_custom_l_%s.yml" % (lang, lang), safe_chars(lang, yml(lang, CUSTOM_L)), True)
# 11.8.4: остальные языки игры получают английский текст (раньше там были служебные ключи вместо надписей — мод был нечитаем).
# Игра загружает переводы только своего языка, так что на память это не влияет.
_EN_ALL = safe_chars("english", yml("english", L)); _EN_C = safe_chars("english", yml("english", CUSTOM_L))
for lang in ("braz_por", "french", "german", "japanese", "korean", "polish", "spanish"):
    w("localisation/%s/dtp_l_%s.yml" % (lang, lang), _EN_ALL.replace("l_english:", "l_%s:" % lang, 1), True)
    w("localisation/%s/dtp_custom_l_%s.yml" % (lang, lang), _EN_C.replace("l_english:", "l_%s:" % lang, 1), True)
# 11.4: упрощённый китайский — перевод английских строк по шаблонам (i18n/zh_map.json; числа, $ключи$ и [скрипт] — подстановки)
from i18n_zh import tmpl as _ztmpl, fill as _zfill
_ZHMAP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "zh_map.json"), encoding="utf-8"))
_ZHMAP.update(_DUP_ZH)      # 12.0: пометки различий одинаковых названий
for _k, _v in FXZH.items(): _ZHMAP.setdefault(_k, _v)      # 12.1.6: строки «что это даёт» (fxdesc)
_ZH_MISS = []
# 11.5.5: «голова» подсказки без слов (название, описание, строки модификаторов — всё из игры) + известный «хвост» с пояснением.
# Хвосты берём из готовых переводов: «…\n\n§gНажмите: …§!» → китайский хвост; номера подстановок пересчитываются.
def _renum(t):
    order = []
    def r(m):
        if m.group(0) not in order: order.append(m.group(0))
        return "{%d}" % order.index(m.group(0))
    return re.sub(r"\{\d+\}", r, t), order
_ZH_TAIL = {}
for _e1, _z1 in _ZHMAP.items():
    if "\\n\\n" in _e1 and "\\n\\n" in _z1:
        _et, _eo = _renum(_e1.rsplit("\\n\\n", 1)[1])
        _zt = _z1.rsplit("\\n\\n", 1)[1]
        _mp = {o: "{%d}" % i for i, o in enumerate(_eo)}
        if all(x in _mp for x in re.findall(r"\{\d+\}", _zt)):
            _ZH_TAIL.setdefault(_et, re.sub(r"\{\d+\}", lambda m: "⟦%s⟧" % _mp[m.group(0)][1:-1], _zt))
def _zh_split(t):
    if "\\n\\n" not in t: return None
    head, tail = t.rsplit("\\n\\n", 1)
    if re.search(r"[A-Za-z]", re.sub(r"§[A-Za-z!]|\{\d+\}|\\n", "", head)): return None
    tn, order = _renum(tail)
    zt = _ZH_TAIL.get(tn)
    if zt is None: return None
    return head + "\\n\\n" + re.sub(r"⟦(\d+)⟧", lambda m: order[int(m.group(1))], zt)
# 11.7: перевод по строкам — каждая строка подсказки отдельно (строки из одних названий игры, чисел и тегов — как есть).
# Так переводятся подсказки, собранные из частей (черты лидеров: название, класс, бонусы по блокам, «Нажмите: …»).
_ZH_LINE = {}
for _e1, _z1 in _ZHMAP.items():
    if "\\n" not in _e1:
        _et, _eo = _renum(_e1); _mp = {o: "{%d}" % i for i, o in enumerate(_eo)}
        if all(x in _mp for x in re.findall(r"\{\d+\}", _z1)):
            _ZH_LINE.setdefault(_et, re.sub(r"\{\d+\}", lambda m: "⟦%s⟧" % _mp[m.group(0)][1:-1], _z1))
for _k, _v in _ZH_TAIL.items():                 # 12.1.6: известные «хвосты» подсказок («Нажмите: …») — и как отдельные строки
    if "\\n" not in _k: _ZH_LINE.setdefault(_k, _v)
_ZH_LMISS = []
def _zh_lines(t):
    if "\\n" not in t: return None
    out, miss = [], False
    for part in t.split("\\n"):
        if not re.search(r"[A-Za-z]{2}", re.sub(r"§[A-Za-z!]|\{\d+\}", "", part)): out.append(part); continue
        pn, order = _renum(part)
        zt = _ZH_LINE.get(pn)
        if zt is None: _ZH_LMISS.append(pn); miss = True; continue
        out.append(re.sub(r"⟦(\d+)⟧", lambda m: order[int(m.group(1))], zt))
    return None if miss else "\\n".join(out)
_YML_GLY = (("✔ ", "§G●§! "), ("✔", "§G●§!"), ("↻ ", ""), ("↻", ""), ("⇄ ", "→ "), ("⇄", "→"), ("↶", "←"), ("✕", "×"),
            ("⌂ ", ""), ("⌂", ""), ("‹", "<"), ("›", ">"), ("↔", "/"), ("↺ ", ""), ("↺", ""), ("◎ ", ""), ("◎", ""),
            ("—", "-"), ("–", "-"), ("→", "->"), ("←", "<-"), ("−", "-"), ("…", "..."), ("●", "*"))
def yml_zh(d):
    rows = []
    for line in yml("english", d, clean=False).splitlines()[1:]:
        k, v = _re.match(r'^ (\S+):0 "(.*)"$', line).groups()
        v = v.replace("§O", "§H")
        for _a, _b in _YML_GLY: v = v.replace(_a, _b)
        lead, t, args = _ztmpl(v)
        z = _ZHMAP.get(t) or _zh_split(t) or _zh_lines(t)
        if z is None:
            if _re.search(r"[A-Za-z]{3}", _re.sub(r"\$[^$]*\$|\[[^\]]*\]|§.", "", t)): _ZH_MISS.append(t)
            z = t
        rows.append(' %s:0 "%s"' % (k, _fit("simp_chinese", k, _ttclean("simp_chinese", k, _zfill(lead, z, args)))))
    return "l_simp_chinese:\n" + "\n".join(rows) + "\n"
w("localisation/simp_chinese/dtp_l_simp_chinese.yml", safe_chars("simp_chinese", yml_zh(L)), True)
w("localisation/simp_chinese/dtp_custom_l_simp_chinese.yml", safe_chars("simp_chinese", yml_zh(CUSTOM_L)), True)
print("текст не вылезает: сокращено подписей — рус. %d, англ. %d, кит. %d" % (_FIT_N["russian"], _FIT_N["english"], _FIT_N["simp_chinese"]))
if _ZH_MISS:
    print("!! нет китайского перевода для %d строк (оставлен английский):" % len(set(_ZH_MISS))); [print("   ", s) for s in sorted(set(_ZH_MISS))[:20]]
# 11.7: для перевода — строки целиком (без «\\n») и отдельные строки многострочных подсказок
_zm = sorted({s for s in _ZH_MISS if "\\n" not in s} | set(_ZH_LMISS))       # пустой список — всё переведено (старый файл не остаётся)
json.dump(_zm, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "zh_missing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
json.dump({"W": W, "H": H, "items": META, "stars": STARCLS}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gui_meta3.json"), "w", encoding="utf-8"), ensure_ascii=False)
if _EN_MISS:
    print("!! нет английского перевода для %d строк:" % len(_EN_MISS)); [print("   ", s) for s in sorted(set(_EN_MISS))[:40]]
    json.dump(sorted({_norm(s) for s in _EN_MISS}), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "i18n", "missing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
if _MODNO: print("бонусы без названия в игре (не показаны): %d — %s" % (len(_MODNO), ", ".join(sorted(_MODNO))))
_ren = _opt.rename(OUT)                                                       # 11.5: короткие имена своих условий и эффектов
print("короткие имена: %d" % len(_ren))
# 12.1: проверка подсказок — у каждой кнопки раздела «Мастер игры» и вкладок «Сенат» / «Угрозы» должна быть подсказка
_NOTT = [g["key"] for g, m in zip(GUI, META) if not g.get("label") and not g.get("tt") and not g["key"].endswith(("_ic", "_h", "_x", "_v")) and
         any(t in (m.get("pot") or "") for t in ("dtp_tab value = 16", "dtp_edtab value = 16", "dtp_petab value = 14"))]
print("ГМ: кнопок без подсказки: %d %s" % (len(_NOTT), " ".join(_NOTT[:60])))
print("кнопок %d · отмеченных классов звёзд %d · ключей %d" % (len(BTN), len(STARCLS), len(L)))
if os.environ.get("DTP_REPORT"):                                # 11.7: для сборщика патчей — какие файлы получили окна DTP и правки файлов игры
    json.dump({"gui": GUI_TARGETS, "report": GUI_REPORT, "common": COMMON_TARGETS}, open(os.environ["DTP_REPORT"], "w", encoding="utf-8"), ensure_ascii=False)

# 12.2.0 — Apply to both standard and compatibility outputs after deterministic ID shortening.
import subprocess as _process
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "quick_marks.py"), OUT], check=True)

# 12.3.0 — run after final ID shortening and the marks pass.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade.py"), OUT], check=True)

# DTP 12.4.0. Apply to a newly generated base with the 12.3 post-pass complete.
_orbit = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "orbit.py"), OUT]
if os.environ.get("DTP_COMPACT") == "1": _orbit.append("--compact")
if not all(os.path.exists(os.path.join(OUT, "interface", n)) for n in ["dtp_announce.gfx", "dtp_toolpack.gfx"]):
    _orbit.append("--no-art")
    print("After generating the base DDS sprites run node tools/orbit_skin.cjs MOD_PATH")
_process.run(_orbit, check=True)

# DTP 12.4.1
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "native_icons.py"), OUT], check=True)

# DTP 12.4.2. Run only on a fresh output after the native icon pass.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "review42.py"), OUT], check=True)

# DTP 12.4.3. Apply once after review42.py.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "recipients.py"), OUT], check=True)

# DTP 12.5.0. Apply once after recipients.py.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "groups.py"), OUT], check=True)

# DTP 12.6.0. Map order, targeting HUD and event bridge.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_pick.py"), OUT], check=True)

# DTP 12.7.0. Private circles and grants.
_process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "upgrade70.py"), OUT], check=True)

# DTP 12.8.6. On a clean target after upgrade70, including UIOD generation.
for _pass in ("fix128.py", "fix129.py", "active83.py", "memory84.py", "planets85.py", "fleets86.py"):
    _process.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), _pass), OUT], check=True)
