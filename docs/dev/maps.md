# Maps, terrain and props

How `.map` files work and what can stand on a tile.

## Modules

| Path | Contents |
| --- | --- |
| `src/ashen_vault/maps/*.map` | Plain-text tile maps: `[meta]`, `[legend]`, `[grid]`, `[entities]`. `ashen_cemetery` (the first level, the tutorial, one way through in the order it teaches: the waking hollow, its open grave and shrine; the sunken lane (h -0.4) with the Rusted Sword; the field of headstones, its husks wandering the lower field (h 0.4) and the Shrouded Mourners bowed at their graves on the Mourners' Terrace (h 1.2), which only the steps at either end climb; the chapel (h 1.6) with the Flame Bolt's scroll on its altar (`altar model=ash`: a reredos carved with the ash flame, which smoulders until the scroll is lifted) and its silk-sealed far door; the shrine court; and the Sexton's pyre yard with the one-way gate out to the town. Off the way, each with a chest: the fallen crypt beside the lane, the ossuary off the terrace's east end and the belfry beside the chapel, whose balcony walk drops 1.6 m onto the terrace with no climb back; and one shortcut, the wicket door (`door from=n model=grille`) from the field's south-west corner down to the first shrine (`test_the_cemeterys_detours_and_its_one_shortcut`); its walls crowned with crenellated parapets (`dress=crenels`) and the Sexton's yard with a round `corner_turret` in each corner, crows perched on its merlons and dead trees (`crow`, `tree kind=dead crows=1`) that take flight as you come near, low ground fog (`mist=`) over the waking hollow, the lower field and the Sexton's yard, iron `grave_lantern`s on posts along the sunken lane, stone coffins, cobwebs and headstones in every part; walled and floored in its own ash textures, `ash_rock`, `ash_stone`, `ash_brick`, `ash_ground`, `ash_grass`, `ash_flagstone`), `harrowmere` (the walled town, laid out square inside its wall with one gate to each road, `test_harrowmere_is_laid_out_as_its_plan_has_it`: the round plaza at its heart, paved in flagstones round the Silent Bell on its plinth and the shrine; the cathedral north of it on its terrace two metres up, its great door facing south down the grand stair onto the plaza (`cathedral_portal yaw=90`, `grand_stair yaw=90`, the nave runner and the roof turned with it), the only rise in a town that otherwise lies flat, kerbs and doorsteps aside (`test_harrowmere_lies_flat_but_for_the_cathedral_and_no_step_is_too_tall`); the west avenue from the cemetery's gate in the west wall (you arrive there, its `start`) and the east avenue out through the east gate onto the Green Trail; the north road's street from its gate in the north wall's west end, past Corvane's house and Brannoc's forge with the walled garden behind them, and south of the avenue the gaol yard, walled round the old gaol's barred pit (`exit model=gaol_grate`, down into the Abandoned Prison, Hollis at its gate) and the watch office, Captain Garrick at his table; the Vesper street from the Vesper Gate in the north wall's east end, past Tamsin's hall and Pell's house, the carters' yard by the east gate; south-west Wren's house and, against the west wall beside the watch office, the Founder's Chapel, five tiles deep and three across inside, a clear aisle down its middle from the door to the `founder_altar` and his statue at its far end, Old Berthe at prayer in her pew to one side of it and an empty pew across from hers, under a low pointed `stone_vault` (`size=`, `shift=`, `spring=`, `crown=`; a rib at every tile's edge), a stained-glass lancet in each side wall facing the other (a `window` within, a `stained_window` without), and its little `chapel_tower` over the door, `shift=` from the wall tile beside it onto the doorway, `test_the_founders_chapel_is_small_with_a_bell_tower_over_its_door_and_lancets_down_its_sides`; the south-west sewer grate stands south of it in the middle of the two-tile lane between its south wall and the town wall, `shift=0,-1` onto the line between the lane's rows, `test_the_grate_behind_the_founders_chapel_stands_in_the_middle_of_its_lane`), south-east the neighbourhood's five homes round a lane, the market's fountain between them and the south street, which runs out through the sea gate (a crenellated `street_arch` between two `wall_tower`s) onto the quay and the pier, Maeve at its end, the deep sea round it and the town wall's moles running out either side; a sewer grate in each corner of the wall. Every house is lived in (`test_every_harrowmere_house_roof_covers_a_house_with_someone_living_in_it`), its windows set symmetrically, either side of the door or of a doorless wall's middle (`shutters seed=` gives one house's windows one look), each built its own way under old oxblood tile roofs (`tex=clay_tile`, the cathedral's and every tower's too: one dark red over the whole town): Brannoc's forge, its door between two windows, Corvane's half-timbered house, Pell's L of two crossing gables (a full stone pier, `^`, in the L's elbow, so the thin walls meet without a slit), Wren's house in `stone_timber` with a `jetty` and `dormer`s, Tamsin's stone hall and the watch office under hipped roofs (`roof hip`), and the five homes gabled and hipped by turns; thin-walled (`thin=0.5`), paved in setts with flagged kerbs, wattle fences round the garden of dead, ash-grey grass (`tex=ash_grass`, a soft footstep); every tree in town dead and bare (`tree kind=dead`); the townsfolk with no shop or gift speak from `dialogue.TOWNSFOLK`; the gaol's grate, the trail, the north road, the Vesper Gate and the four sewer grates lead out. The map is 107 tiles wide: east of the town wall (x 47-106) the Green Trail runs from the east gate to the cave mouth into the Verdant Hollow (`exit model=cave_mouth` at 105,22; the Hollow's way home lands you at 104,22), the light failing as you go (`test_the_green_trail_runs_from_the_road_through_the_hedgerow_and_the_ford_to_the_gorge`): the Carters' Road (x 47-59), rutted `dirt_path` between verges of dead grass under the open dusk, dead trees and a `milestone` along it; north of it, behind a low field wall of `rough_stone`, the Dead Orchard, rows of dead trees, a rotting cart and a chest of Bitter Root; the Hedgerow (x 60-75), a corridor two tiles across winding between `vine_wall` hedges as the canopy closes over it (`ceil_tex=canopy`, dark 0.2), torches on the vines and an old waystone in a niche (`milestone carved`) whose `hint` reads "Fire answers the green"; the Greenwater Ford (x 76-83), a stream of `rapids` running north to south across the way (`flow=0,0.8 slow=0.8`, open to the sky), wadeable, with a fallen log over it (a `bark` floor a little above the banks) and `withered_bloom`s on its far bank; south of the trail past it the Trappers' Rest, a log hut (`log_wall`, `thin=0.4`, its roof fallen in and the canopy grown over it) in a clearing of its own, where Sorrel the trapper sits by his fire, a chest of Red Tonic in its corner; the Gorge (x 92-100), `cliff_rock` 10 m high closing in under the darkest canopy (dark 0.4), shelf fungus glowing on it; and the cave mouth, its lantern on the shoring timbers. Its name rises as you leave by the gate, the town's as you come back (`region` bands either side of the gap); the orchard and the rest are off the way, both reached from the town (`test_the_green_trails_side_areas_and_all_its_way_lie_open_from_the_town`)), `abandoned_prison` (the prison below Harrowmere's gaol yard, shut in a single night on its gaolers and prisoners, walled in its own `prison_brick` (courses of big dressed blocks between bands of thin grey brick; `test_the_prisons_walls_are_its_own_banded_brick`), built on two floors 6 m apart round one great Well of cells (`test_abandoned_prison_lies_on_two_floors_round_a_well_open_to_its_vault`): the Well's yards and galleries have no `ceil`, only a `[meta] vault = 22` of rough stone far above, so its parapets (`wall top=7 thin=0.4`, a metre over the galleries' floor) stand as rails, never walls, with a full pier (`wall top=7`) at each of their corners and either side of the Spindle's gap, so no slit opens between rails and the walk ends at its cage (`test_the_prison_drops_only_into_its_shafts_its_pit_and_off_its_broken_rails`) (under a ceiling a wall's face always runs up to it). You come down from the gaol's grate into the Breach on the upper floor (its `start`), a cave hewn out of the rock (`hewn_rock` on its walls and roof, 5.4 m up), where the `iron_stair` climbs back up through a hatch in its roof to the yard beside the grate (`test_the_gaol_grate_and_the_prisons_iron_stair_lead_to_each_other`) and come in through a breach to the gatehouse and its shrine, the Overlook over the south yard before it; the guard stair runs down east to the guard hall, and a door from it into the south yard. The Hanging Walk, a causeway at h 6 between two rails, splits the Well's yard in two; the Spindle, a `lift top=6 model=cage` in the one gap at its middle, opens north and south onto the two yards and west and east onto the walk's two halves (the east half a roofed passage of stone from the Walk Gate's mouth to the East Gallery, its walls rising out of the yards to 11 m, the gate's piers to 13 m, over its raised bars), so the yards join through its cage while it is down, the walk's halves while it is up (`test_the_spindle_joins_both_yards_below_and_both_halves_of_the_walk_above`). In the north yard the West Range, five barred cells facing it (`gate lever=west_cells`, raised all at once by the lever at the range's head, which lets out the Hollow Inmates still inside; the Cell Key lies in the last), the dark Keepers' Walk behind them, down a walled corridor through a barred cell door (`door model=cell`, the prison's own strap-iron door; it has no wooden doors, its four doors are all cell doors but for the two boss doors) beside the first cell (a false wall to a sealed cell with the mimic and the Zweihander, the Ossuary Cells off its west side, six stone coffins crowding its floor (`test_the_ossuary_cells_are_crowded_with_stone_coffins`), its walls lined in broken brick (`lining=ossuary`: the prison's brick fallen out in holes, the skulls packed behind it showing through) and roots breaking in through walls and ceiling, and a lift up to the Butcher's Slaughter Hall behind its great door); east of the south yard the Warders' Quarters behind the Cell Key's door, with Marrow's lever and the warders' lift up to the East Gallery, Brother Marrow's cell among its upper cells (`npc id=marrow reach=3.6`, spoken to through its bars) and the walk gate's lever (`gate lever=walk_gate`, barred to the west half until then); north of the gallery the Prison Chapel, a nave laid out on one axis like the Vigil Chapel's, entered by a door at its foot from a low passage off the gallery: pews either side of its middle aisle, pillars and Lyra's faceless `old_idol`s down its side aisles, each turned to face the nave, and two more in the corners of the raised chancel either side of the altar (`altar model=idol`) where the Warden's Key lies, under its own pointed vault (`stone_vault yaw=90 stone=prison`, run down the nave from door to altar) over the five tiles between its pillars, which rise to the aisles' and the chancel's ends' flat ceiling (`ceil=11`) at the vault's springing, the nave's own ceiling (`ceil=15`) hidden over its crown; and the Warden's Gallery, whose lift (`locked start=top`) is the only way down to the antechamber; there the lever raises the North Gate onto the north yard, and the great door opens on the Warden's Hall (h 0, `ceil=12`). Torches hang in iron sconces (a `torch` on a tile beside a wall) every five or six tiles round the walls of the halls, the yards, the galleries and the cells, staggered across each room; the Keepers' Walk, the Ossuary Cells and the Prison Chapel are left to their own dark and the chapel to its red altar light. Besides the Warden's Hall's four braziers, only one fire stands free, far from any sconce: a `ground_torch` planted on the south yard's open floor (17,36), like those round Harrowmere's gaol yard; the guard hall's is a sconce on its wall (36,47) (`test_the_prisons_free_standing_fires_are_planted_torches_clear_of_its_sconces`). The West Gallery and its upper cells over the south yard, and the Punishment Row's traps south of the guard hall, are off the way. The Lost Watch, the squad the town watch sent down after the prison was shut, lies along the way in, each fallen further than the last (`watchman_remains`, scenery with nothing to take): by the breach in the gatehouse (15,47), at the guard stair's foot in the guard hall (38,47), just inside the south yard's door (27,38) and at the Spindle's foot in the north yard (21,25), the furthest one got (`test_the_lost_watch_lies_along_the_way_in_blocking_nothing_and_carrying_nothing`). Besides the bodies in the cells, more prisoners hang dead in their chains (`prisoner_remains`, each against a wall) along its dark ways: in the Keepers' Walk (10,22 and 10,14), the Ossuary Cells (5,20 and 1,14), the guard hall (39,41), Punishment Row beside the iron maiden (25,51), at its east end (40,51) and along it (29,51, 35,53 and 42,53), and the Butcher's Slaughter Hall (1,6) (`test_the_prisons_chained_dead_hang_against_walls_along_its_dark_ways`). The Slaughter Hall and the antechamber before its door are strewn with his leavings, scenery that blocks nothing and with no blood spilt: meat on the floor (`carcass`, there only), the gaolers he cut down (`gaoler_remains`, against a wall or face down in the open), the sprawled skeletons of older kills (`skeleton`), and more meat hooks (`test_the_butchers_hall_and_its_antechamber_are_strewn_with_meat_dead_gaolers_and_bones_but_no_blood`). Dead gaolers and skeletons lie in two more places: the hold, the pit in the south yard (20-23, 32-34), where the dead were thrown down, with loose bones among them (`test_the_hold_holds_the_dead_thrown_down_into_it`), and Punishment Row, a gauntlet from its door (39,51) west to the chest by the iron maiden: two rows of spikes across all three lanes (x 37 and 32), each lane a third of a cycle behind the next (`phase=0`, `0.9`, `1.8`) so the gap walks across the row, three pendulums swinging across its width (x 35, 30, 28), two Bone Walkers and two Bone Crawlers, and the dead of those who tried it before: gaolers, skeletons and prisoners in their chains (`test_punishment_row_is_a_gauntlet_of_staggered_spikes_and_blades_strewn_with_its_dead`). The guards' spear racks stand against walls, never free in a room: two against the east wall of each guard room, the Warders' Quarters (38,31 and 38,33) and the guard hall (41,44 and 41,46), a torch between each pair, so the rooms read as armouries (`test_every_rack_in_the_prison_stands_against_a_wall`). Gibbet `cage`s hang over the Well's yards 6-8 m up, each from a short iron beam (`world/gibbets.py`): in front of the West Range's cells (16,18) and by the North Gate (20,14), set straight into the 20 m wall, and in the south yard beside the pit, clear of the drop (21,31), on a post over the Hanging Walk's parapet; more over the north yard, broken open in its north-east corner (26,14) and at its south end by the Hanging Walk (19,24), and an empty one over the south yard under the walk's east wall (26,30); and yet more round both yards' walls, one on the north yard's north wall (23,14), two over its east parapet (28,15, empty, and 28,21, broken), and over the south yard's parapets to the north (17,29), west (16,34) and south (24,38, empty) and set into its east wall (28,34); under the halls' ceilings they keep their chains, one in the Warden's Hall (16,5) and one in the Slaughter Hall hung over the headsman's block (`shift=0,2 bottom=1.8`, clear of its axe), besides the guards' rooms' five, an empty one in the Warders' Quarters (31,31) and a broken one in the guard hall (41,42) among them (`cage state=empty|broken`; with no `state` a skull lies in it) (`test_gibbet_cages_hang_from_beams_in_the_open_yards_and_on_chains_under_a_ceiling`). Loose `bones` lie on its floors, blocking nothing: in two of the West Range's cells (14,19 and 14,23), the north and south yards (24,17 and 19,37), Punishment Row (30,53, 27,51 and 41,52), the hold (20,34 and 23,32) and the Ossuary Cells (6,16) (`test_loose_bones_lie_in_the_cells_yards_punishment_row_and_ossuary_blocking_nothing`). Its skeletal foes keep off the way in, which holds only the guard hall's two Bone Walkers: more Bone Walkers stand on the East Gallery (30,18), the West Gallery (14,37) and in one of its upper cells (12,29), and Bone Crawlers in the Ossuary Cells and on Punishment Row (38,52 and 41,53), with Bone Walkers there too (26,52 and 34,53) (`test_more_skeletal_foes_stand_on_the_galleries_and_in_the_dark_corners_never_on_the_way_in`). Two broken rails drop onto heaps of fallen masonry (h 3.6, then 1.8): one way down, a few HP. Each step of a heap carries a `scree` prop, which piles tumbled blocks down every face where its floor falls more than a step (`TileMap.falls`), so the heap reads as rubble, not a brick block; it never blocks (`test_each_broken_rail_steps_down_its_heap_of_masonry_to_the_yard`). Come down off a rail at a slant, still overlapping the gallery, and you can always walk on down the heap, never back up: in `collision.move` a tile your body already overlaps no longer blocks you, though the tile your centre moves onto must still be passable (`test_walking_off_a_broken_rail_at_any_angle_never_strands_you_on_its_heap`). Its cells and aisles are `dark=`; `test_abandoned_prison_opens_in_order_from_the_gaol_shaft_to_the_wardens_door`, `test_abandoned_prison_lifts_join_its_two_floors`), `verdant_hollow` (the jungle through the cave at the end of the town's green trail, 64x94, laid out round one great open landscape as `tools/level_sketch/sketches/verdant_hollow_great_field.excalidraw` draws it, its grid written by a layout script, as Old Harrowmere's is: Mossmouth, the cave you arrive in (its `start` 34,85 facing west, the way home one tile east; dark 0.6 in its depths easing to 0.35 at its mouth: the Pyre scroll by a cold brazier, and the Veil behind a `secret_wall model=web` you burn, Pyre's two lessons one after the other), bending north up onto the knoll (h 1.2) where the shrine stands at the Great Field's south end; the Great Field, an open meadow under the sky falling 0.2 m every five rows north to the Greenwater, dense forest (`tree`s on the same dull `grass`, shaded by `dark`) walling its east and west sides and its south foot, groves and lone trees within it but none in the shrine's view north, tall grass (`fen_reeds`) hiding snare blooms, short meadow grass (`grass_tuft`, baked, four looks: loose tufts, a clump with seed heads, tufts with wild flowers, a swathe combed flat) on most of its open tiles, bark husks roaming it, and a ring of seven standing stones (`milestone`s) in its middle whose `hint` reads "Fire answers the green"; four dirt trails (`dirt_path`) fan out from the shrine: west through the woods to the Burrow (a low earth cave, dark 0.55: the Venom Dart scroll, mire slimes, a spore pod), east to the Grotto (dripstone and a pool, glowing fungus: the Great Iron Hammer and the stump mimic carrying the Flamberge); off the field's south-west corner, the Sporefold, a glade cut into the woods (x 2-8, z 69-76, its two ways in from the field at z 70-71 and 74-75), spore pods bursting out of step (four `every=`/`phase=` beats) under a crowd of giant mushrooms, glowing fungus among them, and a narrow passage guarded by more pods from its south side down into the Deep Sporefold (x 2-8, z 78-86), a darker, lower hollow (h 0.2, dark 0.5) cut into the ground south of the forest edge, Bitter Root in a wooden chest in a nook at its far end, north to the Old Span and the old track north-east to the Low Span. The Greenwater runs across the map's middle, ten tiles wide at the bottom of a gorge ten metres below its banks (a `chasm` floored in `rapids`, `fall=river`: over its brink is a plunge to your death; the ground at its brinks is faced in `cliff_rock` all the way down), and the gorge runs on out of sight past the west and east edges (`[meta] open_gorge = true`, `world/gorge.py`), the river sliding east under its foam (`[meta] river_flow = 2.6 0`, metres a second along x and z, for show; `world/currents.py`, which also slides a wadeable stream's texture at its legend's `flow=`), a `tree` on each edge tile of its banks so no one walks past the rim; the Low Span (`bridge deck=-0.3 hinge=s model=slab`, a slab bridge of cast stone standing from the start) runs out from the field's shingle bank (h -0.4) to the Reed Islet with a chest of Blue Moss, an overgrown colossus of Lyra behind it, and no farther. The Old Span is the only crossing, twelve tiles from shingle to far bank: three abreast on stone arches (`bridge rise=10.4 deck=0.4 model=cast`, no lever, so it stands from the start) in two runs, and between them its pier, solid stone rising out of the river, widening to five between thin parapets (`thin=0.4`), where a husk sentry stands; `test_the_greenwater_is_crossed_only_by_the_old_span`, `test_verdant_hollow_has_its_gorge`. The far bank (h 0.4, dark 0.25) lies wooded: the House west of the span, empty, two rooms and a hearth and the cellar stair down to the Briar Key, in one of the queen's own gilt chests (`chest model=queen`) among the hoard two of the Green Patrol carried off from the castle (`treasure_hoard style=heap|chest|sacks`, which fill their tiles, and `spilt_coins` where you walk, both baked) and the two of them dead over it (`watchman_remains loot`: each with a slit sack and a knife beside him; `tests/test_verdant_cellar.py`) (Red Tonic in its yard), and the old paved road (`noble_paving`) east between its broken fences to Luciana's Castle, which fills the map's north (`loom_stone` walls, `dress=roots` ceilings, one floor height per tile; its `loom_tower`s stand on forest tiles, so the shrine's knoll sees them over the trees). Its route: the forecourt (a dead garden, h 0.4), the gatehouse (`door key=briar_key`, the first web just inside), the Great Hall (a feast laid for guests in silk), the west wing off it (chapel, loom room) and the east (kitchen, steps down to Herran's cellar, h -2), the grand stair up to the Royal Gallery (h 2.8) and the queen's bedchamber, the thread room, the servants' wing (a passage off the sewing hall's west end, h -0.2, under the postern's lane, to their hall, the dormitory and the housekeeper's room, down a corridor dressed as they lived in it: a `boot_bench` at its end, `rag_runner`s (`length=` tiles toward local -X, as a `nave_runner`) down it, and on its walls a `sampler`, the housekeeper's `rota_board` and a `broom_corner`; `bridge model=lane` carries the lane over it, and neither level can be reached from the other, `test_you_walk_under_the_lane_and_over_the_passage_and_never_from_one_to_the_other`), and the backyard, the boss arena under the open sky behind its one `door boss=spider_dead`. Its three puzzles are below; the postern (`door from=n`) off the thread room opens on a lane down to the forecourt; `test_lucianas_castle.py` plays its puzzles and foes, `test_world.py` its route and the postern. The postern is the one shortcut. The map sets `[meta] roofs = true`, each ceilinged tile's `roof=` the top of the rock or walls round it; `test_verdant_hollow_is_solvable`, `test_the_great_field_falls_from_the_shrines_knoll_to_the_river_walled_by_forest`, `test_verdant_hollow_caves_are_dark_but_readable_with_a_cold_fire_and_new_spells`), `cinderhold` (the lava fortress up the north road: the Sallow Fen first, as `tools/level_sketch/sketches/sallow_fen_redesign.excalidraw` draws it (the north road lands you on the road into the watch-post court and its shrine, `start = 30 122`); a violet mire, `tex=sallow_mire` with `afflict=toxic:`, fouled worse the nearer the fortress (toxic 7 in the shallows to the south, 11 in the deep belt under the wall, 30 in the runoff below the culverts, `test_the_mire_fouls_worse_the_nearer_the_fortress_wall`), and three `fen_beacon`s whose violet fire must all be smothered, in any order (`World.douse`, `doused:` flags), before the great fen gate opens onto the ash road: three `gate lever=fen_beacons model=great` tiles side by side in the black-brick curtain wall that closes the fen's north side (`dress=rampart`, its bays turned to the fen), one portcullis six metres wide (`world.gate_runs` gives each tile its slice, `fen_models.great_portcullis`) under a gatehouse with its towers stood out into the fen either side (`fen_models.fen_great_gate`, drawn by the run's first tile, cressets and slits burning with firelight), `test_the_fen_gate_is_one_great_portcullis_three_tiles_wide_between_two_towers`; dry ways through it that work no toxin into you: dirt paths (`tex=dirt_path`) and mounds of firm earth (`tex=dirt_hill`, half a metre a step) crowned by great dead trees (`huge_rotten_tree size=`). In order: the Shallows, a dry path winding north beside the first toxin, Fen Lurks lying in the mire as reed hummocks; the great rotten bridge, decked in `rotten_wood` and two abreast, over a lagoon of sink-holes (`water drown=mire`) to the old moot in its middle: two of its spans are rotting `plank`s over a fouled pool (`water afflict=toxic:` with no `drown`: a fall into it costs HP, works its whole dose in at once and casts you back onto the last sound timber); the rotten lever at the moot's heart (`lever model=rotten`) lets down two great rotten drawbridges (`bridge lever=fen_causeway model=rotten`), north to the gate apron and the path east to Tyrant's Isle, where the Mire Tyrant keeps the north beacon on a ring of slow mud, and east into the Reedbeds, deep mire dark under reeds taller than you (`dark=`), ribs of mud winding through them to the east beacon's mound, after which the fen can be crossed dry (`test_once_the_bridges_are_down_the_fen_can_be_crossed_dry`); the west beacon stands in the Drowned Hamlet, its huts sunk to the eaves, reached dry before any lever by the West Sunken Way, a trench of mossy cobbles (`tex=cobble_moss`) cut a metre below the mire between low stone walls from the watch-post court (`test_the_west_sunken_way_runs_dry_under_the_mire_between_low_walls_out_to_the_west_beacon`), Bileguts crawling it. Two shortcuts: the hamlet's leaning watchtower (`lever model=prop` knocks its rotten prop away; `bridge lever=fen_tower model=watchtower`, five tiles standing as a tower, `fen_models.watchtower_bridge`) falls across the lagoon onto the moot (`test_the_hamlets_watchtower_falls_across_the_lagoon_onto_the_moot_as_one_span`), and the Reedbeds' dyke drops 1.2 m into the shallows near the shrine, with no climb back (`test_the_reedbeds_dyke_drops_into_the_shallows_with_no_climb_back`). Off the way: the Marsh-light Hollow, darker still, its lights drifting over sink-holes (a chest of Blue Moss); the Sunken Hut off the shallows (Fenbane); and the Drowned Tower by the west culvert, stepping mounds from the gate apron to a ruined stair up to its top, h 2.4, and a chest of Mender's Kits (`test_the_drowned_towers_stair_climbs_to_its_top_and_its_chest`); broken runs of the marsh-folk's old walls stand out of the mire here and there; `test_cinderhold_is_solvable`, the `test_*fen*` tests in `tests/test_cinderhold_world.py`), its card reads "Sallow Fen" (a `region` band either side of the fen gate) and "The Cinderhold" as you go up through the gate onto the Gargoyle Way, the ash road running straight to the long bridge between gargoyles crouched in facing pairs in niches in its cliffs, the wayside shrine in a court off its east side; then the long bridge, the gatehouse and postern, the foundry and the smelter pits below it, the ashworks, the rampart and the tower stair up to the keep), `cinder_keep` (the keep, a map of its own
  behind the door at the top of the tower stair: the postern landing, the great hall, the switchback stair,
  the antechamber's shrine and the walled rooftop where the twin gargoyles perch), `harrow_sewers` (the
  sewers under the town, reached by four grates (`sewer_grate`) in the town's corners that each drop onto the ladder
  (`sewer_ladder`) under them, at the same tile, each up its own 11 m brick shaft (a `ceil=11` floor, walls beside it `top=11`) to a black mouth: the North Sluices, the Market Drains (narrow vaulted runs,
  its `start`), the Canal Culvert and the Quay Outfall, all joined through the Cistern and its shrine;
  Mother Gnawl's nest between the Cistern and the outfall, a great door at each of its two mouths (two
  `door boss=matron_dead`: an arena each over the same tiles, sealing, fogging and opening together), and
  8 m down the outfall's U-turn stair the Sump and the Sodden Pall's cistern behind its great door. Shortcuts: a barred door down from the sluices, the sluice
  pit's drawbridge and a lift from the Sump up to the Cistern (an 8 m ride). Wadeable `sludge` floors (`slow=`, some with
  `flow=`) hold its drowned and leeches; walled in `sewer_brick` under a `sewer_vault`;
  `test_harrow_sewers_is_solvable`; once the Pall falls, the breach in its cistern's north wall,
  `exit model=cistern_breach yaw=90 requires=pall_dead`, leads down to Old Harrowmere (a brick-lined black tunnel stood out of the wall, `sunken_models._breach_opening`, as `sunken_stair` is at the other end); like every gate set
  into a wall, it needs the `yaw=` that turns its back (-X) to the wall), `old_harrowmere` (the
  sunken first city, in a cavern below the sewers: a vertical map of tiers over a 40 m `chasm` that kills,
  with no sky: the cavern's vault (`[meta] vault = 24`, below) hangs over it all. The Breach Landing (h 0, its shrine and the
  `sunken_stair` back up to the cistern), the Cliff Stair down the north wall to the bell-keepers' terrace
  (-8), a bridge out to the Bell Tower, whose stair winds down round three sides of its brick core to the
  Aqueduct (-16), the Colonnade, the Grand Stair down to the Drowned Plaza (-20) under a great rift of
  daylight in the vault (`sun_shaft height= width= rift=36,7 rift_yaw=90` over its fountain places the
  rift; no beam falls from it, with warm `light`s at its foot; `waterfall`s pour from fissures under the vault past the
  plaza and the Bell Tower into the chasm), and the Keystone's Foundation Court (-22) behind two
  `door boss=keystone_dead` (the front one at the end of the roads of light, ward decks over the chasm
  east of the plaza, below; the rear one out to the lift room; one arena, like Mother Gnawl's nest). The
  shortcut: a locked lift from the lift room 22 m up to the dark gallery cut through the rock from the
  landing, behind a plain stone `door model=stone` in the landing's south wall at 3,8 (unlocked, two-way;
  `test_a_plain_door_leads_from_the_landing_down_into_the_old_gallery`). A false wall in that gallery opens on the Bell-keepers' Oubliette (h 0, under its own
  `ceil`, lined in `sunken_brick`): a corridor of barred cells (`gate lever=oubliette`) holding Aubel,
  Coldry, Ysolde, a hollow inmate and a mimic, and the gaoler's hall with the lever and the Torch
  Greathammer. Every cell is walled off from the corridor but for its bars, so its prisoner is only
  spoken to through them until the lever (the test checks no prisoner's tile can be walked to before
  it). Two more false walls (`top=24`, as the map has no ceilings) open narrow fissures: one in
  the plaza's west cliff with the Ember Stone Sword, one in the lift room;
  `test_the_oubliette_hides_behind_a_false_wall_and_its_lever_opens_the_cells`. A second lever in the
  gaoler's hall (`lever id=under_stair`) raises the bars either side of the gallery, the gaolers'
  postern (`gate lever=under_stair` at 4,18 and 2,18), onto the Under-Stair: it winds down the cavern's
  west wall (0.5 m a tile, its own `ceil` all the way) to the Under-Cells (h -6, rows 47-58 below the
  court): the flooded cell block (a `water`-textured floor with `slow=`), the interrogation hall (a taller
  `ceil`; a gaoler and a golem), the warden's office, whose lever (`lever id=undercells`) raises every
  cell front below, and past it the flooded deep cells, where Brannick and Sister Vell are held. A hint at
  the stair's foot sets `visited_undercells` (a `hint` may add `sets=<flag>`);
  `test_the_under_cells_lie_down_the_gaolers_stair_and_the_wardens_lever_opens_them`. East of the roads,
  on its quay (x 45-47), the Mortar Sisters' Workshop: their ward-stone carving benches, golems and a
  sexton, a lore hint and a reward chest; `test_the_mortar_sisters_workshop_stands_east_of_the_roads`.
  Broken colossi of Lyra the Embracer (`lyra_statue`, `prison_models.lyra_ruin`: the prison's `old_idol`
  some 8 m tall, arms snapped, some lying at her sides, her head gone or toppled on some) stand on the
  plaza's north rim facing the fountain, two on its south rim flanking the view of the Keystone's great gate, at the back of the workshop and at the court's east
  end; each fills its tile, and nothing of her lies behind her, so her back can be to a drop or a wall.
  `seed=` picks how one is broken (else its tile does), and `model=overgrown` is the Verdant Hollow's, behind
  the Reed Islet's chest: the same colossus under a strangler fig (`verdant_models.lyra_overgrown`).
  The `energy_core` (the mortar-light, `seal=c`) stands at the heart of the fountain's pool at 21,28,
  under the rift (the `sun_shaft` beside it at 21,27), teal `light`s (`color=0.45,1.25,1.0`) round it.
  Its `scale=1.7` draws it all bigger; past its own size its body fills the tiles round its own
  (`world.core_footprint`, here the whole pool, so you cannot wade in beside it) and a blow reaches it
  from their edge (`World.strike_core`). Its own light is raised to its heart with `y=` and widened with
  `light_radius=` (its `radius=` is the reach it sustains golems within);
  `test_a_scaled_core_fills_its_pool_and_is_struck_from_the_rim`.
  `sunken_tower height=` landmarks rise out of the chasm. Bell-Harpies (`harpy`, flyers) wheel over
  the plaza and the terrace and out over the chasm. Paved in `ochre_flag`, walled in
  `cavern_rock` and `sunken_brick`; the map is drawn by a script's layout, one legend letter per height;
  `test_old_harrowmere_is_solvable_from_the_breach_down_to_the_keystone`), `vesperholm` (the Moonbound City behind the Vesper Gate in
  the east end of Harrowmere's north wall, at the head of the Vesper street: the town's `exit model=vesper_gate`,
  always open, ends a straight walk north up the street between its lamps, and leads to
  its `start` in the hall of the Glimmering Cave, before the gate home (never shut either), which brings you
  back just south of it. The cave (`crystal_rock`, lit by `moon_crystal` clusters standing on its floors and
  `hanging_crystal`s hung from its roof, three Glassmites folded among them) climbs half a metre a tile,
  never a step too tall, from the gate's hall at 0 m through the tall geode gallery at 2 m, along a ledge
  over a crystal chasm (a Lantern Wraith throws across it from the gallery), up through the moon-pool
  grotto open to the sky (two Moonhounds, a coffer in the side grotto east of it) to its mouth (a
  `crystal_arch`, the cliff's face built up over the way out) onto the overlook, 6 m over the court
  under the open moon, where the shrine stands and the whole city spreads out north to the cathedral;
  a `moon_stair` 12 tiles long (the city's own grand stair, its pier lamps lit by orange `light`s on
  its 4th and 8th tiles) goes down from it into the Gate Court;
  `test_the_vesper_gate_opens_into_a_crystal_cave_that_climbs_to_an_overlook`. Under the `moonlit` sky (a vast, bright full
  moon in the north, wisps of cloud across it, the sun buried in a bank of cloud in the south), a pale
  blue-silver ambient and a fog reaching 84 m: the Gate Court, Lantern Square and its
  shallow moon pool, the Landing on the gorge's edge, Lamplighters' Row and a hidden court behind a false
  wall; the gorge (an 18 m `chasm`) between the lower town and the castle, crossed by the Glass Bridge
  (`moon_glass`) at the west street's head into the castle's postern; the bailey, the west chapel and
  the Duchess's garden; the Cathedral of the Long Night, its nave, and behind its great door
  (`door boss=duchess_dead`) the choir floored in moon-glass where Duchess Ilvane waits. Her choir has a
  second mouth, a back door in its east wall (`door boss=duchess_dead rear` at 32,23: it seals, fogs and
  opens with the great door, and `rear` keeps the compass off it), onto a flat landing level with the
  choir, and the stair north off it up through the cathedral's east wall and the stair tower on its
  north-east corner (its `stair_flight` starts on the tile past the landing, at the choir's floor, and
  climbs 0.6 m a tile, `collision.STEP_HEIGHT`, under its own vaults), out onto a flying stair one tile wide that climbs west over the drop behind the
  cathedral (an 18 m `chasm` either side, a Lantern Wraith throwing down it from the Moon Terrace at
  8 m), then a grand stair (`moon_stair`, three abreast between cheek walls) north up to the forecourt
  of Lyra's Chapel at 11.5 m, on its crag behind the choir (two Pale Sentinels keep it): a nave of
  `moon_glass` under a vault 12.5 m high, its walls rising to 26 m over the cathedral's 14, behind its
  own `moon_portal` and under a `grand` `moon_roof` higher than the cathedral's. The Argent Sigil lies
  in the hands of Lyra the Embracer on her altar in the middle of the nave (`altar item=argent_sigil
  model=lyra` at 21,5; the Duchess drops nothing), and once it is lifted the portal to Herran's Castle
  opens in the apse behind her (`exit model=argent_portal requires=argent_sigil_taken hidden` at 21,2;
  its arch stands there dormant, dark and empty, until then). The great door stands on passage floor
  (`on=p`, a 4.5 m vault), so the wall over it is solid up to the nave's ceiling. The choir's back wall
  (`Ъ`) rises to 14 m, as high as its other walls and its roof, and three `moon_great_window`s (`rise=`
  and `size=`; tall triple lancets of stained moon-glass under a rose) fill its bays both inside, over the
  choir (`Ӂ`), and outside, hung from the drop's tiles (`Ѣ`); it and the chapel's walls are `dress=cracks`, cracked only near
  their tops (`[meta] crack_span`), where they are seen from the climb. So are the gorge's end walls (`Ш`)
  and the backs of the lower town's houses over it (`Ч`), seen from the Landing and the Glass Bridge.
  The crag and the chapel are twenty rows north of the city's old edge: saves made before them are
  moved to match (`save_system.SHIFTED_MAPS`). Shortcut: the
  great bridge over the gorge, three tiles abreast and four long (`bridge rise=18`, one entity a tile),
  sunk on the gorge floor until its lever in the bailey raises it, back to the Landing. Walled in `moonstone`, paved in `moon_paving`, roofed in `silver_slate`;
  `test_vesperholm_is_solvable`), `vigil_chapel` (the Vigil Chapel, a small map of its own behind
  Old Harrowmere's lift room: the door in the lift room's south wall at 8,45, `exit model=chapel_door
  requires=keystone_dead`, stays shut until the Keystone falls, and leads to its `start` in the low
  vestibule, the way back right behind you. No foes: a tall nave of `moon_paving` under `silver_slate`, an
  arcade of pillars, pews facing the altar either side of a `nave_runner`, lower aisles lit by
  `moon_window`s, and up a half-metre step the chancel floored in `moon_glass`, where the Vesper
  Moonbrand stands planted in its altar (`altar model=moon yaw=90 said="..."`: `said=` gives the lines
  shown when you take its offering, one per `|`), veiled statues and candles about it;
  `tests/test_vigil_chapel_world.py`), `herrans_castle` (Herran's Castle, 40x84, built against the Hollow Peak, the black mountain behind
  Vesperholm, under the `storm` sky; its fog reaches 220 m so the peak (`hollow_peak`, a landmark on the
  keep's north wall, `yaw=-90` turning it to rise beyond the map) and the castle's `castle_tower`s
  (`style=round|square|octagon|belfry|keep`, `height=`, `width=`, each on a wall tile no one walks,
  `on=` its wall so the marker keeps the wall) stand out against it. Through the portal (`exit
  model=argent_portal requires=argent_sigil_taken hidden`, at 21,2 in the apse of Lyra's Chapel:
  `hidden` keeps an exit out of reach while it is shut, and undrawn but for an `argent_portal`, whose
  arch stands dormant; its twin stands at the ledge's south edge) you arrive on the Portal Ledge, its
  `start` and shrine, and go north along the Long Causeway, five tiles of `castle_flags` between low
  parapets over the gorge (a `chasm` with `fall=gorge`, the words for the plunge in
  `world.PLUNGE_MESSAGES`; its parapet is broken in two places), lined with `gate_statue`s and Grafted
  Footmen, to the platform before the barbican. Its gate is sealed (`door seal=gate model=sealed`,
  `world/seals.py`: a door bound to every foe the map marks `seal=<name>`, each a `once` foe, opens of
  itself for good once the last of them has fallen; interact says how many eyes still burn on it):
  a Castellan Warden waits on the deck of each tower either side of it, 8 m up a cage `lift` from the
  tower's room. Past it, the Outer Ward and its shrine; the Great Hall (12 m under its vault, pillars and
  `candelabra`, the light) and its east chapel; west, up a half-metre stair, the Hall of Sentinels, the
  two stone giants' arena between `door boss=sentinels_dead` and its `rear` door onto the keep stair,
  which climbs half a metre a tile to the library at 8 m. A `secret_wall` in the library's south wall
  hides a passage and the stair down to `herran_laboratory`; a stair on climbs to Herran's study at 10 m
  and its shrine, and behind `door boss=herran_dead` the anatomy theatre, ringed by a parapet of wall tiles
  (never chasm, which an arena's flood would leak into) and caged whole under its broken
  `anatomy_dome`, a cloister vault of iron set on the theatre's -X/-Z floor tile (`span=` tiles across,
  `walled=` the sides against the keep, where it rests on corbels instead of bars, `spring=` and `rise=`
  in metres), open to the storm through a breach in its north-east quarter. Herran rises five tiles in
  from his door, in line with it and facing it, as the other bosses do; his `telescope` (a blocking
  prop) stands in the far corner, trained out over the parapet. The castle is dressed throughout
  (`render/castle_props.py`, `world.CASTLE_DRESSING`, kept in one block of the tables): its great walls'
  faces open to the sky (round the Outer Ward, facing in, and the barbican's face over the platform)
  carry `castle_buttress`es on their own tiles (`on=# yaw=` out of the face, built from the wall's top
  down to the ground it faces, a gargoyle spout at each head and a pinnacle over the wall; `span=`
  metres of string courses, plinth and corbel table along the wall either side, which must run along
  solid wall only, never across a doorway, and shallow enough below head height to walk past); wall
  props hang on them and through the halls: `castle_window` (`style=lancet|twin|loop`, `light=candle|storm|dark`,
  `rise=` its sill: candlelit twins high in the ward and the barbican, arrow loops by the gates, lancets
  lit cold by the storm in the halls, the chapel and the study), `hand_banner` (Herran's open hand with
  the sun in its palm, on wine-dark cloth from a pole `rise=` metres up, `length=` long; `style=tapestry`
  is the Many-Handed's woven tapestry in the Great Hall, the Hall of Sentinels and the chapel),
  `anatomy_chart`, `specimen_jars`, `wall_chains` and `hung_cadaver` (`style=hook|cage`, a blocking
  prop), and `torch model=castle` (its torch held in an iron hand) by every door; `hand_standard`s
  stand on the parapets of the causeway and the platform (`on=p yaw=90`, the cloth turned to face along
  the causeway); `brazier model=castle` (its fire cupped in an iron hand) burns along the causeway,
  before the barbican, on its towers' decks and in the ward; `surgical_trolley`s stand in the chapel and
  the study, `broken_statue`s in the ward and on the Portal Ledge, and `breach_rubble` (low, never
  blocking) under the dome's breach in the theatre's +X/-Z quarter. `castle_bench`es (high-backed stone
  settles carved with the open hand, facing out of their wall by `yaw=`: cushioned, a candle burnt down
  on one, or broken at the corner, by tile) line the Great Hall, the library and the ward, and every
  chest in the castle is the household's `chest model=anatomist`. `#` and `%` are `dress=cracks`, so
  every face of them open to the sky cracks in `castle_props.CASTLE_CRACK`'s tones. A warm `light` burns in
  the library and the study. Walled in `castle_stone`, capped in `castle_slate`, paved in `castle_flags`, the mountain
  `mountain_rock`; `tests/test_herrans_castle_world.py`), `herran_laboratory` (Herran's Laboratory,
  32x32, hewn out of the peak under the castle, no sky and dark everywhere, `dark` 0.6 and over: the
  hidden stair's foot (and the way back up), the vat cellar (`vat`s, a light), the dissecting rooms
  west (`dissecting_table`s), the menagerie's pens east (`specimen_cage`s), the ossuary of hands south
  (`hand_rack`s, wall props), and Herran's own laboratory (`lab_bench`es, the Surgeon's Cleaver, two
  journal pages), whose far stair climbs back to the Great Hall (`exit oneway`). Its foes are the
  Amalgams and the Handcrawlers; walled in `lab_stone`, floored in `lab_floor`) |
| `src/ashen_vault/world/terrain.py` | Terrain: rafts, planks, ledges, rotten floorboards, chain lifts (pressure plates, call plates, `summon`), currents, thorns, chasm and river falls, hard landings, the log rack, spore pods (`World.terrain`) |
| `src/ashen_vault/world/hazards.py` | Dungeon traps: floor spikes, pendulum blades, crumbling floors, flame jets, magma vents (whose bombs are `Eruption`s with an `origin`); the bosses' fire eruptions and slam shockwaves |
| `src/ashen_vault/world/thin_walls.py` | Thin walls (`wall ... thin=<m>`): the slab each such tile stands as (hugging the side open to the sky, else a full wall it backs onto, centred between two rooms; a run keeps one line, `test_harrowmere_has_no_slits_between_its_thin_walls`), the margins it lends to its open neighbours (`Layout`), and how far a prop must move back to touch it (`inset`) |
| `src/ashen_vault/world/ramparts.py` | The great walls' dressing: every face of a `dress=rampart` wall turned to open sky-lit ground at least `MIN_HEIGHT` below its top gets a static `rampart_bay` (`town_models.rampart_bay`: a stepped plinth, a corbelled parapet with merlons, and a `pier` of three engaged columns every `PIER_EVERY` tiles and at each run's ends, blind round arches between), kept clear of wall towers, gates (`world.RAMPART_GATES`) and wall props. Nothing stands out past the player's radius, so bays need no collision |
| `src/ashen_vault/world/crenels.py` | The cemetery walls' tops: every face of a `dress=crenels` wall turned to open sky-lit ground, or to a lower wall's top, at least `MIN_HEIGHT` below its top gets a static `crenels` run on the wall's top edge, at that wall's own height (`cemetery_models.crenels`: a corbel table, a parapet reaching `DEPTH` back over the top and `OVERHANG` out past the face, a coping and two merlons a tile, a few pierced by slits or crumbled); a run goes straight on only into one of its own height; at an outer corner the x-facing run reaches over the other's overhang and the z-facing one stops short, and an inner corner between two runs of one height gets a square `crenel_corner` merlon; a run ending against a taller wall butts into its face, and one ending anywhere else (a doorway, a wall of its height with no parapet) is closed by a square end merlon (`Run.caps`); a doorway walled up to its walls' top (`walled_lintels`, `bridges`) carries the run across it instead. `World._dress_crenels` keeps them a tile clear of gates (`world.RAMPART_GATES`), except a door walled up to the walls beside it under the sky (a boss door's infill, a grille's capped frame), where they run up to its tile and close there, and the low `cemetery_gate`, which they crown over. No collision. A `corner_turret` marker (`on=` the wall) on the wall tile at an inner corner raises a round turret there (`cemetery_models.corner_turret`, static, a landmark): `turret_seat` finds the one diagonal of open ground it closes (an error anywhere else), its shaft rises from that ground engaged in the corner (standing out less than you can come near it), corbelled out in stepped stone courses under the walls' top into a drum `TURRET_RISE` high under the same parapet and merlons; the corner merlon on its tile is dropped and the runs either side stop just inside its drum (`layout(towers=)`), so none pokes through it. `merlons(run)` gives the top of each whole merlon on a run, where the crows perch |
| `src/ashen_vault/world/crows.py` | The cemetery's crows (`World.crows`, drawn by `WorldView._draw_crows` with `cemetery_models.crow`): a `crow` marker on the ground before a `dress=crenels` wall puts one on a whole merlon of the run over that face (`on_walls`; on its coping if neither merlon is whole; a marker before no run is an error), and `crows=<n>` on a `tree kind=dead` puts one on each of `n` of its limbs (`in_trees`, through the limbs `dead_tree_limbs` lays out, which `town_models.dead_tree` draws). Each idles on its own clock (`cemetery_models.crow_idle`: its head jerking round, a hop now and then, a ruffle of its wings). Come within `SCARE` (horizontally) and it takes flight, clattering (`wings`), startling any perched within `FLOCK` of it; it climbs away from you and is gone after `GONE` seconds, for good: nothing saves it, so they are back only when the area loads again (not when foes respawn) |
| `src/ashen_vault/world/currents.py` | Running water: which floor textures slide and how fast (`flow=` on a wadeable floor, `[meta] river_flow = <x> <z>` for a gorge's river), and the sheets of foam over a gorge's river, white round what stands in it |
| `src/ashen_vault/world/earth_dressing.py` | What shows in walls cut in the bare ground (`lining=earth_wall` in a floor's legend: the Verdant Hollow's Burrow and the House's cellar): a crack, bedded stones, root ends or a slump of clods, one face to every stretch of such a wall, no two neighbours alike, laid out from the map alone; `World` turns each into a static `earth_face` prop that blocks nothing |
| `src/ashen_vault/world/gorge_dressing.py` | What grows on the cliffs of a gorge with a river (`river_flow`), where they are of `gorge_rock`: great cracks, vines, ledges, moss and boulders, laid out from the map alone |
| `src/ashen_vault/world/ground_fog.py` | Low ground fog: a floor with `mist=<metres>` in the legend lies under a mist that deep, drawn as three stippled sheets (`LAYERS`, at shares of that depth) that drift slowly each its own way (`drift`, under `MAX_DRIFT`). It thins to fewer sheets where it runs out onto open ground without mist (`layers_at`; walls hold it in). Only open-sky floors take it. It is only drawn (`WorldView.mist_batches`, built once in 1 m squares, lit as baked props are, and slid each frame by the shader's `uvShift`; it parts round you within `world_view.MIST_NEAR`, `nearFade`): no collision, no sight lines |
| `src/ashen_vault/world/wall_cracks.py` | The cavern walls' cracks: along every straight run (at least `MIN_RUN` tiles, one top) of faces a `dress=cracks` wall turns to open sky-lit ground at least `MIN_HEIGHT` below its top, a few static `wall_crack`s (`sunken_models.wall_crack`: a long jagged fissure of quads a hair off the wall, a black core over a lip of shadowed stone, offshoots forking up and down it, a `SEEP` share with a faint thread of teal mortar-light), one about every `EVERY` m, at least `MIN_GAP` apart and `END_CLEAR` from a run's ends, seeded from the map so the same walls always crack the same way, the tallest kept past `MAX_CRACKS`. A face over the chasm is cracked only its top `MAX_SPAN` m, or less on a map that sets `[meta] crack_span` (Vesperholm's 14). A map may let shorter runs crack (`[meta] crack_run`, the Cinderhold's 2) and set its own seep share (`crack_seep`). Each crack takes its wall's tones (`world_view.CRACK_TONES`: moonstone cracks blue-black, moonlight seeping up a few; the Cinderhold's `black_brick` and `cliff_rock` soot-black, its fires glowing through). `World._dress_cracks` keeps them two tiles clear of gates (`world.RAMPART_GATES`), lifts, false walls, falls and lavafalls (`world.CRACK_CLEAR`) and a tile clear of wall props, but only off the own tile of a window hung high on a great wall (`world.CRACK_SNUG`: the Cinderhold's `great_window`), so the bays between them still crack. No collision |
| `src/ashen_vault/world/ceiling_roots.py` | The roots through the Verdant Hollow's ceilings: every ceilinged floor tile with `dress=roots` gets a static `ceiling_roots` (`verdant_models.ceiling_roots`) whose roots run on into each dressed neighbour under the same ceiling (both tiles work out the same crossing point), break in over solid walls, and hang at most down to `HEADROOM` over the floor (`MIN_HANG` under the lowest ceilings) |
| `src/ashen_vault/world/gibbets.py` | How a gibbet `cage` hangs: `beam` gives a cage under open sky its `Beam` (the wall it juts from, its reach, its hook's height, the height of the parapet whose post carries it, if any), set on the cage's `Prop.beam` and facing at spawn; under a ceiling it has none and hangs on its chain (`models.cage`, else `models.beam_cage`) |
| `src/ashen_vault/world/winches.py` | The lift winches: a `winch` (a wall prop) works the nearest lift within `REACH` (`World.winches`, built once the props are spawned). Its drum's turn, the chain wound on it and the links sliding along its chain all follow the deck's height (`drum_turn`, `wound`, `chain_links`), so it turns only while its lift moves, one way going up and the other coming down. Its chain (`cable`) rises from the front of the drum to a sheave on the wall over it and runs on under the ceilings, square to the walls (along x then z, or z then x, whichever is clear), to the pulley beam at the head of the shaft (`pulley_height`, which the lift's own chain hangs from too); where no clear way runs there (a winch on the floor below the beam, under a lower ceiling) it rises into an iron collar in the ceiling. Place a winch on a landing beside the shaft it works, its back to a wall; `tests/test_winches.py` checks every prison winch |
| `src/ashen_vault/world/gorge.py` | The open gorge (`[meta] open_gorge = true`, the Verdant Hollow only): every chasm reaching the grid's west or east edge runs on past it (`reaches`), its river (`river_cells`, bands of cells doubling in size out to `REACH`), its cliffs up to each bank (`cliffs`), the banks' ground (`bank_strips`) and a dense undergrowth along them (`stands`), all built into the static mesh by `MeshBuilder._build_far_gorge` under the land's own fog; `World` plants two staggered rows of trees along each bank out to `TREES_OUT` (`trees`, `far_tree` props, baked and drawn out to the fog), and no rim wall is drawn beside the edge tiles it runs on past (`open_rim`: its own, and open ground within `BRINK_ROWS` of it, where a blocking `tree` keeps anyone from walking past the rim) |
| `src/ashen_vault/world/sea.py` | The open sea (`[meta] open_sea = true`, Harrowmere only): the deep water and its far reaches past the grid's south edge (`far_cells`, bands of cells doubling in size out to `FAR`) go into the mesh builder's own `sea` batch, which `World._draw_sea` draws under a fog `SEA_REACH` times thinner than the land's, so it runs on to the horizon; the sun lays a twinkling path of glints on it (`glitter`, the cut-out `glitter` texture, coloured by `sky.sun_color`) |
| `src/ashen_vault/world/darkness.py` | Dark tiles: how your light and the fog close in, Lumen and the Veil of Mist |
| `src/ashen_vault/world/doors.py` | One-way doors (`door from=`): which side lifts the bar; plain wooden doors (`is_plain`) and cell doors (`swings_away`): which side one was opened from (`Prop.opened_from`, set by `World.open_door`) and which way it swings (`swings_toward`) |
| `src/ashen_vault/world/arena.py` | Boss arenas behind a `door boss=<dead_flag>`: the flood-filled lair, the fight that seals the great door, and the fog (`fog:<map>:<tx>,<tz>`) left after you die in there |
| `src/ashen_vault/world/hints.py` | Tutorial hints (`hint text="...\|..."`): shown once, the first time you step onto any of its marker's tiles (`hint:<map>:<marker>` flag); `World._update_hints` fires them |
| `src/ashen_vault/world/regions.py` | Named regions within a map (`region name="..."`): markers in a band either side of a border; stepping onto one of another region raises its name as the area card (`World._update_regions`, `Game.announce_region`), and on arrival the nearest marker names the region you are in (`World.region_at`) |
| `src/ashen_vault/world/footsteps.py` | Footsteps: each floor `tex` belongs to a surface (stone, wood, soft, mud, water, metal, gravel, glass (Vesperholm's `moon_glass`); the platform under you overrides it), and `Game._footstep` plays its `step_<surface>` sound. A new floor texture needs a surface (`tests/test_footsteps.py`) |
| `src/ashen_vault/world/rest.py` | The shrine rest: timing and the pixelated ember fog pattern drawn while you pray |
| `src/ashen_vault/world/sky.py`, `render/sky.py` | Skies (`[meta] sky = overcast\|dusk\|jungle\|ember\|moonlit\|storm`): a gradient dome meeting the fog at the horizon, a sun and halo, drifting cloud banks and an overhead cap, horizon mist; every sky's sun stands at `SUN_AT` (low in the south, over the town's sea), the same `SUN_SIZE` disc (Harrowmere's) on every map, only its halo's colour and width changing with each sky's haze (`test_every_sky_puts_the_sun_low_in_the_south_over_the_towns_sea`), but Vesperholm's `moonlit` sky hangs a vast pale moon at `MOON_AT` instead (high in the north, over its cathedral; `Sky.moon` makes it full, lit all over and a touch dimmer at its limb, `LIMB_SHADE`, its seas scattered across it, `sky.maria` / `MARIA`, and still wisps of cloud across it, `sky.wisps`) and buries the sun itself in a bank of cloud silvered at its rims (`Sky.veiled`, `sky.shroud`, with a faint glow round it) among a crowd of stars (`Sky.star_count`) that reach up to the moon's bright corona (`Sky.corona`, `CORONA_SCALE`; stars keep only `Sky.star_clear` degrees clear of the disc, and shine over its halo), with the galaxy's band strewn across them (`Sky.galaxy`, `sky.galaxy_field`) and moonlit cloud overhead; every other sky shows that same moon from afar over its own land (`Sky.far_moon`, a `FarMoon`: the same `MOON_SIZE` disc as over Vesperholm, so it looks alike on every map, but paler and dimmed by its sky, its `far_moon` and `far_wisps` layers drawn under the drifting clouds so they pass over it, its halo, `FAR_MOON_HALO`, in the dome, no stars on it; `test_the_moon_is_the_same_size_over_every_map`); Herran's `storm` sky, a near-black night over the Hollow Peak, veils its sun too; the Cinderhold's `ember` sky raises a burnt ridge along its northern horizon beside the far moon (`Sky.ridge`, a `Ridge`: jagged shoulders and a broken cone looming over the fortress's walls, `sky.ridge_profile`, its foot lit by its fires and lost under the mist, its caldera glowing, rivers of lava down its face and a plume of smoke drifting off it; drawn over the clouds and under the mist, `sky.ridge`); stars glint behind the clouds (`Sky.stars`, their brightness; only faint ones in the jungle's haze), its disc drawn over the clouds (`sky.sun`) and its halo behind them; dimmed by darkness and the Veil. Built pure in `world/sky.py`, drawn first each frame without fog or depth by `render/sky.py` |
| `src/ashen_vault/world/atlas.py` | Where the lands lie, so every sky shows the world's great landmarks at their true bearing and size (`[meta] atlas = <place>`, on every sky-lit map; `test_every_open_map_has_a_place_in_the_world`): each place's position in km (`PLACES`, x east, z south: Harrowmere in the middle, the cemetery west, the Verdant Hollow east, the Cinderhold NNW up the north road, Vesperholm NNE through the Vesper Gate, Herran's Castle up on the Hollow Peak behind it to the north-east) and its eye's height, and the `LANDMARKS`: the volcano (set where the Cinderhold's own ridge stands, az 243 and 5 km off) and the Hollow Peak; `sight(place, landmark)` gives a landmark's bearing, distance and the height its top stands over the horizon, None where you stand on it. `sky.get` fills each sky with what its place sees, the same object every time for a map so it bakes once: the volcano as the `Ridge` (from the Cinderhold exactly `Ridge()`; farther off narrower and lower, `Ridge.scale`, its plume shrinking less, `Ridge.plume`, hazed into the sky's mist and its smoke into the sky's cloud), and the Hollow Peak as a `Peak` (`sky.peak`, `sky.peak_profile`: black rock with snow on its tops and a cleft summit like the `hollow_peak` model, its foot hazed, a flat anvil of the sky's own cloud darkened by the storm round its summit, clear of the moon; drawn over the mist), none over Herran's Castle, which stands on it. Low `Range`s of hills along the horizon are the sky's own (`Sky.ranges`, `sky.range_profile`, `sky.ranges`, drawn over the mist so their feet melt into it): the Harrow Downs west, north and east of the town with a headland either side of its open sea (`dusk`), burnt hills east of the Cinderhold and south behind the fen (`ember`), the downs faint over the cemetery (`overcast`); `test_low_ranges_ring_the_lowlands_but_leave_the_sea_open`, `test_the_volcano_smokes_on_every_horizon_where_it_lies`, `test_the_hollow_peak_stands_under_its_storm_north_of_the_lowlands_and_clear_of_the_moon` |
| `tools/level_planner/` | A top-down level planner (`index.html`, open it in a browser; a design aid, not part of the game): paint tiles, pin NPCs, gates and wells, export JSON or an ASCII grid. `map_to_planner.py <map>` turns a game map into JSON for its Import box |
| `tools/level_sketch/` | A free-form top-down sketchpad for level design (`index.html`, open it in Chrome; a design aid, not part of the game): shapes, lines and markers measured in metres, on layers, over an optional faint underlay of a game map (`map_to_underlay.py <map>`), saved as `<name>.sketch.json` + `.svg` in `sketches/` for planning a level's rebuild. Its logic is `model.js`, tested with `node --test tools/level_sketch/` (not in CI) |

## Rules

- `[meta] name` is the area's name as the player sees it: raised in the logofont over the screen as
  you enter (`hud.area_title`), so it must be letters and spaces and fit the screen
  (`tests/test_ui_logic.py`).
- A chest backs onto the wall behind it (its `yaw=`, or facing the most open side). `[meta] chests = flush`
  (the Verdant Hollow) stands a map's chests hard against their walls, their open lids upright
  (`TileMap.flush_chests`). One backed onto a `dress=curtain` or `rampart` wall stands out by the depth of
  the bay behind it (`ramparts.DEPTH`), so no buttress swallows it.
- Loose `bones` lie one of three ways by their tile (`models.bone_layout`): a body `fallen` on its back, one
  `strewn` about, or a `heap` with two skulls on it. A Bone Crawler at rest is drawn as one.
- Map grids are whitespace-sensitive. Don't reformat `.map` files. Each grid character is one 2 m tile;
  an `[entities]` marker places a prop, enemy or hazard there, standing on the legend tile named by
  `on=` (the map's `default` otherwise). With `entity_floor = auto` in `[meta]` (the prison uses it), a
  marker without `on=` stands on the floor most of its neighbours share, so one marker serves every
  level. Maps with more markers than ASCII has letters use Latin-1 ones (`À`, `Ñ`...); the Verdant
  Hollow gives every marker its `on=` instead, one marker for each prop and floor, and its tiles run on
  into Greek lowercase (`α`, `β`...). Wall props (torches, banners, shackles, racks) hang on the
  adjacent wall and chests/altars turn to face the open side automatically, so they rarely need `yaw=`.
  A chest (and the chest mimic) with a wall behind it sits back against that wall (`TileMap.seated`,
  `tests/test_seating.py`), so place chests beside a wall.
- Floor legend entries can add hazards: `hurt=<hp per tick>` (thorns), `flow=<dx>,<dz>` (a current),
  `slow=<multiplier>` (mud), `afflict=<ailment>:<per second>` (a fouled mire that builds that ailment while
  you wade it off any platform, `terrain.MIRE_TICK`; no hazard, so foes wade it too; on a `water` tile
  that casts you back, a fall into it works the whole dose into you at once), `pit` (a hole you can walk into; you fall, are hurt and hauled out), `lava` (a
  pit that sears `LAVA_SHARE` of your max HP the moment you touch it and hauls you out; give it
  `tex=lava`) and `chasm` (a sheer drop: a raft, plank or ledge carries you over it). No invisible walls:
  the player may walk off into water or a chasm (`Terrain.open_to`; only a lift's cage hanging above
  you shuts its shaft), while foes never step onto either. Water casts you back ashore, hurt, unless the legend marks
  it `deep` (the town's open sea, which `world/sea.py` and the mesh builder draw out to the horizon) or
  `drown=<key>` (water you drown in that is no open sea: the Sallow Fen's sink-holes, `drown=mire`): going
  in is a drowning
  (`Terrain._drown`, the plunge again, sinking slowly) that kills you within `terrain.DROWN_TIME`.
  `Tile.drown` keys the words for it, `world.DROWN_MESSAGES` going in and `world.DROWN_DEATHS` at the
  end (`deep` water, and a bare `drown`, is the "sea"; a new key needs an entry in both). The bogs
  (the sewers', the Hollow's, Vesperholm's moon pool) only cast you back; going
  over a chasm's brink is a plunge (`Terrain.plunging`, input locked) that kills you within
  `terrain.PLUNGE_TIME`, unless the chasm floor lies within `FALL_SAFE` of you (an empty shaft's
  bottom, which is only ground). A chasm's `fall=` keys the words for going over its brink
  (`world.PLUNGE_MESSAGES`: Herran's `gorge`, the Verdant Hollow's `river`). No one walks into a tile
  whose `ceil` is at or under their feet (`collision.passable`): that is rock between you and the room
  under it, as over a culvert beside the top of a lift down to it. Floors with `tex=lava` are drawn
  at full brightness and light their shores (`mesh_builder.lava_lights`), chasms included. Drops over
  1.8 m cost HP (`FALL_PER_M` a metre), except into a `pit`; a drop of `terrain.FALL_LETHAL` (8 m) kills,
  but not on the spot: stepping off an edge over one (a ledge, an empty lift shaft, a lift's deck) you
  fall it, the view dropping, until you hit whatever is below (a lift's deck included), as over a chasm
  (`Terrain._lethal_drop`, `fell_into == "drop"`, `world.DROP_MESSAGE`).
  A river's floor may add `gleam=r,g,b`: moonlight it throws up the cliffs over it, baked, fading out by the
  brinks (give it to the tiles the river is drawn over a culvert on, too).
  A floor may add `mist=<metres>`: low ground fog that deep lying over it (`world/ground_fog.py`; only
  drawn, the Cemetery of Ashes' hollow, lower field and the Sexton's yard). Mark every tile of the floor it should cover,
  paths included, or the mist thins along them.
  Any tile may add `dark=<0..1>`: the share of the map's ambient light it loses. Lights still shine
  there, and standing in one shrinks your own light and pulls the fog in (`world/darkness.py`);
  Lumen pushes both back.
  Terrain entities: `raft to=tx,tz speed= phase=`, `plank`, `ledge deck=`, `boards deck=` (rotten
  floorboards that break for good), `lift top= [start=top] [locked] [speed=] [model=cage|rune]` (a chain lift:
  its tile is a `chasm` shaft whose floor is the bottom stop and whose `ceil` clears `top`. It works
  like Dark Souls': stepping onto the pressure plate in the middle of its deck (`terrain.PLATE_R`)
  sends it to the other end (step off the plate and on again to go back), and stepping onto the call
  plate set in each landing's floor just out from the shaft (`Platform.calls`, `terrain.call_plates`)
  brings it. A `locked` lift is a one-way shortcut: it rests at its `start` end, the end you reach
  first; the far landing's call plate only clicks and says it is fastened (`Terrain.refused`), until
  its first ride frees it for good (`lift:<map>:<tx>,<tz>` flag; that plate then calls it too). Lifts
  have no levers. Floors a lift
  joins sit far apart (the prison's two floors, 6 m), so a ride feels like one. `model=cage`
  draws the prison's barred jail cage, open on the sides that face a landing (`terrain.lift_doors`), its
  Call Plates plain round iron plates in rings of stone, rusted (`prison_models.cage_call_plate`); `model=rune`
  Old Harrowmere's chainless stone deck borne on rings of teal glyphs, its plates rune plates that flare
  underfoot, its glyphs cold until a `locked` one is freed (which it announces in its own words,
  `world.LIFT_FREED`); it rings as stone underfoot),
  `bridge lever=id hinge=n|s|e|w deck=` (a drawbridge standing raised on its hinge side until its
  lever lets it down, for good; with `rise=<metres>` instead it is a span of a stone bridge sunk that far
  below its deck, which its lever raises out of the chasm over `terrain.BRIDGE_RISE` seconds, to one
  `stone_rise` rumble and one `stone_land` boom for all its spans: give every tile of it the same lever,
  and lay it out north to south, as many abreast as it is wide; `terrain.bridge_spans` works out each
  tile's parapet, piers and place along its arches (a gap in its rows, a pier of solid ground, splits
  it into two spans, each with its own ends), and `moon_models.great_bridge` draws it; with no lever it
  stands from the start, and `model=cast` builds it as the Verdant Hollow's Old Span, of overgrown
  cast stone under a broken parapet (`verdant_models.cast_span`, baked like a prop); stone bridges are drawn out to the fog; with
  `model=rotten` it is a span of the Sallow Fen's great rotten drawbridges: a line of drawbridge tiles
  running out from their hinge with the same lever and `hinge=` swings as one deck from the bank,
  `world.bridge_runs` gives each tile its place along it, and `fen_models.rotten_drawbridge` draws it;
  a `bridge model=slab` with no lever is the Verdant Hollow's Low Span, standing from the start:
  give a line of its tiles the `hinge=` side of the bank it leaves, `verdant_models.low_span`, baked), `log_chute to=tx,tz every= speed= logs=` (a log rack that only
  releases while someone climbs its slope) and `spore_pod every=` (its cloud chokes for
  `SPORE_DAMAGE` and builds `SPORE_POISON` poison each cough, without slowing you: walk through one
  cloud and the meter falls short, linger for a second and you are poisoned).
  Hazard entities: `spikes`, `pendulum`, `crumble`, `flame_jet dir=n|s|e|w len= every= phase=` (a
  nozzle on the wall behind its tile firing `len` tiles along `dir`) and `magma_vent radius= every=
  count= phase=` (stands in a lava chasm; lobs bombs at open-sky solid ground within `radius` metres,
  the first at you).
  `[meta]` may set `model_range`: metres beyond which small models stop being drawn, short of the fog's
  end, on a map that sees far, and `indoor_range` a shorter one while you stand under a ceiling (the far
  rooms are walled off). Props wholly behind the eye are never drawn (`world_view.behind_view`).
  A wall standing behind a lower one (a curtain wall behind its cliff, a tower behind its parapet) is
  built where it rises above it (`MeshBuilder._exposed_walls`), so a tall wall can back a low one.
  `[meta] roofs = true` (the Cinderhold uses it) closes a map seen from above: every ceilinged tile
  gets a roof (`roof=<h>` in its legend, at least `mesh_builder.ROOF_SLAB` over its ceiling;
  `roof_tex=`), the walls rising past a roof show their faces above it, and every wall tile is capped.
  A passage through a wall is roofed at the wall's height (`roof=16`), so the wall runs on over it.
  `[meta] walled_lintels = true` (set on every map where it walls anything up) walls up every opening
  cut through a wall: the lintel over a ceilinged tile's way out onto open sky rises to the lower of
  the walls ending the row of such openings it stands in (`world/lintels.py`, `wall_over`: a range of
  cell fronts, a doorway), so no slot of open dark runs up over it and a gate raised into it stays
  hidden (`test_every_map_with_a_slot_over_a_lintel_walls_it_up`). A floor may add
  `lining=<tex>`: the face of every wall round it seen from it (the prison's ossuary lines only its own
  side of the walls it shares with the passages outside).
  `[meta] vault = <h>` (Old Harrowmere) hangs a cavern's roof of rock over the whole map at height `h`
  (`vault_tex=`, `cavern_rock` by default; `world/vault.py`, built by `MeshBuilder._build_vault`): lumpy,
  stalactites hanging from it, over every tile but the walls already reaching it and the tiles under
  their own `ceil`. It is only drawn: no tile gains a ceiling, so collision, sight and open-sky checks are
  as before. Over the map's `sun_shaft` it opens in a crack (at the top of the leaning shaft,
  `vault.SHAFT_LEAN`; give the shaft the `height=` to reach it), daylight glowing on the rock round it;
  `test_old_harrowmeres_vault_hangs_clear_of_everything_below_it`. The shaft's `rift=<length>,<width>`
  (metres) and `rift_yaw=` (degrees from +z) widen the crack into a long rift. `[meta] vault_spikes =
  <min>,<max>` sets how far its stalactites reach below the lumps (`vault.SPIKE_DROP`, 3-7 m, by
  default; the Abandoned Prison's hang 5-11 m, `test_the_prisons_stalactites_hang_long_but_clear_its_floors`). Only the crack is drawn
  (`sunken_models.vault_rift`): no beam of light falls from it.
  Ward decks (`ward set=a|b|c deck=<h>`, a platform kind; Old Harrowmere's roads of light: gold, pale
  and teal) stand over a chasm one set at a time: striking any `ward_crystal` (a blocking prop, struck
  like a breakable, `World.strike_wards`) turns them to the next set (`terrain.next_ward`), saved as the
  `ward:<map>` flag (pale) or `ward:<map>:c` (teal). The teal set is fed from the energy core: until a
  `ward_crystal shield` (the core's shield ward) has rung (`ward_fed:<map>`) the crystals only turn gold
  and pale; that first strike wakes the teal road at once, and from then on every crystal turns gold,
  pale, teal. A core with `seal=c` keeps its shield up unless the teal road stands
  (`World.core_shielded`). A deck fades in and out over `terrain.WARD_FADE` and, like a drawbridge,
  bears weight only when fully in, so turning the road you stand on drops you. Keep a crystal on every
  island and on both shores, so any set standing leaves one within reach;
  `test_the_roads_of_light_take_three_turns_to_cross_and_never_strand_you` and
  `test_the_third_road_runs_out_to_the_cores_shield_ward_and_teal_home` search the (tile, standing set,
  fed) states: three turns to the court (never needing the teal road), one to the Mortar Sisters' quay,
  two to the shield ward, three home to the core with its shield down.
  A `waterfall width= [top=] [foot=]` (a landmark) pours from a broken lip down to `foot` over its
  floor: without `top=` it spills from just under the vault (`WorldView._fall_top`); `foot` below 0 plunges
  on without a pool (over the chasm), otherwise it lands in a churned pool with spray and mist. Its
  sheet runs along local X: `yaw=90` turns it to run along z.
  A wall tile may set `dress=rampart` (Harrowmere's great walls): carved bays along its open faces
  (`world/ramparts.py`), in the wall's own stone on a `soot_ashlar` wall and in rough stone on any other.
  `dress=curtain` is Luciana's Castle's, laid out the same way (`ramparts.BAYS`): a battered plinth, stepped
  buttresses and cross-shaped arrow slits (`loom_dressing.curtain_bay`); its walls pair it with `crenels`.
  A wall tile may set `dress=cracks` (Old Harrowmere's cavern walls and the old city's tall brick,
  Vesperholm's walls of Lyra's Chapel and the choir's back wall): great
  branching cracks down its tall open faces (`world/wall_cracks.py`). A wall tile may set
  `dress=crenels` (the Cemetery of Ashes' walls and Luciana's Castle's): a crenellated parapet on corbels along the top of each
  face it turns to open, sky-lit ground or to a lower wall (`world/crenels.py`), and on over a doorway
  through it that `walled_lintels` walls up to its top (`crenels.bridges`). Join dressings with commas
  (`dress=rampart,cracks`) to give a wall both.
  A floor tile with a ceiling may set `dress=roots` (the Verdant Hollow's House, Burrow, Grotto, Mossmouth
  and Luciana's Castle): roots and twigs grown through that ceiling (`world/ceiling_roots.py`),
  over furnished tiles too. The `roots` entity still hangs a swaying tangle on one tile.
  A wall tile may set `thin=<m>` (the town's houses use 0.5): it stands as a slab that thick, joined to
  its solid neighbours (and toward a doorway, a roofed tile with thin wall beyond it, so a corner beside
  a door keeps its face closed) and hugging the side open to the sky, so outlines, roofs and outdoor collision
  stay put while the room inside runs on up to the slab (`world/thin_walls.py`). `TileMap.tile_at` gives
  a margin's point to the tile lending it (its floor, ceiling and darkness), collision and sight lines
  test the slab itself, the mesh draws its faces and the margins' floors and ceilings, a doorway's
  lintel rises to the thin walls beside it, and wall props, facing props, chests and wall lights move
  back onto the slab (`TileMap.backed`, `wall_inset`). `tests/test_thin_walls.py` covers it.
  `LANDMARKS` (`spire`, `keep`, `bastion`, `smokestack`, `gatehouse`, `lavafall`, `battlement`,
  `waterfall`, ...) are
  drawn out to the fog. They stand on tiles no one reaches (wall tops, the moat)
  or above a passage's roof (`bastion base=`, `gatehouse`), and no two Cinderhold towers share a shape
  (`test_cinderhold_skyline_has_no_two_towers_alike_and_stands_out_of_reach`). Behind the front a
  `chimney_cluster` (three flues smoking on one plinth) rises over the wall. The great wall's face over
  the moat is dressed down its own tiles (`on=K yaw=90`, out of its face toward the moat; these may
  repeat): `wall_buttress` (battered down into the lava, a fire basket on its head), `slag_runnel` (a
  drain spilling molten slag down the stone) and `gibbet_cages` (hung over the moat from its top). Each
  takes its wall's top and the ground its face falls to from the map. Its cracks are `dress=cracks` on
  `K`, on the moat's cliffs (`Ŧ`) and on the fen's curtain wall (`dress=rampart,cracks`), with
  `[meta] crack_run = 2` (its great windows leave bays two tiles wide) and `crack_seep = 0.5` (the fires
  behind glow through half of them). The burnt ridge on its northern horizon is the volcano the
  `ember` sky sees from the Cinderhold's place in the atlas (`Sky.ridge`, `world/atlas.py`), so no fog
  hides it. The Sallow Fen's flanks and south are broken crags of `cliff_rock` (`Ą` 3.6 m, `ą` 4.6 m and
  `Ć` 5.6 m, lowest beside the mire, never the high one next to where you walk), so the ember sky's burnt
  hills and the Hollow Peak's storm show over them while the fen stays shut in. Four `runoff_sluice`s
  low in its curtain wall (`on=ē yaw=90`, a piece built down the wall's face from its own tile like the
  great wall's, `world.WALL_FACE_PROPS`, which the rampart bays and cracks keep clear of) pour the
  fortress's violet runoff into the mire; `marsh_lights` drift over its sink-holes, a `rotten_palisade`
  stands in them round the moot, and the marsh-folk's `fallen_watchtower` lies east of the watch-post;
  `test_the_sallow_fen_is_ringed_by_low_crags_and_fouled_by_the_fortress`.
- Harrowmere's skyline and harbour life: the harbour `lighthouse` on its rock out in the deep bay
  (`height=`) and two `wreck`s rotting in it, the `windmill` on the cliffs east of the town wall (on a
  wall tile, standing on its top), `house_chimney` stacks smoking on the houses' walls (`height=`),
  `market_stall`s by the fountain, `net_rack`s on the quay and a `washing_line` strung across the square
  between the watch office and Wren's house (`span=` metres between the walls, `height=`; overhead, so you walk under it);
  `test_harrowmeres_skyline_and_harbour_life_stand_where_they_belong`.
- Harrowmere's ruin: a sooty dusk (`[meta]` and the `dusk` sky darkened), and all the town's stone
  one dressed ashlar blackened by the burning: its wall, houses, cathedral, terrace and stair cheeks
  are `soot_ashlar` in the legend, and every stone model (towers, portal, buttresses, fountain,
  benches, plinths) draws `town_models.STONE_TEX`, the same blocks at full brightness tinted with
  `TOWN_STONE` so it comes out as dark as the walls (`test_harrowmere_is_built_of_one_sooty_stone`).
  One oxblood tile on every roof, turret and tower; the fountain foul and still, its crest tarnished
  black, the benches cracked or lichened; the market rotted (`market_stall`: spoiled goods, torn
  awning, a basket tipped over), the washing half blown away, the hay wagon down a wheel; the realm's
  banners sooted, `banner_pole style=whole|torn|bare` (torn half off its crossbar, or gone but for a
  knotted scrap) and the cathedral's wall banners `banner torn`
  (`test_harrowmeres_market_has_rotted_and_its_banners_are_torn_or_gone`); and the spoils of the ruin
  left lying in the streets: `town_debris style=tiles|beams|masonry|glass|weapons|household` (broken
  roof tiles, charred timbers in their ash, fallen ashlar, a window fallen out in a spray of glass, the
  rusted arms of the last stand, a house's smashed chattels; baked, low on the floor and inside its
  tile, so it blocks nothing), `bones` by the wall, and windows boarded up (`shutters broken`: dark
  behind nailed planks, a shutter hanging off its last hinge);
  `test_harrowmeres_ruin_lies_low_in_its_tile_and_its_broken_windows_are_dark`. Its darker corners
  (`world.TOWN_DARK`, all blocking): the `founder_altar` before the founder's statue (candles burning
  on it, a light, facing +X like a statue), the `ground_torch`es planted round the gaol yard (a light),
  its whipping `chain_post` (baked) and the `burning_tree` by the east gate (a light and a landmark;
  `test_harrowmere_trees_cut_off_no_part_of_the_town` counts it as a tree);
  `test_harrowmeres_darker_corners_burn_and_stand_where_they_belong`.
- Props that fill their tile are listed in `world/world.py` (`BLOCKING_PROPS`, `BREAKABLE_PROPS`;
  the prison adds `pillar` (`pillar model=colossal`, the Keystone's court: a column of drums rising
  from the floor into a cavern's `vault`, `Vault.column_height`, its head sunk in the rock), `sarcophagus`, `headsman_block` and `old_idol`, Old Harrowmere `lyra_statue`, the jungle `bonfire` and
  `giant_mushroom`, the Green Trail's `milestone` and `withered_bloom` (a snare bloom long dead, grey and drooping, decor that never wakes), the town `pew`, `bed`, `cupboard`, `fence`, `lamp_post`, `banner_pole`, `fountain`, `bench`,
  `hand_cart`, `hay_wagon`, `cargo`, `town_statue`, `flying_buttress`, `tree`, `forge_bellows`, `grindstone`, `armor_stand`, `katana_stand`, `bookcase` and `drawers`, the Cinderhold `forge_statue` and `ore_cart`, the cemetery `gravestone`, `cemetery_gate`, `mourning_statue`, `grave_railing` and `grave_lantern` (an iron lantern on a post, a light, `yaw=` its crook out over the way; its post and cage are baked and only its candle's flame is drawn each frame, `world_view.LIVE_PARTS`), Vesperholm's `moon_lamp` (a light), `veiled_statue`, `silver_tree` and `moon_crystal` (`size=`; a light, and it blocks), and `hanging_crystal` (hung from its tile's ceiling) and `crystal_arch` (`height=`, a cave mouth's face built up over its tile's -X edge); `test_harrowmere_trees_cut_off_no_part_of_the_town`
  keeps the trees out of the only way anywhere). Decor that blocks nothing:
  `boat` rides on water, `ash_mound` and `bones` lie on the floor, `shelf`, `hearth` and `window` hang on a wall (the last two are lights), `roots` and `meat_hooks` hang from the ceiling (`wall_roots` break in through a wall under the ceiling and creep down its face, or `rise=` metres up it under a vault too high to see them; `ground_roots` heave up out of the floor at a wall's foot and snake out over it), as does a `cage` on its chain (`bottom=` how high its floor hangs, 1 m by default; `shift=dx,dz` hangs it off its tile's middle, as over a blocking prop; `state=empty` hangs it empty and `state=broken` broken open, its door hanging out, `models.CAGE_STATES`; with no `state` its dead lie in it) unless its tile is open to the sky: there it hangs from a short iron beam out of the nearest wall behind it within `gibbets.REACH` tiles, its hook `gibbets.HOOK` m up (from a post over a parapet lower than that, else set in the wall's face), not on a chain from a vault far above (`test_every_cage_under_open_sky_has_a_wall_near_for_its_beam` keeps a wall near every such cage), `prisoner_remains` slump in their chains against a wall, the Lost Watch's `watchman_remains` lie against one (slumped, face down or sat, by their tile), as do the Butcher's `gaoler_remains` (face down out in the open; `pose=` sets any of `prison_models.REMAINS_POSES`), a bare `skeleton` sprawls on its back (`pose=` too), and his `carcass`es (a side of ribs or hacked joints) lie on the floor, `grate` sits in the
  floor, `mushrooms` dot it (each of the jungle's mushrooms, `mushrooms`, `fungus`, `shelf_fungus` and `giant_mushroom`, takes one of several looks, `models._variant` of its tile's seed, so no two clumps near each other match; `style=faded` on `mushrooms` or `fungus` takes the colour out of them, as in the Sporefold, where a `fungus` sets a dimmer `color=` for its light to match; the sewers grow their own: pale `inkcaps`, and `sump_caps` on rotten timber, a
  dim yellow-green light), and `cobweb`, `skull_niche`, `winch`, `lever` and `shelf_fungus` mount on
  the nearest wall (`WALL_PROPS`), as does Vesperholm's `moon_window`, a traceried pair of lancets of
  moon-glass and a light (`rise=` hangs it up its wall, `size=` scales it about the wall's face), and
  `moon_oriel` (`rise=`), a corbelled bay window hung over the gorge from the lower town's backs. Its
  skyline is `moon_spire`s (`height=`), landmarks on wall tiles no one walks. The gorge's rims carry
  more, on their wall tiles with `yaw=` turned to the drop: `moon_townhouse` (`span=` tiles along the
  wall top, centred, `storeys=`, and `drop=` metres its undercrofts hang down the face; its back keeps
  to the wall's tile), `moon_tower` (`style=clock|belfry|lantern`, `height=`) and `gorge_buttress`
  (`drop=`). Past the gorge's ends and either side of the drop behind the cathedral, `distant_city`
  (`height=`, `width=`) builds the rest of the city beyond its edge tile along its `yaw`
  (`test_the_gorges_walls_carry_houses_towers_buttresses_and_the_city_beyond_out_of_reach`). Its roofs are `moon_roof`s (the same
  `span=`, `ridge=`, `top=`, `pitch=` and `eave=` as `roof`, on the block's NW corner tile; `grand` makes
  the cathedral's, with a flèche on its ridge). `moon_portal` (`yaw=`, `height=` the wall's top, `rose=`
  the height of the great rose in the roof's gable) is the cathedral's great gate, in the middle tile
  of a doorway three tiles wide; it faces out as a `door_arch` does and blocks nothing. Harrowmere's
  cathedral has its own, `cathedral_portal` (`height=` the wall's top, `rose=` the great rose's height
  in the stone gable it raises over the wall, `gable=` and `span=` that gable's height and foot), set
  the same way. Its stairs are `grand_stair` and `stair_flight` (`run=` tiles, `rise=` metres each tile
  drops, `steps=` steps to a tile, `width=` tiles across, `offset=` metres across to centre it, `yaw=`
  the way it goes down): on the top tile, fine steps drawn over stair tiles that each sit `rise` below
  the last, a tile's floor its lowest step, so the top step meets the floor above. `grand_stair` adds
  raking balustrades on cheek walls either side (wall tiles whose `top=` is that tile's top step),
  newels with lanterns at its head (it is a light) and urns at its foot. Vesperholm's `moon_stair` takes
  the same `run=`, `rise=`, `steps=` and `width=` on the same footprint, in moonstone and silver (see
  `rendering.md`). `nave_runner` (`length=`
  tiles toward -X, `ends=head,foot` for its fringes) is laid in stretches, one to a bake chunk.
  `lever model=wood` is the jungle's wooden lever.
  Every `banner`, in every map, is the realm's crimson, the city's red (`parts.REALM_CRIMSON`) and carries its crest (`parts.realm_crest`: a lone watchtower dark
  against a sun half sunk below the sea, in a heater shield); the town flies it on `banner_pole`s and
  carves it in `crest_plaque`s, and `through=` draws one crest that shows on both faces of a cloth or
  a block.
  `banner burnt` is the Cinderhold's: sooty cloth, a charred and smouldering hem, burn holes.
  `banner torn` is Harrowmere's: cloth dark with soot and damp, a top corner torn from the pole, a rent
  up from a hem rotted into rags.
  A wall prop must hang on stone that rises past it (at least 2.5 m over its floor, or the ceiling):
  `test_wall_props_hang_on_a_wall_tall_enough_to_hold_them`.
  Light comes from `mesh_builder.LIGHT_KINDS` (torches, braziers, fungus, bonfires, the glowing
  toadstools, and every shrine, `save_statue`: a stone post with a flame burning in an iron dish). A `brazier unlit` or `bonfire unlit` stays cold until Pyre or a Flame Bolt kindles it
  (`World.kindle`); it then burns for good under a `lit:<map>:<tx>,<tz>` flag, and its light is added
  to the baked mesh and the baked props in place (`WorldView.add_light`), so the game never stops to bake them again.
  Every house's `door_arch` (all but a `rose` one, or one marked `open`) hangs a `house_door`
  (`world.hinged`): shut whenever the map loads, never saved; interact swings it open or shut (`World.swing_door`,
  which won't shut it on anyone in the doorway), and shut it fills its tile.
  `chest model=iron` is the Cinderhold's iron chest (`models.chest` style), and `mimic model=iron` hides as
  one (`Enemy.look`); the wooden chests also come `model=worn` (weathered, roped shut), `banded` (dark wood
  strapped in iron), `coffer` (a small brass-cornered strongbox) and `anatomist` (Herran's Castle's:
  near-black oak on brass claws, a pitched reliquary lid, his open hand on a wine-leather panel and a
  keyhole lit gold while it is shut), and Luciana's Castle has two of its own: `queen` (wine-red lacquer and
  gilt to match her doors, her crown on its barrel lid and a gilt spider over the lock) in her rooms and
  treasury, `silkbound` (grey planks spun over with silk) elsewhere; every style a key of `models.CHEST_SHELLS`. Opened, every chest is hollow (`models._chest_body`): a bottom and plank walls lined in darker wood, a batten round the inside of its rim and a crumpled cloth on its floor, its bands and ropes running only round the outside (`models._belt`), and battens or straps under its lid (`models._lid_inside`); shut, its body stays one block (`test_an_open_chest_is_hollow_with_a_bottom`). An exit's `shift=dx,dz` moves it off its tile's middle, both its model and where you take it from (the grate behind the founder's chapel, set between the two rows of its lane). An exit's `model=` draws its way through (`road_gate` for both ends of the north road (each stands out in the open before its wall, never sunk between rock: a pointed arch of soot-black stone, as tall as the Vesper Gate, wrought in iron and fire for the Cinderhold, its joints glowing, an anvil-and-flame crest over the keystone, fire baskets on its piers and cornice, iron leaves swung back and a red haze down the road beyond), `well`, `gaol_grate` (Harrowmere's barred pit, flush with its plaza; like the `well` it fills its tile, so you take it with interact, and it casts no light, so a `light` stands beside it), `cave_mouth`, `keep_door`, `cemetery_gate`, `sewer_grate`, `sewer_ladder`, `vesper_gate` (Vesperholm's, both ends: shut, its
  three sockets dark; open, they shine and moonlight pours through), `chapel_door` (the Vigil Chapel's, both ends: oak leaves strapped in silver under a moonstone arch, a moon rosette over it), else a `rope`, hung from a beam just under its tile's ceiling, so it climbs a tall shaft, with the daylit mouth of the well above it there); each is a landmark of some detail (`test_every_way_between_maps_is_built_in_detail`), and one set against a wall shows black passage through it (`parts.PASSAGE_DARK`), never the wall, so the way on stays unseen; a cold `light` hangs over the cemetery's gate on both sides, and a warm one before the north road's Cinderhold end, so their stone shows. An `exit` with `boss=<dead_flag>` is a way on to a boss on another map: the compass
  points at it while that boss lives (`World.boss_target`), except a lair's `rear` door, reached only
  from inside it. `exit requires=<flag> shut="..."` stays shut
  (saying `shut=`) until that flag is set (`World.shut_line`, which `World.exit_open` asks); an exit
  to a map the current edition shuts stays shut whatever its `requires=`, saying the edition's line for
  that map (`world/edition.py`; v2 shuts the cave, the north road and Lyra's portal), and `exit hidden
  requires=<flag>` is not there at all until its flag is set (`World.exit_revealed`), edition or not.
  The compass's Remnant mark routes over exits by the same rules (`world/routes.py`), so a new exit is a
  new way back to the player's ashes. `exit oneway` never leads back: going
  through records the journey on the far side at once, so you wake by its shrines, and sets `left:<map>`
  (`Game._take_exit`). `hint text="Line one.|Line two."` is a tutorial hint, not a prop (`world/hints.py`):
  put its marker on every tile of the way past it, keep it to two lines that fit the screen
  (`test_every_cemetery_hint_fits_the_screen`).
  `region name="Sallow Fen"` names a part of a map, not a prop (`world/regions.py`): lay a band of markers
  on either side of each border, each band naming its own side (`on=` keeps the floor under it). Crossing
  onto a band of another region raises its name as the area card does between maps, and the area card on
  arrival names the region of the nearest marker, so the bands must sit where the nearest one is always on
  your side. A map without markers is one region, its `[meta] name`.
  Breakables (`barrel`, `crate`, `urn`, `cocoon`) spill loot from `world/loot.py` (`loot.roll`); a barrel or
  crate takes one of several looks from its tile (`models.variant`: a cask, a water butt or a cask on its
  side; a plank crate, a slatted one or a long strapped one), so the same marker never repeats one model.
  Smashed, one is broken at once (`open_t` 1: its loot, its tile and the save), while its pieces fly out
  over `BREAK_TIME` (`Prop.break_t` 0 to 1; 1 for one loaded broken) to lie as its wreck
  (`models._flung`, `_break_dust`); a `secret_wall`
  takes the texture of the real walls beside it (`world_view.secret_wall_tex`), a shade duller, with a faint
  shimmer climbing it now and then and pale motes on its faces within `SHIMMER_NEAR`; struck, ember
  cracks sear it to ash and it crumbles top-down into falling ash and embers over about 1.4 s
  (`models.secret_wall`), letting you through at once (`model=vines top=6` matches the jungle's vine walls; `model=web` is a sheet of
  silk that blades can't cut and only fire burns: Pyre, a fiery art, or a Flame Bolt that strikes it;
  it burns away over about two seconds, `models.burning_web`, but lets you through at once).
  Luciana's Castle hangs `great_painting`s (`style=queen|king|marshal|castle|roses`, `rise=` the height of
  the canvas's foot) in its Great Hall: each is 4 m wide between its two candles and 4.4 m high to its crown,
  so it needs three tiles of solid wall behind it. The candles are a light (`color=`, `radius=`).
  Its Royal Gallery hangs the smaller `gallery_painting`s (`style=span|stag|vanitas|sun`, 2.9 m wide, three tiles of
  wall too) across from the monarchs, but for Harrowmere's `sun`, which ends their own wall. The queen's bedchamber has a `noble_bed` (`yaw=` faces away from its
  headboard's wall; its foot reaches half a metre over the next tile, where a `bed_bench` stands), a
  `royal_carpet` (5.6 by 4.2 m round its tile, long along its `yaw=`; you walk on it), a `dressing_table`, a
  `noble_wardrobe` and clusters of `little_portraits` (`style=family|kin|keepsakes`; no picture hangs twice). Its sewing hall has a
  `gown_stand`, `dress_form`s (`style=court|pattern|shroud`), a `great_loom`, a `spinning_wheel`, a `cutting_table`
  and `cloth_shelves` (a wall prop); its chapel a `lyra_shrine`, a little altar with nothing to take from it, unlike
  an `altar`. The laboratory has `specimen_tube`s (`style=curled|splayed|bride|broken`, piped up to whatever ceiling
  is over them; each is a light, so a `broken` one sets a dark `color=`) and a `pinned_spider` (a wall prop). Its
  `moss_shelf` (`item=`, Blue Moss unless it says otherwise) is a wall prop and a light: interact takes one, as
  often as you carry none (`World.pick_shelf`), so running out of magic never leaves you stuck at a puzzle of fire. Its webs are `cobweb model=loom` (`style=` picks a look, else the tile does).
  The hall's long table is a row of `banquet_table`s running east to west: each tile draws its own 2 m of one
  board, its dish chosen by its place in the row (`world_view._banquet_place`), its candles' flames live.
  A `chandelier` (`loom_dressing.chandelier`; a light) hangs on its chain from its tile's ceiling, its lowest
  point about 3.3 m up, and blocks nothing. Give it 6 m or more of room, and `shift=dx,dz` (metres) to hang it over a
  blocking prop, as over the hall's table: its light moves with it.
  It builds three puzzles on fire and silk (`world/castle_puzzles.py`, worked out from the
  props and the save's flags alone; any fire serves, `World._touch_with_fire`, though never through a wall or a shut door). A `seal=<id>` shared by
  `brazier unlit`s (`model=noble` there, gilt, `loom_dressing.noble_brazier`; `model=castle` is Herran's iron hand) and `secret_wall model=web`s makes that silk too thick to burn until every one of the
  seal's braziers is lit. A `silk_strand to=<tx>,<tz>` runs over the rafters to what hangs on that tile: a
  `counterweight lever=<id>`, whose fall unbolts the `door lever=<id>` (`World.bolted`: here the boss's own), or a `brood_sack`, which spills
  Loom Brood. `royal_portrait line=<id> reign=<n>` each has a candle: lit in that order they open the
  `secret_wall line=<id>` (nothing else does), and one out of turn snuffs them all. Any prop with `read="One
  line.|Another."` (and a `title=`) can be read with interact.
  A `gate lever=<id>` (iron bars) fills
  its tile from the floor to its `ceil` (`models.gate`), so no gap shows over its bars, and rises its
  whole height into the masonry over that ceiling as its lever opens it, so give it a `ceil` and a wall
  over its way out onto the sky at least the ceiling plus that height (`walled_lintels`; the Walk Gate's
  piers, `Ĝ`, stand 13 m); one left under the open sky stands in an iron frame and sinks into its sill
  instead (`models.sky_gate`), never hanging in the air (`test_no_raised_gate_shows_over_its_wall`).
  An `npc` may set `reach=` (metres): how far away it can be spoken to, through a cell's bars. After placing props in `abandoned_prison.map`, run `tests/test_world.py`: its reachability test fails if
  anything cuts off a chest, door, lever, exit, altar or the iron maiden, or if a locked lift is
  needed to get anywhere (shortcuts must stay optional). `verdant_hollow.map` has its
  own solvability test (decor counted as solid), which opens the castle step by step: every chest and the
  boss must be reachable in order, the castle's barred postern must join two places already
  reachable, and every tile you can reach must have a way back.
  `cinderhold.map` has one too (`test_cinderhold_is_solvable`, lava counted as impassable), and so does
  `cinder_keep.map` (`test_cinder_keep_is_solvable`; `test_cinder_keep_roof_is_walled_in` keeps every wall
  round the rooftop at least 6 m above it), `vesperholm.map` (`test_vesperholm_is_solvable`: every
  chest and the lever over the Glass Bridge, the Duchess only through her door, Lyra's altar only
  through both of her choir's doors, the great bridge a
  shortcut between two places you can already reach), and `ashen_cemetery.map` (`test_ashen_cemetery_is_solvable_in_order`:
  the sword before any foe, the scroll before the silk, the gate only behind the Sexton, and no way
  back from town). Their tiles are lowercase letters, digits and punctuation and
  their entity markers uppercase or Latin-1, so the two never collide; keep it that way.
- The Verdant Hollow's old road, from the Old Span to the castle's door, is floored in `noble_paving`. A
  `noble_fence` (`verdant_models.noble_fence`: kerb, pier and iron railing at its tile's local +X edge, a
  dead hedge with a little green in it over the rest; its ruin by seed, or `style=pier` a gate pier with an urn) blocks its tile,
  so face it to the road with `yaw=` and leave gaps in the row for ways into the woods.
  `paving_growth` (cracks, roots, a tipped slab, leaf mould) lies on the paving and blocks nothing
  (`tests/test_verdant_road.py`).
- Doors (`door`): every style below opens, shuts and blocks alike; only its look and who may open it
  differ.
  - Plain (no `key`, `boss`, `seal` or `model`; the sewers'): a leaf of oak boards hung
    on one jamb in a dark timber frame, two posts and a lintel beam (`models.plank_door`). It swings
    open away from whoever opened it, never into them: `World.open_door` keeps the side and saves it in
    a flag beside the door's (`doors.opened_flag`), and `doors.swings_toward` turns it into a swing; a
    one-way door found open with none swings away from its barred side, any other east or south. Over
    its beam a block of the passage's own wall (`world_view._flank_tex`) closes the opening up to the
    ceiling, or under the sky to the walls either side. A locked one (`key=`, no `model`) keeps its banded leaf, which still rises as it opens, but gets the same block of wall
    over its lintel, up to the ceiling or the walls either side, and its leaf rises up into it
    (`models.door` with a `wall_tex`).
  - `from=n|s|e|w` is barred on that side: it only opens from there.
  - `model=iron` is the Cinderhold's riveted iron door, set in a stone frame that rises to the passage's
    ceiling (`world_view.DOOR_FRAME_SKY` under the open sky).
  - `model=stone` is Old Harrowmere's (`sunken_models.stone_door`): a carved sandstone slab with a small
    teal glyph on each face, set in a frame of `sunken_brick` with a lintel and keystone, that sinks into
    the floor as it opens.
  - `model=grille` is the cemetery's (`cemetery_models.grille_door`): a wrought-iron leaf of spiked
    uprights in a grave-stone frame that swings on its hinges instead of rising; a one-way door's
    drop-bar (`world_view.DOOR_BARS`) lies across it on the barred side and swings up first, then the
    leaf swings away from it. Under the open sky its masonry rises only to the walls either side, coped.
  - `model=withy` is the Verdant Hollow's (`verdant_models.withy_gate`; none stands there now): a hurdle of sharpened sapling
    stakes woven with green withies and lashed with vine, hung on rope loops between two bark-clad log
    posts under a lintel log, moss and hanging vines over it and teal shelf fungus glowing up one post.
    It opens as a grille does (its bar a stripped branch in two forked crooks), and the passage's own
    wall (`world_view._flank_tex`) fills its jambs and the opening over its lintel.
  - `model=cell` is the Abandoned Prison's (`models.cell_door`), and every door there but its two boss
    doors is one, locked (the Cell Key's) or not: a plain leaf of riveted strap iron, a food hatch and a
    box lock, hung on hinges of the same black iron. Like a plain door it swings open away from whoever
    opened it (`doors.swings_away`). It stands in plain wall: its jambs, lintel, sill and the masonry over
    it up to the ceiling are the walls' own brick (`world_view._flank_tex`) in their own tint
    (`test_the_prison_has_no_wooden_doors_only_its_iron_cell_doors_and_two_boss_doors`).
  - `model=loom` is Luciana's Castle's (`loom_dressing.loom_door`): two leaves of walnut and wine-red lacquer,
    gilt-panelled, 3.7 m tall, so its tile wants a ceiling at least 5 m over its floor. They part away from
    whoever opened them (`doors.swings_away`), a one-way door's bar lifting first. On each side where the
    floor before it and before the wall either side is open and 5 m high, it gets a carved portal with her
    crown in its gable (`world_view._portal_sides`).
  - `model=chamber style=<room>` is that castle's inner door (`loom_doors.chamber_door`): one leaf of upright
    boards under a low arch of her dressed stone, built and carved for its room (`loom_doors.CHAMBERS`:
    `chapel`, `sewing`, `kitchen`, `laboratory`, `thread`, `bedchamber`, `servants`, `dormitory`,
    `housekeeper`). It wants a gap one tile wide and a ceiling more than `loom_doors.HEAD` (2.62 m) over its
    floor, so the servants' passage, 2.4 m high, has none. It swings away from whoever opens it and has no
    lock (`test_every_room_of_the_castle_has_a_wooden_door_of_its_own`).
  - `boss=<dead_flag>` is a boss's great door (`models.boss_door`, dressed for its boss by `BOSS_DOORS` /
    `DOOR_ARCHES` / `DOOR_LEAVES`, keyed by the `dead_flag`; a new boss door needs an entry in each;
    under a vault higher than its lintel, `models.boss_door_infill` walls the opening up to the ceiling,
    though a tall vault is better lowered in the map, as the mesh then builds that wall lit like the
    rest): the arena behind it seals once you are inside with its boss awake, opens when the boss dies,
    and after you die in there becomes a fog gate (`models.fog_gate`) the boss walks through freely and
    you cross with interact: you walk through it slowly (`World.fog_walk`, `FOG_WALK_SPEED`), never
    jump. Each arena must stay closed behind its one door (`tests/test_arena.py`).
  - `boss=<dead_flag> great=n|s|e|w` makes it the boss's great gate (`models.GREAT_GATES`, only the
    Keystone's has one: `sunken_models.great_keystone_gate`), its facade turned to the side named, the
    way you come to it (`world/great_gate.py`): twice a boss door's height (`models.GREAT_DOOR_TOP`, and
    the fog as tall), its masonry built up to the walls either side of its tile (`wall_rise`), and, if
    the opening runs on between walls (`porch`, Old Harrowmere's notch in the court's wall), a ceiling
    over that porch and the facade at its mouth: buttresses rising from below, a stone giant before each
    bearing up its capital, a round arch, a tympanum carved round the teal core, a pediment over the
    walls' top. It takes its light from out before its facade. Only its look changes: it fills its one
    tile, blocks, seals, opens and fogs as any boss door (`tests/test_great_gate.py`).
- Shots stop at a blocking prop only below its top (`world.PROP_TOP`, `shots.clears`): a bolt flies
  over tables, caskets and barrels. A low prop not listed there counts as full height.
