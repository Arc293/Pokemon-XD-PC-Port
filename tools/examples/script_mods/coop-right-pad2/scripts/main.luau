-- battle.controller is asked when a Pokemon of YOUR side starts choosing its command. Return CONTROLLER.TWO to let the second controller answer
-- for it, CONTROLLER.ONE (or nothing) for the first. Only the controller changes: nothing else about the battle.
on("battle.controller", function(e)
  log("battle.controller: slot", e.slot, "species", e.species, "double", e.double)
  if e.double and e.slot == 1 then
    return CONTROLLER.TWO
  end
  return CONTROLLER.ONE
end)
