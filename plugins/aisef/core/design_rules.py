#!/usr/bin/env python3
"""AISEF design_rules (R-08, 0.20): o que o design_check passou a enxergar com tokens 0.2.

- cores em hsl(), oklch(), nomes CSS e classes Tailwind (paleta padrao e valor arbitrario [#...]);
- tamanho de fonte, espacamento, raio e sombra fora da escala dos tokens;
- var(--x) usada e nunca definida;
- fonte de reserva so a declarada em fonts.fallback (Arial e Helvetica deixam de passar sempre);
- fonte que nao carrega (self_host sem o arquivo ou sem @font-face);
- contraste dos papeis de cada tema (4,5:1 texto, 3:1 elemento de interface).
Tudo deterministico e sem modelo. Tokens 0.1 continuam com o scan antigo (so hex, rgb e familia).
"""
import math
import os
import re

HSL_RE = re.compile(r"\bhsla?\(\s*(-?[\d.]+)(?:deg)?\s*[, ]\s*([\d.]+)%\s*[, ]\s*([\d.]+)%")
OKLCH_RE = re.compile(r"\boklch\(\s*([\d.]+)(%?)\s+([\d.]+)\s+(-?[\d.]+)")
NAMED = {"red": "ff0000", "blue": "0000ff", "green": "008000", "white": "ffffff", "black": "000000", "gray": "808080",
         "grey": "808080", "purple": "800080", "orange": "ffa500", "yellow": "ffff00", "pink": "ffc0cb", "navy": "000080",
         "teal": "008080", "silver": "c0c0c0", "maroon": "800000", "olive": "808000", "lime": "00ff00", "aqua": "00ffff",
         "fuchsia": "ff00ff", "violet": "ee82ee", "indigo": "4b0082", "crimson": "dc143c", "tomato": "ff6347",
         "gold": "ffd700", "coral": "ff7f50", "salmon": "fa8072", "tan": "d2b48c", "brown": "a52a2a"}
NAMED_RE = re.compile(r"(?:^|[;{\s])(?:color|background(?:-color)?|border(?:-[a-z]+)?-color|border|outline(?:-color)?|fill|stroke)"
                      r"\s*:\s*[^;}\n]*?\b(" + "|".join(NAMED) + r")\b", re.I)
TW_PALETTE = ("slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|"
              "purple|fuchsia|pink|rose")
TW_RE = re.compile(r"(?<![\w-])(?:[a-z]+:)*(bg|text|border|ring|fill|stroke|from|via|to|outline|decoration|divide|shadow|accent|caret)"
                   r"-(?:(" + TW_PALETTE + r")-(\d{2,3})|\[(#[0-9a-fA-F]{3,8})\])(?![\w-])")
SIZE_PROPS = {"font-size": "font_size", "padding": "spacing", "margin": "spacing", "gap": "spacing", "row-gap": "spacing",
              "column-gap": "spacing", "border-radius": "radius"}
SIZE_RE = re.compile(r"(?<![\w-])(font-size|padding(?:-(?:top|right|bottom|left|inline|block))?|margin(?:-(?:top|right|bottom|left|inline|block))?|"
                     r"gap|row-gap|column-gap|border-radius)\s*:\s*([^;}\n]+)", re.I)
LEN_RE = re.compile(r"(-?[\d.]+)(px|rem|em)\b")
SHADOW_RE = re.compile(r"(?<![\w-])box-shadow\s*:\s*([^;}\n]+)", re.I)
VAR_USE_RE = re.compile(r"var\(\s*(--[\w-]+)")
VAR_DEF_RE = re.compile(r"(?<![\w-])(--[\w-]+)\s*:")
CSS_GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-sans-serif", "ui-serif",
               "ui-monospace", "ui-rounded", "inherit", "initial", "unset", "revert", "emoji", "math", "var"}


# ---------------------------------------------------------------------------- cor
def _clamp(x):
    return max(0, min(255, int(round(x))))


def hsl_hex(h, s, l):
    h, s, l = float(h) % 360 / 360, float(s) / 100, float(l) / 100
    if s == 0:
        v = _clamp(l * 255)
        return "%02x%02x%02x" % (v, v, v)

    def f(p, q, t):
        t %= 1
        return p + (q - p) * 6 * t if t < 1 / 6 else q if t < 1 / 2 else p + (q - p) * (2 / 3 - t) * 6 if t < 2 / 3 else p
    q = l * (1 + s) if l < 0.5 else l + s - l * s
    p = 2 * l - q
    return "%02x%02x%02x" % tuple(_clamp(f(p, q, h + d) * 255) for d in (1 / 3, 0, -1 / 3))


def oklch_hex(L, pct, C, H):
    L = float(L) / (100 if pct else 1)
    a, b = float(C) * math.cos(math.radians(float(H))), float(C) * math.sin(math.radians(float(H)))
    l_, m_, s_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, \
        (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
           -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    enc = lambda c: 12.92 * c if c <= 0.0031308 else 1.055 * max(c, 0) ** (1 / 2.4) - 0.055  # noqa: E731
    return "%02x%02x%02x" % tuple(_clamp(enc(c) * 255) for c in lin)


def luminance(hx):
    hx = hx.lstrip("#")[:6]
    if len(hx) == 3:
        hx = "".join(c * 2 for c in hx)
    ch = [int(hx[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# pares de papeis: (texto, fundo, minimo). 4,5:1 para texto; 3:1 para elemento de interface (borda de campo, icone).
PAIRS = [("fg", "bg", 4.5), ("fg", "surface", 4.5), ("muted", "surface", 4.5), ("muted", "bg", 4.5),
         ("on-accent", "accent", 4.5), ("accent", "surface", 4.5), ("danger", "surface", 4.5), ("success", "surface", 4.5),
         ("warning", "surface", 4.5), ("fg", "surface-2", 4.5)]


def theme_contrast(tokens):
    """[{theme, fg, bg, ratio, min}] dos pares de papeis que nao atingem o minimo (WCAG 1.4.3 e 1.4.11)."""
    out = []
    for name, th in (tokens.get("themes") or {}).items():
        for fg, bg, mn in PAIRS:
            if fg in th and bg in th:
                r = contrast(th[fg], th[bg])
                if r + 1e-9 < mn:
                    out.append({"theme": name, "fg": fg, "bg": bg, "ratio": round(r, 2), "min": mn})
    return out


# ---------------------------------------------------------------------------- escala
def _px(v, unit):
    return float(v) * (16 if unit in ("rem", "em") else 1)


def allowed_sizes(tokens):
    def vals(d):
        return {round(_px(*m.groups()), 2) for x in (d or {}).values() for m in [LEN_RE.search(str(x))] if m}
    sp = vals(tokens.get("spacing")) | {0.0, 1.0}   # 1px de borda/ajuste fino e comum e nao e espacamento
    return {"font_size": vals((tokens.get("typography") or {}).get("scale")), "spacing": sp,
            "radius": vals(tokens.get("radius")) | {0.0, 9999.0, 999.0}}


def _theme_colors(tokens):
    return {v.lower().lstrip("#")[:6] for th in (tokens.get("themes") or {}).values() for v in th.values()}


def scan_v2(project, files, tokens, colors, norm_hex):
    """Violacoes extras dos tokens 0.2. `colors` = cores permitidas (hex normalizado, ja com os temas)."""
    sizes = allowed_sizes(tokens)
    shadows = {re.sub(r"\s+", " ", v.strip().lower()) for v in (tokens.get("shadows") or {}).values()}
    names = " ".join(list((tokens.get("colors") or {}).keys()) + [k for th in (tokens.get("themes") or {}).values() for k in th]).lower()
    found, uses, defs = [], [], set()
    for rel in files:
        try:
            with open(os.path.join(project, rel), encoding="utf-8", errors="replace") as fh:
                lines = fh.read().splitlines()
        except OSError:
            continue
        for n, line in enumerate(lines, 1):
            defs.update(VAR_DEF_RE.findall(line))
            uses.extend((rel, n, v) for v in VAR_USE_RE.findall(line))
            for m in HSL_RE.finditer(line):
                if hsl_hex(*m.groups()) not in colors:
                    found.append({"file": rel, "line": n, "kind": "color", "value": m.group(0) + ")"})
            for m in OKLCH_RE.finditer(line):
                if oklch_hex(*m.groups()) not in colors:
                    found.append({"file": rel, "line": n, "kind": "color", "value": m.group(0) + ")"})
            for m in NAMED_RE.finditer(line):
                if NAMED[m.group(1).lower()] not in colors:
                    found.append({"file": rel, "line": n, "kind": "color", "value": m.group(1)})
            for m in TW_RE.finditer(line):
                # valor arbitrario [#...] ja e pego pelo scan de hex; aqui so a paleta padrao que os tokens nao mapeiam
                if not m.group(4) and m.group(2) not in names:
                    found.append({"file": rel, "line": n, "kind": "color", "value": m.group(0)})
            for m in SIZE_RE.finditer(line):
                prop, kind = m.group(1).lower(), None
                kind = "font_size" if prop == "font-size" else "radius" if prop == "border-radius" else "spacing"
                if not sizes[kind]:
                    continue
                for v in LEN_RE.finditer(m.group(2)):
                    if "var(" in m.group(2) or "calc(" in m.group(2):
                        break
                    if round(abs(_px(*v.groups())), 2) not in sizes[kind]:
                        found.append({"file": rel, "line": n, "kind": kind, "value": "%s: %s" % (prop, v.group(0))})
            if shadows:
                for m in SHADOW_RE.finditer(line):
                    val = re.sub(r"\s+", " ", m.group(1).strip().lower())
                    if val not in shadows and val not in ("none", "inherit", "unset") and not val.startswith("var("):
                        found.append({"file": rel, "line": n, "kind": "shadow", "value": m.group(1).strip()})
    for rel, n, v in uses:
        if v not in defs:
            found.append({"file": rel, "line": n, "kind": "var", "value": "var(%s) nunca definida" % v})
    return found


def font_loading(project, files, tokens):
    """DESIGN-FONT-NOT-LOADED: familia dos tokens servida pelo projeto (self_host) sem arquivo ou sem @font-face."""
    f = tokens.get("fonts") or {}
    if f.get("delivery") != "self_host":
        return []
    out = []
    for p in f.get("files") or []:
        if not any(os.path.isfile(os.path.join(project, base, p)) for base in ("", "public", "static", "assets")) and \
                not any(fn.endswith(os.path.basename(p)) for dp, _d, fs in os.walk(project) if ".git" not in dp and "node_modules" not in dp for fn in fs):
            out.append({"kind": "font-load", "value": "arquivo de fonte ausente: %s" % p})
    text = ""
    for rel in files:
        try:
            with open(os.path.join(project, rel), encoding="utf-8", errors="replace") as fh:
                text += fh.read().lower()
        except OSError:
            pass
    for fam in set((tokens.get("typography") or {}).get("families", {}).values()):
        first = fam.split(",")[0].strip().strip("\"'").lower()
        # familia que nenhuma pagina usa (ex.: a fonte de um PDF, embutida nele) nao precisa de @font-face
        if first and not re.search(r"font-family\s*:[^;{}]*" + re.escape(first), text):
            continue
        if first and not re.search(r"@font-face\s*{[^}]*font-family\s*:\s*[\"']?" + re.escape(first), text):
            out.append({"kind": "font-load", "value": "sem @font-face para %s: a pagina cai na fonte de reserva" % first})
    return out


def generic_fonts(tokens):
    """Com tokens 0.2, so os genericos do CSS e o fonts.fallback declarado passam (Arial deixa de passar sempre)."""
    return CSS_GENERIC | {x.strip().lower() for x in (tokens.get("fonts") or {}).get("fallback", [])}
