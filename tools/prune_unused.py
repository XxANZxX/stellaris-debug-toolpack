#!/usr/bin/env python3
"""11.9.9: удалить из готового мода текстуры .dds, на которые ничто не ссылается (ни путь, ни имя файла):
это остатки прежних сборок (генератор пишет в ту же папку и старые файлы не стирает) — в 11.9.9 их было 132 (7,3 МБ).
python3 prune_unused.py <мод>"""
import os, sys, glob, re
MOD = sys.argv[1]
# 12.1.6: сначала — спрайты, описанные в .gfx, но нигде не используемые (остатки старых вкладок, картинки событий,
# которые заменила своя панель); их текстуры затем уходят вместе с прочими. Имена, которые игра собирает сама
# (значок этики GFX_ethic_<ключ>), не трогаем.
_KEEP = ("GFX_ethic_", "GFX_ethics_")
_use = "\n".join(open(f, encoding="utf-8-sig", errors="replace").read() for f in glob.glob(os.path.join(MOD, "**", "*.*"), recursive=True)
                 if f.endswith((".gui", ".txt", ".yml", ".asset")))
_used = set(re.findall(r"GFX_\w+", _use))
_spr = re.compile(r"\n[ \t]*(?:spriteType|corneredTileSpriteType|frameAnimatedSpriteType)\s*=\s*\{\s*\n(?:[^{}]|\{[^{}]*\})*?\}", re.I)
_ns = 0
for f in glob.glob(os.path.join(MOD, "interface", "*.gfx")):
    _bom = open(f, "rb").read(3) == b"\xef\xbb\xbf"
    s = open(f, encoding="utf-8-sig").read()
    def _cut(m):
        global _ns
        n = re.search(r'name\s*=\s*"?(GFX_\w+)', m.group(0))
        if n and n.group(1) not in _used and not n.group(1).startswith(_KEEP):
            _ns += 1; return ""
        return m.group(0)
    t = _spr.sub(_cut, s)
    if t != s: open(f, "w", encoding="utf-8-sig" if _bom else "utf-8").write(t)
print("удалено неиспользуемых спрайтов: %d" % _ns)
txt = "\n".join(open(f, encoding="utf-8-sig", errors="replace").read() for f in glob.glob(os.path.join(MOD, "**", "*.*"), recursive=True)
                if f.endswith((".gui", ".txt", ".yml", ".gfx", ".asset", ".mod")))
gone, size = 0, 0
for p in glob.glob(os.path.join(MOD, "gfx", "**", "*.dds"), recursive=True):
    rel = os.path.relpath(p, MOD).replace("\\", "/")
    if rel in txt or os.path.basename(p)[:-4] in txt: continue
    size += os.path.getsize(p); os.remove(p); gone += 1
print("удалено неиспользуемых текстур: %d (%.1f МБ)" % (gone, size / 1e6))

# 12.1.6: одинаковые сгенерированные условия (scripted_triggers с короткими служебными именами) — одно определение
# вместо нескольких; ссылки переписываются на оставшееся. Имена вида dtp_* и условия игры не трогаем:
# на них могут ссылаться по собранному имени.
_TD = os.path.join(MOD, "common", "scripted_triggers")
_GEN = re.compile(r"d[a-z0-9]{6,7}")
_blk = re.compile(r"\n(\w+) = \{\n(.*?)\n\}\n", re.S)
_tot = 0
while True:
    _files = sorted(glob.glob(os.path.join(_TD, "*.txt")))
    _first, _ren = {}, {}
    for f in _files:
        for n, b in _blk.findall("\n" + open(f, encoding="utf-8-sig").read()):
            if b in _first:
                if _GEN.fullmatch(n): _ren[n] = _first[b]
            elif _GEN.fullmatch(n) or n.startswith("dtp_"): _first[b] = n
    if not _ren: break
    _tot += len(_ren)
    _rx = re.compile(r"\b(%s)\b" % "|".join(map(re.escape, _ren)))
    for f in glob.glob(os.path.join(MOD, "**", "*.txt"), recursive=True):
        _bom = open(f, "rb").read(3) == b"\xef\xbb\xbf"
        s = open(f, encoding="utf-8-sig").read()
        if f.startswith(_TD):
            s = _blk.sub(lambda m: "\n" if m.group(1) in _ren else m.group(0), "\n" + s)[1:]
        t = _rx.sub(lambda m: _ren[m.group(1)], s)
        if t != open(f, encoding="utf-8-sig").read():
            open(f, "w", encoding="utf-8-sig" if _bom else "utf-8").write(t)
print("одинаковых условий объединено: %d" % _tot)
