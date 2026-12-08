"""Live GitHub Contribution Diorama with Machinarium Josef (+ Bird) & Hylics 2 Wayne.

Fetches live contribution calendar from GitHub (with deterministic offline fallback),
renders the 53x7 green commit matrix, and animates two authentic procedural characters:
  - Upper ridge (L->R): Machinarium's Josef (big dome helmet, binocular goggles,
    rimmed flange, skinny ribbed tin torso, pincer arms) + flying mechanical bird
  - Lower rail (R->L): Hylics 2's Wayne (acid-lemon crescent-moon head, popped
    midnight-cobalt jacket, long lanky striding legs)
"""

from __future__ import annotations

import datetime
import math
import re
import urllib.error
import urllib.request
from pathlib import Path

from theme import (
    CONTRIB_COLORS,
    FONT_MONO,
    PALETTES,
    fmt,
    fmt_pt,
    polyline_d,
    smil_values,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

WIDTH = 880
HEIGHT = 316

GRID_X0 = 42.5
PITCH_X = 15.0
GRID_Y0 = 128.0
PITCH_Y = 14.0
CELL_SIZE = 11.2
N_COLS = 53


def _fallback_grid() -> tuple[list[list[int]], str]:
    """Deterministic fallback matrix matching Archit's general activity rhythm."""
    grid = [[0 for _ in range(7)] for _ in range(N_COLS)]
    samples = [
        (34, 1, 1), (34, 3, 2), (35, 2, 3), (35, 4, 2), (36, 1, 2), (36, 5, 1),
        (40, 2, 1), (45, 3, 2), (46, 1, 3), (46, 4, 2), (47, 2, 4), (48, 0, 2),
        (48, 3, 3), (49, 1, 4), (49, 4, 3), (50, 2, 3), (51, 3, 2), (52, 1, 2),
    ]
    for c, r, lvl in samples:
        grid[c][r] = lvl
    return grid, "143"


def fetch_contributions(username: str) -> tuple[list[list[int]], str]:
    """Fetch live 52-week contribution matrix from GitHub profile calendar endpoint."""
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "surfingtheinanimatesenses-readme-gen"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            html = resp.read().decode("utf-8", errors="ignore")
    except (urllib.error.URLError, TimeoutError, OSError):
        return _fallback_grid()

    pairs = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
    if not pairs:
        rev = re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html)
        pairs = [(d, lvl) for lvl, d in rev]

    if not pairs:
        return _fallback_grid()

    parsed: list[tuple[datetime.date, int]] = []
    for d_str, lvl_str in pairs:
        try:
            parsed.append((datetime.date.fromisoformat(d_str), max(0, min(4, int(lvl_str)))))
        except ValueError:
            continue

    if not parsed:
        return _fallback_grid()

    parsed.sort(key=lambda item: item[0])
    min_date = parsed[0][0]
    start_sunday = min_date - datetime.timedelta(days=(min_date.weekday() + 1) % 7)
    max_col = max((d - start_sunday).days // 7 for d, _ in parsed)
    col_offset = max(0, max_col - (N_COLS - 1))

    grid = [[0 for _ in range(7)] for _ in range(N_COLS)]
    for d, lvl in parsed:
        col = (d - start_sunday).days // 7 - col_offset
        row = (d.weekday() + 1) % 7
        if 0 <= col < N_COLS and 0 <= row < 7:
            grid[col][row] = lvl

    h2 = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total_str = h2.group(1) if h2 else str(sum(lvl for _, lvl in parsed))
    return grid, total_str


def _portal_fade(t: float) -> float:
    """Smooth 0->1->0 fade with zero-opacity buffer across portal teleport seam."""
    if t < 0.025 or t > 0.975:
        return 0.0
    if t < 0.075:
        return (t - 0.025) / 0.05
    if t > 0.925:
        return (0.975 - t) / 0.05
    return 1.0


def build_backdrop_and_rails(p: dict[str, str]) -> list[str]:
    """Draw subtle Machinarium domes, circular sky arcs, rails, and portals."""
    svg: list[str] = []

    # Subtle Machinarium etched wireframe sky arcs & distant domes
    svg.append(
        f'<g stroke="{p["grid"]}" fill="none" stroke-width="0.8" opacity="0.65">'
        f'<path d="M90,122 A110,75 0 0,1 285,122"/>'
        f'<path d="M515,122 A130,82 0 0,1 740,122"/>'
        f'</g>'
    )
    hill_pts = [
        (30, 120), (88, 108), (146, 115), (210, 99), (275, 111), (345, 104),
        (420, 117), (495, 101), (570, 112), (645, 97), (720, 109), (788, 102), (848, 120),
    ]
    svg.append(
        f'<path d="{polyline_d(hill_pts)}" fill="none" stroke="{p["grid"]}" stroke-width="0.95" stroke-opacity="0.75"/>'
    )
    svg.append(
        f'<g stroke="{p["grid_hi"]}" fill="none" stroke-width="0.9" opacity="0.52">'
        f'<path d="M188,120 L188,100 A14,14 0 0,1 216,100 L216,120"/>'
        f'<line x1="202" y1="86" x2="202" y2="77"/>'
        f'<circle cx="202" cy="75.5" r="1.6"/>'
        f'<rect x="640" y="96" width="9" height="24"/>'
        f'<path d="M656,120 L656,103 A11,11 0 0,1 678,103 L678,120"/>'
        f"</g>"
    )

    # Top ridge rail (y=122) and bottom promenade rail (y=278)
    for ry in (122.0, 278.0):
        svg.append(
            f'<line x1="30" y1="{fmt(ry)}" x2="850" y2="{fmt(ry)}" stroke="{p["border_brass"]}" stroke-width="0.9" stroke-opacity="0.72"/>'
        )
        for col in range(0, N_COLS, 4):
            tx = GRID_X0 + col * PITCH_X + CELL_SIZE * 0.5
            svg.append(
                f'<line x1="{fmt(tx)}" y1="{fmt(ry)}" x2="{fmt(tx)}" y2="{fmt(ry + 3.2)}" '
                f'stroke="{p["border_brass"]}" stroke-width="0.7" stroke-opacity="0.5"/>'
            )

    # Portals at ends of both lanes
    portals = [
        (28.0, 102.0, p["accent1"]),
        (852.0, 102.0, p["accent1"]),
        (28.0, 256.0, p["accent2"]),
        (852.0, 256.0, p["accent2"]),
    ]
    for px, py, col in portals:
        svg.append(
            f'<ellipse cx="{fmt(px)}" cy="{fmt(py)}" rx="4.4" ry="17" fill="{p["void"]}" '
            f'stroke="{col}" stroke-width="1.2" stroke-opacity="0.88"/>'
            f'<ellipse cx="{fmt(px)}" cy="{fmt(py)}" rx="2.0" ry="11.5" fill="{col}" fill-opacity="0.24"/>'
        )

    return svg


def build_green_matrix(
    grid: list[list[int]],
    p: dict[str, str],
    mode: str,
) -> list[str]:
    """Render the 53x7 live green contribution squares + synchronized scanner sweep."""
    colors = CONTRIB_COLORS[mode]
    svg: list[str] = []

    scan_x = []
    scan_op = []
    for fr in range(49):
        ts = ((fr % 48) / 48.0 + 0.18) % 1.0
        scan_x.append(fmt(38.0 + 804.0 * ts - 6.0))
        scan_op.append(f"{0.09 * _portal_fade(ts):.2f}")
    svg.append(
        f'<rect x="{scan_x[0]}" y="{fmt(GRID_Y0 - 2)}" width="13" height="{fmt(7 * PITCH_Y + 1)}" rx="3" '
        f'fill="{p["accent2"]}" fill-opacity="{scan_op[0]}">'
        f'<animate attributeName="x" values="{smil_values(scan_x)}" dur="14s" repeatCount="indefinite"/>'
        f'<animate attributeName="fill-opacity" values="{smil_values(scan_op)}" dur="14s" repeatCount="indefinite"/>'
        f"</rect>"
    )

    for col in range(N_COLS):
        cx = GRID_X0 + col * PITCH_X
        for row in range(7):
            lvl = grid[col][row]
            cy = GRID_Y0 + row * PITCH_Y
            fill = colors[lvl]
            cls = ' class="cell-glow"' if lvl >= 3 else ""
            stroke_attr = f' stroke="{colors[4]}" stroke-width="0.45" stroke-opacity="0.6"' if lvl >= 3 else ""
            svg.append(
                f'<rect x="{fmt(cx)}" y="{fmt(cy)}" width="{fmt(CELL_SIZE)}" height="{fmt(CELL_SIZE)}" '
                f'rx="2.3" fill="{fill}"{stroke_attr}{cls}/>'
            )

    return svg


def build_josef_and_bird(col_peaks: list[int], p: dict[str, str], mode: str) -> list[str]:
    """Machinarium's Josef + flying mechanical bird running L->R (48 frames)."""
    n_frames = 48
    dur = "14s"
    ground_y = 122.0

    peak_xs = [
        GRID_X0 + c * PITCH_X + CELL_SIZE * 0.5
        for c, lvl in enumerate(col_peaks)
        if lvl >= 2
    ]

    # Authentic Machinarium weathered tin & oxidized brass palette
    tin_light = "#c7bfb1" if mode == "dark" else "#b2aa9c"
    tin_mid = "#9e9688" if mode == "dark" else "#8a8275"
    brass_rim = "#c88442" if mode == "dark" else "#a86224"
    goggle_housing = "#2a2623"
    goggle_lens = "#ffe6a6"
    ink = "#201c19" if mode == "dark" else "#1a1714"

    # Josef keyframes
    j_leg_b, j_leg_f = [], []
    j_arm_b, j_arm_f = [], []
    j_torso, j_ribs, j_collar = [], [], []
    j_dome, j_cap, j_seam = [], [], []
    g1_cx, g1_cy, g2_cx, g2_cy = [], [], [], []

    # Little Mechanical Bird keyframes
    b_wing_b, b_body, b_beak, b_wing_f, b_feet, b_ant = [], [], [], [], [], []
    be1_cx, be1_cy, be2_cx, be2_cy = [], [], [], []

    op_frames: list[str] = []

    for fr in range(n_frames + 1):
        t = ((fr % n_frames) / n_frames + 0.18) % 1.0
        bx = 42.0 + 796.0 * t
        hop = min(13.0, sum(9.2 * math.exp(-((bx - px) / 14.0) ** 2) for px in peak_xs))
        stride = 12.0 * math.pi * t
        bob = abs(math.sin(stride)) * 1.4

        foot_y = ground_y - hop
        hip_y = foot_y - 11.5 - bob
        sh_y = hip_y - 11.5
        lean = 1.4 + 0.06 * hop

        # Skinny cylindrical ribbed tin-can torso (9px wide)
        tx = bx + lean * 0.4
        j_torso.append(
            polyline_d([(tx - 4.5, sh_y), (tx + 4.5, sh_y), (bx + 4.8, hip_y), (bx - 4.8, hip_y)], closed=True)
        )
        # 3 accordion ribs across torso (fixed 3-segment M/L signature)
        r_segs = []
        for ry_off in (3.2, 6.2, 9.0):
            rx_l = tx - 4.4
            rx_r = tx + 4.4
            ry = sh_y + ry_off
            r_segs.append(f"M{fmt_pt(rx_l, ry)}L{fmt_pt(rx_r, ry)}")
        j_ribs.append("".join(r_segs))

        # Wide flat rimmed flange/collar (17.6px wide)
        cx_h = bx + lean * 0.9
        j_collar.append(
            polyline_d(
                [(cx_h - 8.8, sh_y - 2.6), (cx_h + 8.8, sh_y - 2.6), (cx_h + 8.8, sh_y), (cx_h - 8.8, sh_y)],
                closed=True,
            )
        )

        # Big wide domed helmet head (16.4px wide, 10.5px tall)
        base_y = sh_y - 2.6
        dome_pts: list[tuple[float, float]] = [(cx_h - 8.2, base_y)]
        for i in range(9):
            ang = math.pi - i * (math.pi / 8.0)  # pi -> 0
            dome_pts.append((cx_h + 8.2 * math.cos(ang), base_y - 10.2 * math.sin(ang)))
        j_dome.append(polyline_d(dome_pts, closed=True))

        # Vertical dome seam
        j_seam.append(polyline_d([(cx_h + 0.8, base_y - 10.1), (cx_h + 0.8, base_y)]))

        # Centered flared chimney/bulb cap on top of dome
        cap_y = base_y - 10.1
        j_cap.append(
            polyline_d(
                [(cx_h - 1.6, cap_y), (cx_h - 2.3, cap_y - 3.6), (cx_h + 2.3, cap_y - 3.6), (cx_h + 1.6, cap_y)],
                closed=True,
            )
        )

        # Protruding binocular goggle eyes (facing slightly right)
        g1_cx.append(fmt(cx_h + 6.2))
        g1_cy.append(fmt(base_y - 4.0))
        g2_cx.append(fmt(cx_h + 1.6))
        g2_cy.append(fmt(base_y - 3.6))

        # Thin articulated pipe legs with boots
        sw1 = math.sin(stride) * 5.2
        lift1 = max(0.0, math.cos(stride)) * 3.0
        sw2 = -sw1
        lift2 = max(0.0, -math.cos(stride)) * 3.0
        j_leg_b.append(
            polyline_d([
                (bx - 1.6, hip_y),
                (bx - 1.6 + sw2 * 0.55, hip_y + 5.8 - lift2 * 0.4),
                (bx - 1.6 + sw2, foot_y - lift2),
                (bx + 1.2 + sw2, foot_y - lift2),
            ])
        )
        j_leg_f.append(
            polyline_d([
                (bx + 1.6, hip_y),
                (bx + 1.6 + sw1 * 0.55, hip_y + 5.8 - lift1 * 0.4),
                (bx + 1.6 + sw1, foot_y - lift1),
                (bx + 4.4 + sw1, foot_y - lift1),
            ])
        )

        # Thin swinging pipe arms + pincer claws
        asw = -sw1 * 0.9
        bsw = sw1 * 0.9
        # Back arm
        bw_x, bw_y = tx + 2.0 + bsw, sh_y + 10.5
        j_arm_b.append(
            f"M{fmt_pt(tx + 2.5, sh_y + 2.0)}L{fmt_pt(tx + 3.0 + bsw * 0.5, sh_y + 6.5)}L{fmt_pt(bw_x, bw_y)}"
            f"M{fmt_pt(bw_x - 1.2, bw_y + 1.8)}L{fmt_pt(bw_x, bw_y)}L{fmt_pt(bw_x + 1.6, bw_y + 1.4)}"
        )
        # Front arm
        fw_x, fw_y = tx - 1.5 + asw, sh_y + 10.8
        j_arm_f.append(
            f"M{fmt_pt(tx - 2.2, sh_y + 2.0)}L{fmt_pt(tx - 2.0 + asw * 0.5, sh_y + 6.6)}L{fmt_pt(fw_x, fw_y)}"
            f"M{fmt_pt(fw_x - 1.3, fw_y + 1.9)}L{fmt_pt(fw_x, fw_y)}L{fmt_pt(fw_x + 1.7, fw_y + 1.5)}"
        )

        # === LITTLE MECHANICAL BIRD (flying behind & above Josef) ===
        bird_x = bx - 25.0
        bird_y = foot_y - 31.0 + 3.0 * math.sin(18.0 * math.pi * t)
        flap = math.sin(24.0 * math.pi * t)

        # Back wing
        b_wing_b.append(
            polyline_d([(bird_x + 1.0, bird_y - 2.0), (bird_x + 5.5, bird_y - 8.5 + flap * 5.0), (bird_x + 7.5, bird_y - 2.5)], closed=True)
        )
        # Barrel tin body (pitched forward slightly)
        b_body.append(
            polyline_d([
                (bird_x - 5.2, bird_y + 2.5),
                (bird_x - 5.2, bird_y - 3.0),
                (bird_x - 2.8, bird_y - 6.0),
                (bird_x + 2.8, bird_y - 6.0),
                (bird_x + 5.2, bird_y - 3.0),
                (bird_x + 5.2, bird_y + 2.5),
                (bird_x + 3.0, bird_y + 4.8),
                (bird_x - 3.0, bird_y + 4.8),
            ], closed=True)
        )
        # Curved mechanical beak facing right
        b_beak.append(
            polyline_d([(bird_x + 4.5, bird_y - 2.0), (bird_x + 9.2, bird_y - 0.5), (bird_x + 4.5, bird_y + 1.2)], closed=True)
        )
        # Cute round eyes
        be1_cx.append(fmt(bird_x + 3.6))
        be1_cy.append(fmt(bird_y - 3.0))
        be2_cx.append(fmt(bird_x + 0.6))
        be2_cy.append(fmt(bird_y - 2.7))
        # Tiny top antenna
        b_ant.append(polyline_d([(bird_x - 0.5, bird_y - 6.0), (bird_x - 1.2, bird_y - 9.2)]))
        # Two tiny dangling feet
        b_feet.append(
            f"M{fmt_pt(bird_x - 2.0, bird_y + 4.8)}L{fmt_pt(bird_x - 3.0, bird_y + 8.0)}L{fmt_pt(bird_x - 1.4, bird_y + 8.4)}"
            f"M{fmt_pt(bird_x + 1.8, bird_y + 4.8)}L{fmt_pt(bird_x + 0.8, bird_y + 8.2)}L{fmt_pt(bird_x + 2.4, bird_y + 8.6)}"
        )
        # Foreground flapping wing
        b_wing_f.append(
            polyline_d([(bird_x - 1.0, bird_y - 1.0), (bird_x - 9.5, bird_y - 6.0 - flap * 6.5), (bird_x - 4.5, bird_y + 1.5)], closed=True)
        )

        op_frames.append(f"{_portal_fade(t):.2f}")

    return [
        f'<g opacity="{op_frames[0]}">',
        f'<animate attributeName="opacity" values="{smil_values(op_frames)}" dur="{dur}" repeatCount="indefinite"/>',
        # --- Little Mechanical Bird ---
        f'<path d="{b_wing_b[0]}" fill="{tin_mid}" stroke="{ink}" stroke-width="0.9" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(b_wing_b)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{b_feet[0]}" fill="none" stroke="{brass_rim}" stroke-width="1.1" stroke-linecap="round"><animate attributeName="d" values="{smil_values(b_feet)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{b_ant[0]}" fill="none" stroke="{ink}" stroke-width="0.9"><animate attributeName="d" values="{smil_values(b_ant)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{b_body[0]}" fill="{tin_light}" stroke="{ink}" stroke-width="1.0" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(b_body)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{b_beak[0]}" fill="{brass_rim}" stroke="{ink}" stroke-width="0.8" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(b_beak)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<circle cx="{be1_cx[0]}" cy="{be1_cy[0]}" r="1.5" fill="{goggle_lens}" stroke="{ink}" stroke-width="0.7"><animate attributeName="cx" values="{smil_values(be1_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(be1_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        f'<circle cx="{be2_cx[0]}" cy="{be2_cy[0]}" r="1.6" fill="{goggle_lens}" stroke="{ink}" stroke-width="0.7"><animate attributeName="cx" values="{smil_values(be2_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(be2_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        f'<path d="{b_wing_f[0]}" fill="{tin_mid}" stroke="{ink}" stroke-width="0.95" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(b_wing_f)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # --- Josef ---
        f'<path d="{j_arm_b[0]}" fill="none" stroke="{tin_mid}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_arm_b)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_leg_b[0]}" fill="none" stroke="{tin_mid}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_leg_b)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_torso[0]}" fill="{tin_mid}" stroke="{ink}" stroke-width="1.0" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_torso)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_ribs[0]}" fill="none" stroke="{ink}" stroke-width="0.7" stroke-opacity="0.65"><animate attributeName="d" values="{smil_values(j_ribs)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_leg_f[0]}" fill="none" stroke="{tin_light}" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_leg_f)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_collar[0]}" fill="{brass_rim}" stroke="{ink}" stroke-width="0.9" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_collar)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_cap[0]}" fill="{brass_rim}" stroke="{ink}" stroke-width="0.9" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_cap)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_dome[0]}" fill="{tin_light}" stroke="{ink}" stroke-width="1.0" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_dome)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{j_seam[0]}" fill="none" stroke="{ink}" stroke-width="0.7" stroke-opacity="0.55"><animate attributeName="d" values="{smil_values(j_seam)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Binocular goggle housings + warm glowing lenses
        f'<circle cx="{g1_cx[0]}" cy="{g1_cy[0]}" r="2.7" fill="{goggle_housing}" stroke="{ink}" stroke-width="0.8"><animate attributeName="cx" values="{smil_values(g1_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(g1_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        f'<circle cx="{g1_cx[0]}" cy="{g1_cy[0]}" r="1.4" fill="{goggle_lens}"><animate attributeName="cx" values="{smil_values(g1_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(g1_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        f'<circle cx="{g2_cx[0]}" cy="{g2_cy[0]}" r="3.1" fill="{goggle_housing}" stroke="{ink}" stroke-width="0.85"><animate attributeName="cx" values="{smil_values(g2_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(g2_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        f'<circle cx="{g2_cx[0]}" cy="{g2_cy[0]}" r="1.7" fill="{goggle_lens}"><animate attributeName="cx" values="{smil_values(g2_cx)}" dur="{dur}" repeatCount="indefinite"/><animate attributeName="cy" values="{smil_values(g2_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        # Front pincer arm
        f'<path d="{j_arm_f[0]}" fill="none" stroke="{tin_light}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(j_arm_f)}" dur="{dur}" repeatCount="indefinite"/></path>',
        "</g>",
    ]


def build_wayne(col_peaks: list[int], p: dict[str, str], mode: str) -> list[str]:
    """Hylics 2's Wayne (acid-lemon crescent head, cobalt leather jacket) striding R->L (48 frames)."""
    n_frames = 48
    dur = "16s"
    ground_y = 278.0

    peak_xs = [
        GRID_X0 + c * PITCH_X + CELL_SIZE * 0.5
        for c, lvl in enumerate(col_peaks)
        if lvl >= 2
    ]

    # Authentic Hylics 2 Wayne palette
    wayne_yellow = "#e9ea2e" if mode == "dark" else "#d9cf12"
    wayne_shade = "#b5ae18"
    cobalt_dark = "#1c2a63"
    cobalt_mid = "#283c8c"
    cobalt_rim = "#6f90f6" if mode == "dark" else "#16204d"
    ink = "#0b0d17"

    w_leg_b, w_leg_f = [], []
    w_arm_b, w_arm_f = [], []
    w_jacket, w_collar = [], []
    w_head, w_horn_shade, w_eyes = [], [], []
    orb_cx, orb_cy = [], []
    op_frames: list[str] = []

    for fr in range(n_frames + 1):
        t = ((fr % n_frames) / n_frames + 0.34) % 1.0
        wx = 838.0 - 796.0 * t
        stride = 14.0 * math.pi * t
        bob = abs(math.sin(stride)) * 1.6

        foot_y = ground_y
        hip_y = foot_y - 15.0 - bob
        sh_y = hip_y - 12.5

        # Long lanky legs in midnight-cobalt trousers
        sw = math.sin(stride) * 5.6
        l1 = max(0.0, math.cos(stride)) * 2.6
        l2 = max(0.0, -math.cos(stride)) * 2.6
        w_leg_b.append(
            polyline_d([
                (wx + 1.5, hip_y),
                (wx + 1.5 - sw * 0.5, hip_y + 7.5),
                (wx + 1.5 - sw, foot_y - l2),
                (wx - 1.2 - sw, foot_y - l2),
            ])
        )
        w_leg_f.append(
            polyline_d([
                (wx - 1.5, hip_y),
                (wx - 1.5 + sw * 0.5, hip_y + 7.5),
                (wx - 1.5 + sw, foot_y - l1),
                (wx - 4.2 + sw, foot_y - l1),
            ])
        )

        # Sleek broad-shouldered tapered leather jacket (11.5px shoulders -> 7.5px waist)
        w_jacket.append(
            polyline_d([
                (wx - 5.6, sh_y),
                (wx + 5.8, sh_y),
                (wx + 3.8, hip_y + 1.0),
                (wx - 3.8, hip_y + 1.0),
            ], closed=True)
        )
        # Popped collar around neck
        w_collar.append(
            polyline_d([
                (wx - 3.2, sh_y + 1.0),
                (wx - 4.2, sh_y - 3.0),
                (wx + 4.2, sh_y - 3.0),
                (wx + 3.5, sh_y + 1.0),
            ], closed=True)
        )

        # Lanky swinging arms
        w_arm_b.append(
            polyline_d([(wx - 4.2, sh_y + 1.2), (wx - 5.6 - sw * 0.4, sh_y + 7.0), (wx - 6.0 - sw * 0.75, sh_y + 12.5)])
        )
        w_arm_f.append(
            polyline_d([(wx + 4.2, sh_y + 1.2), (wx + 4.0 + sw * 0.4, sh_y + 7.0), (wx + 2.5 + sw * 0.75, sh_y + 12.8)])
        )

        # Massive thick sculpted acid-lemon crescent-moon head (20px horn span!)
        hx, hy = wx - 1.0, sh_y - 7.5
        head_pts = [
            (hx - 10.2, hy - 8.5),  # left horn tip
            (hx - 6.8, hy - 2.2),
            (hx - 2.6, hy + 0.4),
            (hx + 2.4, hy + 0.2),
            (hx + 6.4, hy - 2.5),
            (hx + 10.0, hy - 8.2),  # right horn tip
            (hx + 9.4, hy - 1.5),
            (hx + 7.0, hy + 3.6),
            (hx + 2.8, hy + 6.0),
            (hx - 2.4, hy + 6.0),
            (hx - 6.8, hy + 3.6),
            (hx - 9.4, hy - 1.5),
        ]
        w_head.append(polyline_d(head_pts, closed=True))

        # Subtle ochre crescent inner fold / brow shadow
        w_horn_shade.append(
            polyline_d([(hx - 6.2, hy + 1.6), (hx - 1.8, hy + 2.6), (hx + 3.2, hy + 1.5)])
        )

        # Two crisp small eyes tucked low on crescent face
        e1 = (hx - 3.6, hy + 2.6)
        e2 = (hx - 0.2, hy + 2.7)
        w_eyes.append(
            f"M{fmt_pt(e1[0]-0.7, e1[1]-0.6)}L{fmt_pt(e1[0]+0.7, e1[1]-0.6)}"
            f"L{fmt_pt(e1[0]+0.7, e1[1]+0.6)}L{fmt_pt(e1[0]-0.7, e1[1]+0.6)}Z"
            f"M{fmt_pt(e2[0]-0.7, e2[1]-0.6)}L{fmt_pt(e2[0]+0.7, e2[1]-0.6)}"
            f"L{fmt_pt(e2[0]+0.7, e2[1]+0.6)}L{fmt_pt(e2[0]-0.7, e2[1]+0.6)}Z"
        )

        # Floating surreal Hylics clay-spark orb ahead of Wayne
        ox = wx - 16.5
        lift = sum(6.0 * math.exp(-((ox - px) / 16.0) ** 2) for px in peak_xs)
        oy = sh_y + 1.5 - min(8.0, lift) + 2.0 * math.sin(12.0 * math.pi * t)
        orb_cx.append(fmt(ox))
        orb_cy.append(fmt(oy))

        op_frames.append(f"{_portal_fade(t):.2f}")

    return [
        f'<g opacity="{op_frames[0]}">',
        f'<animate attributeName="opacity" values="{smil_values(op_frames)}" dur="{dur}" repeatCount="indefinite"/>',
        # Back arm & back leg
        f'<path d="{w_arm_b[0]}" fill="none" stroke="{cobalt_dark}" stroke-width="2.1" stroke-linecap="round"><animate attributeName="d" values="{smil_values(w_arm_b)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{w_leg_b[0]}" fill="none" stroke="{cobalt_dark}" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(w_leg_b)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Popped collar + sleek cobalt leather jacket
        f'<path d="{w_collar[0]}" fill="{cobalt_dark}" stroke="{cobalt_rim}" stroke-width="0.9" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(w_collar)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{w_jacket[0]}" fill="{cobalt_mid}" stroke="{cobalt_rim}" stroke-width="1.0" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(w_jacket)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Front leg & front arm
        f'<path d="{w_leg_f[0]}" fill="none" stroke="{cobalt_mid}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(w_leg_f)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{w_arm_f[0]}" fill="none" stroke="{cobalt_rim}" stroke-width="2.0" stroke-linecap="round"><animate attributeName="d" values="{smil_values(w_arm_f)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Acid-lemon crescent-moon head + shadow crease + eyes
        f'<path d="{w_head[0]}" fill="{wayne_yellow}" stroke="{ink}" stroke-width="1.1" stroke-linejoin="round"><animate attributeName="d" values="{smil_values(w_head)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{w_horn_shade[0]}" fill="none" stroke="{wayne_shade}" stroke-width="1.0" stroke-linecap="round"><animate attributeName="d" values="{smil_values(w_horn_shade)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{w_eyes[0]}" fill="{ink}"><animate attributeName="d" values="{smil_values(w_eyes)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Surreal coral-gold clay-spark orb
        f'<circle cx="{orb_cx[0]}" cy="{orb_cy[0]}" r="2.7" fill="#f26a5b" stroke="#ffe169" stroke-width="0.9">'
        f'<animate attributeName="cx" values="{smil_values(orb_cx)}" dur="{dur}" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(orb_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        "</g>",
    ]


def render_contrib_diorama(mode: str, grid: list[list[int]], total_str: str) -> str:
    """Render complete Contribution Diorama SVG."""
    p = PALETTES[mode]
    colors = CONTRIB_COLORS[mode]
    col_peaks = [max(col) for col in grid]

    backdrop_svg = "\n  ".join(build_backdrop_and_rails(p))
    matrix_svg = "\n  ".join(build_green_matrix(grid, p, mode))
    josef_svg = "\n  ".join(build_josef_and_bird(col_peaks, p, mode))
    wayne_svg = "\n  ".join(build_wayne(col_peaks, p, mode))

    legend_cells = []
    for idx, col in enumerate(colors):
        lx = 758.0 + idx * 13.0
        legend_cells.append(
            f'<rect x="{fmt(lx)}" y="293.5" width="9.5" height="9.5" rx="2" fill="{col}"/>'
        )
    legend_svg = "".join(legend_cells)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Live green contribution diorama with Machinarium Josef, mechanical bird, and Hylics 2 Wayne">
  <defs>
    <style>
      .act-pulse {{ animation: actPulse 3.0s ease-in-out infinite; }}
      .cell-glow {{ animation: cellBreathe 4.2s ease-in-out infinite; }}
      @keyframes actPulse {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 1; }} }}
      @keyframes cellBreathe {{ 0%, 100% {{ opacity: 0.86; }} 50% {{ opacity: 1; }} }}
    </style>
  </defs>

  <!-- Diorama Plate -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="10" fill="{p['card_bg']}" stroke="{p['border']}" stroke-width="1"/>

  <!-- Machinarium Corner Rivets & Top Green Accent -->
  <rect x="24" y="0.5" width="52" height="2" rx="1" fill="{colors[4]}"/>
  <circle cx="11" cy="11" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="{WIDTH - 11}" cy="11" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="11" cy="{HEIGHT - 11}" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="{WIDTH - 11}" cy="{HEIGHT - 11}" r="1.4" fill="{p['border_brass']}"/>

  <!-- Header -->
  <circle cx="28" cy="24.5" r="2.8" fill="{colors[4]}" class="act-pulse"/>
  <text x="39" y="28" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.3" fill="{p['ink_dim']}">05 // CONTRIBUTION DIORAMA</text>
  <text x="856" y="28" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="0.8" fill="{p['ink_muted']}">{total_str} CONTRIBUTIONS  ·  LAST 52 WEEKS  ·  LIVE SYNC</text>
  <line x1="24" y1="41" x2="856" y2="41" stroke="{p['border']}" stroke-width="0.8"/>

  <!-- Horizon, Rails & Wormhole Portals -->
  {backdrop_svg}

  <!-- Live Green Commit Matrix -->
  {matrix_svg}

  <!-- Animated Characters -->
  {josef_svg}
  {wayne_svg}

  <!-- Bottom Legend Bar -->
  <text x="24" y="301" font-family="{FONT_MONO}" font-size="9.2" letter-spacing="0.7" fill="{p['ink_dim']}">PATROL: JOSEF &amp; BIRD [UPPER RIDGE]  ·  WAYNE [LOWER RAIL]</text>
  <text x="750" y="301" text-anchor="end" font-family="{FONT_MONO}" font-size="9" fill="{p['ink_dim']}">LESS</text>
  {legend_svg}
  <text x="826" y="301" font-family="{FONT_MONO}" font-size="9" fill="{p['ink_dim']}">MORE</text>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    grid, total_str = fetch_contributions("surfingtheinanimatesenses")
    for mode in ("dark", "light"):
        out = ASSETS / f"contrib-{mode}.svg"
        content = render_contrib_diorama(mode, grid, total_str)
        out.write_text(content, encoding="utf-8")
        print(f"wrote {out.name}: {len(content.encode('utf-8')) / 1024:.1f} KB (total={total_str})")


if __name__ == "__main__":
    main()
