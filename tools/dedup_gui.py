# -*- coding: utf-8 -*-
"""12.1.6 (память): одинаковое — один раз.
  build <мод> <map.json> — в собранном моде:
    * строки перевода, у которых на ВСЕХ языках одинаковый текст и на которые ссылаются только окна (buttonText /
      tooltipText / text = "ключ"), — один ключ вместо нескольких; лишние ключи удаляются из всех языков;
    * одинаковые скрипты кнопок (common/button_effects) — одно определение, окна ссылаются на него (effect = "…").
    Таблица замен пишется в map.json.
  apply <папка> <map.json> — те же замены в окнах другой папки (патч UIOD собирается отдельно и ссылается на ключи мода).
Игре всё равно, сколько кнопок ссылается на одну строку или один скрипт: так уже сделаны значки поверх карточек."""
import os, re, sys, glob, json, collections

_GREF = re.compile(r'\b(buttonText|tooltipText|text|effect)(\s*=\s*)"(\w+)"')

def _guis(d): return sorted(glob.glob(os.path.join(d, "**", "*.gui"), recursive=True))

def _rewrite(d, lmap, emap):
    n = 0
    for f in _guis(d):
        s = open(f, encoding="utf-8-sig").read()
        def rep(m):
            k = m.group(3)
            t = emap.get(k) if m.group(1) == "effect" else lmap.get(k)
            return m.group(0) if t is None else '%s%s"%s"' % (m.group(1), m.group(2), t)
        t = _GREF.sub(rep, s)
        if t != s:
            bom = open(f, "rb").read(3) == b"\xef\xbb\xbf"
            open(f, "w", encoding="utf-8-sig" if bom else "utf-8").write(t); n += 1
    return n

def build(mod, mp):
    # ---- строки перевода
    yfiles = sorted(glob.glob(os.path.join(mod, "localisation", "*", "dtp_l_*.yml")))
    langs = {}
    for f in yfiles:
        d = collections.OrderedDict()
        for m in re.finditer(r'^ (\S+?):0 "(.*)"$', open(f, encoding="utf-8-sig").read(), re.M): d[m.group(1)] = m.group(2)
        langs[f] = d
    gui = "\n".join(open(f, encoding="utf-8-sig").read() for f in _guis(mod))
    gkeys = {m.group(3) for m in _GREF.finditer(gui) if m.group(1) != "effect"}
    # ключи, упомянутые где-то кроме окон (скрипты, $ключ$ в текстах, другие файлы) — не трогаем
    other = set()
    for f in glob.glob(os.path.join(mod, "**", "*.*"), recursive=True):
        if f.endswith((".txt", ".gfx", ".asset")) and "/tools/" not in f:
            t = open(f, encoding="utf-8-sig", errors="ignore").read()
            if "button_effects" in f: t = re.sub(r"(?m)^\w+ = \{", "{", t)      # имя скрипта кнопки совпадает с ключом её подписи — это не ссылка на текст
            other |= set(re.findall(r"\w+", t))
    for d in langs.values():
        for v in d.values():
            if "$" in v: other |= set(re.findall(r"\$(\w+)\$", v))
    first = next(iter(langs.values()))
    groups = collections.defaultdict(list)
    for k in first:
        if k in gkeys and k not in other:
            groups[tuple(d.get(k) for d in langs.values())].append(k)
    lmap = {}
    for sig, ks in groups.items():
        if len(ks) < 2 or None in sig: continue
        ks = sorted(ks); c = ks[0]
        for k in ks[1:]: lmap[k] = c
    # пустые подписи элементов без текста (значки, рамки, фон): окна на них не ссылаются — запись в памяти игры зря
    empty = {k for k in first if re.fullmatch(r"dq[a-z0-9]{6}", k) and k not in gkeys and k not in other
             and all(d.get(k, "") == "" for d in langs.values())}
    for f, d in langs.items():
        for k in empty: d.pop(k, None)
    for f, d in langs.items():
        txt = open(f, encoding="utf-8-sig").read()
        head = txt.split("\n", 1)[0]
        bom = open(f, "rb").read(3) == b"\xef\xbb\xbf"
        rows = [' %s:0 "%s"' % (k, v) for k, v in d.items() if k not in lmap]
        open(f, "w", encoding="utf-8-sig" if bom else "utf-8").write(head + "\n" + "\n".join(rows) + "\n")
    # ---- скрипты кнопок
    efiles = sorted(glob.glob(os.path.join(mod, "common", "button_effects", "*.txt")))
    blk = re.compile(r"\n(\w+) = \{\n(.*?)\n\}\n", re.S)
    gref_e = {m.group(3) for m in _GREF.finditer(gui) if m.group(1) == "effect"}
    first_e, emap = {}, {}
    for f in efiles:
        for n, b in blk.findall("\n" + open(f, encoding="utf-8-sig").read()):
            if n not in gref_e: continue
            if b in first_e: emap[n] = first_e[b]
            else: first_e[b] = n
    for f in efiles:
        s = open(f, encoding="utf-8-sig").read()
        bom = open(f, "rb").read(3) == b"\xef\xbb\xbf"
        t = blk.sub(lambda m: "\n" if m.group(1) in emap else m.group(0), "\n" + s)[1:]
        if t != s: open(f, "w", encoding="utf-8-sig" if bom else "utf-8").write(t)
    ng = _rewrite(mod, lmap, emap)
    json.dump({"loc": lmap, "effect": emap}, open(mp, "w", encoding="utf-8"))
    print("одинаковое — один раз: строк перевода −%d, пустых −%d (на каждый язык), скриптов кнопок −%d; окон переписано %d" % (len(lmap), len(empty), len(emap), ng))

def apply(d, mp, mod=None):
    m = json.load(open(mp, encoding="utf-8"))
    n = _rewrite(d, m["loc"], m["effect"])
    miss = []
    if mod:                     # проверка: всё, на что ссылаются окна патча, есть в моде
        loc = set(re.findall(r'^ (\S+?):0 "', open(os.path.join(mod, "localisation", "english", "dtp_l_english.yml"), encoding="utf-8-sig").read(), re.M))
        loc |= set(re.findall(r'^ (\S+?):0 "', open(os.path.join(mod, "localisation", "english", "dtp_custom_l_english.yml"), encoding="utf-8-sig").read(), re.M)) if os.path.exists(os.path.join(mod, "localisation", "english", "dtp_custom_l_english.yml")) else set()
        eff = set()
        for f in glob.glob(os.path.join(mod, "common", "button_effects", "*.txt")): eff |= set(re.findall(r"(?m)^(\w+) = \{", open(f, encoding="utf-8-sig").read()))
        mine = set(re.findall(r'"(dq[a-z0-9]{6})"', "\n".join(open(f, encoding="utf-8-sig").read() for f in _guis(mod))))
        for f in _guis(d):
            for mm in _GREF.finditer(open(f, encoding="utf-8-sig").read()):
                k = mm.group(3)
                if not re.fullmatch(r"dq[a-z0-9]{6}", k): continue
                if (mm.group(1) == "effect" and k not in eff) or (mm.group(1) != "effect" and k not in loc): miss.append(k)
    print("патч: окон переписано %d; ссылок на отсутствующее в моде: %d %s" % (n, len(miss), " ".join(sorted(set(miss))[:10])))

if __name__ == "__main__":
    {"build": build, "apply": apply}[sys.argv[1]](*sys.argv[2:])
