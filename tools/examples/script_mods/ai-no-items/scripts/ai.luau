-- A veto: AI.VETO stops the AI from picking that choice for that Pokemon this turn.
on("battle.ai_item", function(e)
  log("battle.ai_item asked for species", e.species, "level", e.level, "hp", e.hp, "of", e.max_hp, "-> veto")
  return AI.VETO
end)
on("battle.ai_switch", function(e)
  log("battle.ai_switch asked for species", e.species, "level", e.level, "-> veto")
  return AI.VETO
end)
