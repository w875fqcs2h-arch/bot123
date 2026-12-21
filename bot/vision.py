"""Screen capture, template matching and health-bar reading.

Heavy dependencies (mss, numpy, opencv) are imported lazily so the pure
logic in bot.logic stays importable and testable without them.

Frames are BGR numpy arrays, matching OpenCV's imread() channel order so
templates saved by tools/screen_tool.py can be matched directly.
"""
from __future__ import annotations

import os

from .config import BotConfig


class ScreenReader:
    def __init__(self, config: BotConfig):
        self.config = config
        self._deps_loaded = False

    def _deps(self):
        if not self._deps_loaded:
            global mss, np, cv2
            import cv2 as _cv2
            import mss as _mss
            import numpy as _np

            mss, np, cv2 = _mss, _np, _cv2
            self._deps_loaded = True
        return mss, np, cv2

    def capture(self):
        """Return the full screen as a BGR numpy array."""
        mss_mod, np_mod, _ = self._deps()
        with mss_mod.mss() as sct:
            shot = sct.grab(sct.monitors[0])
            return np_mod.array(shot)[:, :, :3]  # strip alpha, keep BGR

    def template_path(self, name: str) -> str:
        return os.path.join(self.config.templates_dir, name + ".png")

    def load_template(self, name: str):
        _, _, cv2_mod = self._deps()
        path = self.template_path(name)
        template = cv2_mod.imread(path, cv2_mod.IMREAD_COLOR)
        if template is None:
            raise FileNotFoundError(
                f"Template not found or unreadable: {path} "
                "(grab one with tools/screen_tool.py)"
            )
        return template

    def matches(self, name: str) -> bool:
        """True when the template appears anywhere on the current screen."""
        _, _, cv2_mod = self._deps()
        screen = self.capture()
        template = self.load_template(name)
        if (
            template.shape[0] > screen.shape[0]
            or template.shape[1] > screen.shape[1]
        ):
            return False
        result = cv2_mod.matchTemplate(screen, template, cv2_mod.TM_CCOEFF_NORMED)
        _, max_val, _, _ = cv2_mod.minMaxLoc(result)
        return max_val >= self.config.template_threshold

    def health_fraction(self):
        """Estimate the health bar fill fraction from its configured color range.

        Returns None when health_bar is not configured, which disables
        potion and death detection instead of guessing.
        """
        cfg = self.config.health_bar
        if not cfg:
            return None
        _, np_mod, cv2_mod = self._deps()
        x, y, w, h = cfg["region"]
        screen = self.capture()
        roi = screen[y : y + h, x : x + w]
        mask = cv2_mod.inRange(
            roi,
            np_mod.array(cfg["lower"], dtype=np_mod.uint8),
            np_mod.array(cfg["upper"], dtype=np_mod.uint8),
        )
        return float(cv2_mod.countNonZero(mask)) / float(w * h)
