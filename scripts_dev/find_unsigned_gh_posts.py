#!/usr/bin/env python3
"""List gh commands that post text without the PRRD G1.2 self-ID line.

Basis for the guard test planned in TRDD-6S4CMW2W. Each command is read whole:
line continuations, multi-line quotes and heredocs included.

Usage: uv run python scripts_dev/find_unsigned_gh_posts.py
"""

import re
from pathlib import Path

R = Path(__file__).resolve().parents[1]
SUFFIXES = {".md", ".sh", ".py", ".yml", ".yaml"}
fs = []
for folder in ("skills", "commands", "agents", "docs", "shared", "scripts"):
    fs += [
        str(p.relative_to(R))
        for p in sorted((R / folder).rglob("*"))
        if p.suffix in SUFFIXES
    ]
fs += ["README.md", "CLAUDE.md"]
START = re.compile(
    r"\bgh\s+(issue|pr|release)\s+(create|comment|edit|review|close|reopen)\b|\bgh\s+api\b[^\n]*(comments|issues|pulls|releases)"
)
BODY = re.compile(
    r"(--body(?:-file)?|--comment|--notes(?:-file)?|(?<![\w-])-b|(?<![\w-])-F|(?<![\w-])-c|-f\s+body|-F\s+body)(?:[= ]|$)\s*(.{0,70})",
    re.DOTALL,
)
ID = "Posted by the Claude"
have = miss = 0
rows = []
for f in fs:
    L = (R / f).read_text(errors="replace").split("\n")
    i = 0
    while i < len(L):
        m = START.search(L[i])
        if not m:
            i += 1
            continue
        j = i
        cmd = L[i][m.start() :]

        def openq(s):
            s = re.sub(r"\\.", "", s)
            return s.count('"') % 2 == 1

        here = re.search(r"<<-?\s*['\"]?(\w+)", cmd)
        term = here and here[1]
        while j + 1 < len(L) and j - i < 90:
            if term:
                j += 1
                cmd += "\n" + L[j]
                if L[j].strip() == term:
                    term = None
                continue
            if L[j].rstrip().endswith("\\") or openq(cmd):
                if L[j].strip().startswith("```") and j > i:
                    break
                j += 1
                cmd += "\n" + L[j]
                h = re.search(r"<<-?\s*['\"]?(\w+)", L[j])
                term = h and h[1]
                continue
            break
        b = BODY.search(cmd)
        if b:
            if ID in cmd:
                have += 1
            else:
                miss += 1
                rows.append(
                    (
                        f,
                        i + 1,
                        j + 1,
                        (m[1] or "api") + " " + (m[2] or ""),
                        b[1],
                        b[2].split("\n")[0],
                    )
                )
        i = j + 1
print(
    "posting commands with body: have-ID",
    have,
    "missing",
    miss,
    "files",
    len({r[0] for r in rows}),
)
for r in rows:
    print(f"{r[0].replace('skills/', '', 1)}:{r[1]}-{r[2]} | {r[3]} {r[4]} | {r[5]}")
