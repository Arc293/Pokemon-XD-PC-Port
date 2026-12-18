-- The Battle Tower's make script: builds the three Tower rooms' scripts and words from the player's own XD disc (the mod holds no game data).
-- It runs in the port's safe script sandbox (docs/modding/building-from-the-disc.md): it can read the disc and this mod's own files and write only
-- into this mod's made/ folder. Each room starts from the disc's own script of a house in Agate (M3_houseA_1F); make/<room>.plan adds the Tower's
-- people, talk functions, stairs' watch and words (no game data in a plan); the words go into a copy of the house's message bank.
need_make_api(1)

local HOUSE = "M3_houseA_1F"
local ROOMS = {"tower_lobby", "tower_wait", "tower_floor"}
local PLAIN_DOL_SHA1 = "ff9e752ead9914af0b363ae6c831a34ccce189d2" -- the plain Pokemon XD (GXXE01, USA) main.dol
local TEXT_BASE = 900000 -- the first message number of a story mod's own lines

if disc.id() ~= "GXXE01" then
  fail_disc("This disc image is " .. disc.id() .. ", but the Battle Tower is made from Pokemon XD (GXXE01, USA).")
end
if disc.dol_sha1() ~= PLAIN_DOL_SHA1 then
  fail_disc("This is a changed copy of Pokemon XD (main.dol SHA-1 " .. disc.dol_sha1() .. "). The Battle Tower is made from the plain game: choose the unchanged disc on the Disc page.")
end
log("making the Battle Tower from disc " .. disc.id())

local raw = disc.read(HOUSE .. ".fsys")
if raw == nil then fail_disc(HOUSE .. ".fsys is not on the disc.") end
local archive = fsys.open(raw)
-- the archive's first script (type 7) and first message bank (type 5)
local scriptEntry, textEntry = nil, nil
for k = 0, fsys.count(archive) - 1 do
  local entry = fsys.entry(archive, k)
  if entry.type == 7 and scriptEntry == nil then scriptEntry = k end
  if entry.type == 5 and textEntry == nil then textEntry = k end
end
if scriptEntry == nil or textEntry == nil then
  fail_disc(HOUSE .. ".fsys has no script or no message bank: is this the right disc?")
end
local script = fsys.extract(archive, scriptEntry)
local bank = fsys.extract(archive, textEntry)

for i, room in ipairs(ROOMS) do
  local plan = mod.read("make/" .. room .. ".plan")
  if plan == nil then fail("The mod's plan make/" .. room .. ".plan is missing: is the mod complete?") end
  out.write("rooms/" .. room .. "/#" .. scriptEntry .. ".bin", tiga.edit(script, plan, TEXT_BASE))
  out.write("rooms/" .. room .. "/#" .. textEntry .. ".bin", msgbank.add(bank, TEXT_BASE, tiga.plan_texts(plan)))
  progress(i, #ROOMS, room)
end
result_info{
  count = #ROOMS, unit = "room", units = "rooms",
  description = "What the Battle Tower mod's make step made: the scripts of its rooms and their words.",
}
