-- The Safari Zone (tools/story/examples/safari_zone.py; docs/modding/safari-zone.md). Everything here is the MOD's: the port gives the general calls
-- (safari_battle, money / pay, value_*, mod_page, on_step, position, random_int, species_info, send_mail, set_flag).
--
-- The visit:  the desk clerk in the lobby takes SAFARI_FEE, gives SAFARI_BALLS balls and SAFARI_STEPS steps, and sends you into the area.
--             In the area every step counts; in tall grass (or on the dark floor of the grotto) a step can start a battle (BALL / BAIT / ROCK / RUN).
--             Each biome has its own Pokemon, chosen by TYPE (built when the game starts from the game's live tables, so the Gen 4 / Gen 5-7 packs'
--             species join by themselves when they are on). The visit ends when the balls or the steps run out, or when you walk out.
-- Opening:    the Safari Zone's place on the world map is hidden (its flag "safari_open" is off) until Agate Village is open on the map (OPENS_WITH)
--             AND the hero is in Agate Village (OPENS_ON_FLOOR); then the flag is set and a P*DA mail invites the player to the grand opening.
-- The room scripts call:  lobby desk: lua "safari_desk" then lua "safari_desk_go" (answer 1 = go into the area); guide: lua "safari_rules";
--                         records keeper: lua "safari_records"; area (every frame, from hero_main): lua "safari_poll" (0 nothing, 1 a battle was
--                         queued, 2 the visit is over: go to the lobby)

local SAFARI_FEE, SAFARI_BALLS, SAFARI_STEPS = 500, 30, 600
-- TUNING: how often the tall grass starts a battle (round 12, tester: far too often). A "step" is what the game counts: 7 units walked. Chance in 100 per
-- step in tall grass, and the steps right after a battle in which nothing can appear (the main games do the same). With 10 and 2: one battle per
-- about 12 steps in grass (2 + 100 / 10). Round 17 (tester: still too common): 4 and 2 = about 27 steps. Test: `lua safari_dev_rate <percent>` (0 = none), tests/checks/safari_encounter_rate.txt measures it.
local RATE = 4
local GROTTO_RATE = 3                 -- ... per step on the grotto's dark floor
local GRACE_STEPS = 2                 -- steps after a battle (or a Pokemon met walking) with no chance
local grace = 0

-- The wild battle's backdrop per place (round 12, tester: not a beach for a meadow): a battle row of data/safari_battles.json each, the game's own battle
-- floors (chosen from pictures of 25 of them, a test run): meadow = Mt. Battle's green field, forest = Gateon's lawn with the tree line, lake =
-- the Oasis spot's beach (round 25, the owner: water Pokemon battle at the Oasis or Gateon; was the Cipher Lab's shore), desert = the Oasis spot, rocks = the Rock spot, volcano = the magma cave, ruins = the old arena (D7), shrine = the Relic
-- Stone's stone circle among trees. Round 24 (the owner: "they battle at Gateon Port"; a survey of 33 of the game's 66 battle floors, pictures in the
-- handoff safari090n): ice = the pine wood under a grey sky (S3_out, row 56; was Gateon Port's square, row 54), the frosty cave = the Cave Poke
-- Spot (row 59: the cave its room is made from), grotto = Agate's Relic Cave (row 15: rock and roots; was the Cave Poke Spot)
local BATTLE_OF = { meadow = "safari_wild_meadow", forest = "safari_wild_forest", lake = "safari_wild_lake", desert = "safari_wild_desert",
                    rocks = "safari_wild_rocks", volcano = "safari_wild_volcano", grotto = "safari_wild_grotto", ruins = "safari_wild_ruins",
                    shrine = "safari_wild_shrine", ice = "safari_wild_ice", icecave = "safari_wild_icecave" }

-- WHEN IT OPENS (easy to change): the game flag that shows Agate Village on the world map (the map's own row for Agate). Set it to another
-- flag number to open the Safari Zone at another point of the story, or to 0 to have it open from the start.
local OPENS_WITH = 994   -- 994 = Agate Village's place on the world map (the map's own row for Agate)
-- ... and the Safari Zone is announced (its place appears, the P*DA mail comes) when the hero is in this room number for the first time after that: 0x84 =
-- Agate Village itself, so the invitation arrives as you reach the village. 0 = at once, wherever you are.
local OPENS_ON_FLOOR = 0x84
local here = 0

-- LAYOUT BEGIN (written by make_recipes.py: do not edit by hand)
local PATCHES = {
  { name = "meadow_w", biome = "meadow", room = 1, box = { -65, -250, 5, -150 }, poly = { 4.5, -200, -0.7, -187.7, -7.8, -179.6, -12.5, -171.2, -18.4, -163.6, -26.2, -161.9, -33.8, -162.4, -42.6, -160.5, -52.5, -162.9, -56.9, -175.3, -54.4, -189.8, -52.9, -200, -55.8, -210.8, -56.1, -223.9, -50.1, -233.2, -42.2, -238.2, -34.3, -243, -25.6, -243.6, -18.8, -235.1, -14.9, -224.9, -8.7, -219.6, 0.7, -212.9 } },
  { name = "meadow_c", biome = "meadow", room = 1, box = { -35, -100, 40, -30 }, poly = { 32.6, -65, 29.1, -57.7, 27.2, -50.2, 22, -44, 14.3, -40.9, 6.8, -37.2, -2.5, -32.6, -12.7, -34, -17.7, -43.2, -18.5, -52.4, -22.4, -58.2, -28.9, -65, -29.9, -73.9, -24.5, -81.2, -18.3, -87.4, -11.3, -93.1, -2, -94.1, 6.3, -89.4, 12.9, -86.2, 22.5, -86.6, 33.3, -83.5, 36.6, -74.3 } },
  { name = "meadow_s", biome = "meadow", room = 1, box = { 30, 60, 110, 120 }, poly = { 100.1, 90, 100.7, 96.8, 96.2, 102.6, 90, 107.4, 84.4, 113.6, 75.6, 119, 64.8, 117.2, 57.9, 109.9, 53, 104.8, 44.4, 102.4, 35.9, 97.5, 34.5, 90, 37.7, 82.9, 41, 76, 47.1, 70.2, 57.1, 68.8, 66.2, 70.3, 74.1, 68.5, 85.1, 65.2, 95.9, 67.6, 99.5, 75.8, 98.8, 83.7 } },
  { name = "forest_n", biome = "forest", room = 1, box = { -265, -335, -150, -200 }, poly = { -161.5, -267.5, -165.2, -252.9, -168.7, -238.2, -172.5, -220.1, -184.3, -207.8, -200.7, -212.2, -212.9, -223.1, -223.9, -225.3, -239, -224.8, -251.4, -234.4, -255.1, -251.1, -255.8, -267.5, -255.7, -284.1, -248.1, -298.1, -234.3, -303.8, -223.5, -308.5, -214.1, -321.8, -199.5, -332.7, -184.7, -326, -177.3, -308.5, -172.1, -294.2, -164.6, -282.3 } },
  { name = "forest_w", biome = "forest", room = 1, box = { -265, -190, -200, -130 }, poly = { -207.4, -160, -205.7, -152.7, -206, -144.3, -213, -139.2, -222.6, -140, -229.5, -140.8, -236, -137.5, -244.6, -135.6, -251.6, -139.7, -255.5, -146.4, -259.1, -152.8, -260.7, -160, -256.8, -166.6, -250.8, -170.9, -247.9, -176.4, -244.7, -184.7, -237.1, -189.5, -228.4, -186.2, -222.4, -180.4, -216.7, -176.9, -210.7, -173, -207.9, -166.7 } },
  { name = "lake_w", biome = "lake", room = 1, box = { -8, -305, 22, -232 }, poly = { 20.8, -268.5, 20.9, -258.5, 17.5, -252.1, 13.5, -250.2, 11.2, -245.9, 8.8, -238.3, 5, -235.4, 1.6, -239.7, -1.2, -245.5, -3.9, -251.4, -5.1, -259.9, -3.8, -268.5, -2.7, -275.4, -3.2, -284.5, -2.6, -295.4, 1, -300.3, 5.3, -297.6, 8.5, -294.7, 11.8, -294.1, 14.9, -290.7, 16.8, -283.8, 18.6, -276.8 } },
  { name = "lake_s", biome = "lake", room = 1, box = { 40, 15, 230, 45 }, poly = { 222.4, 30, 202.1, 33.1, 186.5, 35.2, 181.8, 38.5, 170.4, 42.2, 147.2, 43.4, 123.6, 42.5, 101.7, 41.5, 81.3, 39.8, 72.4, 36.4, 73.4, 32.9, 66.6, 30, 52.7, 26.2, 55.5, 21.9, 79.8, 19.9, 105.6, 19.8, 125.1, 19.1, 145.8, 18.2, 166.4, 19.1, 183.4, 21.2, 203.4, 23.1, 222.9, 25.9 } },
  { name = "desert_w", biome = "desert", room = 1, box = { -250, 170, -150, 320 }, poly = { -166.7, 245, -167.5, 259.3, -164.9, 278.8, -169.8, 297.3, -181.8, 304.7, -194.1, 306.7, -206.1, 308.5, -217.4, 302, -223.7, 286, -228.4, 272.3, -238.6, 262, -248.7, 245, -246.2, 224.6, -233.9, 212.3, -223.5, 204.3, -215.9, 192.8, -205.8, 184.9, -194.4, 186.7, -183.3, 190.2, -170, 193.1, -159.4, 205.8, -160, 227.4 } },
  { name = "rocks_e", biome = "rocks", room = 1, box = { -130, 130, -60, 240 }, poly = { -68.8, 185, -64.8, 198.9, -68.1, 212.2, -75.6, 220.1, -82.9, 226.8, -90.7, 231.6, -98.9, 227.9, -104.9, 219.1, -111.5, 214.9, -121.5, 211.8, -128.5, 200.5, -126.2, 185, -119.9, 173.5, -116.4, 163.4, -113.2, 151.9, -106.7, 144.7, -98.9, 142.3, -90.8, 138.6, -81.1, 137.1, -73.9, 146.8, -73.2, 163, -73.4, 175 } },
  { name = "hot_rocks", biome = "volcano", room = 1, box = { 100, 186, 252, 252 }, poly = { 246.6, 219, 240.3, 227.2, 228.9, 233.8, 218.1, 240.1, 202.3, 244, 183.9, 242.9, 168.7, 241.1, 150.7, 243.1, 127.6, 243.2, 114.1, 236.3, 117.1, 226.5, 122, 219, 120.7, 212, 124, 204.5, 136.5, 199.2, 150.6, 194.8, 166.2, 189.3, 186.4, 187.6, 202.5, 193.8, 209.2, 202.3, 219, 207, 236.7, 211.3 } },
  { name = "lake_e", biome = "lake", room = 1, box = { 240, -200, 266, -70 }, poly = { 264, -135, 263.3, -119.9, 262.3, -105.2, 259.7, -96.2, 256.7, -94.3, 254.3, -88.7, 251.3, -77.4, 247.6, -75.9, 245.4, -90.9, 244.9, -109, 244, -121.9, 242.7, -135, 242.9, -149.9, 244.3, -162.8, 245.8, -176.7, 247.9, -191.2, 251.3, -194.2, 254.4, -182.9, 256.5, -172.9, 259.3, -171.5, 262.9, -166.7, 264.5, -151.9 } },
  { name = "ruins_ring_n", biome = "ruins", room = 2, box = { -60, -300, 120, -230 }, poly = { 98.8, -265, 87.6, -258.4, 86.1, -251, 84.6, -240.5, 67, -233.5, 41.1, -235.1, 20.6, -239.5, 2, -241.2, -17.3, -243.8, -29.5, -250.1, -37.2, -257.3, -48.8, -265, -54.1, -274.6, -38.1, -282, -12, -283.9, 5.7, -285.7, 20, -291.9, 41.6, -296.3, 63.4, -293.4, 79.4, -287.2, 94.6, -281.2, 104.5, -273.5 } },
  { name = "ruins_ring_s", biome = "ruins", room = 2, box = { -60, 230, 120, 300 }, poly = { 91.2, 265, 101.9, 273.2, 104.6, 283.6, 85.6, 290, 59.4, 290, 39.3, 290, 20, 291.9, -0.1, 290.6, -15.7, 285.5, -31.7, 280.4, -50.7, 274.2, -56.4, 265, -39.7, 257, -19.6, 252.6, -11, 246.6, -1.9, 237.8, 18.3, 233.2, 41, 235.1, 61.2, 238.4, 80.9, 242.1, 92.5, 249.4, 90.9, 258 } },
  { name = "ruins_avenue_s", biome = "ruins", room = 2, box = { 420, 40, 640, 85 }, poly = { 631.6, 62.5, 634.8, 68.8, 610.3, 73.1, 582.8, 75, 563.8, 77.6, 542.6, 80.4, 517.5, 80.2, 494.2, 78.5, 467.3, 77.3, 440.4, 74.3, 434.9, 68.2, 451.2, 62.5, 461.7, 58.4, 458.5, 53.1, 464.6, 47.1, 488.8, 44.1, 516.9, 43.8, 543.2, 43.7, 569.2, 45, 585.4, 49.4, 592.2, 54.3, 608, 57.8 } },
  { name = "ruins_avenue_n", biome = "ruins", room = 2, box = { 380, -85, 600, -40 }, poly = { 594.4, -62.5, 573.1, -57.5, 556.2, -53.8, 545.6, -49.4, 527, -45.9, 502.3, -45, 477.2, -44.4, 447.6, -43.5, 421, -46.2, 415, -52.6, 420.8, -58.3, 414, -62.5, 400, -67.9, 404.4, -73.8, 427.4, -77.3, 452.1, -79.5, 476.6, -81.5, 502.9, -80.9, 522.6, -77.1, 539.1, -74.1, 566.7, -72.6, 593.9, -68.7 } },
  { name = "shrine_nw", biome = "shrine", room = 2, box = { 420, 260, 560, 380 }, poly = { 541, 320, 539.1, 332.4, 537.2, 346, 526.9, 356.5, 512.9, 363.1, 498.6, 371.4, 480.4, 377.1, 463.8, 369.2, 457, 352.6, 452, 340.9, 438.4, 333, 426.2, 320, 428.9, 304.6, 440.6, 292.8, 451.7, 282.1, 465.3, 273.6, 482.3, 274.1, 496.8, 279.7, 511.5, 279.7, 532.2, 278.3, 548.6, 287.7, 548.6, 305.3 } },
  { name = "shrine_ne", biome = "shrine", room = 2, box = { 740, 250, 900, 380 }, poly = { 881.3, 315, 882.6, 329.9, 873.5, 342.9, 862.7, 355.1, 850.6, 369.4, 830.9, 376.4, 810.7, 367.4, 798.2, 353.8, 784, 348.7, 762.7, 344.9, 748.4, 332.1, 750.1, 315, 756.7, 299.9, 763.1, 285.3, 776.8, 274.5, 796.1, 272.5, 812.2, 270.9, 829.4, 261.9, 852.7, 256.8, 870, 268.1, 873.1, 287.3, 874.3, 302 } },
  { name = "shrine_sw", biome = "shrine", room = 2, box = { 440, 520, 580, 680 }, poly = { 566.9, 600, 563.4, 617.9, 560.8, 637.3, 553.8, 657.7, 536.3, 665.7, 517.2, 657.3, 503.6, 650.9, 487.8, 655.6, 468.1, 655.3, 456, 639.7, 453.6, 618.9, 452.1, 600, 453.3, 581, 464.2, 566.4, 478.6, 558.6, 488.6, 546.3, 500.9, 527.4, 519.9, 521, 535.5, 536.2, 543.3, 556.1, 552.6, 568.7, 563.7, 582 } },
  { name = "shrine_se", biome = "shrine", room = 2, box = { 720, 520, 900, 690 }, poly = { 883.5, 605, 888.9, 626.9, 882, 648.7, 858.2, 657.6, 834.6, 655.9, 818.7, 662.4, 799.1, 676.5, 774.9, 677.6, 758.1, 661.6, 747.9, 642.7, 737.8, 625, 735.9, 605, 747.3, 587.6, 757.8, 573.3, 761.6, 552.2, 773.3, 529.1, 797.7, 524.4, 820.1, 538.5, 836.2, 550.8, 854.8, 556.2, 872.1, 567.3, 879.4, 585.7 } },
  { name = "shrine_w", biome = "shrine", room = 2, box = { -260, 520, -60, 680 }, poly = { -65.2, 600, -73.4, 620.4, -98.8, 631.5, -118, 638.8, -128.5, 655.3, -147, 672.6, -173.2, 673.3, -194.9, 661.2, -213.6, 649.5, -230.5, 636.3, -235, 617.6, -229.2, 600, -230.7, 583.4, -236.8, 560.5, -225.4, 539.6, -196.6, 535.9, -170.3, 542.7, -149.8, 543.4, -126.8, 541.9, -106.2, 550.3, -92.5, 565.3, -77.7, 580.7 } },
  { name = "ice_s", biome = "ice", room = 2, box = { 400, -320, 560, -180 }, poly = { 545.7, -250, 530.7, -237, 525.6, -224.3, 524.4, -205.1, 511.4, -189.8, 490.1, -188.6, 470.7, -193.5, 452.5, -197.4, 437, -206.5, 430.6, -222.2, 426.8, -236.3, 414.5, -250, 404.8, -269.3, 415.3, -286.4, 438.5, -291.9, 456.9, -294.2, 471.4, -302.2, 489.4, -307.1, 507, -301.8, 522.9, -293.3, 541, -284.3, 552.7, -268.7 } },
  { name = "ice_e", biome = "ice", room = 2, box = { 780, -560, 950, -300 }, poly = { 919.4, -430, 926.6, -402.3, 930.7, -365.5, 917, -338.3, 894.8, -330.3, 874.8, -325.8, 854.9, -323.1, 837.3, -337.1, 826.1, -361.3, 812.3, -378.2, 790.9, -396.7, 780, -430, 792.8, -462.4, 813.4, -480.7, 825.7, -499.4, 836.9, -524.2, 855, -536.8, 874.8, -534.1, 895.2, -531, 917.4, -522.4, 929.6, -493.5, 924.7, -456.8 } },
  { name = "ice_n", biome = "ice", room = 2, box = { 400, -680, 540, -540 }, poly = { 529.2, -610, 533.9, -591.2, 522.6, -576.2, 507.2, -567, 493.8, -558, 478.2, -553.2, 462.6, -558.7, 449.7, -565.6, 432.6, -566.9, 412.5, -573, 405.2, -591, 414.4, -610, 423.7, -623.6, 426, -638.3, 432.1, -653.8, 446.1, -662.4, 461.8, -666.8, 479, -672.3, 497.4, -670, 507.8, -653.6, 509.1, -635.1, 515.3, -623.3 } },
  { name = "ice_w", biome = "ice", room = 2, box = { -280, -700, -60, -540 }, poly = { -66.5, -620, -80.8, -600.9, -95.8, -585.3, -110.7, -570.2, -134, -562.6, -158.9, -564, -181.6, -561.6, -211.3, -554.2, -242, -559.6, -252.3, -581.5, -246, -603.8, -246.9, -620, -253.9, -637.9, -247.6, -656.3, -228.8, -669.4, -208.9, -681.9, -184.6, -693.9, -155.9, -691.4, -136.4, -673.6, -123.9, -658.7, -100.5, -652.5, -72.9, -640.7 } },
  { name = "lawn_path", biome = "meadow", room = 1, box = { -50, 130, 50, 250 }, roam_only = true, lawn = true },
  { name = "lawn_gate", biome = "meadow", room = 1, box = { 150, 60, 240, 120 }, roam_only = true, lawn = true },
  { name = "ruins_arena", biome = "ruins", room = 2, box = { -110, -110, 200, 110 }, roam_only = true },
  { name = "icecave_n", biome = "icecave", room = 3, box = { -55, -62, 52, 10 } },
  { name = "icecave_s", biome = "icecave", room = 3, box = { -58, 10, 50, 58 } },
}
local NOGO = { { 1, 104, 182, 160, 222 }, { 1, 190, 202, 238, 238 }, { 1, 154, 227, 190, 255 }, { 1, 230, 169, 262, 195 }, { 2, 520, -510, 780, -330 }, { 2, -245, -660, -95, -560 } }
local POND = { room = 1, y = -3, poly = { 49.9, -351, 37.1, -310.1, 52.9, -294.8, 24.1, -263.3, 26.2, -216.1, 6.9, -187.2, 11.9, -144.2, 32.7, -113.6, 65.2, -101.3, 77.7, -88.8, 87.7, -62.2, 114.2, -42.2, 120, -41.2, 167.3, -32.8, 192.8, -43.5, 232, -50, 232, -351 } }
local GROTTO = { -40, 0, 34 }
local PATHS = {
  { -14, 60, 14, 355 },
}
-- LAYOUT END

-- ------------------------------------------------------------- the Pokemon of each biome ------------------------------------------------
-- WHO LIVES WHERE: the table species_biomes.tsv (next to this mod's recipes; written into the HABITAT block below by make_recipes.py) puts
-- every species of Gen 1-7 into the place where the games let you meet it (FireRed / LeafGreen's habitat Pokedex for Gen 1-3, the
-- later games' encounter areas for Gen 4-7), best place first, and gives it a rarity (common / uncommon / rare; never = legendary).
-- A species is met in each of its places the garden HAS (BIOME_LEVELS); a place the garden does not have yet stands in for another
-- (FALLBACK). A species the table does not know (added by another mod) goes by its type (TYPE_BIOMES).
local BIOME_LEVELS = { meadow = { 15, 22 }, forest = { 18, 26 }, lake = { 18, 26 }, desert = { 20, 28 }, rocks = { 22, 30 }, grotto = { 24, 32 },
                       volcano = { 24, 32 }, ruins = { 26, 34 }, shrine = { 24, 32 }, ice = { 26, 34 }, icecave = { 26, 34 } }
local BIOME_NAMES = { meadow = "the meadow", forest = "the forest", lake = "the pond", desert = "the sands", rocks = "the rocks", grotto = "the cave mouth",
                      volcano = "the hot rocks", ruins = "the ruins", shrine = "the shrine", ice = "the ice hollow", icecave = "the frosty cave" }
local BIOME_ORDER = { "meadow", "forest", "lake", "rocks", "grotto", "desert", "volcano", "ruins", "shrine", "ice", "icecave" }
-- the table's places the garden has no part for yet -> where those Pokemon live meanwhile
local FALLBACK = { sea = "lake", ice = "grotto", ruins = "meadow", shrine = "grotto", volcano = "rocks", icecave = "ice" }   -- (round 6: the far side has ruins, shrine, ice)
-- (round 24, the owner: every part only has Pokemon that fit it. The table's "lab" (power plant, lab) is a place the Safari has not got: never met here;
-- "icecave" is the frosty cave (its own list: the ice Pokemon of caves, cave bats); the warm cave mouth (grotto) has no ice ones)
-- the game's type numbers (Gen 3 order): 0 Normal 1 Fighting 2 Flying 3 Poison 4 Ground 5 Rock 6 Bug 7 Ghost 8 Steel 10 Fire 11 Water 12 Grass
-- 13 Electric 14 Psychic 15 Ice 16 Dragon 17 Dark (18 and up: types a pack adds: the meadow)
local TYPE_BIOMES = {
  [0] = { "meadow" }, [1] = { "rocks" }, [2] = { "meadow", "rocks" }, [3] = { "meadow", "grotto" }, [4] = { "desert" }, [5] = { "rocks", "desert" },
  [6] = { "forest" }, [7] = { "grotto" }, [8] = { "rocks" }, [10] = { "volcano" }, [11] = { "lake" }, [12] = { "forest" }, [13] = { "meadow" },
  [14] = { "meadow", "grotto" }, [15] = { "ice", "icecave" }, [16] = { "lake", "rocks" }, [17] = { "grotto" },
}
-- HABITAT BEGIN (written by make_recipes.py from species_biomes.tsv: do not edit by hand)
local HABITAT = {
  { "Bulbasaur", { "meadow" }, "rare" },  -- 1
  { "Ivysaur", { "meadow" }, "rare" },  -- 2
  { "Venusaur", { "meadow" }, "rare" },  -- 3
  { "Charmander", { "volcano", "rocks" }, "rare" },  -- 4
  { "Charmeleon", { "volcano", "rocks" }, "rare" },  -- 5
  { "Charizard", { "volcano", "rocks" }, "rare" },  -- 6
  { "Squirtle", { "lake" }, "rare" },  -- 7
  { "Wartortle", { "lake" }, "rare" },  -- 8
  { "Blastoise", { "lake", "sea" }, "rare" },  -- 9
  { "Caterpie", { "forest" }, "common" },  -- 10
  { "Metapod", { "forest" }, "common" },  -- 11
  { "Butterfree", { "forest", "meadow" }, "uncommon" },  -- 12
  { "Weedle", { "forest" }, "common" },  -- 13
  { "Kakuna", { "forest" }, "common" },  -- 14
  { "Beedrill", { "forest" }, "uncommon" },  -- 15
  { "Pidgey", { "meadow", "forest" }, "common" },  -- 16
  { "Pidgeotto", { "meadow", "forest" }, "uncommon" },  -- 17
  { "Pidgeot", { "meadow", "forest" }, "rare" },  -- 18
  { "Rattata", { "meadow", "ruins" }, "common" },  -- 19
  { "Raticate", { "meadow", "ruins" }, "uncommon" },  -- 20
  { "Spearow", { "meadow", "rocks" }, "common" },  -- 21
  { "Fearow", { "meadow", "rocks" }, "uncommon" },  -- 22
  { "Ekans", { "meadow" }, "common" },  -- 23
  { "Arbok", { "meadow" }, "uncommon" },  -- 24
  { "Pikachu", { "forest" }, "uncommon" },  -- 25
  { "Raichu", { "forest" }, "rare" },  -- 26
  { "Sandshrew", { "desert", "rocks" }, "common" },  -- 27
  { "Sandslash", { "desert", "rocks" }, "uncommon" },  -- 28
  { "Nidoran♀", { "meadow" }, "common" },  -- 29
  { "Nidorina", { "meadow" }, "uncommon" },  -- 30
  { "Nidoqueen", { "meadow" }, "rare" },  -- 31
  { "Nidoran♂", { "meadow" }, "common" },  -- 32
  { "Nidorino", { "meadow" }, "uncommon" },  -- 33
  { "Nidoking", { "meadow" }, "rare" },  -- 34
  { "Clefairy", { "shrine", "grotto" }, "uncommon" },  -- 35
  { "Clefable", { "shrine", "grotto" }, "rare" },  -- 36
  { "Vulpix", { "meadow", "shrine" }, "uncommon" },  -- 37
  { "Ninetales", { "meadow", "shrine" }, "rare" },  -- 38
  { "Jigglypuff", { "meadow" }, "common" },  -- 39
  { "Wigglytuff", { "meadow" }, "uncommon" },  -- 40
  { "Zubat", { "grotto", "icecave" }, "common" },  -- 41
  { "Golbat", { "grotto", "icecave" }, "common" },  -- 42
  { "Oddish", { "meadow", "forest" }, "common" },  -- 43
  { "Gloom", { "meadow", "forest" }, "uncommon" },  -- 44
  { "Vileplume", { "meadow", "forest" }, "rare" },  -- 45
  { "Paras", { "forest", "grotto" }, "common" },  -- 46
  { "Parasect", { "forest", "grotto" }, "uncommon" },  -- 47
  { "Venonat", { "forest" }, "common" },  -- 48
  { "Venomoth", { "forest" }, "uncommon" },  -- 49
  { "Diglett", { "grotto" }, "common" },  -- 50
  { "Dugtrio", { "grotto", "desert" }, "uncommon" },  -- 51
  { "Meowth", { "ruins", "meadow" }, "common" },  -- 52
  { "Persian", { "ruins", "meadow" }, "uncommon" },  -- 53
  { "Psyduck", { "lake" }, "common" },  -- 54
  { "Golduck", { "lake" }, "uncommon" },  -- 55
  { "Mankey", { "rocks", "meadow" }, "common" },  -- 56
  { "Primeape", { "rocks" }, "uncommon" },  -- 57
  { "Growlithe", { "meadow" }, "uncommon" },  -- 58
  { "Arcanine", { "meadow" }, "rare" },  -- 59
  { "Poliwag", { "lake" }, "common" },  -- 60
  { "Poliwhirl", { "lake" }, "common" },  -- 61
  { "Poliwrath", { "lake" }, "rare" },  -- 62
  { "Abra", { "ruins", "shrine" }, "uncommon" },  -- 63
  { "Kadabra", { "ruins", "shrine" }, "uncommon" },  -- 64
  { "Alakazam", { "ruins", "shrine" }, "rare" },  -- 65
  { "Machop", { "rocks", "grotto" }, "common" },  -- 66
  { "Machoke", { "rocks", "grotto" }, "uncommon" },  -- 67
  { "Machamp", { "rocks", "grotto" }, "rare" },  -- 68
  { "Bellsprout", { "forest", "meadow" }, "common" },  -- 69
  { "Weepinbell", { "forest", "meadow" }, "uncommon" },  -- 70
  { "Victreebel", { "forest" }, "rare" },  -- 71
  { "Tentacool", { "sea" }, "common" },  -- 72
  { "Tentacruel", { "sea" }, "uncommon" },  -- 73
  { "Geodude", { "rocks", "grotto" }, "common" },  -- 74
  { "Graveler", { "rocks", "grotto" }, "uncommon" },  -- 75
  { "Golem", { "rocks" }, "rare" },  -- 76
  { "Ponyta", { "meadow" }, "uncommon" },  -- 77
  { "Rapidash", { "meadow", "volcano" }, "rare" },  -- 78
  { "Slowpoke", { "lake" }, "common" },  -- 79
  { "Slowbro", { "lake", "sea" }, "uncommon" },  -- 80
  { "Magnemite", { "ruins" }, "common" },  -- 81
  { "Magneton", { "ruins" }, "uncommon" },  -- 82
  { "Farfetch'd", { "meadow", "lake" }, "rare" },  -- 83
  { "Doduo", { "meadow" }, "common" },  -- 84
  { "Dodrio", { "meadow" }, "uncommon" },  -- 85
  { "Seel", { "sea", "ice" }, "uncommon" },  -- 86
  { "Dewgong", { "sea", "ice" }, "uncommon" },  -- 87
  { "Grimer", { "ruins" }, "common" },  -- 88
  { "Muk", { "ruins" }, "uncommon" },  -- 89
  { "Shellder", { "sea" }, "common" },  -- 90
  { "Cloyster", { "sea" }, "uncommon" },  -- 91
  { "Gastly", { "shrine" }, "common" },  -- 92
  { "Haunter", { "shrine" }, "uncommon" },  -- 93
  { "Gengar", { "shrine" }, "rare" },  -- 94
  { "Onix", { "grotto", "rocks" }, "uncommon" },  -- 95
  { "Drowzee", { "meadow", "shrine" }, "common" },  -- 96
  { "Hypno", { "meadow", "shrine" }, "uncommon" },  -- 97
  { "Krabby", { "lake", "sea" }, "common" },  -- 98
  { "Kingler", { "lake", "sea" }, "uncommon" },  -- 99
  { "Voltorb", { "ruins" }, "common" },  -- 100
  { "Electrode", { "ruins" }, "uncommon" },  -- 101
  { "Exeggcute", { "forest" }, "uncommon" },  -- 102
  { "Exeggutor", { "forest", "meadow" }, "rare" },  -- 103
  { "Cubone", { "rocks", "shrine" }, "uncommon" },  -- 104
  { "Marowak", { "rocks", "shrine" }, "uncommon" },  -- 105
  { "Hitmonlee", { "ruins", "rocks" }, "rare" },  -- 106
  { "Hitmonchan", { "ruins", "rocks" }, "rare" },  -- 107
  { "Lickitung", { "meadow", "lake" }, "rare" },  -- 108
  { "Koffing", { "ruins" }, "common" },  -- 109
  { "Weezing", { "ruins", "volcano" }, "uncommon" },  -- 110
  { "Rhyhorn", { "rocks", "desert" }, "uncommon" },  -- 111
  { "Rhydon", { "rocks", "volcano" }, "uncommon" },  -- 112
  { "Chansey", { "meadow" }, "rare" },  -- 113
  { "Tangela", { "meadow", "forest" }, "uncommon" },  -- 114
  { "Kangaskhan", { "meadow", "rocks" }, "rare" },  -- 115
  { "Horsea", { "sea" }, "common" },  -- 116
  { "Seadra", { "sea" }, "uncommon" },  -- 117
  { "Goldeen", { "lake" }, "common" },  -- 118
  { "Seaking", { "lake" }, "uncommon" },  -- 119
  { "Staryu", { "sea", "lake" }, "common" },  -- 120
  { "Starmie", { "sea" }, "uncommon" },  -- 121
  { "Mr. Mime", { "shrine" }, "rare" },  -- 122
  { "Scyther", { "meadow", "forest" }, "rare" },  -- 123
  { "Jynx", { "ice", "icecave", "shrine" }, "rare" },  -- 124
  { "Electabuzz", { "meadow" }, "rare" },  -- 125
  { "Magmar", { "volcano" }, "rare" },  -- 126
  { "Pinsir", { "forest", "meadow" }, "rare" },  -- 127
  { "Tauros", { "meadow" }, "rare" },  -- 128
  { "Magikarp", { "lake", "sea" }, "common" },  -- 129
  { "Gyarados", { "lake", "sea" }, "uncommon" },  -- 130
  { "Lapras", { "sea" }, "rare" },  -- 131
  { "Ditto", { "grotto" }, "rare" },  -- 132
  { "Eevee", { "meadow" }, "rare" },  -- 133
  { "Vaporeon", { "lake" }, "rare" },  -- 134
  { "Jolteon", { "meadow" }, "rare" },  -- 135
  { "Flareon", { "volcano", "meadow" }, "rare" },  -- 136
  { "Porygon", { "ruins" }, "rare" },  -- 137
  { "Omanyte", { "sea" }, "rare" },  -- 138
  { "Omastar", { "sea" }, "rare" },  -- 139
  { "Kabuto", { "sea" }, "rare" },  -- 140
  { "Kabutops", { "sea" }, "rare" },  -- 141
  { "Aerodactyl", { "rocks" }, "rare" },  -- 142
  { "Snorlax", { "meadow", "forest" }, "rare" },  -- 143
  { "Articuno", {  }, "never" },  -- 144
  { "Zapdos", {  }, "never" },  -- 145
  { "Moltres", {  }, "never" },  -- 146
  { "Dratini", { "lake" }, "rare" },  -- 147
  { "Dragonair", { "lake" }, "rare" },  -- 148
  { "Dragonite", { "lake", "sea" }, "rare" },  -- 149
  { "Mewtwo", {  }, "never" },  -- 150
  { "Mew", {  }, "never" },  -- 151
  { "Chikorita", { "meadow" }, "rare" },  -- 152
  { "Bayleef", { "meadow" }, "rare" },  -- 153
  { "Meganium", { "meadow" }, "rare" },  -- 154
  { "Cyndaquil", { "meadow", "volcano" }, "rare" },  -- 155
  { "Quilava", { "meadow", "volcano" }, "rare" },  -- 156
  { "Typhlosion", { "meadow", "volcano" }, "rare" },  -- 157
  { "Totodile", { "lake" }, "rare" },  -- 158
  { "Croconaw", { "lake" }, "rare" },  -- 159
  { "Feraligatr", { "lake" }, "rare" },  -- 160
  { "Sentret", { "meadow" }, "common" },  -- 161
  { "Furret", { "meadow" }, "uncommon" },  -- 162
  { "Hoothoot", { "forest" }, "common" },  -- 163
  { "Noctowl", { "forest" }, "uncommon" },  -- 164
  { "Ledyba", { "forest", "meadow" }, "common" },  -- 165
  { "Ledian", { "forest", "meadow" }, "uncommon" },  -- 166
  { "Spinarak", { "forest" }, "common" },  -- 167
  { "Ariados", { "forest" }, "uncommon" },  -- 168
  { "Crobat", { "grotto" }, "rare" },  -- 169
  { "Chinchou", { "sea" }, "common" },  -- 170
  { "Lanturn", { "sea" }, "uncommon" },  -- 171
  { "Pichu", { "forest", "meadow" }, "uncommon" },  -- 172
  { "Cleffa", { "shrine", "grotto" }, "uncommon" },  -- 173
  { "Igglybuff", { "meadow" }, "uncommon" },  -- 174
  { "Togepi", { "forest", "shrine" }, "rare" },  -- 175
  { "Togetic", { "forest", "shrine" }, "rare" },  -- 176
  { "Natu", { "ruins", "shrine" }, "uncommon" },  -- 177
  { "Xatu", { "ruins", "shrine" }, "uncommon" },  -- 178
  { "Mareep", { "meadow" }, "common" },  -- 179
  { "Flaaffy", { "meadow" }, "uncommon" },  -- 180
  { "Ampharos", { "meadow" }, "rare" },  -- 181
  { "Bellossom", { "meadow" }, "rare" },  -- 182
  { "Marill", { "lake" }, "common" },  -- 183
  { "Azumarill", { "lake" }, "uncommon" },  -- 184
  { "Sudowoodo", { "forest", "rocks" }, "uncommon" },  -- 185
  { "Politoed", { "lake" }, "rare" },  -- 186
  { "Hoppip", { "meadow" }, "common" },  -- 187
  { "Skiploom", { "meadow" }, "uncommon" },  -- 188
  { "Jumpluff", { "meadow" }, "rare" },  -- 189
  { "Aipom", { "forest" }, "uncommon" },  -- 190
  { "Sunkern", { "meadow" }, "common" },  -- 191
  { "Sunflora", { "meadow" }, "uncommon" },  -- 192
  { "Yanma", { "forest", "lake" }, "uncommon" },  -- 193
  { "Wooper", { "lake" }, "common" },  -- 194
  { "Quagsire", { "lake" }, "uncommon" },  -- 195
  { "Espeon", { "shrine", "meadow" }, "rare" },  -- 196
  { "Umbreon", { "forest", "shrine" }, "rare" },  -- 197
  { "Murkrow", { "forest", "shrine" }, "uncommon" },  -- 198
  { "Slowking", { "lake", "shrine" }, "rare" },  -- 199
  { "Misdreavus", { "shrine", "grotto" }, "uncommon" },  -- 200
  { "Unown", { "ruins" }, "rare" },  -- 201
  { "Wobbuffet", { "grotto", "lake" }, "uncommon" },  -- 202
  { "Girafarig", { "meadow" }, "uncommon" },  -- 203
  { "Pineco", { "forest" }, "common" },  -- 204
  { "Forretress", { "forest" }, "uncommon" },  -- 205
  { "Dunsparce", { "grotto" }, "uncommon" },  -- 206
  { "Gligar", { "rocks" }, "uncommon" },  -- 207
  { "Steelix", { "grotto", "rocks" }, "rare" },  -- 208
  { "Snubbull", { "meadow" }, "uncommon" },  -- 209
  { "Granbull", { "meadow" }, "uncommon" },  -- 210
  { "Qwilfish", { "sea" }, "uncommon" },  -- 211
  { "Scizor", { "meadow", "forest" }, "rare" },  -- 212
  { "Shuckle", { "rocks", "sea" }, "uncommon" },  -- 213
  { "Heracross", { "forest" }, "uncommon" },  -- 214
  { "Sneasel", { "ice", "icecave", "forest" }, "uncommon" },  -- 215
  { "Teddiursa", { "forest", "rocks" }, "uncommon" },  -- 216
  { "Ursaring", { "forest", "rocks" }, "uncommon" },  -- 217
  { "Slugma", { "volcano" }, "common" },  -- 218
  { "Magcargo", { "volcano" }, "uncommon" },  -- 219
  { "Swinub", { "ice", "icecave" }, "common" },  -- 220
  { "Piloswine", { "ice", "icecave" }, "uncommon" },  -- 221
  { "Corsola", { "sea" }, "uncommon" },  -- 222
  { "Remoraid", { "sea" }, "common" },  -- 223
  { "Octillery", { "sea" }, "uncommon" },  -- 224
  { "Delibird", { "ice", "icecave" }, "uncommon" },  -- 225
  { "Mantine", { "sea" }, "rare" },  -- 226
  { "Skarmory", { "rocks" }, "rare" },  -- 227
  { "Houndour", { "volcano", "rocks" }, "uncommon" },  -- 228
  { "Houndoom", { "volcano", "rocks" }, "uncommon" },  -- 229
  { "Kingdra", { "sea" }, "rare" },  -- 230
  { "Phanpy", { "rocks", "desert" }, "uncommon" },  -- 231
  { "Donphan", { "rocks", "desert" }, "uncommon" },  -- 232
  { "Porygon2", { "ruins" }, "rare" },  -- 233
  { "Stantler", { "forest", "meadow" }, "uncommon" },  -- 234
  { "Smeargle", { "ruins" }, "uncommon" },  -- 235
  { "Tyrogue", { "ruins", "rocks" }, "uncommon" },  -- 236
  { "Hitmontop", { "ruins", "rocks" }, "rare" },  -- 237
  { "Smoochum", { "ice", "icecave", "shrine" }, "rare" },  -- 238
  { "Elekid", { "meadow" }, "rare" },  -- 239
  { "Magby", { "volcano" }, "rare" },  -- 240
  { "Miltank", { "meadow" }, "uncommon" },  -- 241
  { "Blissey", { "meadow" }, "rare" },  -- 242
  { "Raikou", {  }, "never" },  -- 243
  { "Entei", {  }, "never" },  -- 244
  { "Suicune", {  }, "never" },  -- 245
  { "Larvitar", { "rocks" }, "rare" },  -- 246
  { "Pupitar", { "rocks" }, "rare" },  -- 247
  { "Tyranitar", { "rocks" }, "rare" },  -- 248
  { "Lugia", {  }, "never" },  -- 249
  { "Ho-Oh", {  }, "never" },  -- 250
  { "Celebi", {  }, "never" },  -- 251
  { "Treecko", { "forest" }, "rare" },  -- 252
  { "Grovyle", { "forest" }, "rare" },  -- 253
  { "Sceptile", { "forest" }, "rare" },  -- 254
  { "Torchic", { "meadow", "volcano" }, "rare" },  -- 255
  { "Combusken", { "meadow", "volcano" }, "rare" },  -- 256
  { "Blaziken", { "meadow", "volcano" }, "rare" },  -- 257
  { "Mudkip", { "lake" }, "rare" },  -- 258
  { "Marshtomp", { "lake" }, "rare" },  -- 259
  { "Swampert", { "lake" }, "rare" },  -- 260
  { "Poochyena", { "meadow" }, "common" },  -- 261
  { "Mightyena", { "meadow", "forest" }, "uncommon" },  -- 262
  { "Zigzagoon", { "meadow" }, "common" },  -- 263
  { "Linoone", { "meadow" }, "uncommon" },  -- 264
  { "Wurmple", { "forest" }, "common" },  -- 265
  { "Silcoon", { "forest" }, "common" },  -- 266
  { "Beautifly", { "forest", "meadow" }, "uncommon" },  -- 267
  { "Cascoon", { "forest" }, "common" },  -- 268
  { "Dustox", { "forest" }, "uncommon" },  -- 269
  { "Lotad", { "lake" }, "common" },  -- 270
  { "Lombre", { "lake", "forest" }, "uncommon" },  -- 271
  { "Ludicolo", { "lake" }, "rare" },  -- 272
  { "Seedot", { "forest", "meadow" }, "common" },  -- 273
  { "Nuzleaf", { "forest" }, "uncommon" },  -- 274
  { "Shiftry", { "forest" }, "rare" },  -- 275
  { "Taillow", { "meadow" }, "common" },  -- 276
  { "Swellow", { "meadow" }, "uncommon" },  -- 277
  { "Wingull", { "sea", "lake" }, "common" },  -- 278
  { "Pelipper", { "sea", "lake" }, "uncommon" },  -- 279
  { "Ralts", { "meadow", "shrine" }, "uncommon" },  -- 280
  { "Kirlia", { "meadow", "shrine" }, "uncommon" },  -- 281
  { "Gardevoir", { "shrine", "meadow" }, "rare" },  -- 282
  { "Surskit", { "lake" }, "common" },  -- 283
  { "Masquerain", { "lake", "forest" }, "uncommon" },  -- 284
  { "Shroomish", { "forest" }, "common" },  -- 285
  { "Breloom", { "forest" }, "uncommon" },  -- 286
  { "Slakoth", { "forest" }, "common" },  -- 287
  { "Vigoroth", { "forest" }, "uncommon" },  -- 288
  { "Slaking", { "forest" }, "rare" },  -- 289
  { "Nincada", { "forest", "meadow" }, "common" },  -- 290
  { "Ninjask", { "forest" }, "uncommon" },  -- 291
  { "Shedinja", { "shrine", "forest" }, "rare" },  -- 292
  { "Whismur", { "grotto" }, "common" },  -- 293
  { "Loudred", { "grotto" }, "uncommon" },  -- 294
  { "Exploud", { "grotto" }, "rare" },  -- 295
  { "Makuhita", { "grotto", "rocks" }, "common" },  -- 296
  { "Hariyama", { "grotto", "rocks" }, "uncommon" },  -- 297
  { "Azurill", { "lake" }, "uncommon" },  -- 298
  { "Nosepass", { "grotto", "rocks" }, "uncommon" },  -- 299
  { "Skitty", { "forest", "meadow" }, "uncommon" },  -- 300
  { "Delcatty", { "forest", "meadow" }, "uncommon" },  -- 301
  { "Sableye", { "grotto" }, "uncommon" },  -- 302
  { "Mawile", { "grotto" }, "uncommon" },  -- 303
  { "Aron", { "grotto", "rocks" }, "uncommon" },  -- 304
  { "Lairon", { "grotto", "rocks" }, "uncommon" },  -- 305
  { "Aggron", { "rocks", "grotto" }, "rare" },  -- 306
  { "Meditite", { "rocks", "shrine" }, "uncommon" },  -- 307
  { "Medicham", { "rocks", "shrine" }, "uncommon" },  -- 308
  { "Electrike", { "meadow" }, "common" },  -- 309
  { "Manectric", { "meadow" }, "uncommon" },  -- 310
  { "Plusle", { "meadow" }, "uncommon" },  -- 311
  { "Minun", { "meadow" }, "uncommon" },  -- 312
  { "Volbeat", { "meadow", "forest" }, "uncommon" },  -- 313
  { "Illumise", { "meadow", "forest" }, "uncommon" },  -- 314
  { "Roselia", { "meadow", "forest" }, "uncommon" },  -- 315
  { "Gulpin", { "meadow" }, "common" },  -- 316
  { "Swalot", { "meadow" }, "uncommon" },  -- 317
  { "Carvanha", { "sea", "lake" }, "common" },  -- 318
  { "Sharpedo", { "sea" }, "uncommon" },  -- 319
  { "Wailmer", { "sea" }, "common" },  -- 320
  { "Wailord", { "sea" }, "uncommon" },  -- 321
  { "Numel", { "volcano" }, "common" },  -- 322
  { "Camerupt", { "volcano" }, "uncommon" },  -- 323
  { "Torkoal", { "volcano" }, "uncommon" },  -- 324
  { "Spoink", { "rocks", "volcano" }, "common" },  -- 325
  { "Grumpig", { "rocks" }, "uncommon" },  -- 326
  { "Spinda", { "volcano", "rocks" }, "uncommon" },  -- 327
  { "Trapinch", { "desert" }, "common" },  -- 328
  { "Vibrava", { "desert" }, "uncommon" },  -- 329
  { "Flygon", { "desert" }, "rare" },  -- 330
  { "Cacnea", { "desert" }, "common" },  -- 331
  { "Cacturne", { "desert" }, "uncommon" },  -- 332
  { "Swablu", { "meadow", "forest" }, "common" },  -- 333
  { "Altaria", { "meadow", "rocks" }, "uncommon" },  -- 334
  { "Zangoose", { "meadow" }, "uncommon" },  -- 335
  { "Seviper", { "meadow", "desert" }, "uncommon" },  -- 336
  { "Lunatone", { "grotto", "shrine" }, "rare" },  -- 337
  { "Solrock", { "grotto", "desert" }, "rare" },  -- 338
  { "Barboach", { "lake" }, "common" },  -- 339
  { "Whiscash", { "lake" }, "uncommon" },  -- 340
  { "Corphish", { "lake" }, "common" },  -- 341
  { "Crawdaunt", { "lake" }, "uncommon" },  -- 342
  { "Baltoy", { "desert", "ruins" }, "common" },  -- 343
  { "Claydol", { "desert", "ruins" }, "uncommon" },  -- 344
  { "Lileep", { "sea" }, "rare" },  -- 345
  { "Cradily", { "sea" }, "rare" },  -- 346
  { "Anorith", { "lake", "sea" }, "rare" },  -- 347
  { "Armaldo", { "lake", "sea" }, "rare" },  -- 348
  { "Feebas", { "lake" }, "rare" },  -- 349
  { "Milotic", { "lake" }, "rare" },  -- 350
  { "Castform", { "meadow" }, "rare" },  -- 351
  { "Kecleon", { "forest" }, "uncommon" },  -- 352
  { "Shuppet", { "shrine", "ruins" }, "common" },  -- 353
  { "Banette", { "shrine", "ruins" }, "uncommon" },  -- 354
  { "Duskull", { "shrine" }, "common" },  -- 355
  { "Dusclops", { "shrine" }, "uncommon" },  -- 356
  { "Tropius", { "forest" }, "uncommon" },  -- 357
  { "Chimecho", { "shrine", "rocks" }, "rare" },  -- 358
  { "Absol", { "rocks", "ice" }, "rare" },  -- 359
  { "Wynaut", { "grotto", "shrine" }, "uncommon" },  -- 360
  { "Snorunt", { "ice", "icecave" }, "common" },  -- 361
  { "Glalie", { "ice", "icecave" }, "uncommon" },  -- 362
  { "Spheal", { "ice", "icecave", "sea" }, "common" },  -- 363
  { "Sealeo", { "ice", "icecave", "sea" }, "uncommon" },  -- 364
  { "Walrein", { "ice", "icecave", "sea" }, "rare" },  -- 365
  { "Clamperl", { "sea" }, "uncommon" },  -- 366
  { "Huntail", { "sea" }, "rare" },  -- 367
  { "Gorebyss", { "sea" }, "rare" },  -- 368
  { "Relicanth", { "sea" }, "rare" },  -- 369
  { "Luvdisc", { "sea" }, "common" },  -- 370
  { "Bagon", { "rocks", "grotto" }, "rare" },  -- 371
  { "Shelgon", { "rocks", "grotto" }, "rare" },  -- 372
  { "Salamence", { "rocks" }, "rare" },  -- 373
  { "Beldum", { "rocks" }, "rare" },  -- 374
  { "Metang", { "rocks" }, "rare" },  -- 375
  { "Metagross", { "rocks" }, "rare" },  -- 376
  { "Regirock", {  }, "never" },  -- 377
  { "Regice", {  }, "never" },  -- 378
  { "Registeel", {  }, "never" },  -- 379
  { "Latias", {  }, "never" },  -- 380
  { "Latios", {  }, "never" },  -- 381
  { "Kyogre", {  }, "never" },  -- 382
  { "Groudon", {  }, "never" },  -- 383
  { "Rayquaza", {  }, "never" },  -- 384
  { "Jirachi", {  }, "never" },  -- 385
  { "Deoxys", {  }, "never" },  -- 386
  { "Turtwig", { "meadow", "forest" }, "rare" },  -- 387
  { "Grotle", { "meadow", "forest" }, "rare" },  -- 388
  { "Torterra", { "meadow", "forest" }, "rare" },  -- 389
  { "Chimchar", { "rocks", "volcano" }, "rare" },  -- 390
  { "Monferno", { "rocks", "volcano" }, "rare" },  -- 391
  { "Infernape", { "rocks", "volcano" }, "rare" },  -- 392
  { "Piplup", { "lake", "sea" }, "rare" },  -- 393
  { "Prinplup", { "lake", "sea" }, "rare" },  -- 394
  { "Empoleon", { "sea", "lake" }, "rare" },  -- 395
  { "Starly", { "meadow" }, "common" },  -- 396
  { "Staravia", { "meadow", "lake" }, "uncommon" },  -- 397
  { "Staraptor", { "meadow" }, "rare" },  -- 398
  { "Bidoof", { "lake", "meadow" }, "common" },  -- 399
  { "Bibarel", { "lake" }, "uncommon" },  -- 400
  { "Kricketot", { "meadow" }, "common" },  -- 401
  { "Kricketune", { "meadow" }, "uncommon" },  -- 402
  { "Shinx", { "meadow" }, "common" },  -- 403
  { "Luxio", { "meadow" }, "uncommon" },  -- 404
  { "Luxray", { "meadow" }, "rare" },  -- 405
  { "Budew", { "forest", "meadow" }, "common" },  -- 406
  { "Roserade", { "meadow", "forest" }, "rare" },  -- 407
  { "Cranidos", { "rocks" }, "rare" },  -- 408
  { "Rampardos", { "rocks" }, "rare" },  -- 409
  { "Shieldon", { "rocks" }, "rare" },  -- 410
  { "Bastiodon", { "rocks" }, "rare" },  -- 411
  { "Burmy", { "forest" }, "common" },  -- 412
  { "Wormadam", { "forest" }, "uncommon" },  -- 413
  { "Mothim", { "forest", "meadow" }, "uncommon" },  -- 414
  { "Combee", { "meadow", "forest" }, "common" },  -- 415
  { "Vespiquen", { "meadow", "forest" }, "rare" },  -- 416
  { "Pachirisu", { "meadow", "forest" }, "common" },  -- 417
  { "Buizel", { "lake", "sea" }, "common" },  -- 418
  { "Floatzel", { "lake", "sea" }, "uncommon" },  -- 419
  { "Cherubi", { "meadow", "forest" }, "common" },  -- 420
  { "Cherrim", { "meadow", "forest" }, "uncommon" },  -- 421
  { "Shellos", { "sea", "lake" }, "common" },  -- 422
  { "Gastrodon", { "sea", "lake" }, "uncommon" },  -- 423
  { "Ambipom", { "forest" }, "rare" },  -- 424
  { "Drifloon", { "shrine", "meadow" }, "uncommon" },  -- 425
  { "Drifblim", { "shrine", "meadow" }, "uncommon" },  -- 426
  { "Buneary", { "forest", "meadow" }, "uncommon" },  -- 427
  { "Lopunny", { "forest", "meadow" }, "rare" },  -- 428
  { "Mismagius", { "shrine" }, "rare" },  -- 429
  { "Honchkrow", { "shrine", "forest" }, "rare" },  -- 430
  { "Glameow", { "meadow" }, "uncommon" },  -- 431
  { "Purugly", { "meadow" }, "uncommon" },  -- 432
  { "Chingling", { "shrine", "grotto" }, "uncommon" },  -- 433
  { "Stunky", { "meadow", "ruins" }, "common" },  -- 434
  { "Skuntank", { "meadow", "ruins" }, "uncommon" },  -- 435
  { "Bronzor", { "grotto", "ruins" }, "common" },  -- 436
  { "Bronzong", { "grotto", "shrine" }, "uncommon" },  -- 437
  { "Bonsly", { "forest", "rocks" }, "uncommon" },  -- 438
  { "Mime Jr.", { "shrine" }, "uncommon" },  -- 439
  { "Happiny", { "meadow" }, "uncommon" },  -- 440
  { "Chatot", { "forest", "meadow" }, "uncommon" },  -- 441
  { "Spiritomb", { "shrine" }, "rare" },  -- 442
  { "Gible", { "grotto", "desert" }, "rare" },  -- 443
  { "Gabite", { "desert", "grotto" }, "rare" },  -- 444
  { "Garchomp", { "desert", "grotto" }, "rare" },  -- 445
  { "Munchlax", { "forest", "meadow" }, "rare" },  -- 446
  { "Riolu", { "rocks", "grotto" }, "rare" },  -- 447
  { "Lucario", { "rocks", "shrine" }, "rare" },  -- 448
  { "Hippopotas", { "desert" }, "uncommon" },  -- 449
  { "Hippowdon", { "desert" }, "uncommon" },  -- 450
  { "Skorupi", { "desert", "lake" }, "uncommon" },  -- 451
  { "Drapion", { "desert", "lake" }, "rare" },  -- 452
  { "Croagunk", { "lake" }, "uncommon" },  -- 453
  { "Toxicroak", { "lake" }, "uncommon" },  -- 454
  { "Carnivine", { "lake", "forest" }, "uncommon" },  -- 455
  { "Finneon", { "sea", "lake" }, "common" },  -- 456
  { "Lumineon", { "sea" }, "uncommon" },  -- 457
  { "Mantyke", { "sea" }, "rare" },  -- 458
  { "Snover", { "ice" }, "common" },  -- 459
  { "Abomasnow", { "ice" }, "uncommon" },  -- 460
  { "Weavile", { "ice", "icecave", "forest" }, "rare" },  -- 461
  { "Magnezone", { "ruins" }, "rare" },  -- 462
  { "Lickilicky", { "meadow", "lake" }, "rare" },  -- 463
  { "Rhyperior", { "rocks", "volcano" }, "rare" },  -- 464
  { "Tangrowth", { "forest", "meadow" }, "rare" },  -- 465
  { "Electivire", { "meadow" }, "rare" },  -- 466
  { "Magmortar", { "volcano" }, "rare" },  -- 467
  { "Togekiss", { "shrine", "forest" }, "rare" },  -- 468
  { "Yanmega", { "forest", "lake" }, "rare" },  -- 469
  { "Leafeon", { "forest" }, "rare" },  -- 470
  { "Glaceon", { "ice" }, "rare" },  -- 471
  { "Gliscor", { "rocks" }, "rare" },  -- 472
  { "Mamoswine", { "ice", "icecave" }, "rare" },  -- 473
  { "Porygon-Z", { "ruins" }, "rare" },  -- 474
  { "Gallade", { "shrine", "meadow" }, "rare" },  -- 475
  { "Probopass", { "grotto", "rocks" }, "rare" },  -- 476
  { "Dusknoir", { "shrine" }, "rare" },  -- 477
  { "Froslass", { "icecave", "ice", "shrine" }, "rare" },  -- 478
  { "Rotom", { "shrine" }, "rare" },  -- 479
  { "Uxie", {  }, "never" },  -- 480
  { "Mesprit", {  }, "never" },  -- 481
  { "Azelf", {  }, "never" },  -- 482
  { "Dialga", {  }, "never" },  -- 483
  { "Palkia", {  }, "never" },  -- 484
  { "Heatran", {  }, "never" },  -- 485
  { "Regigigas", {  }, "never" },  -- 486
  { "Giratina", {  }, "never" },  -- 487
  { "Cresselia", {  }, "never" },  -- 488
  { "Phione", {  }, "never" },  -- 489
  { "Manaphy", {  }, "never" },  -- 490
  { "Darkrai", {  }, "never" },  -- 491
  { "Shaymin", {  }, "never" },  -- 492
  { "Arceus", {  }, "never" },  -- 493
  { "Victini", {  }, "never" },  -- 494
  { "Snivy", { "forest", "meadow" }, "rare" },  -- 495
  { "Servine", { "forest", "meadow" }, "rare" },  -- 496
  { "Serperior", { "forest", "meadow" }, "rare" },  -- 497
  { "Tepig", { "volcano", "meadow" }, "rare" },  -- 498
  { "Pignite", { "volcano", "meadow" }, "rare" },  -- 499
  { "Emboar", { "volcano", "meadow" }, "rare" },  -- 500
  { "Oshawott", { "lake", "sea" }, "rare" },  -- 501
  { "Dewott", { "lake", "sea" }, "rare" },  -- 502
  { "Samurott", { "lake", "sea" }, "rare" },  -- 503
  { "Patrat", { "meadow", "ruins" }, "common" },  -- 504
  { "Watchog", { "meadow", "ruins" }, "uncommon" },  -- 505
  { "Lillipup", { "meadow" }, "common" },  -- 506
  { "Herdier", { "meadow" }, "uncommon" },  -- 507
  { "Stoutland", { "meadow", "ice" }, "uncommon" },  -- 508
  { "Purrloin", { "ruins", "meadow" }, "common" },  -- 509
  { "Liepard", { "ruins", "meadow" }, "uncommon" },  -- 510
  { "Pansage", { "forest" }, "uncommon" },  -- 511
  { "Simisage", { "forest" }, "rare" },  -- 512
  { "Pansear", { "forest", "volcano" }, "uncommon" },  -- 513
  { "Simisear", { "forest", "volcano" }, "rare" },  -- 514
  { "Panpour", { "forest", "lake" }, "uncommon" },  -- 515
  { "Simipour", { "forest", "lake" }, "rare" },  -- 516
  { "Munna", { "ruins", "shrine" }, "uncommon" },  -- 517
  { "Musharna", { "ruins", "shrine" }, "uncommon" },  -- 518
  { "Pidove", { "meadow" }, "common" },  -- 519
  { "Tranquill", { "meadow", "forest" }, "uncommon" },  -- 520
  { "Unfezant", { "meadow", "forest" }, "uncommon" },  -- 521
  { "Blitzle", { "meadow" }, "common" },  -- 522
  { "Zebstrika", { "meadow" }, "uncommon" },  -- 523
  { "Roggenrola", { "grotto" }, "common" },  -- 524
  { "Boldore", { "grotto" }, "uncommon" },  -- 525
  { "Gigalith", { "grotto", "rocks" }, "rare" },  -- 526
  { "Woobat", { "grotto", "icecave" }, "common" },  -- 527
  { "Swoobat", { "grotto", "icecave" }, "uncommon" },  -- 528
  { "Drilbur", { "grotto" }, "uncommon" },  -- 529
  { "Excadrill", { "grotto" }, "uncommon" },  -- 530
  { "Audino", { "meadow", "forest" }, "uncommon" },  -- 531
  { "Timburr", { "ruins", "rocks" }, "common" },  -- 532
  { "Gurdurr", { "ruins", "rocks" }, "uncommon" },  -- 533
  { "Conkeldurr", { "ruins", "rocks" }, "rare" },  -- 534
  { "Tympole", { "lake" }, "common" },  -- 535
  { "Palpitoad", { "lake" }, "uncommon" },  -- 536
  { "Seismitoad", { "lake" }, "uncommon" },  -- 537
  { "Throh", { "forest", "meadow" }, "uncommon" },  -- 538
  { "Sawk", { "forest", "meadow" }, "uncommon" },  -- 539
  { "Sewaddle", { "forest" }, "common" },  -- 540
  { "Swadloon", { "forest" }, "uncommon" },  -- 541
  { "Leavanny", { "forest" }, "uncommon" },  -- 542
  { "Venipede", { "forest" }, "common" },  -- 543
  { "Whirlipede", { "forest" }, "uncommon" },  -- 544
  { "Scolipede", { "forest" }, "rare" },  -- 545
  { "Cottonee", { "meadow", "forest" }, "common" },  -- 546
  { "Whimsicott", { "meadow", "forest" }, "uncommon" },  -- 547
  { "Petilil", { "meadow", "forest" }, "common" },  -- 548
  { "Lilligant", { "meadow", "forest" }, "uncommon" },  -- 549
  { "Basculin", { "lake" }, "common" },  -- 550
  { "Sandile", { "desert" }, "common" },  -- 551
  { "Krokorok", { "desert" }, "uncommon" },  -- 552
  { "Krookodile", { "desert" }, "rare" },  -- 553
  { "Darumaka", { "desert", "volcano" }, "uncommon" },  -- 554
  { "Darmanitan", { "desert", "volcano" }, "rare" },  -- 555
  { "Maractus", { "desert" }, "uncommon" },  -- 556
  { "Dwebble", { "desert", "rocks" }, "common" },  -- 557
  { "Crustle", { "desert", "sea" }, "uncommon" },  -- 558
  { "Scraggy", { "desert", "ruins" }, "common" },  -- 559
  { "Scrafty", { "desert", "ruins" }, "uncommon" },  -- 560
  { "Sigilyph", { "desert", "ruins" }, "uncommon" },  -- 561
  { "Yamask", { "ruins", "desert" }, "common" },  -- 562
  { "Cofagrigus", { "ruins", "desert" }, "uncommon" },  -- 563
  { "Tirtouga", { "sea" }, "rare" },  -- 564
  { "Carracosta", { "sea" }, "rare" },  -- 565
  { "Archen", { "rocks" }, "rare" },  -- 566
  { "Archeops", { "rocks" }, "rare" },  -- 567
  { "Trubbish", { "ruins" }, "common" },  -- 568
  { "Garbodor", { "ruins" }, "uncommon" },  -- 569
  { "Zorua", { "ruins", "forest" }, "rare" },  -- 570
  { "Zoroark", { "forest", "ruins" }, "rare" },  -- 571
  { "Minccino", { "meadow" }, "common" },  -- 572
  { "Cinccino", { "meadow" }, "uncommon" },  -- 573
  { "Gothita", { "ruins", "shrine" }, "uncommon" },  -- 574
  { "Gothorita", { "ruins", "shrine" }, "uncommon" },  -- 575
  { "Gothitelle", { "ruins", "shrine" }, "rare" },  -- 576
  { "Solosis", { "ruins", "shrine" }, "uncommon" },  -- 577
  { "Duosion", { "ruins", "shrine" }, "uncommon" },  -- 578
  { "Reuniclus", { "ruins", "shrine" }, "rare" },  -- 579
  { "Ducklett", { "lake", "sea" }, "common" },  -- 580
  { "Swanna", { "lake", "sea" }, "uncommon" },  -- 581
  { "Vanillite", { "ice", "icecave" }, "common" },  -- 582
  { "Vanillish", { "ice" }, "uncommon" },  -- 583
  { "Vanilluxe", { "ice" }, "rare" },  -- 584
  { "Deerling", { "meadow", "forest" }, "common" },  -- 585
  { "Sawsbuck", { "meadow", "forest" }, "uncommon" },  -- 586
  { "Emolga", { "forest", "meadow" }, "common" },  -- 587
  { "Karrablast", { "forest" }, "uncommon" },  -- 588
  { "Escavalier", { "forest" }, "rare" },  -- 589
  { "Foongus", { "forest", "meadow" }, "common" },  -- 590
  { "Amoonguss", { "forest", "meadow" }, "uncommon" },  -- 591
  { "Frillish", { "sea" }, "common" },  -- 592
  { "Jellicent", { "sea" }, "uncommon" },  -- 593
  { "Alomomola", { "sea" }, "uncommon" },  -- 594
  { "Joltik", { "grotto" }, "common" },  -- 595
  { "Galvantula", { "grotto" }, "uncommon" },  -- 596
  { "Ferroseed", { "grotto" }, "common" },  -- 597
  { "Ferrothorn", { "grotto", "forest" }, "uncommon" },  -- 598
  { "Klink", { "grotto" }, "uncommon" },  -- 599
  { "Klang", { "grotto" }, "uncommon" },  -- 600
  { "Klinklang", { "grotto" }, "rare" },  -- 601
  { "Tynamo", { "grotto", "sea" }, "uncommon" },  -- 602
  { "Eelektrik", { "grotto", "sea" }, "uncommon" },  -- 603
  { "Eelektross", { "grotto", "sea" }, "rare" },  -- 604
  { "Elgyem", { "shrine", "ruins" }, "uncommon" },  -- 605
  { "Beheeyem", { "shrine", "ruins" }, "uncommon" },  -- 606
  { "Litwick", { "shrine" }, "common" },  -- 607
  { "Lampent", { "shrine" }, "uncommon" },  -- 608
  { "Chandelure", { "shrine" }, "rare" },  -- 609
  { "Axew", { "grotto" }, "rare" },  -- 610
  { "Fraxure", { "grotto" }, "rare" },  -- 611
  { "Haxorus", { "grotto" }, "rare" },  -- 612
  { "Cubchoo", { "ice", "icecave" }, "common" },  -- 613
  { "Beartic", { "ice", "icecave" }, "uncommon" },  -- 614
  { "Cryogonal", { "icecave" }, "rare" },  -- 615
  { "Shelmet", { "lake", "forest" }, "common" },  -- 616
  { "Accelgor", { "lake", "forest" }, "rare" },  -- 617
  { "Stunfisk", { "lake" }, "uncommon" },  -- 618
  { "Mienfoo", { "rocks", "meadow" }, "common" },  -- 619
  { "Mienshao", { "rocks", "meadow" }, "uncommon" },  -- 620
  { "Druddigon", { "grotto", "rocks" }, "rare" },  -- 621
  { "Golett", { "ruins", "shrine" }, "uncommon" },  -- 622
  { "Golurk", { "ruins", "shrine" }, "uncommon" },  -- 623
  { "Pawniard", { "ruins", "rocks" }, "uncommon" },  -- 624
  { "Bisharp", { "ruins", "rocks" }, "rare" },  -- 625
  { "Bouffalant", { "meadow" }, "uncommon" },  -- 626
  { "Rufflet", { "rocks", "meadow" }, "uncommon" },  -- 627
  { "Braviary", { "rocks", "meadow" }, "rare" },  -- 628
  { "Vullaby", { "rocks", "desert" }, "uncommon" },  -- 629
  { "Mandibuzz", { "rocks", "desert" }, "rare" },  -- 630
  { "Heatmor", { "grotto", "volcano" }, "uncommon" },  -- 631
  { "Durant", { "grotto" }, "uncommon" },  -- 632
  { "Deino", { "grotto" }, "rare" },  -- 633
  { "Zweilous", { "grotto" }, "rare" },  -- 634
  { "Hydreigon", { "grotto", "rocks" }, "rare" },  -- 635
  { "Larvesta", { "forest", "desert" }, "rare" },  -- 636
  { "Volcarona", { "desert", "ruins" }, "rare" },  -- 637
  { "Cobalion", {  }, "never" },  -- 638
  { "Terrakion", {  }, "never" },  -- 639
  { "Virizion", {  }, "never" },  -- 640
  { "Tornadus", {  }, "never" },  -- 641
  { "Thundurus", {  }, "never" },  -- 642
  { "Reshiram", {  }, "never" },  -- 643
  { "Zekrom", {  }, "never" },  -- 644
  { "Landorus", {  }, "never" },  -- 645
  { "Kyurem", {  }, "never" },  -- 646
  { "Keldeo", {  }, "never" },  -- 647
  { "Meloetta", {  }, "never" },  -- 648
  { "Genesect", {  }, "never" },  -- 649
  { "Chespin", { "forest" }, "rare" },  -- 650
  { "Quilladin", { "forest" }, "rare" },  -- 651
  { "Chesnaught", { "forest" }, "rare" },  -- 652
  { "Fennekin", { "forest", "volcano" }, "rare" },  -- 653
  { "Braixen", { "forest", "volcano" }, "rare" },  -- 654
  { "Delphox", { "forest", "shrine" }, "rare" },  -- 655
  { "Froakie", { "lake" }, "rare" },  -- 656
  { "Frogadier", { "lake" }, "rare" },  -- 657
  { "Greninja", { "lake", "forest" }, "rare" },  -- 658
  { "Bunnelby", { "meadow" }, "common" },  -- 659
  { "Diggersby", { "meadow" }, "uncommon" },  -- 660
  { "Fletchling", { "meadow", "forest" }, "common" },  -- 661
  { "Fletchinder", { "meadow", "volcano" }, "uncommon" },  -- 662
  { "Talonflame", { "meadow", "volcano" }, "rare" },  -- 663
  { "Scatterbug", { "meadow", "forest" }, "common" },  -- 664
  { "Spewpa", { "meadow", "forest" }, "common" },  -- 665
  { "Vivillon", { "meadow" }, "uncommon" },  -- 666
  { "Litleo", { "meadow" }, "uncommon" },  -- 667
  { "Pyroar", { "meadow" }, "uncommon" },  -- 668
  { "Flabébé", { "meadow" }, "common" },  -- 669
  { "Floette", { "meadow" }, "uncommon" },  -- 670
  { "Florges", { "meadow", "shrine" }, "rare" },  -- 671
  { "Skiddo", { "meadow", "rocks" }, "uncommon" },  -- 672
  { "Gogoat", { "meadow", "rocks" }, "uncommon" },  -- 673
  { "Pancham", { "forest", "meadow" }, "uncommon" },  -- 674
  { "Pangoro", { "forest", "meadow" }, "uncommon" },  -- 675
  { "Furfrou", { "meadow" }, "uncommon" },  -- 676
  { "Espurr", { "ruins" }, "uncommon" },  -- 677
  { "Meowstic", { "ruins", "shrine" }, "uncommon" },  -- 678
  { "Honedge", { "shrine", "ruins" }, "uncommon" },  -- 679
  { "Doublade", { "shrine", "ruins" }, "uncommon" },  -- 680
  { "Aegislash", { "shrine", "ruins" }, "rare" },  -- 681
  { "Spritzee", { "meadow", "shrine" }, "uncommon" },  -- 682
  { "Aromatisse", { "meadow", "shrine" }, "uncommon" },  -- 683
  { "Swirlix", { "meadow", "shrine" }, "uncommon" },  -- 684
  { "Slurpuff", { "meadow", "shrine" }, "uncommon" },  -- 685
  { "Inkay", { "sea" }, "uncommon" },  -- 686
  { "Malamar", { "sea" }, "uncommon" },  -- 687
  { "Binacle", { "sea" }, "common" },  -- 688
  { "Barbaracle", { "sea" }, "uncommon" },  -- 689
  { "Skrelp", { "sea" }, "uncommon" },  -- 690
  { "Dragalge", { "sea" }, "uncommon" },  -- 691
  { "Clauncher", { "sea" }, "uncommon" },  -- 692
  { "Clawitzer", { "sea" }, "uncommon" },  -- 693
  { "Helioptile", { "desert" }, "common" },  -- 694
  { "Heliolisk", { "desert" }, "uncommon" },  -- 695
  { "Tyrunt", { "rocks" }, "rare" },  -- 696
  { "Tyrantrum", { "rocks" }, "rare" },  -- 697
  { "Amaura", { "ice" }, "rare" },  -- 698
  { "Aurorus", { "ice" }, "rare" },  -- 699
  { "Sylveon", { "shrine", "meadow" }, "rare" },  -- 700
  { "Hawlucha", { "rocks", "forest" }, "uncommon" },  -- 701
  { "Dedenne", { "forest" }, "uncommon" },  -- 702
  { "Carbink", { "grotto", "shrine" }, "rare" },  -- 703
  { "Goomy", { "lake", "forest" }, "rare" },  -- 704
  { "Sliggoo", { "lake", "forest" }, "rare" },  -- 705
  { "Goodra", { "lake" }, "rare" },  -- 706
  { "Klefki", { "ruins" }, "uncommon" },  -- 707
  { "Phantump", { "shrine", "forest" }, "uncommon" },  -- 708
  { "Trevenant", { "shrine", "forest" }, "uncommon" },  -- 709
  { "Pumpkaboo", { "shrine", "forest" }, "uncommon" },  -- 710
  { "Gourgeist", { "shrine", "forest" }, "uncommon" },  -- 711
  { "Bergmite", { "icecave", "ice" }, "common" },  -- 712
  { "Avalugg", { "icecave", "ice" }, "uncommon" },  -- 713
  { "Noibat", { "grotto" }, "uncommon" },  -- 714
  { "Noivern", { "grotto" }, "rare" },  -- 715
  { "Xerneas", {  }, "never" },  -- 716
  { "Yveltal", {  }, "never" },  -- 717
  { "Zygarde", {  }, "never" },  -- 718
  { "Diancie", {  }, "never" },  -- 719
  { "Hoopa", {  }, "never" },  -- 720
  { "Volcanion", {  }, "never" },  -- 721
  { "Rowlet", { "forest" }, "rare" },  -- 722
  { "Dartrix", { "forest" }, "rare" },  -- 723
  { "Decidueye", { "forest", "shrine" }, "rare" },  -- 724
  { "Litten", { "volcano" }, "rare" },  -- 725
  { "Torracat", { "volcano" }, "rare" },  -- 726
  { "Incineroar", { "volcano" }, "rare" },  -- 727
  { "Popplio", { "sea", "lake" }, "rare" },  -- 728
  { "Brionne", { "sea", "lake" }, "rare" },  -- 729
  { "Primarina", { "sea", "lake" }, "rare" },  -- 730
  { "Pikipek", { "forest" }, "common" },  -- 731
  { "Trumbeak", { "forest" }, "uncommon" },  -- 732
  { "Toucannon", { "forest" }, "uncommon" },  -- 733
  { "Yungoos", { "meadow", "ruins" }, "common" },  -- 734
  { "Gumshoos", { "meadow", "ruins" }, "uncommon" },  -- 735
  { "Grubbin", { "forest", "meadow" }, "common" },  -- 736
  { "Charjabug", { "meadow" }, "uncommon" },  -- 737
  { "Vikavolt", { "forest" }, "rare" },  -- 738
  { "Crabrawler", { "lake", "sea" }, "common" },  -- 739
  { "Crabominable", { "ice" }, "uncommon" },  -- 740
  { "Oricorio", { "meadow" }, "uncommon" },  -- 741
  { "Cutiefly", { "meadow" }, "common" },  -- 742
  { "Ribombee", { "meadow" }, "uncommon" },  -- 743
  { "Rockruff", { "rocks", "grotto" }, "uncommon" },  -- 744
  { "Lycanroc", { "rocks" }, "uncommon" },  -- 745
  { "Wishiwashi", { "sea", "lake" }, "common" },  -- 746
  { "Mareanie", { "sea" }, "common" },  -- 747
  { "Toxapex", { "sea" }, "uncommon" },  -- 748
  { "Mudbray", { "meadow" }, "common" },  -- 749
  { "Mudsdale", { "meadow" }, "uncommon" },  -- 750
  { "Dewpider", { "lake" }, "common" },  -- 751
  { "Araquanid", { "lake" }, "uncommon" },  -- 752
  { "Fomantis", { "forest", "meadow" }, "common" },  -- 753
  { "Lurantis", { "forest" }, "uncommon" },  -- 754
  { "Morelull", { "forest", "shrine" }, "common" },  -- 755
  { "Shiinotic", { "forest", "shrine" }, "uncommon" },  -- 756
  { "Salandit", { "volcano" }, "uncommon" },  -- 757
  { "Salazzle", { "volcano" }, "rare" },  -- 758
  { "Stufful", { "forest", "meadow" }, "uncommon" },  -- 759
  { "Bewear", { "forest", "meadow" }, "rare" },  -- 760
  { "Bounsweet", { "forest" }, "common" },  -- 761
  { "Steenee", { "forest" }, "uncommon" },  -- 762
  { "Tsareena", { "forest" }, "rare" },  -- 763
  { "Comfey", { "forest", "shrine" }, "uncommon" },  -- 764
  { "Oranguru", { "forest", "shrine" }, "uncommon" },  -- 765
  { "Passimian", { "forest" }, "uncommon" },  -- 766
  { "Wimpod", { "sea", "grotto" }, "uncommon" },  -- 767
  { "Golisopod", { "sea", "grotto" }, "rare" },  -- 768
  { "Sandygast", { "desert", "sea" }, "uncommon" },  -- 769
  { "Palossand", { "desert", "sea" }, "uncommon" },  -- 770
  { "Pyukumuku", { "sea" }, "uncommon" },  -- 771
  { "Type: Null", {  }, "never" },  -- 772
  { "Silvally", {  }, "never" },  -- 773
  { "Minior", { "rocks", "shrine" }, "uncommon" },  -- 774
  { "Komala", { "forest" }, "uncommon" },  -- 775
  { "Turtonator", { "volcano" }, "rare" },  -- 776
  { "Togedemaru", { "rocks" }, "uncommon" },  -- 777
  { "Mimikyu", { "ruins", "shrine" }, "rare" },  -- 778
  { "Bruxish", { "sea", "lake" }, "uncommon" },  -- 779
  { "Drampa", { "rocks", "ice" }, "rare" },  -- 780
  { "Dhelmise", { "sea" }, "rare" },  -- 781
  { "Jangmo-o", { "rocks" }, "rare" },  -- 782
  { "Hakamo-o", { "rocks" }, "rare" },  -- 783
  { "Kommo-o", { "rocks" }, "rare" },  -- 784
  { "Tapu Koko", {  }, "never" },  -- 785
  { "Tapu Lele", {  }, "never" },  -- 786
  { "Tapu Bulu", {  }, "never" },  -- 787
  { "Tapu Fini", {  }, "never" },  -- 788
  { "Cosmog", {  }, "never" },  -- 789
  { "Cosmoem", {  }, "never" },  -- 790
  { "Solgaleo", {  }, "never" },  -- 791
  { "Lunala", {  }, "never" },  -- 792
  { "Nihilego", {  }, "never" },  -- 793
  { "Buzzwole", {  }, "never" },  -- 794
  { "Pheromosa", {  }, "never" },  -- 795
  { "Xurkitree", {  }, "never" },  -- 796
  { "Celesteela", {  }, "never" },  -- 797
  { "Kartana", {  }, "never" },  -- 798
  { "Guzzlord", {  }, "never" },  -- 799
  { "Necrozma", {  }, "never" },  -- 800
  { "Magearna", {  }, "never" },  -- 801
  { "Marshadow", {  }, "never" },  -- 802
  { "Poipole", {  }, "never" },  -- 803
  { "Naganadel", {  }, "never" },  -- 804
  { "Stakataka", {  }, "never" },  -- 805
  { "Blacephalon", {  }, "never" },  -- 806
  { "Zeraora", {  }, "never" },  -- 807
}
-- HABITAT END
-- WHO SHOWS UP HOW OFTEN (round 6, tester 2026-12-01: "almost every non-legendary Pokemon of all generations"): every species of the
-- playthrough that has a place in the table (or, from another mod, a type) appears, in every stage of its family. A species' chance is
-- its STAGE's weight times its table rarity: first stages are common, middle stages less so, fully evolved Pokemon rare; Pokemon that
-- do not evolve sit in between. Evolved Pokemon come at higher levels (at least the level their family evolves at) and are harder to
-- catch (CATCH_PERCENT scales the species' own catch rate). The starters and the strongest families (base stats 600: Dragonite,
-- Tyranitar, Garchomp...) are rarer still.
local STAGE_WEIGHT = { first = 100, single = 60, middle = 35, final = 8 }   -- (round 7: final 12 -> 8: with the Shadow Pokemon out, about 1 in 25 again)
local TIER_PERCENT = { common = 100, uncommon = 45, rare = 15 }
-- LEVELS (round 7, tester 2026-12-01: "levels 10 to about 60, higher levels rarer"): every meeting draws a level from one curve, the same in
-- every place: LEVEL_BANDS = { lowest, highest, chance in 100 }. An evolved Pokemon is never below the level its family evolves at (by level;
-- by stone, trade or friendship: STAGE_MIN): when the curve gives less, it comes at that level or up to 4 above.
-- Round 17 (tester: "an incredibly low chance of anything over level 30; over 20 rarer / tougher but possible"): chances in 1000, not 100:
-- 10-20 73.2 %, 21-25 21.5 %, 26-30 5 %, 31-40 0.2 %, 41-60 0.1 %.
local LEVEL_BANDS = { { 10, 20, 732 }, { 21, 25, 215 }, { 26, 30, 50 }, { 31, 40, 2 }, { 41, 60, 1 } }
local STAGE_MIN = { first = 10, single = 10, middle = 18, final = 26 }   -- (evolved by something else than a level)
local CATCH_PERCENT = { first = 130, single = 100, middle = 80, final = 60 }
local MAX_LEVEL = 60
local STARTERS = { "Bulbasaur", "Charmander", "Squirtle", "Chikorita", "Cyndaquil", "Totodile", "Treecko", "Torchic", "Mudkip", "Turtwig",
                   "Chimchar", "Piplup", "Snivy", "Tepig", "Oshawott", "Chespin", "Fennekin", "Froakie", "Rowlet", "Litten", "Popplio" }
local STARTER_PERCENT = 30              -- a starter family's chance against the others of its stage
local STRONG_LINE, STRONG_PERCENT = 600, 40   -- a family whose strongest member has base stats this high: this much as often
-- LEAVE_OUT_XD = true: the Gen 1-3 families you can get in a normal XD playthrough (Shadow Pokemon, Poke Spots, gifts) stay out, as in
-- rounds 2 to 5. Off since round 6 (tester: almost every Pokemon).
local LEAVE_OUT_XD = false
local IN_XD = { "Sandshrew", "Gligar", "Trapinch", "Hoppip", "Phanpy", "Surskit", "Zubat", "Aron", "Wooper", "Munchlax", "Bonsly",
                "Eevee", "Togepi", "Elekid", "Meditite", "Shuckle", "Pikachu" }
local FIRST_PACK_SPECIES = 415          -- species numbers from here on come from the Gen 4 / Gen 5-7 packs
-- Later generations' new members of older families (the packs keep these links in a list of their own, not in the older species' rows):
-- { new member, the one it comes from }. Without them Froslass or Magmortar would count as Pokemon that do not evolve.
local CROSS_GEN = {
  { "Ambipom", "Aipom" }, { "Mismagius", "Misdreavus" }, { "Honchkrow", "Murkrow" }, { "Weavile", "Sneasel" }, { "Magnezone", "Magneton" },
  { "Lickilicky", "Lickitung" }, { "Rhyperior", "Rhydon" }, { "Tangrowth", "Tangela" }, { "Electivire", "Electabuzz" }, { "Magmortar", "Magmar" },
  { "Togekiss", "Togetic" }, { "Yanmega", "Yanma" }, { "Leafeon", "Eevee" }, { "Glaceon", "Eevee" }, { "Sylveon", "Eevee" }, { "Gliscor", "Gligar" },
  { "Mamoswine", "Piloswine" }, { "Porygon-Z", "Porygon2" }, { "Gallade", "Kirlia" }, { "Probopass", "Nosepass" }, { "Dusknoir", "Dusclops" },
  { "Froslass", "Snorunt" }, { "Roserade", "Roselia" }, { "Budew", nil, "Roselia" }, { "Mime Jr.", nil, "Mr. Mime" }, { "Happiny", nil, "Chansey" },
  { "Munchlax", nil, "Snorlax" }, { "Bonsly", nil, "Sudowoodo" }, { "Mantyke", nil, "Mantine" }, { "Chingling", nil, "Chimecho" },
}

local lists = nil   -- biome -> { total = sum of weights, { id, lo, hi, w, stage, catch } ... }

local function bst(s) return s.hp + s.attack + s.defense + s.sp_attack + s.sp_defense + s.speed end

local function build_lists()
  if lists ~= nil then return lists end
  lists = {}
  for b, _ in pairs(BIOME_LEVELS) do lists[b] = { total = 0 } end
  local info, from, n = {}, {}, 0
  local id = 1
  while true do
    local s = species_info(id)
    if s == nil then break end
    info[id] = s
    n = id
    for _, e in ipairs(s.evolutions or {}) do if from[e.species] == nil then from[e.species] = { id = id, kind = e.kind, value = e.value } end end
    id = id + 1
  end
  local has_evo = {}
  for _, c in ipairs(CROSS_GEN) do   -- (a baby: { baby, nil, the one it grows into })
    local child, parent = find("species", c[3] or c[1]), find("species", c[2] or c[1])
    if child ~= nil and parent ~= nil and from[child] == nil then from[child] = { id = parent, kind = 0, value = 0 }; has_evo[parent] = true end
  end
  local function root(x) local k = 0; while from[x] ~= nil and k < 4 do x = from[x].id; k = k + 1 end; return x end
  -- the level a species is met from: the highest level-up evolution level on the way from its first stage (4 = by level)
  local function evo_level(x)
    local lv, k = 0, 0
    while from[x] ~= nil and k < 4 do
      if from[x].kind == 4 and from[x].value > lv then lv = from[x].value end
      x = from[x].id; k = k + 1
    end
    return lv
  end
  local top = {}
  for x = 1, n do
    local s = info[x]
    if s ~= nil and bst(s) > 0 then local r = root(x); top[r] = math.max(top[r] or 0, bst(s)) end
  end
  local starter = {}
  for _, name in ipairs(STARTERS) do local x = find("species", name); if x ~= nil then starter[x] = true end end
  local skip_family, skip = {}, {}
  local hab = {}
  for _, h in ipairs(HABITAT) do
    local x = find("species", h[1])
    if x ~= nil then
      if h[3] == "never" then skip[x] = true else hab[x] = h end
    end
  end
  if LEAVE_OUT_XD then
    for _, name in ipairs(IN_XD) do local x = find("species", name); if x ~= nil then skip_family[root(x)] = true end end
  end
  local row, shadows = 1, 0
  while true do                                   -- the Shadow Pokemon of the game: never met here (round 7, tester: XD's own species
    local x = shadow_species(row)                 -- stay only when they are not Shadow Pokemon in XD); their families only with LEAVE_OUT_XD
    if x == nil then break end
    if x > 0 and not skip[x] then skip[x] = true; shadows = shadows + 1 end
    if x > 0 and LEAVE_OUT_XD then skip_family[root(x)] = true end
    row = row + 1
  end
  local count, by_stage = 0, { first = 0, single = 0, middle = 0, final = 0 }
  for x = 1, n do
    local s = info[x]
    local total = s ~= nil and bst(s) or 0
    local r = root(x)
    local ok = total > 0 and not skip[x] and name_of("species", x) ~= nil
    if ok and x < FIRST_PACK_SPECIES and skip_family[r] then ok = false end
    if ok and hab[x] == nil and skip[r] then ok = false end           -- (a form or relative of a legendary the table does not name)
    if ok and hab[x] == nil then                                      -- a pack's extra form (CHARIZARD_MEGA_X, ARCEUS_FIRE...): only Alolan forms
      local nm = name_of("species", x)
      local base, suffix = nil, nil                                   -- (the sandbox has no string patterns: by hand)
      for i = 1, string.len(nm) do
        if string.sub(nm, i, i) == "_" then
          if base == nil then base = string.sub(nm, 1, i - 1) end
          suffix = string.sub(nm, i + 1)
        end
      end
      if base ~= nil and find("species", base) ~= nil and suffix ~= "ALOLA" then ok = false end
    end
    if ok then
      local evolves = #(s.evolutions or {}) > 0 or has_evo[x] == true
      local stage
      if from[x] == nil then stage = evolves and "first" or "single" else stage = evolves and "middle" or "final" end
      -- a strong Pokemon that does not evolve (or whose evolution by stone or trade the data does not link: Aegislash, Chandelure) is met
      -- like a fully evolved one
      if stage == "single" and total >= 480 then stage = "final" end
      local tier
      local places = {}
      local h = hab[x]
      if h ~= nil then
        tier = h[3]
        for _, b in ipairs(h[2]) do if BIOME_LEVELS[b] ~= nil then table.insert(places, b) end end
        if #places == 0 and h[2][1] ~= nil and FALLBACK[h[2][1]] ~= nil then table.insert(places, FALLBACK[h[2][1]]) end
      else
        -- a species the table does not know (another mod's): by its stats and its types
        if total >= 450 then tier = "rare" elseif total >= 330 then tier = "uncommon" else tier = "common" end
        for i, t in ipairs(s.types or {}) do
          if i == 1 or (t ~= 2 and t ~= 3 and t ~= s.types[1]) then
            for _, b in ipairs(TYPE_BIOMES[t] or (t >= 18 and { "meadow" } or {})) do table.insert(places, b) end
          end
        end
      end
      if TIER_PERCENT[tier] ~= nil then
        local w = STAGE_WEIGHT[stage] * TIER_PERCENT[tier]
        if starter[r] then w = w * STARTER_PERCENT // 100 end
        if (top[r] or 0) >= STRONG_LINE then w = w * STRONG_PERCENT // 100 end
        w = math.max(1, w // 10)
        local seen = {}
        for _, b in ipairs(places) do
          if not seen[b] then
            seen[b] = true
            local need = evo_level(x)
            if need <= 0 or stage == "first" or stage == "single" then need = STAGE_MIN[stage] end
            local lo, hi = math.min(need, 28), MAX_LEVEL            -- (round 17: a species that evolves later still shows up at 28 at most)
            local l = lists[b]
            table.insert(l, { id = x, lo = lo, hi = hi, w = w, stage = stage, catch = CATCH_PERCENT[stage] })
            l.total = l.total + w
            count = count + 1
            by_stage[stage] = by_stage[stage] + 1
          end
        end
      end
    end
  end
  for b, l in pairs(lists) do log("safari: " .. b .. ": " .. #l .. " kinds") end
  log("safari: Shadow Pokemon of the game left out:", shadows)
  log("safari: encounter lists built from", n, "species,", count, "places (first " .. by_stage.first .. ", single " .. by_stage.single ..
      ", middle " .. by_stage.middle .. ", final " .. by_stage.final .. ")")
  return lists
end

local function pick(biome, only)
  local l = build_lists()[biome]
  if l == nil or l.total <= 0 then return nil end
  local total = l.total
  if only ~= nil then   -- (round 25: only the kinds `only(species)` says yes to, at their usual weights: the pond's swimmers)
    total = 0
    for _, m in ipairs(l) do if only(m.id) then total = total + m.w end end
    if total <= 0 then return nil end
  end
  local r = random_int(total)
  for _, m in ipairs(l) do
    if only == nil or only(m.id) then r = r - m.w end
    if r <= 0 and (only == nil or only(m.id)) then
      -- the level: a band of the curve, a level in it; never below the species' own lowest (then that or up to 4 above)
      local k, lv = random_int(1000), LEVEL_BANDS[#LEVEL_BANDS][1]
      for _, band in ipairs(LEVEL_BANDS) do
        if k <= band[3] then lv = random_int(band[1], band[2]); break end
        k = k - band[3]
      end
      if lv < m.lo then lv = math.min(m.lo + random_int(0, m.lo >= 28 and 0 or 4), m.hi) end   -- (round 17: nothing is pushed past 30 by this)
      return m.id, lv, m.stage, m.catch
    end
  end
  return nil
end

local function inside(b, x, z) return x >= b[1] and x <= b[3] and z >= b[2] and z <= b[4] end


-- inside a patch: its box, then its soft outline (poly = x1, z1, x2, z2, ...; the even-odd rule, as the room tool places the grass)
local function in_patch(p, x, z)
  if not inside(p.box, x, z) then return false end
  local poly = p.poly
  if poly == nil then return true end
  local n, odd = #poly // 2, false
  local j = n
  for i = 1, n do
    local xi, zi, xj, zj = poly[2 * i - 1], poly[2 * i], poly[2 * j - 1], poly[2 * j]
    if (zi > z) ~= (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi then odd = not odd end
    j = i
  end
  return odd
end

-- (round 25) the garden's pond: inside its water, and the nearest point of its shore
local POND_PATCH = (function()
  local b = { 1e9, 1e9, -1e9, -1e9 }
  for i = 1, #POND.poly, 2 do
    b[1], b[2] = math.min(b[1], POND.poly[i]), math.min(b[2], POND.poly[i + 1])
    b[3], b[4] = math.max(b[3], POND.poly[i]), math.max(b[4], POND.poly[i + 1])
  end
  return { box = b, poly = POND.poly }
end)()
local function pond_shore(x, z)   -- the nearest point of the water's edge: its distance, x, z
  local poly, best, bx, bz = POND.poly, 1e18, x, z
  local n = #poly // 2
  for i = 1, n do
    local j = i % n + 1
    local ax, az, cx, cz = poly[2 * i - 1], poly[2 * i], poly[2 * j - 1], poly[2 * j]
    local dx, dz = cx - ax, cz - az
    local l = dx * dx + dz * dz
    local t = l > 0 and math.max(0, math.min(1, ((x - ax) * dx + (z - az) * dz) / l)) or 0
    local px, pz = ax + t * dx, az + t * dz
    local d = (x - px) ^ 2 + (z - pz) ^ 2
    if d < best then best, bx, bz = d, px, pz end
  end
  return math.sqrt(best), bx, bz
end
local function in_water(x, z) return in_patch(POND_PATCH, x, z) end
local function in_pond(rm, x, z, grow)   -- in the water, or within `grow` units of it
  if rm ~= POND.room then return false end
  if in_water(x, z) then return true end
  return (grow or 0) > 0 and pond_shore(x, z) < grow
end

-- where a step is: the biome whose grass (or grotto floor) is there, or nil
local function grass_at(x, z, rm)
  if rm == 1 then
    for _, b in ipairs(PATHS) do if inside(b, x, z) then return nil end end
    local dx, dz = x - GROTTO[1], z - GROTTO[2]
    if dx * dx + dz * dz <= GROTTO[3] * GROTTO[3] then return "grotto", "grotto" end
  end
  for _, p in ipairs(PATCHES) do if p.room == rm and not p.roam_only and in_patch(p, x, z) then return p.biome, p.name end end
  return nil
end

-- which part of the Safari the hero is in: 1 the garden, 2 the far side (ruins, shrine, ice)
local function room_now(p)
  if p.floor == room("safari_wilds") then return 2 end
  if p.floor == room("safari_icecave") then return 3 end      -- (round 7: the frosty cave)
  return 1
end

-- --------------------------------------------------------------- the visit -------------------------------------------------------------
local pending = nil      -- { species, level, biome } waiting for the room script's next frame; "end" = the visit is over
local current = nil      -- the battle running now

-- --------------------------------------------------------- how Pokemon appear (round 9) -------------------------------------------------
-- In the TALL GRASS (a step can start a battle) and/or ROAMING: Pokemon you can see walking about their part of the Safari; walking into one
-- starts its battle. The player chooses with the guide in the lobby ("How Pokemon appear"); kept as the mod's saved number "appear":
-- 0 both (the default), 1 only in the tall grass, 2 only roaming. Both kinds take their Pokemon from the same lists (pick()): the same
-- species per place, levels and chances. The models are the game's own battle models (field_pokemon{...}: draw-only, the port loads them).
local APPEAR_NAMES = { [0] = "in the tall grass and walking about", [1] = "only in the tall grass", [2] = "only walking about" }
local function appear() local a = value_get("appear"); return (a == 1 or a == 2) and a or 0 end
-- (round 10, tester 2026-12-01: sporadic and random each visit, never popping up in front of the hero.) The numbers, at the game's 30 frames a
-- second (docs/modding/safari-zone.md "Roaming Pokemon: the numbers"):
local ROAM_SLOTS = 8                   -- at most this many alive at once (the port's field_pokemon slots; round 22: was 4)
local NEAR_MAX, NEAR_R = 4, 60         -- ... but at most this many within NEAR_R units of the hero (round 22, tester: more than 4, just not all on screen)
local ROAM_WANT = {                    -- per room, the chances (in 100) of wanting 0, 1, 2, 3, 4 roaming Pokemon: drawn again every 30-60 s
  { 0, 0, 0, 0, 10, 30, 40, 20, 0 },   -- the garden (seven parts: big); round 25: 4 to 7 (was 0 to 8: "a little light at times")
  { 0, 0, 0, 0, 10, 30, 40, 20, 0 },   -- the far side (three wide bands)
  { 0, 0, 20, 60, 20, 0, 0, 0, 0 },    -- the frosty cave (small): 2 to 4
}
local WANT_EVERY = { 900, 1800 }       -- frames between two draws of the wanted number
-- (round 24: ROAM_AROUND 40, the open ground round a patch where its Pokemon walked too, is HOME_MARGIN below)
local SPAWN_EVERY = { 30, 90 }         -- frames between two new ones while fewer than wanted (1-3 s; round 21: 1.5-4.5 s; round 25: faster)
local SPAWN_EVERY_SHORT = { 12, 36 }   -- ... while two or more are missing (round 25: the numbers fill up again quickly)
local LONELY = 150                     -- (round 25) frames with no roamer within LONELY_R of the hero: one comes at once (out of sight)
local LONELY_R = 130
local APART = 35                       -- (round 25) a new one appears at least this far from any other (was 20: clumps)
local SPAWN_FAR = 170                 -- (round 22) the far ring's outer edge, used while the hero already has NEAR_MAX round him
local SPAWN_NEAR, SPAWN_MIN = 110, 35  -- a new one appears in tall grass this near the hero, never closer than SPAWN_MIN, and never in view
                                       -- (the game's camera sees only about 30 units round the hero: just out of view is close by)
local COOLDOWN = 150                   -- frames without a new one after a battle or on entering (5 s); the room starts with up to half of the wanted
                                       -- number already there, out of sight
local GONE_FAR = 420                   -- one further than this goes at once
local GONE_UNSEEN, GONE_UNSEEN_NEAR = 600, 180   -- one out of view for 20 s and further than 180 goes
local LIFE = { 1350, 3600 }            -- frames one stays at most (45-120 s); then it goes as soon as it is out of view
local WALK, RUN = 45, 125              -- hundredths of a unit a frame: walking, and running to a far spot (the port picks walk or run by
                                       -- the speed as for a follower: above 1.15 a frame it runs, so a run must be faster than that)
local RUN_FROM = 110                   -- a spot further away than this is run to
-- (round 24, the owner: "they don't look naturally roaming") HOW ONE WANDERS: it stays in its own patch of grass and a narrow strip round it
-- (HOME_MARGIN), goes in short hops (HOP: from a few units to about two body lengths), speeds up and slows down (EASE), turns to face where it
-- goes before it sets off, rests between hops (REST, now and then a long one: LONG_REST) and looks about while resting (LOOK). Its walk speed
-- follows its size (walk_speed: a small one patters slowly, a big one strides further a frame); the port plays the walk at the rate its feet
-- keep up with (pack_locomotion.cpp), so nothing slides. Pokemon that cannot walk on land (fish, jellyfish, whales: NO_LAND) are only met in
-- the grass of their place, never walking about.
local HOME_MARGIN = 12                 -- units of open ground round its own patch where it may walk (round 10-23: 40, and lake ones only inside)
local HOP = { 8, 26 }                  -- a hop: this far (units), plus up to half its height more
local HOP_FAR = 20                     -- in 100: the next spot anywhere in its home instead of a hop
local EASE = 0.08                      -- a frame's change of speed (units a frame): about 6 frames to full walking speed
local REST, LONG_REST, LONG_EVERY = { 45, 150 }, { 210, 450 }, 25   -- frames resting after a hop; LONG_EVERY in 100 a long one
local LOOK = { 50, 110 }               -- frames between two looks about while resting (a turn of 25-80 degrees, back and forth)
local SET_OFF = 10                     -- frames standing, turned to its new spot, before it walks
local function walk_speed(height)      -- units a frame: 7 units tall 0.30, the hero's size (17) 0.44, 38 units 0.66
  local h = height or 16
  return math.max(0.28, math.min(0.66, 0.20 + 0.0125 * h + 0.0001 * h * h))
end
local function run_speed(height) return math.max(1.25, walk_speed(height) * 2.6) end
local NO_LAND = {}                     -- species numbers (filled from the names below when the lists are built)
local NO_LAND_NAMES = {
  "Tentacool", "Tentacruel", "Shellder", "Cloyster", "Horsea", "Seadra", "Goldeen", "Seaking", "Staryu", "Starmie", "Magikarp", "Gyarados",
  "Lapras", "Omanyte", "Omastar", "Dratini", "Dragonair", "Chinchou", "Lanturn", "Qwilfish", "Corsola", "Remoraid", "Octillery", "Mantine",
  "Kingdra", "Carvanha", "Sharpedo", "Wailmer", "Wailord", "Barboach", "Whiscash", "Feebas", "Milotic", "Clamperl", "Huntail", "Gorebyss",
  "Relicanth", "Luvdisc", "Lileep", "Cradily", "Finneon", "Lumineon", "Mantyke", "Basculin", "Frillish", "Jellicent", "Alomomola",
  "Tynamo", "Eelektrik", "Eelektross", "Skrelp", "Dragalge", "Wishiwashi", "Pyukumuku", "Dhelmise", "Bruxish",
}
local no_land_made = false
local function no_land(species)
  if not no_land_made then
    no_land_made = true
    for _, nm in ipairs(NO_LAND_NAMES) do local x = find("species", nm); if x ~= nil then NO_LAND[x] = true end end
  end
  return NO_LAND[species] == true
end
local TOUCH = 11                       -- this close to the hero = touched: the battle starts
-- The size (round 10, tester: like follower mods and the newer games): the species' real height (tenths of a metre) next to the hero's (about
-- 1.5 m = 17 units), the curve flattened (power 0.65) so tiny ones stay visible and huge ones do not dwarf the place, between 7 and 38 units.
local HERO_UNITS, HERO_TENTHS, SIZE_POWER, SIZE_MIN, SIZE_MAX = 17, 15, 0.65, 7, 38
local function roam_height(species)
  local s = species_info(species)
  local h = s ~= nil and s.height or 0
  if h <= 0 then return 0 end
  return math.floor(math.max(SIZE_MIN, math.min(SIZE_MAX, HERO_UNITS * (h / HERO_TENTHS) ^ SIZE_POWER)) + 0.5)
end

local roamers = {}                     -- slot (1-4) -> { species, level, stage, catch, biome, area, x, z, tx, tz, angle, wait, shiny, height, life, unseen }
local roam_room, roam_seed = nil, 1
local roam_log_n = 0
local want, want_timer, spawn_timer = 0, 0, 0
local roam_frozen = false               -- (tests: safari_dev_want -1 = no roaming Pokemon of their own, only the test ones)

-- the roaming Pokemon's own random numbers (Park-Miller): they never draw the game's numbers
local function rnd(n)
  roam_seed = (roam_seed * 16807) % 2147483647
  return roam_seed % n
end
local function rnd_range(r) return r[1] + rnd(r[2] - r[1] + 1) end
-- Cries (the owner, 2026-12-07: "it would be cute if the roaming Pokemon randomly did their cry, once every 8 to 13 seconds or so"): each roamer that is near the
-- hero and in the picture calls out with its own cry, quieter the further it is, never two at once (play_cry answers "busy" while one sounds). The
-- numbers (frames at the game's 30 a second) come from a stream of their own, started again in each room from the roamers' seed without drawing it,
-- so the roamers' walks, spawns and battles are the same with the cries on or off, and the game's random numbers are never touched.
local CRIES = true                     -- false = the roaming Pokemon stay quiet
local CRY_EVERY = { 240, 390 }         -- frames between one roamer's cries (8 to 13 s)
local CRY_NEAR = 60                    -- only a roamer this near (units) calls out
local CRY_VOL = { 100, 30 }            -- percent: right beside the hero, and at CRY_NEAR
local cry_seed, cry_room = 1, nil
local function cry_range(r)
  if cry_room ~= roam_room then cry_room, cry_seed = roam_room, (roam_seed * 48271 + 11) % 2147483646 + 1 end
  cry_seed = (cry_seed * 16807) % 2147483647
  return r[1] + cry_seed % (r[2] - r[1] + 1)
end
local function rnd_in(box) return box[1] + rnd(math.max(1, box[3] - box[1])), box[2] + rnd(math.max(1, box[4] - box[2])) end
-- a place in a patch to walk to: inside its grass, never in a lava pool or on a frozen pond (NOGO); after 8 tries the patch's middle
-- Round 11 (tester: they walked through walls, rocks, the hero and each other): the map's own collision (field_walk: what holds the hero and the people)
-- keeps them out of walls and rocks; they slide along them. Two roamers keep apart (the lower slot goes first), and one that stops making
-- headway towards its spot for a second chooses another.
local no_touch = false                    -- (round 25, tests: `lua safari_dev_notouch 1` = walking into one starts no battle, for liveliness walks)
local shore_t = 0                             -- (round 25, tests) frames the hero has stood near the pond's edge (the log of a swimmer's battle)
local lonely_t, swim_timer = 0, 0          -- (round 25) frames with no walker near the hero; frames to the next swimmer
local view_now = 0                        -- (round 25, tests) roamers in the picture this frame
local roam_stats = nil                   -- (tests: `lua safari_dev_stats 1` counts what the collision did, a line every 600 frames)
local roam_y = 0                          -- the ground height of the room (the hero's), set every frame
local function roam_radius(height) return math.max(300, math.min(600, math.floor((height or 16) * 26))) end   -- hundredths of a unit
local function spot_free(x, z, radius)
  local c = field_walk(math.floor(x * 100), math.floor(z * 100), math.floor(x * 100), math.floor(z * 100), roam_y, radius or 400)
  return c.hit == 0
end
local KEEP_APART = 0.9                    -- two roamers stay this many times the sum of their body radii apart
local function roam_move(slot, r, nx, nz)
  local rad = roam_radius(r.height)
  local blocked = false
  local c = field_walk(math.floor(r.x * 100), math.floor(r.z * 100), math.floor(nx * 100), math.floor(nz * 100), roam_y, rad)
  if c.hit == 1 then blocked = true; nx, nz = c.x / 100, c.z / 100 end
  local pushed = false
  for k = 1, ROAM_SLOTS do
    local o = roamers[k]
    if o ~= nil and k ~= slot then
      local min = KEEP_APART * (rad + roam_radius(o.height)) / 100
      local ox, oz = nx - o.x, nz - o.z
      local d = math.sqrt(ox * ox + oz * oz)
      local before = math.sqrt((r.x - o.x) ^ 2 + (r.z - o.z) ^ 2)
      if d < min and d < before + 0.01 then   -- (closer than allowed and not getting away: slides round it)
        if d < 0.01 then ox, oz, d = 1, 0, 1 end
        nx, nz = o.x + ox / d * min, o.z + oz / d * min
        pushed, blocked = true, true
      end
    end
  end
  if pushed then   -- (pushed sideways by a neighbour: not into a wall)
    local c2 = field_walk(math.floor(r.x * 100), math.floor(r.z * 100), math.floor(nx * 100), math.floor(nz * 100), roam_y, rad)
    if c2.hit == 1 then nx, nz = c2.x / 100, c2.z / 100 end
  end
  return nx, nz, blocked
end

-- (round 24) a roamer's home: its own patch (its soft outline grown by HOME_MARGIN about its middle; a lake patch: the outline itself, the
-- ground round it is water)
local function in_home(a, x, z)
  local b = a.box
  if x < b[1] or x > b[3] or z < b[2] or z > b[4] then return false end
  local q = a.patch
  if q == nil or q.poly == nil then return true end
  if in_patch(q, x, z) then return true end
  if (a.margin or 0) <= 0 then return false end
  local cx, cz = (q.box[1] + q.box[3]) / 2, (q.box[2] + q.box[4]) / 2
  local half = math.max(1, math.min(q.box[3] - q.box[1], q.box[4] - q.box[2]) / 2)
  local k = half / (half + a.margin)   -- (the point pulled towards the middle: inside the grown outline when that lands inside the outline)
  return in_patch(q, cx + (x - cx) * k, cz + (z - cz) * k)
end
local function home_of(q, rm)
  local m = q.biome == "lake" and 0 or HOME_MARGIN
  return { name = q.name, biome = q.biome, room = rm, patch = q, margin = m, box = { q.box[1] - m, q.box[2] - m, q.box[3] + m, q.box[4] + m } }
end
local function roam_spot(a, height)
  for _ = 1, 8 do
    local x, z = rnd_in(a.box)
    local ok = in_home(a, x, z) and spot_free(x, z, roam_radius(height))
    for _, n in ipairs(NOGO) do
      if ok and n[1] == a.room and x >= n[2] and x <= n[4] and z >= n[3] and z <= n[5] then ok = false end
    end
    if ok then return x, z end
  end
  return (a.box[1] + a.box[3]) / 2, (a.box[2] + a.box[4]) / 2
end
-- shiny or not: decided when one appears (its battle is the same: safari_battle{shiny = ...}), at the playthrough's odds
local function roll_shiny()
  local odds = shiny_odds()
  return odds ~= nil and odds > 0 and rnd(odds) == 0
end
-- (round 18, a tester's note 11: nothing seen in the ruined arena) while the hero stands in a roaming-only place (the arena) there are more of them:
-- the wanted number is drawn from this row at once when he walks in, and the first one comes after 1.5 s
local ROAM_WANT_ONLY = { 0, 2, 6, 12, 20, 25, 20, 10, 5 }
local function hero_in_roam_only(rm, p)
  for _, q in ipairs(PATCHES) do
    if q.room == rm and q.roam_only and not q.lawn and in_patch(q, p.x, p.z) then return true end
  end
  return false
end
local was_only = false
local function draw_want(rm, only)
  local w = (only and ROAM_WANT_ONLY) or ROAM_WANT[rm] or { 100 }
  local r, n = rnd(100), 0
  for k, c in ipairs(w) do
    if r < c then n = k - 1; break end
    r = r - c
  end
  return n
end

local function near_count(p)   -- how many are within NEAR_R of the hero
  local n = 0
  for slot = 1, ROAM_SLOTS do
    local r = roamers[slot]
    if r ~= nil and (r.x - p.x) ^ 2 + (r.z - p.z) ^ 2 <= NEAR_R * NEAR_R then n = n + 1 end
  end
  return n
end
-- the next spot to walk to: now and then (PASS_BY in 100) one 25 to 60 units from the hero, so roaming Pokemon cross his small view (the
-- game's camera shows only about 30 units round him) instead of staying where he never looks; else anywhere in its patch and the ground round it
-- (round 24: 12, was 40; the spot must be in its own home, so it only passes by when the hero is near its patch)
local PASS_BY = 12
local function spot_ok(r, x, z)
  local ok = in_home(r.area, x, z) and not in_pond(r.area.room, x, z, 4) and spot_free(x, z, roam_radius(r.height))
  for _, n in ipairs(NOGO) do
    if ok and n[1] == r.area.room and x >= n[2] and x <= n[4] and z >= n[3] and z <= n[5] then ok = false end
  end
  return ok
end
local function roam_next(r, p)
  if rnd(100) < PASS_BY and near_count(p) < NEAR_MAX then
    for _ = 1, 6 do
      local ang, d = rnd(360) * math.pi / 180, 25 + rnd(36)
      local x, z = math.floor(p.x + d * math.sin(ang)), math.floor(p.z + d * math.cos(ang))
      if spot_ok(r, x, z) then return x, z end
    end
  end
  if rnd(100) >= HOP_FAR then   -- (round 24) a short hop from where it is, mostly ahead of it (within 100 degrees of where it faces)
    for _ = 1, 8 do
      local ang = (r.angle + rnd(201) - 100) * math.pi / 180
      local d = HOP[1] + rnd(HOP[2] - HOP[1] + 1) + rnd(math.floor((r.height or 16) / 2) + 1)
      local x, z = r.x + d * math.sin(ang), r.z + d * math.cos(ang)
      if spot_ok(r, x, z) then return x, z end
    end
  end
  return roam_spot(r.area, r.height)
end

local function roam_clear()
  roamers = {}
  roam_room = nil
  field_pokemon_clear()
end

local function deg(dx, dz)
  local a = math.atan2(dx, dz) * 180 / math.pi
  return a < 0 and a + 360 or a
end

-- Sanctuary's braking curve and pivot threshold. Keep Safari's terrain and collision checks.
local function approach(r, mx, mz, d, full)
  local heading = deg(mx,mz)
  local turn = math.abs((heading-r.angle+180)%360-180)
  local pace = math.min(full, math.sqrt(0.48*d), d)
  if turn>55 then pace = math.min(0.22,pace) end
  return math.min(pace,(r.v or 0)+math.min(0.13,EASE))
end
local function ball_count()
  if value_get("on") == 1 and (here == room("safari_field") or here == room("safari_wilds") or here == room("safari_icecave")) then
    mod_hud{ layout = "bar", title = "SAFARI", ball_icon = "safari.png", ball = value_get("balls"), floor = here }
  end
end

local function end_visit(why)
  mod_hud()
  if value_get("caught") > value_get("best") then value_set("best", value_get("caught")) end
  value_set("on", 0)
  log("safari: the visit ends:", why, "caught", value_get("caught"))
end

local function roam_count()   -- (the walking ones; round 25: the pond's swimmers are counted apart)
  local n = 0
  for slot = 1, ROAM_SLOTS do if roamers[slot] ~= nil and not roamers[slot].swim then n = n + 1 end end
  return n
end
local function swim_count()
  local n = 0
  for slot = 1, ROAM_SLOTS do if roamers[slot] ~= nil and roamers[slot].swim then n = n + 1 end end
  return n
end


local roam_spawn, roam_spawn_far
-- a new roaming Pokemon near the hero but out of his sight (true when one came): a spot on a ring round him (SPAWN_MIN to SPAWN_NEAR away)
-- in a patch of this place or on the narrow strip round it (HOME_MARGIN), not in lava or on a pond, and not in view. It walks about that
-- patch and its surroundings (the patches are small islands of tall grass: inside them alone they were hardly ever seen)
roam_spawn = function(rm, p, why, far)
  local slot = nil
  for k = 1, ROAM_SLOTS do if roamers[k] == nil then slot = k; break end end
  if slot == nil then return false end
  -- round 22: with NEAR_MAX around the hero already (or 4 alive) a new one comes from further out: past NEAR_R, up to SPAWN_FAR
  local ring_min, ring_max = SPAWN_MIN, SPAWN_NEAR
  if far or near_count(p) >= NEAR_MAX then ring_min, ring_max = NEAR_R + 10, SPAWN_FAR end   -- (round 25: only when the hero has NEAR_MAX round him; was also with 4 alive)
  local near = {}   -- the patches whose ground reaches the ring
  for _, q in ipairs(PATCHES) do
    if q.room == rm then
      local cx, cz = (q.box[1] + q.box[3]) / 2, (q.box[2] + q.box[4]) / 2
      local r = math.max(q.box[3] - q.box[1], q.box[4] - q.box[2]) / 2 + HOME_MARGIN
      if (cx - p.x) ^ 2 + (cz - p.z) ^ 2 <= (ring_max + r) ^ 2 then table.insert(near, q) end
    end
  end
  if #near == 0 and ring_max < SPAWN_FAR then return roam_spawn_far(rm, p, why) end   -- (round 25: no patch near: the far ring)
  if #near == 0 then return false end
  for try = 1, 32 do
    local x, z
    if try % 2 == 1 then   -- a spot on the ring
      local ang, d = rnd(360) * math.pi / 180, ring_min + rnd(ring_max - ring_min + 1)
      x, z = math.floor(p.x + d * math.sin(ang)), math.floor(p.z + d * math.cos(ang))
    else                   -- a spot round a patch that reaches the ring
      local q = near[rnd(#near) + 1]
      x, z = rnd_in({ q.box[1] - HOME_MARGIN, q.box[2] - HOME_MARGIN, q.box[3] + HOME_MARGIN, q.box[4] + HOME_MARGIN })
      local d2 = (x - p.x) ^ 2 + (z - p.z) ^ 2
      if d2 < ring_min * ring_min or d2 > ring_max * ring_max then x = nil end
    end
    local a = nil
    if x ~= nil then
      for _, q in ipairs(PATCHES) do   -- (round 24: it lives in the patch it appears in, and the narrow strip round it)
        if q.room == rm then
          local h = home_of(q, rm)
          if in_home(h, x, z) then a = h; break end
        end
      end
    end
    local ok = a ~= nil and not in_pond(rm, x, z, 6) and spot_free(x, z, 650)
    for k = 1, ROAM_SLOTS do   -- (not on top of another one; round 25: nor close to one: no clumps)
      local o = roamers[k]
      if ok and o ~= nil and (o.x - x) ^ 2 + (o.z - z) ^ 2 < APART * APART then ok = false end
    end
    for _, n in ipairs(NOGO) do
      if ok and n[1] == rm and x >= n[2] and x <= n[4] and z >= n[3] and z <= n[5] then ok = false end
    end
    if ok and not field_in_view(x, z, math.floor(p.y or 0), 6) then
      local species, level, stage, catch = pick(a.biome)
      for _ = 1, 8 do   -- (round 24: one that cannot walk on land is not met walking about)
        if species == nil or not no_land(species) then break end
        species, level, stage, catch = pick(a.biome)
      end
      if species == nil or no_land(species) then return false end
      local tx, tz = roam_spot(a, 16)
      local r = { species = species, level = level, stage = stage, catch = catch, biome = a.biome, area = a, x = x, z = z, tx = tx, tz = tz,
                  angle = rnd(360), wait = rnd_range(REST), shiny = roll_shiny(), height = roam_height(species), life = rnd_range(LIFE), unseen = 0, stuck = 0,
                  v = 0, look = rnd_range(LOOK) }
      roamers[slot] = r
      r.tx, r.tz = roam_next(r, p)
      log("safari: a roaming", name_of("species", species), species, "level", level, r.shiny and "SHINY" or "", "in", a.name, "at", x, z,
          "height", r.height, "(" .. why .. ", now " .. roam_count() .. " of " .. want .. " wanted)")
      return true
    end
  end
  if ring_max < SPAWN_FAR then return roam_spawn_far(rm, p, why) end   -- (round 25: nothing fitted in the near ring: try the far one)
  return false
end
roam_spawn_far = function(rm, p, why) return roam_spawn(rm, p, why, true) end   -- (the far ring: as when the hero has NEAR_MAX round him)

-- (round 25, the owner: "add the water Pokemon as roamers IN the pond ... they regularly swim up to the shore, close enough that the
-- player standing at the edge can reach them") THE POND'S SWIMMERS: Pokemon that cannot walk on land (NO_LAND: Magikarp, Goldeen, Tentacool,
-- Lapras ...; the pond's list, at its weights) swim on the water: anywhere in it, now and then along the shore, and while the hero stands
-- near the water (SHORE_NEAR) most of their next spots are at the shore right in front of him, where they wait a few seconds: walking into
-- one there starts its battle, as with the walking ones. Their own random numbers (rnd), as the walkers'.
local SWIM_WANT = 4                    -- swimmers while the hero is within SWIM_FROM units of the water (none further away)
local SWIM_FROM = 220
local SHORE_NEAR = 40                  -- the hero this near the water's edge: the swimmers come to him
local SHORE_CALL = 85                  -- in 100: a swimmer's next spot is the shore in front of the hero (while he is near it)
local SHORE_IN = 3                     -- (1.2.0, tester 2026-12-09: "the hit box is a little big by the shore, they reach pretty far; just let them get
local SHORE_SIDE = 10                  -- close to shore so you can touch them yourself") a called swimmer parks SHORE_IN into the water, SHORE_SIDE
local SWIM_TOUCH = 10                  -- along the bank to one side of the hero (never straight onto him), and a swimmer is touched only within
local SHORE_STAY = 24                  -- SWIM_TOUCH and only while the hero walks (he walks up to it on the bank; at the edge he stands 3.5 back:
                                       -- 6.5 across): one swimming past a hero who stands still does not start a battle. On its way it keeps to
                                       -- his side as he walks; once there it stays (and waits, however long) while the hero's spot on the bank is
                                       -- within SHORE_STAY of it, so he can walk up to it; further off it follows him along the shore
local swim_hero_x, swim_hero_z = nil, nil   -- (where the hero was the frame before: does he walk?)
local SHORE_WAIT = { 150, 300 }        -- frames it waits there (5 to 10 s)
local SWIM_EDGE = 7                    -- other spots: at least this far from the edge (unless along the shore)
local function swim_spot(edge_min, edge_max)
  local b = POND_PATCH.box
  for _ = 1, 24 do
    local x, z = rnd_in(b)
    if in_water(x, z) then
      local d = pond_shore(x, z)
      if d >= edge_min and d <= edge_max then return x, z end
    end
  end
  return nil
end
local function shore_spot(p, near_x, near_z)   -- where a called swimmer parks beside the hero (the side nearer near_x, near_z), or nil
  local hd, hx, hz = pond_shore(p.x, p.z)
  if hd > SHORE_NEAR or in_water(p.x, p.z) then return nil end
  local dx, dz = hx - p.x, hz - p.z
  local l = math.sqrt(dx * dx + dz * dz)
  if l < 0.5 then return nil end
  dx, dz = dx / l, dz / l
  local best, bx, bz = 1e18, nil, nil
  for _, side in ipairs({ 1, -1 }) do   -- (a point SHORE_SIDE along the bank to that side; its nearest edge, SHORE_IN into the water)
    local sx, sz = hx - dz * side * SHORE_SIDE, hz + dx * side * SHORE_SIDE
    local _, ex, ez = pond_shore(sx, sz)
    local x, z = ex + dx * SHORE_IN, ez + dz * SHORE_IN
    if in_water(x, z) and (x - p.x) ^ 2 + (z - p.z) ^ 2 > (SWIM_TOUCH + 1) ^ 2 then   -- (not on top of him: he walks the last steps)
      local d = near_x ~= nil and (x - near_x) ^ 2 + (z - near_z) ^ 2 or 0
      if d < best then best, bx, bz = d, x, z end
    end
  end
  return bx, bz
end
-- (round 25, the owner: "faster / more often") while the hero stands at the edge one swimmer is always on its way to him: the nearest one
-- is called at once (it stops resting), and follows him when he walks along the shore
local function swim_call(p)
  local hd, hx, hz = pond_shore(p.x, p.z)
  if hd > SHORE_NEAR or in_water(p.x, p.z) then return end
  local caller, best = nil, 1e18
  for k = 1, ROAM_SLOTS do
    local o = roamers[k]
    if o ~= nil and o.swim then
      if o.at_shore or o.parked then
        local x, z = shore_spot(p, o.x, o.z)
        if x ~= nil then
          if not o.parked then   -- (on its way: to his side as he is now)
            if (o.tx - x) ^ 2 + (o.tz - z) ^ 2 > 6 * 6 then o.tx, o.tz = x, z end
          elseif (o.x - hx) ^ 2 + (o.z - hz) ^ 2 > SHORE_STAY * SHORE_STAY then   -- (he walked off along the shore: it follows)
            o.tx, o.tz, o.wait, o.parked, o.at_shore = x, z, 0, false, true
          end
        end
        return
      end
      local d = (o.x - hx) ^ 2 + (o.z - hz) ^ 2
      if d < best then caller, best = o, d end
    end
  end
  if caller ~= nil then
    local x, z = shore_spot(p, caller.x, caller.z)
    if x ~= nil then caller.at_shore, caller.parked, caller.tx, caller.tz, caller.wait = true, false, x, z, math.min(caller.wait, SET_OFF) end
  end
end
local function swim_next(r, p)
  local hd, hx, hz = pond_shore(p.x, p.z)
  if hd <= SHORE_NEAR and not in_water(p.x, p.z) and rnd(100) < SHORE_CALL then
    local busy = false   -- (one at a time comes to him)
    for k = 1, ROAM_SLOTS do
      local o = roamers[k]
      if o ~= nil and o ~= r and o.swim and (o.at_shore or o.parked) then busy = true end
    end
    if not busy then
      local x, z = shore_spot(p, r.x, r.z)
      if x ~= nil then r.at_shore, r.parked = true, false; return x, z end
    end
  end
  r.at_shore, r.parked = false, false
  local x, z
  if rnd(100) < 30 then x, z = swim_spot(2, 6) else x, z = swim_spot(SWIM_EDGE, 1e9) end   -- (along the shore now and then)
  if x == nil then return r.x, r.z end
  return x, z
end
local function swim_spawn(p, why)
  local slot = nil
  for k = 1, ROAM_SLOTS do if roamers[k] == nil then slot = k; break end end
  if slot == nil then return false end
  for _ = 1, 16 do
    local x, z = swim_spot(SWIM_EDGE, 1e9)
    local ok = x ~= nil and not field_in_view(math.floor(x), math.floor(z), POND.y, 6)
    for k = 1, ROAM_SLOTS do
      local o = roamers[k]
      if ok and o ~= nil and o.swim and (o.x - x) ^ 2 + (o.z - z) ^ 2 < 30 * 30 then ok = false end
    end
    if ok then
      local species, level, stage, catch = pick("lake", no_land)
      if species == nil then return false end
      local r = { species = species, level = level, stage = stage, catch = catch, biome = "lake", swim = true, x = x, z = z, tx = x, tz = z,
                  angle = rnd(360), wait = rnd_range(REST), shiny = roll_shiny(), height = roam_height(species), life = rnd_range(LIFE), unseen = 0,
                  stuck = 0, v = 0, look = rnd_range(LOOK) }
      roamers[slot] = r
      r.tx, r.tz = swim_next(r, p)
      log("safari: a swimming", name_of("species", species), species, "level", level, r.shiny and "SHINY" or "", "in the pond at", math.floor(x), math.floor(z),
          "height", r.height, "(" .. why .. ", now " .. swim_count() .. " swimming)")
      return true
    end
  end
  return false
end
-- one frame of a swimmer: rest (looking about), then swim straight to its next spot (the water has no walls inside), easing in and out
local POND_MID = { 140, -190 }          -- open water in the pond's middle: a swimmer whose straight way crosses a point of land goes round by it
local function swim_update(slot, r, p)
  if r.via ~= nil and (r.via[1] - r.x) ^ 2 + (r.via[2] - r.z) ^ 2 < 8 * 8 then r.via = nil end
  local gx, gz = r.tx, r.tz
  if r.via ~= nil and r.wait <= 0 then gx, gz = r.via[1], r.via[2] end
  local mx, mz = gx - r.x, gz - r.z
  local d = math.sqrt(mx * mx + mz * mz)
  local full = walk_speed(r.height) * (r.at_shore and 2.6 or 1.1)   -- (they dart: quicker than walkers of their size; quickest when called to the shore)
  local moving = false
  if r.wait > 0 then
    local hd, hx, hz = pond_shore(p.x, p.z)   -- (parked with the hero near: it waits for him, the clock stands)
    local held = r.parked and hd <= SHORE_NEAR and not in_water(p.x, p.z) and (r.x - hx) ^ 2 + (r.z - hz) ^ 2 <= SHORE_STAY * SHORE_STAY
    if not held or r.wait > SET_OFF + 1 then r.wait = r.wait - 1 end
    r.v = 0
    if r.wait <= SET_OFF then
      if d > 0.5 then r.angle = deg(mx, mz) end
    elseif not r.at_shore then
      r.look = (r.look or 0) - 1
      if r.look <= 0 then
        r.look = rnd_range(LOOK)
        local turn = 25 + rnd(56)
        r.angle = (r.angle + (rnd(2) == 0 and turn or -turn)) % 360
      end
    else
      r.angle = deg(p.x - r.x, p.z - r.z)   -- (at the shore it looks at the hero)
    end
  elseif d <= math.max(0.06, r.v or 0) and r.via == nil then
    r.x, r.z, r.v = r.tx, r.tz, 0
    r.wait = r.at_shore and rnd_range(SHORE_WAIT) or (rnd(100) < LONG_EVERY and rnd_range(LONG_REST) or rnd_range(REST))
    r.look = rnd_range(LOOK)
    if r.at_shore then
      log("safari: the swimming", name_of("species", r.species), "waits at the shore beside the hero,", math.floor(math.sqrt((p.x - r.x) ^ 2 + (p.z - r.z) ^ 2) + 0.5),
          "units from him, at", math.floor(r.x + 0.5), math.floor(r.z + 0.5), "after", math.floor(shore_t * 10 / 30) / 10, "s at the shore")
    end
    local was = r.at_shore
    r.tx, r.tz = swim_next(r, p)
    r.parked = was   -- (it waits here for the hero; its next trip starts when the wait is over)
  else
    r.parked = false
    r.v = approach(r,mx,mz,d,full)
    local speed = math.max(0.06, r.v)
    local nx, nz = r.x + mx / d * speed, r.z + mz / d * speed
    if in_water(nx, nz) then r.x, r.z = nx, nz   -- (never onto land: round by the middle, or another spot)
    elseif r.via == nil and in_water(POND_MID[1], POND_MID[2]) then r.via = POND_MID
    else r.via = nil; r.tx, r.tz = swim_next(r, p) end
    r.angle = deg(mx, mz)
    moving = true
  end
  if roam_stats ~= nil and (p.x - r.x) ^ 2 + (p.z - r.z) ^ 2 <= (SWIM_TOUCH + 4) ^ 2 then roam_stats.shore = (roam_stats.shore or 0) + 1 end
  if roam_stats ~= nil and roam_stats.t % 150 == 0 then
    log("safari: swimmer", slot, name_of("species", r.species), "at", math.floor(r.x), math.floor(r.z), "to", math.floor(r.tx), math.floor(r.tz), "wait", r.wait,
        r.at_shore and "to the shore" or "", "hero", math.floor(p.x), math.floor(p.z))
  end
  field_pokemon{ slot = slot, species = r.species, x = math.floor(r.x + 0.5), z = math.floor(r.z + 0.5), y = POND.y, angle = math.floor(r.angle),
                 moving = moving, running = false, speed = math.max(1, math.floor(math.max(0.06, r.v or 0) * 100 + 0.5)), height = r.height, shiny = r.shiny }
end

local function roam_gone(slot, why)
  local r = roamers[slot]
  roamers[slot] = nil
  field_pokemon_hide(slot)
  log("safari: the roaming", name_of("species", r.species), "goes home (" .. why .. ", now " .. roam_count() .. " of " .. want .. " wanted)")
end

-- one frame of the roaming Pokemon in room rm; answers a roamer the hero walked into (or nil)
local function roam(rm, p)
  if roam_room ~= rm then   -- entering, or back after a battle: the place already has some, out of sight; then a short pause
    roamers, roam_room = {}, rm
    roam_seed = 1 + random_int(2147483640)
    was_only = hero_in_roam_only(rm, p)
    want, want_timer, spawn_timer = roam_frozen and 0 or draw_want(rm, was_only), rnd_range(WANT_EVERY), COOLDOWN
    for _ = 1, math.floor((want + 1) / 2) do roam_spawn(rm, p, "already there") end
    lonely_t = 0
    if rm == POND.room and not roam_frozen and pond_shore(p.x, p.z) <= SWIM_FROM then for _ = 1, 2 do swim_spawn(p, "already there") end end
    log("safari: roaming Pokemon wanted in this place:", want)
  end
  roam_y = p.y or 0
  local only = hero_in_roam_only(rm, p)
  if only ~= was_only then
    was_only = only
    if only and not roam_frozen then
      want, want_timer, spawn_timer = draw_want(rm, true), rnd_range(WANT_EVERY), 45
      log("safari: roaming Pokemon wanted in the arena:", want)
    end
  end
  if roam_stats ~= nil then
    roam_stats.t = roam_stats.t + 1
    if roam_stats.t % 600 == 0 then
      log("safari: roam stats frames", roam_stats.t, "moved", roam_stats.frames, "blocked", roam_stats.blocked, "inside", roam_stats.inside, "deep", roam_stats.deep,
          "overlap", roam_stats.overlap, "resets", roam_stats.resets, "roamers", roam_count())
      -- (round 25) how lively it looks: roamers in the picture per second, seconds with none in the picture, pop-ins (seen in their first half second)
      log("safari: roam view frames", roam_stats.t, "in view per second", math.floor((roam_stats.view or 0) * 100 / roam_stats.t) / 100,
          "seconds with none in view", math.floor((roam_stats.none or 0) / 30), "alive per second", math.floor((roam_stats.alive or 0) * 100 / roam_stats.t) / 100,
          "pop-ins", roam_stats.popin or 0, "swimmers at the shore seconds", math.floor((roam_stats.shore or 0) / 30))
    end
  end
  local touched = nil
  local hero_walks = swim_hero_x ~= nil and (p.x - swim_hero_x) ^ 2 + (p.z - swim_hero_z) ^ 2 > 0.05 * 0.05
  swim_hero_x, swim_hero_z = p.x, p.z
  local far_unseen, far_d = nil, -1
  view_now = 0
  lonely_t = lonely_t + 1
  for slot = 1, ROAM_SLOTS do
    local r = roamers[slot]
    if r ~= nil then
      local dx, dz = p.x - r.x, p.z - r.z
      local d2 = dx * dx + dz * dz
      local seen = field_in_view(math.floor(r.x), math.floor(r.z), math.floor(p.y or 0), 2)
      r.unseen = seen and 0 or r.unseen + 1
      r.age = (r.age or 0) + 1
      if roam_stats ~= nil then
        if seen then view_now = view_now + 1 end
        if seen and r.age <= 15 and not r.test then roam_stats.popin = (roam_stats.popin or 0) + 1; r.age = 16 end
      end
      r.life = r.life - 1
      if CRIES and seen and d2 <= CRY_NEAR * CRY_NEAR then   -- (the wait counts only while it is near and in the picture)
        if r.cry_in == nil then r.cry_in = cry_range(CRY_EVERY) end
        r.cry_in = r.cry_in - 1
        if r.cry_in <= 0 then
          local vol = math.floor(CRY_VOL[1] - (CRY_VOL[1] - CRY_VOL[2]) * math.sqrt(d2) / CRY_NEAR)
          if play_cry(r.species, vol) ~= "busy" then r.cry_in = cry_range(CRY_EVERY) end   -- (busy: another one calls; this one asks again next frame)
        end
      end
      local reach = r.swim and SWIM_TOUCH or TOUCH   -- (round 25: a swimmer at the shore is reached from the bank, across the water's edge)
      if d2 <= reach * reach and touched == nil and not no_touch and (hero_walks or not r.swim) then touched = r; r.slot = slot end
      local why = nil   -- (a test one stays: only touching it or clearing ends it)
      if r.test then why = nil
      elseif d2 > GONE_FAR * GONE_FAR then why = "far away"
      elseif r.unseen >= GONE_UNSEEN and d2 > GONE_UNSEEN_NEAR * GONE_UNSEEN_NEAR then why = "out of sight a while"
      elseif r.life <= 0 and not seen then why = "its time was up" end
      if why ~= nil then
        roam_gone(slot, why)
      elseif r.swim then
        swim_update(slot, r, p)
      else
        if not seen and not r.test and d2 > far_d then far_unseen, far_d = slot, d2 end
        if d2 <= LONELY_R * LONELY_R then lonely_t = 0 end
        local mx, mz = r.tx - r.x, r.tz - r.z
        local d = math.sqrt(mx * mx + mz * mz)
        local moving, running = false, d > RUN_FROM
        if r.lap ~= nil then running = r.lap.run end   -- (a test lap: walks or runs as asked)
        -- (round 24) its own pace: walking by its size, easing up to it and slowing down for the last few units (a test lap: as before)
        local full = running and run_speed(r.height) or walk_speed(r.height)
        if r.lap ~= nil then full = (running and RUN or WALK) / 100 end
        local speed = full
        if r.lap == nil then
          r.v = approach(r,mx,mz,d,full)
          speed = math.max(0.06, r.v)
        end
        if r.wait > 0 then
          r.wait = r.wait - 1
          r.v = 0
          -- (round 24) resting: it looks about now and then (a turn of 25-80 degrees, the port eases it round); in the last SET_OFF frames it
          -- faces the spot it will walk to
          if r.lap == nil then
            if r.wait <= SET_OFF then
              if d > 0.5 then r.angle = deg(mx, mz) end
            else
              r.look = (r.look or 0) - 1
              if r.look <= 0 then
                r.look = rnd_range(LOOK)
                local turn = 25 + rnd(56)
                r.angle = (r.angle + (rnd(2) == 0 and turn or -turn)) % 360
              end
            end
          end
        elseif d <= speed then
          r.x, r.z = r.tx, r.tz
          r.v = 0
          r.wait = rnd(100) < LONG_EVERY and rnd_range(LONG_REST) or rnd_range(REST)
          r.look = rnd_range(LOOK)
          r.tx, r.tz = roam_next(r, p)
          if r.lap ~= nil then   -- (a test lap: back and forth between its two ends, a short stop at each)
            r.lap.n = r.lap.n + 1
            r.wait = 30
            if r.lap.n % 2 == 1 then r.tx, r.tz = r.lap.x0, r.lap.z else r.tx, r.tz = r.lap.x1, r.lap.z end
            if r.lap.n % 2 == 0 then r.lap.run = not r.lap.run end   -- there and back walking, then there and back running
          end
        else
          local ox, oz = r.x, r.z
          local nx, nz, blocked
          if r.lap ~= nil then nx, nz, blocked = r.x + mx / d * speed, r.z + mz / d * speed, false   -- (a test lap: straight, as asked)
          else nx, nz, blocked = roam_move(slot, r, r.x + mx / d * speed, r.z + mz / d * speed) end
          r.x, r.z = nx, nz
          local step = math.sqrt((nx - ox) ^ 2 + (nz - oz) ^ 2)
          if roam_stats ~= nil then
            roam_stats.frames = roam_stats.frames + 1
            if blocked then roam_stats.blocked = roam_stats.blocked + 1 end
            if not spot_free(nx, nz, roam_radius(r.height)) then   -- (touching: a roamer slid along a wall ends exactly one body radius from it, which the same test calls a hit)
              roam_stats.inside = roam_stats.inside + 1
              if not spot_free(nx, nz, math.floor(roam_radius(r.height) * 0.6)) then   -- (really in it: even 60 % of its body is in the wall)
                roam_stats.deep = roam_stats.deep + 1
                if roam_stats.deep <= 6 then log("safari: roamer deep in an obstacle", slot, math.floor(nx * 10) / 10, math.floor(nz * 10) / 10, "from", math.floor(ox * 10) / 10, math.floor(oz * 10) / 10) end
              elseif roam_stats.inside % 40 == 1 then log("safari: roamer touching", slot, math.floor(nx * 10) / 10, math.floor(nz * 10) / 10) end
            end
            for k = 1, ROAM_SLOTS do
              local o = roamers[k]
              if o ~= nil and k ~= slot then
                local dd = math.sqrt((nx - o.x) ^ 2 + (nz - o.z) ^ 2)
                local need = KEEP_APART * (roam_radius(r.height) + roam_radius(o.height)) / 100
                if dd < need - 0.5 then
                  roam_stats.overlap = roam_stats.overlap + 1
                  if roam_stats.overlap <= 6 then log("safari: roamers overlapping", slot, k) end
                end
              end
            end
          end
          if step > speed * 0.15 then
            r.angle = deg(nx - ox, nz - oz)
            moving = true
          end
          -- no headway towards its spot for a second: another spot, after a short stop (a wall or a neighbour in the way)
          local nd = math.sqrt((r.tx - nx) ^ 2 + (r.tz - nz) ^ 2)
          if blocked and nd > d - speed * 0.3 then r.stuck = (r.stuck or 0) + 1 else r.stuck = math.max(0, (r.stuck or 0) - 1) end
          if r.stuck >= 30 then
            if roam_stats ~= nil then roam_stats.resets = roam_stats.resets + 1 end
            r.stuck, r.wait = 0, 20 + rnd(60)
            r.tx, r.tz = roam_next(r, p)
          end
        end
        field_pokemon{ slot = slot, species = r.species, x = math.floor(r.x + 0.5), z = math.floor(r.z + 0.5), angle = math.floor(r.angle),
                       moving = moving, running = moving and running, speed = math.max(1, math.floor(speed * 100 + 0.5)), height = r.height, shiny = r.shiny }
      end
    end
  end
  if roam_stats ~= nil then
    roam_stats.view = (roam_stats.view or 0) + view_now
    roam_stats.alive = (roam_stats.alive or 0) + roam_count()
    if view_now == 0 then roam_stats.none = (roam_stats.none or 0) + 1 end
  end
  if touched ~= nil then return touched end
  -- the wanted number changes now and then; too many: the furthest one out of sight goes; too few: a new one now and then, out of sight
  want_timer = want_timer - 1
  if want_timer <= 0 then
    want, want_timer = roam_frozen and 0 or draw_want(rm, was_only), rnd_range(WANT_EVERY)
    log("safari: roaming Pokemon wanted now:", want)
  end
  local n = roam_count()
  if n > want and far_unseen ~= nil then roam_gone(far_unseen, "too many") end
  -- round 22: more than NEAR_MAX walked in close: the nearest-but-unseen extra one goes home (one at a time)
  if near_count(p) > NEAR_MAX then
    local pick_slot, pick_d = nil, 1e12
    for k = 1, ROAM_SLOTS do
      local o = roamers[k]
      if o ~= nil and not o.test then
        local d2 = (o.x - p.x) ^ 2 + (o.z - p.z) ^ 2
        if d2 <= NEAR_R * NEAR_R and o.unseen >= 30 and d2 < pick_d then pick_slot, pick_d = k, d2 end
      end
    end
    if pick_slot ~= nil then roam_gone(pick_slot, "too many close") end
  end
  if roam_log_n ~= nil then
    roam_log_n = roam_log_n + 1
    if roam_log_n % 300 == 0 then log("safari: roam count alive", roam_count(), "near", near_count(p), "wanted", want) end
  end
  spawn_timer = spawn_timer - 1
  if spawn_timer <= 0 then
    spawn_timer = rnd_range(roam_count() + 2 <= want and SPAWN_EVERY_SHORT or SPAWN_EVERY)
    if roam_count() < want then roam_spawn(rm, p, "came along") end
  end
  -- (round 25) never alone for long: with none near the hero for LONELY frames one comes at once (the furthest unseen one makes room)
  if lonely_t >= LONELY and want > 0 and not roam_frozen then
    lonely_t = LONELY - 45   -- (tried again in 1.5 s if nothing fitted)
    if roam_count() >= want and far_unseen ~= nil and far_d > 200 * 200 then roam_gone(far_unseen, "came closer") end
    if roam_count() < want or roam_count() < ROAM_SLOTS then roam_spawn(rm, p, "came near") end
  end
  -- (round 25) the pond's swimmers, while the hero is near the water
  if rm == POND.room and not roam_frozen then
    local hd = pond_shore(p.x, p.z)
    if hd <= SHORE_NEAR and not in_water(p.x, p.z) then shore_t = shore_t + 1 else shore_t = 0 end
    swim_timer = swim_timer - 1
    swim_call(p)
    if hd <= SWIM_FROM and swim_count() < SWIM_WANT and swim_timer <= 0 then
      swim_timer = rnd_range(shore_t > 0 and SPAWN_EVERY_SHORT or SPAWN_EVERY)
      swim_spawn(p, "came along")
    end
  end
  return nil
end

-- (round 12, tester: the people's boxes should read natural) What a person says goes into the game's message window as the game's own people speak: short
-- sentences, no heading, two lines to a page, A for the next page; the question (if any) comes with the last page. A page holds about PAGE_CHARS letters.
local PAGE_CHARS = 74
local function sentences(text)       -- (the sandbox has no find / gsub / gmatch: by hand)
  local out, start, n, i = {}, 1, string.len(text), 1
  while i <= n do
    local c = string.sub(text, i, i)
    if (c == "." or c == "!" or c == "?") and (i == n or string.sub(text, i + 1, i + 1) == " ") then
      table.insert(out, string.sub(text, start, i))
      start = i + 2
      i = i + 1
    end
    i = i + 1
  end
  if start <= n then table.insert(out, string.sub(text, start, n)) end
  return out
end
local function chunks(text)
  local out, cur = {}, ""
  for _, sentence in ipairs(sentences(text)) do
    if cur == "" then cur = sentence
    elseif string.len(cur) + 1 + string.len(sentence) <= PAGE_CHARS then cur = cur .. " " .. sentence
    else table.insert(out, cur); cur = sentence end
  end
  if cur ~= "" then table.insert(out, cur) end
  return out
end
local function say(text, choices, on_choice)
  local c = chunks(text)
  for i, t in ipairs(c) do
    if i == #c and choices ~= nil then mod_page{ text = t, choices = choices, on_choice = on_choice }
    else mod_page{ text = t } end
  end
end

local function in_safari(floor)
  return floor == room("safari_field") or floor == room("safari_wilds") or floor == room("safari_icecave") or
         floor == room("safari_gate") or floor == room("safari_plaza")
end

on_step(function()
  if value_get("on") ~= 1 or pending ~= nil then return end
  -- (round 13, tester: ice-zone battles at Gateon Port) the visit's steps and grass belong to the Safari's own rooms only: any other place
  -- (a stray way out to the world map, another town) neither counts steps nor starts battles from the Safari's grass table
  if not in_safari(position().floor) then return end
  local steps = value_get("steps") - 1
  value_set("steps", steps)
  if steps <= 0 then pending = "end"; return end
  local p = position()
  local biome, where = grass_at(p.x, p.z, room_now(p))
  if appear() == 2 then biome = nil end                    -- (round 9: "only walking about": the grass starts no battles)
  if grace > 0 then grace = grace - 1; return end
  if biome ~= nil and random_int(100) <= (biome == "grotto" and GROTTO_RATE or RATE) then
    local species, level, stage, catch = pick(biome)
    if species ~= nil then
      pending = { species = species, level = level, biome = biome, catch = catch, shiny = roll_shiny() }
      log("safari: a wild Pokemon in", where, pending.shiny and "(SHINY)" or "", "(" .. biome .. ", " .. stage .. "):", name_of("species", species), species, "level", level, "catch", catch, "steps left", steps)
    end
  end
end)

on_battle_end(function(battle, result, lost)
  if value_get("on") ~= 1 then return end
  local r = safari_result()
  if r.ended == "" then return end
  value_set("balls", r.balls)
  if r.caught == 1 and current ~= nil then
    value_add("caught", 1)
    -- Keep one entry per catch, including duplicates. Older visits may lack early rows.
    local idx = value_get("caught")
    for k, biome in ipairs(BIOME_ORDER) do
      if biome == current.biome then value_set("spot"..idx,k) end
    end
    value_set("trip" .. idx, current.species)
    value_set("level" .. idx, current.level)
    value_set("rare" .. idx, current.shiny and 1 or 0)
    value_add("total", 1)
    value_add("caught." .. current.biome, 1)
    for i = 5, 2, -1 do value_set("last" .. i, value_get("last" .. (i - 1))) end
    value_set("last1", current.species)
  end
  grace = GRACE_STEPS
  log("safari: battle over:", r.ended, "balls left", r.balls, "caught so far", value_get("caught"))
  current = nil
  if r.balls <= 0 then pending = "end" else ball_count() end
end)

-- (round 19, tester; round 20: the whole far side) in the far side of the wilds ONLY (the ruined arena, its sand rings and the pillar avenue, the
-- shrine grove, the ice and the cliff with the cave mouth: the room safari_wilds) and inside the ice cave, the C stick moves the camera round the
-- hero and it eases back when let go. The port's hook (camera_arena, draw only: the game's camera is turned only while the picture is drawn, nothing
-- the game reads changes) is on there, off everywhere else; a battle or another room puts the camera back at once.
local arena_cam = false
local function arena_camera()
  if camera_arena == nil then return end                    -- (a port from before round 19: no hook, no camera)
  local want = false
  if value_get("on") == 1 and pending == nil then
    local ap = position()
    want = ap.floor == room("safari_wilds") or ap.floor == room("safari_icecave")
  end
  if want ~= arena_cam then
    arena_cam = want
    camera_arena(want, not want and pending ~= nil)
    log("safari: the arena camera is", want and "on (the C stick moves it)" or "off")
  end
end

-- Keep the room in view. The recap reads only this visit's catch records.
local final_count, timed, recap_page = 0, false, 1
story_function("safari_finish_frame", function(input)
  local t = input.tick
  if t == 1 and timed then log("safari: whistle", mg_cue("whistle.wav")) end
  if t < 96 then
    local banner = timed and "timeout.png" or "empty.png"
    local y = 135 - math.floor(math.max(0, 11 - t)^2 / 2)
    local alpha = math.min(255,(96-t)*32)
    local size = mg_image_size(banner)
    if size then
      local w = timed and 460 or 512
      mg_image(banner, (640-w)/2, y-5, w, math.floor(w*size.h/size.w+0.5), 0, 0, size.w, size.h, alpha)
    else
      mg_text_center(0, y, 640, timed and "TIME'S UP!" or "OUT OF BALLS!", 0xFFFFFF, timed and 385 or 300, 1, alpha)
    end
    return
  end
  if t == 96 then log("safari: visit summary",final_count) end
  local pages = math.max(1,math.ceil(final_count/6))
  if input.pressed.RIGHT or input.pressed.DOWN then recap_page = recap_page % pages + 1 end
  if input.pressed.LEFT or input.pressed.UP then recap_page = (recap_page-2) % pages + 1 end
  local start = (recap_page-1)*6
  local count = math.min(6,final_count-start)
  mg_rect(0,0,640,480,0x03151D,148)
  mg_rect(28,39,584,408,0x020E18,185)
  mg_rect(28,33,584,408,0x103446,248)
  mg_rect(28,33,584,5,0x87E5C4)
  mg_rect(28,38,584,55,0x18546A)
  mg_text(50,54,"SAFARI ZONE",0xFFF3AA,124,1)
  mg_text(416,55,"Caught: " .. final_count,0xFFFFFF,110)
  if count == 0 then
    mg_text_center(30,213,580,"No catches this visit.",0xFFFFFF,130)
    mg_text_center(30,254,580,"Come back and try again!",0x94DEC6,95)
  end
  for j=1,count do
    local i = start+j
    local id, level, rare = value_get("trip"..i),value_get("level"..i),value_get("rare"..i)
    local two = count>3
    local row = math.floor((j-1)/3)
    local cols = math.min(3,count-3*row)
    local w = count==1 and 320 or 180
    local h = two and 133 or 267
    local x = 320 - math.floor((cols*(w+8)-8)/2) + ((j-1)%3)*(w+8)
    local y = 109 + row*140
    mg_rect(x,y,w,h,0x1B4C60)
    mg_rect(x,y,w,3,rare==1 and 0xFFD469 or 0x4AA995)
    mg_rect(x,y+h-33,w,33,0x0B2738)
    if id>0 then
      local centre = x+math.floor(w/2)
      if mg_pokemon then mg_pokemon(id,centre,y+math.floor((h-30)/2),two and 80 or math.min(166,w-20),rare) end
      local location = BIOME_NAMES[BIOME_ORDER[value_get("spot"..i)] or ""]
      if location and not two then mg_text_center(x,y+h-58,w,location,0xA5E7DB,80) end
      mg_text_center(x,y+h-26,w,name_of("species",id).."  Lv."..level,rare==1 and 0xFFD469 or 0xFFFFFF,82)
      if rare==1 then mg_text(x+6,y+4,"SHINY",0xFFD469,70,1) end
    else mg_text_center(x,y+40,w,"Earlier catch",0xD6ECF4,88) end
  end
  mg_text(46,401,pages>1 and ("<  "..recap_page.." / "..pages.."  >") or "This visit",0xA5E7DB,90)
  mg_text(458,401,"B  Finish",0xFFFFFF,94)
  if t>=108 and (input.pressed.B or input.pressed.A) then mg_end(2) end
end)

story_function("safari_poll", function()
  arena_camera()
  if value_get("on") ~= 1 then return 2 end          -- nobody walks in without the desk
  if pending == nil and in_zone("exit") == 1 then          -- the way out (south edge): back to the lobby, the visit goes on (the desk asks)
    log("safari: walked out to the lobby, steps left", value_get("steps"))
    roam_clear()
    return 2
  end
  if pending == nil and in_zone("to_wilds") == 1 then      -- the garden's east gate: on to the far side (3)
    log("safari: through the east gate to the far side, steps left", value_get("steps"))
    roam_clear()
    return 3
  end
  if pending == nil and in_zone("to_icecave") == 1 then    -- the cave mouth in the ice hollow's cliff: into the frosty cave (5)
    log("safari: into the frosty cave, steps left", value_get("steps"))
    roam_clear()
    return 5
  end
  if pending == nil and in_zone("back") == 1 then          -- the far side's way back: the garden's east gate (4)
    log("safari: back from the far side to the garden, steps left", value_get("steps"))
    roam_clear()
    return 4
  end
  if pending == nil and appear() ~= 1 then                 -- (round 9) the roaming Pokemon: walk them; one the hero walks into starts its battle
    local pos = position()
    local r = roam(room_now(pos), pos)
    if r ~= nil then
      roamers[r.slot] = nil
      pending = { species = r.species, level = r.level, biome = r.biome, catch = r.catch, shiny = r.shiny }
      log("safari: walked into the roaming", name_of("species", r.species), r.species, "level", r.level, "(" .. r.biome .. ", " .. r.stage .. ")",
          r.swim and ("from the pond's edge, after " .. math.floor(shore_t * 10 / 30) / 10 .. " s at the shore") or "")
    end
  end
  if pending == nil then return 0 end
  arena_camera()                                           -- (a battle is due: the arena camera goes back to the game's spot at once)
  roam_clear()                                             -- (the models go before the battle; the walkers come back after it)
  local p = pending
  pending = nil
  if p == "end" then
    local n = value_get("caught")
    local why = value_get("balls") <= 0 and "You have no SAFARI BALLS left!" or "Time is up!"
    end_visit(why)
    final_count, timed, recap_page = n, value_get("balls") > 0, 1
    minigame{on_frame = "safari_finish_frame", overlay = true}
    return 2
  end
  current = p
  if safari_battle{ battle = p.battle or BATTLE_OF[p.biome] or "safari_wild", species = p.species, level = p.level, balls = value_get("balls"), catch = p.catch or 100, shiny = p.shiny == true } then return 1 end
  current = nil
  return 0
end)

-- ---------------------------------------------------------------- the lobby -------------------------------------------------------------
local go = 0

story_function("safari_desk", function()
  go = 0
  if value_get("on") == 1 then
    say("You are still on a visit. You have " .. value_get("balls") .. " SAFARI BALLS and " .. value_get("steps") .. " steps left. What would you like to do?",
        { "Go back in", "Leave the Safari Zone", "Never mind" }, "safari_desk_inside")
    return
  end
  say("P" .. SAFARI_FEE .. " for " .. SAFARI_BALLS .. " SAFARI BALLS and " .. SAFARI_STEPS .. " steps. What would you like to do?",
      { "Enter (P" .. SAFARI_FEE .. ")", "How does it work?", "Never mind" }, "safari_desk_answer")
end)

local function rules_page()
  say("Walk through the tall grass and Pokemon will jump out at you. You can also walk into the ones you see wandering about. " ..
      "Each part of the park has Pokemon of its own. Throw a SAFARI BALL to catch one. BAIT calms it, so it runs less, but it is harder to catch. " ..
      "A ROCK angers it, so it is easier to catch, but it runs more. Your own Pokemon stay out of it. The visit ends when your balls or steps run out.")
end

story_function("safari_desk_answer", function(index)
  if index == 1 then
    if money() < SAFARI_FEE then
      say("Oh, I am sorry. The fee is P" .. SAFARI_FEE .. ". Please come back when you have it.")
      return
    end
    say("That will be P" .. SAFARI_FEE .. " for " .. SAFARI_BALLS .. " SAFARI BALLS and " .. SAFARI_STEPS .. " steps. Is that all right?", { "Yes", "No" }, "safari_pay")
  elseif index == 2 then
    rules_page()
  end
end)

story_function("safari_pay", function(index)
  if index ~= 1 then return end
  if not pay(SAFARI_FEE) then return end
  value_set("on", 1)
  value_set("balls", SAFARI_BALLS)
  value_set("steps", SAFARI_STEPS)
  value_set("caught", 0)
  ball_count()
  value_add("visits", 1)
  pending = nil
  go = 1
  notice("You received " .. SAFARI_BALLS .. " SAFARI BALLS.")
end)

story_function("safari_desk_inside", function(index)
  if index == 1 then
    go = 1
  elseif index == 2 then
    end_visit("left at the desk")
    say("Thank you for visiting! We will take the SAFARI BALLS back.")
  end
end)

story_function("safari_desk_go", function()
  local g = go
  go = 0
  return g
end)

-- the guide by the desk: the rules, and where to find which Pokemon
story_function("safari_rules", function()
  say("Hello! Would you like to know about the Safari Zone? Right now Pokemon appear " .. APPEAR_NAMES[appear()] .. ".",
      { "The rules", "Where are the Pokemon?", "How Pokemon appear", "No thanks" }, "safari_rules_answer")
end)

story_function("safari_rules_answer", function(index)
  if index == 3 then
    say("Pokemon can jump out of the tall grass, and you can see some wandering about. Walk into one to meet it. How would you like them to appear? " ..
        "Right now they appear " .. APPEAR_NAMES[appear()] .. ".", { "Both (tall grass and walking about)", "Only in the tall grass", "Only walking about" }, "safari_appear")
    return
  end
  if index == 1 then
    rules_page()
  elseif index == 2 then
    say("Every Pokemon lives where it would in the wild. Meadow Pokemon play on the lawns. Forest Pokemon hide in the north-west woods. " ..
        "Water Pokemon gather by the pond. Mountain Pokemon like the rocks. Desert Pokemon like the sands. Fire Pokemon like the hot rocks. " ..
        "Try the cave mouth in the west ridge too. Past the east gate are ruins, a shrine and an ice hollow. Fully grown Pokemon are rare. Keep looking!")
  end
end)

-- (round 9) the guide's "How Pokemon appear": 1 both, 2 only the tall grass, 3 only walking about (kept as the saved number "appear": 0, 1, 2)
story_function("safari_appear", function(index)
  if index < 1 or index > 3 then return end
  value_set("appear", index - 1)
  if index == 2 then roam_clear() end
  log("safari: Pokemon appear", APPEAR_NAMES[index - 1])
  notice("Pokemon appear " .. APPEAR_NAMES[index - 1] .. ".")
end)

-- (`lua safari_dev_roam <species> <x> <z>`, tests and pictures): a roaming Pokemon of that species walking about (x, z), 30 units each way.
-- species + 1000 = shiny, + 2000 = it stands still facing +z (size pictures), + 3000 = both (the dev menu's "lua" passes three numbers).
local function safari_dev_roam_lap(species, x0, x1)
  local z = -15
  local p = position()
  local rm = room_now(p)
  if roam_room ~= rm then
    roamers, roam_room, roam_seed = {}, rm, 1 + random_int(2147483640)
    want, want_timer, spawn_timer = 0, 999999, 999999
  end
  local shiny = math.floor(species / 1000) % 2
  species = species % 1000
  local slot = 1
  for k = 1, ROAM_SLOTS do if roamers[k] == nil then slot = k; break end end
  local area = { name = "test", biome = "meadow", room = rm, box = { x0 - 30, z - 30, x1 + 30, z + 30 } }
  roamers[slot] = { species = species, level = 20, stage = "test", catch = 100, biome = "meadow", area = area, x = x0, z = z, tx = x1, tz = z,
                    angle = 90, wait = 0, shiny = shiny == 1, height = roam_height(species), life = 999999, unseen = -999999, test = true,
                    lap = { x0 = x0, x1 = x1, z = z, n = 0, run = false } }
  log("safari: test lap", name_of("species", species), species, "slot", slot, "from", x0, "to", x1, "height", roamers[slot].height)
  return slot
end

-- It stays until touched or cleared.
story_function("safari_dev_roam", function(species, x, z)
  local flags = math.floor(species / 1000)
  species = species % 1000
  local shiny, still = flags % 2, math.floor(flags / 2) % 2
  local pos = position()
  local rm = room_now(pos)
  if roam_room ~= rm then
    roamers, roam_room, roam_seed = {}, rm, 1 + random_int(2147483640)
    want, want_timer, spawn_timer = 0, 999999, 999999
  end
  local slot = 1
  for k = 1, ROAM_SLOTS do if roamers[k] == nil then slot = k; break end end
  local area = { name = "test", biome = "meadow", room = rm, box = { x - 30, z - 30, x + 30, z + 30 } }
  roamers[slot] = { species = species, level = 20, stage = "test", catch = 100, biome = "meadow", area = area, x = x, z = z,
                    tx = still == 1 and x or x + 20, tz = z, angle = still == 1 and 0 or 90, wait = still == 1 and 999999 or 0,
                    shiny = shiny == 1, height = roam_height(species), life = 999999, unseen = -999999, test = true,
                    look = still == 1 and 99999999 or 60 }   -- (round 24: a still one does not look about)
  log("safari: test roamer", name_of("species", species), species, "slot", slot, "height", roamers[slot].height, shiny == 1 and "SHINY" or "")
  return slot
end)

-- (`lua safari_dev_lap <species> <x0> <x1>`, tests and pictures): a test roamer going back and forth along z = -15 from x0 to x1, there and back
-- walking, then there and back running, and so on (the walk and run of a field Pokemon, the same as a follower's: pack_locomotion.cpp). species + 1000 = shiny.
story_function("safari_dev_lap", function(species, x0, x1)
  local slot = safari_dev_roam_lap(species, x0, x1)
  return slot
end)

-- (`lua safari_dev_walkrow <x0> <x1> <z>` (step 10), tests): one row of the walkability map of the room the hero is in, as the map's own collision
-- sees it: "#" = a body of that radius (hundredths, 350) does not fit there, "." = it does; one log line "safari: walkrow z x0 <row>"
story_function("safari_dev_walkrow", function(x0, x1, z)
  local row = {}
  local y = math.floor((position().y or 0))
  local x = x0
  while x <= x1 do
    local c = field_walk(math.floor(x * 100), math.floor(z * 100), math.floor(x * 100), math.floor(z * 100), y, 350)
    row[#row + 1] = (c.hit == 0) and "." or "#"
    x = x + 10
  end
  log("safari: walkrow", z, x0, table.concat(row))
  return 0
end)

-- (`lua safari_dev_view <x> <z>`, tests): is that point in the picture now (the log says)
story_function("safari_dev_view", function(x, z)
  local p = position()
  local v = field_in_view(x, z, math.floor(p.y or 0), 0)
  log("safari: test view", x, z, "hero at", math.floor(p.x), math.floor(p.z), v and "IN VIEW" or "out of view")
  return v and 1 or 0
end)

-- (`lua safari_dev_clear`, tests and pictures): every roaming Pokemon gone (they come again as usual)
story_function("safari_dev_stats", function(on)
  roam_stats = on == 1 and { t = 0, frames = 0, blocked = 0, inside = 0, deep = 0, overlap = 0, resets = 0 } or nil
  return 0
end)

story_function("safari_dev_notouch", function(on)
  no_touch = on == 1
  return 0
end)

story_function("safari_dev_clear", function()
  roam_clear()
  return 1
end)

-- (`lua safari_dev_want <n>`, tests): want n roaming Pokemon now (the next draw changes it again); -1 = none of their own until told otherwise
story_function("safari_dev_want", function(n)
  roam_frozen = n < 0
  want, spawn_timer = math.max(0, n), 1
  return 1
end)

-- (`lua safari_dev_cries <0|1>`, tests): the roaming Pokemon's cries off / on (the proof that the game's random numbers are the same either way)
story_function("safari_dev_cries", function(n)
  CRIES = n ~= 0
  return 1
end)

-- (`lua safari_dev_appear <0|1|2>`, tests): the same without the guide
story_function("safari_dev_appear", function(mode)
  value_set("appear", (mode == 1 or mode == 2) and mode or 0)
  return 1
end)

-- the records keeper: the player's own catches
story_function("safari_records", function()
  local last = {}
  for i = 1, 5 do
    local s = value_get("last" .. i)
    if s > 0 then table.insert(last, name_of("species", s) or ("#" .. s)) end
  end
  local where = {}
  for _, b in ipairs(BIOME_ORDER) do
    local c = value_get("caught." .. b)
    if c > 0 then table.insert(where, c .. " in " .. BIOME_NAMES[b]) end
  end
  say("You have visited " .. value_get("visits") .. " times and caught " .. value_get("total") .. " Pokemon in all. Your best visit was " .. value_get("best") ..
      "." .. (#where > 0 and (" By place: " .. table.concat(where, ", ") .. ".") or "") ..
      (#last > 0 and (" Your last catches: " .. table.concat(last, ", ") .. ".") or " No catches yet. Good luck!"))
end)

-- ------------------------------------------------------------- opening + invitation ----------------------------------------------------
local function check_open()
  if flag("safari_open") ~= 0 then return end
  if mail_received("grand_opening") then set_flag("safari_open", 1); return end   -- (opened before: the mail is in the save)
  if OPENS_WITH ~= 0 and flag(OPENS_WITH) == 0 then return end
  if OPENS_ON_FLOOR ~= 0 and here ~= OPENS_ON_FLOOR then return end
  set_flag("safari_open", 1)
  log("safari: the Safari Zone opens (flag", OPENS_WITH, ")")
  -- (round 17, tester: use the game's own new-mail notice) send_mail shows the screen XD's story scripts show for a new P*DA mail (the game's menu
  -- 0x97), once the map is calm; no window of our own (round 13's "NEW P*DA MAIL" place_name is gone)
  send_mail("grand_opening")
end

on_flag_changed(function(f, old, new)
  if f == OPENS_WITH and new ~= 0 then check_open() end
end)

on_room_ready(function(floor, mode)
  here = floor
  ball_count()
  if arena_cam then arena_cam = false; if camera_arena ~= nil then camera_arena(false, true) end end   -- (a new room: the camera is the game's again at once)
  -- (round 13) left the Safari for any other place: the visit is over (nothing of it may go on in another town)
  if value_get("on") == 1 and not in_safari(floor) then
    log("safari: left the Safari Zone for room", floor, "- the visit ends")
    value_set("on", 0)
    pending = nil
    current = nil
    roam_clear()
  end
  check_open()
end)

-- ------------------------------------------------------------------ tests --------------------------------------------------------------
-- (the dev menu action `lua safari_dev_start [steps [balls]]`): a visit without the desk and the fee
story_function("safari_dev_start", function(steps, balls)
  value_set("on", 1)
  value_set("balls", (balls ~= nil and balls > 0) and balls or SAFARI_BALLS)
  value_set("steps", (steps ~= nil and steps > 0) and steps or SAFARI_STEPS)
  value_set("caught", 0)
  ball_count()
  pending = nil
  return 1
end)

-- (`lua safari_dev_encounter <species> <level>`): a wild Pokemon queued as if the grass had found one
story_function("safari_dev_encounter", function(species, level)
  pending = { species = species, level = level, biome = "meadow", battle = "safari_wild" }   -- (tests: the one backdrop the checks were made with)
  return 1
end)

-- (`lua safari_dev_rate <percent>`): the chance per step in grass (0: a walk through the area without battles, for pictures)
story_function("safari_dev_rate", function(percent)
  RATE, GROTTO_RATE = percent or 0, percent or 0
  return 1
end)

-- (`lua safari_dev_force <n>`: tests and pictures) the next battle starts at once in place number n (1 meadow, 2 forest, 3 lake, 4 desert, 5 rocks,
-- 6 volcano, 7 grotto, 8 ruins, 9 shrine, 10 ice, 11 the frosty cave): to look at that place's battle backdrop
story_function("safari_dev_force", function(n)
  local biome = ({ "meadow", "forest", "lake", "desert", "rocks", "volcano", "grotto", "ruins", "shrine", "ice", "icecave" })[n or 1] or "meadow"
  local species, level, stage, catch = pick(biome)
  if species ~= nil then pending = { species = species, level = level, biome = biome, catch = catch, shiny = false } end
  log("safari: forced battle in", biome, name_of("species", species))
  return 1
end)

-- (`lua safari_dev_odds <n> [place number]`, round 17: ten places at once is more than a call may do) n meetings drawn in every place: how many were up to 20, 21-25, 26-30, 31-40, over 40 (the table in the review)
story_function("safari_dev_odds", function(n, only)
  n = n or 1000
  local tot, edges = { 0, 0, 0, 0, 0 }, { 20, 25, 30, 40, 1000 }
  local all = 0
  for k, b in ipairs(BIOME_ORDER) do
   if only == nil or only == 0 or only == k then
    local c = { 0, 0, 0, 0, 0 }
    for i = 1, n do
      local _, lv = pick(b)
      for k = 1, 5 do if lv <= edges[k] then c[k] = c[k] + 1; tot[k] = tot[k] + 1; break end end
      all = all + 1
    end
    log("safari odds " .. b .. " of " .. n .. ": <=20 " .. c[1] .. ", 21-25 " .. c[2] .. ", 26-30 " .. c[3] .. ", 31-40 " .. c[4] .. ", >40 " .. c[5])
   end
  end
  log("safari odds ALL of " .. all .. ": <=20 " .. tot[1] .. ", 21-25 " .. tot[2] .. ", 26-30 " .. tot[3] .. ", 31-40 " .. tot[4] .. ", >40 " .. tot[5])
  return 1
end)

-- (`lua safari_dev_lists`): every biome's list in the log: "name lo-hi weight" in pieces of 20 (a long line is cut by the log)
-- (`lua safari_dev_lists <n>`: only the n-th place of BIOME_ORDER; a call prints a limited number of lines)
story_function("safari_dev_lists", function(only, from)
  -- (round 7: `lua safari_dev_lists <place number> <first entry>` prints 30 entries from there, 3 a line: the log holds only so much per call)
  local all = build_lists()
  from = (from ~= nil and from > 0) and from or 1
  for k, b in ipairs(BIOME_ORDER) do
    local l = all[b]
    if l ~= nil and (only == nil or only == 0 or only == k) then
      local names = {}
      local last = math.min(#l, from + 29)
      for i = from, last do
        local m = l[i]
        table.insert(names, (name_of("species", m.id) or "?") .. " " .. m.lo .. "-" .. m.hi .. " " .. m.stage .. " w" .. m.w)
        if #names == 3 or i == last then log("safari list " .. b .. " (" .. #l .. ", total " .. l.total .. ") #" .. (i - #names + 1) .. ": " .. table.concat(names, ", ")); names = {} end
      end
    end
  end
  return 1
end)
