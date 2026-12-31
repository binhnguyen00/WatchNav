#!/usr/bin/env python3
"""Copies WatchApp/ to an output folder, adapted to one watch model.

The sources in WatchApp/ are written for the 466x466 GT 4. Lite wearables use raw pixels here
(autoDesignWidth is false), so smaller screens need their own full-screen size and HUD offsets.

  tools/prepare-watch-variant.py gt2-46mm build/watch-gt2-46mm --api 3
"""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

BASE_SIZE = 466
SCREEN_SIZES = {"gt4": 466, "gt2-46mm": 454}


def adapt_css(text, size):
    shift = (BASE_SIZE - size) // 2
    text = re.sub(rf"\b{BASE_SIZE}px\b", f"{size}px", text)
    # Absolutely placed HUD blocks keep their distance to the screen centre
    return re.sub(
        r"^(\s*(?:top|left):\s*)(\d+)px",
        lambda m: f"{m[1]}{int(m[2]) - shift}px",
        text,
        flags=re.MULTILINE,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", choices=SCREEN_SIZES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--api", type=int, default=6, help="lowest watch API level the package accepts")
    parser.add_argument("--package", help="watch package name registered in AppGallery Connect")
    args = parser.parse_args()

    source = Path(__file__).resolve().parent.parent / "WatchApp"
    if args.output.exists():
        sys.exit(f"{args.output} already exists")
    shutil.copytree(source, args.output, ignore=shutil.ignore_patterns("build"))

    # Files a model needs instead of, or on top of, the shared ones
    overlay = source.parent / "WatchVariants" / args.model
    if overlay.is_dir():
        shutil.copytree(overlay, args.output, dirs_exist_ok=True)

    main_dir = args.output / "entry/src/main"
    size = SCREEN_SIZES[args.model]
    if size != BASE_SIZE:
        for css in main_dir.rglob("*.css"):
            css.write_text(adapt_css(css.read_text(encoding="utf-8"), size), encoding="utf-8")

    config_path = main_dir / "config.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    if args.package:
        if not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_]*(\.[a-zA-Z][a-zA-Z0-9_]*)+", args.package):
            sys.exit("--package is not a valid package name")
        config["app"]["bundleName"] = args.package
    api = config["app"]["apiVersion"]
    if not 1 <= args.api <= api["target"]:
        sys.exit(f"--api must be between 1 and {api['target']}")
    if args.api != api["compatible"]:
        # Older installers may compare either value with the watch's own API level
        api["compatible"] = api["target"] = args.api
    config["module"]["js"][0]["window"]["designWidth"] = size
    config_path.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{args.model}: {size}x{size}, compatible API {args.api} -> {args.output}")


if __name__ == "__main__":
    main()
