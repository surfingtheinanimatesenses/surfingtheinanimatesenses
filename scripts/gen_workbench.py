"""Studio Workbench & Clockwork Orrery SVG generator.

Generates assets/workbench-dark.svg and assets/workbench-light.svg (880x228):
- Left panel: 03 // CORE ARSENAL with live oscillating analog brass tube meters
- Right panel: 04 // IN ORBIT with meshed Machinarium clockwork gears & Hylics moon
"""

from __future__ import annotations

import math
from pathlib import Path

from theme import (
    FONT_MONO,
    FONT_SANS,
    PALETTES,
    fmt,
    fmt_pt,
    polyline_d,
    smil_values,
    xml_escape,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

WIDTH = 880
HEIGHT = 228


def gear_path(cx: float, cy: float, teeth: int, r_outer: float, r_inner: float) -> str:
    """Generate a crisp trapezoidal-tooth clockwork gear path centered at (cx, cy)."""
    pts: list[tuple[float, float]] = []
    step = 2.0 * math.pi / teeth
    for i in range(teeth):
        a0 = i * step
        # 4 points per tooth: root-start, tip-start, tip-end, root-end
        a_rs = a0 + step * 0.10
        a_ts = a0 + step * 0.22
        a_te = a0 + step * 0.52
        a_re = a0 + step * 0.64
        pts.append((cx + r_inner * math.cos(a_rs), cy + r_inner * math.sin(a_rs)))
        pts.append((cx + r_outer * math.cos(a_ts), cy + r_outer * math.sin(a_ts)))
        pts.append((cx + r_outer * math.cos(a_te), cy + r_outer * math.sin(a_te)))
        pts.append((cx + r_inner * math.cos(a_re), cy + r_inner * math.sin(a_re)))
    return polyline_d(pts, closed=True)


def crescent_path(cx: float, cy: float, r: float, tilt: float) -> str:
    """Build a crisp pointed crescent-moon closed polygon path with identical vertex count."""
    pts: list[tuple[float, float]] = []
    # Outer arc from -110 deg to +110 deg (11 pts)
    for i in range(11):
        a = tilt + math.radians(-110.0 + i * (220.0 / 10.0))
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # Inner concave arc returning from +110 deg back to -110 deg (9 interior pts -> sharp tips)
    for i in range(1, 10):
        u = i / 10.0
        a = tilt + math.radians(110.0 - u * 220.0)
        # Pinch inner radius cleanly to r at both horn tips (u=0, u=1) and curve inward at center
        pinch = math.sin(math.pi * u)
        ri = r * (1.0 - 0.56 * pinch)
        pts.append((cx + ri * math.cos(a), cy + ri * math.sin(a)))
    return polyline_d(pts, closed=True)


def _plate_chrome(p: dict[str, str], x0: float, w: float, accent_x: float) -> list[str]:
    """Architectural plate border, Machinarium rivets, and top brass accent."""
    return [
        f'<rect x="{fmt(x0 + 0.5)}" y="0.5" width="{fmt(w - 1)}" height="{HEIGHT - 1}" rx="10" fill="{p["card_bg"]}" stroke="{p["border"]}" stroke-width="1"/>',
        f'<rect x="{fmt(accent_x)}" y="0.5" width="44" height="2" rx="1" fill="{p["accent1"]}"/>',
        f'<circle cx="{fmt(x0 + 11)}" cy="11" r="1.4" fill="{p["border_brass"]}"/>',
        f'<circle cx="{fmt(x0 + w - 11)}" cy="11" r="1.4" fill="{p["border_brass"]}"/>',
        f'<circle cx="{fmt(x0 + 11)}" cy="{HEIGHT - 11}" r="1.4" fill="{p["border_brass"]}"/>',
        f'<circle cx="{fmt(x0 + w - 11)}" cy="{HEIGHT - 11}" r="1.4" fill="{p["border_brass"]}"/>',
    ]


def build_arsenal_panel(p: dict[str, str]) -> list[str]:
    """Left panel: 03 // CORE ARSENAL with oscillating analog brass meters."""
    svg = _plate_chrome(p, 0.0, 432.0, 24.0)
    svg.append(
        f'<text x="24" y="29" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.3" fill="{p["ink_dim"]}">03 // CORE ARSENAL</text>'
        f'<circle cx="322" cy="25.5" r="2.5" fill="{p["accent2"]}" class="act-pulse"/>'
        f'<text x="408" y="29" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="0.8" fill="{p["ink_muted"]}">SIGNAL PATCH</text>'
        f'<line x1="24" y1="42" x2="408" y2="42" stroke="{p["border"]}" stroke-width="0.8"/>'
    )

    rows = [
        ("C++20 / 23", "systems · templates · engines", 0.90, p["accent1"], "4.4s", 0.0),
        ("Python", "fastapi · tooling · proc svg", 0.86, p["accent2"], "5.2s", 1.1),
        ("JavaScript", "canvas · 2d physics · web", 0.82, p["accent1"], "4.8s", 2.2),
        ("Indie Games", "rigid bodies · meshes · shaders", 0.84, p["accent2"], "5.6s", 3.3),
        ("Linux & OSS", "shell · git · open source", 0.80, p["accent1"], "6.0s", 4.1),
    ]

    track_x = 304.0
    track_w = 104.0
    n_frames = 24

    for idx, (label, sub, level, col, dur, phase) in enumerate(rows):
        y = 69.0 + idx * 31.0
        svg.append(
            f'<text x="24" y="{fmt(y)}" font-family="{FONT_MONO}" font-size="11" font-weight="700" fill="{p["ink"]}">{xml_escape(label)}</text>'
            f'<text x="108" y="{fmt(y)}" font-family="{FONT_MONO}" font-size="9.5" fill="{p["ink_muted"]}">{xml_escape(sub)}</text>'
        )
        # Analog brass tube meter housing
        bar_y = y - 8.0
        svg.append(
            f'<rect x="{fmt(track_x)}" y="{fmt(bar_y)}" width="{fmt(track_w)}" height="9" rx="2.5" '
            f'fill="{p["viewport_bg"]}" stroke="{p["border_brass"]}" stroke-width="0.8"/>'
        )
        # Tick notches inside meter
        for t_i in range(1, 5):
            tx = track_x + track_w * (t_i / 5.0)
            svg.append(
                f'<line x1="{fmt(tx)}" y1="{fmt(bar_y + 1)}" x2="{fmt(tx)}" y2="{fmt(bar_y + 3.5)}" '
                f'stroke="{p["grid_hi"]}" stroke-width="0.7"/>'
            )

        # Oscillating fill width & glowing phosphor cursor needle
        w_vals: list[str] = []
        cx_vals: list[str] = []
        for fr in range(n_frames + 1):
            t = (fr % n_frames) / n_frames
            lvl = level + 0.045 * math.sin(2.0 * math.pi * t + phase)
            fw = max(12.0, min(track_w - 6.0, track_w * lvl))
            w_vals.append(fmt(fw))
            cx_vals.append(fmt(track_x + fw))

        svg.append(
            f'<rect x="{fmt(track_x + 2)}" y="{fmt(bar_y + 2)}" width="{w_vals[0]}" height="5" rx="1.5" '
            f'fill="{col}" fill-opacity="0.72">'
            f'<animate attributeName="width" values="{smil_values(w_vals)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</rect>"
            f'<circle cx="{cx_vals[0]}" cy="{fmt(bar_y + 4.5)}" r="2.2" fill="{p["accent1_hot"]}">'
            f'<animate attributeName="cx" values="{smil_values(cx_vals)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</circle>"
        )

    return svg


def build_orrery_panel(p: dict[str, str]) -> list[str]:
    """Right panel: 04 // IN ORBIT with Machinarium clockwork gears & Hylics moon."""
    x0 = 448.0
    svg = _plate_chrome(p, x0, 432.0, x0 + 24.0)

    svg.append(
        f'<text x="{fmt(x0 + 24)}" y="29" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.3" fill="{p["ink_dim"]}">04 // IN ORBIT</text>'
        f'<circle cx="{fmt(x0 + 408)}" cy="25.5" r="2.5" fill="{p["accent2"]}" class="act-pulse"/>'
    )

    # Editorial studio status column
    tx = x0 + 24.0
    svg.append(
        f'<text x="{fmt(tx)}" y="66" font-family="{FONT_SANS}" font-size="18" font-weight="700" letter-spacing="-0.3" fill="{p["ink"]}">making weird worlds</text>'
    )
    entries = [
        ("building", "indie games &amp; physics toys", p["accent1"], 96.0),
        ("digging", "c++ engines &amp; shaders", p["accent2"], 134.0),
    ]
    for key, val, col, ey in entries:
        svg.append(
            f'<polygon points="{fmt(tx)},{fmt(ey - 3.5)} {fmt(tx + 3.5)},{fmt(ey - 7)} {fmt(tx + 7)},{fmt(ey - 3.5)} {fmt(tx + 3.5)},{fmt(ey)}" fill="{col}"/>'
            f'<text x="{fmt(tx + 13)}" y="{fmt(ey - 0.5)}" font-family="{FONT_MONO}" font-size="9.5" font-weight="700" letter-spacing="0.8" fill="{col}">{key.upper()}</text>'
            f'<text x="{fmt(tx + 13)}" y="{fmt(ey + 14.5)}" font-family="{FONT_SANS}" font-size="11.5" fill="{p["ink_muted"]}">{val}</text>'
        )

    svg.append(
        f'<text x="{fmt(tx)}" y="178" font-family="{FONT_SANS}" font-size="11" fill="{p["ink_muted"]}">'
        f'inspired from hylics, machinarium <tspan fill="{p["accent1"]}" font-weight="600">&lt;3</tspan>'
        f'</text>'
    )

    svg.append(
        f'<line x1="{fmt(tx)}" y1="194" x2="{fmt(x0 + 226)}" y2="194" stroke="{p["border"]}" stroke-width="0.8"/>'
        f'<text x="{fmt(tx)}" y="209" font-family="{FONT_MONO}" font-size="9" letter-spacing="0.9" fill="{p["ink_dim"]}">STATUS: ACTIVE  ·  OPEN TO COLLAB</text>'
    )

    # Right Orrery viewport (x=688, y=42, w=168, h=160)
    vx, vy, vw, vh = 688.0, 42.0, 168.0, 160.0
    vcx, vcy = vx + vw * 0.5, vy + vh * 0.5
    svg.append(
        f'<rect x="{fmt(vx)}" y="{fmt(vy)}" width="{fmt(vw)}" height="{fmt(vh)}" rx="6" '
        f'fill="{p["viewport_bg"]}" stroke="{p["border_brass"]}" stroke-width="0.9"/>'
    )

    # Viewport interior clipped cleanly
    svg.append('<g clip-path="url(#orrery-clip)">')
    # Crosshairs & corner dots
    svg.append(
        f'<line x1="{fmt(vx + 6)}" y1="{fmt(vcy)}" x2="{fmt(vx + vw - 6)}" y2="{fmt(vcy)}" stroke="{p["grid"]}" stroke-width="0.6" stroke-dasharray="2 3"/>'
        f'<line x1="{fmt(vcx)}" y1="{fmt(vy + 6)}" x2="{fmt(vcx)}" y2="{fmt(vy + vh - 6)}" stroke="{p["grid"]}" stroke-width="0.6" stroke-dasharray="2 3"/>'
    )

    # Hylics undulating contour halo behind gears (28 frames)
    n_frames = 28
    contour_frames: list[str] = []
    pts_n = 24
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        pts = []
        for i in range(pts_n):
            th = 2.0 * math.pi * i / pts_n
            r = 58.0 + 4.5 * math.sin(3.0 * th - 2.0 * math.pi * t) + 2.2 * math.cos(5.0 * th + 4.0 * math.pi * t)
            pts.append((vcx + r * math.cos(th), vcy + r * 0.88 * math.sin(th)))
        contour_frames.append(polyline_d(pts, closed=True))
    svg.append(
        f'<path d="{contour_frames[0]}" fill="none" stroke="{p["accent2_dim"]}" stroke-width="1.0" stroke-opacity="0.65">'
        f'<animate attributeName="d" values="{smil_values(contour_frames)}" dur="9s" repeatCount="indefinite"/>'
        f"</path>"
    )

    # Meshed Clockwork Gears: exact 12:8 ratio, distance D = 48.0, R1=28.8, R2=19.2
    g1x, g1y = 752.0, 134.0
    ang_mesh = math.radians(-35.0)
    g2x = g1x + 48.0 * math.cos(ang_mesh)
    g2y = g1y + 48.0 * math.sin(ang_mesh)

    g1_d = gear_path(g1x, g1y, 12, 32.5, 25.1)
    g2_d = gear_path(g2x, g2y, 8, 22.9, 15.5)

    # Primary 12-tooth brass gear (CW 12s)
    svg.append(
        f'<g>'
        f'<animateTransform attributeName="transform" type="rotate" from="0 {fmt(g1x)} {fmt(g1y)}" to="360 {fmt(g1x)} {fmt(g1y)}" dur="12s" repeatCount="indefinite"/>'
        f'<path d="{g1_d}" fill="{p["accent1"]}" fill-opacity="0.12" stroke="{p["accent1"]}" stroke-width="1.25" stroke-linejoin="round"/>'
        f'<circle cx="{fmt(g1x)}" cy="{fmt(g1y)}" r="15" fill="none" stroke="{p["border_brass"]}" stroke-width="0.9"/>'
        f'<line x1="{fmt(g1x - 15)}" y1="{fmt(g1y)}" x2="{fmt(g1x + 15)}" y2="{fmt(g1y)}" stroke="{p["border_brass"]}" stroke-width="1.0"/>'
        f'<line x1="{fmt(g1x)}" y1="{fmt(g1y - 15)}" x2="{fmt(g1x)}" y2="{fmt(g1y + 15)}" stroke="{p["border_brass"]}" stroke-width="1.0"/>'
        f'<circle cx="{fmt(g1x)}" cy="{fmt(g1y)}" r="4.2" fill="{p["viewport_bg"]}" stroke="{p["accent1_hot"]}" stroke-width="1.2"/>'
        f"</g>"
    )

    # Secondary 8-tooth verdigris pinion gear (CCW 8s, phase-offset half tooth for exact meshing)
    svg.append(
        f'<g>'
        f'<animateTransform attributeName="transform" type="rotate" from="22.5 {fmt(g2x)} {fmt(g2y)}" to="-337.5 {fmt(g2x)} {fmt(g2y)}" dur="8s" repeatCount="indefinite"/>'
        f'<path d="{g2_d}" fill="{p["accent2"]}" fill-opacity="0.14" stroke="{p["accent2"]}" stroke-width="1.2" stroke-linejoin="round"/>'
        f'<circle cx="{fmt(g2x)}" cy="{fmt(g2y)}" r="7.5" fill="none" stroke="{p["accent2"]}" stroke-width="0.8" stroke-opacity="0.7"/>'
        f'<circle cx="{fmt(g2x)}" cy="{fmt(g2y)}" r="3.0" fill="{p["viewport_bg"]}" stroke="{p["accent2"]}" stroke-width="1.1"/>'
        f"</g>"
    )

    # Orbiting Hylics Crescent Moon & counter-orbiting mote (28 frames)
    moon_frames: list[str] = []
    mote_cx: list[str] = []
    mote_cy: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        ang = 2.0 * math.pi * t
        mx = vcx + 58.0 * math.cos(ang)
        my = vcy + 48.0 * math.sin(ang)
        moon_frames.append(crescent_path(mx, my, 8.2, ang + 0.6))
        mx2 = vcx + 58.0 * math.cos(ang + math.pi)
        my2 = vcy + 48.0 * math.sin(ang + math.pi)
        mote_cx.append(fmt(mx2))
        mote_cy.append(fmt(my2))

    svg.append(
        f'<path d="{moon_frames[0]}" fill="{p["accent1_hot"]}" stroke="{p["accent1_deep"]}" stroke-width="0.9">'
        f'<animate attributeName="d" values="{smil_values(moon_frames)}" dur="10s" repeatCount="indefinite"/>'
        f"</path>"
        f'<circle cx="{mote_cx[0]}" cy="{mote_cy[0]}" r="2.4" fill="{p["accent2"]}">'
        f'<animate attributeName="cx" values="{smil_values(mote_cx)}" dur="10s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(mote_cy)}" dur="10s" repeatCount="indefinite"/>'
        f"</circle>"
    )

    svg.append("</g>")
    return svg


def render_workbench(mode: str) -> str:
    """Render complete Studio Workbench & Orrery SVG."""
    p = PALETTES[mode]
    left_svg = "\n  ".join(build_arsenal_panel(p))
    right_svg = "\n  ".join(build_orrery_panel(p))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Studio Workbench and Clockwork Orrery">
  <defs>
    <style>
      .act-pulse {{ animation: actPulse 3.0s ease-in-out infinite; }}
      @keyframes actPulse {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 1; }} }}
    </style>
    <clipPath id="orrery-clip">
      <rect x="688" y="42" width="168" height="160" rx="6"/>
    </clipPath>
  </defs>

  {left_svg}
  {right_svg}
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        out = ASSETS / f"workbench-{mode}.svg"
        content = render_workbench(mode)
        out.write_text(content, encoding="utf-8")
        print(f"wrote {out.name}: {len(content.encode('utf-8')) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
