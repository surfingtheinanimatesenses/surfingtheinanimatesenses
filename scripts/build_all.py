"""Unified generator runner & GitHub SVG sandbox validator."""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
MAX_BYTES = 340_000

sys.path.insert(0, str(SCRIPTS_DIR))
import build_svgs  # noqa: E402
import gen_contrib_diorama  # noqa: E402
import gen_footer  # noqa: E402
import gen_hero  # noqa: E402
import gen_workbench  # noqa: E402


def validate_svg(path: Path) -> None:
    """Enforce GitHub sandbox constraints, valid XML, SMIL consistency, and byte budget."""
    raw = path.read_bytes()
    size = len(raw)
    assert size < MAX_BYTES, f"{path.name} exceeds budget: {size} >= {MAX_BYTES} bytes"

    text = raw.decode("utf-8")
    lower = text.lower()
    assert "<script" not in lower, f"{path.name} contains forbidden <script>"
    assert "<foreignobject" not in lower, f"{path.name} contains forbidden <foreignObject>"

    # Allow only the standard W3C SVG xmlns URI; forbid any other http:// or https:// URLs
    stripped = text.replace("http://www.w3.org/2000/svg", "")
    assert "http://" not in stripped and "https://" not in stripped, (
        f"{path.name} contains forbidden external URL"
    )

    # Parse XML strictly
    root = ET.fromstring(text)

    # Verify SMIL <animate> keyframes have consistent command signatures & loop closure
    for anim in root.iter("{http://www.w3.org/2000/svg}animate"):
        values = anim.attrib.get("values")
        if not values:
            continue
        frames = values.split(";")
        assert len(frames) >= 2, f"{path.name} has < 2 SMIL keyframes"
        assert frames[0] == frames[-1], f"{path.name} SMIL loop does not close cleanly"
        if anim.attrib.get("attributeName") == "d":
            sig0 = re.findall(r"[A-Za-z]", frames[0])
            for idx, fr in enumerate(frames[1:], start=1):
                sig = re.findall(r"[A-Za-z]", fr)
                assert sig == sig0, (
                    f"{path.name} SMIL path command mismatch at frame {idx}: {sig} != {sig0}"
                )


def main() -> None:
    gen_hero.main()
    build_svgs.main()
    gen_workbench.main()
    gen_contrib_diorama.main()
    gen_footer.main()

    svgs = sorted(ASSETS.glob("*.svg"))
    assert svgs, "No SVGs were generated!"
    print("\n=== SVG SANDBOX VALIDATION ===")
    for svg_path in svgs:
        validate_svg(svg_path)
        kb = svg_path.stat().st_size / 1024.0
        print(f"OK  {svg_path.name:32s}  {kb:6.1f} KB")
    print(f"\nAll {len(svgs)} SVGs passed strict GitHub sandbox & SMIL checks.")


if __name__ == "__main__":
    main()
