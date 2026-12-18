-- Notification hooks: a script is told, it cannot change the game here (what it returns is ignored).
-- Each line goes to the game's log as "[script battle-log] ...".

on("battle.turn_start", function(e)
  log("turn_start " .. e.turn)
end)

on("battle.move_used", function(e)
  log("move_used turn " .. e.turn .. ": species " .. e.attacker.species .. " (hp " .. e.attacker.hp .. "/" .. e.attacker.max_hp ..
      ") uses move " .. e.move.id)
end)

on("battle.turn_end", function(e)
  log("turn_end " .. e.turn)
end)

on("battle.end", function(e)
  log("battle_end result " .. e.result .. " won " .. e.won .. " after turn " .. e.turn)
end)
