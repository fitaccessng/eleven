import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.system import (
    admin_league_standings,
    create_admin_league,
    create_admin_match,
    delete_admin_match,
    record_admin_match_result,
)
from app.models import Base, MatchFixture, Organisation


def test_admin_league_fixture_result_updates_official_standings():
    async def exercise():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                home = Organisation(
                    name='Harbor Athletic',
                    city='Port City',
                    country='Exampleland',
                )
                away = Organisation(
                    name='Riverside FC',
                    city='Port City',
                    country='Exampleland',
                )
                outside = Organisation(
                    name='Hilltop FC',
                    city='Other City',
                    country='Exampleland',
                )
                more_clubs = [
                    Organisation(name=f'Port City Club {index}', city='Port City', country='Exampleland')
                    for index in range(23)
                ]
                db.add_all([home, away, outside, *more_clubs])
                await db.commit()
                await db.refresh(home)
                await db.refresh(away)
                await db.refresh(outside)
                for club in more_clubs:
                    await db.refresh(club)
                clubs = [home, away, *more_clubs]

                identity = {'subject': 'admin-1'}
                league = await create_admin_league(
                    {
                        'name': 'Port City Division',
                        'city': 'Port City',
                        'country': 'Exampleland',
                        'season': 'Season 1',
                        'organisation_ids': [club.id for club in clubs],
                        'season_starts_at': (datetime.now(timezone.utc) + timedelta(days=1)).isoformat(),
                    },
                    db,
                    identity,
                )
                assert league['clubs_enrolled'] == 25
                assert league['fixtures_generated'] == 75
                assert league['season_days'] == 7
                assert league['fixtures_total'] == 75
                assert league['home_fixtures_per_club'] == 3
                assert league['away_matches_per_club'] == 3
                assert league['season_ends_at'] > league['season_starts_at']
                season_fixtures = (
                    await db.execute(
                        select(MatchFixture).where(
                            MatchFixture.league_id == league['id']
                        )
                    )
                ).scalars().all()
                assert len(season_fixtures) == 75

                editable_fixture = next(
                    fixture
                    for fixture in season_fixtures
                    if fixture.organisation_id == home.id
                    and fixture.opponent_name == away.name
                )
                await delete_admin_match(editable_fixture.id, db, identity)
                fixture = await create_admin_match(
                    {
                        'league_id': league['id'],
                        'organisation_id': home.id,
                        'opponent_organisation_id': away.id,
                        'kickoff_at': (
                            editable_fixture.kickoff_at.replace(tzinfo=timezone.utc)
                        ).isoformat(),
                    },
                    db,
                    identity,
                )

                await record_admin_match_result(
                    fixture['id'],
                    {'home_score': 2, 'away_score': 1},
                    db,
                    identity,
                )
                table = await admin_league_standings(league['id'], db, identity)

                assert table['status'] == 'live'
                standing_by_name = {row['club']: row for row in table['standings']}
                assert standing_by_name['Harbor Athletic']['points'] == 3
                assert standing_by_name['Harbor Athletic']['goal_difference'] == 1
                assert standing_by_name['Riverside FC']['points'] == 0

                with pytest.raises(HTTPException) as error:
                    await create_admin_match(
                        {
                            'league_id': league['id'],
                            'organisation_id': home.id,
                            'opponent_organisation_id': outside.id,
                            'kickoff_at': (
                                datetime.now(timezone.utc) + timedelta(days=2)
                            ).isoformat(),
                        },
                        db,
                        identity,
                    )
                assert error.value.status_code == 422
        finally:
            await engine.dispose()

    asyncio.run(exercise())


def test_generated_league_schedule_has_seventy_five_fixtures_over_seven_rounds():
    async def exercise():
        from app.services.league_service import generate_season_schedule

        clubs = [
                Organisation(
                    id=index + 1,
                    name=f'Club {index + 1}',
                    city='Metro',
                    country='Exampleland',
                )
                for index in range(25)
            ]
        schedule = generate_season_schedule(
                clubs,
                league_id=4,
                starts_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
            )
        assert len(schedule) == 75
        assert len({fixture['kickoff_at'] for fixture in schedule}) == 7

        for club in clubs:
            hosted = [
                    fixture for fixture in schedule
                    if fixture['organisation_id'] == club.id
                ]
            away = [
                    fixture for fixture in schedule
                    if fixture['opponent_name'] == club.name
                ]
            assert len(hosted) == 3
            assert len(away) == 3
            assert all(
                    fixture['opponent_name'] != club.name
                    for fixture in hosted
            )

        teams_by_round = {}
        for fixture in schedule:
            round_start = fixture['kickoff_at']
            home_id = fixture['organisation_id']
            away_id = fixture['opponent_organisation_id']
            teams = teams_by_round.setdefault(round_start, set())
            assert home_id not in teams
            assert away_id not in teams
            teams.update((home_id, away_id))

    asyncio.run(exercise())
