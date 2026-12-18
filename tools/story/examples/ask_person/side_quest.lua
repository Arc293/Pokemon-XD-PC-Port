-- Lua side of the side-quest example (tools/story/examples/side_quest.py). A story script calls these by name with
--   lua "quest_check" 0
-- A function gets up to three numbers (a, b, c) and may return a whole number (or true/false): that is the script's answer.
-- What a story function can see: flag(), party(), position() (floor, x, y, z, known), room(), in_zone("name"); what it can change: set_flag() of THIS mod's own flags.
-- The log line of quest_check shows where the hero arrives: use those numbers to place the people, chests and zones in objects/side_room.json.

-- How many Pokemon of the party have the type `wanted`? Also writes the result into the mod's flags, so it is saved with the game.
story_function("quest_check", function(wanted)
  -- only inside the mod's own room (position() and room() are the game's reads)
  local where = position()
  if where.floor ~= room("side_room") then
    return -1
  end
  local n = 0
  for _, p in ipairs(party()) do
    if p.types[1] == wanted or p.types[2] == wanted then
      n = n + 1
    end
  end
  set_flag("quest_result", n > 15 and 15 or n)
  set_flag("quest_done", 1)
  log("quest_check: " .. n .. " Pokemon of type " .. wanted .. ", hero at " .. where.x .. " " .. where.y .. " " .. where.z .. " (known " .. where.known .. ")")
  return n
end)

-- Called by the room's script once the chest's story flag (gift_taken, set by the game when the chest was taken) is seen set.
story_function("chest_report", function(a)
  log("chest_report: the chest flag is set (" .. flag("gift_taken") .. "), in the zone hall: " .. in_zone("hall"))
  return 1
end)

-- ── Story mods step 6: gifts, battles from Lua, and the field hooks ──────────────────────────────────────────────────────────────
-- (docs/modding/story-scripts.md "Battles, items and gifts", "Hooks for the field")

-- The guide's script calls this after the player won her battle: an Eevee, through the game's own gift path.
-- status is "party" (slot), "pc" (the party was full), "no_room" or "bad".
story_function("quest_gift", function()
  local g = give_pokemon(SPECIES.EEVEE, 8, MOVE.TACKLE, 0, 0, 0)
  log("quest_gift: " .. g.status .. " (slot " .. g.slot .. "), have_item(SIDE GEL) = " .. have_item(ITEM.SIDE_GEL))
  if g.status == "no_room" then notice("No room for the Eevee: party and PC are full.") end
  return g.slot
end)

-- The annex's script calls this: start the side rival's battle. The battle begins when this function returns (the script command that
-- called it runs it with the game's own fight code); the script then asks battle_won.
story_function("annex_battle", function()
  if position().floor ~= room("annex") then return -1 end
  log("annex_battle: starting the battle " .. battle_id("side_rival"))
  start_battle("side_rival")
  return 1
end)

-- Hooks. Each one is only wired in the game when the mod has a function for it.
on_room_ready(function(floor, mode)
  log("on_room_ready: floor " .. floor .. ", mode " .. mode .. (floor == room("side_room") and " (the side room)" or ""))
end)

on_battle_end(function(battle, result, lost)
  local r = battle_result()
  log("on_battle_end: battle " .. battle .. ", result " .. result .. ", lost " .. lost .. "; battle_result says won " .. r.won)
end)

local steps = 0
on_step(function()
  steps = steps + 1
  if steps % 25 == 0 then log("on_step: " .. steps .. " steps so far") end
end)

-- The SIDE GEL (an item this mod adds): using it from the bag does a little something of the mod's own.
on_item_use(function(item)
  if item == ITEM.SIDE_GEL then
    log("on_item_use: the SIDE GEL")
    notice("The SIDE GEL tingles. Nothing else happens.")
    return ITEM_USE.CONSUME
  end
end)

-- Round 2 of the native menus: the person's own question (a mod_page asked from a person's talk script: lua "ask_person" 0).
story_function("ask_person", function()
  mod_page{ title = "Guide", text = "Which snack do you like best?", choices = { "Sweet", "Salty", "Sour" }, on_choice = "ask_answer" }
end)
story_function("ask_answer", function(index)
  local names = { "sweet", "salty", "sour" }
  log("ask_person: the player chose " .. tostring(index))
  if names[index] then
    mod_page{ title = "Guide", text = "Ha, " .. names[index] .. "! I will remember that." }
  end
end)
