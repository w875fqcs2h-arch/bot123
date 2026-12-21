"""Pure decision logic for the farm loop.

The engine performs no I/O: feed it Observations, get Actions out.
All timing goes through the injected clock so the logic is deterministic
and unit-testable without a screen, a game, or third-party packages.

States: COMBAT -> LOOT -> MOVE -> COMBAT ... -> STOPPED (on death).
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Optional

from .config import BotConfig


class State(Enum):
    COMBAT = "combat"
    LOOT = "loot"
    MOVE = "move"
    STOPPED = "stopped"


@dataclass
class Observation:
    health: Optional[float] = None  # fraction 0..1, None when unreadable
    in_combat: bool = False
    loot_visible: bool = False


@dataclass(frozen=True)
class Action:
    kind: str  # "skill" | "potion" | "loot" | "move" | "wait" | "stop"
    key: Optional[str] = None


class FarmEngine:
    def __init__(self, config: BotConfig, clock: Callable[[], float] = time.monotonic):
        self.config = config
        self.clock = clock
        self.state = State.COMBAT
        self._rotation_index = 0
        self._last_skill_at: dict[str, float] = {}
        self._last_any_skill_at = float("-inf")
        self._last_potion_at = float("-inf")
        self._last_loot_at = float("-inf")
        self._last_combat_at = clock()
        self._loot_entered_at = clock()
        self._move_until = 0.0
        self._zero_health_strikes = 0

    def update(self, obs: Observation) -> Action:
        now = self.clock()

        if self.state is State.STOPPED:
            return Action("wait")

        # Require two consecutive empty health readings before stopping,
        # so a single bad calibration frame cannot kill the run.
        if obs.health is not None and obs.health <= 0.0:
            self._zero_health_strikes += 1
            if self._zero_health_strikes >= 2:
                self.state = State.STOPPED
                return Action("stop")
            return Action("wait")
        self._zero_health_strikes = 0

        if self.state is State.COMBAT:
            return self._combat(now, obs)
        if self.state is State.LOOT:
            return self._loot(now, obs)
        return self._move(now)

    def _combat(self, now: float, obs: Observation) -> Action:
        cfg = self.config
        if obs.in_combat:
            self._last_combat_at = now
        elif now - self._last_combat_at >= cfg.combat_timeout:
            self.state = State.LOOT
            self._loot_entered_at = now
            return Action("wait")

        if (
            obs.health is not None
            and obs.health < cfg.potion_health_threshold
            and now - self._last_potion_at >= cfg.potion_cooldown
        ):
            self._last_potion_at = now
            return Action("potion", cfg.potion_key)

        rotation = cfg.skill_rotation
        if not rotation or now - self._last_any_skill_at < cfg.global_cooldown:
            return Action("wait")
        for _ in range(len(rotation)):
            key = rotation[self._rotation_index]
            self._rotation_index = (self._rotation_index + 1) % len(rotation)
            per_key = cfg.skill_cooldowns.get(key, 0.0)
            if now - self._last_skill_at.get(key, float("-inf")) >= per_key:
                self._last_skill_at[key] = now
                self._last_any_skill_at = now
                return Action("skill", key)
        return Action("wait")

    def _loot(self, now: float, obs: Observation) -> Action:
        cfg = self.config
        if obs.in_combat:
            self._last_combat_at = now
            self.state = State.COMBAT
            return Action("wait")
        if obs.loot_visible and now - self._last_loot_at >= cfg.loot_interval:
            self._last_loot_at = now
            return Action("loot", cfg.loot_key)
        if now - self._loot_entered_at >= cfg.loot_hold_seconds and not obs.loot_visible:
            self.state = State.MOVE
            self._move_until = now + cfg.move_step_seconds
            return Action("move", cfg.move_hold_key)
        return Action("wait")

    def _move(self, now: float) -> Action:
        if now < self._move_until:
            return Action("move", self.config.move_hold_key)
        self.state = State.COMBAT
        self._last_combat_at = now  # grace period before combat is assumed over again
        return Action("wait")
