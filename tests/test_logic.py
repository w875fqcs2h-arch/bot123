import unittest

from bot.config import BotConfig
from bot.logic import FarmEngine, Observation, State


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def make_engine(**overrides):
    options = dict(
        poll_interval=0.1,
        skill_rotation=["1", "2"],
        global_cooldown=1.0,
        potion_key="5",
        potion_health_threshold=0.35,
        potion_cooldown=5.0,
        loot_key="l",
        loot_interval=0.5,
        loot_hold_seconds=2.0,
        move_hold_key="w",
        move_step_seconds=1.0,
        combat_timeout=2.0,
    )
    options.update(overrides)
    config = BotConfig(**options)
    clock = FakeClock()
    return FarmEngine(config, clock=clock), clock


class SkillRotationTest(unittest.TestCase):
    def test_rotation_cycles_and_respects_global_cooldown(self):
        engine, clock = make_engine()
        combat = Observation(health=1.0, in_combat=True)

        first = engine.update(combat)
        self.assertEqual((first.kind, first.key), ("skill", "1"))
        self.assertEqual(engine.update(combat).kind, "wait")  # global cooldown active

        clock.advance(1.0)
        self.assertEqual(engine.update(combat).key, "2")
        clock.advance(1.0)
        self.assertEqual(engine.update(combat).key, "1")  # wraps around

    def test_per_key_cooldown_skips_key(self):
        engine, clock = make_engine(skill_cooldowns={"1": 10.0})
        combat = Observation(health=1.0, in_combat=True)

        self.assertEqual(engine.update(combat).key, "1")  # t=0
        clock.advance(1.0)
        self.assertEqual(engine.update(combat).key, "2")  # t=1
        clock.advance(1.0)
        self.assertEqual(engine.update(combat).key, "2")  # t=2: "1" still cooling down
        clock.advance(9.0)
        self.assertEqual(engine.update(combat).key, "1")  # t=11: "1" ready again

    def test_empty_rotation_waits(self):
        engine, _ = make_engine(skill_rotation=[])
        action = engine.update(Observation(health=1.0, in_combat=True))
        self.assertEqual(action.kind, "wait")


class PotionTest(unittest.TestCase):
    def test_potion_below_threshold(self):
        engine, _ = make_engine()
        action = engine.update(Observation(health=0.2, in_combat=True))
        self.assertEqual(action.kind, "potion")
        self.assertEqual(action.key, "5")

    def test_no_potion_above_threshold(self):
        engine, _ = make_engine()
        action = engine.update(Observation(health=0.9, in_combat=True))
        self.assertNotEqual(action.kind, "potion")

    def test_potion_cooldown(self):
        engine, clock = make_engine()
        low = Observation(health=0.2, in_combat=True)
        self.assertEqual(engine.update(low).kind, "potion")
        clock.advance(1.0)
        self.assertNotEqual(engine.update(low).kind, "potion")
        clock.advance(4.1)
        self.assertEqual(engine.update(low).kind, "potion")

    def test_no_health_reading_means_no_potion(self):
        engine, _ = make_engine()
        action = engine.update(Observation(health=None, in_combat=True))
        self.assertNotEqual(action.kind, "potion")


class DeathTest(unittest.TestCase):
    def test_death_requires_two_consecutive_zero_readings(self):
        engine, _ = make_engine()
        dead = Observation(health=0.0, in_combat=True)
        self.assertEqual(engine.update(dead).kind, "wait")  # first zero: confirm only
        self.assertEqual(engine.update(dead).kind, "stop")
        self.assertIs(engine.state, State.STOPPED)
        self.assertEqual(engine.update(Observation(health=1.0)).kind, "wait")

    def test_single_zero_reading_does_not_stop(self):
        engine, _ = make_engine()
        engine.update(Observation(health=0.0, in_combat=True))
        action = engine.update(Observation(health=0.5, in_combat=True))
        self.assertNotEqual(action.kind, "stop")
        self.assertIsNot(engine.state, State.STOPPED)


class StateMachineTest(unittest.TestCase):
    def test_combat_to_loot_to_move_to_combat(self):
        engine, clock = make_engine()
        engine.update(Observation(health=1.0, in_combat=True))

        # Combat flag stays away longer than combat_timeout -> loot state.
        clock.advance(2.1)
        engine.update(Observation(health=1.0, in_combat=False))
        self.assertIs(engine.state, State.LOOT)

        # Loot visible -> loot action.
        action = engine.update(Observation(health=1.0, in_combat=False, loot_visible=True))
        self.assertEqual(action.kind, "loot")
        self.assertEqual(action.key, "l")

        # No loot after the hold period -> move state.
        clock.advance(2.1)
        action = engine.update(Observation(health=1.0, in_combat=False, loot_visible=False))
        self.assertEqual(action.kind, "move")
        self.assertEqual(action.key, "w")
        self.assertIs(engine.state, State.MOVE)

        # Movement continues for move_step_seconds, then back to combat.
        clock.advance(0.5)
        self.assertEqual(engine.update(Observation(health=1.0)).kind, "move")
        clock.advance(0.6)
        engine.update(Observation(health=1.0))
        self.assertIs(engine.state, State.COMBAT)

    def test_loot_hold_period_prevents_premature_move(self):
        engine, clock = make_engine()
        engine.update(Observation(health=1.0, in_combat=True))
        clock.advance(2.1)
        engine.update(Observation(health=1.0, in_combat=False))  # enter LOOT

        clock.advance(1.0)  # within loot_hold_seconds, no loot visible yet
        action = engine.update(Observation(health=1.0, in_combat=False, loot_visible=False))
        self.assertEqual(action.kind, "wait")
        self.assertIs(engine.state, State.LOOT)

    def test_new_combat_interrupts_loot(self):
        engine, clock = make_engine()
        engine.update(Observation(health=1.0, in_combat=True))
        clock.advance(2.1)
        engine.update(Observation(health=1.0, in_combat=False))
        self.assertIs(engine.state, State.LOOT)

        engine.update(Observation(health=1.0, in_combat=True, loot_visible=True))
        self.assertIs(engine.state, State.COMBAT)


if __name__ == "__main__":
    unittest.main()
