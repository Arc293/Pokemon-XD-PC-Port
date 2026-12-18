-- Fails on purpose (a test): reads a field that does not exist, so the port switches this mod's scripts off.
on("battle.damage", function(e)
  return e.attacker.badge_count * 2
end)
