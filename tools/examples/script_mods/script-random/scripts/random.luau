-- random_int(n) is 1..n; random_int(lo, hi) is lo..hi. It never advances the game's own random numbers, and the same game moment gives the same answers in
-- every replay. Here: pick 6 different numbers out of 1..10 (a shuffle written in Luau) at the start of every battle and log them.
on_battle_start(function(battle)
  local pool = {}
  for i = 1, 10 do pool[i] = i end
  local picked = {}
  for k = 1, 6 do
    local j = random_int(#pool)
    picked[#picked + 1] = pool[j]
    table.remove(pool, j)
  end
  log("battle", battle, "six picks:", table.concat(picked, " "))
end)
