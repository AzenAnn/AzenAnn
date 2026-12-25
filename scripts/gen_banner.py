#!/usr/bin/env python3
"""Build the profile banner (assets/banner.svg) with the Azen logo inlined.
Standard library only. Run once, or after editing PHRASES / text below:
    python scripts/gen_banner.py
"""
import html
import re

PALETTE = ["#2563EB", "#9333EA", "#EF4444", "#F59E0B", "#10B981", "#06B6D4"]
INK, MUTED, LINE = "#1F2328", "#6B7280", "#E3E5E8"
MONO = "JetBrains Mono, SFMono-Regular, Consolas, Menlo, monospace"
SANS = "-apple-system, Segoe UI, Helvetica, Arial, sans-serif"

# typed lines in the banner: (text, colour)
PHRASES = [
    ("code · math · engineering", "#2563EB"),
    ("AI agents & embodied intelligence", "#9333EA"),
    ("XCPC · open textbooks in Typst", "#DC2626"),
    ("from A to z, one commit a day", "#059669"),
]
TAGLINE = "SYSU CS / AI  ·  AI Agents  ·  Embodied AI  ·  Robotics  ·  Deep Learning"

CW = 12.0          # monospace char width at font-size 20 (forced via textLength)
TYPE, HOLD, DEL, GAP = 0.085, 1.9, 0.035, 0.35


def logo_inner(path="assets/azen-logo.svg"):
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"<title>.*?</title>", "", s)
    s = re.sub(r'<rect width="400" height="400"[^>]*/>', "", s)
    return s[s.index("<g transform"):s.rindex("</svg>")].strip()


def typing(x0, y):
    """Typewriter effect: one clipped <text> per phrase + a shared cursor."""
    total = sum(len(t) * (TYPE + DEL) + HOLD + GAP for t, _ in PHRASES)
    out, cursor_t, cursor_x = [], [], []
    t0 = 0.0
    for i, (text, colour) in enumerate(PHRASES):
        n = len(text)
        times, widths = [0.0], [0.0]
        for k in range(1, n + 1):                      # typing
            times.append(t0 + k * TYPE); widths.append(k * CW)
        t_hold = t0 + n * TYPE + HOLD
        for k in range(n - 1, -1, -1):                 # deleting
            times.append(t_hold + (n - k) * DEL); widths.append(k * CW)
        if times[1] == 0:
            times.pop(0); widths.pop(0)
        cursor_t += times[1:] if i else times
        cursor_x += widths[1:] if i else widths
        kt = ";".join(f"{t / total:.4f}" for t in times)
        vals = ";".join(f"{w:.1f}" for w in widths)
        # static fallback (no SMIL): show the first phrase in full
        w0 = n * CW if i == 0 else 0
        out.append(f'''
    <clipPath id="type{i}"><rect x="{x0}" y="{y - 22}" width="{w0}" height="30">
      <animate attributeName="width" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/>
    </rect></clipPath>
    <text clip-path="url(#type{i})" x="{x0}" y="{y}" font-size="20" fill="{colour}" textLength="{n * CW:.1f}" lengthAdjust="spacingAndGlyphs">{html.escape(text)}</text>''')
        t0 = t_hold + n * DEL + GAP
    kt = ";".join(f"{t / total:.4f}" for t in cursor_t)
    vals = ";".join(f"{x0 + w:.1f}" for w in cursor_x)
    x_static = x0 + len(PHRASES[0][0]) * CW + 2
    out.append(f'''
    <rect class="cur" x="{x_static:.1f}" y="{y - 17}" width="11" height="21" rx="2" fill="{INK}">
      <animate attributeName="x" dur="{total:.2f}s" repeatCount="indefinite" calcMode="discrete" keyTimes="{kt}" values="{vals}"/>
    </rect>''')
    return "".join(out)


def floating_glyphs():
    glyphs = [("Σ", 742, 70, 30, 0), ("λ", 820, 104, 26, 1), ("{ }", 760, 158, 22, 3),
              ("π", 852, 196, 28, 2), ("01", 860, 236, 18, 5), ("∫", 688, 196, 30, 4),
              ("</>", 846, 54, 16, 0)]
    out = []
    for k, (g, x, y, size, ci) in enumerate(glyphs):
        dur = 4.2 + (k % 3) * 1.1
        fam = f' font-family="{MONO}"' if g in ("{ }", "01", "</>") else ""
        out.append(f'<text class="fl"{fam} style="animation-duration:{dur:.1f}s;animation-delay:-{k * 0.7:.1f}s" '
                   f'x="{x}" y="{y}" font-size="{size}" fill="{PALETTE[ci]}" fill-opacity=".22" '
                   f'text-anchor="middle">{g.replace("<", "&lt;").replace(">", "&gt;")}</text>')
    return "\n    ".join(out)


def pills(x, y):
    out, w, gap = [], 30, 7
    for i, c in enumerate(PALETTE):
        out.append(f'<rect x="{x + i * (w + gap)}" y="{y}" width="{w}" height="8" rx="4" fill="{c}"/>')
    return "".join(out)


def build():
    W, H = 900, 260
    css = """
    .cur { animation: blink 1.1s steps(1) infinite; }
    @keyframes blink { 50% { opacity: 0; } }
    .fl { animation: float 5s ease-in-out infinite; }
    @keyframes float { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-7px); } }
    @media (prefers-reduced-motion: reduce) { .cur, .fl { animation: none; } }
    """
    tx = 300
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="Azen — code · math · engineering">
  <title>Azen — code · math · engineering</title>
  <style>{css}</style>
  <defs>
    <pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse">
      <circle cx="9" cy="9" r="1.2" fill="#D1D5DB"/>
    </pattern>
    <linearGradient id="dotfade" x1="0" x2="1" y1="0" y2="0">
      <stop offset=".35" stop-color="#fff" stop-opacity="0"/>
      <stop offset="1" stop-color="#fff" stop-opacity=".9"/>
    </linearGradient>
    <mask id="dotmask"><rect width="{W}" height="{H}" fill="url(#dotfade)"/></mask>
    <clipPath id="card"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18"/></clipPath>
  </defs>

  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="#FFFFFF"/>
  <g clip-path="url(#card)">
    <rect width="{W}" height="{H}" fill="url(#dots)" mask="url(#dotmask)"/>
  </g>
  <rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" fill="none" stroke="{LINE}" stroke-width="1.5"/>

  <g font-family="Cambria Math, STIX Two Math, Times New Roman, serif">
    {floating_glyphs()}
  </g>

  <svg x="40" y="36" width="230" height="205" viewBox="60 85 280 250">
    {logo_inner()}
  </svg>

  <text x="{tx}" y="82" font-family="{MONO}" font-size="16" fill="{MUTED}">// hello, world — I'm</text>
  <text x="{tx - 3}" y="140" font-family="{SANS}" font-size="60" font-weight="800" fill="{INK}" letter-spacing="1">Azen</text>
  <g font-family="{MONO}">
    <text x="{tx}" y="184" font-size="20" font-weight="700" fill="{PALETTE[4]}">$</text>{typing(tx + 24, 184)}
  </g>
  {pills(tx, 204)}
  <text x="{tx}" y="238" font-family="{SANS}" font-size="14" fill="{MUTED}">{TAGLINE}</text>
</svg>
'''


if __name__ == "__main__":
    with open("assets/banner.svg", "w", encoding="utf-8") as f:
        f.write(build())
    print("assets/banner.svg written")
