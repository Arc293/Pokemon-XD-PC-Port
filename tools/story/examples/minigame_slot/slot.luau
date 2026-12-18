-- ONE-REEL SLOT: the example of the shared minigame screen (docs/modding/minigames.md).
-- The guide's talk script calls   lua "play_slot" 0   ; this function asks for the screen with minigame{}; the game then runs slot_frame(input)
-- once per game frame (drawing and reading the buttons) until it calls mg_end(result). Coins are this mod's own saved numbers (value_*), the
-- screen itself changes no save data. After the screen, slot_done(result) runs: it tells the player what happened (a page in the guide's window).

local SYMBOLS = { "cherry", "bar", "seven" }          -- the pictures are cells 0, 1, 2 of minigame/symbols.png (3 x 64 pixels wide)
local PAYOUT = { 2, 5, 10 }                           -- coins paid back for each symbol
local COST = 1

-- the screen's own variables (kept between frames: globals of this mod's script)
local state = "idle"      -- idle (waiting for A), spin (reel turning), stopped (showing the result)
local spinTicks = 0
local shown = 1           -- the symbol in the window
local landed = 1
local coins = 0
local startCoins = 0
local spins = 0
local message = "Press A to spin"
local stopAfter = 0

local function coinsNow()
  return value_get("slot_coins")
end

story_function("play_slot", function()
  if value_get("slot_init") == 0 then               -- the first visit: a purse of 10 coins
    value_set("slot_init", 1)
    value_set("slot_coins", 10)
  end
  state, spinTicks, spins, shown, landed = "idle", 0, 0, 1, 1
  startCoins = coinsNow()
  message = "Press A to spin"
  local asked = minigame{ on_frame = "slot_frame", on_done = "slot_done", background = 0x101830 }
  log("play_slot: the screen was asked for: " .. tostring(asked))
  return 0
end)

local sizesLogged = false
local function draw(input)
  if not sizesLogged then                           -- once: which of the two extra pictures exist (a "made" variant of this example writes them at install)
    sizesLogged = true
    for _, name in ipairs({ "frame.png", "face.png" }) do
      local size = mg_image_size(name)
      log("slot: " .. name .. " " .. (size and (size.w .. "x" .. size.h) or "none"))
    end
  end
  mg_image("bg.png", 0, 0, 640, 480)
  mg_image("frame.png", 200, 80, 240, 300)
  mg_image("symbols.png", 272, 150, 96, 96, (shown - 1) * 64, 0, 64, 64)
  mg_image("face.png", 214, 96, 84, 84)                    -- only there when a make script wrote made/minigame/face.png
  mg_text_center(0, 28, 640, "ONE-REEL SLOT", 0xFFD868, 140, 1)
  mg_text_center(0, 270, 640, message, 0xF0F0F0, 100)
  mg_window(30, 390, 580, 70)
  mg_text(52, 402, "COINS " .. coins, 0xFFD868, 100)
  mg_text(52, 430, "A: SPIN (" .. COST .. " coin)    B: LEAVE", 0xC0C0C8, 80)
  mg_text(372, 402, "Cherry x2  Bar x5  Seven x10", 0xC0C0C8, 62)
  mg_text(372, 430, "Spins " .. spins, 0xC0C0C8, 62)
end

story_function("slot_frame", function(input)
  coins = coinsNow()
  if state == "idle" or state == "stopped" then
    if input.pressed.B then
      mg_menu_sound(3)
      mg_end(coins - startCoins)                    -- the result: how many coins the player gained (or lost) in this visit
    elseif input.pressed.A then
      if coins >= COST then
        value_set("slot_coins", coins - COST)
        coins = coins - COST
        spins = spins + 1
        landed = random_int(1, 3)
        stopAfter = 45 + 10 * random_int(0, 3)
        state, spinTicks, message = "spin", 0, "..."
        mg_menu_sound(2)
      else
        message = "No coins left. Press B"
        mg_menu_sound(3)
      end
    end
  elseif state == "spin" then
    spinTicks = spinTicks + 1
    if spinTicks % 3 == 0 then
      shown = shown % 3 + 1
      mg_menu_sound(1)
    end
    if spinTicks >= stopAfter then
      shown = landed
      state = "stopped"
      local pay = PAYOUT[landed]
     
      value_add("slot_coins", pay)
      coins = coinsNow()
      message = SYMBOLS[landed]:upper() .. "!  +" .. pay .. " coins"
      mg_cue("win.wav")
    end
  end
  draw(input)
  if input.tick == 0 then log("slot_frame: the first frame, coins " .. coins) end
end)

-- After the screen: a page in the guide's own window (the mod's story function; result = the number given to mg_end).
story_function("slot_done", function(result)
  local sign = result >= 0 and "+" or ""
  log("slot_done: result " .. result .. ", coins now " .. coinsNow())
  mod_page{ title = "Slot", text = "You leave the machine with " .. coinsNow() .. " coins (" .. sign .. result .. " this visit)." }
end)

-- (for the checks: what the mod has saved)
story_function("slot_report", function()
  log("slot_report: coins " .. coinsNow() .. ", init " .. value_get("slot_init"))
  return coinsNow()
end)
