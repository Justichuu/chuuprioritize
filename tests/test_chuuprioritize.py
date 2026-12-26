"""Each claim in docs/METHOD.md that code can check, checked, and each able to fail.   python -m pytest -q"""
import datetime as dt
import itertools
import math
import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import chuuprioritize  # noqa: E402
from chuuprioritize import Ask, main, plan, read, total_weighted_wait  # noqa: E402

NOW = dt.datetime(2026, 10, 3, 9, 0)


def instances(n_sets=300, seed=1956):
    r = random.Random(seed)
    for _ in range(n_sets):
        yield [Ask(f"a{i}", relation=r.choice(["family", "friend", "work", "bot"]), minutes=r.randint(5, 240),
                   stake=r.randint(1, 3), promised=r.random() < .3) for i in range(r.randint(2, 6))]


def test_smiths_rule_is_never_beaten_by_any_other_order():
    """Smith (1956): weight per minute, largest first, minimizes total weighted waiting. Checked against every order."""
    for asks in instances():
        mine = [r["ask"] for r in plan(asks, NOW)["order"]]
        best = min(total_weighted_wait(list(o)) for o in itertools.permutations(mine))   # every order of what it places
        assert abs(total_weighted_wait(mine) - best) < 1e-9


def test_the_check_can_fail_biggest_stake_first_loses_somewhere():
    """A control: an order that only looks sensible must be caught losing, or the test above proves nothing."""
    beaten = sum(total_weighted_wait(sorted(a, key=lambda x: -x.weight)) > min(total_weighted_wait(list(o)) for o in itertools.permutations(a)) + 1e-9
                 for a in instances(60))
    assert beaten > 0


def test_a_due_date_never_moves_an_ask_up_it_is_flagged_instead():
    """Zhu, Yang and Hsee (2018): urgency alone pulls people toward worse choices."""
    big = Ask("long and important", relation="family", minutes=60, stake=3)
    urgent = Ask("long, due today, minor", relation="work", minutes=900, stake=1, due=NOW.date())   # 9:00 + 960 min: past midnight
    order = plan([urgent, big], NOW)["order"]
    assert [r["ask"].what for r in order] == ["long and important", "long, due today, minor"]
    assert order[1]["late"] and not order[0]["late"]


def test_unmeasured_asks_are_not_placed_they_are_named():
    p = plan([Ask("no estimate", relation="friend", stake=2), Ask("known", minutes=10, stake=1)], NOW)
    assert [r["ask"].what for r in p["order"]] == ["known"] and [a.what for a in p["unmeasured"]] == ["no estimate"]


def test_obligations_come_first_and_unclear_asks_go_to_listening():
    p = plan([Ask("rent", relation="self", minutes=30, stake=3, floor=True), Ask("quick favour", minutes=1, stake=3),
              Ask("what do they want?", relation="partner", unclear=True)], NOW)
    assert p["order"][0]["ask"].what == "rent" and [a.what for a in p["listen"]] == ["what do they want?"]


def test_a_bot_is_not_a_claimant_until_adopted():
    """Found by trying to break the method (CHAU, 3 Oct): a 10-minute bot ask outranked helping family move."""
    bot = Ask("answer the bot", relation="bot", minutes=10, stake=1)
    p = plan([bot, Ask("help family move", relation="family", minutes=180, stake=3)], NOW)
    assert [r["ask"].what for r in p["order"]] == ["help family move"] and p["bots"] == [bot]
    bot.promised = True
    assert "answer the bot" in [r["ask"].what for r in plan([bot], NOW)["order"]]


def test_being_there_counts():
    assert Ask("x", relation="friend", minutes=30, stake=2, near=True).weight > Ask("x", relation="friend", minutes=30, stake=2).weight


def test_the_example_file_reads_and_plans():
    asks = read(REPO / "examples" / "asks.csv")
    p = plan(asks, NOW)
    assert asks and p["order"] and p["listen"] and p["unmeasured"]


def test_a_file_saved_with_a_byte_order_mark_is_read(tmp_path):
    path = tmp_path / "asks.tsv"
    path.write_text("what\tminutes\tstake\nReturn a call\t10\t1\n", encoding="utf-8-sig")
    assert [a.what for a in read(path)] == ["Return a call"]


@pytest.mark.parametrize("minutes", [None, 0, -5, math.nan, math.inf, -math.inf])
def test_unusable_obligation_duration_keeps_later_finish_times_unknown(minutes):
    asks = [Ask("known obligation", minutes=5, floor=True),
            Ask("estimate needed", minutes=minutes, floor=True, due=NOW.date()),
            Ask("another obligation", minutes=10, floor=True),
            Ask("dated task", minutes=2, stake=1, due=NOW.date()),
            Ask("undated task", minutes=3, stake=1)]
    rows = plan(asks, NOW)["order"]
    assert [r["ask"] for r in rows] == asks
    assert [r["done_by_min"] for r in rows] == [5, None, None, None, None]
    assert [r["late"] for r in rows] == [False, None, False, None, False]


@pytest.mark.parametrize("minutes", [None, 0, -5, math.nan, math.inf, -math.inf])
def test_unusable_task_duration_is_named_as_unmeasured(minutes):
    ask = Ask("estimate needed", minutes=minutes, stake=1)
    p = plan([ask], NOW)
    assert p["order"] == [] and p["unmeasured"] == [ask]


def test_obligation_with_known_duration_needs_no_stake_to_track_time():
    rows = plan([Ask("obligation", minutes=20, floor=True),
                 Ask("dated task", minutes=10, stake=1, due=NOW.date())],
                NOW.replace(hour=23, minute=40))["order"]
    assert [r["done_by_min"] for r in rows] == [20, 30]
    assert rows[1]["late"] is True


def test_cli_names_unknown_finish_times(tmp_path, capsys):
    path = tmp_path / "asks.tsv"
    path.write_text("what\tminutes\tstake\tfloor\tdue\n"
                    "Obligation\tU\t\tyes\t\n"
                    "Next task\t10\t1\t\t2030-01-01\n", encoding="utf-8")
    assert main([str(path)]) == 0
    output = capsys.readouterr().out
    assert "1. Obligation" in output and "2. Next task" in output
    assert output.count("finish time unknown: estimate the obligations' minutes") == 2
    assert "would finish after its due date" not in output


def test_a_finish_past_the_calendars_end_is_late_not_a_crash():
    """9e9 minutes (a typed zero too many) put the finish past year 9999, and the due check raised OverflowError."""
    p = plan([Ask("long", minutes=9e9, stake=3, due=dt.date(2027, 1, 1))], NOW)
    assert p["order"][0]["late"] is True


@pytest.mark.parametrize("mark", ["\t", ",", ";"])
def test_a_sheet_saved_with_tabs_commas_or_semicolons_reads_the_same(tmp_path, mark):
    path = tmp_path / "asks.csv"
    path.write_text(f"What{mark}minutes{mark}stake\nReturn a call{mark}10{mark}1\n", encoding="utf-8")
    assert [(a.what, a.minutes, a.stake) for a in read(path)] == [("Return a call", 10, 1)]


@pytest.mark.parametrize("text, says", [
    ("what\tminutes\nA\t5\nB\tsoon\n", "line 3: minutes says 'soon'"),
    ("what\tstake\nA\t9\n", "line 2: stake says '9'"), ("what\tdue\nA\t10/05/2030\n", "line 2: due says '10/05/2030'"),
    ("task\tminutes\nA\t5\n", "no column named what"), ("what\tminuts\nA\t5\n", "no column is called minuts"), ("", "no column named what")])
def test_a_list_that_cannot_be_read_says_where_and_how_to_fix_it(tmp_path, capsys, text, says):
    path = tmp_path / "asks.tsv"
    path.write_text(text, encoding="utf-8")
    assert main([str(path)]) == 1
    said = capsys.readouterr()
    assert said.err.startswith("U: ") and says in said.err and "Fix:" in said.err and not said.out


def test_a_missing_file_or_a_spreadsheets_own_format_is_one_line(tmp_path, capsys):
    (tmp_path / "asks.xlsx").write_bytes(bytes(range(128, 256)))
    assert main([str(tmp_path / "none.csv")]) == 1 and main([str(tmp_path / "asks.xlsx")]) == 1
    assert capsys.readouterr().err.count("U: ") == 2


def test_each_place_says_where_it_comes_from(capsys):
    assert main([str(REPO / "examples" / "asks.csv")]) == 0
    assert "Help with the move (family: stake 3 + family 3 + promised 1 + in person 1 = 8, over 180 min)" in capsys.readouterr().out


def test_an_unclear_ask_from_a_bot_is_listed_once():
    p = plan([Ask("what?", relation="bot", unclear=True)], NOW)
    assert len(p["listen"]) == 1 and not p["bots"]


def test_the_readme_shows_what_the_example_prints(capsys):
    main([str(REPO / "examples" / "asks.csv")])
    printed = capsys.readouterr().out.splitlines()
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    shown = [line for line in readme.split("```")[3].splitlines() if line.strip()]
    assert len(shown) > 3 and all(line in printed for line in shown), [line for line in shown if line not in printed]
    assert all(f"`{c}`" in readme for c in chuuprioritize.COLUMNS)
