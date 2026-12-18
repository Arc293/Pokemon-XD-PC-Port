-- The host talks. His words are a story function of this mod, run by a function the game adds beside the town's own script
-- (objects/M3_out.json: "talk_lua"), so the town's script is the game's.
story_function("host_talk", function()
  notice("Welcome! The door leads to a small room.")
  return 1
end)

-- The zone in front of the door ("run_lua"): when the hero walks in, this runs, and the hero goes into the mod's room.
-- The way back is the room's exit: the entrance with "exit_of" in rooms/M3_out/room.json puts him in front of the door again.
story_function("door_walk", function(which)
  enter_room("small_room", 0)
  return 1
end)
