# -*- coding: utf-8 -*-
"""Rewrite the hard-coded working directory in every pipeline script.

The experiments were run inside one directory, and each script opens with a single line of the
form

    B = r"D:/<project>"

or `BASE`, `R`, `P`, `ROOT` in a few files. This helper replaces those lines with the directory
you pass, so a fresh clone runs without editing a hundred files by hand. It then mirrors `data/`
and `results/` into the repository root, which is where the scripts look for their inputs.

    python setup_paths.py --root /path/to/ProFuseAMP
    python setup_paths.py --root . --dry-run
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys

DIRS = ("code", "manuscript", "manuscript/figures_src", "manuscript/pptx")

# any  NAME = r"<absolute path>"  line
ASSIGN = re.compile(r'^(\s*)([A-Za-z_]\w*)\s*=\s*r?["\']([^"\']*)["\']', re.M)

# the tail of the original working directory, so the helper stays generic
OLD_TAIL = "\u6297\u83cc\u80bd20261006"


def is_root_literal(lit: str) -> bool:
    norm = lit.replace("/", "\\").rstrip("\\")
    return norm.endswith(OLD_TAIL)


def rewrite(path: str, root: str, dry: bool) -> int:
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    hits = [0]

    def sub(m):
        if not is_root_literal(m.group(3)):
            return m.group(0)
        hits[0] += 1
        return '%s%s = r"%s"' % (m.group(1), m.group(2), root)

    out = ASSIGN.sub(sub, src)
    if hits[0] and not dry and out != src:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(out)
    return hits[0]


def link_data(root: str, dry: bool) -> int:
    n = 0
    for sub in ("data", "results"):
        src_dir = os.path.join(root, sub)
        if not os.path.isdir(src_dir):
            continue
        for name in sorted(os.listdir(src_dir)):
            s = os.path.join(src_dir, name)
            d = os.path.join(root, name)
            if not os.path.isfile(s) or os.path.exists(d):
                continue
            if not dry:
                try:
                    os.link(s, d)
                except OSError:
                    shutil.copy2(s, d)
            n += 1
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.getcwd())
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.root).rstrip("\\/")
    here = os.path.dirname(os.path.abspath(__file__))
    total = files = 0
    for sub in DIRS:
        d = os.path.join(here, sub)
        if not os.path.isdir(d):
            continue
        for name in sorted(os.listdir(d)):
            if not name.endswith(".py"):
                continue
            n = rewrite(os.path.join(d, name), root, a.dry_run)
            if n:
                files += 1
                total += n
    verb = "would rewrite" if a.dry_run else "rewrote"
    print("%s %d assignment(s) across %d script(s) -> %s" % (verb, total, files, root))
    n = link_data(root, a.dry_run)
    print(("%s %d data file(s) at the root" % ("would expose", n)) if a.dry_run
          else ("exposed %d data file(s) at the root" % n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
