-- The AI only asks about an item when its row allows it (data/ai.json) and the trainer HAS items: give the opponent two for this one battle.
on_battle_start(function(battle)
  if battle ~= 55 then return end
  local ok = set_trainer_team(1, {
    { species = SPECIES.EEVEE, level = 15, moves = { MOVE.TACKLE, MOVE.QUICK_ATTACK } },
    { species = SPECIES.PIKACHU, level = 15, moves = { MOVE.THUNDERBOLT } },
  }, { ai_items = { ITEM.FULL_RESTORE, ITEM.SUPER_POTION } })
  log("set_trainer_team returned", tostring(ok))
end)

on("battle.ai_switch", function(e)
  log("battle.ai_switch asked for species", e.species, "level", e.level, "hp", e.hp, "of", e.max_hp)
end)
on("battle.ai_item", function(e)
  log("battle.ai_item asked for species", e.species, "level", e.level, "hp", e.hp, "of", e.max_hp)
end)
