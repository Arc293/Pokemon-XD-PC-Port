-- Lua side of the common-script example (tools/story/examples/common_script.py). The changed shared script calls this by name; it only logs.
local seen = {}
story_function("common_probe", function(which)
  seen[which] = (seen[which] or 0) + 1
  if seen[which] <= 3 then
    log("common_probe: " .. which .. " (call " .. seen[which] .. ")")
  end
  return 1
end)
