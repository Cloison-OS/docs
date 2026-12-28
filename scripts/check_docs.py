#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Contrôles du corpus de conception CloisonOS (bibliothèque standard uniquement).

- liens relatifs et ancres des fichiers Markdown ;
- ADR : nom, numérotation continue, titre, ligne de statut, présence dans l'index ;
- principes : plage d'ADR à jour ; open-questions.md : ADR cités existants ;
- hygiène : UTF-8, fins de ligne LF, fin de fichier, pas d'espace en fin de ligne ;
- aucune mention d'assistant d'IA ni de fichier de configuration d'assistant versionné.

Usage : python3 -I scripts/check_docs.py (depuis la racine du dépôt).
"""
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

ROOT = Path.cwd()
DECISIONS = ROOT / "docs" / "decisions"
ERRORS = []

# Termes interdits (assistant d'IA), assemblés pour ne pas figurer tels quels ici.
FORBIDDEN = re.compile("|".join(["cl" + "aude", "anth" + "ropic"]), re.I)
FORBIDDEN_PATHS = re.compile(r"(^|/)(\.cl" + r"aude/|CL" + r"AUDE\.md$)", re.I)


def error(path, line, msg):
    where = f"{path}:{line}" if line else str(path)
    ERRORS.append(f"{where}: {msg}")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
    return [Path(p) for p in out.stdout.decode().split("\0") if p]


def slug(heading):
    """Ancre GitHub d'un titre : minuscules, ponctuation retirée, espaces en tirets."""
    text = re.sub(r"[`*_]|\[([^\]]*)\]\([^)]*\)", r"\1", heading.strip()).lower()
    kept = []
    for ch in text:
        cat = unicodedata.category(ch)
        if ch in " -" or cat[0] in "LN" or cat == "Mn":
            kept.append(ch)
    return "".join(kept).replace(" ", "-")


def anchors(path, cache={}):
    if path not in cache:
        seen, result = {}, set()
        in_code = False
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("```"):
                in_code = not in_code
            m = None if in_code else re.match(r"#{1,6}\s+(.*?)\s*#*$", line)
            if m:
                s = slug(m.group(1))
                n = seen.get(s, 0)
                seen[s] = n + 1
                result.add(s if n == 0 else f"{s}-{n}")
        cache[path] = result
    return cache[path]


def check_text(path):
    raw = (ROOT / path).read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        error(path, 0, f"pas en UTF-8 ({e})")
        return None
    if b"\r\n" in raw:
        error(path, 0, "fins de ligne CRLF")
    if raw and not raw.endswith(b"\n"):
        error(path, 0, "pas de saut de ligne final")
    for i, line in enumerate(text.splitlines(), 1):
        if line != line.rstrip(" \t"):
            error(path, i, "espace en fin de ligne")
        if FORBIDDEN.search(line):
            error(path, i, "mention d'un assistant d'IA")
    return text


def check_links(path, text):
    in_code = False
    for i, line in enumerate(text.splitlines(), 1):
        if line.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        line = re.sub(r"`[^`]*`", "", line)
        for target in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", line):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue  # URL externe, courriel
            file_part, _, anchor = target.partition("#")
            dest = (ROOT / path).parent / unquote(file_part) if file_part else ROOT / path
            dest = dest.resolve()
            if not dest.exists():
                error(path, i, f"lien cassé : {target}")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                error(path, i, f"ancre introuvable : {target}")


def check_adrs():
    files = sorted(DECISIONS.glob("ADR-*.md"))
    numbers = []
    for f in files:
        m = re.fullmatch(r"ADR-(\d{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md", f.name)
        rel = f.relative_to(ROOT)
        if not m:
            error(rel, 0, "nom attendu ADR-NNNN-mots-en-minuscules.md")
            continue
        num = m.group(1)
        numbers.append(int(num))
        lines = f.read_text(encoding="utf-8").splitlines()
        if not lines or not re.match(rf"# ADR-{num} — \S", lines[0]):
            error(rel, 1, f"titre attendu « # ADR-{num} — … »")
        if not any(re.match(r"- \*\*Statut\*\* : \S", l) for l in lines[:6]):
            error(rel, 0, "ligne « - **Statut** : … » absente des premières lignes")
    expected = list(range(1, len(numbers) + 1))
    if sorted(numbers) != expected:
        error(DECISIONS.relative_to(ROOT), 0, f"numérotation non continue : {sorted(numbers)}")

    index = (DECISIONS / "README.md").read_text(encoding="utf-8")
    for f in files:
        if f"]({f.name})" not in index:
            error((DECISIONS / "README.md").relative_to(ROOT), 0, f"{f.name} absent de l'index")

    last = max(numbers, default=0)
    principes = ROOT / "docs" / "architecture" / "principes.md"
    m = re.search(r"ADR-0001 … ADR-(\d{4})", principes.read_text(encoding="utf-8"))
    if not m or int(m.group(1)) != last:
        error(principes.relative_to(ROOT), 0, f"plage d'ADR à mettre à jour (dernier : ADR-{last:04d})")

    oq = ROOT / "docs" / "open-questions.md"
    for i, line in enumerate(oq.read_text(encoding="utf-8").splitlines(), 1):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("| A") and len(cells) >= 4:
            for ref in re.findall(r"\b(\d{4})\b", cells[-1]):
                if int(ref) not in numbers:
                    error(oq.relative_to(ROOT), i, f"ADR {ref} inexistant")


def main():
    files = tracked()
    for p in files:
        if FORBIDDEN_PATHS.search(str(p)):
            error(p, 0, "fichier de configuration d'assistant versionné")
        if p.suffix in {".md", ".txt", ".yml", ".yaml", ".py", ".svg", ".sh"} or p.name in {"LICENSE"}:
            text = check_text(p)
            if text is not None and p.suffix == ".md":
                check_links(p, text)
    check_adrs()
    for e in ERRORS:
        print(f"ÉCHEC : {e}")
    print(f"{len(files)} fichiers, {len(ERRORS)} erreur(s)")
    return 1 if ERRORS else 0


if __name__ == "__main__":
    sys.exit(main())
