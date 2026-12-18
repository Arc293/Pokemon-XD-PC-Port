-- lend_team(members): the player's side of the NEXT battle is made of these Pokemon and no bag. The real party is never touched, so there is nothing to give back.
on_battle_start(function(battle)
  if battle ~= 225 then return end
  local ok = lend_team({
    { species = SPECIES.EEVEE, level = 50, item = ITEM.LEFTOVERS, moves = { MOVE.TACKLE, MOVE.QUICK_ATTACK, MOVE.PROTECT }, ivs = 31 },
    { species = SPECIES.PIKACHU, level = 50, moves = { MOVE.THUNDERBOLT, MOVE.QUICK_ATTACK }, ivs = 31 },
  })
  log("lend_team returned", tostring(ok))
  for i, p in ipairs(party()) do
    log("the real party, slot", p.slot, "species", p.species, "level", p.level)
  end
end)

on_battle_end(function(battle, result, lost)
  log("battle ended", battle, "result", result)
  for i, p in ipairs(party()) do
    log("the real party after, slot", p.slot, "species", p.species, "level", p.level)
  end
end)
