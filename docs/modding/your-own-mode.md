# Add your own mode

> Experimental: the mode calls can still change.

**What this page covers:** how a mod adds a **mode** of its own: a row on the title menu's OTHER MODES list that starts the game in a room of your
mod, on a save of its own. The player's story save is never touched. Near the end there is one complete small mod you can copy.

The mode names on this page ("Practice Yard") are made up.

## What the player sees

1. Enable your mod and choose **OTHER MODES**. Your entry follows VS MODE and ONLINE. With no modes enabled the original VS MODE button stays in place.
2. The first time, the game goes straight to NEW GAME for this mode. The player types a name and arrives in your room. Later starts
   go straight to CONTINUE of the mode's own save.
3. While the mode runs, the player's story save and PC boxes are not opened. Changes on the SETTINGS page last only for that run.
4. A menu entry of your own (for example LEAVE) takes the player back to the title screen, on the normal save.

## Step by step

1. **Make the folder** (for example `practice-yard`) with a `mod.json`, a `data` folder and a `scripts` folder. The small example is below.
2. **Add a room.** A new room is a copy of a room the game has ([story-scripts.md](story-scripts.md) "New rooms", [rooms.md](rooms.md)). In
   `data/story_rooms.json` give it a name of your own and say which room to copy.
3. **Add the row.** In a script, call `add_mode{ ... }` at the top of the script, so the row exists when the
   title menu opens. It needs an `id`, a `label` (at most 20 letters) and the `room` (your room's name). It may have an `info` line, an
   `entrance` (default 0) and a `story` number (default 0: no story point).
4. **Write the same row in `mod.json`** under `"modes"`. Without it the row only shows on saves that were started with your mod on.
   With it the game shows the row whenever the mod is switched on, and loads the mod only when the mode starts.
5. **Add a way out.** Only while the mode runs (`mode()` is not nil), add a menu entry that calls `leave_mode()`.
6. **Test it** (below).

## A complete small example

```
practice-yard/
  mod.json
  data/story_rooms.json
  scripts/main.luau
```

`mod.json`:

```json
{
  "id": "practice-yard",
  "name": "Practice Yard",
  "version": "1.0",
  "author": "Your name",
  "description": "A small mode with a room of its own and its own save.",
  "game": "GXXE01",
  "applies": "new_playthrough",
  "scripts": true,
  "modes": [
    { "id": "yard", "label": "PRACTICE YARD", "info": "A quiet room with its own save.", "room": "practice_yard" }
  ]
}
```

`data/story_rooms.json` (the new room is a copy of the garage's basement; the game gives it a floor number when mods load):

```json
{ "add": { "floors": { "practice_yard": { "copy": "D1_garage_B1" } } } }
```

`scripts/main.luau`:

```lua
-- The row on the title menu's OTHER MODES list (at the top: it runs when the script loads).
add_mode{ id = "yard", label = "PRACTICE YARD",
                info = "A quiet room with its own save.", room = "practice_yard" }

-- The way out, only while the mode runs.
if mode() ~= nil then
  add_menu_entry{ id = "leave", label = "LEAVE THE YARD", run = "leave_yard" }
end

story_function("leave_yard", function()
  leave_mode()      -- the game starts again at the title menu, on the player's own save
  return 0
end)
```

What happens: the title's OTHER MODES list shows PRACTICE YARD. Choosing it starts the game again on a memory card of the mode's own, goes
to NEW GAME, and puts the hero in the room `practice_yard`. The field menu's SETTINGS page has a MODS button, and LEAVE THE YARD is in
its list. Choosing it ends the mode.

## The mode's own save

The save lives in the data folder under `mod_modes\<mod id>\`. The player can start over from the launcher's Save page ("Saves of mods'
own modes", **Start a new save...**): the old save is moved into the save backups, never deleted. Your mod's own storage (`store_put`, saved
numbers) belongs to the mode's save.

## Story point and rooms

`story = 25` (for example) sets a story point a second after the hero arrives, as the developer menu does. 0 means none. If the hero is on
any other floor while the mode runs (through an exit of the copied room), he is brought back to your room's entrance. A mode can have more
than one room: every room the mod adds counts as inside the mode.

## Testing

1. Put the folder in the mods folder ([using-mods.md](using-mods.md)), switch it on on the launcher's Mods page and allow its scripts
   ("Runs scripts (Luau)").
2. Check it: `xd_mod_check <mod folder>` ([sharing.md](sharing.md)).
3. Start the game, open OTHER MODES, choose the row, make a name, walk about, open the field menu and leave.
4. The game's log says `OTHER MODES row "PRACTICE YARD" (yard) -> the mode's own save, room practice_yard` when the row was added and
   `[mode] this run is the mode ...` when the mode runs.

## Limits today

- Four choices fit at once. Move up or down to scroll through more. Mods appear in mod list order.
- A label is at most 20 letters; `info` at most 60.
- The mode starts on a fresh New Game of its own. There is no story opening: the hero arrives in your room.
- A mod that has `modes` in `mod.json` is for its mode only: it is not loaded into a story New Game or Continue. If it also adds things the
  story should have, add `"also_in_story": true`.
- At most 8 field menu entries in all mods, and at most 6 extra rows in the SAVE place of a mode (`where = "mode_save"`, see
  [story-scripts.md](story-scripts.md)).
- Modes are for Pokémon XD, not for XG.
- Older scripts using `add_menu_entry{where = "vs_mode", ...}` still work.

## Common mistakes

- The row only in the script, not in `mod.json`: it shows only on saves that were started with the mod on.
- The `room` is not the name the mod adds in `story_rooms.json`: the mode has nowhere to start.
- `leave_mode()` called in a battle: it answers false. Call it from a story function outside a battle.
- Give each mode a different ID. Repeating an ID replaces its entry. Modes in the same mod share a save card.

## See also

- [story-scripts.md](story-scripts.md) "Add your own mode": every call and field
- [rooms.md](rooms.md): rooms with walls and furniture of your own
- [save-extension.md](save-extension.md): the mod's own storage
