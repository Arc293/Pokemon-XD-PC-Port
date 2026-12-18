-- Water-type moves do double damage; every other move is left to the game.
on("battle.damage", function(e)
  if e.move.type == TYPE.WATER then
    return e.damage * 2
  end
end)
