"""Configuration loading and validation for the farm bot."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from typing import Any


@dataclass
class BotConfig:
    # Game / loop
    game_window_title: str = "Drakensang Online"
    poll_interval: float = 0.1  # seconds between observe/decide steps

    # Mage skill rotation (key names as understood by pyautogui, e.g. "1", "f1")
    skill_rotation: list[str] = field(default_factory=lambda: ["1", "2", "3", "4"])
    global_cooldown: float = 1.5  # minimum seconds between any skill press
    skill_cooldowns: dict[str, float] = field(default_factory=dict)  # per-key cooldown override

    # Potions
    potion_key: str = "5"
    potion_health_threshold: float = 0.35  # drink below this health fraction
    potion_cooldown: float = 5.0

    # Looting
    loot_key: str = "l"
    loot_interval: float = 0.5
    loot_hold_seconds: float = 2.0  # grace period after combat before deciding loot is done

    # Movement between packs
    move_hold_key: str = "w"
    move_step_seconds: float = 1.0

    # Combat detection
    combat_timeout: float = 2.0  # no "in_combat" match for this long => combat over

    # Vision
    templates_dir: str = "templates"
    template_threshold: float = 0.85
    health_bar: dict[str, Any] = field(default_factory=dict)
    # {"region": [x, y, w, h], "lower": [B, G, R], "upper": [B, G, R]}
    # Leave empty to disable health reading (potions and death detection stay off).

    @classmethod
    def from_file(cls, path: str) -> "BotConfig":
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("Config root must be a JSON object")
        known = {f.name for f in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"Unknown config keys: {sorted(unknown)}")
        config = cls(**data)
        config.validate()
        return config

    def validate(self) -> None:
        if not 0.0 < self.potion_health_threshold <= 1.0:
            raise ValueError("potion_health_threshold must be in (0, 1]")
        for name in (
            "poll_interval",
            "global_cooldown",
            "potion_cooldown",
            "loot_interval",
            "loot_hold_seconds",
            "move_step_seconds",
            "combat_timeout",
        ):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        if not 0.0 < self.template_threshold <= 1.0:
            raise ValueError("template_threshold must be in (0, 1]")
        if self.health_bar:
            region = self.health_bar.get("region")
            if (
                not isinstance(region, list)
                or len(region) != 4
                or any(not isinstance(v, int) or v < 0 for v in region)
                or region[2] == 0
                or region[3] == 0
            ):
                raise ValueError("health_bar.region must be [x, y, w, h] with positive w/h")
            for key in ("lower", "upper"):
                value = self.health_bar.get(key)
                if (
                    not isinstance(value, list)
                    or len(value) != 3
                    or any(not isinstance(v, int) or not 0 <= v <= 255 for v in value)
                ):
                    raise ValueError(f"health_bar.{key} must be [B, G, R] with values 0-255")
