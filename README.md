# chuuprioritize

Too many people want something from you. This puts what they ask in an order you can defend, and shows why each one landed
where it did. You decide.

It is one Python file (3.10 or newer) with nothing to install. Nothing you write leaves your computer.

```
python chuuprioritize.py examples/asks.csv
```

Part of what the example prints:

```
Proposed order. Yours to change:
  1. Sleep eight hours (me: obligation, comes first)
  2. Pay the phone bill (me: obligation, comes first)
  3. Call back about the weekend (a friend: stake 2 + friend 2 + promised 1 = 5, over 20 min)
  4. Return the library books (the library: stake 2 + world 1 = 3, over 45 min)
```

No Python? [The same idea runs in your browser](https://chuumind.com/library/visualizers/prioritize/).

## Your list

Make a sheet like [examples/asks.csv](examples/asks.csv), one ask a row, and save it as CSV. Only `what` is required.

- `what`: the ask, in a few words.
- `who`: who asked.
- `relation`: self, partner, family, friend, work, world or bot.
- `minutes`: how long it takes you.
- `stake`: what waiting costs, from 1 (minor) to 3 (serious).
- `promised`: yes if you already said you would.
- `due`: a date like 2030-01-31.
- `floor`: yes if it has to come first, like sleep, health, food or rent.
- `unclear`: yes if you don't know yet what they really want.
- `near`: yes if you do it together, in person.

Leave a cell blank if you don't know. An ask with no minutes or no stake is named, never guessed at.

## How it decides

Obligations come first. After that, what matters most for each minute it takes. A due date never moves anything up. It
tells you when something would finish late, and you make the call.

The closeness points and the 7 hours for people are judgements, not measurements. Change them at the top of
`chuuprioritize.py`. The research behind the rest is in [docs/METHOD.md](docs/METHOD.md).

It treats you as one person doing one thing at a time, with no breaks. It doesn't know about asks that depend on each other
or get worse while they wait.

## Check it

`python -m pytest`, with `pytest` installed. One test tries every other order on 300 random lists, and none beats this one.

U Device License 1.0, in [LICENSE](LICENSE).
