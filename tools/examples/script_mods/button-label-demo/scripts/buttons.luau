-- Button names for prompts (needs 0.9.13). button_label("A") says what the player's own device calls the GameCube button A: the same answer
-- the game's own menus use (the Button pictures setting, "auto" = the controller or keyboard used last, and the player's own controls).
-- It is for SHOWING words and pictures only: never let a prize, a battle or a flag depend on it.

local function describe(name)
  local b = button_label(name)
  return name .. "=" .. b.device .. "/" .. b.label .. "/" .. tostring(b.key) .. "/" .. tostring(b.bound)
end

local function report(why)
  log(why, describe("A"), describe("B"), describe("START"))
end

local done = false
on_room_ready(function(floor, mode)
  if done then return end
  done = true
  report("room:")
  log("no such button gives", tostring(button_label("Q")))
end)

-- Told when the device in use, the Button pictures setting or the player's controls changed (not for the starting value).
on_input_changed(function(device, previous)
  log("input changed:", previous, "->", device)
  report("after the change:")
end)

-- A test screen with every button's picture and its words, redrawn each frame so it follows the player's device live.
story_function("buttons_frame", function(input)
  mg_rect(0, 0, 640, 480, 0x203040)
  mg_text_center(0, 40, 640, "BUTTON PICTURES", 0xFFFFFF, 120, 1)
  local names = {"A", "B", "X", "Y", "Z", "L", "R", "START"}
  for i, name in ipairs(names) do
    local x = 90 + ((i - 1) % 4) * 150
    local y = 170 + math.floor((i - 1) / 4) * 130
    mg_button(name, x, y, 220)
    mg_text_center(x - 60, y + 40, 120, button_label(name).label, 0xF0F0F0, 90)
  end
  if input.tick >= 400 then mg_end(7) end
end)

story_function("buttons_done", function(result)
  log("test screen done:", result)
  return 0
end)

story_function("show_buttons", function()
  minigame{ on_frame = "buttons_frame", on_done = "buttons_done", background = 0x203040 }
  return 0
end)
