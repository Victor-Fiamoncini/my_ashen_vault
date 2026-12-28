"""Retakes the README screenshots.

    uv run python tools/screenshots.py                 # every shot, into docs/screenshots/
    uv run python tools/screenshots.py cemetery herran # just these
    uv run python tools/screenshots.py --out /tmp/x    # somewhere else, to look before replacing
    uv run python tools/screenshots.py --table         # print the README's gallery table

Each shot is a smoke run with its own throwaway save, so the player's real save is never touched.
Every shot is taken in the edition the release ships (`EDITION`), so the gallery shows only areas a
player of that release can reach. The gear in each shot is gear the player could hold by then: the
--level and --equip follow the game's progression (cemetery, town and its Green Trail, prison, sewers,
Old Harrowmere, Vesperholm).

A shot marked `later` shows an area the release keeps shut. It is taken in the full game instead, and
the README shows it apart from the gallery, under "Coming in a later release" (`--table` prints both).
"""

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
EDITION = "v2"  # the release the README describes (docs/adr/0001)
VESPER_GEAR = "--level 7 --equip primary=spiked_club,secondary=round_shield,body=ringmail,hands=chain_mitts"
HOLLOW_GEAR = "--level 9 --equip primary=katana,secondary=round_shield,body=ringmail,hands=chain_mitts"
PRISON_GEAR = "--level 4 --equip primary=spiked_club,secondary=round_shield,body=ringmail,hands=chain_mitts"


@dataclass(frozen=True)
class Shot:
    name: str
    args: str  # ashen-vault flags, without --shot
    caption: str
    alt: str
    note: str = ""  # why it may need a retake
    later: bool = False  # an area the release keeps shut: taken in the full game, shown apart


SHOTS = [
    Shot(
        "cemetery",
        "--map ashen_cemetery --equip primary=none,secondary=none,body=none,hands=none --smoke 600",
        "Waking in the Cemetery of Ashes",
        "Waking bare-handed in the Cemetery of Ashes: grey ash underfoot between soot-stained walls lit by "
        "torches, an urn at the foot of one and the path running north between them under a grey sky",
    ),
    Shot(
        "village",
        "--map harrowmere --at=26,28,-110 --equip primary=hatchet,secondary=buckler --smoke 40",
        "The Silent Bell, at the heart of Harrowmere",
        "The Silent Bell in its frame on Harrowmere's round plaza, the cathedral on its terrace behind, "
        "a hatchet and a buckler in hand",
    ),
    Shot(
        "green_trail",
        "--map harrowmere --at=47,22,0 --level 2 --equip primary=hatchet,secondary=buckler --smoke 40",
        "The Carters' Road, where the Green Trail leaves Harrowmere's east gate",
        "A dirt road under a grey dusk sky between bare black trees, a milestone in its verge, "
        "a hatchet in hand",
    ),
    Shot(
        "combat",
        "--map abandoned_prison --at 33,44,0 --level 4 --equip primary=claymore,body=ringmail,hands=chain_mitts "
        "--smoke 100",
        "The Abandoned Prison's Claymore, against a Bone Walker",
        "A claymore held in both hands, ringmail sleeves and chain mitts, facing a bone walker in the torchlit guard hall",
    ),
    Shot(
        "hanging_walk",
        f"--map abandoned_prison --at=15,27,0 {PRISON_GEAR} --smoke 60",
        "The Hanging Walk, across the Abandoned Prison's Well",
        "A narrow stone walkway with low parapets crossing a dark shaft, gibbet cages hung from beams "
        "either side and a burning cinder wisp drifting along it, a spiked club and round shield in hand",
    ),
    Shot(
        "jonathan",
        f'--map abandoned_prison --at=21,8,-90 {PRISON_GEAR} --smoke 330 --script "wait:5.2"',
        "Jonathan, Royal Executioner, in the Warden's Hall",
        "Jonathan, Royal Executioner, a hooded giant in black plate with glowing eyes and a great axe, "
        "bearing down across the Warden's Hall, his health bar above",
    ),
    Shot(
        "cistern",
        "--map harrow_sewers --at=22,20,-117 --level 3 --equip primary=spiked_club,secondary=round_shield "
        "--smoke 40",
        "The Cistern, where the sewers meet",
        "The sewers' cistern: brick pillars, a grate in the floor and its shrine's flame burning in the dark",
    ),
    Shot(
        "sodden_pall",
        "--map harrow_sewers --at=41,13,-90 --level 5 --equip primary=spiked_club,secondary=round_shield "
        '--smoke 330 --script "wait:4.5"',
        "The Sodden Pall, in its flooded cistern",
        "The Sodden Pall, a great bell of green ooze with a dark hollow at its heart, risen on a slimy "
        "tiled floor, its health bar above, a spiked club and round shield in hand",
    ),
    Shot(
        "harrowmere_chasm",
        "--map old_harrowmere --at=13,5,50 --level 5 --equip primary=spiked_club,secondary=round_shield "
        '--smoke 60 --script "look_down:0.22"',
        "Old Harrowmere, from the Breach Landing",
        "Looking out from a ledge over a vast amber-lit chasm, ruined brick towers rising out of it and a "
        "plaza far below",
    ),
    Shot(
        "vigil_chapel",
        "--map vigil_chapel --at=8,19,-90 --level 6 --equip primary=spiked_club,secondary=round_shield "
        "--smoke 600",
        "The Vigil Chapel, the one hall the fall never reached",
        "A dim moonstone nave, a red runner between dark pews leading to a faint glow on the altar, "
        "tall pillars either side",
    ),
    Shot(
        "vesperholm",
        f"--map vesperholm --at=21,92,-90 {VESPER_GEAR} --smoke 60",
        "Vesperholm, the Moonbound City, from the Glimmering Cave's mouth",
        "Looking out from a cave's mouth down a great stair between tall lamps into a moonlit city, "
        "the cathedral's spires rising beyond it under a huge moon, a spiked club and round shield in hand",
    ),
    Shot(
        "lyras_chapel",
        f"--map vesperholm --at=21,9,-90 {VESPER_GEAR} --flags duchess_dead,argent_sigil_taken "
        '--smoke 60 --script "look_up:0.1"',
        "Lyra's Chapel, the portal open behind her altar",
        "A moonstone chapel's apse, Lyra's altar before a tall pointed arch filled with silver light, "
        "between two stained-glass windows",
    ),
    Shot(
        "verdant_hollow",
        f"--map verdant_hollow --at=11,53,-90 {HOLLOW_GEAR} --smoke 60",
        "The Old Span over the Greenwater, in the Verdant Hollow",
        "The overgrown deck of a cast-stone bridge between mossy stone posts, a house's chimney smoking "
        "beyond the gorge and a castle's spire over the trees, a katana and round shield in hand",
        later=True,
    ),
    Shot(
        "lucianas_castle",
        f'--map verdant_hollow --at=43,24,-27 {HOLLOW_GEAR} --smoke 60 --script "look_up:0.2"',
        "The Great Hall of Luciana's Castle, its feast long cold",
        "A candle chandelier hung in a hall thick with roots and cobwebs, portraits of a queen and a king on "
        "its walls, silk-wrapped guests at a long feast table below and spiders hanging from the ceiling",
        later=True,
    ),
]


def take(shot, out):
    """Runs one smoke run into out/<name>.png with a throwaway save; returns its smoke: line."""
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ, ASHEN_VAULT_SAVE=str(Path(tmp) / "save.json"))
        edition = [] if shot.later else ["--edition", EDITION]
        cmd = [
            "uv",
            "run",
            "ashen-vault",
            *edition,
            *shlex.split(shot.args),
            "--shot",
            str(out / f"{shot.name}.png"),
        ]
        run = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, check=False)
    lines = [ln for ln in run.stdout.splitlines() if ln.startswith("smoke:")]
    if run.returncode or not lines:
        return f"FAILED ({run.returncode}): {run.stderr.strip().splitlines()[-1:]}"
    return lines[-1]


def table(shots):
    """The README's gallery: two shots a row, each with its caption beneath."""
    rows = ["<table>"]
    for i in range(0, len(shots), 2):
        pair = shots[i : i + 2]
        rows.append("  <tr>")
        for s in pair:
            rows.append(f'    <td><img src="docs/screenshots/{s.name}.png" alt="{s.alt}"></td>')
        rows.append("  </tr>")
        rows.append("  <tr>")
        for s in pair:
            rows.append(f'    <td align="center"><sub>{s.caption}</sub></td>')
        rows.append("  </tr>")
    rows.append("</table>")
    return "\n".join(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="shots to take (default: all)")
    ap.add_argument("--out", type=Path, default=OUT, help="directory to write the PNGs to")
    ap.add_argument("--table", action="store_true", help="print the README gallery table and exit")
    opts = ap.parse_args()
    if opts.table:
        print(table([s for s in SHOTS if not s.later]))
        print("\n### Coming in a later release\n")
        print(table([s for s in SHOTS if s.later]))
        return 0
    known = {s.name: s for s in SHOTS}
    unknown = [n for n in opts.names if n not in known]
    if unknown:
        sys.exit(f"unknown shots: {', '.join(unknown)} (known: {', '.join(known)})")
    opts.out.mkdir(parents=True, exist_ok=True)
    for shot in [known[n] for n in opts.names] if opts.names else SHOTS:
        print(f"{shot.name}: {take(shot, opts.out)}" + (f"  [{shot.note}]" if shot.note else ""), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
