-- Never ends (a test): the port stops it after 200,000 steps (function calls and loop turns) and switches this mod's scripts off.
on("battle.damage", function(e)
  while true do end
end)
