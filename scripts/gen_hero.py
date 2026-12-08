"""Procedural Black Hole x Machinarium x Hylics 2 Hero SVG generator.

Generates assets/hero-dark.svg and assets/hero-light.svg using pure Python stdlib.
All animations use deterministic SMIL keyframe counts and CSS keyframes with zero
external dependencies, zero JavaScript, and edge-feathered GitHub background blends.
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
    project_3d,
    rotate_xyz,
    smil_values,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

WIDTH = 880
HEIGHT = 300
BH_CX = 646.0
BH_CY = 146.0
R_SHADOW = 43.0

DISK_PITCH = math.radians(73.0)  # Tilted ~17 deg from edge-on
DISK_ROLL = math.radians(-11.0)


def disk_point_2d(r: float, phi: float) -> tuple[float, float, float]:
    """Project a point (r, phi) in the accretion disk plane into 2D + depth."""
    x0 = r * math.cos(phi)
    y0 = r * math.sin(phi) * math.sin(math.radians(18.0))
    z0 = -r * math.sin(phi) * math.cos(math.radians(18.0))
    cr, sr = math.cos(DISK_ROLL), math.sin(DISK_ROLL)
    rx = x0 * cr - y0 * sr
    ry = x0 * sr + y0 * cr
    sx, sy, _ = project_3d(rx, ry, z0, BH_CX, BH_CY, fov=520.0, cam_z=520.0)
    return sx, sy, z0


def build_spacetime_grid(p: dict[str, str], n_frames: int = 20) -> list[str]:
    """Generate 3D perspective warped spacetime gravity well under the black hole."""
    lines_svg: list[str] = []
    u_vals = [-190.0 + i * (380.0 / 6.0) for i in range(7)]
    v_vals = [-170.0 + i * (340.0 / 6.0) for i in range(7)]
    samples = 15

    def grid_pt(u: float, v: float, t: float) -> tuple[float, float]:
        r = math.hypot(u, v)
        # Gravity funnel depth + outward Hylics harmonic ripple
        funnel = 52.0 / math.sqrt((r / 46.0) ** 2 + 1.25)
        ripple = 3.0 * math.sin(0.065 * r - 2.0 * math.pi * t) * math.exp(-r / 190.0)
        # World coordinates tilted toward viewer
        wx = u
        wy = 34.0 + funnel - ripple
        wz = v * 0.92
        rx, ry, rz = rotate_xyz(wx, wy, wz, math.radians(-22.0), math.radians(8.0), math.radians(-6.0))
        sx, sy, _ = project_3d(rx, ry, rz, BH_CX, BH_CY + 10.0, fov=440.0, cam_z=430.0)
        return sx, sy

    # U-lines (running front-to-back)
    for idx, u in enumerate(u_vals):
        frames: list[str] = []
        vs = [-170.0 + s * (340.0 / (samples - 1)) for s in range(samples)]
        for f in range(n_frames + 1):
            t = (f % n_frames) / n_frames
            pts = [grid_pt(u, v, t) for v in vs]
            frames.append(polyline_d(pts))
        dist = abs(u) / 190.0
        stroke = p["grid_hi"] if dist < 0.45 else p["grid"]
        op = 0.68 - 0.34 * dist
        lines_svg.append(
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" '
            f'stroke-width="{fmt(1.0 - 0.25 * dist)}" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="9s" repeatCount="indefinite"/>'
            f"</path>"
        )

    # V-lines (running left-to-right)
    for idx, v in enumerate(v_vals):
        frames = []
        us = [-190.0 + s * (380.0 / (samples - 1)) for s in range(samples)]
        for f in range(n_frames + 1):
            t = (f % n_frames) / n_frames
            pts = [grid_pt(u, v, t) for u in us]
            frames.append(polyline_d(pts))
        dist = abs(v) / 170.0
        stroke = p["grid_hi"] if dist < 0.42 else p["grid"]
        op = 0.64 - 0.30 * dist
        lines_svg.append(
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" '
            f'stroke-width="{fmt(0.9 - 0.2 * dist)}" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="9s" repeatCount="indefinite"/>'
            f"</path>"
        )

    return lines_svg


def build_lensed_arches(p: dict[str, str], n_frames: int = 28) -> list[str]:
    """Build gravitational-lensed upper & lower photon arches with Hylics wave undulation."""
    svg: list[str] = []

    # Upper lensed arch configs: (base_r, amp1, amp2, freq1, freq2, span_deg, stroke, width, op, dur)
    upper_specs = [
        (54.0, 2.4, 1.3, 3, 5, (192.0, 348.0), p["accent1_deep"], 6.5, 0.32, "8s"),
        (50.5, 1.8, 1.0, 4, 6, (186.0, 354.0), p["accent1"], 3.2, 0.72, "8s"),
        (46.8, 1.1, 0.6, 5, 7, (182.0, 358.0), p["accent1_hot"], 1.5, 0.92, "8s"),
        # Delicate outer Hylics verdigris contour ribbon curving over the Einstein ring
        (63.5, 3.6, 1.9, 3, 5, (198.0, 342.0), p["accent2"], 1.15, 0.55, "11s"),
    ]

    pts_count = 22
    cr, sr = math.cos(DISK_ROLL), math.sin(DISK_ROLL)

    for base_r, a1, a2, f1, f2, (deg0, deg1), stroke, sw, op, dur in upper_specs:
        frames: list[str] = []
        angles = [
            math.radians(deg0 + i * (deg1 - deg0) / (pts_count - 1))
            for i in range(pts_count)
        ]
        for f in range(n_frames + 1):
            t = (f % n_frames) / n_frames
            pts: list[tuple[float, float]] = []
            for th in angles:
                # Taper ends into the equatorial plane
                norm = (th - angles[0]) / (angles[-1] - angles[0])
                env = math.sin(math.pi * norm) ** 0.7
                wave = (
                    a1 * math.sin(f1 * th - 2.0 * math.pi * t)
                    + a2 * math.cos(f2 * th + 4.0 * math.pi * t)
                ) * env
                r = base_r + wave
                # Slightly oblate gravitational Einstein arch
                lx = r * math.cos(th) * 1.12
                ly = r * math.sin(th) * 0.96
                rx = lx * cr - ly * sr
                ry = lx * sr + ly * cr
                pts.append((BH_CX + rx, BH_CY + ry))
            frames.append(polyline_d(pts))
        svg.append(
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" '
            f'stroke-linecap="round" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )

    # Secondary lower lensed crescent (subtle under-bending of back disk)
    lower_specs = [
        (49.5, 1.6, 0.8, 4, 6, (18.0, 162.0), p["accent1_deep"], 3.4, 0.38, "9s"),
        (46.2, 0.9, 0.5, 5, 7, (14.0, 166.0), p["accent1"], 1.6, 0.72, "9s"),
        (56.0, 2.2, 1.1, 3, 5, (26.0, 154.0), p["accent2"], 0.95, 0.40, "11s"),
    ]
    for base_r, a1, a2, f1, f2, (deg0, deg1), stroke, sw, op, dur in lower_specs:
        frames = []
        angles = [
            math.radians(deg0 + i * (deg1 - deg0) / (pts_count - 1))
            for i in range(pts_count)
        ]
        for f in range(n_frames + 1):
            t = (f % n_frames) / n_frames
            pts = []
            for th in angles:
                norm = (th - angles[0]) / (angles[-1] - angles[0])
                env = math.sin(math.pi * norm) ** 0.8
                wave = (
                    a1 * math.sin(f1 * th + 2.0 * math.pi * t)
                    + a2 * math.cos(f2 * th - 4.0 * math.pi * t)
                ) * env
                r = base_r + wave
                lx = r * math.cos(th) * 1.06
                ly = r * math.sin(th) * 0.92
                rx = lx * cr - ly * sr
                ry = lx * sr + ly * cr
                pts.append((BH_CX + rx, BH_CY + ry))
            frames.append(polyline_d(pts))
        svg.append(
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" '
            f'stroke-linecap="round" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )

    return svg


def build_accretion_disk_layers(p: dict[str, str], n_frames: int = 28) -> tuple[list[str], list[str]]:
    """Build back and front accretion disk layers + rotating Keplerian plasma arcs."""
    back_svg: list[str] = []
    front_svg: list[str] = []

    # Continuous full-disk base bands with Hylics-style radial wave ripple
    ring_specs = [
        (72.0, 2.2, 3, p["accent1_deep"], 7.5, 0.30, "10s"),
        (88.0, 2.8, 4, p["accent1"], 3.0, 0.56, "10s"),
        (108.0, 3.2, 3, p["accent1_hot"], 1.3, 0.68, "10s"),
        (128.0, 4.0, 5, p["accent1"], 1.4, 0.38, "12s"),
        (150.0, 4.6, 4, p["accent2"], 1.05, 0.42, "12s"),
    ]

    half_pts = 20
    for base_r, amp, freq, stroke, sw, op, dur in ring_specs:
        # Back half: phi in [pi, 2*pi] (sin(phi) <= 0)
        b_frames: list[str] = []
        f_frames: list[str] = []
        b_phis = [math.pi + i * math.pi / (half_pts - 1) for i in range(half_pts)]
        f_phis = [i * math.pi / (half_pts - 1) for i in range(half_pts)]

        for fr in range(n_frames + 1):
            t = (fr % n_frames) / n_frames
            b_pts = []
            for phi in b_phis:
                dr = amp * math.sin(freq * phi - 2.0 * math.pi * t)
                sx, sy, _ = disk_point_2d(base_r + dr, phi)
                b_pts.append((sx, sy))
            b_frames.append(polyline_d(b_pts))

            f_pts = []
            for phi in f_phis:
                dr = amp * math.sin(freq * phi - 2.0 * math.pi * t)
                sx, sy, _ = disk_point_2d(base_r + dr, phi)
                f_pts.append((sx, sy))
            f_frames.append(polyline_d(f_pts))

        back_svg.append(
            f'<path d="{b_frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" '
            f'stroke-linecap="round" stroke-opacity="{op * 0.72:.2f}">'
            f'<animate attributeName="d" values="{smil_values(b_frames)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )
        front_svg.append(
            f'<path d="{f_frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" '
            f'stroke-linecap="round" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(f_frames)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )

    # Keplerian sheared rotating plasma arcs (placed in both back & front-clipped layers!)
    # (radius, phi_offset, arc_span_rad, stroke, sw, op, dur, direction)
    arc_specs = [
        (60.0, 0.3, 1.35, p["accent1_hot"], 2.1, 0.90, "4.5s", 1),
        (60.0, 3.4, 1.15, p["accent1"], 1.8, 0.80, "4.5s", 1),
        (78.0, 1.2, 1.50, p["accent1_hot"], 1.7, 0.82, "6.5s", 1),
        (98.0, 2.5, 1.40, p["accent1"], 1.5, 0.70, "8.5s", 1),
        (118.0, 0.7, 1.25, p["accent2"], 1.3, 0.65, "10.5s", 1),
        (138.0, 4.1, 1.10, p["accent1_hot"], 1.1, 0.50, "12.5s", 1),
    ]
    arc_pts = 11
    for radius, phi0, span, stroke, sw, op, dur, direction in arc_specs:
        frames = []
        for fr in range(n_frames + 1):
            t = (fr % n_frames) / n_frames
            start = phi0 + direction * 2.0 * math.pi * t
            pts = []
            for i in range(arc_pts):
                phi = start + span * i / (arc_pts - 1)
                sx, sy, _ = disk_point_2d(radius, phi)
                pts.append((sx, sy))
            frames.append(polyline_d(pts))
        elem = (
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" '
            f'stroke-linecap="round" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</path>"
        )
        back_svg.append(elem)
        front_svg.append(elem)

    return back_svg, front_svg


def build_machinarium_astrolabe_and_debris(p: dict[str, str], n_frames: int = 28) -> list[str]:
    """Build hand-etched Machinarium brass astrolabe rings, ticks, rivets & orbiting debris."""
    svg: list[str] = []

    # Outer tilted drafting astrolabe ring (static rotated ellipse with etched ticks)
    roll_deg = -11.0
    svg.append(f'<g transform="rotate({roll_deg} {fmt(BH_CX)} {fmt(BH_CY)})">')
    svg.append(
        f'<ellipse cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" rx="184" ry="86" '
        f'fill="none" stroke="{p["border_brass"]}" stroke-width="0.9" '
        f'stroke-dasharray="4 5" stroke-opacity="0.55"/>'
    )
    svg.append(
        f'<ellipse cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" rx="176" ry="80" '
        f'fill="none" stroke="{p["grid_hi"]}" stroke-width="0.6" stroke-opacity="0.65"/>'
    )
    # Etched degree ticks around the outer astrolabe ring
    for i in range(24):
        ang = i * (2.0 * math.pi / 24.0)
        x1 = BH_CX + 180.0 * math.cos(ang)
        y1 = BH_CY + 83.0 * math.sin(ang)
        tick_len = 6.5 if i % 3 == 0 else 3.2
        x2 = BH_CX + (180.0 + tick_len) * math.cos(ang)
        y2 = BH_CY + (83.0 + tick_len * 0.55) * math.sin(ang)
        col = p["accent1"] if i % 6 == 0 else p["border_brass"]
        op = "0.75" if i % 6 == 0 else "0.45"
        svg.append(
            f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" '
            f'stroke="{col}" stroke-width="0.9" stroke-opacity="{op}"/>'
        )
        if i % 6 == 0:
            svg.append(
                f'<circle cx="{fmt(x2)}" cy="{fmt(y2)}" r="1.8" fill="{p["bg"]}" '
                f'stroke="{p["accent1"]}" stroke-width="0.9" stroke-opacity="0.8"/>'
            )
    svg.append("</g>")

    # Orbiting low-poly wireframe octahedron satellite + brass debris motes
    sat_frames: list[str] = []
    sat_op_frames: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        orbit_phi = 2.0 * math.pi * t + 0.5
        sx, sy, sz = disk_point_2d(156.0, orbit_phi)
        # Rotate small diamond/octahedron locally
        ang = 4.0 * math.pi * t
        r_obj = 5.5
        top = (sx, sy - r_obj)
        bot = (sx, sy + r_obj)
        left = (sx - r_obj * math.cos(ang), sy + 1.5 * math.sin(ang))
        right = (sx + r_obj * math.cos(ang), sy - 1.5 * math.sin(ang))
        d = (
            f"M{fmt_pt(*top)}L{fmt_pt(*right)}L{fmt_pt(*bot)}L{fmt_pt(*left)}Z"
            f"M{fmt_pt(*left)}L{fmt_pt(*right)}"
        )
        sat_frames.append(d)
        # Fade slightly when in back half behind hole
        sat_op_frames.append("0.35" if sz > 0 and math.hypot(sx - BH_CX, sy - BH_CY) < 55 else "0.95")

    svg.append(
        f'<path d="{sat_frames[0]}" fill="none" stroke="{p["accent2"]}" stroke-width="1.2" '
        f'stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(sat_frames)}" dur="13s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="{smil_values(sat_op_frames)}" dur="13s" repeatCount="indefinite"/>'
        f"</path>"
    )

    # 4 orbiting brass & verdigris motes
    motes = [
        (86.0, 0.4, 2.0, p["accent1_hot"], "7s"),
        (114.0, 2.3, 1.7, p["accent2"], "9.5s"),
        (144.0, 4.4, 2.2, p["accent1"], "12s"),
        (166.0, 5.5, 1.5, p["ink"], "14s"),
    ]
    for mr, phi0, rad, col, dur in motes:
        cx_vals: list[str] = []
        cy_vals: list[str] = []
        op_vals: list[str] = []
        for fr in range(n_frames + 1):
            t = (fr % n_frames) / n_frames
            sx, sy, sz = disk_point_2d(mr, phi0 + 2.0 * math.pi * t)
            cx_vals.append(fmt(sx))
            cy_vals.append(fmt(sy))
            behind = sz > 0 and math.hypot(sx - BH_CX, sy - BH_CY) < R_SHADOW + 2.0
            op_vals.append("0.05" if behind else "0.88")
        svg.append(
            f'<circle cx="{cx_vals[0]}" cy="{cy_vals[0]}" r="{fmt(rad)}" fill="{col}">'
            f'<animate attributeName="cx" values="{smil_values(cx_vals)}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="cy" values="{smil_values(cy_vals)}" dur="{dur}" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="{smil_values(op_vals)}" dur="{dur}" repeatCount="indefinite"/>'
            f"</circle>"
        )

    # Corner print-registration crosses (+) & Machinarium telemetry readout
    crosses = [(22, 22), (858, 22), (22, 278), (858, 278)]
    for cx, cy in crosses:
        svg.append(
            f'<path d="M{cx-4},{cy}L{cx+4},{cy}M{cx},{cy-4}L{cx},{cy+4}" '
            f'stroke="{p["ink_dim"]}" stroke-width="0.9" stroke-opacity="0.65"/>'
        )
    svg.append(
        f'<text x="844" y="274" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" '
        f'letter-spacing="1.1" fill="{p["ink_dim"]}">r_s = 2GM/c²  ·  KERR a* 0.94</text>'
    )
    return svg


def build_typography(p: dict[str, str]) -> list[str]:
    """Build left-side editorial typography, brass etched rule, and kinetic cursor."""
    svg: list[str] = []

    # Soft radial legibility plate under left copy so text stays razor sharp
    svg.append(
        '<ellipse cx="220" cy="148" rx="225" ry="120" fill="url(#text-backdrop)"/>'
    )

    # Eyebrow status tag
    svg.append(
        f'<circle cx="46" cy="78" r="3.2" fill="{p["accent2"]}" class="pulse-dot"/>'
        f'<circle cx="46" cy="78" r="6.5" fill="none" stroke="{p["accent2"]}" stroke-width="0.9" class="pulse-ring"/>'
        f'<text x="60" y="81.5" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" '
        f'letter-spacing="1.6" fill="{p["ink_muted"]}">00 // SINGULARITY.SYS</text>'
    )

    # Main hero hook (always 100% visible & crisp from t=0)
    svg.append(
        f'<text x="42" y="136" font-family="{FONT_SANS}" font-size="34" font-weight="700" '
        f'letter-spacing="-0.8" fill="{p["ink"]}">'
        f'heyy, architt here '
        f'<tspan fill="{p["accent1"]}" class="heart-beat">&lt;3</tspan>'
        f'<tspan font-family="{FONT_MONO}" font-weight="400" fill="{p["accent2"]}" class="cursor-blink"> _</tspan>'
        f'</text>'
    )

    # Etched Machinarium brass underline with terminal diamond rivet
    svg.append(
        f'<line x1="44" y1="154" x2="366" y2="154" stroke="{p["border_brass"]}" '
        f'stroke-width="1.2" stroke-opacity="0.88"/>'
        f'<polygon points="370,154 374,150.5 378,154 374,157.5" fill="{p["accent1"]}" opacity="0.92"/>'
        f'<circle cx="44" cy="154" r="2.2" fill="{p["accent1"]}"/>'
    )

    # Focus strip
    svg.append(
        f'<text x="44" y="184" font-family="{FONT_MONO}" font-size="12" font-weight="500" '
        f'letter-spacing="0.3" fill="{p["ink"]}">'
        f'c++ &amp; software engineering'
        f'<tspan fill="{p["accent1"]}">  ·  </tspan>'
        f'indie game dev'
        f'<tspan fill="{p["accent1"]}">  ·  </tspan>'
        f'open source'
        f'</text>'
    )

    # Subtle bottom micro telemetry strip
    svg.append(
        f'<line x1="44" y1="208" x2="292" y2="208" stroke="{p["border"]}" stroke-width="0.9"/>'
        f'<circle cx="44" cy="224" r="1.6" fill="{p["ink_dim"]}"/>'
        f'<text x="53" y="227" font-family="{FONT_MONO}" font-size="10" letter-spacing="1.0" '
        f'fill="{p["ink_dim"]}">EVENT HORIZON  ·  PROCEDURAL VECTOR ENGINE</text>'
    )
    return svg


def render_hero(mode: str) -> str:
    """Render complete hero SVG for 'dark' or 'light' mode."""
    p = PALETTES[mode]

    # Front half-plane clip polygon aligned to DISK_ROLL around (BH_CX, BH_CY)
    # Local front half is y >= 0; rotate a large rectangle (x in [-320,320], y in [0,320]) by DISK_ROLL
    cr, sr = math.cos(DISK_ROLL), math.sin(DISK_ROLL)
    rect_corners = [(-320.0, 0.0), (320.0, 0.0), (320.0, 320.0), (-320.0, 320.0)]
    clip_pts = " ".join(
        fmt_pt(BH_CX + x * cr - y * sr, BH_CY + x * sr + y * cr)
        for x, y in rect_corners
    )

    defs = f"""
  <defs>
    <style>
      .pulse-dot {{ animation: dotPulse 3.2s ease-in-out infinite; }}
      .pulse-ring {{ transform-box: fill-box; transform-origin: center; animation: ringExpand 3.2s ease-out infinite; }}
      .heart-beat {{ animation: heartGlow 2.8s ease-in-out infinite; }}
      .cursor-blink {{ animation: blink 1.15s steps(1, end) infinite; }}
      .photon-breathe {{ animation: photonPulse 4.2s ease-in-out infinite; }}
      @keyframes dotPulse {{ 0%, 100% {{ opacity: 0.75; }} 50% {{ opacity: 1; }} }}
      @keyframes ringExpand {{ 0% {{ opacity: 0.7; transform: scale(0.7); }} 100% {{ opacity: 0; transform: scale(1.9); }} }}
      @keyframes heartGlow {{ 0%, 100% {{ opacity: 0.85; }} 50% {{ opacity: 1; }} }}
      @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
      @keyframes photonPulse {{ 0%, 100% {{ opacity: 0.78; }} 50% {{ opacity: 1; }} }}
    </style>

    <linearGradient id="fade-x" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#000"/>
      <stop offset="4.5%" stop-color="#fff"/>
      <stop offset="95.5%" stop-color="#fff"/>
      <stop offset="100%" stop-color="#000"/>
    </linearGradient>
    <linearGradient id="fade-y" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#000"/>
      <stop offset="7%" stop-color="#fff"/>
      <stop offset="91%" stop-color="#fff"/>
      <stop offset="100%" stop-color="#000"/>
    </linearGradient>
    <mask id="mask-x">
      <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#fade-x)"/>
    </mask>
    <mask id="mask-y">
      <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#fade-y)"/>
    </mask>

    <radialGradient id="bh-halo" cx="50%" cy="50%" r="50%">
      <stop offset="18%" stop-color="{p['accent1_hot']}" stop-opacity="0.34"/>
      <stop offset="42%" stop-color="{p['accent1']}" stop-opacity="0.16"/>
      <stop offset="72%" stop-color="{p['accent2']}" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{p['bg']}" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="void-grad" cx="50%" cy="50%" r="50%">
      <stop offset="76%" stop-color="{p['void']}"/>
      <stop offset="95%" stop-color="{p['void']}"/>
      <stop offset="100%" stop-color="{p['accent1_deep']}" stop-opacity="0.45"/>
    </radialGradient>

    <radialGradient id="text-backdrop" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="{p['bg']}" stop-opacity="0.92"/>
      <stop offset="68%" stop-color="{p['bg']}" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="{p['bg']}" stop-opacity="0"/>
    </radialGradient>

    <clipPath id="front-half-clip">
      <polygon points="{clip_pts}"/>
    </clipPath>
  </defs>"""

    grid_svg = "\n    ".join(build_spacetime_grid(p))
    lensing_svg = "\n    ".join(build_lensed_arches(p))
    back_disk, front_disk = build_accretion_disk_layers(p)
    back_disk_svg = "\n    ".join(back_disk)
    front_disk_svg = "\n    ".join(front_disk)
    astrolabe_svg = "\n    ".join(build_machinarium_astrolabe_and_debris(p))
    typo_svg = "\n    ".join(build_typography(p))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="heyy, architt here &lt;3 — procedural black hole hero">
{defs}
  <rect width="{WIDTH}" height="{HEIGHT}" fill="{p['bg']}"/>

  <g mask="url(#mask-x)"><g mask="url(#mask-y)">
    <!-- Ambient relativistic glow -->
    <ellipse cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" rx="210" ry="132" fill="url(#bh-halo)"/>

    <!-- Warped spacetime gravity well -->
    <g>
    {grid_svg}
    </g>

    <!-- Back half of accretion disk + rotating Keplerian arcs (occluded behind event horizon) -->
    <g>
    {back_disk_svg}
    </g>

    <!-- Gravitational-lensed upper & lower photon arches -->
    <g>
    {lensing_svg}
    </g>

    <!-- Event horizon singularity core & photon ring -->
    <circle cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" r="{fmt(R_SHADOW)}" fill="url(#void-grad)"/>
    <circle cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" r="{fmt(R_SHADOW + 1.4)}" fill="none" stroke="{p['accent1_hot']}" stroke-width="1.3" class="photon-breathe"/>
    <circle cx="{fmt(BH_CX)}" cy="{fmt(BH_CY)}" r="{fmt(R_SHADOW + 3.2)}" fill="none" stroke="{p['accent1']}" stroke-width="0.7" stroke-opacity="0.45"/>

    <!-- Front half of accretion disk & arcs slicing cleanly across the shadow -->
    <g clip-path="url(#front-half-clip)">
    {front_disk_svg}
    </g>

    <!-- Machinarium brass astrolabe, orbiting debris & registration ticks -->
    <g>
    {astrolabe_svg}
    </g>

    <!-- Left editorial typography -->
    <g>
    {typo_svg}
    </g>
  </g></g>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for mode in ("dark", "light"):
        out = ASSETS / f"hero-{mode}.svg"
        content = render_hero(mode)
        out.write_text(content, encoding="utf-8")
        print(f"wrote {out.name}: {len(content.encode('utf-8')) / 1024:.1f} KB")


if __name__ == "__main__":
    main()
