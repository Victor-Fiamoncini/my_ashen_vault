"""The rules of Luciana's Castle's three puzzles. Pure, no raylib: each is worked out from the map's props
and the save's flags alone, so what a visit finds is always what the last one left.

The Three Hearths: cold braziers and walls of thick silk sharing a `seal=<id>`; the silk burns away once
every brazier of its seal is lit, and nothing else clears it.
The Threads: `silk_strand to=<tx>,<tz>` runs up into the rafters and down to whatever hangs over that
tile, a `counterweight lever=<id>` (as it falls it unbolts the `door lever=<id>`) or a `brood_sack`.
The Line of Monarchs: `royal_portrait line=<id> reign=<n>`, each with a candle; lit in order of reign
they open the `secret_wall` of their line, and one lit out of turn snuffs them all."""


def hearths(props, seal):
    return [p for p in props if p.kind in ("brazier", "bonfire") and p.props.get("seal") == seal]


def silk(props, seal):
    """The walls of thick silk a seal holds shut."""
    return [p for p in props if p.kind == "secret_wall" and p.props.get("seal") == seal]


def load(props, strand):
    """What a silk strand holds up: the counterweight or brood sack over the tile its `to=` names."""
    tx, tz = (int(v) for v in strand.props["to"].split(","))
    return next(p for p in props if p.kind in ("counterweight", "brood_sack") and (p.tx, p.tz) == (tx, tz))


def portraits(props, line):
    """A line's portraits in order of reign."""
    found = [p for p in props if p.kind == "royal_portrait" and p.props.get("line") == line]
    return sorted(found, key=lambda p: int(p.props["reign"]))


def in_turn(line, lit):
    """Whether the candles alight (`lit`, a set of the portraits of `line`, themselves in order) are the
    first of the line with none skipped: otherwise the last one lit was out of turn."""
    return all(p in lit for p in line[: len(lit)])
