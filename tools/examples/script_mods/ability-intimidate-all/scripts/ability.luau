-- Every battler answers "Intimidate" when the game asks its ability: at the start of a battle each side's Attack drops one stage.
on("battle.ability", function(e)
  return ABILITY.INTIMIDATE
end)
