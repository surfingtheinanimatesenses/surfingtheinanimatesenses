"""Minimal animated footer SVG generator (Machinarium brass rule + gravitational pulse wave)."""

from __future__ import annotations

import math
from pathlib import Path

from theme import FONT_MONO, PALETTES, fmt, polyline_d, smil_values

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

WIDTH = 880
HEIGHT = 64


def render_footer(mode: str) -> str:
    """Render minimal procedural footer SVG for dark or light GitHub canvas."""
    p = PALETTES[mode]
    n_frames = 30
    samples = 48
    x0, x1 = 76.0, 438.0
    base_y = 32.0

    wave_frames: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        pulse_x = x0 + t * (x1 - x0)
        pts: list[tuple[float, float]] = []
        for i in range(samples):
            u = i / (samples - 1)
            x = x0 + u * (x1 - x0)
            # Periodic wrap-around distance so pulse loops seamlessly across boundary
            dx = x - pulse_x
            span = x1 - x0
            if dx > span * 0.5:
                dx -= span
            elif dx < -span * 0.5:
                dx += span
            env = math.exp(-(dx * dx) / (2.0 * 24.0 * 24.0))
            y = base_y - 8.0 * env * math.sin(0.18 * dx)
            pts.append((x, y))
        wave_frames.append(polyline_d(pts))

    # Orbiting mini-singularity dot on the left glyph (cx=40, cy=32)
    gx, gy = 40.0, 32.0
    ox_vals: list[str] = []
    oy_vals: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        ang = 2.0 * math.pi * t
        lx, ly = 16.0 * math.cos(ang), 5.5 * math.sin(ang)
        ox_vals.append(fmt(gx + lx * 0.96 - ly * 0.28))
        oy_vals.append(fmt(gy + lx * 0.28 + ly * 0.96))

    # Fine Machinarium ticks along the brass baseline
    ticks = []
    for i in range(18):
        tx = x0 + i * ((x1 - x0) / 17.0)
        th = 4.5 if i % 4 == 0 else 2.2
        ticks.append(
            f'<line x1="{fmt(tx)}" y1="{fmt(base_y)}" x2="{fmt(tx)}" y2="{fmt(base_y + th)}" '
            f'stroke="{p["border_brass"]}" stroke-width="0.8" stroke-opacity="0.55"/>'
        )
    ticks_svg = "\n    ".join(ticks)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="procedural svg footer">
  <defs>
    <linearGradient id="f-fade-x" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000"/>
      <stop offset="3.5%" stop-color="#fff"/>
      <stop offset="96.5%" stop-color="#fff"/>
      <stop offset="100%" stop-color="#000"/>
    </linearGradient>
    <mask id="f-mask-x">
      <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#f-fade-x)"/>
    </mask>
  </defs>

  <rect width="{WIDTH}" height="{HEIGHT}" fill="{p['bg']}"/>

  <g mask="url(#f-mask-x)">
    <!-- Left miniature singularity glyph -->
    <g transform="rotate(-16 {fmt(gx)} {fmt(gy)})">
      <ellipse cx="{fmt(gx)}" cy="{fmt(gy)}" rx="16" ry="5.5" fill="none" stroke="{p['border_brass']}" stroke-width="1"/>
    </g>
    <circle cx="{fmt(gx)}" cy="{fmt(gy)}" r="5" fill="{p['void']}" stroke="{p['accent1']}" stroke-width="1.1"/>
    <circle cx="{ox_vals[0]}" cy="{oy_vals[0]}" r="1.8" fill="{p['accent2']}">
      <animate attributeName="cx" values="{smil_values(ox_vals)}" dur="5.5s" repeatCount="indefinite"/>
      <animate attributeName="cy" values="{smil_values(oy_vals)}" dur="5.5s" repeatCount="indefinite"/>
    </circle>

    <!-- Machinarium brass baseline + traveling pulse wave -->
    <line x1="{fmt(x0)}" y1="{fmt(base_y)}" x2="{fmt(x1)}" y2="{fmt(base_y)}" stroke="{p['border']}" stroke-width="0.9"/>
    <circle cx="{fmt(x1)}" cy="{fmt(base_y)}" r="1.6" fill="{p['border_brass']}"/>
    {ticks_svg}
    <path d="{wave_frames[0]}" fill="none" stroke="{p['accent1']}" stroke-width="1.3" stroke-linecap="round" stroke-opacity="0.88">
      <animate attributeName="d" values="{smil_values(wave_frames)}" dur="6.0s" repeatCount="indefinite"/>
    </path>

    <!-- Right minimal label -->
    <text x="856" y="35.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="0.6" fill="{p['ink_dim']}">surfingtheinanimatesenses  ·  procedural svg  ·  zero ai raster</text>
  </g>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        out = ASSETS / f"footer-{mode}.svg"
        content = render_footer(mode)
        out.write_text(content, encoding="utf-8")
        print(f"wrote {out.name}: {len(content.encode('utf-8')) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
