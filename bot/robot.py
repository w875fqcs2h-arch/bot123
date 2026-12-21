"""Main farm loop: observe the screen, ask the engine what to do, do it.

Usage:
    python -m bot.robot --config config.json

For the offline/private copy only. Calibrate config.json and the templates
first (see README.md); the bot will not work with default values as-is.
"""
from __future__ import annotations

import argparse
import time

from .config import BotConfig
from .inputs import InputController
from .logic import FarmEngine, Observation, State
from .vision import ScreenReader


def observe(reader: ScreenReader) -> Observation:
    return Observation(
        health=reader.health_fraction(),
        in_combat=reader.matches("in_combat"),
        loot_visible=reader.matches("loot"),
    )


def run(config: BotConfig) -> None:
    reader = ScreenReader(config)
    inputs = InputController(config.game_window_title)
    engine = FarmEngine(config)
    inputs.focus_game()
    held: str | None = None
    try:
        while engine.state is not State.STOPPED:
            action = engine.update(observe(reader))
            if action.kind == "move" and action.key:
                if held != action.key:
                    if held is not None:
                        inputs.release(held)
                    inputs.press(action.key)
                    held = action.key
            else:
                if held is not None:
                    inputs.release(held)
                    held = None
                if action.kind in ("skill", "potion", "loot") and action.key:
                    inputs.tap(action.key)
                elif action.kind == "stop":
                    break
            time.sleep(config.poll_interval)
    except KeyboardInterrupt:
        pass
    finally:
        if held is not None:
            inputs.release(held)
        inputs.release_all()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json", help="path to the JSON config")
    args = parser.parse_args()
    run(BotConfig.from_file(args.config))


if __name__ == "__main__":
    main()
