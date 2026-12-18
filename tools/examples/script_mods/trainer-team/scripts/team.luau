-- set_trainer_team(slot, members [, options]): slot 1 = the first opponent of the battle. The team is armed before the game builds the trainers
-- (the field hook on_battle_start runs first) and lasts for this one battle; the game's own data is put back afterwards.
on_battle_start(function(battle)
  if battle ~= 225 then return end
  local ok = set_trainer_team(1, {
    { species = SPECIES.EEVEE, level = 10, item = ITEM.LEFTOVERS, moves = { MOVE.TACKLE, MOVE.QUICK_ATTACK },
      nature = NATURE.ADAMANT, ability = 1, ivs = 31, evs = { 252, 0, 0, 0, 0, 252 } },
    { species = SPECIES.PIKACHU, level = 11, item = ITEM.ORAN_BERRY, moves = { MOVE.THUNDERBOLT, MOVE.PROTECT } },
    { species = SPECIES.TEDDIURSA, level = 12, moves = { MOVE.SURF } },
  })
  log("set_trainer_team returned", tostring(ok))
end)

on_battle_end(function(battle, result, lost)
  log("battle ended", battle, "result", result)
end)
