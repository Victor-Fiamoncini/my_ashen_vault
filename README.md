<p align="center">
  <img src="docs/logo/ashen_vault.svg" alt="Ashen Vault — beneath the silent bell" width="640">
</p>

<p align="center">
  A slow, atmospheric first-person dungeon crawler with PS1-era graphics.<br>
  Written in Python with <a href="https://github.com/electronstudio/raylib-python-cffi">raylib</a>.
  Every texture, model and sound is generated in code.
</p>

---

You are one of the Ashen, woken in a cemetery of ashes by a single toll of Harrowmere's bell, though no
hand was on its rope. Old Odrin, the bell-keeper, knows the prophecy: whoever wakes must win five sigils
to raise the king who sits turned to stone in the cathedral. Many Ashen woke before you. None came back.
Climb out of the Cemetery of Ashes past its Sexton, into Harrowmere's terraced streets and out along the
Green Trail beyond its east gate. Beneath the grate in the old gaol's yard, the sealed cells of the
Abandoned Prison have begun to stir, and in the Warden's Hall Jonathan, Royal Executioner, still keeps
the Ember Sigil. Under the town the Harrow Sewers run down past the Sodden Pall's cistern to Old
Harrowmere, the drowned first city, and to the Vigil Chapel, where the Vesper Moonbrand stands in the
altar. In the town's north wall the Vesper Gate stands open on Vesperholm, a city drowned in the light of
a full moon that never sets, where Duchess Ilvane keeps the Argent Sigil past her cathedral, in the
chapel of her mother, the old god Lyra. The other seals lie beyond ways that will not open yet. Take up a
rusted sword, bring the Ember and Argent sigils home and let the bell ring again.

### Inspiration

Ashen Vault is a love letter to **FromSoftware's *King's Field*** series, the slow, first-person
dungeon crawlers from the early PlayStation era that later led to *Demon's Souls* and *Dark Souls*.
It borrows their spirit: a lonely descent through dark stone halls, deliberate stamina-gauge combat,
magic learned from scrolls, and a world that tells its story through the places you walk.

It also owes a great deal to FromSoftware's **_Dark Souls_** series: shrines that heal you and raise
the fallen again, gold left in a heap where you died, shortcuts that fold an area back onto its
shrine, bosses behind fog-sealed doors, and a story told in fragments by a few strange people who
stayed. Vesperholm, the moonlit city, takes its mood from *Dark Souls III*'s cold, moonlit
cathedral city: pale stone, eternal night and ghostly knights.

It is a fan project, not a remake. All names, maps, monsters, story, art and sound are original, and
the game is not affiliated with or endorsed by FromSoftware. *King's Field* and *Dark Souls* are
trademarks of FromSoftware, Inc. (*Dark Souls* is published by Bandai Namco Entertainment).

## Screenshots

<table>
  <tr>
    <td><img src="docs/screenshots/cemetery.png" alt="Waking bare-handed in the Cemetery of Ashes: grey ash underfoot between soot-stained walls lit by torches, an urn at the foot of one and the path running north between them under a grey sky"></td>
    <td><img src="docs/screenshots/village.png" alt="The Silent Bell in its frame on Harrowmere's round plaza, the cathedral on its terrace behind, a hatchet and a buckler in hand"></td>
  </tr>
  <tr>
    <td align="center"><sub>Waking in the Cemetery of Ashes</sub></td>
    <td align="center"><sub>The Silent Bell, at the heart of Harrowmere</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/green_trail.png" alt="A dirt road under a grey dusk sky between bare black trees, a milestone in its verge, a hatchet in hand"></td>
    <td><img src="docs/screenshots/combat.png" alt="A claymore held in both hands, ringmail sleeves and chain mitts, facing a bone walker in the torchlit guard hall"></td>
  </tr>
  <tr>
    <td align="center"><sub>The Carters' Road, where the Green Trail leaves Harrowmere's east gate</sub></td>
    <td align="center"><sub>The Abandoned Prison's Claymore, against a Bone Walker</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/hanging_walk.png" alt="A narrow stone walkway with low parapets crossing a dark shaft, gibbet cages hung from beams either side and a burning cinder wisp drifting along it, a spiked club and round shield in hand"></td>
    <td><img src="docs/screenshots/jonathan.png" alt="Jonathan, Royal Executioner, a hooded giant in black plate with glowing eyes and a great axe, bearing down across the Warden's Hall, his health bar above"></td>
  </tr>
  <tr>
    <td align="center"><sub>The Hanging Walk, across the Abandoned Prison's Well</sub></td>
    <td align="center"><sub>Jonathan, Royal Executioner, in the Warden's Hall</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/cistern.png" alt="The sewers' cistern: brick pillars, a grate in the floor and its shrine's flame burning in the dark"></td>
    <td><img src="docs/screenshots/sodden_pall.png" alt="The Sodden Pall, a great bell of green ooze with a dark hollow at its heart, risen on a slimy tiled floor, its health bar above, a spiked club and round shield in hand"></td>
  </tr>
  <tr>
    <td align="center"><sub>The Cistern, where the sewers meet</sub></td>
    <td align="center"><sub>The Sodden Pall, in its flooded cistern</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/harrowmere_chasm.png" alt="Looking out from a ledge over a vast amber-lit chasm, ruined brick towers rising out of it and a plaza far below"></td>
    <td><img src="docs/screenshots/vigil_chapel.png" alt="A dim moonstone nave, a red runner between dark pews leading to a faint glow on the altar, tall pillars either side"></td>
  </tr>
  <tr>
    <td align="center"><sub>Old Harrowmere, from the Breach Landing</sub></td>
    <td align="center"><sub>The Vigil Chapel, the one hall the fall never reached</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/vesperholm.png" alt="Looking out from a cave's mouth down a great stair between tall lamps into a moonlit city, the cathedral's spires rising beyond it under a huge moon, a spiked club and round shield in hand"></td>
    <td><img src="docs/screenshots/lyras_chapel.png" alt="A moonstone chapel's apse, Lyra's altar before a tall pointed arch filled with silver light, between two stained-glass windows"></td>
  </tr>
  <tr>
    <td align="center"><sub>Vesperholm, the Moonbound City, from the Glimmering Cave's mouth</sub></td>
    <td align="center"><sub>Lyra's Chapel, the portal open behind her altar</sub></td>
  </tr>
</table>

### Coming in a later release

Past the cave at the end of the Green Trail, shut in the release builds, lies the Verdant Hollow: the
Great Field under a green dusk, falling north to the Greenwater's gorge, where one old bridge of cast
stone crosses to Luciana's Castle, long swallowed by the wood. Burn the silk off its grand stair, find
the right thread and light the Line of Monarchs in order to reach the Loom Mother, who was once its
queen.

Version 2.2.0 builds all of it, but its downloads keep the cave shut until the Hollow opens in a later
release. To walk it now, [run the game from source](#option-3-run-from-a-source-checkout-recommended-for-development):
without `--edition`, it plays every area.

<table>
  <tr>
    <td><img src="docs/screenshots/verdant_hollow.png" alt="The overgrown deck of a cast-stone bridge between mossy stone posts, a house's chimney smoking beyond the gorge and a castle's spire over the trees, a katana and round shield in hand"></td>
    <td><img src="docs/screenshots/lucianas_castle.png" alt="A candle chandelier hung in a hall thick with roots and cobwebs, portraits of a queen and a king on its walls, silk-wrapped guests at a long feast table below and spiders hanging from the ceiling"></td>
  </tr>
  <tr>
    <td align="center"><sub>The Old Span over the Greenwater, in the Verdant Hollow</sub></td>
    <td align="center"><sub>The Great Hall of Luciana's Castle, its feast long cold</sub></td>
  </tr>
</table>

## Features

- **PS1-style renderer**: 320×240 internal resolution, vertex snapping, affine texture warping,
  15-bit color with ordered dithering, distance fog and baked vertex lighting, under skies of drifting
  cloud.
- **Deliberate, weighty combat**: an ATK gauge that refills between swings, tap for a light attack
  and hold for a heavy, and enemy wind-ups you can read and interrupt. Every swing, sprint and block
  costs stamina.
- **Weapons with their own movesets**: swords, greatswords, katanas, whips, maces, clubs, axes and
  hammers, each light, medium, heavy or great, which sets its speed, stamina cost and force. Some
  hide a secret attack, and a few unleash an art of lightning, fire, thorns or slag.
- **Two slots**: put a weapon, a shield or a spell in either; the left mouse button works Primary and
  the right one Secondary. Two-handed weapons fill both. The best gear needs a higher level.
- **Gear that weighs and wears**: a heavy load slows you and costs more stamina; weapons dull, shields
  crack and armor splits until the smith mends them. Body armor and gauntlets change the arms you see.
- **Ailments**: poison, toxin, bleeding, rot, corrosion and moon-frost build up with each blow from the foes
  that carry them, and each one that takes hold marks the edges of the view. The herbalist sells their
  remedies.
- **Spells taught by scrolls**: Flame Bolt, Mend, Lumen, Ashen Ward, Venom Dart, Veil of Mist, Pyre,
  Thunder Spear and Arcane Motes, found in chests or sold in town. Iron foes conduct lightning and
  shrug off fire; stone ones crack under blunt weapons.
- **Bosses behind great doors**: the Ashen Sexton fights with grave ash, the great axe of Jonathan,
  Royal Executioner, catches fire at half health, the Butcher swings his cleaver among the meat hooks,
  Mother Gnawl and the Sodden Pall rule the sewers, the Keystone, the giant the first city stood on,
  rises in its sunken court, and Duchess Ilvane, the Moonwed, calls the moon down on you in her
  cathedral. Die in an arena and only fog remains at its door.
- **Hand-built areas**:
  - the Cemetery of Ashes where you wake, a short first level that teaches as you go;
  - Harrowmere, a walled town of stone and half-timbered houses under clay-tile roofs, climbing in
    terraces from its harbour past the Silent Bell to the cathedral where the Enthroned sits, with a smith, an
    herbalist, a trader and a swordsmith to trade with, and beyond its east gate the Green Trail: the
    Carters' Road, a dead orchard, a hedgerow, a ford, a trappers' rest and a gorge;
  - the Abandoned Prison below the gaol's grate: two floors of barred cells round one great Well, where
    hollow inmates still kneel, jail-cage lifts joining its yards and galleries, a captive monk behind his
    bars, a chapel to faceless old gods, a skull-walled ossuary and a row of traps;
  - the Harrow Sewers under its streets, four grates down to rats, slimes that split, the drowned and
    leeches in the sludge;
  - Old Harrowmere below them, the sunken first city: tiers of drowned towers and stairs over a sheer
    chasm, a rift of daylight far overhead, stone golems that stand like statues and bell-keepers
    whose mortar-light staves wake them, and once the Keystone falls, the untouched Vigil Chapel;
  - and Vesperholm, the Moonbound City behind the Vesper Gate in the town's north wall:
    moonlit streets drowned in the light of a moon that never sets, a glass bridge over a gorge,
    a castle where the dead keep watch as pale shades, and Lyra's Chapel on the crag above it.
- **Shortcuts and secrets**: barred doors, fastened lifts and drawbridges fold each area back onto its
  shrine; some walls aren't walls and some chests aren't chests.
- **Dark places**: caves swallow your light until you burn Lumen or kindle the cold braziers, which
  stay lit for good.
- **Save shrines**: rest to heal and record your journey (the fallen rise again when you do), and use
  the shrine store shared by every shrine. Die and your gold stays in a heap of ash where you fell,
  and a gold mark on the compass leads you back to it, across maps if it must.
- **Everything procedural**: textures, low-poly models and sound effects are all generated at startup.
  The game itself ships no image or audio files.

## Installing

### Option 1: download a release (easiest)

Each [release](https://github.com/Victor-Fiamoncini/my_ashen_vault/releases/latest) has a ready-to-run
build for every platform. You don't need Python. You only need a GPU with OpenGL 3.3, which any graphics
card or integrated GPU from the last ten years has.

| Platform | File |
| --- | --- |
| Linux x86_64 (Ubuntu, Fedora, Arch, Omarchy, ...) | `ashen-vault-<version>-linux-x86_64.tar.gz` |
| Windows x86_64 | `ashen-vault-<version>-windows-x86_64.zip` |
| macOS, Apple Silicon (M1 and later) | `ashen-vault-<version>-macos-arm64.zip` |
| macOS, Intel | `ashen-vault-<version>-macos-x86_64.zip` |

The builds are not code-signed, so Windows and macOS warn you the first time you open them. The steps
below show how to get past the warning.

**Linux**

```sh
tar xzf ashen-vault-*-linux-x86_64.tar.gz
mkdir -p ~/.local/bin
mv ashen-vault ~/.local/bin/
ashen-vault
```

If `ashen-vault` isn't found, `~/.local/bin` is not on your PATH. Run `~/.local/bin/ashen-vault`
instead, or add that folder to your PATH. To add the game to your app launcher (GNOME, KDE, Omarchy and
others), save this as `~/.local/share/applications/ashen-vault.desktop`, replacing `YOUR_USER` with your
user name:

```ini
[Desktop Entry]
Type=Application
Name=Ashen Vault
Comment=First-person dungeon crawler
Exec=/home/YOUR_USER/.local/bin/ashen-vault
Terminal=false
Categories=Game;
```

**Windows**

1. Right-click the zip, choose **Extract All**, and open the extracted folder.
2. Double-click `ashen-vault.exe`.
3. If SmartScreen says "Windows protected your PC", click **More info**, then **Run anyway**.

**macOS**

1. Unzip the file and drag `ashen-vault.app` into **Applications**.
2. The first time, right-click the app and choose **Open**, then click **Open** again. On recent macOS
   versions you may have to allow it in **System Settings > Privacy & Security** ("Open Anyway")
   instead.

   You can also clear the quarantine flag from a terminal:
   `xattr -dr com.apple.quarantine /Applications/ashen-vault.app`

To update the game, download the new release and replace the old file or app. Your save file is stored
separately (see [Save file](#save-file)), so replacing the game keeps your progress.

### What you need to run from source

Options 2 and 3 run the game from its Python source and need:

- **Python 3.11 or newer**. Check with `python3 --version`.
- **A GPU with OpenGL 3.3**. Any graphics card or integrated GPU from the last ten years works.
- **Linux, macOS or Windows**. The `raylib` package ships prebuilt binaries for all three, so no C
  compiler is required.

### Option 2: install it as an app from source

[uv](https://docs.astral.sh/uv/) (or [pipx](https://pipx.pypa.io/)) installs the game into its own
isolated environment and puts an `ashen-vault` command on your PATH:

```sh
git clone <this repository's URL> my_ashen_vault
cd my_ashen_vault
uv tool install .          # or: pipx install .
ashen-vault
```

To update later, `git pull` and then run `uv tool install --force .`. To remove the game, run
`uv tool uninstall ashen-vault`.

### Option 3: run from a source checkout (recommended for development)

Install uv once ([other install methods](https://docs.astral.sh/uv/getting-started/installation/)):

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh                          # Linux and macOS
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"               # Windows
```

Then, on any platform:

```sh
git clone <this repository's URL> my_ashen_vault
cd my_ashen_vault
uv run ashen-vault
```

`uv run` creates `.venv`, installs the exact versions pinned in `uv.lock` (including dev tools) and
starts the game. It also downloads a matching Python if you don't have one. `uv run python -m
ashen_vault` works too.

Without uv, plain pip works: `python3 -m venv .venv`, `.venv/bin/pip install -e .`, then
`.venv/bin/ashen-vault`.

### Troubleshooting

| Problem | Fix |
| --- | --- |
| `GLFW: Error: 65548 ... Wayland: The platform does not provide the window position` | Harmless warning on Wayland. The game runs normally. |
| Window opens but no sound | No audio device was found. The game keeps running silently. |
| OpenGL errors or a black window on Linux | Install your distribution's Mesa / OpenGL drivers (e.g. `mesa` on Arch, `libgl1` on Debian/Ubuntu). |
| `No matching distribution found for raylib` | Your Python version or platform has no prebuilt `raylib` wheel. Try a different recent CPython release on x86_64 or arm64. |
| Windows: "Windows protected your PC" | The build is unsigned. Click **More info**, then **Run anyway**. |
| macOS: "ashen-vault can't be opened" or "is damaged" | The build is unsigned. Right-click the app and choose **Open**, or run `xattr -dr com.apple.quarantine /Applications/ashen-vault.app`. |
| Want to start over | Delete the save file (see [Save file](#save-file)). |

## Controls

| Action | Keys |
| --- | --- |
| Move / strafe | W S / A D (or arrow up/down) |
| Sprint | Hold Shift |
| Turn / look | Mouse |
| Primary / Secondary | Left mouse / right mouse |
| Heavy attack | Hold the button, then release |
| Block | Hold the button of the slot with the shield |
| Cast spell | The button of the slot holding the spell |
| Equip, ready a spell | Belongings (Tab): 1 for Primary, 2 for Secondary, or Enter / click to choose |
| Use, talk, open | E |
| Belongings | Tab or I; A / D (or Left / Right) switch tabs |
| Use quick item / pick quick slot | Middle mouse / mouse wheel |
| Set quick slots | Belongings (Tab), Items tab: Enter / click a consumable |
| Pause | Esc |
| Menus | Up/Down, Enter, Esc, or point, click, right-click and scroll with the mouse |

The same list is in the game under **Controls** on the title and pause menus.

## Tips

- The mouse in the bottom right shows your slots: Primary on its left button, Secondary on its right
  and the item in your selected quick slot on the wheel. Fill the four quick slots from the Items tab
  of Belongings; the wheel steps only through the slots you filled. HP, MP, ST and a compass share the bottom-left box; an ember on the
  compass points to the nearest boss still alive.
- Your swing hits as hard as the gold **ATK** bar on its button is full: wait for it to flash. Hold
  the button to charge a **heavy attack** (the orange bar), then release.
- Spells need your **focus** back as well as MP: the cyan bar on the spell's button refills after each
  cast.
- Sprinting, swinging and blocking drain **ST**. Empty it and you are winded until it recovers. Every
  level you gain raises it, so you can sprint and fight for longer.
- Watch the **Load** line in Belongings: a Heavy or Overloaded load slows your stride and ST. Before
  you equip or buy, the stats show what would change: green is better, red is worse.
- Find a copy of gear you already own and it is sold on the spot for half its price.
- A solid hit during an enemy's wind-up staggers most of them.
- Traps keep a rhythm: watch the spikes, blades and flame jets before you cross, and don't stand
  still on cracked stone.
- Step onto the plate in a lift's middle to ride it, or the plate before its shaft to call it. A lift
  that won't come is fastened from the other end: find your way there and ride it once.
- A door that won't open from your side is barred from the other. Find the way round.
- Spells fly where you look: aim down at slimes. Iron things hate lightning.
- Talk to everyone in Harrowmere. They have gifts and directions.

## Save file

The game saves only at shrines. It keeps three save slots, each with its own journey and play time:
New Game and Load Game on the title let you choose one, and Continue wakes you in the one saved last.
Slot 1 is `~/.local/share/ashen_vault/save.json` (Windows:
`%USERPROFILE%\.local\share\ashen_vault\save.json`); slots 2 and 3 are `save_2.json` and `save_3.json`
beside it. Set the `ASHEN_VAULT_SAVE` environment variable to use a different path for slot 1 (the
others follow it).

## Development

The project uses [uv](https://docs.astral.sh/uv/) for environments and dependencies,
[ruff](https://docs.astral.sh/ruff/) for linting and formatting, and pytest with
[pytest-cov](https://pytest-cov.readthedocs.io/) for tests and coverage, all configured in
`pyproject.toml` and pinned in `uv.lock`. With [mise](https://mise.jdx.dev), `mise install` sets up
the pinned Python and uv, and `mise run check` runs everything CI runs.

```sh
uv run pytest --cov         # headless tests with a branch-coverage report
uv run ruff check           # lint (add --fix to auto-fix)
uv run ruff format          # format
uv run python tools/screenshots.py   # retake the screenshots above (or name the ones to retake)
```

[`AGENTS.md`](AGENTS.md) is the developer guide, written for coding agents and humans alike: the
project layout, conventions and debug flags, with detailed guides in [`docs/dev/`](docs/dev/).

### Debug flags

```sh
ASHEN_VAULT_SAVE=/tmp/test_save.json \
  uv run ashen-vault --map abandoned_prison --at 18,21,180 --smoke 100 --script "wait:1.2 attack" --shot out.png
```

- `--map NAME` skips the title and starts on that map; `--at TX,TZ,YAW` sets the tile and heading (write
  a negative heading as `--at=15,7,-90`).
- `--smoke N` runs N frames at a fixed timestep, writes a screenshot to `--shot PATH` and prints the
  game state.
- `--script "..."` drives input: `action` presses once, `action:1.5` holds for 1.5 s, `wait:1` pauses.
- `--equip primary=katana,secondary=buckler,body=brigandine` starts with that gear, and `--level N` at
  that level (for equipment requirements only).
- `--remnant MAP,TX,TZ` starts with your ashes (and 100 gold) left on that tile, to see the compass's
  gold mark.
- `--edition v2` plays the cut of the realm the v2 release ships; without it you play every area.
- Set `ASHEN_VAULT_SAVE` to a throwaway path to keep test runs away from your real save.

## Contributing

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, the checks to run, and
the commit sign-off. Pull requests go against the `development` branch.

---

Released in 2026. This project is under the [GPL-3.0](LICENSE) license.

By [Victor B. Fiamoncini](https://github.com/Victor-Fiamoncini) ☕️
