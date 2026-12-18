--!strict
-- Every damaging move does half of what the game worked out (rounded down; the port keeps it at 1 or more).
-- The game calls this for each hit: e.attacker / e.defender (species, level, hp, max_hp), e.move (id, power,
-- type), e.game_damage (the game's own number) and e.damage (the number so far). Return the new damage.
-- This file is Luau: the ": {...}" and ": number" parts are type notes (the game ignores them; editors that know Luau use them).
type Hit = {damage: number, game_damage: number}

on("battle.damage", function(e: Hit): number
  return math.floor(e.damage / 2)
end)
