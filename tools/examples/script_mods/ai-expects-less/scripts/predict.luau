-- battle.damage_predict is what the trainer AI believes a move will do (it asks many times a turn). Changing it changes the
-- AI's choices, never a real hit (that is battle.damage). e.game_damage is the game's own number.
local asked = 0
on("battle.damage_predict", function(e)
  asked = asked + 1
  if asked <= 5 then
    log("predict: species " .. e.attacker.species .. " -> " .. e.defender.species .. " move " .. e.move.id ..
        " game says " .. e.game_damage .. ", AI will see " .. math.floor(e.damage / 2))
  end
  return math.floor(e.damage / 2)
end)
