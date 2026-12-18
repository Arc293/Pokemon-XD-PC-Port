-- Example of the "script power" functions (docs/modding/story-scripts.md: Saved numbers, Pages and shops, Saving from a script, Numbers in messages).
-- Every function is a story function: a story script calls it with  lua "power_values"  or the dev menu's  lua power_values  action runs it.

define_currency{ id = "bp", name = "Battle Points", max = 9999 }   -- a currency: declared every time the game starts, its amount is saved with the save

-- Saved numbers: count one more win, earn 7 Battle Points, say what the save holds.
story_function("power_values", function()
  local streak = value_add("streak", 1)
  currency_add("bp", 7)
  log("values: streak", streak, "bp", currency_get("bp"), "saved by version", saved_version() or "nobody yet")
  return streak
end)

-- A page with three choices; the answer comes to the story function named in on_choice.
story_function("power_page", function()
  mod_page{ title = "Test page", text = "Streak {value:streak}, {currency_name:bp} {currency:bp}", choices = { "One", "Two", "Three" }, on_choice = "power_picked" }
  return 1
end)
story_function("power_picked", function(index)
  log("page answered:", index)
  value_set("picked", index)
end)

-- Choose 2 of 4.
story_function("power_pick", function()
  mod_pick{ title = "Choose two", choices = { "Eevee", "Pikachu", "Teddiursa", "Pichu" }, pick = 2, on_choice = "power_picks" }
  return 1
end)
story_function("power_picks", function(picks)
  log("pick answered:", #picks, "chosen:", table.concat(picks, " "))
end)

-- A shop: Potions for Battle Points; a second purchase when the points run out says so.
story_function("power_shop", function()
  mod_shop{ currency = "bp", title = "Prize counter", items = { { item = ITEM.POTION, price = 5 }, { item = ITEM.SUPER_POTION, price = 20 } }, on_choice = "power_shopped" }
  return 1
end)
story_function("power_shopped", function(bought, last)
  log("shop answered: bought", bought, "last item", last, "bp left", currency_get("bp"))
end)

-- Saving from a script.
story_function("power_save", function()
  local r = save_game()
  log("save:", r.status)
  return r.status == "saved" and 1 or 0
end)

-- Numbers and names inside messages: fills the game's own message slots ({2F} {30} numbers, {4D} text, {4E} a species' name).
story_function("power_message", function()
  message_number(1, value_get("streak"))
  message_number(2, currency_get("bp"))
  message_text(1, "Ash")
  message_species(SPECIES.EEVEE)
  log("message slots filled; filled text:", fill("Streak {value:streak}, {currency_name:bp} {currency:bp}"))
end)

-- Rules and table changes for ONE battle: no bag, and Tackle at power 90 for as long as that battle lasts.
story_function("power_arm", function()
  log("rules armed:", battle_rules{ bag = false })
  log("tables armed:", battle_tables{ moves = { { move = MOVE.TACKLE, power = 90 } } })
  log("refused (stats are kept in the save):", battle_tables{ species = { { species = SPECIES.EEVEE, hp = 200 } } })
end)
on_battle_start(function(battle) log("battle", battle, "starts: Tackle power", move_info(MOVE.TACKLE).power) end)
on("battle.turn_start", function(e) if e.turn == 1 then log("in turn 1: Tackle power", move_info(MOVE.TACKLE).power) end end)
on_battle_end(function(battle) log("battle", battle, "ended: Tackle power", move_info(MOVE.TACKLE).power) end)

-- An entry in the field menu (the SETTINGS button opens a small menu with it).
add_menu_entry{ id = "power", label = "SCRIPT POWER", run = "power_menu" }
story_function("power_menu", function()
  mod_page{ title = "Script power", text = "Streak {value:streak}", choices = { "Earn 7 points", "Close" }, on_choice = "power_menu_picked" }
end)
story_function("power_menu_picked", function(index)
  log("menu page answered:", index)
  if index == 1 then
    currency_add("bp", 7)
    notice(fill("{currency:bp} points"))
  end
end)

-- The replay hook (M12): the replays feature tells which battle's replay was kept.
on_replay_kept(function(label, battle, won) log("replay kept:", label, battle, won) end)
