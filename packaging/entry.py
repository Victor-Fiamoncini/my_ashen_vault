"""PyInstaller entry point for the standalone release builds (see .github/workflows/release.yml).

This script lives on the default branch and builds every tag. A release cut down by the edition switch
(docs/adr/0001) turns its edition on here; a tag from before the switch existed builds as it did."""

from ashen_vault.__main__ import main

try:
    from ashen_vault.world import edition
except ModuleNotFoundError as e:
    if e.name != "ashen_vault.world.edition":
        raise  # the edition is there but broken: fail the build rather than ship the full game
    # a tag from before the edition: the whole game, as it shipped
else:
    edition.select("v2")

main()
