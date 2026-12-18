-- A Safari Zone battle (docs/modding/story-scripts.md "Safari battles"): spot a (1 Rock, 2 Oasis, 3 Cave), species b, level c, with d SAFARI BALLS.
-- BALL / BAIT / ROCK / RUN, the player's Pokemon not shown, the classic catch and flee rules. It starts when the function returns.
story_function("safari", function(spot, species, level, balls)
  local ok = safari_battle{ battle = spot, species = species, level = level, balls = balls or 30 }
  log("safari_battle queued:", ok)
  return ok and 1 or 0
end)

-- The same with only 2 SAFARI BALLS (to see the end of a visit's balls quickly).
story_function("safari_few", function(spot, species, level)
  return safari_battle{ battle = spot, species = species, level = level, balls = 2 } and 1 or 0
end)

-- After the battle: how it ended and how many balls are left.
on_battle_end(function(battle, result, lost)
  local r = safari_result()
  log("safari result:", r.ended, "balls", r.balls, "caught", r.caught, "turns", r.turns)
end)
