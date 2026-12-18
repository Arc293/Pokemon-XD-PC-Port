-- MAKE SCRIPT of the "made pictures" variant of the one-reel slot (tools/story/make_minigame_made_mod.py): it writes pictures into made/minigame/,
-- where mg_image / mg_image_size find them like the mod's own minigame/ folder (docs/modding/minigames.md).
need_make_api(5)

local function le32(n)
  return string.char(n % 256, math.floor(n / 256) % 256, math.floor(n / 65536) % 256, math.floor(n / 16777216) % 256)
end

-- 1. frame.png: plain colours made here (a picture is "FAC1", width, height, RGBA; little endian)
local w, h = 24, 30
local row = string.rep("\180\130\40\255", w)
out.write("minigame/frame.png", picture.png("FAC1" .. le32(w) .. le32(h) .. string.rep(row, h)))

-- 2. face.png: a Pokemon face cut from the player's own disc (poke_face.fsys: one stacked texture per face, the normal colours on top, the shiny
-- ones below). Written only into made/ (nothing of the disc ever goes into the mod itself).
local name = "poke_face.fsys"
local bytes = disc.read(name)
if bytes ~= nil then
  local list = texture.list(name, bytes)
  local first = list[150]  -- face149: most faces are 42 x 84 (the first two are bigger)
  log("faces in the archive: " .. #list .. ", using " .. first.member .. " " .. first.width .. "x" .. first.height)
  local pic = texture.find(name, bytes, first.stem, first.width, first.height)
  if pic ~= nil then
    local size = picture.size(pic)
    local half = size.height // 2
    local top = "FAC1" .. le32(size.width) .. le32(half) .. string.sub(pic, 13, 12 + size.width * half * 4)
    out.write("minigame/face.png", picture.png(top))
  end
end
