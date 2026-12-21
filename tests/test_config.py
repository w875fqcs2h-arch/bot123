import json
import os
import tempfile
import unittest

from bot.config import BotConfig


class ConfigTest(unittest.TestCase):
    def _write(self, data):
        fd, path = tempfile.mkstemp(suffix=".json")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        self.addCleanup(os.remove, path)
        return path

    def test_defaults_validate(self):
        BotConfig().validate()

    def test_round_trip(self):
        path = self._write({"skill_rotation": ["q", "w", "e"], "potion_key": "r"})
        config = BotConfig.from_file(path)
        self.assertEqual(config.skill_rotation, ["q", "w", "e"])
        self.assertEqual(config.potion_key, "r")
        self.assertEqual(config.loot_key, "l")  # untouched default

    def test_unknown_key_rejected(self):
        path = self._write({"not_a_real_setting": 1})
        with self.assertRaises(ValueError):
            BotConfig.from_file(path)

    def test_invalid_threshold_rejected(self):
        path = self._write({"potion_health_threshold": 1.5})
        with self.assertRaises(ValueError):
            BotConfig.from_file(path)

    def test_invalid_health_bar_rejected(self):
        path = self._write({"health_bar": {"region": [1, 2, 3]}})
        with self.assertRaises(ValueError):
            BotConfig.from_file(path)

    def test_valid_health_bar_accepted(self):
        path = self._write(
            {"health_bar": {"region": [10, 20, 100, 10], "lower": [0, 0, 150], "upper": [80, 80, 255]}}
        )
        config = BotConfig.from_file(path)
        self.assertEqual(config.health_bar["region"], [10, 20, 100, 10])


if __name__ == "__main__":
    unittest.main()
