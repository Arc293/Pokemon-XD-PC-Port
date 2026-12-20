-- Call practice_menu from a story object's run_lua, or use the dev action lua practice_menu.
story_function("practice_menu", function()
  mod_page{ title = "Battle Sim", text = "Pick a lesson.",
            choices = {"Practice match", "First lesson", "Leave"}, on_choice = "practice_choice" }
  return 1
end)

story_function("practice_choice", function(index)
  if index ~= 1 and index ~= 2 then return 0 end
  local lesson = index == 1 and "practice" or 56
  if not start_tutorial or not start_tutorial(lesson) then
    notice("This lesson is unavailable.")
    return 0
  end
  return 1
end)
