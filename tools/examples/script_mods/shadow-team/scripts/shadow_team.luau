-- set_trainer_team members with `shadow = <row>`: the member fights as the Shadow Pokemon of that row of the game's Shadow list (its heart gauge, Shadow moves, catch
-- rate and save record), with the species, level and moves given here. EXPERIMENTAL (branch climb). Rows 70 and 71 are late-story Shadows the player has not met yet.
on_battle_start(function(battle)
  if battle ~= 225 then return end
  local ok = set_trainer_team(1, {
    { species = SPECIES.ZIGZAGOON, level = 12, moves = { MOVE.TACKLE, MOVE.GROWL }, shadow = 70 },
    { species = SPECIES.RATTATA, level = 12, moves = { MOVE.TACKLE, MOVE.TAIL_WHIP }, shadow = 71 },
  })
  log("set_trainer_team returned", tostring(ok))
end)

on_pokemon_caught(function(species, level, slot, shadow)
  log("caught species", species, "level", level, "slot", slot, "shadow", shadow)
end)

on_battle_end(function(battle, result, lost)
  log("battle ended", battle, "result", result)
end)
