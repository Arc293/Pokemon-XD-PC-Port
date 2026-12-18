-- The Battle Tower's challenge (tools/story/examples/battle_tower.py; docs/design/3-battle-frontier.md). Everything here is the MOD's:
-- the port only gives the general calls (pages, picks, saved numbers, teams for one battle, save_game, random_int).
--
-- The loop:  desk clerk (lobby)  -> Start a challenge -> Singles / Doubles -> own Pokemon / rentals -> choose 3 (4 for Doubles) in the game's
--                                   own PC box screen (own: the player's boxes; rentals: a box of rentals the port puts in for the visit) -> save -> waiting room
--            waiting room gate   -> battle hall -> talk to the opponent -> battle on the Tower's own stage
--            after a win         -> Continue (waiting room) / Save and quit (lobby; the streak waits) / Give up
--            desk clerk          -> Records (best streak per mode, current streak, Battle Points)
-- The room scripts call:  lua "tower_desk" then lua "tower_desk_go" (desk), lua "tower_battle", lua "tower_after", lua "tower_finish"
-- (opponent), lua "tower_attendant" (waiting room), lua "tower_prizes" (prize counter). The answer of tower_desk_go / tower_finish tells
-- the room script where to send the hero: 0 = stay, 1 = waiting room, 2 = lobby.
--
-- Your own Pokemon at level 50: the battle uses COPIES of the three you chose (lend_team: species, moves, item, nature, ability, IVs, EVs
-- read with party()), all at level 50. The real party is never changed, so nothing has to be given back, even after a reset.
-- Random choices: one number drawn with random_int when a challenge starts (it reads the game's random state, never changes it) is kept
-- as the challenge's seed; every team comes from that seed and the battle's number. Same save, same teams, on every PC and in replays.
-- With the Battle Revolution (Gen 4) or Ultra Sun / Ultra Moon (Gen 5-7) pack's Pokemon in this playthrough, their sets join the pools
-- (find() says which species exist); without them only Gen 1-3 Pokemon are used.

define_currency{ id = "bp", name = "Battle Points", max = 9999 }

-- rental = true: the team is borrowed from a box of rentals the tower offers (no Pokemon of your own needed). size = how many enter; double = 2-on-2
-- battles (the game's own double battle: the mod's "tbd_" battle rows, data/tower_battles.json, copy the singles rows with two Pokemon a side).
-- Records (best streak, the last streak, wins, Battle Points earned) are kept per mode; the Battle Points themselves are one purse.
local MODES = { { id = 1, name = "Singles", short = "Singles", size = 3 },
                { id = 2, name = "Rental Singles", short = "Rental Singles", size = 3, rental = true },
                { id = 3, name = "Doubles", short = "Doubles", size = 4, double = true },
                { id = 4, name = "Rental Doubles", short = "Rental Doubles", size = 4, double = true, rental = true } }
local BP_PER_ROUND = 3       -- Battle Points for every 7 wins in a row (you can change it)

local function mode_of(id)
  for _, m in ipairs(MODES) do if m.id == id then return m end end
  return MODES[1]
end
local function this_mode() return mode_of(value_get("mode")) end
local function team_size() return this_mode().size or 3 end
local IV_BY_TIER = { 12, 18, 24, 31 }

-- How hard each battle of a streak is. A battle's tier picks the pool its team comes from (see foe_for); `ivs` overrides the tier's
-- IVs. The 7th battle of the first two rounds is a step up (the next tier's pool, full IVs), battle 21 and 49 are the Tower's boss
-- (BOSSES). Battles not named here are as before: round 1 tier 1, round 2 tier 2, round 3 tier 3, then tier 4, the 7th of a round one up.
local STEPS = {
  [7]  = { ivs = 31 },
  [14] = { ivs = 31 },
}

-- The Tower's boss: a trainer of his own (data/tower_battles.json "tb_boss": the look, class, name and battle music of a story boss,
-- on the tower's stage) with a fixed team. The battle hall shows him (objects/tower_floor.json: the last foe person) instead of the
-- battle's trainer. Same team every time, so the player can plan for him.
local BOSS_TRAINER = "tb_boss"
local BOSSES = {
  [21] = { ivs = 31, team = {
    { "Dragonite", { "Dragon Dance", "Earthquake", "Aerial Ace", "Hyper Beam" }, "Lum Berry", "Adamant", "atk" },
    { "Metagross", { "Meteor Mash", "Earthquake", "Explosion", "Agility" }, "Choice Band", "Adamant", "batk" },
    { "Milotic", { "Surf", "Ice Beam", "Recover", "Toxic" }, "Leftovers", "Bold", "wall" },
    -- the 4th only fights in Doubles
    { "Gengar", { "Thunderbolt", "Ice Punch", "Psychic", "Destiny Bond" }, "Shell Bell", "Timid", "spa" } } },
  [49] = { ivs = 31, team = {
    { "Tyranitar", { "Rock Slide", "Earthquake", "Crunch", "Dragon Dance" }, "Lum Berry", "Adamant", "atk" },
    { "Salamence", { "Dragon Claw", "Earthquake", "Rock Slide", "Dragon Dance" }, "Choice Band", "Adamant", "atk" },
    { "Starmie", { "Surf", "Psychic", "Thunderbolt", "Ice Beam" }, "Leftovers", "Timid", "spa" },
    { "Snorlax", { "Body Slam", "Earthquake", "Shadow Ball", { "Self-Destruct", "Selfdestruct" } }, "Quick Claw", "Adamant", "batk" } } },
}

-- Rentals: the box of rentals the PC shows (RENTAL_OFFER of them, 30 a box; no two of one kind), from which tiers, and their IVs
local RENTAL_OFFER = 60          -- two boxes of 30 (tester, 2026-12-08: "two boxes, stronger ones too")
local RENTAL_TIERS = { 1, 2, 3, 4 }
local RENTAL_IVS = 18
local RENTAL_BOX_NAME = "RENTAL"

-- ---------------------------------------------------------------- the pools ------------------------------------------------------
-- A set: tier (1 weakest .. 4 strongest), species, moves (a name, or { "A", "B" } = A when the game has it, else B), item, nature, spread.
-- Written by hand from the game's own data; the pack sets only exist when their species do.
local SPREADS = {
  atk = { 4, 252, 0, 0, 0, 252 }, spa = { 4, 0, 0, 252, 0, 252 }, batk = { 252, 252, 0, 0, 4, 0 }, bspa = { 252, 0, 0, 252, 4, 0 },
  wall = { 252, 0, 128, 0, 128, 0 }, mixed = { 4, 128, 0, 128, 0, 248 },
}
local SETS = {
  -- tier 1: good, not great
  { 1, "Electrode", { "Thunderbolt", "Explosion", "Light Screen", "Thunder Wave" }, "Magnet", "Timid", "spa" },
  { 1, "Kingler", { "Crabhammer", "Body Slam", "Swords Dance", "Mud Shot" }, "Mystic Water", "Adamant", "atk" },
  { 1, "Rapidash", { "Fire Blast", "Bounce", "Quick Attack", "Agility" }, "Charcoal", "Hasty", "mixed" },
  { 1, "Sandslash", { "Earthquake", "Slash", "Rock Slide", "Swords Dance" }, "Soft Sand", "Adamant", "atk" },
  { 1, "Ninetales", { "Flamethrower", "Will-O-Wisp", "Confuse Ray", "Quick Attack" }, "Charcoal", "Timid", "spa" },
  { 1, "Pinsir", { "Brick Break", "Rock Slide", "Return", "Swords Dance" }, "Quick Claw", "Jolly", "atk" },
  { 1, "Dodrio", { "Drill Peck", "Return", "Quick Attack", "Agility" }, "Sharp Beak", "Jolly", "atk" },
  { 1, "Lanturn", { "Surf", "Thunderbolt", "Confuse Ray", "Thunder Wave" }, "Sitrus Berry", "Modest", "bspa" },
  { 1, "Manectric", { "Thunderbolt", "Crunch", "Thunder Wave", "Quick Attack" }, "Magnet", "Timid", "spa" },
  { 1, "Mightyena", { "Crunch", "Take Down", "Sand-Attack", "Roar" }, "BlackGlasses", "Adamant", "atk" },
  { 1, "Swellow", { "Aerial Ace", "Facade", "Quick Attack", "Endeavor" }, "King's Rock", "Jolly", "atk" },
  { 1, "Grumpig", { "Psychic", "Shadow Ball", "Confuse Ray", "Rest" }, "TwistedSpoon", "Modest", "bspa" },
  { 1, "Camerupt", { "Earthquake", "Flamethrower", "Rock Slide", "Yawn" }, "Charcoal", "Quiet", "mixed" },
  { 1, "Xatu", { "Psychic", "Drill Peck", "Confuse Ray", "Reflect" }, "Lum Berry", "Timid", "spa" },
  { 1, "Granbull", { "Return", "Earthquake", "Thunder Wave", "Bulk Up" }, "Silk Scarf", "Adamant", "batk" },
  -- tier 2
  { 2, "Starmie", { "Surf", "Thunderbolt", "Ice Beam", "Recover" }, "Leftovers", "Timid", "spa" },
  { 2, "Heracross", { "Megahorn", "Brick Break", "Rock Slide", "Endure" }, "Salac Berry", "Jolly", "atk" },
  { 2, "Skarmory", { "Drill Peck", "Spikes", "Toxic", "Protect" }, "Leftovers", "Impish", "wall" },
  { 2, "Ludicolo", { "Surf", "Giga Drain", "Ice Beam", "Leech Seed" }, "Leftovers", "Modest", "bspa" },
  { 2, "Breloom", { "Sky Uppercut", "Spore", "Leech Seed", "Rock Slide" }, "Lum Berry", "Adamant", "atk" },
  { 2, "Vaporeon", { "Surf", "Ice Beam", "Acid Armor", "Wish" }, "Leftovers", "Bold", "wall" },
  { 2, "Jolteon", { "Thunderbolt", "Shadow Ball", "Pin Missile", "Thunder Wave" }, "Magnet", "Timid", "spa" },
  { 2, "Espeon", { "Psychic", "Shadow Ball", "Morning Sun", "Reflect" }, "Lum Berry", "Timid", "spa" },
  { 2, "Umbreon", { "Faint Attack", "Toxic", "Moonlight", "Protect" }, "Leftovers", "Calm", "wall" },
  { 2, "Houndoom", { "Flamethrower", "Crunch", "Will-O-Wisp", "Overheat" }, "Charcoal", "Timid", "spa" },
  { 2, "Crobat", { "Sludge Bomb", "Aerial Ace", "Confuse Ray", "Haze" }, "Scope Lens", "Jolly", "atk" },
  { 2, "Lapras", { "Surf", "Ice Beam", "Thunderbolt", "Sing" }, "Leftovers", "Modest", "bspa" },
  { 2, "Ampharos", { "Thunderbolt", "Fire Punch", "Thunder Wave", "Light Screen" }, "Leftovers", "Modest", "bspa" },
  { 2, "Altaria", { "Dragon Claw", "Flamethrower", "Dragon Dance", "Earthquake" }, "Lum Berry", "Adamant", "atk" },
  { 2, "Claydol", { "Earthquake", "Psychic", "Explosion", "Reflect" }, "Leftovers", "Relaxed", "wall" },
  { 2, "Medicham", { "Hi Jump Kick", "Shadow Ball", "ThunderPunch", "Bulk Up" }, "Choice Band", "Jolly", "atk" },
  { 2, "Sharpedo", { "Crunch", "Surf", "Earthquake", "Swords Dance" }, "Scope Lens", "Adamant", "atk" },
  { 2, "Armaldo", { "Rock Slide", "Earthquake", { "X-Scissor", "Slash" }, "Swords Dance" }, "Hard Stone", "Adamant", "batk" },
  -- tier 3
  { 3, "Gengar", { "Thunderbolt", "Ice Punch", "Psychic", "Destiny Bond" }, "Lum Berry", "Timid", "spa" },
  { 3, "Alakazam", { "Psychic", "Fire Punch", "Thunder Wave", "Recover" }, "Leftovers", "Timid", "spa" },
  { 3, "Snorlax", { "Body Slam", "Earthquake", "Curse", "Rest" }, "Chesto Berry", "Adamant", "batk" },
  { 3, "Scizor", { "Steel Wing", "Silver Wind", "Swords Dance", "Agility" }, "Liechi Berry", "Adamant", "batk" },
  { 3, "Gyarados", { "Earthquake", "Hydro Pump", "Dragon Dance", "Double-Edge" }, "Leftovers", "Adamant", "atk" },
  { 3, "Milotic", { "Surf", "Ice Beam", "Recover", "Toxic" }, "Leftovers", "Bold", "wall" },
  { 3, "Swampert", { "Earthquake", "Surf", "Ice Beam", "Protect" }, "Leftovers", "Relaxed", "wall" },
  { 3, "Blaziken", { "Sky Uppercut", "Flamethrower", "Rock Slide", "Swords Dance" }, "Choice Band", "Naive", "mixed" },
  { 3, "Sceptile", { "Leaf Blade", "Earthquake", "Dragon Claw", "Leech Seed" }, "Miracle Seed", "Jolly", "atk" },
  { 3, "Aerodactyl", { "Rock Slide", "Earthquake", "Hyper Beam", "Double-Edge" }, "Choice Band", "Jolly", "atk" },
  { 3, "Machamp", { "Cross Chop", "Rock Slide", "Earthquake", "Bulk Up" }, "Quick Claw", "Adamant", "batk" },
  { 3, "Flygon", { "Earthquake", "Dragon Claw", "Fire Blast", "Rock Slide" }, "Choice Band", "Jolly", "atk" },
  { 3, "Walrein", { "Ice Beam", "Surf", "Body Slam", "Rest" }, "Leftovers", "Modest", "bspa" },
  { 3, "Blissey", { "Ice Beam", "Thunderbolt", "Soft-Boiled", "Toxic" }, "Leftovers", "Bold", "wall" },
  { 3, "Kingdra", { "Surf", "Ice Beam", "DragonBreath", "Rest" }, "Leftovers", "Modest", "bspa" },
  -- tier 4: the strongest
  { 4, "Tyranitar", { "Rock Slide", "Earthquake", "Crunch", "Dragon Dance" }, "Lum Berry", "Adamant", "atk" },
  { 4, "Salamence", { "Dragon Claw", "Earthquake", "Rock Slide", "Dragon Dance" }, "Lum Berry", "Adamant", "atk" },
  { 4, "Metagross", { "Meteor Mash", "Earthquake", "Explosion", "Agility" }, "Choice Band", "Adamant", "batk" },
  { 4, "Dragonite", { "Earthquake", "Hyper Beam", "Dragon Dance", "Aerial Ace" }, "Choice Band", "Adamant", "atk" },
  { 4, "Starmie", { "Surf", "Psychic", "Thunderbolt", "Ice Beam" }, "Leftovers", "Timid", "spa" },
  { 4, "Gengar", { "Thunderbolt", "Ice Punch", "Shadow Ball", "Will-O-Wisp" }, "Leftovers", "Timid", "spa" },
  { 4, "Snorlax", { "Body Slam", "Earthquake", "Shadow Ball", { "Self-Destruct", "Selfdestruct" } }, "Choice Band", "Adamant", "batk" },
  { 4, "Swampert", { "Earthquake", "Hydro Pump", "Ice Beam", "Rock Slide" }, "Leftovers", "Brave", "batk" },
  { 4, "Aerodactyl", { "Rock Slide", "Earthquake", "Aerial Ace", "Taunt" }, "Choice Band", "Jolly", "atk" },
  -- rentals only (1.1.0: two boxes of 30, no two of a kind, need more kinds than the trainers' pools have); trainers never field these
  { 2, "Arcanine", { "Flamethrower", { "ExtremeSpeed", "Extremespeed", "Quick Attack" }, "Crunch", "Roar" }, "Charcoal", "Adamant", "mixed", rental = true },
  { 2, "Slowbro", { "Surf", "Psychic", { "Slack Off", "Rest" }, "Thunder Wave" }, "Leftovers", "Bold", "wall", rental = true },
  { 2, "Cloyster", { "Surf", "Ice Beam", "Spikes", "Explosion" }, "Leftovers", "Impish", "wall", rental = true },
  { 2, "Jynx", { "Ice Beam", "Psychic", "Lovely Kiss", "Calm Mind" }, "Lum Berry", "Timid", "spa", rental = true },
  { 2, "Tauros", { "Return", "Earthquake", "Rock Slide", "Hyper Beam" }, "Silk Scarf", "Jolly", "atk", rental = true },
  { 2, "Kangaskhan", { "Return", "Earthquake", "Shadow Ball", "Fake Out" }, "Quick Claw", "Adamant", "atk", rental = true },
  { 2, "Hariyama", { "Cross Chop", "Rock Slide", "Fake Out", "Bulk Up" }, "Black Belt", "Adamant", "batk", rental = true },
  { 2, "Absol", { "Slash", "Shadow Ball", "Swords Dance", "Quick Attack" }, "Scope Lens", "Jolly", "atk", rental = true },
  { 3, "Exeggutor", { "Psychic", "Giga Drain", "Sleep Powder", "Explosion" }, "Leftovers", "Modest", "bspa", rental = true },
  { 3, "Cradily", { "Rock Slide", "Giga Drain", "Toxic", "Recover" }, "Leftovers", "Careful", "wall", rental = true },
  -- the Battle Revolution (Gen 4) pack's Pokemon (only when this playthrough has them)
  { 2, "Luxray", { { "Spark", "Thunderbolt" }, "Crunch", { "Ice Fang", "Quick Attack" }, "Roar" }, "Magnet", "Adamant", "atk", pack = 4 },
  { 2, "Roserade", { { "Energy Ball", "Giga Drain" }, "Sludge Bomb", "Shadow Ball", "Sleep Powder" }, "Miracle Seed", "Timid", "spa", pack = 4 },
  { 2, "Drapion", { { "Night Slash", "Crunch" }, { "Poison Jab", "Sludge Bomb" }, "Earthquake", "Swords Dance" }, "Poison Barb", "Adamant", "atk", pack = 4 },
  { 3, "Lucario", { { "Aura Sphere", "Brick Break" }, { "Dark Pulse", "Crunch" }, { "Dragon Pulse", "Dragon Claw" }, { "Vacuum Wave", "Quick Attack" } }, "Black Belt", "Modest", "spa", pack = 4 },
  { 3, "Infernape", { { "Close Combat", "Brick Break" }, { "Flare Blitz", "Flamethrower" }, { "U-turn", "Aerial Ace" }, "Mach Punch" }, "Charcoal", "Jolly", "atk", pack = 4 },
  { 3, "Empoleon", { "Surf", "Ice Beam", { "Flash Cannon", "Steel Wing" }, { "Grass Knot", "Protect" } }, "Leftovers", "Modest", "bspa", pack = 4 },
  { 3, "Staraptor", { { "Brave Bird", "Aerial Ace" }, { "Close Combat", "Return" }, "Quick Attack", { "U-turn", "Endeavor" } }, "Choice Band", "Jolly", "atk", pack = 4 },
  { 3, "Weavile", { { "Night Slash", "Crunch" }, "Ice Punch", "Brick Break", "Swords Dance" }, "Choice Band", "Jolly", "atk", pack = 4 },
  { 3, "Togekiss", { { "Air Slash", "Aerial Ace" }, { "Aura Sphere", "Psychic" }, "Thunder Wave", { "Roost", "Wish" } }, "Leftovers", "Timid", "spa", pack = 4 },
  { 4, "Garchomp", { "Dragon Claw", "Earthquake", { "Fire Fang", "Fire Blast" }, "Swords Dance" }, "Lum Berry", "Jolly", "atk", pack = 4 },
  { 4, "Magnezone", { "Thunderbolt", { "Flash Cannon", "Steel Wing" }, "Hidden Power", "Thunder Wave" }, "Leftovers", "Modest", "bspa", pack = 4 },
  { 4, "Rhyperior", { { "Stone Edge", "Rock Slide" }, "Earthquake", "Megahorn", "Swords Dance" }, "Choice Band", "Adamant", "batk", pack = 4 },
  { 4, "Mamoswine", { { "Ice Shard", "Ice Beam" }, "Earthquake", { "Stone Edge", "Rock Slide" }, { "Superpower", "Take Down" } }, "Choice Band", "Adamant", "atk", pack = 4 },
  -- the Ultra Sun / Ultra Moon (Gen 5-7) pack's Pokemon (only when this playthrough has them)
  { 2, "Scrafty", { { "Drain Punch", "Brick Break" }, "Crunch", "Ice Punch", "Bulk Up" }, "Leftovers", "Adamant", "batk", pack = 5 },
  { 2, "Galvantula", { { "Thunder", "Thunderbolt" }, { "Bug Buzz", "Signal Beam", "Silver Wind" }, "Giga Drain", { "Sticky Web", "Thunder Wave" } }, "Magnet", "Timid", "spa", pack = 5 },
  { 3, "Excadrill", { "Earthquake", { "Iron Head", "Metal Claw" }, "Rock Slide", "Swords Dance" }, "Lum Berry", "Jolly", "atk", pack = 5 },
  { 3, "Chandelure", { "Shadow Ball", "Flamethrower", { "Energy Ball", "Giga Drain" }, "Will-O-Wisp" }, "Spell Tag", "Modest", "spa", pack = 5 },
  { 3, "Talonflame", { { "Brave Bird", "Aerial Ace" }, { "Flare Blitz", "Fire Blast" }, { "U-turn", "Quick Attack" }, "Swords Dance" }, "Sharp Beak", "Jolly", "atk", pack = 5 },
  { 3, "Toxapex", { { "Scald", "Surf" }, "Toxic", "Recover", "Protect" }, "Leftovers", "Bold", "wall", pack = 5 },
  { 3, "Incineroar", { { "Darkest Lariat", "Crunch" }, { "Flare Blitz", "Fire Punch" }, "Earthquake", { "Fake Out", "Taunt" } }, "Charcoal", "Adamant", "batk", pack = 5 },
  { 4, "Hydreigon", { { "Dark Pulse", "Crunch" }, { "Draco Meteor", "Dragon Pulse", "Dragon Claw" }, "Flamethrower", "Surf" }, "Leftovers", "Timid", "spa", pack = 5 },
  { 4, "Volcarona", { { "Fiery Dance", "Flamethrower" }, { "Bug Buzz", "Silver Wind" }, { "Quiver Dance", "Morning Sun" }, "Giga Drain" }, "Leftovers", "Timid", "spa", pack = 5 },
  { 4, "Greninja", { "Surf", { "Dark Pulse", "Crunch" }, "Ice Beam", { "Extrasensory", "Psychic" } }, "Mystic Water", "Timid", "spa", pack = 5 },
  { 4, "Kommo-o", { { "Clanging Scales", "Dragon Claw" }, { "Close Combat", "Brick Break" }, { "Poison Jab", "Earthquake" }, "Dragon Dance" }, "Lum Berry", "Jolly", "atk", pack = 5 },
}

-- (1.3.0) Names a set uses that another edition of the game does not have, and what stands in for them there: Pokemon XG renamed the
-- type-boosting items to Plates (the same places in its item table) and Faint Attack to Feint Attack, and took Take Down, Endure and Acid
-- Armor out. Only asked when the set's own name is missing, so on Pokemon XD nothing changes.
local OTHER_NAMES = {
  item = { ["Magnet"] = "Zap Plate", ["Charcoal"] = "Flame Plate", ["Mystic Water"] = "Splash Plate", ["Soft Sand"] = "Earth Plate",
           ["Sharp Beak"] = "Sky Plate", ["TwistedSpoon"] = "Mind Plate", ["Miracle Seed"] = "Meadow Plate", ["NeverMeltIce"] = "Icicle Plate",
           ["BlackGlasses"] = "Dread Plate", ["Spell Tag"] = "Spooky Plate", ["Dragon Fang"] = "Draco Plate", ["Poison Barb"] = "Toxic Plate",
           ["SilverPowder"] = "Insect Plate", ["Hard Stone"] = "Stone Plate", ["Metal Coat"] = "Iron Plate", ["Black Belt"] = "Fist Plate" },
  move = { ["Faint Attack"] = "Feint Attack", ["Take Down"] = "Double-Edge", ["Endure"] = "Protect", ["Acid Armor"] = "Iron Defense" },
}
local function find_or_other(kind, name)
  local got = find(kind, name)
  if got == nil and OTHER_NAMES[kind][name] ~= nil then got = find(kind, OTHER_NAMES[kind][name]) end
  return got
end

-- The game's numbers for one set, or nil (with a reason) when its species, a move or the item does not exist in this playthrough.
local function resolve(s)
  local species = find("species", s[2])
  if species == nil then return nil, "species " .. s[2] end
  local moves = {}
  for _, m in ipairs(s[3]) do
    local got = nil
    for _, alt in ipairs(type(m) == "table" and m or { m }) do
      got = find_or_other("move", alt)
      if got ~= nil then break end
    end
    if got == nil then return nil, "move " .. (type(m) == "table" and m[1] or m) end
    table.insert(moves, got)
  end
  local item = find_or_other("item", s[4])
  if item == nil then return nil, "item " .. s[4] end
  local nature = find("nature", s[5]) or 0
  return { tier = s[1], species = species, moves = moves, item = item, nature = nature, evs = SPREADS[s[6]], pack = s.pack or 0, name = s[2], rental = s.rental == true }
end

local POOL = {}            -- tier -> list of resolved sets of the game's own Pokemon (Gen 1-3: the trainers' pools)
local RENTAL_POOL = {}     -- every resolved set of the game's own Pokemon of the rental tiers, the rentals-only ones too
local HAND = {}            -- species -> the hand-written set of a pack Pokemon (SETS rows with pack = 4 / 5)
local function build_pools()
  if POOL[1] ~= nil then return end
  for t = 1, 4 do POOL[t] = {} end
  local hand = 0
  for i, s in ipairs(SETS) do
    local r, why = resolve(s)
    if r ~= nil then
      r.index = i
      if r.pack ~= 0 then
        HAND[r.species] = r; hand += 1
      else
        if not r.rental then table.insert(POOL[r.tier], r) end
        for _, t in ipairs(RENTAL_TIERS) do if t == r.tier then table.insert(RENTAL_POOL, r) end end
      end
    elseif (s.pack or 0) == 0 then
      log("tower: set left out (not in this game):", s[2], why)
    end
  end
  log("tower: pools", #POOL[1], #POOL[2], #POOL[3], #POOL[4], "sets of the game's own Pokemon;", hand, "hand-written pack sets in this playthrough")
end

-- ---------------------------------------------------------------- the packs' Pokemon (Gen 4 to 7) ----------------------------------
-- (1.2.0, tester 2026-12-08: "a box for each new generation, and the trainers use them too".) When the playthrough has the Battle Revolution
-- (Gen 4) or Ultra Sun / Ultra Moon (Gen 5-7) pack's Pokemon (the New Game choices "Gen 4 Pokemon" / "Gen 5-7 Pokemon"), the game's live
-- tables hold their species: species_info(n).gen says which generation each one is (3 = the game's own). Every fully evolved one (or one
-- that does not evolve) of base stats 400 or more that is not a legendary gets a set, made from what it can learn IN THIS GAME
-- (species_moves: its level-up moves, TMs and tutors, as the Pokedex lists them) and how a battle of this game counts each move
-- (move_info(n).category: physical / special by the move's type, or by the move itself with the physical/special split on). A
-- hand-written set (SETS, pack = 4 / 5) is used for its species where its moves can be learned; a move it cannot learn is replaced
-- by the made set's. Without the packs there is nothing here and everything is as before.
local PACK_GENS = { 4, 5, 6, 7 }
local NOT_IN_TOWER = {   -- not legendary by the numbers (catch rate 45) but by the story: left out like the legendaries
  "Nihilego", "Buzzwole", "Pheromosa", "Xurkitree", "Celesteela", "Kartana", "Guzzlord", "Poipole", "Naganadel", "Stakataka", "Blacephalon",
  "Phione", "Shaymin", "Cosmog", "Cosmoem", "Type: Null", "Wishiwashi",
  -- not fully evolved, but their evolution (by a place, a stone or a trade) is not in their row: left out like the other middle stages
  "Charjabug", "Doublade", "Eelektrik", "Sliggoo", "Gurdurr", "Boldore", "Lampent", "Gabite", "Fraxure", "Vibrava", "Piloswine",
}
local PSEUDO = { "Garchomp", "Hydreigon", "Goodra", "Kommo-o" }   -- base stats 600 but no legendaries: they stay in (tier 4)
-- moves a set never takes: a turn of rest or charging, fainting the user, one-hit KOs, moves that need something first, random power
local BAD_MOVES = {
  "HYPER_BEAM", "GIGA_IMPACT", "BLAST_BURN", "HYDRO_CANNON", "FRENZY_PLANT", "ROCK_WRECKER", "ROAR_OF_TIME", "PRISMATIC_LASER", "METEOR_ASSAULT",
  "EXPLOSION", "SELF_DESTRUCT", "SELFDESTRUCT", "MEMENTO", "HEALING_WISH", "LUNAR_DANCE", "FINAL_GAMBIT", "MIND_BLOWN", "STEEL_BEAM",
  "FISSURE", "GUILLOTINE", "HORN_DRILL", "SHEER_COLD",
  "SOLAR_BEAM", "SOLARBEAM", "SOLAR_BLADE", "SKY_ATTACK", "RAZOR_WIND", "SKULL_BASH", "FLY", "DIG", "DIVE", "BOUNCE", "SHADOW_FORCE",
  "PHANTOM_FORCE", "SKY_DROP", "FREEZE_SHOCK", "ICE_BURN", "GEOMANCY", "METEOR_BEAM",
  "FOCUS_PUNCH", "DREAM_EATER", "SNORE", "SLEEP_TALK", "LAST_RESORT", "FUTURE_SIGHT", "DOOM_DESIRE", "BIDE", "SYNCHRONOISE", "BELCH",
  "FAKE_OUT", "UPROAR", "ROLLOUT", "ICE_BALL", "SPIT_UP", "NATURAL_GIFT", "FLING", "PRESENT", "MAGNITUDE", "STRUGGLE", "COUNTER",
  "MIRROR_COAT", "METAL_BURST", "ENDEAVOR", "SUPER_FANG", "PSYWAVE", "SONIC_BOOM", "SONICBOOM", "DRAGON_RAGE", "NIGHT_SHADE",
  "SEISMIC_TOSS", "BEAT_UP", "STOMPING_TANTRUM", "SPLASH", "HIDDEN_POWER", "RETURN", "FRUSTRATION", "WEATHER_BALL", "SECRET_POWER",
  "FIRST_IMPRESSION", "SHELL_TRAP", "THIEF", "COVET", "ASSURANCE", "PAYBACK", "REVENGE", "AVALANCHE", "SMELLING_SALTS", "SMELLINGSALT",
}
-- the one move that is not an attack, best first, by what the Pokemon is (only the game's own moves, numbers below 355: a pack's new move
-- that is not an attack does what the pack's copy of it does without the Gen 4 rules, often nothing)
local SETUP_PHYSICAL = { "DRAGON_DANCE", "SWORDS_DANCE", "BULK_UP" }
local SETUP_SPECIAL = { "CALM_MIND", "TAIL_GLOW" }
local RECOVER = { "RECOVER", "SOFT_BOILED", "SOFTBOILED", "MILK_DRINK", "SLACK_OFF", "MOONLIGHT", "MORNING_SUN", "SYNTHESIS", "WISH" }
local STATUS = { "SPORE", "WILL_O_WISP", "THUNDER_WAVE", "TOXIC", "LEECH_SEED", "SLEEP_POWDER", "LIGHT_SCREEN", "REFLECT" }
-- held items: the first one the game has; the item of the set's main attacking type, or by its role
local TYPE_ITEMS = { [0] = { "Silk Scarf" }, [1] = { "Black Belt" }, [2] = { "Sharp Beak" }, [3] = { "Poison Barb" }, [4] = { "Soft Sand" },
  [5] = { "Hard Stone" }, [6] = { "SilverPowder", "Silver Powder" }, [7] = { "Spell Tag" }, [8] = { "Metal Coat" }, [10] = { "Charcoal" },
  [11] = { "Mystic Water" }, [12] = { "Miracle Seed" }, [13] = { "Magnet" }, [14] = { "TwistedSpoon", "Twisted Spoon" },
  [15] = { "NeverMeltIce", "Never-Melt Ice" }, [16] = { "Dragon Fang" }, [17] = { "BlackGlasses", "Black Glasses" } }
local ROLE_ITEMS = {
  wall = { "Leftovers", "Sitrus Berry", "Shell Bell", "Lum Berry" },
  setup = { "Lum Berry", "Leftovers", "Sitrus Berry", "White Herb" },
  fast = { "Choice Band", "Scope Lens", "King's Rock", "BrightPowder", "Bright Powder", "Quick Claw" },
}

local MOVE_CACHE = {}   -- move -> { power, type, cat, acc, name } (nil = never)
local function move_of(m)
  local c = MOVE_CACHE[m]
  if c ~= nil then return c or nil end
  local mi = move_info(m)
  local nm = mi and name_of("move", m)
  if mi == nil or nm == nil or (m >= 355 and m <= 374) or string.sub(nm, 1, 7) == "SHADOW_" then MOVE_CACHE[m] = false; return nil end
  c = { id = m, power = mi.power, type = mi.type, cat = mi.category or "status", acc = (mi.accuracy == 0 or mi.accuracy > 100) and 100 or mi.accuracy, name = nm }
  MOVE_CACHE[m] = c
  return c
end
local BAD, NAMED = nil, {}
local function bad(name)
  if BAD == nil then BAD = {}; for _, n in ipairs(BAD_MOVES) do BAD[n] = true end end
  return BAD[name] == true
end

local PACK = nil   -- gen -> { tier -> list of species }, PACK.gens = { gens present }, PACK.of[species] = { tier, gen }
local function scan_packs()
  if PACK ~= nil then return PACK end
  PACK = { gens = {}, of = {} }
  for _, g in ipairs(PACK_GENS) do PACK[g] = { {}, {}, {}, {} } end
  if type(species_moves) ~= "function" then   -- (a port before 0.9.0's species_moves: the packs' Pokemon stay out, as in 1.1.0)
    log("tower: this game has no species_moves(): the packs' Pokemon are not used")
    return PACK
  end
  local skip = {}
  for _, n in ipairs(NOT_IN_TOWER) do local x = find("species", n); if x ~= nil then skip[x] = true end end
  local pseudo = {}
  for _, n in ipairs(PSEUDO) do local x = find("species", n); if x ~= nil then pseudo[x] = true end end
  local id, counts = 415, {}
  while true do
    local s = species_info(id)
    if s == nil then break end
    local g = s.gen or 3
    if PACK[g] ~= nil and (s.national or 0) > 0 and s.form_of == nil and not skip[id] and #(s.evolutions or {}) == 0 then
      local bst = s.hp + s.attack + s.defense + s.sp_attack + s.sp_defense + s.speed
      local legend = (s.catch_rate or 45) <= 3 or (bst >= 580 and not pseudo[id])
      if bst >= 400 and not legend and name_of("species", id) ~= nil then
        local tier = bst >= 535 and 4 or bst >= 495 and 3 or bst >= 450 and 2 or 1
        table.insert(PACK[g][tier], id)
        PACK.of[id] = { tier = tier, gen = g, bst = bst, info = s }
        counts[g] = (counts[g] or 0) + 1
      end
    end
    id += 1
  end
  local line = {}
  for _, g in ipairs(PACK_GENS) do
    if (counts[g] or 0) > 0 then table.insert(PACK.gens, g); table.insert(line, "Gen " .. g .. ": " .. counts[g]) end
  end
  log("tower: pack Pokemon in this playthrough:", #line == 0 and "none" or table.concat(line, ", "))
  return PACK
end

-- The set of a pack Pokemon (made once, then kept): its moves from what it can learn, nature, spread and item.
local MADE = {}
local function made_set(sp)
  if MADE[sp] ~= nil then return MADE[sp] or nil end
  local p = scan_packs().of[sp]
  local s = p and p.info
  local learn = s and species_moves(sp)
  if s == nil or learn == nil then MADE[sp] = false; return nil end
  local phys = s.attack >= s.sp_attack
  local main = phys and s.attack or s.sp_attack
  local other = phys and s.sp_attack or s.attack
  local bulky = s.hp + s.defense + s.sp_defense >= 3 * main and s.speed < 80
  -- one pass over what it can learn: the best and second-best attack of each type (no sort of the whole list: a Pokemon of Gen 7 can learn
  -- over a hundred moves and the work of one call is limited)
  local can, best, second, seen = {}, {}, {}, {}
  for _, e in ipairs(learn) do
    local c = not seen[e.move] and move_of(e.move)
    seen[e.move] = true
    if c then
      can[c.name] = c
      if c.power > 1 and c.cat ~= "status" and not bad(c.name) then
        local own = (c.cat == "physical") == phys
        local score = c.power * c.acc / 100 * ((c.type == s.types[1] or c.type == s.types[2]) and 1.5 or 1) * (own and 1 or math.max(0.3, other / main) * 0.9)
        if c.power > 120 then score = score * 0.85 end   -- (the strongest hits cost: a drop after, recoil, a turn of rest)
        local a, b = best[c.type], { c = c, score = score }
        if a == nil or score > a.score or (score == a.score and c.id < a.c.id) then
          second[c.type] = a; best[c.type] = b
        elseif second[c.type] == nil or score > second[c.type].score then
          second[c.type] = b
        end
      end
    end
  end
  local attacks = {}   -- the best of each type, strongest first
  for _, a in pairs(best) do table.insert(attacks, a) end
  table.sort(attacks, function(a, b) if a.score ~= b.score then return a.score > b.score end; return a.c.id < b.c.id end)
  local moves, types = {}, {}
  local function add(c) table.insert(moves, c.id); types[c.type] = true end
  -- the best attack of each of its own types, then the strongest of other types (one a type)
  if #attacks < 2 then MADE[sp] = false; return nil end   -- (hardly an attack it can learn: Pyukumuku; not a Pokemon for the Tower)
  for _, t in ipairs({ s.types[1], s.types[2] }) do   -- (a weak move of its own type, Astonish, is not taken first: it may come later by its strength)
    if best[t] ~= nil and not types[t] and best[t].c.power >= 60 then add(best[t].c) end
  end
  local role, extra = "fast", nil
  local function first(list)
    for _, n in ipairs(list) do local c = can[n]; if c and c.id < 355 then return c end end
    return nil
  end
  if bulky then extra = first(RECOVER) or first(STATUS); role = "wall"
  elseif main >= 100 then extra = first(phys and SETUP_PHYSICAL or SETUP_SPECIAL); role = extra and "setup" or "fast" end
  if extra == nil and not bulky then extra = first(STATUS) end
  local want = extra and 3 or 4
  for _, a in ipairs(attacks) do
    if #moves >= want then break end
    if not types[a.c.type] then add(a.c) end
  end
  for _, a in ipairs(attacks) do   -- (fewer types than slots: the second best of its own types)
    if #moves >= want then break end
    local b = second[a.c.type]
    if b ~= nil and (a.c.type == s.types[1] or a.c.type == s.types[2]) then add(b.c) end
  end
  if extra then table.insert(moves, extra.id) end
  if #moves == 0 then MADE[sp] = false; return nil end
  -- nature and spread
  local nature, evs
  if role == "wall" then
    if phys then nature = s.defense >= s.sp_defense and "Impish" or "Careful"; evs = SPREADS.batk
    else nature = s.defense >= s.sp_defense and "Bold" or "Calm"; evs = SPREADS.bspa end
    if extra ~= nil and (extra.name == "TOXIC" or extra.name == "WILL_O_WISP" or extra.name == "LEECH_SEED") then evs = SPREADS.wall end
  elseif s.speed >= 80 then nature = phys and "Jolly" or "Timid"; evs = phys and SPREADS.atk or SPREADS.spa
  else nature = phys and "Adamant" or "Modest"; evs = phys and SPREADS.batk or SPREADS.bspa end
  -- the item: by role, else the type item of its first attack; a choice of a few by the species' number, so a box has a mix
  local item = nil
  local list = ROLE_ITEMS[role]
  if role == "fast" and (not phys or extra ~= nil) then   -- (a choice item only for an attacker with four attacks)
    list = { "Scope Lens", "King's Rock", "BrightPowder", "Bright Powder", "Quick Claw", "Shell Bell", "Lum Berry", "Sitrus Berry" }
  end
  local function pick_from(l, k)
    local got = {}
    for _, n in ipairs(l) do local x = find("item", n); if x ~= nil then table.insert(got, x) end end
    if #got == 0 then return nil end
    return got[k % #got + 1]
  end
  local c1 = move_of(moves[1])
  if sp % 3 == 0 and c1 ~= nil and TYPE_ITEMS[c1.type] ~= nil then item = pick_from(TYPE_ITEMS[c1.type], 0) end
  if item == nil then item = pick_from(list, sp // 3) end
  if item == nil then item = find("item", "Leftovers") end
  local r = { tier = p.tier, species = sp, moves = moves, item = item, nature = find("nature", nature) or 0, evs = evs, pack = p.gen, gen = p.gen,
              name = name_of("species", sp) }
  -- a hand-written set for this species: its moves where it can learn them (the made set's moves fill the rest), its item and nature
  local h = HAND[sp]
  if h ~= nil then
    local hm = {}
    for i, m in ipairs(h.moves) do
      local c = move_of(m)
      local ok = false
      for _, e in ipairs(learn) do if e.move == m then ok = true; break end end
      if ok and c ~= nil then table.insert(hm, m) end
    end
    for _, m in ipairs(moves) do
      if #hm >= 4 then break end
      local have = false
      for _, x in ipairs(hm) do if x == m then have = true end end
      if not have then table.insert(hm, m) end
    end
    r.moves, r.item, r.nature, r.evs, r.hand = hm, h.item, h.nature, h.evs, true
  end
  MADE[sp] = r
  return r
end

-- How often a trainer's Pokemon comes from each group: the game's own (Gen 1-3) as often as each new generation (tester, 2026-12-09: "every generation equally often")
local OWN_WEIGHT = 1

-- ---------------------------------------------------------------- deterministic numbers -------------------------------------------
-- Park-Miller: every step stays an exact whole number in Luau's numbers.
local function rng(seed)
  local x = seed % 2147483646 + 1
  return function(n)   -- 1..n
    x = (x * 48271) % 2147483647
    return x % n + 1
  end
end

-- The trainers: every battle of the tower shows a trainer of a different look. A look = a class and a model of the game's own trainers
-- (Fun Old Man, Matron, Cooltrainer, Rider...) and its names: battle rows of this mod (data/tower_battles.json), one per name, each a copy
-- of a story trainer with a name taken from another trainer of the same class (so "FUN OLD MAN <name>" in the battle). LOOKS[i] is the
-- list of battle rows of look i; the battle hall holds one person per look (objects/tower_floor.json: foe_1 .. foe_16, in this order, then foe_17 = the boss,
-- all hidden) and its script shows the person of tower_look()'s answer, so the one you see is the one you fight.
local LOOKS = {
  { "tb_oldman_1", "tb_oldman_2", "tb_oldman_3" },
  { "tb_matron_1", "tb_matron_2", "tb_matron_3" },
  { "tb_coolf_1", "tb_coolf_2", "tb_coolf_3" },
  { "tb_coolm_1", "tb_coolm_2", "tb_coolm_3" },
  { "tb_rider_1", "tb_rider_2", "tb_rider_3" },
  { "tb_sailor_1", "tb_sailor_2" },
  { "tb_builder_1", "tb_builder_2" },
  { "tb_rnd_1", "tb_rnd_2", "tb_rnd_3", "tb_rnd_4" },
  { "tb_peonf_1", "tb_peonf_2", "tb_peonf_3", "tb_peonf_4" },
  { "tb_peonm_1", "tb_peonm_2", "tb_peonm_3", "tb_peonm_4" },
  { "tb_snagem_1", "tb_snagem_2", "tb_snagem_3", "tb_snagem_4" },
  { "tb_chaser_1", "tb_chaser_2", "tb_chaser_3" },
  { "tb_super_1", "tb_super_2", "tb_super_3" },
  { "tb_beauty_1" },
  { "tb_casual_1" },
  { "tb_worker_1" },
}

-- The foe of battle number n: its look (1..#LOOKS) and its battle row. Own random stream (the teams keep theirs): same challenge seed
-- and battle number = the same trainer, whenever it is asked.
local BOSS_LOOK = #LOOKS + 1   -- the hall's person after the 16 looks (objects/tower_floor.json foe_17)
local function pick_trainer(n)
  if BOSSES[n] ~= nil then return BOSS_LOOK, BOSS_TRAINER end
  local r = rng(value_get("seed") * 17 + n * 104729)
  local look = r(#LOOKS)
  local names = LOOKS[look]
  return look, names[r(#names)]
end

-- Battle number n of the streak (1, 2, ...): its trainer row and its team.
local function boss_team(n)
  local team = {}
  for i, s in ipairs(BOSSES[n].team) do
    if i > team_size() then break end
    local r, why = resolve({ 4, s[1], s[2], s[3], s[4], s[5] })
    if r ~= nil then
      table.insert(team, { species = r.species, level = 50, item = r.item, moves = r.moves, nature = r.nature, ivs = BOSSES[n].ivs, evs = r.evs })
    else
      log("tower: boss set left out (not in this game):", s[1], why)
    end
  end
  return team
end

local function foe_for(n)
  build_pools()
  local round = math.floor((n - 1) / 7) + 1
  local pos = (n - 1) % 7 + 1
  if BOSSES[n] ~= nil then
    local team = boss_team(n)
    local names = {}
    for _, m in ipairs(team) do table.insert(names, name_of("species", m.species) or tostring(m.species)) end
    log("tower: battle", n, "round", round, "BOSS trainer", BOSS_TRAINER, "team", table.concat(names, " "))
    return BOSS_TRAINER, team
  end
  local tier = math.min(4, round + (pos == 7 and 1 or 0))
  local ivs = (STEPS[n] and STEPS[n].ivs) or IV_BY_TIER[tier]
  local r = rng(value_get("seed") * 131 + n * 7919)
  local look, trainer = pick_trainer(n)
  local pool = {}
  for _, s in ipairs(POOL[tier]) do table.insert(pool, s) end
  if #pool < 6 and tier > 1 then for _, s in ipairs(POOL[tier - 1]) do table.insert(pool, s) end end
  -- (1.2.0) the generations of the packs in this playthrough: each team member comes from the game's own Pokemon (weight OWN_WEIGHT, 1.2.1: 1) or
  -- one of the new generations (weight 1 each), then from that group's Pokemon of the battle's tier (the tier below too when it has few)
  local packs = scan_packs()
  local groups = { { w = OWN_WEIGHT } }
  for _, g in ipairs(packs.gens) do
    local list = {}
    for _, sp in ipairs(packs[g][tier]) do table.insert(list, sp) end
    if #list < 4 and tier > 1 then for _, sp in ipairs(packs[g][tier - 1]) do table.insert(list, sp) end end
    if #list < 4 and tier < 4 then for _, sp in ipairs(packs[g][tier + 1]) do table.insert(list, sp) end end
    if #list > 0 then table.insert(groups, { w = 1, gen = g, list = list }) end
  end
  local total = 0
  for _, g in ipairs(groups) do total += g.w end
  local team, species, items = {}, {}, {}
  local function take(s)
    if s == nil or species[s.species] or items[s.item] then return false end
    species[s.species], items[s.item] = true, true
    table.insert(team, { species = s.species, level = 50, item = s.item, moves = s.moves, nature = s.nature, ivs = ivs, evs = s.evs })
    return true
  end
  local tries = 0
  while #team < team_size() and tries < 200 do
    local k, g = r(total), groups[1]
    for _, x in ipairs(groups) do
      if k <= x.w then g = x; break end
      k -= x.w
    end
    if g.gen == nil then take(pool[r(#pool)]) else take(made_set(g.list[r(#g.list)])) end
    tries += 1
  end
  local names, gens = {}, {}
  for _, m in ipairs(team) do
    table.insert(names, name_of("species", m.species) or tostring(m.species))
    table.insert(gens, tostring(packs.of[m.species] and packs.of[m.species].gen or 3))
  end
  log("tower: battle", n, "round", round, "tier", tier, "trainer", trainer, "team", table.concat(names, " "), "ivs", ivs,
      #packs.gens > 0 and ("generations " .. table.concat(gens, " ")) or "")
  return trainer, team
end

-- ---------------------------------------------------------------- the player's team ------------------------------------------------
local function by_slot(slot)
  for _, p in ipairs(party()) do if p.slot == slot then return p end end
  return nil
end

local function is_rental() return this_mode().rental == true end
local function is_double() return this_mode().double == true end

-- The boxes of rentals for a challenge seed (1.2.0): the game's own Pokemon in two boxes "RENTAL" (RENTAL_OFFER sets of the RENTAL_TIERS
-- pools), then one box of 30 for each new generation the playthrough has ("GEN 4" .. "GEN 7": its Pokemon of every tier); no two of one kind
-- in all the boxes. Answers the boxes in order: { name = "RENTAL", sets = { resolved sets... } }. Same seed = same boxes. Its own random
-- stream (the teams and trainers keep theirs).
local RENTAL_PACK_BOX = 30
local function rental_offer(seed)
  build_pools()
  local pool = {}
  for _, s in ipairs(RENTAL_POOL) do table.insert(pool, s) end
  local r = rng(seed * 29 + 7)
  local function shuffle(list)
    for k = #list, 2, -1 do
      local m = r(k)
      list[k], list[m] = list[m], list[k]
    end
  end
  shuffle(pool)
  local own, species = {}, {}
  for _, s in ipairs(pool) do   -- every kind once (the first set of a kind in the shuffled order)
    if #own >= RENTAL_OFFER then break end
    if not species[s.species] then species[s.species] = true; table.insert(own, s) end
  end
  local boxes = { { name = RENTAL_BOX_NAME, sets = own } }
  local packs = scan_packs()
  for _, g in ipairs(packs.gens) do
    local list = {}
    for t = 1, 4 do for _, sp in ipairs(packs[g][t]) do table.insert(list, sp) end end
    table.sort(list)
    shuffle(list)
    local sets = {}
    for _, sp in ipairs(list) do
      if #sets >= RENTAL_PACK_BOX then break end
      if not species[sp] then
        local s = made_set(sp)
        if s ~= nil then species[sp] = true; table.insert(sets, s) end
      end
    end
    if #sets > 0 then table.insert(boxes, { name = "GEN " .. g, sets = sets }) end
  end
  return boxes
end

-- A resolved set's level-50 rental member
local function set_member(r)
  return { species = r.species, level = 50, item = r.item, moves = r.moves, nature = r.nature, ivs = RENTAL_IVS, evs = r.evs }
end
-- A rental's level-50 member (SETS index i: the rentals of a challenge started before 1.2.0)
local function rental_member(i)
  local r = SETS[i] and resolve(SETS[i])
  if r == nil then return nil end
  return set_member(r)
end

-- The game's name of a species / move / item for a page. name_of gives the scripts' identifier (KING_S_ROCK, WILL_O_WISP): the game's
-- text with every space and mark made "_". Put back: "_S_" is "'S ", the hyphenated and dotted names by hand, any other "_" a space.
local MARKED = {
  WILL_O_WISP = "WILL-O-WISP", SAND_ATTACK = "SAND-ATTACK", DOUBLE_EDGE = "DOUBLE-EDGE", MUD_SLAP = "MUD-SLAP", LOCK_ON = "LOCK-ON",
  SELF_DESTRUCT = "SELF-DESTRUCT", SOFT_BOILED = "SOFT-BOILED", U_TURN = "U-TURN", X_SCISSOR = "X-SCISSOR", V_CREATE = "V-CREATE",
  HO_OH = "HO-OH", FARFETCH_D = "FARFETCH'D", MR_MIME = "MR. MIME", MIME_JR = "MIME JR.", PORYGON_Z = "PORYGON-Z", KOMMO_O = "KOMMO-O",
  JANGMO_O = "JANGMO-O", HAKAMO_O = "HAKAMO-O", TYPE_NULL = "TYPE: NULL",
}
local function shown(kind, id)
  local n = name_of(kind, id)
  if n == nil then return "?" end
  if MARKED[n] ~= nil then return MARKED[n] end
  -- (mod scripts have string.sub / len, no gsub)
  local out, i, len = {}, 1, string.len(n)
  while i <= len do
    local c = string.sub(n, i, i)
    if c == "_" and string.sub(n, i + 1, i + 1) == "S" and (i + 2 > len or string.sub(n, i + 2, i + 2) == "_") then
      table.insert(out, "'S")
      i += 2
    else
      table.insert(out, c == "_" and " " or c)
      i += 1
    end
  end
  return table.concat(out)
end

-- "A", "A and B", "A, B and C", "A, B, C and D"
local function and_list(names)
  if #names <= 1 then return names[1] or "" end
  local head = {}
  for i = 1, #names - 1 do table.insert(head, names[i]) end
  return table.concat(head, ", ") .. " and " .. names[#names]
end
local NUMBER_WORDS = { "one", "two", "three", "four", "five", "six" }
local function words(n) return NUMBER_WORDS[n] or tostring(n) end

-- ---------------------------------------------------------------- the challenge's own team -----------------------------------------
-- (tester, 2026-12-06) A challenge keeps a COPY of its team: member records in the saved numbers t1_.. t4_ (species, four moves, item,
-- nature, ability, friendship, six IVs, six EVs, "own" = 1 for one of the player's, 0 for a rental or one borrowed from a beaten trainer). They are
-- written when the challenge starts (the ones the player marked in the PC: own ones, or rentals from the box of rentals) and when a swap after a
-- win changes one. The battles fight with level-50 copies made from them (lend_team). The real party and PC boxes are never read again and never
-- changed: whatever happens (quit, reset, crash, a save at any point) nothing is gained and nothing is lost. A swapped-out Pokemon simply stays
-- where it always was; a borrowed one only ever exists as these numbers and is gone when the challenge ends.
local function six(v, default)
  if type(v) == "table" then return { v[1] or default, v[2] or default, v[3] or default, v[4] or default, v[5] or default, v[6] or default } end
  local n = v or default
  return { n, n, n, n, n, n }
end

local function team_put(k, m, own)
  local p = "t" .. k .. "_"
  value_set(p .. "sp", m.species)
  for i = 1, 4 do value_set(p .. "m" .. i, m.moves[i] or 0) end
  value_set(p .. "it", m.item or 0)
  value_set(p .. "na", m.nature or 0)
  value_set(p .. "ab", m.ability == nil and -1 or m.ability)
  value_set(p .. "fr", m.friendship == nil and -1 or m.friendship)
  local ivs, evs = six(m.ivs, 15), six(m.evs, 0)
  for i = 1, 6 do
    value_set(p .. "iv" .. i, ivs[i])
    value_set(p .. "ev" .. i, evs[i])
  end
  value_set(p .. "own", own and 1 or 0)
end

local function team_get(k)
  local p = "t" .. k .. "_"
  local species = value_get(p .. "sp")
  if species == 0 then return nil end
  local moves = {}
  for i = 1, 4 do
    local mv = value_get(p .. "m" .. i)
    if mv ~= 0 then table.insert(moves, mv) end
  end
  local m = { species = species, level = 50, moves = moves, nature = value_get(p .. "na"), ivs = {}, evs = {} }
  if value_get(p .. "it") ~= 0 then m.item = value_get(p .. "it") end
  if value_get(p .. "ab") >= 0 then m.ability = value_get(p .. "ab") end
  if value_get(p .. "fr") >= 0 then m.friendship = value_get(p .. "fr") end
  for i = 1, 6 do
    m.ivs[i] = value_get(p .. "iv" .. i)
    m.evs[i] = value_get(p .. "ev" .. i)
  end
  return m
end

-- A party / PC member as a member record (its own moves, item, nature, ability, IVs and EVs; the level is the tower's 50)
local function member_of(p)
  return { species = p.species, item = p.item ~= 0 and p.item or nil, moves = p.moves, nature = p.nature, ability = p.ability,
           friendship = p.friendship, ivs = p.ivs, evs = p.evs }
end

-- A challenge from before the team copies (pick slots / rental numbers in the save): its team, copied once into t1_.. t3_.
local function migrate_team()
  for i = 1, 3 do
    local m
    if is_rental() then
      m = rental_member(value_get("rent" .. i))
    else
      local p = by_slot(value_get("pick" .. i))
      if p ~= nil and p.species == value_get("pick_species" .. i) and p.egg == 0 and p.shadow == 0 then m = member_of(p) end
    end
    if m == nil then return false end
    team_put(i, m, not is_rental())
  end
  value_set("team_v", 1)
  log("tower: the challenge's team copied from the older save's picks")
  return true
end

-- The challenge's team as level-50 members for lend_team (nil: no team kept, the challenge cannot go on)
local function own_team()
  if value_get("team_v") ~= 1 and not migrate_team() then return nil end
  local team = {}
  for k = 1, team_size() do
    local m = team_get(k)
    if m == nil then return nil end
    table.insert(team, m)
  end
  return team
end

local function team_names()
  local names = {}
  for k = 1, team_size() do table.insert(names, shown("species", value_get("t" .. k .. "_sp"))) end
  return names
end
local function team_line() return and_list(team_names()) end

-- ---------------------------------------------------------------- state -----------------------------------------------------------
-- Saved numbers (with the save, in the playthrough's setup file): active (0/1), mode, streak, seed, the team t1_.. t4_ (team_v = 1),
-- swaps (trades made in this challenge), in_battle (1 while a battle runs: a reset then counts it as lost); per mode m: best_<m>, last_<m>
-- (the streak of the last challenge of that mode), wins_<m>, bp_<m> (Battle Points earned in it); in all: wins, rounds.
-- (pick1-3 + pick_species1-3, rent1-3: the team of challenges started before the team copies; read once by migrate_team.)
local go = 0          -- where the room script sends the hero after the desk / a battle (0 stay, 1 waiting room, 2 lobby, 3 the PC (desk))
local want_save = false
local offer = {}      -- the boxes of rentals: (box - 1) * 30 + place -> the resolved set shown there
local offer_boxes = {} -- the same by box: { name, sets } (rental_offer)
local picks = {}      -- the ones chosen in the PC: { box, place, species, item, member } (not saved: a reset starts the choice again)

local function end_challenge(why)
  value_set("last_" .. value_get("mode"), value_get("streak"))
  value_set("active", 0)
  value_set("in_battle", 0)
  log("tower: challenge ended (" .. why .. "), streak", value_get("streak"))
end

local function record_win()
  local streak = value_add("streak", 1)
  local mode = value_get("mode")
  value_add("wins", 1)
  value_add("wins_" .. mode, 1)
  local key = "best_" .. mode
  if streak > value_get(key) then value_set(key, streak) end
  local bonus = 0
  if streak % 7 == 0 then
    bonus = BP_PER_ROUND
    currency_add("bp", bonus)
    value_add("bp_" .. mode, bonus)
    value_add("rounds", 1)
  end
  return streak, bonus
end

-- WHEN IT OPENS (easy to change): the story step from which the tower's place shows on the world map. 960 = the grand master of Cipher is
-- beaten (the end of the story; dev menu "Story"). 0 = open from the start. When it opens, a P*DA mail invites the player.
local TOWER_OPENS_AT = 960

local function check_open()
  if flag("tower_open") ~= 0 then return end
  if mail_received("invitation") then set_flag("tower_open", 1); return end   -- (opened before: the mail is in the save)
  if TOWER_OPENS_AT ~= 0 and flag("STORY_PROGRESS") < TOWER_OPENS_AT then return end
  set_flag("tower_open", 1)
  log("tower: the Battle Tower opens (story " .. flag("STORY_PROGRESS") .. ")")
  send_mail("invitation")
end

on_flag_changed(function(f, old, new)
  if f == FLAG.STORY_PROGRESS then check_open() end
end)

-- a battle that was running when the game was reset or closed counts as lost (the save before it says "in battle")
on_room_ready(function(floor, mode)
  check_open()
  if mode == 3 and value_get("active") == 1 and value_get("in_battle") == 1 then
    end_challenge("not finished before a reset")
    notice("Battle Tower: the battle was not finished. It counts as a loss.")
  end
end)

-- ---------------------------------------------------------------- the desk ----------------------------------------------------------
-- The pages' words: whole sentences; the port fills the game's windows with them sentence by sentence (a "\n\n" starts a new window).
story_function("tower_desk", function()
  go, want_save = 0, false
  local first = value_get("active") == 1 and "Continue the challenge" or "Start a challenge"
  mod_page{ title = "Battle Tower", text = "What would you like to do?", choices = { first, "Records", "Rules", "Never mind" }, on_choice = "tower_desk_answer" }
end)

story_function("tower_desk_answer", function(index)
  if index == 1 then
    if value_get("active") == 1 then
      if own_team() == nil then
        end_challenge("team changed")
        mod_page{ title = "Battle Tower", text = "I'm sorry, but your entry could not be found. That challenge has ended." }
        return
      end
      log("tower: welcome back, streak " .. value_get("streak") .. ", team " .. team_line() .. ", trades " .. value_get("swaps"))
      mod_page{ title = "Battle Tower", text = "Welcome back! Your " .. this_mode().name .. " streak is " .. value_get("streak") .. ". Your team: " .. team_line() ..
                ". The game will be saved before you go in. Is that all right?", choices = { "Yes", "No" }, on_choice = "tower_save_ok" }
      return
    end
    mod_page{ title = "Battle Tower", text = "Which challenge would you like to take?", choices = { "Singles", "Doubles", "Never mind" }, on_choice = "tower_kind" }
  elseif index == 2 then
    local best, last = {}, {}
    for _, m in ipairs(MODES) do
      table.insert(best, m.name .. " " .. value_get("best_" .. m.id))
      table.insert(last, m.name .. " " .. value_get("last_" .. m.id))
    end
    local now = value_get("active") == 1 and ("You are on a " .. this_mode().name .. " challenge with a streak of " .. value_get("streak") .. ".") or "You have no challenge in progress."
    mod_page{ title = "Records", text = "Best streaks: " .. table.concat(best, ", ") .. ". Last streaks: " .. table.concat(last, ", ") .. ". " .. now ..
              " Wins in all: " .. value_get("wins") .. ". Battle Points: " .. currency_get("bp") .. "." }
  elseif index == 3 then
    mod_page{ title = "Rules", text = "In Singles, three Pokémon enter and fight one at a time. In Doubles, four enter and two fight side by side. " ..
              "All of them fight at level 50. " ..
              "Use your own Pokémon or rentals from the Tower's PC. No two may be of the same kind or hold the same item. " ..
              "Items from the bag can't be used. " ..
              "After each win, you may trade one of yours for one of your opponent's for that challenge. " ..
              "Seven wins in a row earn " .. BP_PER_ROUND .. " Battle Points!" }
  end
end)

-- Singles / Doubles, then own Pokemon / rentals
local kind_double = false
story_function("tower_kind", function(index)
  if index ~= 1 and index ~= 2 then return end
  kind_double = index == 2
  mod_page{ title = "Battle Tower", text = (kind_double and "Doubles! " or "Singles! ") .. "Will you use your own Pokémon or rentals?",
            choices = { "My own Pokémon", "Rentals", "Never mind" }, on_choice = "tower_mode" }
end)

story_function("tower_mode", function(index)
  if index ~= 1 and index ~= 2 then return end
  local id = (kind_double and 3 or 1) + (index == 2 and 1 or 0)
  value_set("mode", id)
  picks = {}
  local n = words(team_size())
  if is_rental() then
    -- the challenge's seed is drawn now, so the box of rentals is the challenge's own (same save, same box)
    value_set("seed", random_int(1, 2000000000))
    offer_boxes = rental_offer(value_get("seed"))
    offer = {}
    local at, count, gens = 0, 0, {}
    for _, b in ipairs(offer_boxes) do
      at = (at + 29) // 30 * 30   -- (each name starts a box of its own: rental_box does the same)
      local names = {}
      for k, s in ipairs(b.sets) do
        offer[at + k] = s
        table.insert(names, name_of("species", s.species) or tostring(s.species))
      end
      at += #b.sets
      count += #b.sets
      if b.name ~= RENTAL_BOX_NAME then table.insert(gens, b.name) end
      for k = 1, #names, 15 do   -- (fifteen a line: a log line has a limit, and a call 16 lines)
        log("tower: rentals offered in " .. b.name .. " (seed " .. value_get("seed") .. ") " .. k .. "-" .. math.min(#names, k + 14) .. " of " .. #b.sets .. ":",
            table.concat(names, " ", k, math.min(#names, k + 14)))
      end
    end
    local where = "The Tower's rentals are in two boxes of the PC."
    if #gens > 0 then
      local words_g = {}
      for _, g in ipairs(gens) do table.insert(words_g, "Gen " .. string.sub(g, 5)) end
      where = "The Tower's rentals are in the PC: two boxes of this region's Pokémon, and a box each of " .. and_list(words_g) .. " Pokémon."
    end
    mod_page{ title = "Battle Tower", text = where .. " Please choose " .. n .. " to borrow. " ..
              "Press A on a Pokémon to mark it, L and R to change the box, and B when you are done.", on_choice = "tower_open_pc" }
    return
  end
  -- (Design note: pick the team right inside the PC's box screen.) The game's own PC opens straight on its Pokemon screen (the desk's script
  -- pushes it); A on a Pokemon marks it, A again takes the mark off, nothing moves; when the PC is left, tower_team looks at what was chosen.
  mod_page{ title = "Battle Tower", text = "Please choose " .. n .. " of your Pokémon in the PC. " ..
            "Press A on a Pokémon to mark it, and B when you are done.", on_choice = "tower_open_pc" }
end)

story_function("tower_open_pc", function(index)
  if index == 0 then return end
  go = 3
  log("tower: the PC opens for the team")
end)

-- The PC screen's chooser (pc_pick): shown with the marks of what is chosen so far. `straight` only the first time after a page (the next PC the
-- player opens starts on the Pokemon screen); changing the marks from inside the PC must not ask for that again. details: the item and moves of
-- the Pokemon under the cursor show in the screen's own info box.
local function pick_show(note, straight)
  local marks = {}
  for i, k in ipairs(picks) do table.insert(marks, { box = k.box, place = k.place, text = tostring(i), mark = "normal" }) end
  local header = is_rental() and ("Borrow " .. team_size() .. " POKéMON (" .. this_mode().name .. ")") or ("Choose " .. team_size() .. " POKéMON (" .. this_mode().name .. ")")
  pc_pick{ on_choose = "tower_pc_choose", header = header, count = #picks, of = team_size(), marks = marks, straight = straight == true,
           details = true, note = note or "A marks a Pokemon. A again takes the mark off." }
end

-- A on a Pokemon in the PC (box 0 = the party, 1.. = the boxes). 1 = taken (the game's "decide" sound), 0 = not allowed (its "can't" sound, the note says why).
story_function("tower_pc_choose", function(box, place)
  for i, k in ipairs(picks) do
    if k.box == box and k.place == place then
      table.remove(picks, i)
      log("tower: PC pick box " .. box .. " place " .. place .. ": taken off (" .. #picks .. " of " .. team_size() .. ")")
      pick_show("Taken off.")
      return 1
    end
  end
  local function no(why) log("tower: PC pick box " .. box .. " place " .. place .. " refused: " .. why); pick_show(why); return 0 end
  local p, member
  if is_rental() then
    if box == 0 then return no("Your own Pokemon stay out of a Rental challenge. Choose from the box.") end
    local s = offer[(box - 1) * 30 + place]
    member = s and set_member(s)
    if member == nil then return 0 end
    p = { species = member.species, item = member.item or 0, egg = 0, shadow = 0, moves = member.moves }
  else
    p = pc_pokemon(box, place)
    if p == nil then return 0 end
    member = member_of(p)
  end
  if #picks >= team_size() then return no(words(team_size()) .. " are chosen. Press A on one of them to take it off.") end
  if p.egg ~= 0 then return no("An Egg cannot enter the Battle Tower.") end
  if p.shadow ~= 0 then return no("A Shadow Pokemon cannot enter the Battle Tower.") end
  if #p.moves == 0 then return no("It has no moves to fight with.") end
  for _, k in ipairs(picks) do
    if k.species == p.species then return no("No two of the same kind of Pokemon.") end
    if p.item ~= 0 and k.item == p.item then return no("No two holding the same item.") end
  end
  table.insert(picks, { box = box, place = place, species = p.species, item = p.item, member = member })
  log("tower: PC pick box " .. box .. " place " .. place .. ": " .. shown("species", p.species) .. " (" .. #picks .. " of " .. team_size() .. ")")
  if #picks == team_size() then pick_show("All " .. words(team_size()) .. " are chosen. Press B when you are done.") else pick_show("Chosen.") end
  return 1
end)

-- After the PC (the desk's script calls it when the PC has closed): what was chosen, checked, and the question. (pc_pick(false) also puts the
-- player's own boxes back after a box of rentals.)
story_function("tower_team", function()
  go, want_save = 0, false
  pc_pick(false)
  if not is_rental() then
    -- (nothing moves in the PC, so these are still where they were; a look anyway: one that is gone ends the choice)
    for _, k in ipairs(picks) do
      local p = pc_pokemon(k.box, k.place)
      if p == nil or p.species ~= k.species then picks = {}; break end
    end
  end
  local n = team_size()
  if #picks < n then
    mod_page{ title = "Battle Tower", text = "You have chosen " .. #picks .. " of the " .. words(n) .. " Pokémon you need.",
              choices = { "Use the PC again", "Never mind" }, on_choice = "tower_team_retry" }
    return
  end
  local names = {}
  for k = 1, n do table.insert(names, shown("species", picks[k].species)) end
  log("tower: team from the PC: " .. table.concat(names, " Lv50 / ") .. " Lv50" .. (is_rental() and " (rentals)" or ""))
  mod_page{ title = "Battle Tower", text = and_list(names) .. (is_rental() and " are your rentals. They" or " will") ..
            (is_rental() and " fight at level 50." or " enter at level 50.") .. " The game will be saved before you go in. Is that all right?",
            choices = { "Yes", "Choose again", "No" }, on_choice = "tower_team_answer" }
end)

story_function("tower_team_retry", function(index)
  if index == 1 then go = 3 else picks = {} end
end)

story_function("tower_team_answer", function(index)
  if index == 2 then go = 3; return end
  if index ~= 1 then picks = {}; return end
  for k = 1, 4 do value_set("t" .. k .. "_sp", 0) end
  for k = 1, team_size() do team_put(k, picks[k].member, not is_rental()) end
  picks = {}
  value_set("team_v", 1)
  if not is_rental() then value_set("seed", random_int(1, 2000000000)) end   -- (a rental challenge drew its seed for the box)
  value_set("active", 1)
  value_set("streak", 0)
  value_set("swaps", 0)
  value_set("in_battle", 0)
  log("tower: challenge started, mode", value_get("mode"), "seed", value_get("seed"), "team", team_line())
  go, want_save = 1, true
end)

story_function("tower_save_ok", function(index)
  if index == 1 then go, want_save = 1, true end
end)

-- after the desk's pages: save when asked, then tell the room script where to go
story_function("tower_desk_go", function()
  if want_save then
    local r = save_game()
    log("tower: save before going in:", r.status)
  end
  local g = go
  go, want_save = 0, false
  if g == 3 then   -- (the PC the room script opens now is the chooser; for rentals it holds the box of rentals)
    if is_rental() then
      -- (ten at a time: a table handed to the game holds at most 400 entries; each call adds after the ones already in the box)
      -- (one name a group: the game's own Pokemon in "RENTAL 1" / "RENTAL 2", each generation of the packs in a box of its own, "GEN 4"...)
      local ok = true
      for _, b in ipairs(offer_boxes) do
        for from = 1, #b.sets, 10 do
          local members = {}
          for k = from, math.min(#b.sets, from + 9) do table.insert(members, set_member(b.sets[k])) end
          ok = ok and rental_box(members, b.name)
        end
      end
      if not ok then
        rental_box(false)
        mod_page{ title = "Battle Tower", text = "I'm sorry, but the rentals are not ready. Please try again." }
        return 0
      end
    end
    pick_show(nil, true)
  end
  return g
end)

-- ---------------------------------------------------------------- the battle hall ---------------------------------------------------
local pending = nil   -- the battle row this challenge started
-- the hall's stairs (battle_tower.py --climb stairs): open after a win and "Continue" until the hero climbs them or the next battle starts.
-- Not saved: after a reset the hero starts in the waiting room anyway.
local stairs_open = false

-- The battle hall's script asks which person to show (1 .. #LOOKS) when the room is set up: the look of the next battle.
story_function("tower_look", function()
  if value_get("active") ~= 1 then return 1 end
  local look = pick_trainer(value_get("streak") + 1)
  return look
end)

-- A trainer's battle row: "tb_..." for Singles, its Doubles copy "tbd_..." (data/tower_battles.json: the same trainer, two Pokemon a side)
local function battle_row(trainer)
  if not is_double() then return trainer end
  return "tbd_" .. string.sub(trainer, 4)
end

story_function("tower_battle", function()
  pending = nil
  stairs_open = false
  if value_get("active") ~= 1 then
    mod_page{ title = "Battle Tower", text = "Please register at the front desk in the lobby first." }
    return 0
  end
  local mine = own_team()
  if mine == nil then
    end_challenge("team changed")
    mod_page{ title = "Battle Tower", text = "I'm sorry, but your team could not be found. The challenge has ended." }
    go = 2
    return 0
  end
  local n = value_get("streak") + 1
  local trainer, foe = foe_for(n)
  local row = battle_row(trainer)
  if not set_trainer_team(1, foe) or not lend_team(mine) then
    log("tower: the teams were refused (see the lines above)")
    return 0
  end
  value_set("in_battle", 1)
  local r = save_game()
  log("tower: save before battle", n, ":", r.status)
  pending = battle_id(row)
  log("tower: battle row", row, is_double() and "(doubles)" or "(singles)")
  start_battle(row)
  return n
end)

-- After a win (tester, 2026-12-06): the offer to trade one of the team for one of the beaten trainer's Pokemon, for this challenge only.
-- The borrowed one fights as the trainer's own set (moves, item, nature, IVs, EVs) at level 50; the one given stays where it always was.
local beaten = nil      -- the beaten trainer's team (member records), for the trade pages
local trade_take = 0    -- which of them the player asked for

local function next_step_page()
  mod_page{ title = "Battle Tower", text = "What would you like to do next?", choices = { "Continue", "Save and quit", "Give up" },
            cancel = false, on_choice = "tower_after_choice" }
end

story_function("tower_after", function()
  go, want_save = 0, false
  if pending == nil then return 0 end
  local res = battle_result()
  if res.battle ~= pending then return 0 end
  pending = nil
  value_set("in_battle", 0)
  if res.won == 1 then
    local streak, bonus = record_win()
    local text = "Congratulations! You won. Your streak is now " .. streak .. "."
    if BOSSES[streak] ~= nil then text = "Congratulations! You beat the Tower's boss. Your streak is now " .. streak .. "." end
    if bonus > 0 then text = text .. " That's seven wins in a row! Here are " .. bonus .. " Battle Points." end
    local left = 7 - streak % 7
    if left < 7 then
      text = text .. " " .. left .. (left == 1 and " more win" or " more wins") .. " for Battle Points."
      log("tower: wins until payout", left)
    end
    local _, foe = foe_for(streak)
    beaten = foe
    mod_page{ title = "Battle Tower", text = text, cancel = false, on_choice = "tower_trade_ask" }
  else
    local streak = value_get("streak")
    end_challenge("lost")
    mod_page{ title = "Battle Tower", text = "Your challenge is over. You won " .. streak .. " battle" .. (streak == 1 and "" or "s") .. " in a row. Well done!" }
    go, want_save = 2, true
  end
  return 1
end)

local function ask_trade()
  if beaten == nil or #beaten == 0 then next_step_page(); return end
  local names, notes = {}, {}
  for _, m in ipairs(beaten) do
    local moves = {}
    for _, id in ipairs(m.moves) do
      if id > 0 then table.insert(moves, shown("move", id)) end
    end
    local held = (m.item or 0) > 0 and shown("item", m.item) or "No held item"
    table.insert(names, shown("species", m.species))
    table.insert(notes, held .. "\n" .. table.concat(moves, " / "))
  end
  log("tower: trade previews", #notes)
  table.insert(names, "No, thank you")
  table.insert(notes, "Keep your team. Any trades last only for this challenge.")
  mod_page{ title = "Battle Tower", text = "Trade for this challenge only?",
            choices = names, notes = notes, on_choice = "tower_trade_take" }
end
story_function("tower_trade_ask", ask_trade)

story_function("tower_trade_take", function(index)
  if beaten == nil or index < 1 or index > #beaten then next_step_page(); return end
  trade_take = index
  local names = team_names()
  table.insert(names, "Never mind")
  mod_page{ title = "Battle Tower", text = "Which of yours will you trade for " .. shown("species", beaten[index].species) .. "?",
            choices = names, on_choice = "tower_trade_give" }
end)

story_function("tower_trade_give", function(index)
  if beaten == nil then next_step_page(); return end
  if index < 1 or index > team_size() then ask_trade(); return end   -- "Never mind": back to the question
  local new = beaten[trade_take]
  for k = 1, team_size() do
    if k ~= index then
      local m = team_get(k)
      if m.species == new.species then
        mod_page{ title = "Battle Tower", text = "Your team would have two of the same kind. Please choose another.", on_choice = "tower_trade_ask" }
        return
      end
      if new.item ~= nil and m.item == new.item then
        mod_page{ title = "Battle Tower", text = "Your team would have two holding the same item. Please choose another.", on_choice = "tower_trade_ask" }
        return
      end
    end
  end
  local old = shown("species", value_get("t" .. index .. "_sp"))
  local was_own = value_get("t" .. index .. "_own") == 1
  team_put(index, new, false)
  value_add("swaps", 1)
  log("tower: trade after battle " .. value_get("streak") .. ": " .. old .. " out, " .. shown("species", new.species) .. " in; team " .. team_line())
  local where = was_own and (old .. " will be waiting for you when the challenge ends.") or (old .. " goes back to the Tower.")
  mod_page{ title = "Battle Tower", text = shown("species", new.species) .. " joined your team! " .. where, cancel = false, on_choice = "tower_trade_done" }
end)

story_function("tower_trade_done", function()
  beaten = nil
  next_step_page()
end)

story_function("tower_after_choice", function(index)
  if index == 1 then
    go = 1
    stairs_open = true
  elseif index == 2 then
    go, want_save = 2, true
    log("tower: save and quit, streak", value_get("streak"))
  else
    end_challenge("gave up")
    go, want_save = 2, true
  end
end)

story_function("tower_finish", function()
  if want_save then
    local r = save_game()
    log("tower: save:", r.status)
  end
  local g = go
  go, want_save = 0, false
  return g
end)

-- ---------------------------------------------------------------- the old man's prize (the lobby's hooh_man) -----------------------
-- Before the player's best streak reaches HOOH_STREAK he promises a special prize; then he gives a shiny HO-OH (level 70, as the game's
-- own Mt. Battle HO-OH), into the party or, when it is full, the PC (the game's own gift: give_pokemon). Once per save: the saved value
-- hooh_given. Answers for the room script: tower_hooh_state 0 = not yet, 1 = give it now, 2 = given; tower_hooh_give 1 = party, 2 = PC,
-- 3 = no room anywhere (nothing given; he asks again next time).
local HOOH_STREAK = 100
local function best_streak()
  local best = 0
  for _, m in ipairs(MODES) do best = math.max(best, value_get("best_" .. m.id)) end
  return best
end
story_function("tower_hooh_state", function()
  if value_get("hooh_given") == 1 then return 2 end
  if best_streak() >= HOOH_STREAK then return 1 end
  return 0
end)
story_function("tower_hooh_give", function()
  if value_get("hooh_given") == 1 then return 3 end
  local hooh = find("species", "HO-OH") or 250
  local g = give_pokemon(hooh, 70, nil, nil, nil, nil, false, true)
  log("tower: the old man's prize: HO-OH", g.status, "shiny", tostring(g.shiny), "best streak", best_streak())
  if g.status == "party" or g.status == "pc" then
    value_set("hooh_given", 1)
    return g.status == "party" and 1 or 2
  end
  return 3
end)

-- ---------------------------------------------------------------- going up a floor (battle_tower.py --climb stairs) ----------------
-- The hall's hero_main asks tower_stairs when the hero steps onto the staircase (1 = up he goes, 0 = not yet: the referee says so); the
-- opponent's talk asks it too (1 = he only says the way is open). tower_climbing as the hero sets off up the stairs; the waiting room's
-- hero_main asks tower_arrived (1 once) and then walks him off the landing. Not saved: a reset arrives plainly.
story_function("tower_stairs", function()
  if stairs_open and value_get("active") == 1 then return 1 end
  return 0
end)
local climbing = false
story_function("tower_climbing", function()
  stairs_open = false
  climbing = true
  log("tower: going up a floor, streak", value_get("streak"))
  return 1
end)
-- the floor's name as the hero comes up (place_name: the game's own window at the top left, the name in gold, coming in as its menus do
-- and fading out after 3 seconds; "plate", "window" or "band"; 20 game frames after the room appears, once its fade-in is over)
local FLOOR_NAME_STYLE = "window"
story_function("tower_arrived", function()
  if not climbing then return 0 end
  climbing = false
  local floor = value_get("streak") + 1
  log("tower: arrived on the next floor", floor)
  if place_name ~= nil then place_name("BATTLE TOWER", "FLOOR " .. floor, FLOOR_NAME_STYLE, 3, 20) end   -- (a game from before place_name: none)
  return 1
end)

-- ---------------------------------------------------------------- the waiting room and the prize counter ----------------------------
story_function("tower_attendant", function()
  if value_get("active") == 1 then
    local n = value_get("streak") + 1
    local next = "Your next battle is battle " .. ((n - 1) % 7 + 1) .. " of 7."
    if BOSSES[n] ~= nil then
      next = "Battle " .. n .. " is next. The Tower's boss is waiting for you!"
    elseif n % 7 == 0 then
      next = "Battle 7 of 7 is next. This Trainer is one of the Tower's best."
    end
    mod_page{ title = "Battle Tower", text = next .. " Your " .. this_mode().name .. " streak is " .. value_get("streak") .. ". Your team: " .. team_line() ..
              ", all rested. Go through the gate when you are ready." }
  end
end)

-- the wish list (0.9.0). Items of the Gen 4 pack (Choice Specs, Choice Scarf, Focus Sash, Expert Belt, Life Orb) and of the Gen 5-7 pack
-- (Assault Vest, Weakness Policy, Ability Capsule) are only offered when the pack has them: find() answers nil for a missing item.
local PRIZES = {
  { "HP Up", 2, "Raises the base HP of one Pokemon." }, { "Protein", 2, "Raises the base Attack of one Pokemon." },
  { "Iron", 2, "Raises the base Defense of one Pokemon." }, { "Calcium", 2, "Raises the base Sp. Atk of one Pokemon." },
  { "Zinc", 2, "Raises the base Sp. Def of one Pokemon." }, { "Carbos", 2, "Raises the base Speed of one Pokemon." },
  { "PP Up", 2, "Raises the most PP of one move." }, { "Lum Berry", 2, "A held Berry that cures any status problem once." },
  { "Quick Claw", 3, "A held item that sometimes lets the holder move first." },
  { "Scope Lens", 3, "A held item that raises the chance of critical hits." },
  { "King's Rock", 3, "A held item that may make the foe flinch when hit." },
  { "Bright Powder", 3, "A held item that makes the foe's moves miss more often." },
  { "Focus Band", 3, "A held item that may let the holder hang on with 1 HP." },
  { "Shell Bell", 3, "A held item that restores HP from the damage the holder deals." },
  { "Rare Candy", 3, "Raises the level of one Pokemon by one." },
  { "Leftovers", 4, "A held item that restores a little HP every turn." },
  { "Choice Band", 4, "A held item that powers up physical moves, but only one move can be used." },
  { "Choice Specs", 4, "A held item that powers up special moves, but only one move can be used." },
  { "Choice Scarf", 4, "A held item that raises Speed, but only one move can be used." },
  { "Focus Sash", 4, "From full HP, the holder survives one hit that would knock it out." },
  { "Expert Belt", 4, "A held item that powers up super effective moves." },
  { "Life Orb", 5, "Powers up moves, but the holder loses a little HP each hit." },
  { "Assault Vest", 5, "Raises Sp. Def, but only attacking moves can be used." },
  { "Weakness Policy", 5, "Sharply raises Attack and Sp. Atk when hit super effectively." },
  { "Ability Capsule", 6, "Switches a Pokemon's Ability to its other one." },
}
story_function("tower_prizes", function()
  local items = {}
  for _, p in ipairs(PRIZES) do
    local id = find("item", p[1])
    if id ~= nil then table.insert(items, { item = id, price = p[2], desc = p[3] }) end
  end
  -- (the port draws it as the game's bag: this title in the plate, the points window, each prize's own description from the game)
  mod_shop{ currency = "bp", title = "PRIZE COUNTER", items = items, on_choice = "tower_prizes_done" }
end)
story_function("tower_prizes_done", function(bought, last)
  log("tower: prizes bought", bought, "Battle Points left", currency_get("bp"))
end)

-- test helper (the checks give Battle Points with the dev menu: XD_DEV_ACTIONS "lua test_give_bp 10"); nothing in the game calls it
-- (tests) the sets of the packs' Pokemon, 15 a call from number k*15 of the list (dev action "lua test_sets <k>"): how they look, read in the log
story_function("test_sets", function(k)
  build_pools()
  local packs, all = scan_packs(), {}
  for _, g in ipairs(packs.gens) do for t = 1, 4 do for _, sp in ipairs(packs[g][t]) do table.insert(all, sp) end end end
  for i = k * 15 + 1, math.min(#all, k * 15 + 15) do
    local r = made_set(all[i])
    if r ~= nil then
      local mv = {}
      for _, m in ipairs(r.moves) do table.insert(mv, name_of("move", m) or tostring(m)) end
      log("tower: set", i, "gen", r.gen, "tier", r.tier, name_of("species", r.species), table.concat(mv, " "), "@", name_of("item", r.item) or "-",
          "nature", r.nature, r.hand and "(hand)" or "")
    end
  end
  return #all
end)

-- (tests) the trainers' teams of battles k*14+1 .. k*14+14 of this challenge (its seed): dev action "lua test_foes <k>"; read in the log
story_function("test_foes", function(k)
  for n = k * 14 + 1, k * 14 + 14 do foe_for(n) end
end)

story_function("test_give_bp", function(n)
  currency_add("bp", n)
  log("tower: test: Battle Points now", currency_get("bp"))
end)
