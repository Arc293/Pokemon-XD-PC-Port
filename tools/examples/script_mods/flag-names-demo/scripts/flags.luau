-- The game's own flags by name. STORY_PROGRESS is named by the game's code; the others come from your disc (SEEN_/CAUGHT_/CHEST_/DOOR_) and from
-- the room scripts (the auto-made ones: BEAT_..., GOT_..., STATE_..., CHECK_...: guesses, check their meaning).
log("story progress flag number:", find("flag", "STORY_PROGRESS"))
log("flag names known:", name_of("flag", 964))
-- the first auto-made name (the number is the game's flag; the name says where a script sets it)
log("flag 969 is called", name_of("flag", 969))
log("and by name it is", find("flag", "STATE_S3_OUT_FIGHT_100_TESSLA_969"), "story progress by name", FLAG.STORY_PROGRESS)
log("a Strategy Memo flag:", name_of("flag", 7))
on_room_ready(function(floor, mode)
  log("room", floor, "story progress", flag(FLAG.STORY_PROGRESS), "flag 969 =", flag(969))
end)
