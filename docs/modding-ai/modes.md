# Add your own mode

Exact facts for a mod's own mode (XD only). Plain-words twin with a full example: [your-own-mode.md](../modding/your-own-mode.md). More calls:
[story.md](story.md) ("More script power") and [story-calls.md](story-calls.md). Back to the [front page](README.md).

## Files of a minimal mode mod

- `mod.json`: `"game": "GXXE01"`, `"applies": "new_playthrough"`, `"scripts": true`, `"modes": [{"id", "label", "info", "room", "entrance", "story"}]` (`entrance` and `story` default 0). A mod with `modes` is mode-only (not loaded into a story New Game or CONTINUE) unless `"also_in_story": true`.
- `data/story_rooms.json`: `{"add": {"floors": {"<room>": {"copy": "<disc room archive>"}}}}` (story-scripts.md "New rooms"; names from `xd_data_mods <disc> --names floor`).
- `scripts/main.luau`: the row, the way out, the story functions.

## Calls (source: games/xd/src/script_ext.cpp `ApiAddMode`, `ApiAddMenuEntry`, `ApiMode`, `ApiLeaveMode`; games/xd/src/mod_mode.cpp)

| Call | Facts |
|---|---|
| `add_mode{id, label, room [, info, entrance, story]}` | At script load. Nonempty `id` (up to 40), `label` (20) and own `room` (60). Optional `info` (60), `entrance` and `story` (integers, default 0). Returns true on registration. Reusing the same mod and mode ID replaces the row. |
| `add_menu_entry{where = "vs_mode", id, label, room [, info, entrance, story]}` | Legacy spelling for the same handler and limits. |
| `add_menu_entry{id, label, run}` (`where = "field"` is the default) | a field menu entry (MODS list of the SETTINGS page): `label` up to 30, `run` = a `story_function` name; at most 8 in all; the same id replaces |
| `add_menu_entry{where = "mode_save", id, label, run, title, info}` | only while this mod's mode runs, else false; `title` 1-18, `info` up to 60; at most 6 rows; the first row always runs the original save; the other rows call the current floor's `mode_field_menu` with the one-based row number |
| `mode()` | `"<mod>/<id>"` while the game runs in a mode, else nil |
| `leave_mode()` | true: the game starts again at the title menu on the player's own save. false when not in a mode or in a battle. From a story function |
| `mode_rules()`, `mode_picture(n)`, `mode_cover(rgb)`, `trainer_profile()`, `mode_trainer_look(id)`, `mode_rename_trainer(name)` | see [story.md](story.md) |

Any `where` other than `field`, `vs_mode` and `mode_save` is refused with a log line (the PC and PDA screens are the game's own).

## How a mode runs

`XD_MOD_MODE=<mod>/<id>` is set in the environment of the restarted game. The card folder is `<data folder>\mod_modes\<mod id>\`
(`<XD_CARD_DIR>\mod_modes\<mod id>\` in tests). The first start goes to NEW GAME, later ones to CONTINUE. The hero arrives in `room` at `entrance`;
a non-zero `story` sets that dev-menu story point a second later. On any other floor the hero is brought back to the entrance. The story save, PC
boxes and playthrough files are not opened; settings.ini and mods.ini are never written. The mod's `store_*` records and saved numbers live with
the mode's save. Launcher: Save page, "Saves of mods' own modes", Start a new save (moves the folder into `save_backups\mode_saves\`).

## Title behavior

With zero entries the title retains VS MODE and its online row. Otherwise OTHER MODES opens a scrolling list.
VS MODE and ONLINE precede the mod entries in profile order. Four rows are visible at a time. There is no fixed two-entry limit.
VS MODE now contains only Quick Battle, Group Battle and Cancel. The save folder is per mod, shared by its mode IDs.
