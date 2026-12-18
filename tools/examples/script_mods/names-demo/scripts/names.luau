-- Names instead of numbers (docs/modding/lua-names.md). Nothing here changes the game: it only writes to the log.
log("names: GRASS", TYPE.GRASS, "EEVEE", SPECIES.EEVEE, "TACKLE", MOVE.TACKLE, "STORY_PROGRESS", FLAG.STORY_PROGRESS)
log("names: number 133 is", name_of("species", 133), "and find('type', 'fire') is", find("type", "fire"))
log("names: story step BEAT_CHOBIN is", STORY.BEAT_CHOBIN, "; flag SEEN_EEVEE is number", FLAG.SEEN_EEVEE)
log("names: nothing called Zorblat?", find("species", "Zorblat"))

-- The tables are read-only: this pcall-free check would be an error, so it is only written as a comment:
--   TYPE.GRASS = 5          -- "TYPE is read-only", the mod's scripts are switched off

local seen = false
on("battle.turn_start", function(e)
  if seen then return end
  seen = true
  log("names: first turn; Water moves are type", TYPE.WATER, "and the story is at step", flag(FLAG.STORY_PROGRESS))
end)

on("battle.move_used", function(e)
  if e.move.id == MOVE.TACKLE then
    log("names: a Tackle was used by", name_of("species", e.attacker.species) or e.attacker.species)
  end
end)
