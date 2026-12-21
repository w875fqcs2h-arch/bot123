"""Keyboard output. pyautogui / pygetwindow are imported lazily."""
from __future__ import annotations


class InputController:
    def __init__(self, window_title: str | None = None):
        self.window_title = window_title
        self._gui = None
        self._held: set[str] = set()

    def _deps(self):
        if self._gui is None:
            global pyautogui
            import pyautogui as _pyautogui

            pyautogui = _pyautogui
            self._gui = pyautogui
        return self._gui

    def focus_game(self) -> None:
        """Activate the game window when PyGetWindow is available."""
        try:
            import pygetwindow
        except ImportError:
            return
        title = (self.window_title or "").lower()
        for win in pygetwindow.getAllWindows():
            if title and title in win.title.lower():
                win.activate()
                return

    def tap(self, key: str) -> None:
        gui = self._deps()
        gui.keyDown(key)
        gui.keyUp(key)

    def press(self, key: str) -> None:
        """Hold a key down until release() is called for it."""
        gui = self._deps()
        gui.keyDown(key)
        self._held.add(key)

    def release(self, key: str) -> None:
        gui = self._deps()
        gui.keyUp(key)
        self._held.discard(key)

    def release_all(self) -> None:
        for key in list(self._held):
            self.release(key)
