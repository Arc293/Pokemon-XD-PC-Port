-- Every time the game asks "what ability does this battler have?", Eevee answers Intimidate.
local asked = 0
on("battle.ability", function(e)
  asked += 1
  if asked <= 3 then
    log("battle.ability asked for species", e.species, "level", e.level, "game ability", e.game_ability)
  end
  if e.species == SPECIES.EEVEE then
    return ABILITY.INTIMIDATE
  end
end)
