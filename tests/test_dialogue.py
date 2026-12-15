import pytest

from ashen_vault import dialogue
from ashen_vault.player.player import Player
from ashen_vault.world import edition


class FakeGame:
    def __init__(self, flags=(), items=()):
        self.flags = set(flags)
        self.player = Player()
        for i in items:
            self.player.inventory.add(i)
        self.finished = False
        self.messages = []
        self.shop_opened = None

    def finish_game(self):
        self.finished = True
        for i in ALL_SIGILS:
            self.player.inventory.remove(i)

    def message(self, text):
        self.messages.append(text)

    def open_shop(self, shop_id):
        self.shop_opened = shop_id


def talk(id_, game):
    speaker, lines, after = dialogue.for_npc(id_, game)
    assert lines and all(isinstance(l, str) and l for l in lines)
    if after:
        after(game)
    return speaker, " ".join(lines)


ALL_SIGILS = ["ember_sigil", "verdant_sigil", "iron_sigil", "argent_sigil", "auric_sigil"]
FIRST_THREE = ALL_SIGILS[:3]
TAKEN = {"sigil_taken", "verdant_sigil_taken", "iron_sigil_taken"}  # the first three, taken up


def test_odrin_intro_asks_for_all_three_sigils_and_gives_supplies():
    g = FakeGame()
    speaker, text = talk("odrin", g)
    assert speaker == "Odrin"
    assert "Ember Sigil" in text and "Verdant Sigil" in text and "Iron Sigil" in text
    assert "Cinderhold" in text and "north road" in text
    assert "quest" in g.flags
    assert g.player.inventory.gold == 60
    assert g.player.inventory.count("red_tonic") == 2
    assert not g.finished


def test_odrin_greets_a_woken_ashen_with_the_prophecy_of_five_sigils():
    """The player is one of the Ashen, woken by the bell: Odrin tells of the prophecy (five sigils to
    raise the stone king) and of the Ashen who failed before; nobody came off a boat."""
    _, text = talk("odrin", FakeGame())
    assert "bell" in text and "prophecy" in text and "five sigils" in text
    assert "Enthroned" in text and "king" in text and "cemetery" in text
    assert "boat" not in text and "traveller" not in text


def test_nobody_in_town_takes_the_ashen_for_a_sailor():
    from ashen_vault import dialogue

    for npc in ("odrin", "garrick", "ilse", "wren", "enthroned", "brannoc", "tamsin", "hollis", "pell",
                "aldous", "tobin", "fenn", "reyna", "wynn"):  # fmt: skip
        _, text = talk(npc, FakeGame())
        assert "off the boat" not in text and "the tide brings" not in text, npc
    assert "fourth" in " ".join(dialogue.ENTHRONED_LINES[3])
    assert "five" in " ".join(dialogue.ENTHRONED_LINES[-1])


def test_odrin_without_sigils_gives_directions():
    g = FakeGame(flags={"quest"})
    _, text = talk("odrin", g)
    assert "grate" in text and "green trail" in text and "north road" in text
    assert not g.finished


def test_odrin_with_only_the_ember_sigil_points_to_the_other_two():
    g = FakeGame(flags={"quest"}, items=["ember_sigil"])
    _, text = talk("odrin", g)
    assert "green trail" in text and "Verdant Sigil" in text
    assert "north road" in text and "Iron Sigil" in text
    assert "gaol's grate" not in text
    assert not g.finished
    assert g.player.inventory.has("ember_sigil")


def test_odrin_with_only_the_verdant_sigil_points_to_the_grate_and_the_road():
    g = FakeGame(flags={"quest"}, items=["verdant_sigil"])
    _, text = talk("odrin", g)
    assert "grate" in text and "Ember Sigil" in text and "Iron Sigil" in text
    assert not g.finished


def test_odrin_with_two_sigils_still_wants_the_third():
    g = FakeGame(flags={"quest"}, items=["ember_sigil", "verdant_sigil"])
    _, text = talk("odrin", g)
    assert not g.finished
    assert "Iron Sigil" in text and "Cinderhold" in text
    assert g.player.inventory.has("ember_sigil") and g.player.inventory.has("verdant_sigil")


def test_odrin_with_all_five_sigils_unseals_the_bell_and_you_keep_them():
    g = FakeGame(flags={"quest", *TAKEN, "vesper_gate_open"}, items=ALL_SIGILS)
    _, text = talk("odrin", g)
    assert not g.finished and dialogue.BELL_UNSEALED in g.flags
    assert all(g.player.inventory.has(i) for i in ALL_SIGILS)
    # The story closes: the moon sets over Vesperholm, and the king rang the bell from his stone.
    assert "Vesperholm" in text and "moon" in text and "rope" in text and "stone" in text
    assert "ring the Silent Bell" in text
    assert "still lost" not in text
    # Once unsealed, he only sends you on to the bell.
    _, again = talk("odrin", g)
    assert "bell" in again and again != text and not g.finished


def test_odrin_with_all_five_sigils_unseals_the_bell_even_before_the_quest():
    g = FakeGame(items=ALL_SIGILS)
    talk("odrin", g)
    assert dialogue.BELL_UNSEALED in g.flags and not g.finished


def test_the_silent_bell_rings_out_the_ending_only_once_unsealed_with_every_sigil_in_hand():
    from ashen_vault.world import relics

    lines, ends = dialogue.bell(set(), ALL_SIGILS)
    assert not ends and "below" in " ".join(lines)
    lines, ends = dialogue.bell(set(), relics.ENDING_RELICS)  # carried, but Odrin has not seen them
    assert not ends
    lines, ends = dialogue.bell({dialogue.BELL_UNSEALED}, list(relics.ENDING_RELICS)[:-1])
    assert not ends and "every sigil" in " ".join(lines)
    lines, ends = dialogue.bell({dialogue.BELL_UNSEALED}, list(relics.ENDING_RELICS))
    assert ends and lines


def test_the_first_three_sigils_do_not_end_the_game_and_odrin_sends_you_for_the_fourth():
    """Three of the four once ended the demo; now Odrin sends you through the Vesper Gate for the fourth."""
    g = FakeGame(flags={"quest", *TAKEN}, items=FIRST_THREE)
    _, text = talk("odrin", g)
    assert not g.finished
    assert "Vesper Gate" in text and "Argent Sigil" in text and "Vesper street" in text
    assert all(g.player.inventory.has(i) for i in FIRST_THREE)


def test_odrin_names_the_fourth_sigil_and_its_open_gate_from_the_start():
    """The Vesper Gate stands open from the start, so Odrin names the fourth sigil at the first meeting
    and points the way to it before a single sigil is taken."""
    _, text = talk("odrin", FakeGame())
    assert "Argent Sigil" in text and "Vesper Gate" in text and "Vesperholm" in text
    assert "Vesper street" in text and "stands open" in text
    g = FakeGame(flags={"quest"}, items=["ember_sigil"])
    _, text = talk("odrin", g)
    assert dialogue.SIGIL_HINT["argent_sigil"] in text
    _, text = talk("odrin", FakeGame(flags={"quest"}))
    assert "Vesper Gate" in text


def test_odrin_reminds_about_the_argent_sigil_once_the_duchess_falls():
    g = FakeGame(flags={"quest", *TAKEN, "vesper_gate_open", "duchess_dead"}, items=FIRST_THREE)
    _, text = talk("odrin", g)
    assert "Duchess has fallen" in text and "Argent Sigil" in text
    g.flags.add("argent_sigil_taken")
    _, text = talk("odrin", g)
    assert "Duchess has fallen" not in text


def test_odrin_reminds_about_fallen_bosses_relics():
    g = FakeGame(flags={"quest", "boss_dead"})
    _, text = talk("odrin", g)
    assert "Executioner" in text and "Ember Sigil" in text
    g = FakeGame(flags={"quest", "spider_dead"})
    _, text = talk("odrin", g)
    assert "Verdant Sigil" in text
    g = FakeGame(flags={"quest", "gargoyles_dead"})
    _, text = talk("odrin", g)
    assert "gargoyles" in text and "Iron Sigil" in text and "roof" in text
    g = FakeGame(flags={"quest", "boss_dead", "sigil_taken"})
    _, text = talk("odrin", g)
    assert "Executioner has fallen" not in text


def test_odrin_reminds_about_a_fallen_keeper_while_you_hold_another_sigil():
    g = FakeGame(flags={"quest", "gargoyles_dead"}, items=["ember_sigil"])
    _, text = talk("odrin", g)
    assert "Iron Sigil lies up on the Cinderhold's roof" in text


def test_hollis_hints_at_the_green_trail_until_the_spider_dies():
    _, text = talk("hollis", FakeGame())
    assert "green trail" in text
    _, text = talk("hollis", FakeGame(flags={"spider_dead"}))
    assert "green trail" not in text
    _, text = talk("hollis", FakeGame(flags={"lever:north_lever"}))
    assert "north gate" in text and "green trail" in text


def test_hollis_warns_of_the_fortress_until_the_gargoyles_fall():
    _, text = talk("hollis", FakeGame())
    assert "north road" in text
    _, text = talk("hollis", FakeGame(flags={"gargoyles_dead"}))
    assert "north road" not in text


def test_pell_greets_once_then_opens_the_shop():
    g = FakeGame()
    speaker, first = talk("pell", g)
    assert speaker == "Pell" and g.shop_opened == "pell"
    assert "met_pell" in g.flags
    _, second = talk("pell", g)
    assert second != first


def test_maeve_gives_moss_once():
    g = FakeGame()
    talk("maeve", g)
    assert g.player.inventory.count("blue_moss") == 2
    talk("maeve", g)
    assert g.player.inventory.count("blue_moss") == 2


def test_unknown_npc_is_a_silent_stranger():
    speaker, _ = talk("nobody", FakeGame())
    assert speaker == "Stranger"


def test_corvane_ignores_the_green_then_sells_blades():
    g = FakeGame()
    speaker, _ = talk("corvane", g)
    assert speaker == "Hooded figure"
    assert g.shop_opened is None and "met_corvane" not in g.flags
    g.player.stats.level = dialogue.CORVANE_LEVEL
    speaker, first = talk("corvane", g)
    assert speaker == "Corvane" and g.shop_opened == "corvane"
    assert "met_corvane" in g.flags
    g.shop_opened = None
    _, second = talk("corvane", g)
    assert second != first and g.shop_opened == "corvane"


def test_katanas_moved_from_pell_to_corvane():
    from ashen_vault.player.items import Items

    assert "katana" not in dialogue.SHOPS["pell"]
    assert all(Items.get(i).category == "katana" for i in dialogue.SHOPS["corvane"])
    for shop in dialogue.SHOPS.values():
        assert all(i in Items.ALL for i in shop)
    assert set(dialogue.SHOPS) == set(dialogue.SHOP_NAMES)


OLD_PELL_STOCK = [
    "red_tonic", "blue_moss", "scroll_mend", "leather_gloves", "oak_cudgel", "buckler", "hatchet",
    "leather_whip", "round_shield", "bastard_sword", "mace", "chain_mitts", "ringmail", "spiked_club",
    "ashblade", "lamellar_vest", "thornlash", "kite_shield", "iron_gauntlets", "bearded_axe", "brigandine",
    "zweihander", "tower_shield", "blackened_plate",
]  # fmt: skip


def test_pells_old_stock_is_split_between_the_smith_the_herbalist_and_pell():
    from ashen_vault.player.items import Items

    town = ("pell", "brannoc", "tamsin")
    for id_ in OLD_PELL_STOCK:
        assert sum(id_ in dialogue.SHOPS[s] for s in town) == 1, id_
    assert all(
        Items.get(i).kind in ("weapon", "shield", "armor", "repair") for i in dialogue.SHOPS["brannoc"]
    )
    assert all(Items.get(i).kind == "consumable" for i in dialogue.SHOPS["tamsin"])
    old = {"red_tonic", "blue_moss", "bitter_root", "clotting_salve", "grave_lily", "ember_draught"}
    assert old | {"hearth_ash"} == set(dialogue.SHOPS["tamsin"])


def test_shopkeepers_open_their_own_shops():
    for id_, speaker in (("brannoc", "Brannoc"), ("tamsin", "Tamsin")):
        g = FakeGame()
        got, _ = talk(id_, g)
        assert got == speaker and g.shop_opened == id_


def test_each_villager_gives_their_gift_once():
    gifts = {
        "brannoc": {"hatchet": 1},
        "garrick": {"buckler": 1},
        "tamsin": {"red_tonic": 2, "blue_moss": 1},
        "ilse": {"scroll_lumen": 1},
    }
    for id_, items in gifts.items():
        g = FakeGame()
        _, first = talk(id_, g)
        assert f"gift:{id_}" in g.flags
        for item, n in items.items():
            assert g.player.inventory.count(item) == n, (id_, item)
        assert g.messages and g.messages[-1].startswith("Received {")
        _, second = talk(id_, g)
        assert second != first
        for item, n in items.items():
            assert g.player.inventory.count(item) == n, (id_, item)


def test_the_innkeeper_talks_of_the_bell_and_the_three_roads():
    g = FakeGame()
    _, first = talk("wren", g)
    assert "bell" in first.lower() and "met_wren" in g.flags
    _, second = talk("wren", g)
    assert second != first


def test_the_enthroned_stirs_a_little_more_with_each_sigil_held():
    texts = []
    for n in range(len(ALL_SIGILS) + 1):
        speaker, text = talk("enthroned", FakeGame(items=ALL_SIGILS[:n]))
        assert speaker == "The Enthroned"
        texts.append(text)
    assert len(set(texts)) == len(dialogue.ENTHRONED_LINES) == 6
    # Three held: his sister and the moon beyond the gate. All four: it was he who rang the bell.
    assert "sister" in texts[3] and "moon" in texts[3] and "gate" in texts[3]
    assert "fifth" in texts[4] and "sun" in texts[4]
    assert "rang the bell" in texts[5] and "ash" in texts[5]


def test_the_watch_talks_of_the_road_its_gate_keeps():
    for id_ in dialogue.WATCH:
        speaker, text = talk(id_, FakeGame())
        assert speaker != "Stranger" and text != "...", id_
    assert "north road" in talk("aldous", FakeGame())[1]
    assert talk("aldous", FakeGame()) != talk("aldous", FakeGame(flags={"gargoyles_dead"}))
    assert "cave" in talk("reyna", FakeGame())[1]
    assert talk("reyna", FakeGame()) != talk("reyna", FakeGame(flags={"spider_dead"}))
    assert "cemetery" in talk("fenn", FakeGame())[1]
    gate = talk("wynn", FakeGame())[1]
    assert "Vesper Gate" in gate and "Vesperholm" in gate and "cold" in gate
    three = FakeGame(flags={"sigil_taken", "verdant_sigil_taken", "iron_sigil_taken"})
    assert gate != talk("wynn", FakeGame(flags={"sigil_taken"}))[1] != talk("wynn", three)[1] != gate
    assert talk("wynn", three) != talk("wynn", FakeGame(flags={"duchess_dead"}))


def test_marrow_speaks_through_his_bars_then_gives_his_tonics_once_let_out():
    g = FakeGame()
    speaker, text = talk("marrow", g)
    assert speaker == "Brother Marrow" and "Warden's Key" in text and "lever" in text
    assert g.player.inventory.count("red_tonic") == 0 and "gift:marrow" not in g.flags
    g.flags.add(dialogue.MARROW_FREED)  # his cell's lever pulled in the warders' quarters
    before = g.player.inventory.count("red_tonic")
    talk("marrow", g)
    assert g.player.inventory.count("red_tonic") == before + 2 and "gift:marrow" in g.flags
    _speaker, later = talk("marrow", g)
    assert g.player.inventory.count("red_tonic") == before + 2 and "executioner" in later


def test_the_oubliettes_prisoners_talk_through_the_bars_and_change_once_freed():
    g = FakeGame()
    speaker, before = talk("aubel", g)
    assert speaker == "Aubel the Ringer" and "lever" in before
    speaker, _ = talk("ysolde", g)
    assert speaker == "Ysolde Vane" and g.shop_opened is None  # nothing to sell through the bars
    g.flags.add(dialogue.OUBLIETTE_OPEN)
    _, after = talk("aubel", g)
    assert after != before and "ward-stone" in after
    talk("ysolde", g)
    assert g.shop_opened == "ysolde" and "met_ysolde" in g.flags
    _, first = talk("coldry", g)
    _, second = talk("coldry", g)
    assert first != second
    g.flags.add(dialogue.KEYSTONE_DEAD)
    for id_ in ("aubel", "coldry"):
        _, done = talk(id_, g)
        assert "broken" in done or "still" in done


def test_ysolde_sells_the_only_copies_of_her_spells():
    from ashen_vault.player.items import Items

    stock = dialogue.SHOPS["ysolde"]
    spells = {Items.get(i).spell for i in stock if Items.get(i).kind == "scroll"}
    assert spells == {"rift_lance", "bellward"}
    for shop, items in dialogue.SHOPS.items():
        if shop != "ysolde":
            assert not {"scroll_rift_lance", "scroll_bellward"} & set(items)


# --- the Oubliette and the Under-Cells: the mortar-light, the roads, and the story gifts -------------

FREED = dialogue.OUBLIETTE_OPEN
QUENCHED = dialogue.CORE_QUENCHED
DEAD = dialogue.KEYSTONE_DEAD
BELOW = dialogue.UNDERCELLS


def test_aubel_tells_of_the_mortar_light_the_roads_and_brannick():
    _, bars = talk("aubel", FakeGame())
    _, bars_below = talk("aubel", FakeGame(flags={BELOW}))
    assert bars != bars_below and "Under-Cells" in bars_below
    _, freed = talk("aubel", FakeGame(flags={FREED}))
    assert "mortar-light" in freed and "ward-stone" in freed and "Coldry" in freed
    _, below = talk("aubel", FakeGame(flags={FREED, BELOW}))
    assert "Brannick" in below and "Brannick" not in freed
    _, quenched = talk("aubel", FakeGame(flags={FREED, QUENCHED}))
    assert "teal glow has gone" in quenched and "shield" not in quenched
    _, struck = talk("aubel", FakeGame(flags={FREED, dialogue.WARD_KEY}))
    assert "heard you at the ward-stones" in struck
    _, struck_c = talk("aubel", FakeGame(flags={FREED, dialogue.WARD_KEY + ":c"}))
    assert struck_c == struck


def test_aubel_gives_the_keepers_tithe_once_when_the_keystone_falls():
    g = FakeGame(flags={FREED})
    talk("aubel", g)
    assert "gift:aubel" not in g.flags and g.player.inventory.gold == 0
    g.flags.add(DEAD)
    _, text = talk("aubel", g)
    assert "tithe" in text and "gift:aubel" in g.flags
    assert g.player.inventory.gold == 600 and g.player.inventory.count("red_tonic") == 2
    assert g.player.inventory.count("menders_kit") == 1
    assert g.messages[-1] == "Received {600 gold} and {2 Red Tonics} and {Mender's Kit}."
    _, later = talk("aubel", g)
    assert later != text and "still" in later and "mortar-light still burns" in later
    assert g.player.inventory.gold == 600
    g.flags.add(QUENCHED)
    _, both = talk("aubel", g)
    assert "teal light is out" in both


def test_coldry_explains_the_third_teal_road_and_the_core_s_shield():
    g = FakeGame(flags={FREED})
    _, first = talk("coldry", g)
    assert "mortar-light" in first and "ward-stones" in first
    _, second = talk("coldry", g)
    assert "teal road" in second and "Three roads" in second
    assert "shield" in second and "drops only while the teal road stands" in second
    assert "heavy" in second
    g.flags.add(dialogue.WARD_KEY)
    _, struck = talk("coldry", g)
    assert "at my stones" in struck
    g.flags.add(BELOW)
    _, below = talk("coldry", g)
    assert "Vell" in below


def test_coldry_gives_mender_s_kits_once_the_core_is_quenched():
    g = FakeGame(flags={FREED, "met_coldry", QUENCHED})
    _, text = talk("coldry", g)
    assert "You broke the core" in text and "gift:coldry" in g.flags
    assert g.player.inventory.count("menders_kit") == 2
    _, again = talk("coldry", g)
    assert g.player.inventory.count("menders_kit") == 2 and "Mender's kits" not in again
    g.flags.add(DEAD)
    _, done = talk("coldry", g)
    assert "broken" in done and "Vell will grieve" in done


def test_ysolde_gives_moss_for_the_under_cells_news_and_still_opens_her_shop():
    g = FakeGame(flags={BELOW})
    talk("ysolde", g)
    assert g.shop_opened is None and "gift:ysolde" not in g.flags  # nothing through the bars
    g.flags.add(FREED)
    _, text = talk("ysolde", g)
    assert "Under-Cells" in text and "gift:ysolde" in g.flags and g.shop_opened == "ysolde"
    assert g.player.inventory.count("blue_moss") == 3 and g.player.inventory.gold == 250
    g.shop_opened = None
    _, later = talk("ysolde", g)
    assert "Under-Cells" not in later and g.shop_opened == "ysolde"
    assert g.player.inventory.count("blue_moss") == 3


def test_ysolde_s_shelves_fill_once_the_mortar_light_is_out():
    from ashen_vault.player.items import Items

    base = dialogue.shop_stock("ysolde", {FREED})
    assert base == dialogue.SHOPS["ysolde"]
    more = dialogue.shop_stock("ysolde", {FREED, QUENCHED})
    assert set(base) < set(more) and len(more) == len(set(more))
    assert all(Items.get(i).kind != "scroll" for i in more if i not in base)  # her spells stay her two
    assert dialogue.shop_stock("pell", {QUENCHED}) == dialogue.SHOPS["pell"]
    for flag, extras in dialogue.SHOP_EXTRAS.values():
        assert all(i in Items.ALL for i in extras), flag
    _, text = talk("ysolde", FakeGame(flags={FREED, "met_ysolde", QUENCHED}))
    assert "mortar-light out" in text


def test_brannick_confesses_points_to_the_key_ring_and_sells_heavy_blunt_gear():
    from ashen_vault.player.items import Items
    from ashen_vault.world import elements

    g = FakeGame()
    speaker, first = talk("brannick", g)
    assert speaker == "Gaoler Brannick" and g.shop_opened == "brannick" and "met_brannick" in g.flags
    assert "key ring" in first and "warden's office" in first and "bell-keepers" in first
    g.shop_opened = None
    _, second = talk("brannick", g)
    assert second != first and g.shop_opened == "brannick"
    assert talk("brannick", g) != talk("brannick", FakeGame(flags={"met_brannick", QUENCHED}))
    assert "He's down" in talk("brannick", FakeGame(flags={"met_brannick", DEAD}))[1]
    stock = [Items.get(i) for i in dialogue.SHOPS["brannick"]]
    weapons = [i for i in stock if i.kind == "weapon"]
    assert weapons and all(i.category in elements.STRIKE_CATEGORIES for i in weapons)
    assert any(i.weight in ("heavy", "great") for i in weapons)
    assert all(i.kind in ("weapon", "consumable", "repair") for i in stock)


def test_sister_vell_urges_the_quench_and_gives_mortar_shard_after_it():
    g = FakeGame()
    speaker, first = talk("sister_vell", g)
    assert speaker == "Sister Vell" and "mortar-light" in first and "Quench" in first
    assert "met_vell" in g.flags
    _, second = talk("sister_vell", g)
    assert second != first and "core still burns" in second
    _, spared = talk("sister_vell", FakeGame(flags={DEAD}))
    assert "still the mortar-light burns" in spared
    g.flags.add(QUENCHED)
    _, thanks = talk("sister_vell", g)
    assert "It's out" in thanks and "gift:sister_vell" in g.flags
    assert g.player.inventory.has("scroll_mortar_shard")
    _, after = talk("sister_vell", g)
    assert after != thanks and "only stones" in after
    g.flags.add(DEAD)
    _, end = talk("sister_vell", g)
    assert end != after and "sleeps at last" in end


def test_story_gifts_name_real_items_and_new_npcs_have_looks():
    from ashen_vault.player.items import Items
    from ashen_vault.world import villagers

    for id_, (_flag, items, gold) in dialogue.STORY_GIFTS.items():
        assert all(i in Items.ALL for i in items) and gold >= 0, id_
    for id_ in ("brannick", "sister_vell"):
        assert id_ in villagers.LOOKS
        assert villagers.look(id_) != villagers.look("coldry")


def test_the_mortar_light_is_never_called_fire_by_those_who_know_it():
    lines = []
    told = {DEAD, QUENCHED, FREED, BELOW, "met_coldry", "met_ysolde", "met_vell", "met_brannick"}
    for flags in ({FREED}, {BELOW}, told, {FREED, QUENCHED}, {FREED, DEAD}, set()):
        for id_ in ("aubel", "coldry", "ysolde", "brannick", "sister_vell"):
            lines.append(talk(id_, FakeGame(flags=flags))[1])
    text = " ".join(lines).lower()
    assert "mortar-light" in text
    assert "torch" not in text and " fire" not in text and " hand" not in text


def test_every_dialogue_line_fits_two_rows_of_the_box():
    import ast
    import pathlib

    from ashen_vault.ui import hud

    width = hud.DIALOGUE_W - 2 * hud.PANEL_PAD
    for n in ast.walk(ast.parse(pathlib.Path(dialogue.__file__).read_text())):
        if (
            isinstance(n, ast.Constant)
            and isinstance(n.value, str)
            and " " in n.value
            and "\n" not in n.value
        ):
            assert len(hud.wrap(n.value, width)) <= 2, n.value


def test_vell_s_mortar_shard_cracks_stone_like_a_hammer():
    from types import SimpleNamespace

    from ashen_vault.player.spells import Spells
    from ashen_vault.world import elements

    stone, flesh = SimpleNamespace(brittle=True), SimpleNamespace(brittle=False)
    assert elements.shot_mult(stone, "mortar") == elements.BRITTLE_STRIKE_MULT
    assert elements.shot_mult(stone, "flame") == 1.0 and elements.shot_mult(flesh, "mortar") == 1.0
    assert Spells.power("mortar_shard", 5) == Spells.mortar_damage(5, 1.0) > 0


def test_every_townsperson_in_harrowmere_speaks_and_has_a_look_of_their_own():
    """Every villager standing in town has words of their own (no silent strangers) and a look of their own
    (none in the strangers' plain grey)."""
    from ashen_vault import map_path
    from ashen_vault.world import villagers
    from ashen_vault.world.map_loader import MapLoader

    town = MapLoader.load_file(map_path("harrowmere"))
    ids = {s.props["id"] for s in town.entities if s.kind == "npc"}
    assert set(dialogue.TOWNSFOLK) <= ids
    for id_ in ids:
        speaker, _ = talk(id_, FakeGame())
        assert speaker != "Stranger", id_
        assert id_ in villagers.LOOKS or id_ == "enthroned", id_  # the stone king is no villager
    names = [name for name, _ in dialogue.TOWNSFOLK.values()]
    assert len(set(names)) == len(names)


def test_sorrel_the_trapper_tells_what_burns_where_the_key_hangs_and_how_the_river_is_crossed():
    """Sorrel came back out of the Hollow: he warns of the silk in the canopy and what walks it, that
    fire parts it and the green, that the Greenwater is crossed only by the Old Span, that the Briar
    Key hangs in the house on the far bank, and that the old culvert under the river is barred from the
    far side. Once she is dead, he says so."""
    speaker, said = talk("sorrel", FakeGame())
    assert speaker == "Sorrel the Trapper"
    assert all(w in said for w in ("silk", "Fire", "Greenwater", "Old Span", "Briar Key", "house", "culvert"))
    _, after = talk("sorrel", FakeGame(flags={"spider_dead"}))
    assert after != said and "silk" in after


def test_the_townsfolks_talk_turns_as_the_roads_out_are_won():
    _, closed = talk("osric", FakeGame())
    _, opened = talk("osric", FakeGame(flags={"gargoyles_dead"}))
    assert "closed" in closed and "reopened" in opened
    _, before = talk("lisbet", FakeGame())
    _, after = talk("lisbet", FakeGame(flags={"spider_dead"}))
    assert before != after
    _, crying = talk("ottilie", FakeGame())
    _, sleeping = talk("ottilie", FakeGame(flags={"boss_dead", "spider_dead", "gargoyles_dead"}))
    assert "north" in crying and "sleep" in sleeping


# The v2 edition (ADR 0001): the Ember and Argent sigils can be won, so they alone unseal and ring the
# bell. The cave, the north road and the mountain beyond Lyra's portal stay shut.
UNREACHABLE = ("green trail", "north road", "Herran's castle", "Hollow Peak", "Cinderhold")
V2_SIGILS = ["ember_sigil", "argent_sigil"]
V2_TAKEN = {"sigil_taken", "argent_sigil_taken"}


def test_v2_odrin_greets_with_the_prophecy_of_five_but_sends_you_only_where_you_can_go():
    with edition.chosen("v2"):
        g = FakeGame()
        _, text = talk("odrin", g)
    assert "prophecy" in text and "five sigils" in text
    assert "Ember Sigil" in text and "Argent Sigil" in text
    assert "gaol" in text and "Vesper Gate" in text and "Lyra's altar" in text and "sewers" in text
    assert not any(place in text for place in UNREACHABLE)
    assert "quest" in g.flags and g.player.inventory.gold == 60


def test_v2_odrin_before_any_sigil_points_to_the_gaol_the_vesper_gate_and_the_sewers():
    with edition.chosen("v2"):
        _, text = talk("odrin", FakeGame(flags={"quest"}))
    assert "gaol" in text and "Vesper Gate" in text and "sewers" in text
    assert not any(place in text for place in UNREACHABLE)


@pytest.mark.parametrize(
    ("held", "wanted", "not_wanted"),
    [("ember_sigil", "Vesper street", "gaol's grate"), ("argent_sigil", "gaol's grate", "Vesper Gate")],
)
def test_v2_odrin_with_one_sigil_sends_you_for_the_other_and_keeps_the_bell_sealed(held, wanted, not_wanted):
    with edition.chosen("v2"):
        g = FakeGame(flags={"quest"}, items=[held])
        _, text = talk("odrin", g)
    assert wanted in text and not_wanted not in text
    assert dialogue.BELL_UNSEALED not in g.flags
    assert not any(place in text for place in UNREACHABLE)


def test_v2_odrin_shown_both_sigils_unseals_the_bell_and_keeps_the_prophecy_of_five():
    with edition.chosen("v2"):
        g = FakeGame(flags={"quest", *V2_TAKEN}, items=V2_SIGILS)
        _, text = talk("odrin", g)
        assert dialogue.BELL_UNSEALED in g.flags and not g.finished
        assert all(g.player.inventory.has(i) for i in V2_SIGILS)
        assert "five" in text and "ring the Silent Bell" in text
        assert not any(place in text for place in UNREACHABLE)
        _, again = talk("odrin", g)
        assert "bell" in again and "Ember" in again and "Argent" in again and again != text


@pytest.mark.parametrize(
    ("flag", "says"), [("boss_dead", "Executioner has fallen"), ("duchess_dead", "Duchess has fallen")]
)
def test_v2_odrin_after_a_keeper_falls_sends_you_for_its_sigil(flag, says):
    with edition.chosen("v2"):
        _, text = talk("odrin", FakeGame(flags={"quest", flag}))
    assert says in text


def test_v2_the_bell_rings_out_with_the_ember_and_argent_sigils_and_names_the_ones_it_lacks():
    with edition.chosen("v2"):
        lines, ends = dialogue.bell(set(), V2_SIGILS)  # Odrin has not seen them yet
        assert not ends
        unsealed = {dialogue.BELL_UNSEALED}
        lines, ends = dialogue.bell(unsealed, [])
        assert not ends and "Ember Sigil" in " ".join(lines) and "Argent Sigil" in " ".join(lines)
        lines, ends = dialogue.bell(unsealed, ["ember_sigil"])
        assert not ends and "Argent Sigil" in " ".join(lines) and "Ember" not in " ".join(lines)
        lines, ends = dialogue.bell(unsealed, ["argent_sigil"])
        assert not ends and "Ember Sigil" in " ".join(lines) and "Argent" not in " ".join(lines)
        lines, ends = dialogue.bell(unsealed, V2_SIGILS)
        assert ends and lines


def test_every_line_the_v2_bell_can_say_fits_two_rows_of_the_box():
    from ashen_vault.ui import hud

    width = hud.DIALOGUE_W - 2 * hud.PANEL_PAD
    unsealed = {dialogue.BELL_UNSEALED}
    with edition.chosen("v2"):
        for held in ([], ["ember_sigil"], ["argent_sigil"], V2_SIGILS):
            for line in dialogue.bell(unsealed, held)[0]:
                assert len(hud.wrap(line, width)) <= 2, line


def test_v2_ending_covers_vesperholm_and_says_the_game_is_a_work_in_progress():
    ending = " ".join(edition.EDITIONS["v2"].ending)
    assert "Vesperholm" in ending and "Ashen Vault is a work in progress." in ending
    assert "work in progress" not in " ".join(edition.EDITIONS["full"].ending)


def test_v2_wynn_sends_you_after_the_two_sigils_this_release_holds_never_three():
    with edition.chosen("v2"):
        none = talk("wynn", FakeGame())[1]
        ember = talk("wynn", FakeGame(flags={"sigil_taken"}))[1]
        argent = talk("wynn", FakeGame(flags={"argent_sigil_taken"}))[1]
        both = talk("wynn", FakeGame(flags=V2_TAKEN))[1]
        dead = talk("wynn", FakeGame(flags={"duchess_dead", *V2_TAKEN}))[1]
    for text in (none, ember, argent):
        assert text.startswith("The Vesper Gate. Nobody in the watch remembers it shut")
    assert "two sigils" in none and "gaol" in none and "Take the gaol first" in none
    assert "That's the Ember Sigil on you" in ember and "Mind the frost" in ember
    assert "the moon's own sigil" in argent and "Take it to Odrin" in argent and both == argent
    assert "No frost on the gate's sill tonight" in dead
    assert all("three" not in t.lower() and "fourth" not in t for t in (none, ember, argent, dead))


def test_the_full_edition_keeps_wynns_lines():
    with edition.chosen("full"):
        assert "Three sockets in its lintel" in talk("wynn", FakeGame())[1]
        assert "all three sigils" in talk("wynn", FakeGame(flags=TAKEN))[1]


def test_the_full_edition_still_wants_all_five_sigils_at_the_bell():
    with edition.chosen("full"):
        assert not dialogue.bell({dialogue.BELL_UNSEALED}, ["ember_sigil"])[1]
        g = FakeGame(flags={"quest", "sigil_taken"}, items=["ember_sigil"])
        talk("odrin", g)
        assert dialogue.BELL_UNSEALED not in g.flags


def test_every_edition_has_its_own_bell_and_odrin_lines():
    """A new edition needs its lines in each table, or a conversation would fail mid-game."""
    for table in (
        dialogue.BELL_RINGS,
        dialogue.BELL_WANTS,
        dialogue.ODRIN_UNSEALS,
        dialogue.ODRIN_WAITING,
        dialogue.ODRIN_SENDS,
        dialogue.ODRIN_GUIDES,
        dialogue.WYNN_SENDS,
    ):
        assert set(table) == set(edition.EDITIONS)


# --- Luciana's Castle and the Green Patrol


def test_garrick_tells_of_both_lost_squads_but_says_little():
    _, told = talk("garrick", FakeGame())
    assert "gaol" in told and "green trail" in told
    assert "Six of us" not in told


def test_berthe_and_sorrel_hint_at_the_queen_and_her_towers():
    _, berthe = talk("berthe", FakeGame())
    assert "queen" in berthe
    _, sorrel = talk("sorrel", FakeGame())
    assert "towers" in sorrel


def test_odrins_hint_to_the_verdant_sigil_names_the_castle():
    assert "castle" in dialogue.SIGIL_HINT["verdant_sigil"]


def test_the_enthroned_has_one_line_for_luciana_once_she_is_dead_and_never_names_their_kinship():
    _, before = talk("enthroned", FakeGame())
    _, after = talk("enthroned", FakeGame(flags={"spider_dead"}))
    assert after.startswith(before) and after != before
    line = after.removeprefix(before)
    assert not any(w in line.lower() for w in ("mother", "sister", "wife", "aunt", "daughter", "blood"))
