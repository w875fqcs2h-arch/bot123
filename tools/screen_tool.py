"""Screen utilities for calibrating the bot to your game client.

Usage:
    python tools/screen_tool.py capture screen.png
        Save a full screenshot so you can pick regions from it.

    python tools/screen_tool.py template <x> <y> <w> <h> <name>
        Save the region as templates/<name>.png. Grab "in_combat" from a
        combat frame and "loot" from a frame showing loot sparkles.

    python tools/screen_tool.py pixel <x> <y>
        Print the BGR color under a pixel, to calibrate health_bar colors.
"""
from __future__ import annotations

import os
import sys


def _deps():
    import cv2
    import mss
    import numpy as np

    return cv2, mss, np


def capture(out_path: str) -> None:
    cv2, mss, np = _deps()
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[0])
        frame = np.array(shot)[:, :, :3]
    cv2.imwrite(out_path, frame)
    print(f"saved {out_path}")


def template(x: int, y: int, w: int, h: int, name: str) -> None:
    cv2, mss, np = _deps()
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[0])
        frame = np.array(shot)[:, :, :3]
    region = frame[y : y + h, x : x + w]
    if region.size == 0:
        raise SystemExit(f"empty region: x={x} y={y} w={w} h={h}")
    os.makedirs("templates", exist_ok=True)
    out_path = os.path.join("templates", name + ".png")
    cv2.imwrite(out_path, region)
    print(f"saved {out_path}")


def pixel(x: int, y: int) -> None:
    _, mss, np = _deps()
    with mss.mss() as sct:
        shot = sct.grab(sct.monitors[0])
        frame = np.array(shot)[:, :, :3]
    b, g, r = (int(v) for v in frame[y, x])
    print(f"pixel ({x}, {y}) BGR = [{b}, {g}, {r}]")


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        return
    command, args = sys.argv[1], sys.argv[2:]
    if command == "capture" and len(args) == 1:
        capture(args[0])
    elif command == "template" and len(args) == 5:
        template(int(args[0]), int(args[1]), int(args[2]), int(args[3]), args[4])
    elif command == "pixel" and len(args) == 2:
        pixel(int(args[0]), int(args[1]))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
