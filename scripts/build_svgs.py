"""Extensible Bento project card SVG generator & README grid updater.

Reads projects.json, fetches live GitHub repo stats (with offline fallback),
renders dark/light animated SVG cards with unique procedural motifs per project,
and updates the <!-- PROJECTS:START --> ... <!-- PROJECTS:END --> block in README.md.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from theme import (
    FONT_MONO,
    FONT_SANS,
    LANG_COLORS,
    PALETTES,
    fmt,
    fmt_pt,
    polyline_d,
    project_3d,
    rotate_xyz,
    smil_values,
    wrap_text,
    xml_escape,
)

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
PROJECTS_JSON = ROOT / "projects.json"
README_PATH = ROOT / "README.md"

AUTO_MOTIFS = [
    "polyhedron",
    "topography",
    "singularity",
    "waveform",
    "physics",
    "telemetry",
]


def slugify(name: str) -> str:
    """Turn a repo name into a clean lowercase filename slug."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def fetch_repo_stats(
    username: str,
    repo: str,
    fallback_stars: int,
    fallback_language: str,
) -> tuple[int, str]:
    """Fetch live star count and primary language from GitHub API with safe fallback."""
    url = f"https://api.github.com/repos/{username}/{repo}"
    headers = {
        "User-Agent": "surfingtheinanimatesenses-readme-gen",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=6) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            stars = int(data.get("stargazers_count", fallback_stars))
            lang = data.get("language") or fallback_language
            return stars, str(lang)
    except (urllib.error.URLError, TimeoutError, ValueError, OSError):
        return fallback_stars, fallback_language


def _viewport_reticle(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Subtle Machinarium viewport crosshairs & corner rivets."""
    svg: list[str] = []
    # Faint crosshairs
    mx, my = vx + vw / 2.0, vy + vh / 2.0
    svg.append(
        f'<line x1="{fmt(vx + 6)}" y1="{fmt(my)}" x2="{fmt(vx + vw - 6)}" y2="{fmt(my)}" '
        f'stroke="{p["grid"]}" stroke-width="0.6" stroke-dasharray="2 3"/>'
        f'<line x1="{fmt(mx)}" y1="{fmt(vy + 6)}" x2="{fmt(mx)}" y2="{fmt(vy + vh - 6)}" '
        f'stroke="{p["grid"]}" stroke-width="0.6" stroke-dasharray="2 3"/>'
    )
    # Corner micro-ticks
    for cx, cy in [(vx + 6, vy + 6), (vx + vw - 6, vy + 6), (vx + 6, vy + vh - 6), (vx + vw - 6, vy + vh - 6)]:
        svg.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="1.1" fill="{p["border_brass"]}"/>')
    return svg


def motif_physics(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """2D rigid-body bounce + Hylics deformable spring-mesh floor simulation (32 frames)."""
    n_frames = 32
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx = vx + vw * 0.5
    floor_y = vy + vh * 0.76
    left_x = vx + 10.0
    right_x = vx + vw - 10.0

    # Deformable spring-mesh floor (17 vertices) + rigid rotating diamond + brass orb
    mesh_pts = 17
    mesh_frames: list[str] = []
    poly_frames: list[str] = []
    orb_cx: list[str] = []
    orb_cy: list[str] = []
    ripple_r: list[str] = []
    ripple_op: list[str] = []

    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        # Parabolic bounce: period 1.0, impact at t = 0.0 / 0.5 / 1.0
        phase = (2.0 * t) % 1.0
        h = 4.0 * phase * (1.0 - phase)  # 0 at impact, 1 at apex
        # Diamond travels slightly left-right smoothly on full period t
        dx = cx - 14.0 + 18.0 * math.sin(2.0 * math.pi * t)
        dy = floor_y - 11.0 - 44.0 * h
        rot = 2.0 * math.pi * t + 0.35 * math.sin(4.0 * math.pi * t)

        # Impact depression on the spring-mesh floor right after bounce (phase near 0..0.35)
        impact = math.exp(-phase * 6.0) * math.cos(phase * 14.0)
        pts: list[tuple[float, float]] = []
        for i in range(mesh_pts):
            u = i / (mesh_pts - 1)
            mx = left_x + u * (right_x - left_x)
            dist = abs(mx - dx) / 26.0
            dip = 9.0 * impact * math.exp(-dist * dist)
            # Subtle ambient Hylics undulation
            amb = 1.6 * math.sin(3.0 * math.pi * u + 2.0 * math.pi * t)
            pts.append((mx, floor_y + dip + amb))
        mesh_frames.append(polyline_d(pts))

        # Rotating rigid-body wireframe square/diamond
        rad = 11.5
        sq: list[tuple[float, float]] = []
        for k in range(4):
            ang = rot + k * (math.pi / 2.0)
            sq.append((dx + rad * math.cos(ang), dy + rad * math.sin(ang)))
        poly_frames.append(polyline_d(sq, closed=True))

        # Secondary counter-bouncing brass orb
        phase2 = (2.0 * t + 0.45) % 1.0
        h2 = 4.0 * phase2 * (1.0 - phase2)
        ox = cx + 22.0 - 16.0 * math.sin(2.0 * math.pi * t)
        oy = floor_y - 5.5 - 32.0 * h2
        orb_cx.append(fmt(ox))
        orb_cy.append(fmt(oy))

        # Impact ripple ring
        ripple_r.append(fmt(4.0 + 26.0 * phase))
        ripple_op.append(f"{max(0.0, 0.75 * (1.0 - phase * 1.35)):.2f}")

    # Lower spring-mesh shadow line
    svg.append(
        f'<path d="{mesh_frames[0]}" fill="none" stroke="{p["accent2"]}" stroke-width="1.6" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(mesh_frames)}" dur="4.2s" repeatCount="indefinite"/>'
        f"</path>"
    )
    # Impact ripple
    svg.append(
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(floor_y + 2)}" rx="{ripple_r[0]}" ry="4.5" '
        f'fill="none" stroke="{p["accent1"]}" stroke-width="1.0" opacity="{ripple_op[0]}">'
        f'<animate attributeName="rx" values="{smil_values(ripple_r)}" dur="4.2s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="{smil_values(ripple_op)}" dur="4.2s" repeatCount="indefinite"/>'
        f"</ellipse>"
    )
    # Rotating wireframe rigid body + center cross
    svg.append(
        f'<path d="{poly_frames[0]}" fill="{p["accent1"]}" fill-opacity="0.14" '
        f'stroke="{p["accent1_hot"]}" stroke-width="1.4" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(poly_frames)}" dur="4.2s" repeatCount="indefinite"/>'
        f"</path>"
    )
    # Secondary brass orb
    svg.append(
        f'<circle cx="{orb_cx[0]}" cy="{orb_cy[0]}" r="4.5" fill="{p["accent2"]}" fill-opacity="0.25" '
        f'stroke="{p["accent2"]}" stroke-width="1.3">'
        f'<animate attributeName="cx" values="{smil_values(orb_cx)}" dur="4.2s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(orb_cy)}" dur="4.2s" repeatCount="indefinite"/>'
        f"</circle>"
    )
    return svg


def motif_telemetry(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Dual-lane coding-duel oscilloscope + anonymized spectral radar (32 frames)."""
    n_frames = 32
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx, cy = vx + vw * 0.5, vy + vh * 0.5
    left_x = vx + 10.0
    span_w = vw - 20.0
    samples = 22

    wave1_frames: list[str] = []
    wave2_frames: list[str] = []
    radar_r: list[str] = []
    radar_op: list[str] = []

    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        pts1: list[tuple[float, float]] = []
        pts2: list[tuple[float, float]] = []
        for i in range(samples):
            u = i / (samples - 1)
            x = left_x + u * span_w
            env = math.sin(math.pi * u) ** 0.75
            y1 = (cy - 12.0) + env * (14.0 * math.sin(4.0 * math.pi * u - 2.0 * math.pi * t) + 5.0 * math.cos(6.0 * math.pi * u + 2.0 * math.pi * t))
            y2 = (cy + 14.0) + env * (12.0 * math.sin(3.0 * math.pi * u + 2.0 * math.pi * t) - 4.0 * math.sin(5.0 * math.pi * u - 4.0 * math.pi * t))
            pts1.append((x, y1))
            pts2.append((x, y2))
        wave1_frames.append(polyline_d(pts1))
        wave2_frames.append(polyline_d(pts2))

        radar_r.append(fmt(6.0 + 36.0 * t))
        radar_op.append(f"{0.65 * (1.0 - t):.2f}")

    # Spectral radar rings
    svg.append(
        f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="26" fill="none" stroke="{p["grid_hi"]}" stroke-width="0.8"/>'
        f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{radar_r[0]}" fill="none" stroke="{p["accent2"]}" stroke-width="1.0" opacity="{radar_op[0]}">'
        f'<animate attributeName="r" values="{smil_values(radar_r)}" dur="3.6s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="{smil_values(radar_op)}" dur="3.6s" repeatCount="indefinite"/>'
        f"</circle>"
    )
    # Dual-lane signal waves
    svg.append(
        f'<path d="{wave1_frames[0]}" fill="none" stroke="{p["accent1"]}" stroke-width="1.5" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(wave1_frames)}" dur="4.0s" repeatCount="indefinite"/>'
        f"</path>"
    )
    svg.append(
        f'<path d="{wave2_frames[0]}" fill="none" stroke="{p["accent2"]}" stroke-width="1.4" stroke-linecap="round">'
        f'<animate attributeName="d" values="{smil_values(wave2_frames)}" dur="4.0s" repeatCount="indefinite"/>'
        f"</path>"
    )
    # Anonymized node blips
    svg.append(
        f'<circle cx="{fmt(cx - 24)}" cy="{fmt(cy - 12)}" r="2.3" fill="{p["accent1_hot"]}"/>'
        f'<circle cx="{fmt(cx + 24)}" cy="{fmt(cy + 14)}" r="2.3" fill="{p["accent2"]}"/>'
    )
    return svg


def motif_polyhedron(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Rotating 3D wireframe octahedron inside a subtle outer cube (32 frames)."""
    n_frames = 32
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx, cy = vx + vw * 0.5, vy + vh * 0.5

    octa_verts = [(0, -28, 0), (28, 0, 0), (0, 0, 28), (-28, 0, 0), (0, 0, -28), (0, 28, 0)]
    octa_edges = [(0, 1), (0, 2), (0, 3), (0, 4), (5, 1), (5, 2), (5, 3), (5, 4), (1, 2), (2, 3), (3, 4), (4, 1)]
    cube_verts = [(sx * 24, sy * 24, sz * 24) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    cube_edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]

    octa_frames: list[str] = []
    cube_frames: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        ang = 2.0 * math.pi * t
        o_proj = [project_3d(*rotate_xyz(x, y, z, 0.45, ang, 0.2), cx, cy, 240.0, 240.0)[:2] for x, y, z in octa_verts]
        octa_frames.append("".join(f"M{fmt_pt(*o_proj[a])}L{fmt_pt(*o_proj[b])}" for a, b in octa_edges))

        c_proj = [project_3d(*rotate_xyz(x, y, z, 0.35, -ang, 0.15), cx, cy, 240.0, 240.0)[:2] for x, y, z in cube_verts]
        cube_frames.append("".join(f"M{fmt_pt(*c_proj[a])}L{fmt_pt(*c_proj[b])}" for a, b in cube_edges))

    svg.append(
        f'<path d="{cube_frames[0]}" fill="none" stroke="{p["accent2"]}" stroke-width="0.9" stroke-opacity="0.55">'
        f'<animate attributeName="d" values="{smil_values(cube_frames)}" dur="8s" repeatCount="indefinite"/>'
        f"</path>"
    )
    svg.append(
        f'<path d="{octa_frames[0]}" fill="none" stroke="{p["accent1_hot"]}" stroke-width="1.35" stroke-linejoin="round">'
        f'<animate attributeName="d" values="{smil_values(octa_frames)}" dur="8s" repeatCount="indefinite"/>'
        f"</path>"
    )
    return svg


def motif_topography(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Undulating Hylics-style concentric topographic contour rings (28 frames)."""
    n_frames = 28
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx, cy = vx + vw * 0.5, vy + vh * 0.5
    pts_n = 24
    rings = [(16.0, p["accent1_hot"], 1.4, 0.85), (27.0, p["accent1"], 1.2, 0.7), (38.0, p["accent2"], 1.0, 0.6), (48.0, p["border_brass"], 0.85, 0.5)]

    for r0, stroke, sw, op in rings:
        frames: list[str] = []
        for fr in range(n_frames + 1):
            t = (fr % n_frames) / n_frames
            pts: list[tuple[float, float]] = []
            for i in range(pts_n):
                th = 2.0 * math.pi * i / pts_n
                w = 3.2 * math.sin(3.0 * th - 2.0 * math.pi * t) + 1.8 * math.cos(5.0 * th + 2.0 * math.pi * t)
                r = r0 + w
                pts.append((cx + r * 1.15 * math.cos(th), cy + r * 0.82 * math.sin(th)))
            frames.append(polyline_d(pts, closed=True))
        svg.append(
            f'<path d="{frames[0]}" fill="none" stroke="{stroke}" stroke-width="{fmt(sw)}" stroke-opacity="{op:.2f}">'
            f'<animate attributeName="d" values="{smil_values(frames)}" dur="6.5s" repeatCount="indefinite"/>'
            f"</path>"
        )
    return svg


def motif_singularity(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Mini tilted black-hole ring + orbital particle (28 frames)."""
    n_frames = 28
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx, cy = vx + vw * 0.5, vy + vh * 0.5
    ox: list[str] = []
    oy: list[str] = []
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        ang = 2.0 * math.pi * t
        lx, ly = 44.0 * math.cos(ang), 14.0 * math.sin(ang)
        ox.append(fmt(cx + lx * 0.96 - ly * 0.25))
        oy.append(fmt(cy + lx * 0.25 + ly * 0.96))

    svg.append(
        f'<g transform="rotate(-14 {fmt(cx)} {fmt(cy)})">'
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="44" ry="14" fill="none" stroke="{p["accent1"]}" stroke-width="1.5"/>'
        f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="32" ry="10" fill="none" stroke="{p["accent2"]}" stroke-width="0.9" stroke-opacity="0.7"/>'
        f'</g>'
        f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="13" fill="{p["void"]}" stroke="{p["accent1_hot"]}" stroke-width="1.2"/>'
        f'<circle cx="{ox[0]}" cy="{oy[0]}" r="2.6" fill="{p["accent2"]}">'
        f'<animate attributeName="cx" values="{smil_values(ox)}" dur="5s" repeatCount="indefinite"/>'
        f'<animate attributeName="cy" values="{smil_values(oy)}" dur="5s" repeatCount="indefinite"/>'
        f"</circle>"
    )
    return svg


def motif_waveform(p: dict[str, str], vx: float, vy: float, vw: float, vh: float) -> list[str]:
    """Harmonic Lissajous figure-8 loop (30 frames)."""
    n_frames = 30
    svg = _viewport_reticle(p, vx, vy, vw, vh)
    cx, cy = vx + vw * 0.5, vy + vh * 0.5
    frames: list[str] = []
    pts_n = 36
    for fr in range(n_frames + 1):
        t = (fr % n_frames) / n_frames
        pts: list[tuple[float, float]] = []
        for i in range(pts_n):
            u = 2.0 * math.pi * i / pts_n
            x = cx + 44.0 * math.sin(2.0 * u + 2.0 * math.pi * t)
            y = cy + 32.0 * math.sin(3.0 * u)
            pts.append((x, y))
        frames.append(polyline_d(pts, closed=True))
    svg.append(
        f'<path d="{frames[0]}" fill="none" stroke="{p["accent1"]}" stroke-width="1.4" stroke-opacity="0.88">'
        f'<animate attributeName="d" values="{smil_values(frames)}" dur="7s" repeatCount="indefinite"/>'
        f"</path>"
    )
    return svg


MOTIF_REGISTRY = {
    "physics": motif_physics,
    "telemetry": motif_telemetry,
    "polyhedron": motif_polyhedron,
    "topography": motif_topography,
    "singularity": motif_singularity,
    "waveform": motif_waveform,
}


def pick_motif(motif_name: str, repo_name: str) -> str:
    """Resolve explicit motif or deterministically pick from repo hash."""
    if motif_name in MOTIF_REGISTRY:
        return motif_name
    digest = hashlib.sha256(repo_name.encode("utf-8")).digest()
    return AUTO_MOTIFS[digest[0] % len(AUTO_MOTIFS)]


def render_card(
    project: dict[str, Any],
    index: int,
    stars: int,
    language: str,
    mode: str,
    wide: bool = False,
) -> str:
    """Render one standalone animated SVG Bento card."""
    p = PALETTES[mode]
    w, h = (880, 176) if wide else (432, 204)
    vx, vy, vw, vh = (638.0, 28.0, 218.0, 120.0) if wide else (278.0, 42.0, 136.0, 118.0)

    title = xml_escape(str(project["title"]))
    badge = xml_escape(str(project.get("badge", "project")).upper())
    idx_str = f"{index + 1:02d}"
    tagline_raw = str(project["tagline"])
    lines = wrap_text(tagline_raw, max_chars=66 if wide else 32, max_lines=2 if wide else 3)

    lang_col = LANG_COLORS[mode].get(language, p["accent1"])
    stack_items = [str(s) for s in project.get("stack", [language])][:3]
    stack_str = xml_escape("  ·  ".join(stack_items))
    has_live = bool(project.get("live_url"))

    motif_key = pick_motif(str(project.get("motif", "auto")), str(project["repo"]))
    motif_svg = "\n    ".join(MOTIF_REGISTRY[motif_key](p, vx, vy, vw, vh))

    # Build wrapped tagline tspans cleanly
    text_x = 24
    title_y = 66 if wide else 68
    tagline_y0 = 92 if wide else 94
    tspans = "".join(
        f'<tspan x="{text_x}" dy="{0 if i == 0 else 17}">{xml_escape(line)}</tspan>'
        for i, line in enumerate(lines)
    )

    footer_y = h - 22
    star_label = f"★ {stars}"
    link_hint = "live ↗" if has_live else "repo ↗"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{title} — {xml_escape(tagline_raw)}">
  <defs>
    <style>
      .act-pulse {{ animation: actPulse 3.0s ease-in-out infinite; }}
      @keyframes actPulse {{ 0%, 100% {{ opacity: 0.55; }} 50% {{ opacity: 1; }} }}
    </style>
    <clipPath id="vp-clip">
      <rect x="{fmt(vx)}" y="{fmt(vy)}" width="{fmt(vw)}" height="{fmt(vh)}" rx="6"/>
    </clipPath>
  </defs>

  <!-- Card Plate -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="10" fill="{p['card_bg']}" stroke="{p['border']}" stroke-width="1"/>

  <!-- Machinarium Corner Rivets & Top Brass Accent -->
  <rect x="24" y="0.5" width="44" height="2" rx="1" fill="{p['accent1']}"/>
  <circle cx="11" cy="11" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="{w - 11}" cy="11" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="11" cy="{h - 11}" r="1.4" fill="{p['border_brass']}"/>
  <circle cx="{w - 11}" cy="{h - 11}" r="1.4" fill="{p['border_brass']}"/>

  <!-- Header Row -->
  <text x="{text_x}" y="29" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="1.3" fill="{p['ink_dim']}">{idx_str} // {badge}</text>
  <circle cx="{w - 64}" cy="25.5" r="2.6" fill="{p['accent2']}" class="act-pulse"/>
  <text x="{w - 22}" y="29" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" fill="{p['ink_muted']}">{xml_escape(star_label)}</text>

  <!-- Project Title & Wrapped Description -->
  <text x="{text_x}" y="{title_y}" font-family="{FONT_SANS}" font-size="19" font-weight="700" letter-spacing="-0.3" fill="{p['ink']}">{title}</text>
  <text x="{text_x}" y="{tagline_y0}" font-family="{FONT_SANS}" font-size="12" fill="{p['ink_muted']}">{tspans}</text>

  <!-- Procedural Miniature Viewport -->
  <rect x="{fmt(vx)}" y="{fmt(vy)}" width="{fmt(vw)}" height="{fmt(vh)}" rx="6" fill="{p['viewport_bg']}" stroke="{p['border_brass']}" stroke-width="0.9"/>
  <g clip-path="url(#vp-clip)">
    {motif_svg}
  </g>

  <!-- Footer Stack & Action Hint -->
  <line x1="{text_x}" y1="{footer_y - 16}" x2="{fmt(vx - 16)}" y2="{footer_y - 16}" stroke="{p['border']}" stroke-width="0.8"/>
  <circle cx="{text_x + 4}" cy="{footer_y - 3.5}" r="3.5" fill="{lang_col}"/>
  <text x="{text_x + 13}" y="{footer_y}" font-family="{FONT_MONO}" font-size="10" fill="{p['ink_muted']}">{stack_str}</text>
  <text x="{fmt(vx - 16)}" y="{footer_y}" text-anchor="end" font-family="{FONT_MONO}" font-size="10" fill="{p['accent1']}">{link_hint}</text>
</svg>
"""


def render_bento_table(username: str, projects: list[dict[str, Any]]) -> str:
    """Build clickable 2-column borderless HTML table for README.md."""
    lines = ['<table align="center">']
    total = len(projects)
    i = 0
    while i < total:
        # If odd count and we're at the last single card, span 2 columns using wide card
        if i == total - 1 and total % 2 == 1:
            proj = projects[i]
            slug = slugify(proj["repo"])
            href = f"https://github.com/{username}/{proj['repo']}"
            alt = xml_escape(f"{proj['title']} — {proj['tagline']}")
            lines.append("  <tr>")
            lines.append('    <td colspan="2" align="center">')
            lines.append(f'      <a href="{href}">')
            lines.append("        <picture>")
            lines.append(f'          <source media="(prefers-color-scheme: dark)" srcset="assets/card-{slug}-dark.svg" />')
            lines.append(f'          <img src="assets/card-{slug}-light.svg" alt="{alt}" width="880" />')
            lines.append("        </picture>")
            lines.append("      </a>")
            lines.append("    </td>")
            lines.append("  </tr>")
            i += 1
        else:
            lines.append("  <tr>")
            for col in range(2):
                if i + col < total:
                    proj = projects[i + col]
                    slug = slugify(proj["repo"])
                    href = f"https://github.com/{username}/{proj['repo']}"
                    alt = xml_escape(f"{proj['title']} — {proj['tagline']}")
                    lines.append('    <td align="center">')
                    lines.append(f'      <a href="{href}">')
                    lines.append("        <picture>")
                    lines.append(f'          <source media="(prefers-color-scheme: dark)" srcset="assets/card-{slug}-dark.svg" />')
                    lines.append(f'          <img src="assets/card-{slug}-light.svg" alt="{alt}" width="432" />')
                    lines.append("        </picture>")
                    lines.append("      </a>")
                    lines.append("    </td>")
            lines.append("  </tr>")
            i += 2
    lines.append("</table>")
    return "\n".join(lines)


def update_readme_projects(username: str, projects: list[dict[str, Any]]) -> None:
    """Replace <!-- PROJECTS:START --> ... <!-- PROJECTS:END --> block if README exists."""
    if not README_PATH.exists():
        return
    text = README_PATH.read_text(encoding="utf-8")
    start_marker = "<!-- PROJECTS:START -->"
    end_marker = "<!-- PROJECTS:END -->"
    if start_marker not in text or end_marker not in text:
        return
    table_html = render_bento_table(username, projects)
    pattern = re.compile(
        re.escape(start_marker) + r".*?" + re.escape(end_marker),
        flags=re.DOTALL,
    )
    updated = pattern.sub(f"{start_marker}\n{table_html}\n{end_marker}", text, count=1)
    README_PATH.write_text(updated, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(PROJECTS_JSON.read_text(encoding="utf-8"))
    username = str(cfg["username"])
    projects: list[dict[str, Any]] = cfg["projects"]
    total = len(projects)

    for idx, proj in enumerate(projects):
        repo = str(proj["repo"])
        slug = slugify(repo)
        is_wide = idx == total - 1 and total % 2 == 1
        stars, lang = fetch_repo_stats(
            username,
            repo,
            int(proj.get("fallback_stars", 0)),
            str(proj.get("fallback_language", "C++")),
        )
        for mode in ("dark", "light"):
            out = ASSETS / f"card-{slug}-{mode}.svg"
            content = render_card(proj, idx, stars, lang, mode, wide=is_wide)
            out.write_text(content, encoding="utf-8")
            print(f"wrote {out.name}: {len(content.encode('utf-8')) / 1024:.1f} KB (stars={stars}, lang={lang})")

    update_readme_projects(username, projects)


if __name__ == "__main__":
    main()
