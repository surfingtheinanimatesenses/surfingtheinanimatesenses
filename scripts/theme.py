"""Shared palettes, 3D projection, formatting, and SVG path utilities.

Blends relativistic black-hole lensing geometry, Machinarium hand-etched brass
and drafting ink aesthetics, and Hylics 2 warm-ochre/oxidized-verdigris palettes.
"""

from __future__ import annotations

import html
import math
from typing import Iterable, Sequence

FONT_MONO = "ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace"
FONT_SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

PALETTES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0d1117",
        "card_bg": "#10151d",
        "void": "#04060a",
        "ink": "#ede4d3",
        "ink_muted": "#8f887a",
        "ink_dim": "#5c564c",
        "accent1": "#f09a3e",
        "accent1_hot": "#ffd691",
        "accent1_deep": "#b84b24",
        "accent2": "#52bfa9",
        "accent2_dim": "#265d54",
        "grid": "#222936",
        "grid_hi": "#40352a",
        "border": "#262c36",
        "border_brass": "#614830",
        "viewport_bg": "#090d13",
    },
    "light": {
        "bg": "#ffffff",
        "card_bg": "#faf7f2",
        "void": "#151210",
        "ink": "#1a1714",
        "ink_muted": "#696055",
        "ink_dim": "#9e9588",
        "accent1": "#c95b18",
        "accent1_hot": "#e88c2a",
        "accent1_deep": "#873312",
        "accent2": "#1b7a6b",
        "accent2_dim": "#89c2b8",
        "grid": "#e3ddd3",
        "grid_hi": "#c7b199",
        "border": "#dfd8cc",
        "border_brass": "#c49a74",
        "viewport_bg": "#f2ede4",
    },
}

LANG_COLORS: dict[str, dict[str, str]] = {
    "dark": {
        "JavaScript": "#f0c954",
        "Python": "#52bfa9",
        "C++": "#f09a3e",
        "C": "#8f887a",
        "Rust": "#d97543",
        "TypeScript": "#5fa8d3",
        "Go": "#63c7b2",
        "HTML": "#e07a5f",
        "CSS": "#81b29a",
        "GLSL": "#e6a15c",
    },
    "light": {
        "JavaScript": "#b8870b",
        "Python": "#1b7a6b",
        "C++": "#c95b18",
        "C": "#554e45",
        "Rust": "#a6441c",
        "TypeScript": "#2b6cb0",
        "Go": "#0d7a5f",
        "HTML": "#b5472a",
        "CSS": "#3a7d5c",
        "GLSL": "#9c5218",
    },
}

CONTRIB_COLORS: dict[str, list[str]] = {
    "dark": ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"],
    "light": ["#ebe8e0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
}


def fmt(value: float) -> str:
    """Format float to 1 decimal place without '-0.0' artifacts."""
    rounded = round(value, 1)
    if rounded == 0.0:
        return "0.0"
    return f"{rounded:.1f}"


def fmt_pt(x: float, y: float) -> str:
    """Format a 2D point compactly."""
    return f"{fmt(x)},{fmt(y)}"


def polyline_d(pts: Sequence[tuple[float, float]], closed: bool = False) -> str:
    """Build deterministic M/L path string so every SMIL keyframe shares command count."""
    if not pts:
        return ""
    parts = [f"M{fmt_pt(pts[0][0], pts[0][1])}"]
    for x, y in pts[1:]:
        parts.append(f"L{fmt_pt(x, y)}")
    if closed:
        parts.append("Z")
    return "".join(parts)


def rotate_xyz(
    x: float, y: float, z: float, rx: float, ry: float, rz: float
) -> tuple[float, float, float]:
    """Rotate 3D vector around X, then Y, then Z axes (radians)."""
    # X rotation
    cx, sx = math.cos(rx), math.sin(rx)
    y1 = y * cx - z * sx
    z1 = y * sx + z * cx
    # Y rotation
    cy, sy = math.cos(ry), math.sin(ry)
    x2 = x * cy + z1 * sy
    z2 = -x * sy + z1 * cy
    # Z rotation
    cz, sz = math.cos(rz), math.sin(rz)
    x3 = x2 * cz - y1 * sz
    y3 = x2 * sz + y1 * cz
    return x3, y3, z2


def project_3d(
    x: float,
    y: float,
    z: float,
    cx: float,
    cy: float,
    fov: float = 420.0,
    cam_z: float = 420.0,
) -> tuple[float, float, float]:
    """Perspective projection returning (screen_x, screen_y, depth_scale)."""
    denom = max(40.0, cam_z + z)
    scale = fov / denom
    return cx + x * scale, cy + y * scale, scale


def wrap_text(text: str, max_chars: int, max_lines: int = 3) -> list[str]:
    """Word-wrap text cleanly to prevent SVG <text> clipping."""
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
            if len(lines) >= max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    elif current and len(lines) == max_lines:
        # Append ellipsis cleanly if truncated
        last = lines[-1]
        if len(last) > max_chars - 1:
            last = last[: max_chars - 1].rstrip()
        lines[-1] = last + "…"
    return lines


def xml_escape(text: str) -> str:
    """Escape text for safe inclusion inside XML/SVG nodes."""
    return html.escape(text, quote=True)


def smil_values(frames: Iterable[str]) -> str:
    """Join SMIL keyframes; callers should ensure frames[0] == frames[-1] for seamless loops."""
    return ";".join(frames)
