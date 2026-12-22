#!/usr/bin/env python3
"""12.9.3: the header of the Fleets window. fleets86.py wrote its lines through a literal backslash-n, the game stopped at it ("Unexpected token") and lost the header. Run on a 12.9.2 build."""
from pathlib import Path
import re
R = Path(__file__).resolve().parent.parent
p = R / "dtp_toolpack/interface/dtp_editor_windows.gui"; s = p.read_text(encoding="utf-8-sig")
n = s.count("}\\n\\t\\t\\t"); s = s.replace("}\\n\\t\\t\\t", "}\n\t\t\t"); assert n and "\\n" not in s and "\\t" not in s
p.write_text(s, encoding="utf-8", newline="\n"); print("lines restored:", n)
for q in [*R.glob("*.mod"), *(R / "dtp_toolpack").rglob("*.mod"), *(R / "dtp_toolpack/localisation").rglob("*.yml")]:
    t = q.read_bytes()
    if b"12.9.2" in t: q.write_bytes(t.replace(b"12.9.2", b"12.9.3"))
