# Contributing to Ashen Vault

Thanks for wanting to help! Bug reports, fixes, new enemies, maps, spells, tests and documentation
are all welcome.

## Ground rules

- **Original content only.** Ashen Vault is inspired by FromSoftware's *King's Field*, but nothing in
  it may come from that series or any other existing game: no names, maps, characters, story, art,
  music or sounds. New art and audio should be generated in code like the rest of the game.
- **No asset files in the game.** Textures, models and sounds are procedural
  (`src/ashen_vault/render/texture_gen.py`, `render/models.py`, `audio/synth.py`).
- **Be kind.** Assume good faith in issues and reviews.

## Getting set up

You need Python 3.11+ and [uv](https://docs.astral.sh/uv/). Using [mise](https://mise.jdx.dev)?
`mise install` picks up the pinned Python and uv versions.

```sh
git clone <this repository's URL> my_ashen_vault
cd my_ashen_vault
uv sync                 # creates .venv with the game and the dev tools
uv run ashen-vault      # play
```

Read [`AGENTS.md`](AGENTS.md) for the project layout, rules and debug flags (it is written for coding
agents and humans alike), and the guide in [`docs/dev/`](docs/dev/) for the part you are changing.

## Making a change

1. **Open an issue first** for anything bigger than a small fix, so we can agree on the approach.
2. **Branch from `development`**, not `master`. `master` only moves when a release is cut.
3. **Keep game logic out of raylib.** Code in `world/`, `player/`, `ai/` and `save/` must not import
   raylib, and new logic there should come with tests in `tests/`.
4. **Run the checks** before pushing. This is what CI runs:

   ```sh
   mise run check          # or, without mise:
   uv run ruff check && uv run ruff format --check && uv run pytest --cov
   ```

5. **Try it in the game** if you touched rendering, UI, audio or anything that runs per frame. A smoke
   run is the quickest way to see your change:

   ```sh
   ASHEN_VAULT_SAVE=/tmp/test_save.json uv run ashen-vault --map abandoned_prison --smoke 30 --shot shot.png
   ```

   `ASHEN_VAULT_SAVE` keeps test runs away from your real save file.

6. **Open a pull request against `development`.** Describe what changed and why, and how you tested it.
   Give the evidence as text (test results, a smoke run's `smoke:` line, a layout sketch): pull requests
   carry no screenshots. Every pull request needs at least one approving review from a human maintainer
   before it merges.

### Style

- `ruff format` decides formatting; `ruff check --fix` fixes most lint findings.
- Use `util.rround` instead of `round` in game math (the numbers depend on round-half-away-from-zero).
- Don't reformat `.map` files: their grids are whitespace-sensitive.
- Add dependencies with `uv add` / `uv add --dev` so `uv.lock` stays in sync.

## Commit messages

Everyone, human or agent, writes commits the same way:

```
feat(spells): add a frost spell that slows what it hits

Frost lands on the first enemy in line and slows its walk and its swings
for a few seconds; bosses shake it off twice as fast.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Signed-off-by: Your Name <you@example.com>
```

- **Subject:** `type(scope): summary`, at most 72 characters, in the imperative mood ("add", not
  "added"), starting lower-case, with no full stop. The scope is optional.
- **Types:** `feat` (new content or behaviour), `fix`, `perf`, `refactor`, `test`, `docs`, `build`,
  `ci`, `chore`, `style`, `revert`.
- **Scopes:** the part of the game touched, such as `maps`, `sky`, `render`, `ai`, `player`, `world`,
  `save`, `ui`, `audio`, `dialogue`, `input` or `tools`.
- **Body:** optional for small changes. Otherwise, after a blank line, say in plain prose what the
  player sees and why, wrapped at 72 columns.
- **Trailers:** `Signed-off-by` is required (below). An AI agent adds a `Co-Authored-By` line naming
  itself and its model.

To get the template in your editor and the checker on every commit, run once per clone:

```sh
git config commit.template .gitmessage
git config core.hooksPath .githooks
```

(`mise run setup` does both, plus `uv sync`.) CI runs the same checker over every commit you push
or open a pull request with, so a commit made with `--no-verify` still fails there.

## Sign your commits (DCO)

Every commit must carry a `Signed-off-by` line, certifying that you wrote the change or otherwise
have the right to submit it under the project's license, as described in the
[Developer Certificate of Origin](https://developercertificate.org/). Git adds the line for you:

```sh
git commit -s -m "Add frost spell"
```

Forgot? `git commit --amend -s` fixes the last commit, and `git rebase --signoff development` fixes a
whole branch.

## License

Ashen Vault is licensed under the [GNU General Public License v3.0 or later](LICENSE). By contributing
you agree that your contributions are licensed under the same terms. You keep the copyright on your
own work.
