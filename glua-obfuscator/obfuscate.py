#!/usr/bin/env python3
"""Obfuscateur GLua maison — chiffre les chaînes, marque l'acheteur, retire les commentaires.

Ne renomme PAS les variables : un renommage fiable exige un vrai parseur Lua.
On protège donc ce qui se cherche (URLs, clés, messages, logique de licence) sans casser le code.

Usage :
    python obfuscate.py mon_addon.lua -o build/ --watermark CLIENT-1234
    python obfuscate.py lua/ -o build/ --watermark CLIENT-1234   (dossier entier)
"""
import argparse
import os
import random
import sys

# Escapes Lua courants -> octet réel. shortcut: n'implémente pas \xNN ni \u{...}, à ajouter si tes scripts en ont.
_ESC = {"n": "\n", "t": "\t", "r": "\r", "a": "\a", "b": "\b", "f": "\f", "v": "\v",
        "\\": "\\", '"': '"', "'": "'", "0": "\0"}


def _unescape(raw: str) -> bytes:
    """Transforme le contenu brut d'une chaîne courte Lua en octets."""
    out, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c == "\\" and i + 1 < len(raw):
            nxt = raw[i + 1]
            if nxt.isdigit():  # \ddd décimal, 1 à 3 chiffres
                j = i + 1
                while j < len(raw) and j < i + 4 and raw[j].isdigit():
                    j += 1
                out.append(chr(int(raw[i + 1:j])))
                i = j
                continue
            out.append(_ESC.get(nxt, nxt))
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out).encode("utf-8", "surrogatepass")


def _scan(src: str):
    """Parcourt le source et renvoie une liste de segments :
    ('code', texte), ('short', octets), ('skip', texte) pour les commentaires et longues chaînes."""
    segs, i, n = [], 0, len(src)
    buf = []

    def flush():
        if buf:
            segs.append(("code", "".join(buf)))
            buf.clear()

    while i < n:
        c = src[i]
        two = src[i:i + 2]
        # commentaire long --[[ ]] ou --[==[ ]==]
        if two == "--" and i + 2 < n and src[i + 2] == "[":
            j = i + 3
            eq = 0
            while j < n and src[j] == "=":
                eq += 1
                j += 1
            if j < n and src[j] == "[":
                close = "]" + "=" * eq + "]"
                end = src.find(close, j + 1)
                end = n if end == -1 else end + len(close)
                flush()
                segs.append(("skip", src[i:end]))
                i = end
                continue
        # commentaire de ligne
        if two == "--":
            end = src.find("\n", i)
            end = n if end == -1 else end
            flush()
            segs.append(("skip", src[i:end]))
            i = end
            continue
        # chaîne longue [[ ]] ou [==[ ]==]  (laissée telle quelle)
        if c == "[" and i + 1 < n and src[i + 1] in "[=":
            j = i + 1
            eq = 0
            while j < n and src[j] == "=":
                eq += 1
                j += 1
            if j < n and src[j] == "[":
                close = "]" + "=" * eq + "]"
                end = src.find(close, j + 1)
                if end != -1:
                    end += len(close)
                    buf.append(src[i:end])
                    i = end
                    continue
        # chaîne courte "..." ou '...'
        if c in "\"'":
            j = i + 1
            while j < n:
                if src[j] == "\\":
                    j += 2
                    continue
                if src[j] == c:
                    break
                j += 1
            flush()
            segs.append(("short", _unescape(src[i + 1:j])))
            i = j + 1
            continue
        buf.append(c)
        i += 1
    flush()
    return segs


_DECODER = (
    "local function {fn}(t)local b,s=bit.bxor,{{}} "
    "for i=1,#t do s[i]=string.char(b(t[i],{key}))end return table.concat(s)end\n")


def obfuscate(src: str, watermark: str = "", strip_comments: bool = True, seed=None) -> str:
    rnd = random.Random(seed)
    key = rnd.randint(1, 255)
    fn = "_" + "".join(rnd.choice("Il1O0") for _ in range(10))  # nom peu lisible
    out = []
    for kind, val in _scan(src):
        if kind == "short":
            enc = ",".join(str(b ^ key) for b in val)
            out.append(f"({fn}({{{enc}}}))")
        elif kind == "skip":
            out.append("\n" if (val.startswith("--[[") or val.startswith("--[=")) and "\n" in val else "")
            if not strip_comments:
                out[-1] = val
        else:
            out.append(val)
    header = _DECODER.format(fn=fn, key=key)
    if watermark:
        # marquage visible + caché (dans une chaîne chiffrée inutilisée) pour tracer un leak
        tag = ",".join(str(ord(ch) ^ key) for ch in watermark)
        header = f"-- {watermark}\n" + header + f"local _{rnd.randint(1000000,9000000)}={fn}({{{tag}}})\n"
    return header + "".join(out)


def _selftest():
    sample = 'local url="https://x.fr/api"\nprint("hi")  -- commentaire\nlocal t={["k"]="v\\n"}\n'
    res = obfuscate(sample, watermark="CLIENT-42", seed=1)
    assert "https://x.fr/api" not in res, "URL non chiffrée"
    assert "commentaire" not in res, "commentaire non retiré"
    assert "-- CLIENT-42" in res, "watermark absent"
    # vérifie que le décodeur reconstruit bien les chaînes
    import re
    key = int(re.search(r",(\d+)\)\)end", res).group(1))
    decoded = {bytes(int(x) ^ key for x in arr.split(",")) for arr in re.findall(r"\{([\d,]+)\}", res)}
    assert b"https://x.fr/api" in decoded, "URL mal chiffrée/décodée"
    assert b"v\n" in decoded, "escape \\n mal géré"
    assert b"CLIENT-42" in decoded, "watermark caché absent"
    print("selftest ok")


def main():
    ap = argparse.ArgumentParser(description="Obfuscateur GLua")
    ap.add_argument("input", nargs="?", help="fichier .lua ou dossier")
    ap.add_argument("-o", "--out", help="dossier de sortie")
    ap.add_argument("--watermark", default="", help="identifiant de l'acheteur à marquer")
    ap.add_argument("--keep-comments", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return _selftest()
    if not a.input or not a.out:
        ap.error("input et -o/--out sont requis")
    files = ([a.input] if a.input.endswith(".lua")
             else [os.path.join(r, f) for r, _, fs in os.walk(a.input) for f in fs if f.endswith(".lua")])
    if not files:
        sys.exit("Aucun fichier .lua trouvé.")
    for f in files:
        rel = os.path.basename(f) if a.input.endswith(".lua") else os.path.relpath(f, a.input)
        dst = os.path.join(a.out, rel)
        os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
        src = open(f, encoding="utf-8").read()
        open(dst, "w", encoding="utf-8").write(
            obfuscate(src, a.watermark, strip_comments=not a.keep_comments))
        print("->", dst)


if __name__ == "__main__":
    main()
