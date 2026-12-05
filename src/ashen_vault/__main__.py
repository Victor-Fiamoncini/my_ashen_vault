"""Usage: python -m ashen_vault [--map NAME] [--at TX,TZ,YAW] [--smoke FRAMES] [--shot PATH] [--script STEPS]
[--equip SLOT=ID,...] [--level N] [--flags FLAG,...] [--afflict AILMENT,...] [--remnant MAP,TX,TZ]
[--edition NAME]"""

import argparse
import os
import sys


def parse_args(argv=None):
    from ashen_vault.world.edition import EDITIONS

    ap = argparse.ArgumentParser(prog="ashen_vault", description="Ashen Vault")
    ap.add_argument("--map", help="Skip the title and start on this map")
    ap.add_argument("--at", help="Start tile and heading in degrees: TX,TZ,YAW")
    ap.add_argument("--smoke", type=int, help="Run this many frames, save a screenshot, exit")
    ap.add_argument("--shot", help="Screenshot path for --smoke")
    ap.add_argument("--script", help="Scripted input, e.g. 'forward:1.5 attack wait:1'")
    ap.add_argument(
        "--equip", help="Debug: start with gear, e.g. 'right=katana,left=buckler,hands=chain_mitts'"
    )
    ap.add_argument("--level", type=int, help="Debug: start at this character level")
    ap.add_argument("--flags", help="Debug: start with these save flags set, e.g. 'boss_dead,sigil_taken'")
    ap.add_argument("--afflict", help="Debug: start with these ailments taking hold, e.g. 'poison,rot'")
    ap.add_argument(
        "--remnant", help="Debug: start with your ashes left on this tile, e.g. 'harrowmere,30,21'"
    )
    ap.add_argument(
        "--edition", choices=sorted(EDITIONS), help="Debug: run this release's cut of the realm, e.g. 'v2'"
    )
    return ap.parse_args(argv)


def main(argv=None):
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if root not in sys.path:
        sys.path.insert(0, root)  # so `data` (dialogue) imports from a source checkout
    args = parse_args(argv)

    from ashen_vault.game import Game

    Game(vars(args)).run()


if __name__ == "__main__":
    main()
