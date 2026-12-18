-- Reading the game's tables (read only). The numbers are the game's live ones: a data mod's changes and the rows mods add show up.
local done = false
on_room_ready(function(floor, mode)
  if done then return end
  done = true
  local s = species_info(SPECIES.EEVEE)
  log("species_info EEVEE: hp", s.hp, "attack", s.attack, "defense", s.defense, "sp_attack", s.sp_attack, "sp_defense", s.sp_defense, "speed", s.speed)
  log("species_info EEVEE: types", s.types[1], s.types[2], "abilities", s.abilities[1], s.abilities[2], "(TYPE.NORMAL is", TYPE.NORMAL .. ")")
  local m = move_info(MOVE.TACKLE)
  log("move_info TACKLE: power", m.power, "type", m.type, "pp", m.pp, "priority", m.priority, "accuracy", m.accuracy)
  log("no such species gives", tostring(species_info(99999)), "and no such move", tostring(move_info(99999)))
end)
