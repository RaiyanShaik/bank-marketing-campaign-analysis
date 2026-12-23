"""Recount the published numbers from the raw file, then look for them in the published pages.

Nothing here uses the database, the SQL, the project's Python or its result files. Two project
rules are reused, so these tests check the counting and not the rules themselves: a new year
starts when the month number falls, and the calling rule ranks history first, then mobile.
"""

import csv
from collections import defaultdict
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/additional/bank-additional/bank-additional-full.csv"
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
HISTORY = {"success": "Recent subscriber", "nonexistent": "New person", "failure": "Past refusal"}
CHANNEL = {"cellular": "Mobile", "telephone": "Landline"}


def page(name: str) -> str:
    return (ROOT / name).read_text()


README, CASE, CARD, GUIDE = (page(name) for name in (
    "README.md", "docs/CASE_STUDY.md", "docs/model_card.md", "tableau/README.md"))


def read_raw() -> list[dict]:
    rows, year, last = [], 2008, 0
    with RAW.open(newline="") as file:
        for row in csv.DictReader(file, delimiter=";"):
            month = MONTHS.index(row["month"]) + 1
            year += month < last
            last = month
            rows.append(row | {
                "year": year, "month": (year, month), "yes": int(row["y"] == "yes"),
                "calls": int(row["campaign"]), "age": int(row["age"]),
                "days": int(row["pdays"])})
    return rows


ROWS = read_raw()
TEST = ROWS[len(ROWS) * 7 // 10:]
GROUP = {name: [r for r in ROWS if r["poutcome"] == name] for name in HISTORY}


def total(rows, column="yes"):
    return sum(r[column] for r in rows)


def percent(rows):
    return 100 * total(rows) / len(rows)


def per_yes(rows):
    return total(rows, "calls") / total(rows)


def in_year(rows, year):
    return [r for r in rows if r["year"] == year]


def same_month_odds(rows, first, second):
    """Mantel-Haenszel odds ratio across months, from the four counts in each month."""
    months = defaultdict(lambda: [0, 0, 0, 0])
    for r in rows:
        if first(r) or second(r):
            months[r["month"]][(0 if first(r) else 2) + 1 - r["yes"]] += 1
    return (sum(a * d / (a + b + c + d) for a, b, c, d in months.values())
            / sum(b * c / (a + b + c + d) for a, b, c, d in months.values()))


def called(rows, share, ranked=True):
    """Subscribers and calls when each month's list is called down to `share`, level by level."""
    order = {"success": 0, "nonexistent": 2, "failure": 4}
    months = defaultdict(lambda: defaultdict(list))
    for r in rows:
        level = order[r["poutcome"]] + (r["contact"] == "telephone") if ranked else 0
        months[r["month"]][level].append(r)
    found = calls = 0
    for levels in months.values():
        room = share * sum(map(len, levels.values()))
        for level in sorted(levels):
            part = min(1, max(0, room / len(levels[level])))
            found += part * total(levels[level])
            calls += part * total(levels[level], "calls")
            room -= len(levels[level])
    return found, calls


def per_100(rows, low, high):
    """Subscriptions per 100 calls on call numbers low to high. A yes comes on the last call."""
    calls = sum(max(0, min(r["calls"], high) - low + 1) for r in rows)
    return 100 * total([r for r in rows if low <= r["calls"] <= high]) / calls


def test_totals():
    calls, won = total(ROWS, "calls"), total(ROWS)
    assert f"{calls:,} calls and won {won:,} subscriptions" in README
    assert f"{len(ROWS):,} records took {calls:,} calls and won {won:,} subscriptions" in CASE
    assert (f"| All | {len(ROWS):,} | {won:,} | {percent(ROWS):.1f}% | {calls:,} "
            f"| {per_yes(ROWS):.1f} |") in GUIDE


@pytest.mark.parametrize("year, label", [
    (2008, "2008 (from May)"), (2009, "2009"), (2010, "2010 (to November)")])
def test_years(year, label):
    rows = in_year(ROWS, year)
    line = (f"| {total(rows, 'calls'):,} | {total(rows):,} | {percent(rows):.1f}% "
            f"| {per_yes(rows):.1f} |")
    assert f"| {label} {line}" in CASE
    assert (f"| {year} | {len(rows):,} | {total(rows):,} | {percent(rows):.1f}% "
            f"| {total(rows, 'calls'):,} | {per_yes(rows):.1f} |") in GUIDE


def test_recent_subscribers_is_the_right_name():
    """Every person who said yes before was last contacted within 27 days, so "past" is too broad."""
    recent = GROUP["success"]
    assert max(r["days"] for r in recent) == 27
    assert "within the past 27 days" in README and "within the past 27 days" in CASE
    assert (f"{100 * len(recent) / len(ROWS):.1f}% of records and "
            f"{100 * total(recent) / total(ROWS):.1f}% of subscriptions") in CASE
    assert all("past subscriber" not in text.lower() for text in (README, CARD, GUIDE))


def test_history_with_the_bank():
    new = lambda r: r["poutcome"] == "nonexistent"
    recent = same_month_odds(ROWS, lambda r: r["poutcome"] == "success", new)
    refusal = same_month_odds(ROWS, lambda r: r["poutcome"] == "failure", new)
    mobile = same_month_odds(ROWS, lambda r: r["contact"] == "cellular",
                             lambda r: r["contact"] == "telephone")
    assert f"had {recent:.1f} times the odds" in README and f"had {recent:.1f} times" in CASE
    assert f"had {refusal:.2f} times the odds" in CASE
    assert f"twice the odds of landline ({mobile:.2f})" in CASE
    assert (f"said yes recently against new people {recent:.2f}, mobile against landline {mobile:.2f}, "
            f"said no before against new people {refusal:.2f}") in GUIDE
    for name, label in (("success", "Said yes recently"), ("nonexistent", "New people"),
                        ("failure", "Said no before")):
        rows = in_year(GROUP[name], 2010)
        assert (f"| {label} | {len(rows):,} | {total(rows):,} | {percent(rows):.0f}% "
                f"| {per_yes(rows):.1f} |") in GUIDE
    rates = [percent(in_year(GROUP[name], 2010)) for name in ("success", "nonexistent")]
    assert "In 2010, {:.0f}% of them said yes, against {:.0f}% of new people".format(*rates) in CASE
    assert (f"({percent(GROUP['failure']):.1f}% against "
            f"{percent(GROUP['nonexistent']):.1f}%)") in CASE


def test_age_and_job_beside_everyone_called_in_the_same_months():
    months = defaultdict(list)
    for r in ROWS:
        months[r["month"]].append(r)
    average = {month: percent(rows) for month, rows in months.items()}
    groups = {
        "aged 65 and over": [r for r in ROWS if r["age"] >= 65],
        "Students": [r for r in ROWS if r["job"] == "student"],
        "retired people": [r for r in ROWS if r["job"] == "retired"]}
    usual = {name: sum(average[r["month"]] for r in rows) / len(rows)
             for name, rows in groups.items()}
    for name, rows in groups.items():
        assert percent(rows) / usual[name] == pytest.approx(1.12, abs=0.005)
        assert f"{name.lower()} ({percent(rows):.1f}%)" in CASE.lower()
    oldest = groups["aged 65 and over"]
    assert f"{percent(oldest):.0f}% of people aged 65 and over said yes" in README
    assert f"{usual['aged 65 and over']:.0f}% of everyone said yes on average" in README
    assert f"{usual['aged 65 and over']:.1f}% of everyone said yes on average" in CASE
    middle = percent([r for r in ROWS if 35 <= r["age"] <= 54])
    assert f"against {middle:.0f}% of people aged 35 to 54" in README
    assert "over-65" not in (README + CASE).lower()  # 44 of the 663 are exactly 65


@pytest.mark.parametrize("share", [0.2, 0.3, 0.5])
def test_the_calling_rule(share):
    won, calls = called(TEST, share)
    chance = share * total(TEST)
    found = 100 * won / total(TEST)
    assert f"| {found:.1f}% | {100 - found:.1f}% |" in CASE  # found, missed
    (row,) = [line for line in GUIDE.splitlines() if line.startswith(f"| {share:.0%} |")]
    cells = [cell.strip() for cell in row.strip("|").split("|")]  # share, rule, model, random, calls
    assert [cells[1], cells[3], cells[4]] == [f"{won:,.0f}", f"{chance:,.0f}", f"{calls / won:.1f}"]
    assert abs((won - chance) - (round(won) - round(chance))) < 1  # both sides are rounded


def test_the_rule_in_words():
    won, calls = called(TEST, 0.3)
    assert len({r["month"] for r in TEST}) == 18
    assert f"**{100 * won / total(TEST):.1f}%** of subscribers in this order" in README
    assert f"took {calls / won:.1f} calls per subscription, against {per_yes(TEST):.1f}" in CASE
    late = in_year(ROWS, 2010)
    share = 100 * called(late, 0.3)[0] / total(late)
    assert f"the suggested order found {share:.1f}% of subscribers in the top 30%" in CASE
    rest = [r for r in TEST if r["poutcome"] != "success"]
    assert f"still found {100 * called(rest, 0.3)[0] / total(rest):.1f}% at the top 30%" in CASE
    for month in {r["month"] for r in rest}:
        part = [r for r in rest if r["month"] == month]
        assert called(part, 0.3)[0] > 0.3 * total(part)


def test_the_last_part_of_the_list():
    won, calls = called(TEST, 0.6)
    last_calls = 100 * (1 - calls / total(TEST, "calls"))
    last_won = 100 * (1 - won / total(TEST))
    assert f"took {last_calls:.0f}% of the calls and brought {last_won:.0f}%" in README
    assert f"took {last_calls:.0f}% of the calls and brought {last_won:.0f}%" in CASE
    each = (total(TEST, "calls") - calls) / (total(TEST) - won)
    assert f"about {each:.0f} calls per subscription, against {calls / won:.0f}" in CASE


def test_repeat_calls():
    late = [r for r in GROUP["success"] if r["year"] > 2008]
    new = [r for r in GROUP["nonexistent"] if r["year"] > 2008]
    first, again = per_100(late, 1, 1), per_100(late, 2, 3)
    assert f"In 2009 and 2010, their second and third calls brought {again:.1f}" in README
    assert f"against {first:.1f} for their first" in README
    assert f"brought {again:.1f} subscriptions per 100 calls" in CASE
    assert f"first call brought {first:.1f}, and a first call to a new person {per_100(new, 1, 1):.1f}" in CASE
    assert f"Calls after the tenth brought {per_100(ROWS, 11, 999):.1f}" in CASE


def test_dashboard_files_match_the_raw_file():
    """The two files behind most charts, recounted line by line."""
    counts, tries = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0])
    for r in ROWS:
        cell = counts["{}-{:02}-01".format(*r["month"]), HISTORY[r["poutcome"]], CHANNEL[r["contact"]]]
        for place, value in enumerate((1, r["calls"], r["yes"])):
            cell[place] += value
        for number in range(1, r["calls"] + 1):
            cell = tries[str(r["year"]), HISTORY[r["poutcome"]], str(number) if number < 4 else "4 or more"]
            cell[0] += 1
            cell[1] += r["yes"] and number == r["calls"]

    def saved(name):
        with (ROOT / f"tableau/exports/{name}.csv").open(newline="") as file:
            return list(csv.DictReader(file))

    assert dict(counts) == {
        (r["period"], r["history"], r["channel"]): [
            int(r["records"]), int(r["calls"]), int(r["subscriptions"])]
        for r in saved("campaign_monthly")}
    assert dict(tries) == {
        (r["year"], r["history"], r["call_number"]): [int(r["calls"]), int(r["subscriptions"])]
        for r in saved("repeat_calls")}


def test_model_periods():
    train = ROWS[:-len(TEST)]
    assert f"| {len(train):,} | May 2008 to April 2009 | {percent(train):.1f}% |" in CARD
    assert f"| {len(TEST):,} | April 2009 to November 2010 | {percent(TEST):.1f}% |" in CARD
    assert (train[0]["month"], train[-1]["month"]) == ((2008, 5), (2009, 4))
    assert (TEST[0]["month"], TEST[-1]["month"]) == ((2009, 4), (2010, 11))
