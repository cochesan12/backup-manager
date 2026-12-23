#!/usr/bin/env python3
"""Crea respaldos ZIP y verifica su integridad con SHA-256."""
import argparse, hashlib, zipfile
from datetime import datetime
from pathlib import Path

def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()

ap = argparse.ArgumentParser(description=__doc__)
sub = ap.add_subparsers(dest="cmd", required=True)
c = sub.add_parser("create")
c.add_argument("folders", nargs="+", type=Path)
c.add_argument("--dest", type=Path, default=Path("backups"))
sub.add_parser("verify").add_argument("zipfile", type=Path)
a = ap.parse_args()

if a.cmd == "create":
    missing = [str(f) for f in a.folders if not f.is_dir()]
    if missing:
        ap.error(f"no son carpetas: {', '.join(missing)}")
    a.dest.mkdir(parents=True, exist_ok=True)
    out = a.dest / f"backup-{datetime.now():%Y%m%d-%H%M%S}.zip"
    skip = a.dest.resolve()
    with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as z:
        for i, folder in enumerate(a.folders):
            root = folder.resolve()
            for p in root.rglob("*"):
                if p.is_file() and not p.is_symlink() and skip not in p.parents:
                    z.write(p, f"{i}-{root.name}/{p.relative_to(root).as_posix()}")
    Path(f"{out}.sha256").write_text(digest(out))
    print(f"Creado: {out}")
else:
    try:
        ok = Path(f"{a.zipfile}.sha256").read_text().strip() == digest(a.zipfile)
        with zipfile.ZipFile(a.zipfile) as z:
            ok = ok and z.testzip() is None
    except (OSError, zipfile.BadZipFile):
        ok = False
    print("Íntegro" if ok else "DAÑADO o sin verificación")
    raise SystemExit(0 if ok else 1)
