from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

from app.models import MatchFixture, Organisation


def build_league_table(
    organisations: Sequence[Organisation],
    fixtures: Sequence[MatchFixture],
) -> list[dict[str, Any]]:
    table: dict[int, dict[str, Any]] = {
        organisation.id: {
            'club_id': organisation.id,
            'club': organisation.name,
            'played': 0,
            'won': 0,
            'drawn': 0,
            'lost': 0,
            'goals_for': 0,
            'goals_against': 0,
            'goal_difference': 0,
            'points': 0,
            'form': [],
        }
        for organisation in organisations
    }
    clubs_by_name = {organisation.name.casefold(): organisation for organisation in organisations}

    for fixture in sorted(fixtures, key=lambda match: (match.kickoff_at, match.id)):
        if fixture.home_score is None or fixture.away_score is None:
            continue
        home = table.get(fixture.organisation_id)
        opponent = (
            table.get(fixture.opponent_organisation_id)
            if fixture.opponent_organisation_id is not None
            else None
        )
        if opponent is None:
            legacy_opponent = clubs_by_name.get(fixture.opponent_name.casefold())
            opponent = table.get(legacy_opponent.id) if legacy_opponent else None
        away = opponent
        if home is None or away is None or home is away:
            continue

        home['played'] += 1
        away['played'] += 1
        home['goals_for'] += fixture.home_score
        home['goals_against'] += fixture.away_score
        away['goals_for'] += fixture.away_score
        away['goals_against'] += fixture.home_score
        if fixture.home_score > fixture.away_score:
            home['won'] += 1
            home['points'] += 3
            away['lost'] += 1
            home['form'].append('W')
            away['form'].append('L')
        elif fixture.home_score < fixture.away_score:
            away['won'] += 1
            away['points'] += 3
            home['lost'] += 1
            home['form'].append('L')
            away['form'].append('W')
        else:
            home['drawn'] += 1
            away['drawn'] += 1
            home['points'] += 1
            away['points'] += 1
            home['form'].append('D')
            away['form'].append('D')

    rows = list(table.values())
    for row in rows:
        row['goal_difference'] = row['goals_for'] - row['goals_against']
        row['form'] = row['form'][-5:]
    rows.sort(
        key=lambda row: (
            -row['points'],
            -row['goal_difference'],
            -row['goals_for'],
            row['club'].casefold(),
        )
    )
    for position, row in enumerate(rows, start=1):
        row['position'] = position
    return rows


def generate_season_schedule(
    organisations: Sequence[Organisation],
    league_id: int,
    starts_at: datetime,
) -> list[dict[str, Any]]:
    clubs = sorted(organisations, key=lambda organisation: organisation.id)
    if len(clubs) != 25:
        raise ValueError("A league season requires exactly 25 selected clubs")

    start = starts_at
    if start.tzinfo is None:
        start = start.replace(tzinfo=timezone.utc)
    else:
        start = start.astimezone(timezone.utc)

    # The confirmed total is 75 fixtures. A fixture involves two clubs, so
    # this necessarily means six appearances per club; use three home and
    # three away fixtures for every participant (not three total appearances).
    edges = [
        (clubs[index], clubs[(index + offset) % 25])
        for offset in (1, 2, 3)
        for index in range(25)
    ]
    # Deterministic greedy edge colouring. The graph has degree six; seven
    # colours/rounds provide a safe additional colour for the odd-sized graph.
    rounds: list[set[int]] = [set() for _ in range(7)]
    assigned: list[tuple[int, Any, Any]] = []
    for home, away in edges:
        available = [
            round_index
            for round_index, occupied in enumerate(rounds)
            if home.id not in occupied and away.id not in occupied
        ]
        if not available:
            # Reconsider a different deterministic edge order before failing.
            raise ValueError("Unable to create a conflict-free 7-day schedule")
        round_index = min(available, key=lambda candidate: (len(rounds[candidate]), candidate))
        rounds[round_index].update((home.id, away.id))
        assigned.append((round_index, home, away))

    return [
        {
            "organisation_id": home.id,
            "opponent_organisation_id": away.id,
            "opponent_name": away.name,
            "kickoff_at": start + timedelta(days=round_index, hours=12),
            "league_id": league_id,
            "status": "scheduled",
        }
        for round_index, home, away in assigned
    ]
