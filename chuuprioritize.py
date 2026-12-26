"""chuuprioritize: put what people ask of you in an order you can defend, and say plainly what it cannot measure.

    python chuuprioritize.py asks.csv

The list is a table, one ask a row, saved from any spreadsheet as CSV or tab-separated text. README.md names its columns.
It prints an order, nothing is sent anywhere, and the file is only read.

Justichuu, 10 Sep 2026: "Priorities, figure them out. Proximity, connection. Listening." The method, and where every number
below comes from, is docs/METHOD.md. This proposes; the person decides.
"""
from __future__ import annotations

import csv
import datetime as dt
import math
import sys
from dataclasses import dataclass

# Settings, apart from the logic. [A] marks a judgement you can change; [W] a measured source.
CONNECTION = {"self": 3, "partner": 3, "family": 3, "friend": 2, "work": 1, "world": 1, "bot": 0}
# [A] how close the asker is. bot is 0: a machine is not a claimant; its ask counts once you promise it.
PROMISE = 1          # [A] a promise already made adds this much: someone is counting on it
NEAR = 1             # [A] done together, in person, adds this much. [W] hours together build closeness (Hall 2019)
PEOPLE_HOURS = 7     # [A] hours a week kept for close people, outside the queue. [W] stronger social ties: 50% higher
                     # odds of survival (Holt-Lunstad et al. 2010); hours together build closeness (Hall 2019)
COLUMNS = ("what", "who", "relation", "minutes", "stake", "promised", "due", "floor", "unclear", "near")


class Unreadable(Exception):
    """The list cannot be read. The message says where and how to fix it."""


@dataclass
class Ask:
    what: str
    who: str = ""
    relation: str = "world"
    minutes: float | None = None   # your estimate; missing is U
    stake: int | None = None       # 1 minor, 2 real, 3 serious: what waiting costs; missing is U
    promised: bool = False
    due: dt.date | None = None
    floor: bool = False            # an obligation that comes first: sleep, health, food, money for the family
    unclear: bool = False          # not yet heard in the asker's own words: listen first
    near: bool = False             # done together, in person: proximity

    @property
    def weight(self):
        """Stake, closeness, a promise, being there. [A] additive, so no one part can zero the rest."""
        return self.stake + CONNECTION.get(self.relation, 1) + (PROMISE if self.promised else 0) + (NEAR if self.near else 0)

    @property
    def has_duration(self):
        return self.minutes is not None and math.isfinite(self.minutes) and self.minutes > 0

    @property
    def measured(self):
        return self.has_duration and self.stake is not None


def stake(text):
    if text not in ("1", "2", "3"):
        raise ValueError
    return int(text)


CELLS = {"minutes": (float, "a number of minutes, like 20"), "stake": (stake, "1, 2 or 3"),
         "due": (dt.date.fromisoformat, "a date like 2030-01-31")}


def cell(row, name, line):
    """One measured cell. Blank, ? or U is unmeasured; anything else that does not read stops with where and how to fix it."""
    text = (row.get(name) or "").strip()
    if text.lower() in ("", "?", "u"):
        return None
    turn, wanted = CELLS[name]
    try:
        return turn(text)
    except ValueError:
        raise Unreadable(f"line {line}: {name} says {text!r}. Fix: write {wanted}, or leave it blank if you don't know.") from None


def read(path):
    """The list as Asks. Tabs, commas or semicolons: whichever its first line uses."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:   # -sig: some Windows programs start a file with a byte order mark
            first = f.readline()
            f.seek(0)
            rows = csv.DictReader(f, delimiter=max("\t,;", key=first.count))
            names = [(n or "").strip().lower() for n in rows.fieldnames or []]
            if "what" not in names:
                raise Unreadable(f"the first line has no column named what. Fix: start the file with {', '.join(COLUMNS)}.")
            odd = [n for n in names if n and n not in COLUMNS]
            if odd:
                raise Unreadable(f"no column is called {odd[0]}. Fix: use {', '.join(COLUMNS)}.")
            rows.fieldnames = names
            asks, yes = [], lambda r, n: (r.get(n) or "").strip().lower() in ("1", "yes", "y", "true")
            for r in rows:
                if (r["what"] or "").strip():
                    asks.append(Ask(r["what"].strip(), (r.get("who") or "").strip(), (r.get("relation") or "").strip().lower() or "world",
                                    cell(r, "minutes", rows.line_num), cell(r, "stake", rows.line_num), yes(r, "promised"),
                                    cell(r, "due", rows.line_num), yes(r, "floor"), yes(r, "unclear"), yes(r, "near")))
            return asks
    except OSError as exc:
        raise Unreadable(f"{path} could not be opened ({exc.strerror}).") from None
    except UnicodeDecodeError:
        raise Unreadable(f"{path} is not plain text. Fix: save the sheet as CSV (UTF-8).") from None


def plan(asks, now=None):
    """Floors first; then, among measured asks, weight per minute, largest first: Smith's rule (1956), which minimizes the
    total weighted waiting of everyone asking. A due date never raises a place in line, because urgency alone pulls people
    toward worse choices (Zhu, Yang and Hsee 2018); it is checked instead, and a miss is shown for you to decide."""
    now = now or dt.datetime.now()
    listen = [a for a in asks if a.unclear]
    bots = [a for a in asks if a.relation == "bot" and not a.promised and not a.unclear]   # placed only once you adopt it
    ready = [a for a in asks if not a.unclear and a not in bots]
    floors = [a for a in ready if a.floor]
    queue = sorted((a for a in ready if not a.floor and a.measured), key=lambda a: -a.weight / a.minutes)
    unmeasured = [a for a in ready if not a.floor and not a.measured]
    rows, clock = [], 0.0
    for a in floors + queue:
        clock = clock + a.minutes if clock is not None and a.has_duration else None
        late = False if a.due is None else None
        if a.due is not None and clock is not None:
            try:
                late = now + dt.timedelta(minutes=clock) > dt.datetime.combine(a.due, dt.time.max)
            except OverflowError:   # it would finish past the calendar's last day (year 9999): after any due date
                late = True
        rows.append({"ask": a, "per_minute": None if a.floor or not a.measured else a.weight / a.minutes, "done_by_min": clock, "late": late})
    return {"listen": listen, "order": rows, "unmeasured": unmeasured, "bots": bots, "people_hours": PEOPLE_HOURS}


def total_weighted_wait(order):
    """What Smith's rule minimizes: each ask's weight times the minutes until it is done, summed."""
    clock, total = 0.0, 0.0
    for a in order:
        clock += a.minutes
        total += a.weight * clock
    return total


def why(a):
    """Where an ask's place comes from, so it can be argued with."""
    if a.floor:
        return "obligation, comes first"
    parts = [f"stake {a.stake}", f"{a.relation} {CONNECTION.get(a.relation, 1)}"]
    parts += [f"promised {PROMISE}"] * a.promised + [f"in person {NEAR}"] * a.near
    return f"{' + '.join(parts)} = {a.weight}, over {a.minutes:g} min"


def told(p):
    out = []
    if p["listen"]:
        out.append("Listen first. Ask them what they mean, about 10 minutes each:")
        out += [f"  - {a.who or a.relation}: {a.what}" for a in p["listen"]]
    out.append(f"Keep {p['people_hours']} hours this week for the people closest to you. They are not in the line below.")
    out.append("Proposed order. Yours to change:")
    for i, r in enumerate(p["order"], 1):
        a = r["ask"]
        timing = "  [would finish after its due date: your call]" if r["late"] else ""
        if r["done_by_min"] is None:
            timing = "  [finish time unknown: estimate the obligations' minutes]"
        out.append(f"  {i}. {a.what} ({a.who or a.relation}: {why(a)}){timing}")
    if p["bots"]:
        out.append("Asked by bots, not placed. Mark one promised to take it on:")
        out += [f"  - {a.what}" for a in p["bots"]]
    if p["unmeasured"]:
        out.append("Not placed yet. Give minutes and a stake, and they join the order:")
        out += [f"  - {a.what}" for a in p["unmeasured"]]
    if p["order"]:
        out.append("Finish these yourself. When and where helps you start:")
        out += [f"  When ______, I will: {r['ask'].what.rstrip('.')}." for r in p["order"][:3]]
    return "\n".join(out)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):   # piped on Windows, Python would write the old code page and stop on some names
        sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__)
        return 0 if argv and argv[0] in ("-h", "--help") else 2
    try:
        print(told(plan(read(argv[0]))))
    except Unreadable as exc:
        print(f"U: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
