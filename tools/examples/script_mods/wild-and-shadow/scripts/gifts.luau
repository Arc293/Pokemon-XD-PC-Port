-- story_function("name", function(a, b, c) ... end): a story script calls these with  lua "name" a b c
-- A wild battle at spot a (1 Rock, 2 Oasis, 3 Cave) with species b at level c. It starts when the function returns.
story_function("wild", function(spot, species, level)
  local ok = wild_battle(spot, species, level)
  log("wild_battle queued:", ok)
  return ok and 1 or 0
end)

-- A Shadow Pokemon gift: a = the Shadow's row (shadow_species(a) says which Pokemon it is), b = level (0 = its own).
story_function("shadow", function(row, level)
  log("shadow row", row, "is species", shadow_species(row))
  local r = give_shadow_pokemon(row, level)
  log("give_shadow_pokemon:", r.status, r.slot)
  return r.slot
end)
