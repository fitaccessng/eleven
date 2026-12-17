import asyncio
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.leagues import city_league, city_league_table
from app.models import Base, League, LeagueParticipant, MatchFixture, Organisation
from app.services.league_service import build_league_table


def test_league_standings_use_results_and_standard_tiebreakers():
    clubs = [
        Organisation(id=1, name='Atlas FC'),
        Organisation(id=2, name='Beacon United'),
        Organisation(id=3, name='Cedar Town'),
    ]
    fixtures = [
        MatchFixture(
            id=1,
            organisation_id=1,
            opponent_name='Beacon United',
            kickoff_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
            status='completed',
            home_score=2,
            away_score=0,
            league_id=7,
        ),
        MatchFixture(
            id=2,
            organisation_id=2,
            opponent_name='Cedar Town',
            kickoff_at=datetime(2030, 1, 8, tzinfo=timezone.utc),
            status='completed',
            home_score=1,
            away_score=0,
            league_id=7,
        ),
        MatchFixture(
            id=3,
            organisation_id=3,
            opponent_name='Atlas FC',
            kickoff_at=datetime(2030, 1, 15, tzinfo=timezone.utc),
            status='completed',
            home_score=4,
            away_score=1,
            league_id=7,
        ),
        MatchFixture(
            id=4,
            organisation_id=1,
            opponent_name='Cedar Town',
            kickoff_at=datetime(2030, 1, 22, tzinfo=timezone.utc),
            status='scheduled',
            home_score=None,
            away_score=None,
            league_id=7,
        ),
    ]

    table = build_league_table(clubs, fixtures)

    assert [row['club'] for row in table] == ['Cedar Town', 'Atlas FC', 'Beacon United']
    assert [(row['played'], row['won'], row['drawn'], row['lost'], row['points']) for row in table] == [
        (2, 1, 0, 1, 3),
        (2, 1, 0, 1, 3),
        (2, 1, 0, 1, 3),
    ]
    assert table[0]['goal_difference'] == 2
    assert table[1]['goal_difference'] == -1
    assert table[2]['goal_difference'] == -1
    assert table[0]['form'] == ['L', 'W']


def test_user_city_league_table_uses_admin_league_match_results():
    async def exercise():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                home = Organisation(name='South FC', city='Metro', country='Exampleland')
                away = Organisation(name='West FC', city='Metro', country='Exampleland')
                unassigned = Organisation(name='Unassigned FC', city='Metro', country='Exampleland')
                league = League(
                    name='Metro Division',
                    city='Metro',
                    country='Exampleland',
                    season='Season 1',
                    status='active',
                    created_at=datetime(2030, 1, 1, tzinfo=timezone.utc),
                )
                unrelated_newer_league = League(
                    name='Newer Unassigned League',
                    city='Metro',
                    country='Exampleland',
                    season='Season 2',
                    status='active',
                    created_at=datetime(2031, 1, 1, tzinfo=timezone.utc),
                )
                db.add_all([home, away, unassigned, league, unrelated_newer_league])
                await db.flush()
                db.add(
                    MatchFixture(
                        organisation_id=home.id,
                        opponent_name=away.name,
                        kickoff_at=datetime(2030, 1, 2, tzinfo=timezone.utc),
                        home_score=3,
                        away_score=1,
                        league_id=league.id,
                        status='completed',
                    )
                )
                db.add_all([
                    LeagueParticipant(league_id=league.id, organisation_id=home.id),
                    LeagueParticipant(league_id=league.id, organisation_id=away.id),
                ])
                await db.commit()

                table = await city_league_table(
                    db,
                    {'organisation_id': home.id},
                )
                city_data = await city_league(db, {'organisation_id': home.id})

                assert table['league_name'] == 'Metro Division'
                assert table['standings_basis'] == 'match_results'
                assert table['clubs'][0]['name'] == 'South FC'
                assert table['clubs'][0]['points'] == 3
                assert table['clubs'][1]['points'] == 0
                assert {club['name'] for club in city_data['clubs']} == {'South FC', 'West FC'}
        finally:
            await engine.dispose()

    asyncio.run(exercise())
