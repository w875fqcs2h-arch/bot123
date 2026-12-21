# bot123

Farm bot for the offline/private copy of Drakensang Online: level 23 mage,
farming the dungeon before Arachna. Built for a single-player offline copy
only — do not use this against the live multiplayer servers.

## How it works

The bot loops: read the screen -> decide -> act.

- **COMBAT**: cycles your mage skill rotation with configurable cooldowns,
  drinks a potion when health drops below a threshold, and stops on death
  (after two consecutive empty health readings, to avoid false stops).
- **LOOT**: after combat ends (no combat indicator for `combat_timeout`
  seconds), taps the loot key while loot sparkles are visible.
- **MOVE**: runs forward for `move_step_seconds`, then returns to COMBAT.

The decision logic (`bot/logic.py`) is pure Python with no I/O and is fully
unit-tested. Screen reading (`bot/vision.py`) and key output (`bot/inputs.py`)
use third-party packages and must be calibrated against your own client —
the default values will not match your game.

## Setup

```bash
pip install -r requirements.txt
cp config.example.json config.json
```

Then calibrate `config.json` and the templates to your client:

1. **Templates** — capture the combat indicator and loot sparkles:
   ```bash
   python tools/screen_tool.py capture screen.png   # pick regions from this
   python tools/screen_tool.py template <x> <y> <w> <h> in_combat
   python tools/screen_tool.py template <x> <y> <w> <h> loot
   ```
   Templates are stored in `templates/` and matched with OpenCV
   (`template_threshold`, default 0.85 — lower it if matches are flaky).
2. **Health bar** — set `health_bar.region` to the health bar rectangle
   `[x, y, w, h]` and `lower`/`upper` to the BGR color range of the filled
   bar. Use `python tools/screen_tool.py pixel <x> <y>` to sample colors.
   Leave `health_bar` empty to disable potion and death detection.
3. **Keys** — set `skill_rotation` to your mage hotbar (e.g. `["1", "2", "3", "4"]`),
   plus `potion_key`, `loot_key` and `move_hold_key` to match your setup.

## Run

```bash
python -m bot.robot --config config.json
```

Stop with Ctrl+C. The bot releases all held keys on exit.

## Test

The decision logic and config validation need no third-party packages:

```bash
python -m unittest discover -s tests -t . -v
```
