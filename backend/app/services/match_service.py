import asyncio
import logging
import math
import random
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.engines.player_engine.performance import MatchContext
from app.engines.player_engine.performance_calculator import PerformanceCalculator
from app.models import (
    MatchFixture,
    MatchPlayerStat,
    Organisation,
    Player,
    PlayerCareer,
    PlayerDevelopment,
    SquadPlan,
)

logger = logging.getLogger(__name__)


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


async def fixture_readiness(db: AsyncSession, fixture: MatchFixture) -> dict:
    """Return preparation status without mutating a club's saved squad plan."""
    clubs = [fixture.organisation_id]
    if fixture.opponent_organisation_id:
        clubs.append(fixture.opponent_organisation_id)
    plans = {
        plan.organisation_id: plan
        for plan in (
            await db.execute(select(SquadPlan).where(SquadPlan.organisation_id.in_(clubs)))
        ).scalars()
    }
    result = {}
    for club_id in clubs:
        plan = plans.get(club_id)
        starting = plan.starting_player_ids if plan else []
        eligible = []
        if starting:
            eligible = list(
                (
                    await db.execute(
                        select(Player.id)
                        .outerjoin(PlayerDevelopment, PlayerDevelopment.player_id == Player.id)
                        .where(
                            Player.id.in_(starting),
                            Player.organisation_id == club_id,
                            (PlayerDevelopment.injury_days_remaining.is_(None))
                            | (PlayerDevelopment.injury_days_remaining <= 0),
                            (PlayerDevelopment.return_to_match.is_(None))
                            | (PlayerDevelopment.return_to_match.is_(True)),
                        )
                    )
                ).scalars().all()
            )
        valid = len(eligible) >= 11 and len(starting) == len(set(starting))
        result[str(club_id)] = {
            "ready": valid,
            "starting_players": len(starting),
            "formation": plan.formation if plan else None,
            "tactic": plan.tactic if plan else None,
        }
    all_ready = all(item["ready"] for item in result.values())
    return {
        "state": "ready" if fixture.status == "scheduled" and all_ready else fixture.status,
        "clubs": result,
        "ready": all_ready,
    }


async def simulate_fixture(db: AsyncSession, fixture_id: int) -> MatchFixture | None:
    """Simulate and persist one fixture once; all random choices derive from its ID."""
    fixture = await db.scalar(
        select(MatchFixture)
        .where(MatchFixture.id == fixture_id)
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if fixture is None or fixture.status == "completed":
        return fixture
    if fixture.status not in {"scheduled", "ready"}:
        return fixture
    claimed = await db.execute(
        update(MatchFixture)
        .where(
            MatchFixture.id == fixture_id,
            MatchFixture.status.in_(("scheduled", "ready")),
        )
        .values(status="live")
    )
    if claimed.rowcount != 1:
        await db.refresh(fixture)
        return fixture
    fixture.status = "live"
    await db.flush()

    home = await db.get(Organisation, fixture.organisation_id)
    away_id = fixture.opponent_organisation_id
    away = await db.get(Organisation, away_id) if away_id else None
    if home is None or away is None:
        # Legacy friendlies have no persistent opponent identity; they remain
        # manually playable but cannot produce player/team records for both sides.
        fixture.status = "scheduled"
        return fixture

    club_ids = [home.id, away.id]
    players = list(
        (
            await db.execute(
                select(Player)
                .options(
                    selectinload(Player.attributes),
                    selectinload(Player.development),
                    selectinload(Player.career),
                    selectinload(Player.positions),
                )
                .where(Player.organisation_id.in_(club_ids))
                .order_by(Player.id)
            )
        ).scalars().all()
    )
    plans = {
        plan.organisation_id: plan
        for plan in (
            await db.execute(select(SquadPlan).where(SquadPlan.organisation_id.in_(club_ids)))
        ).scalars()
    }
    by_club: dict[int, list[Player]] = {home.id: [], away.id: []}
    for club_id in club_ids:
        candidates = [player for player in players if player.organisation_id == club_id]
        plan = plans.get(club_id)
        selected = plan.starting_player_ids if plan and plan.starting_player_ids else []
        chosen = [player for player in candidates if player.id in selected]
        if not chosen:
            chosen = sorted(candidates, key=lambda p: (-p.current_ability, p.id))[:11]
        chosen = [
            player for player in chosen
            if not player.development
            or (
                player.development.injury_days_remaining <= 0
                and player.development.return_to_match
            )
        ][:11]
        by_club[club_id] = chosen

    def strength(club_id: int) -> float:
        lineup = by_club[club_id]
        return sum(
            (player.current_ability / 100)
            * ((player.development.fitness if player.development else 100) / 100)
            for player in lineup
        ) / max(1, len(lineup))

    tactic_values = {
        "attacking": 3,
        "counter": 2,
        "possession": 2,
        "defensive": -1,
        "balanced": 0,
    }

    def tactic_bonus(club_id: int) -> int:
        plan = plans.get(club_id)
        return tactic_values.get((plan.tactic if plan else "balanced").casefold(), 0)

    rng = random.Random(f"elevenquest-fixture:{fixture.id}")
    home_strength, away_strength = strength(home.id), strength(away.id)
    strength_total = max(0.1, home_strength + away_strength)
    home_rate = max(0.25, min(
        3.2,
        1.15 + (home_strength - away_strength) * 2.8 + 0.18 + tactic_bonus(home.id) * 0.035,
    ))
    away_rate = max(0.2, min(
        2.8,
        1.05 + (away_strength - home_strength) * 2.8 + tactic_bonus(away.id) * 0.035,
    ))

    def goals(rate: float) -> int:
        # Bounded deterministic Poisson-style sampling.
        value, probability, threshold = 0, 1.0, math.exp(-rate)
        while probability > threshold and value < 6:
            value += 1
            probability *= rng.random()
        return max(0, min(5, value - 1))

    home_goals, away_goals = goals(home_rate), goals(away_rate)
    event_list: list[dict] = []
    stats: dict[int, dict] = {}
    performance_calculator = PerformanceCalculator()
    for club_id in club_ids:
        for player in by_club[club_id]:
            ability = max(1, min(99, player.current_ability))
            stored_attributes = player.attributes
            attributes = {
                name: getattr(stored_attributes, name, ability)
                for name in (
                    "passing", "shooting", "dribbling", "defending",
                    "physicality", "pace", "stamina", "strength",
                    "vision", "composure", "first_touch", "heading",
                    "goalkeeping", "goalkeeping_handling", "goalkeeping_reflexes",
                )
            }
            position_row = next(
                (position for position in player.positions if position.is_primary),
                player.positions[0] if player.positions else None,
            )
            development = player.development
            performance = performance_calculator.calculate(
                attributes=attributes,
                position=position_row.position if position_row else "MF",
                fitness=development.fitness if development else 100,
                morale=development.morale if development else 50,
                form=development.form if development else 50,
                context=MatchContext(
                    tactical_bonus=tactic_bonus(club_id),
                    opponent_strength=round(
                        (away_strength if club_id == home.id else home_strength) * 100
                    ),
                    team_chemistry=55,
                ),
                seed=fixture.id * 10_000 + player.id,
            )
            stats[player.id] = {
                "player_id": player.id,
                "organisation_id": club_id,
                "minutes": 90,
                "goals": 0,
                "assists": 0,
                "rating": round(performance.match_rating, 2),
                "details": {
                    "pass_accuracy": performance.pass_accuracy,
                    "tackles": performance.tackles,
                    "interceptions": performance.interceptions,
                    "saves": performance.saves,
                    "chances_created": performance.chances_created,
                    "distance_covered_km": performance.distance_covered_km,
                },
            }
    for club_id, count in ((home.id, home_goals), (away.id, away_goals)):
        lineup = by_club[club_id]
        for _ in range(count):
            minute = rng.randint(1, 90)
            scorer = rng.choice(lineup) if lineup else None
            assist_candidates = [player for player in lineup if scorer and player.id != scorer.id]
            assister = rng.choice(assist_candidates) if assist_candidates and rng.random() < 0.72 else None
            if scorer:
                stats[scorer.id]["goals"] += 1
                stats[scorer.id]["rating"] = round(stats[scorer.id]["rating"] + 0.45, 2)
            if assister:
                stats[assister.id]["assists"] += 1
                stats[assister.id]["rating"] = round(stats[assister.id]["rating"] + 0.2, 2)
            event_list.append({
                "minute": minute,
                "type": "goal",
                "club_id": club_id,
                "player_id": scorer.id if scorer else None,
                "assist_player_id": assister.id if assister else None,
            })

    fixture.home_score, fixture.away_score = home_goals, away_goals
    fixture.events = sorted(event_list, key=lambda event: event["minute"])
    fixture.team_stats = {
        "home": {"possession": round(45 + 10 * home_strength / strength_total, 1), "shots": home_goals + rng.randint(2, 8)},
        "away": {"possession": round(45 + 10 * away_strength / strength_total, 1), "shots": away_goals + rng.randint(2, 8)},
    }
    for player in players:
        stat = stats.get(player.id)
        if stat is None:
            continue
        db.add(MatchPlayerStat(fixture_id=fixture.id, **stat))
        career = player.career
        if career is None:
            career = await db.scalar(select(PlayerCareer).where(PlayerCareer.player_id == player.id))
        if career is None:
            career = PlayerCareer(player_id=player.id)
            db.add(career)
        career.appearances = (career.appearances or 0) + 1
        career.goals = (career.goals or 0) + stat["goals"]
        career.assists = (career.assists or 0) + stat["assists"]
        development = player.development
        if development is None:
            development = await db.scalar(select(PlayerDevelopment).where(PlayerDevelopment.player_id == player.id))
        if development is None:
            development = PlayerDevelopment(player_id=player.id)
            db.add(development)
        development.fatigue = min(100, (development.fatigue or 0) + 18)
        development.fitness = max(0, (development.fitness or 100) - 8)
        development.form = max(0, min(100, round((development.form or 50) * 0.8 + stat["rating"] * 10 * 0.2)))
        development.morale = max(0, min(100, (development.morale or 50) + (3 if home_goals > away_goals else -2 if home_goals < away_goals else 1)))
    fixture.status = "completed"
    await db.flush()
    return fixture


async def run_due_fixtures(session_factory, *, clock=None) -> int:
    """Scheduled background-worker tick, safe to retry for each due fixture."""
    now = _utc(clock or datetime.now(timezone.utc))
    async with session_factory() as db:
        preparing = list(
            (
                await db.execute(
                    select(MatchFixture).where(
                        MatchFixture.status == "scheduled",
                        MatchFixture.kickoff_at > now,
                        MatchFixture.kickoff_at <= now + timedelta(days=1),
                        MatchFixture.opponent_organisation_id.is_not(None),
                    )
                )
            ).scalars().all()
        )
        for fixture in preparing:
            if (await fixture_readiness(db, fixture))["ready"]:
                fixture.status = "ready"
        ids = list(
            (
                await db.execute(
                    select(MatchFixture.id).where(
                        MatchFixture.status.in_(("scheduled", "ready")),
                        MatchFixture.kickoff_at <= now,
                        MatchFixture.opponent_organisation_id.is_not(None),
                    ).order_by(MatchFixture.kickoff_at, MatchFixture.id)
                )
            ).scalars().all()
        )
        for fixture_id in ids:
            await simulate_fixture(db, fixture_id)
        await db.commit()
        return len(ids)


async def match_scheduler(session_factory) -> None:
    while True:
        try:
            await run_due_fixtures(session_factory)
        except Exception:
            # Keep the worker alive; subsequent ticks retry any uncommitted fixture.
            logger.exception("Match scheduler tick failed")
        await asyncio.sleep(15)
