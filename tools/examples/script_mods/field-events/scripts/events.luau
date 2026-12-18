-- Tells the log what happens in the field. Nothing here changes the game.
on_flag_changed(function(flag, old, new)
  log("flag_changed", flag, old, new)
end)

on_money_changed(function(old, new)
  log("money_changed", old, new)
end)

on_pokemon_caught(function(species, level, slot, shadow)
  log("pokemon_caught", species, level, slot, shadow)
end)

on_menu_open(function(menu)
  if menu == MENU.FIELD then
    log("menu_open field")
  end
end)
