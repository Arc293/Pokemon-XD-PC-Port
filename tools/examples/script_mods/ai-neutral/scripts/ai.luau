-- Neutral: log the question and let the game decide (return nothing).
on("battle.ai_switch", function(e)
  log("battle.ai_switch asked for species", e.species, "level", e.level, "-> the game decides")
end)
on("battle.ai_item", function(e)
  log("battle.ai_item asked for species", e.species, "level", e.level, "hp", e.hp, "of", e.max_hp, "-> the game decides")
end)
