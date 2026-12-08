"""Live GitHub Contribution Diorama with Machinarium Tin-Bot & Hylics Crescent Wanderer.

Fetches live contribution calendar from GitHub (with deterministic offline fallback),
renders the 53-week green commit matrix, and animates two custom procedural characters:
  - Upper ridge (L->R): Machinarium-inspired Clockwork Tin-Bot hopping over commit peaks
  - Lower rail (R->L): Hylics-inspired Crescent-Horned Wanderer with flowing claymation cloak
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
HEIGHT = 286

GRID_X0 = 42.5
PITCH_X = 15.0
GRID_Y0 = 114.0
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
    return grid, "142"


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
    # GitHub week starts on Sunday: weekday() Mon=0..Sun=6 -> (weekday+1)%7 gives Sun=0..Sat=6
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


def build_backdrop_and_rails(p: dict[str, str], mode: str) -> list[str]:
    """Draw distant Machinarium domes, Hylics horizon ridge, rails, and portals."""
    svg: list[str] = []
    # Subtle distant Hylics hill contour along y=86..106
    hill_pts = [
        (30, 106), (78, 96), (132, 102), (195, 88), (255, 98), (325, 92),
        (395, 104), (470, 91), (545, 99), (620, 86), (695, 97), (768, 90), (848, 106),
    ]
    svg.append(
        f'<path d="{polyline_d(hill_pts)}" fill="none" stroke="{p["grid"]}" stroke-width="1.0" stroke-opacity="0.75"/>'
    )

    # Distant Machinarium observatory domes & smokestacks (subtle background silhouettes)
    svg.append(
        f'<g stroke="{p["grid_hi"]}" fill="none" stroke-width="0.9" opacity="0.55">'
        f'<path d="M188,106 L188,89 A13,13 0 0,1 214,89 L214,106"/>'
        f'<line x1="201" y1="76" x2="201" y2="68"/>'
        f'<circle cx="201" cy="66.5" r="1.5"/>'
        f'<rect x="642" y="84" width="8" height="22"/>'
        f'<path d="M656,106 L656,92 A10,10 0 0,1 676,92 L676,106"/>'
        f"</g>"
    )

    # Top runway rail (y=108) and bottom promenade rail (y=248)
    for ry in (108.0, 248.0):
        svg.append(
            f'<line x1="30" y1="{fmt(ry)}" x2="850" y2="{fmt(ry)}" stroke="{p["border_brass"]}" stroke-width="0.9" stroke-opacity="0.7"/>'
        )
        for col in range(0, N_COLS, 4):
            tx = GRID_X0 + col * PITCH_X + CELL_SIZE * 0.5
            svg.append(
                f'<line x1="{fmt(tx)}" y1="{fmt(ry)}" x2="{fmt(tx)}" y2="{fmt(ry + 3.0)}" '
                f'stroke="{p["border_brass"]}" stroke-width="0.7" stroke-opacity="0.5"/>'
            )

    # Miniature glowing portals at both ends of both patrol lanes
    portals = [
        (28.0, 92.0, p["accent1"]),
        (852.0, 92.0, p["accent1"]),
        (28.0, 232.0, p["accent2"]),
        (852.0, 232.0, p["accent2"]),
    ]
    for px, py, col in portals:
        svg.append(
            f'<ellipse cx="{fmt(px)}" cy="{fmt(py)}" rx="4.2" ry="15" fill="{p["void"]}" '
            f'stroke="{col}" stroke-width="1.2" stroke-opacity="0.85"/>'
            f'<ellipse cx="{fmt(px)}" cy="{fmt(py)}" rx="2.0" ry="10" fill="{col}" fill-opacity="0.22"/>'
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

    # Subtle traveling column scanner aligned with Tin-Bot's 14s traversal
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


def _portal_fade(t: float) -> float:
    """Smooth 0->1->0 fade with zero-opacity buffer across portal teleport seam."""
    if t < 0.025 or t > 0.975:
        return 0.0
    if t < 0.075:
        return (t - 0.025) / 0.05
    if t > 0.925:
        return (0.975 - t) / 0.05
    return 1.0


def build_tin_bot(col_peaks: list[int], p: dict[str, str], mode: str) -> list[str]:
    """Build Machinarium-inspired Clockwork Tin-Bot running & hopping left-to-right (48 frames)."""
    n_frames = 48
    dur = "14s"
    ground_y = 108.0

    # Precompute Gaussian hop peaks over columns with level >= 2
    peak_xs = [
        GRID_X0 + c * PITCH_X + CELL_SIZE * 0.5
        for c, lvl in enumerate(col_peaks)
        if lvl >= 2
    ]

    metal_fill = "#8c99a6" if mode == "dark" else "#646e78"
    metal_stroke = "#d4dce3" if mode == "dark" else "#23282e"

    body_frames: list[str] = []
    head_frames: list[str] = []
    visor_frames: list[str] = []
    eyes_frames: list[str] = []
    ant_frames: list[str] = []
    leg_b_frames: list[str] = []
    leg_f_frames: list[str] = []
    arm_frames: list[str] = []
    bulb_cx: list[str] = []
    bulb_cy: list[str] = []
    spark_cx: list[str] = []
    spark_cy: list[str] = []
    op_frames: list[str] = []

    for fr in range(n_frames + 1):
        # Start visible near left-center at t=0, wrapping invisibly inside portals
        t = ((fr % n_frames) / n_frames + 0.18) % 1.0
        bx = 38.0 + 804.0 * t
        hop = sum(9.5 * math.exp(-((bx - px) / 14.0) ** 2) for px in peak_xs)
        hop = min(13.5, hop)
        stride = 12.0 * math.pi * t
        bob = abs(math.sin(stride)) * 1.4
        foot_y = ground_y - hop
        hip_y = foot_y - 9.0 - bob
        lean = 1.6 + 0.08 * hop  # slight forward lean

        # Torso (riveted rounded box)
        tx, ty = bx, hip_y - 10.5
        body_pts = [
            (tx - 5.2 + lean * 0.5, ty),
            (tx + 5.2 + lean * 0.5, ty),
            (tx + 5.6, hip_y),
            (tx - 5.6, hip_y),
        ]
        body_frames.append(polyline_d(body_pts, closed=True))

        # Domed Head sitting on short accordion neck
        hx, hy = tx + lean * 0.8, ty - 1.5
        head_pts = [
            (hx - 5.6, hy),
            (hx - 5.6, hy - 6.5),
            (hx - 3.6, hy - 9.5),
            (hx + 3.6, hy - 9.5),
            (hx + 5.6, hy - 6.5),
            (hx + 5.6, hy),
        ]
        head_frames.append(polyline_d(head_pts, closed=True))

        # Visor plate
        visor_pts = [
            (hx - 1.5, hy - 7.0),
            (hx + 4.8, hy - 7.0),
            (hx + 4.8, hy - 2.6),
            (hx - 1.5, hy - 2.6),
        ]
        visor_frames.append(polyline_d(visor_pts, closed=True))

        # Two tiny glowing eyes inside visor
        e1 = (hx + 0.5, hy - 4.8)
        e2 = (hx + 3.2, hy - 4.8)
        eyes_frames.append(
            f"M{fmt_pt(e1[0]-0.7, e1[1]-0.7)}L{fmt_pt(e1[0]+0.7, e1[1]-0.7)}"
            f"L{fmt_pt(e1[0]+0.7, e1[1]+0.7)}L{fmt_pt(e1[0]-0.7, e1[1]+0.7)}Z"
            f"M{fmt_pt(e2[0]-0.7, e2[1]-0.7)}L{fmt_pt(e2[0]+0.7, e2[1]-0.7)}"
            f"L{fmt_pt(e2[0]+0.7, e2[1]+0.7)}L{fmt_pt(e2[0]-0.7, e2[1]+0.7)}Z"
        )

        # Springy bent antenna
        ax0, ay0 = hx - 0.5, hy - 9.5
        ax1, ay1 = ax0 - 2.4, ay0 - 4.2 + 0.12 * hop
        ax2, ay2 = ax1 - 3.5, ay1 - 0.8 + 0.18 * hop
        ant_frames.append(polyline_d([(ax0, ay0), (ax1, ay1), (ax2, ay2)]))
        bulb_cx.append(fmt(ax2))
        bulb_cy.append(fmt(ay2))

        # Articulated legs
        sw1 = math.sin(stride) * 5.2
        lift1 = max(0.0, math.cos(stride)) * 3.0
        sw2 = -sw1
        lift2 = max(0.0, -math.cos(stride)) * 3.0

        leg_b_frames.append(
            polyline_d([(bx - 1.5, hip_y), (bx - 1.5 + sw2 * 0.55, hip_y + 4.5 - lift2 * 0.5), (bx - 1.5 + sw2, foot_y - lift2)])
        )
        leg_f_frames.append(
            polyline_d([(bx + 1.5, hip_y), (bx + 1.5 + sw1 * 0.55, hip_y + 4.5 - lift1 * 0.5), (bx + 1.5 + sw1, foot_y - lift1)])
        )

        # Swinging front arm
        arm_sw = -sw1 * 0.85
        arm_frames.append(
            polyline_d([(tx + 1.0, ty + 2.5), (tx + 1.0 + arm_sw * 0.5, ty + 6.5), (tx + 1.0 + arm_sw, ty + 9.5)])
        )

        # Trailing exhaust spark
        spark_cx.append(fmt(bx - 11.0 - 2.5 * math.sin(stride)))
        spark_cy.append(fmt(hip_y - 2.0 - 2.0 * abs(math.cos(stride))))

        op_frames.append(f"{_portal_fade(t):.2f}")

    return [
        f'<g opacity="{op_frames[0]}">',
        f'<animate attributeName="opacity" values="{smil_values(op_frames)}" dur="{dur}" repeatCount="indefinite"/>',
        # Back leg
        f'<path d="{leg_b_frames[0]}" fill="none" stroke="{p["ink_muted"]}" stroke-width="2.0" stroke-linecap="round" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(leg_b_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Torso & brass belt accent
        f'<path d="{body_frames[0]}" fill="{metal_fill}" stroke="{metal_stroke}" stroke-width="1.0" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(body_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Front leg
        f'<path d="{leg_f_frames[0]}" fill="none" stroke="{metal_stroke}" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(leg_f_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Head
        f'<path d="{head_frames[0]}" fill="{metal_fill}" stroke="{metal_stroke}" stroke-width="1.0" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(head_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Visor & glowing eyes
        f'<path d="{visor_frames[0]}" fill="{p["void"]}" stroke="{p["border_brass"]}" stroke-width="0.7">'
        f'<animate attributeName="d" values="{smil_values(visor_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{eyes_frames[0]}" fill="{p["accent1_hot"]}">'
        f'<animate attributeName="d" values="{smil_values(eyes_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Front arm (brass accent)
        f'<path d="{arm_frames[0]}" fill="none" stroke="{p["accent1"]}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(arm_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Antenna + glowing bulb
        f'<path d="{ant_frames[0]}" fill="none" stroke="{metal_stroke}" stroke-width="1.0" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(ant_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<circle cx="{bulb_cx[0]}" cy="{bulb_cy[0]}" r="2.0" fill="{p["accent1_hot"]}" stroke="{p["accent1"]}" stroke-width="0.6">'
        f'<animate attributeName="cx" values="{smil_values(bulb_cx)}" dur="{dur}" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(bulb_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        # Trailing spark mote
        f'<circle cx="{spark_cx[0]}" cy="{spark_cy[0]}" r="1.5" fill="{p["accent2"]}" fill-opacity="0.85">'
        f'<animate attributeName="cx" values="{smil_values(spark_cx)}" dur="{dur}" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(spark_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        "</g>",
    ]


def build_crescent_wanderer(col_peaks: list[int], p: dict[str, str], mode: str) -> list[str]:
    """Build Hylics 2-inspired Crescent-Horned Wanderer patrolling right-to-left (48 frames)."""
    n_frames = 48
    dur = "16s"
    ground_y = 248.0

    peak_xs = [
        GRID_X0 + c * PITCH_X + CELL_SIZE * 0.5
        for c, lvl in enumerate(col_peaks)
        if lvl >= 2
    ]

    head_fill = "#f2b949" if mode == "dark" else "#d98718"
    ink_outline = p["void"] if mode == "dark" else p["ink"]

    head_frames: list[str] = []
    eyes_frames: list[str] = []
    cloak_frames: list[str] = []
    collar_frames: list[str] = []
    leg_b_frames: list[str] = []
    leg_f_frames: list[str] = []
    orb_cx: list[str] = []
    orb_cy: list[str] = []
    op_frames: list[str] = []

    for fr in range(n_frames + 1):
        # Start visible near right-center at t=0, patrolling R->L
        t = ((fr % n_frames) / n_frames + 0.34) % 1.0
        # Patrol Right -> Left
        wx = 842.0 - 804.0 * t
        stride = 14.0 * math.pi * t
        bob = abs(math.sin(stride)) * 1.8
        foot_y = ground_y
        hip_y = foot_y - 9.0 - bob
        sh_y = hip_y - 11.5

        # Crescent-Horned Head facing left (direction of travel)
        hx, hy = wx - 1.0, sh_y - 4.5
        crescent_pts = [
            (hx - 10.5, hy - 10.5),  # left horn tip
            (hx - 6.0, hy - 3.0),
            (hx - 0.5, hy - 1.0),
            (hx + 5.5, hy - 3.5),
            (hx + 10.0, hy - 10.0),  # right horn tip
            (hx + 8.5, hy - 0.5),
            (hx + 4.5, hy + 4.5),
            (hx - 1.0, hy + 5.2),
            (hx - 6.5, hy + 3.2),
            (hx - 9.5, hy - 2.0),
        ]
        head_frames.append(polyline_d(crescent_pts, closed=True))

        # Two dark dot eyes on crescent face
        e1 = (hx - 4.2, hy + 0.8)
        e2 = (hx - 0.8, hy + 1.0)
        eyes_frames.append(
            f"M{fmt_pt(e1[0]-0.7, e1[1]-0.7)}L{fmt_pt(e1[0]+0.7, e1[1]-0.7)}"
            f"L{fmt_pt(e1[0]+0.7, e1[1]+0.7)}L{fmt_pt(e1[0]-0.7, e1[1]+0.7)}Z"
            f"M{fmt_pt(e2[0]-0.7, e2[1]-0.7)}L{fmt_pt(e2[0]+0.7, e2[1]-0.7)}"
            f"L{fmt_pt(e2[0]+0.7, e2[1]+0.7)}L{fmt_pt(e2[0]-0.7, e2[1]+0.7)}Z"
        )

        # Flowing Hylics claymation cloak with undulating 6-point hem
        hem_y = hip_y + 2.5
        cloak_pts: list[tuple[float, float]] = [
            (wx - 5.0, sh_y),
            (wx + 5.5, sh_y),
            (wx + 11.5, hem_y),
        ]
        for i in range(6):
            u = i / 5.0
            cx = (wx + 11.5) - u * 18.5
            cy = hem_y + 2.0 * math.sin(2.0 * math.pi * u + 16.0 * math.pi * t)
            cloak_pts.append((cx, cy))
        cloak_frames.append(polyline_d(cloak_pts, closed=True))

        # Trailing burnt-terracotta scarf/collar
        collar_pts = [
            (wx - 4.5, sh_y + 0.5),
            (wx + 4.5, sh_y + 0.5),
            (wx + 11.0, sh_y + 4.5 + 1.8 * math.sin(16.0 * math.pi * t)),
            (wx + 2.0, sh_y + 4.0),
        ]
        collar_frames.append(polyline_d(collar_pts, closed=True))

        # Striding boots
        sw = math.sin(stride) * 4.8
        l1 = max(0.0, math.cos(stride)) * 2.5
        l2 = max(0.0, -math.cos(stride)) * 2.5
        leg_b_frames.append(
            polyline_d([(wx + 1.5, hip_y), (wx + 1.5 - sw * 0.5, hip_y + 4.5), (wx + 1.5 - sw, foot_y - l2)])
        )
        leg_f_frames.append(
            polyline_d([(wx - 1.5, hip_y), (wx - 1.5 + sw * 0.5, hip_y + 4.5), (wx - 1.5 + sw, foot_y - l1)])
        )

        # Hovering spirit orb ahead of wanderer, lifting near active green columns
        ox = wx - 16.0
        lift = sum(6.0 * math.exp(-((ox - px) / 16.0) ** 2) for px in peak_xs)
        oy = sh_y - 1.0 - min(8.0, lift) + 2.2 * math.sin(12.0 * math.pi * t)
        orb_cx.append(fmt(ox))
        orb_cy.append(fmt(oy))

        op_frames.append(f"{_portal_fade(t):.2f}")

    return [
        f'<g opacity="{op_frames[0]}">',
        f'<animate attributeName="opacity" values="{smil_values(op_frames)}" dur="{dur}" repeatCount="indefinite"/>',
        # Striding legs
        f'<path d="{leg_b_frames[0]}" fill="none" stroke="{p["ink_muted"]}" stroke-width="2.0" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(leg_b_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{leg_f_frames[0]}" fill="none" stroke="{p["ink"]}" stroke-width="2.1" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(leg_f_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Flowing Hylics verdigris cloak
        f'<path d="{cloak_frames[0]}" fill="{p["accent2"]}" stroke="{ink_outline}" stroke-width="0.95" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(cloak_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Burnt-terracotta scarf/collar
        f'<path d="{collar_frames[0]}" fill="{p["accent1_deep"]}" stroke="{ink_outline}" stroke-width="0.7" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(collar_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Iconic Crescent-Moon Head + eyes
        f'<path d="{head_frames[0]}" fill="{head_fill}" stroke="{ink_outline}" stroke-width="1.0" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(head_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        f'<path d="{eyes_frames[0]}" fill="{ink_outline}">'
        f'<animate attributeName="d" values="{smil_values(eyes_frames)}" dur="{dur}" repeatCount="indefinite"/></path>',
        # Floating spirit orb
        f'<circle cx="{orb_cx[0]}" cy="{orb_cy[0]}" r="2.6" fill="{p["accent1_hot"]}" stroke="{p["accent2"]}" stroke-width="0.9">'
        f'<animate attributeName="cx" values="{smil_values(orb_cx)}" dur="{dur}" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(orb_cy)}" dur="{dur}" repeatCount="indefinite"/></circle>',
        "</g>",
    ]


def render_contrib_diorama(mode: str, grid: list[list[int]], total_str: str) -> str:
    """Render complete Contribution Diorama SVG."""
    p = PALETTES[mode]
    colors = CONTRIB_COLORS[mode]
    col_peaks = [max(col) for col in grid]

    backdrop_svg = "\n  ".join(build_backdrop_and_rails(p, mode))
    matrix_svg = "\n  ".join(build_green_matrix(grid, p, mode))
    tin_bot_svg = "\n  ".join(build_tin_bot(col_peaks, p, mode))
    wanderer_svg = "\n  ".join(build_crescent_wanderer(col_peaks, p, mode))

    # Bottom 5-square legend
    legend_cells = []
    for idx, col in enumerate(colors):
        lx = 758.0 + idx * 13.0
        legend_cells.append(
            f'<rect x="{fmt(lx)}" y="262.5" width="9.5" height="9.5" rx="2" fill="{col}"/>'
        )
    legend_svg = "".join(legend_cells)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Live green contribution diorama with animated Tin-Bot and Crescent Wanderer">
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

  <!-- Machinarium Corner Rivets & Top Brass Accent -->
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
  {tin_bot_svg}
  {wanderer_svg}

  <!-- Bottom Legend Bar -->
  <text x="24" y="270" font-family="{FONT_MONO}" font-size="9.2" letter-spacing="0.7" fill="{p['ink_dim']}">PATROL: TIN-BOT [UPPER RIDGE]  ·  CRESCENT WANDERER [LOWER RAIL]</text>
  <text x="750" y="270" text-anchor="end" font-family="{FONT_MONO}" font-size="9" fill="{p['ink_dim']}">LESS</text>
  {legend_svg}
  <text x="826" y="270" font-family="{FONT_MONO}" font-size="9" fill="{p['ink_dim']}">MORE</text>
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
