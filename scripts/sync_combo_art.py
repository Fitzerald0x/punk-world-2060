#!/usr/bin/env python3
"""Compress and sync generated Genre x Modifier artworks into assets/combos/
and update data/styles.json with comboImages mapping."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path("/Users/hoboi/Documents/The Punk World of 2060")
COMBOS_DIR = ROOT / "assets" / "combos"
STYLES_PATH = ROOT / "data" / "styles.json"
MANIFEST_PATH = ROOT / "scripts" / "combo_manifest.json"
COMBOS_DIR.mkdir(parents=True, exist_ok=True)


def compress_image(src: Path, dst: Path):
    """Resize to max 1280px wide and compress JPEG quality 78 via macOS sips (~120-180KB)."""
    subprocess.check_call(
        [
            "sips",
            "-Z", "1280",
            "-s", "format", "jpeg",
            "-s", "formatOptions", "78",
            str(src),
            "--out", str(dst),
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    styles = json.loads(STYLES_PATH.read_text(encoding="utf-8"))
    combo_map = {}

    total_kb = 0.0
    missing = []
    for entry in manifest:
        key = f"{entry['genre']}|{entry['modifier']}"
        src = Path(entry["src"])
        dst = COMBOS_DIR / f"{entry['slug']}.jpg"
        if not src.exists():
            missing.append((key, str(src)))
            continue
        compress_image(src, dst)
        kb = dst.stat().st_size / 1024
        total_kb += kb
        combo_map[key] = f"./assets/combos/{entry['slug']}.jpg"
        print(f"OK {entry['slug']:42s} ({kb:5.1f} KB) <- {key}")

    # Also compress base 7 vibe images if still large (>300KB)
    for g in styles["genres"]:
        p = ROOT / g["image"].lstrip("./")
        if p.exists() and p.stat().st_size > 300 * 1024:
            compress_image(p, p)
            print(f"Compressed base {p.name}: {p.stat().st_size / 1024:.1f} KB")

    styles["comboImages"] = combo_map
    STYLES_PATH.write_text(json.dumps(styles, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nSynced {len(combo_map)}/{len(manifest)} combo artworks ({total_kb / 1024:.2f} MB total). Missing: {len(missing)}")
    if missing:
        for m in missing:
            print("  MISSING:", m)
        sys.exit(1)


if __name__ == "__main__":
    main()
