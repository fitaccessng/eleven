import json
from uuid import uuid4
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy import func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import require_admin_role
from app.db.session import SessionLocal, get_db
from app.engines.player_engine.player_images import pollinations_api_configured
from app.models import Organisation, Player, PlayerHistory, ScoutingWindow, User, AdminAuditLog, OrganisationTransaction, MatchFixture, MatchPlayerStat, AuthSession, ScoutingWatchlist, TransferWindow, League, LeagueParticipant, EngineBatchJob
from app.engines.player_engine.valuation import calculate_market_value, development_trajectory
from app.services.league_service import build_league_table, generate_season_schedule
from app.services.player_engine_service import PlayerEngineService
from app.services.match_service import fixture_readiness
from app.services.player_population_service import (
    PlayerPopulationService,
    begin_portrait_generation,
    generate_missing_player_portraits,
)

router = APIRouter()


def _utc_datetime(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


@router.get('/health')
async def health():
    return {'status': 'ok', 'app': 'ELEVENQUEST'}


@router.get('/admin/overview')
async def admin_overview(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    user_count = await db.scalar(select(func.count()).select_from(User)) or 0
    organisation_count = await db.scalar(select(func.count()).select_from(Organisation)) or 0
    player_count = await db.scalar(select(func.count()).select_from(Player)) or 0
    population = await PlayerPopulationService(db).portrait_generation_status()
    windows = (await db.execute(select(ScoutingWindow).order_by(ScoutingWindow.starts_at))).scalars().all()
    return {
        'identity': {
            'subject': identity['subject'],
            'role': identity['role'],
        },
        'counts': {
            'users': user_count,
            'organisations': organisation_count,
            'players': player_count,
        },
        'portrait_generation': population,
        'scouting_windows': [
            {
                'id': window.id,
                'starts_at': window.starts_at,
                'ends_at': window.ends_at,
                'created_by': window.created_by,
            }
            for window in windows
        ],
    }


@router.post('/admin/portraits/generate-missing', status_code=202)
async def admin_generate_missing_portraits(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    if not pollinations_api_configured():
        raise HTTPException(
            status_code=503,
            detail='Configure POLLINATIONS_API_KEY on the backend host before generating player images',
        )
    if not begin_portrait_generation('batch'):
        raise HTTPException(status_code=409, detail='A portrait generation job is already running')
    import asyncio
    asyncio.create_task(generate_missing_player_portraits(1000))
    return {'status': 'accepted', 'limit': 1000}


@router.get('/admin/portraits/status')
async def admin_portrait_status(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    return await PlayerPopulationService(db).portrait_generation_status()


@router.get('/admin/users')
async def admin_users(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    result = await db.execute(
        select(User, Organisation)
        .outerjoin(Organisation, Organisation.id == User.organisation_id)
        .order_by(User.id)
    )
    users = result.all()
    session_counts = dict(
        (
            await db.execute(
                select(AuthSession.user_id, func.count(AuthSession.id))
                .group_by(AuthSession.user_id)
            )
        ).all()
    )
    watchlist_counts = dict(
        (
            await db.execute(
                select(ScoutingWatchlist.user_subject, func.count(ScoutingWatchlist.id))
                .group_by(ScoutingWatchlist.user_subject)
            )
        ).all()
    )
    roster_counts = dict(
        (
            await db.execute(
                select(Player.organisation_id, func.count(Player.id))
                .group_by(Player.organisation_id)
            )
        ).all()
    )
    return [
        {
            'id': user.id,
            'subject': user.subject,
            'email': user.email,
            'role': user.role,
            'preferred_currency': user.preferred_currency,
            'organisation_id': user.organisation_id,
            'organisation_name': organisation.name if organisation else None,
            'organisation_city': organisation.city if organisation else None,
            'organisation_country': organisation.country if organisation else None,
            'roster_count': roster_counts.get(user.organisation_id, 0),
            'watchlist_count': watchlist_counts.get(user.subject, 0),
            'session_count': session_counts.get(user.id, 0),
        }
        for user, organisation in users
    ]


@router.get('/admin/users/{user_id}')
async def admin_user_detail(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    organisation = (
        await db.get(Organisation, user.organisation_id)
        if user.organisation_id is not None
        else None
    )
    session_result = await db.execute(
        select(AuthSession.id, AuthSession.expires_at)
        .where(AuthSession.user_id == user_id)
        .order_by(AuthSession.expires_at.desc())
    )
    sessions = [
        {'id': session_id, 'expires_at': expires_at}
        for session_id, expires_at in session_result.all()
    ]
    watchlist_count = await db.scalar(
        select(func.count())
        .select_from(ScoutingWatchlist)
        .where(ScoutingWatchlist.user_subject == user.subject)
    ) or 0
    roster_count = (
        await db.scalar(
            select(func.count())
            .select_from(Player)
            .where(Player.organisation_id == user.organisation_id)
        )
        if user.organisation_id is not None
        else 0
    ) or 0
    return {
        'id': user.id,
        'email': user.email,
        'subject': user.subject,
        'preferred_currency': user.preferred_currency,
        'organisation': (
            {
                'id': organisation.id,
                'name': organisation.name,
                'city': organisation.city,
                'country': organisation.country,
                'level': organisation.level,
                'reputation': organisation.reputation,
                'cash_balance_usd': organisation.cash_balance_usd,
                'scout_credits': organisation.scout_credits,
                'roster_count': roster_count,
            }
            if organisation
            else None
        ),
        'watchlist_count': watchlist_count,
        'sessions': sessions,
    }


@router.post('/admin/users/{user_id}/sessions/revoke')
async def admin_revoke_user_sessions(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    deleted = await db.execute(
        delete(AuthSession).where(AuthSession.user_id == user_id)
    )
    db.add(
        AdminAuditLog(
            admin_subject=identity['subject'],
            action='revoke_user_sessions',
            target_type='user',
            target_id=str(user_id),
            before_value=None,
            after_value=f'revoked_sessions={deleted.rowcount or 0}',
            created_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    return {'user_id': user_id, 'revoked_sessions': deleted.rowcount or 0}


@router.get('/admin/organisations')
async def admin_organisations(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    result = await db.execute(select(Organisation).order_by(Organisation.id))
    return [
        {
            'id': organisation.id,
            'name': organisation.name,
            'city': organisation.city,
            'country': organisation.country,
            'level': organisation.level,
            'reputation': organisation.reputation,
            'cash_balance_usd': organisation.cash_balance_usd,
            'scout_credits': organisation.scout_credits,
            'crest_style': organisation.crest_style,
        }
        for organisation in result.scalars().all()
    ]


@router.get('/admin/players')
async def admin_players(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    result = await db.execute(select(Player).order_by(Player.current_ability.desc(), Player.id).limit(1000))
    return [
        {
            'id': player.id,
            'first_name': player.first_name,
            'last_name': player.last_name,
            'age': player.age,
            'nationality': player.nationality,
            'current_ability': player.current_ability,
            'organisation_id': player.organisation_id,
        }
        for player in result.scalars().all()
    ]


@router.get('/admin/economy')
async def admin_economy(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    balances = await db.execute(select(func.coalesce(func.sum(Organisation.cash_balance_usd), 0)))
    credits = await db.execute(select(func.coalesce(func.sum(Organisation.scout_credits), 0)))
    transactions = await db.execute(select(OrganisationTransaction).order_by(OrganisationTransaction.created_at.desc(), OrganisationTransaction.id.desc()).limit(100))
    organisations = await db.execute(select(Organisation).order_by(Organisation.name))
    return {
        'base_currency': 'USD',
        'total_club_cash_usd': balances.scalar() or 0,
        'total_scout_credits': credits.scalar() or 0,
        'organisations': [
            {
                'id': organisation.id,
                'name': organisation.name,
                'city': organisation.city,
                'country': organisation.country,
                'cash_balance_usd': organisation.cash_balance_usd,
                'scout_credits': organisation.scout_credits,
            }
            for organisation in organisations.scalars().all()
        ],
        'transactions': [
            {
                'id': transaction.id,
                'organisation_id': transaction.organisation_id,
                'amount_usd': transaction.amount_usd,
                'currency_used': transaction.currency_used,
                'converted_amount': transaction.converted_amount,
                'exchange_rate': transaction.exchange_rate,
                'category': transaction.category,
                'description': transaction.description,
                'created_at': transaction.created_at,
            }
            for transaction in transactions.scalars().all()
        ],
    }


@router.get('/admin/audit')
async def admin_audit(
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    result = await db.execute(select(AdminAuditLog).order_by(AdminAuditLog.created_at.desc(), AdminAuditLog.id.desc()).limit(200))
    return [
        {
            'id': log.id,
            'admin_subject': log.admin_subject,
            'action': log.action,
            'target_type': log.target_type,
            'target_id': log.target_id,
            'before_value': log.before_value,
            'after_value': log.after_value,
            'created_at': log.created_at,
        }
        for log in result.scalars().all()
    ]


@router.delete('/admin/users/{user_id}', status_code=204)
async def admin_delete_user(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    if user.role in {'admin', 'super_admin'}:
        raise HTTPException(status_code=409, detail='Administrator accounts cannot be deleted from this endpoint')
    await db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
    await db.execute(delete(ScoutingWatchlist).where(ScoutingWatchlist.user_subject == user.subject))
    await db.execute(delete(User).where(User.id == user_id))
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='delete_user', target_type='user', target_id=str(user_id), before_value=user.email, after_value=None, created_at=datetime.now(timezone.utc)))
    await db.commit()
    return None


@router.put('/admin/users/{user_id}/role')
async def admin_update_user_role(
    user_id: int,
    request: dict,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    role = str(request.get('role', '')).lower()
    allowed = {'staff', 'scout', 'game_admin', 'finance_admin', 'support_admin', 'technical_admin', 'admin', 'super_admin'}
    if role not in allowed:
        raise HTTPException(status_code=422, detail='Invalid role')
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail='User not found')
    before = user.role
    user.role = role
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='update_user_role', target_type='user', target_id=str(user_id), before_value=before, after_value=role, created_at=datetime.now(timezone.utc)))
    await db.commit()
    return {'id': user.id, 'role': user.role}


@router.put('/admin/organisations/{organisation_id}')
async def admin_update_organisation(
    organisation_id: int,
    request: dict,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    organisation = await db.get(Organisation, organisation_id)
    if organisation is None:
        raise HTTPException(status_code=404, detail='Organisation not found')
    city = str(request.get('city', organisation.city or '')).strip()
    country = str(request.get('country', organisation.country or '')).strip()
    if not city or not country:
        raise HTTPException(status_code=422, detail='City and country are required')
    before = f'{organisation.city}|{organisation.country}|{organisation.level}|{organisation.reputation}|{organisation.cash_balance_usd}|{organisation.scout_credits}'
    organisation.city = city
    organisation.country = country
    if 'level' in request:
        organisation.level = max(1, int(request['level']))
    if 'reputation' in request:
        organisation.reputation = max(0, min(100, int(request['reputation'])))
    if 'cash_balance_usd' in request:
        organisation.cash_balance_usd = max(0, int(request['cash_balance_usd']))
    if 'scout_credits' in request:
        organisation.scout_credits = max(0, int(request['scout_credits']))
    after = f'{organisation.city}|{organisation.country}|{organisation.level}|{organisation.reputation}|{organisation.cash_balance_usd}|{organisation.scout_credits}'
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='update_organisation', target_type='organisation', target_id=str(organisation_id), before_value=before, after_value=after, created_at=datetime.now(timezone.utc)))
    await db.commit()
    return {'id': organisation.id, 'city': organisation.city, 'country': organisation.country, 'level': organisation.level, 'reputation': organisation.reputation, 'cash_balance_usd': organisation.cash_balance_usd, 'scout_credits': organisation.scout_credits}


@router.get('/admin/players/{player_id}')
async def admin_player_detail(
    player_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    service = PlayerEngineService(db)
    player = await service._player(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail='Player not found')
    primary = next(
        (position.position for position in player.positions if position.is_primary),
        'CM',
    )
    estimated_potential = (
        player.potential.estimated_potential
        if player.potential is not None
        else player.current_ability
    )
    development = player.development
    career = player.career
    saved_report = await db.scalar(
        select(PlayerHistory)
        .where(
            PlayerHistory.player_id == player_id,
            PlayerHistory.category == 'engine_report',
        )
        .order_by(PlayerHistory.id.desc())
        .limit(1)
    )
    engine_runs = (
        await db.execute(
            select(PlayerHistory)
            .where(
                PlayerHistory.player_id == player_id,
                PlayerHistory.category == 'engine_run',
            )
            .order_by(PlayerHistory.id.desc())
            .limit(20)
        )
    ).scalars().all()
    return {
        'id': player.id,
        'first_name': player.first_name,
        'last_name': player.last_name,
        'age': player.age,
        'nationality': player.nationality,
        'preferred_foot': player.preferred_foot,
        'current_ability': player.current_ability,
        'attributes': (
            {
                key: getattr(player.attributes, key)
                for key in (
                    'passing', 'shooting', 'dribbling', 'defending', 'physicality',
                    'pace', 'stamina', 'strength', 'vision', 'composure',
                    'first_touch', 'heading', 'goalkeeping',
                    'goalkeeping_handling', 'goalkeeping_reflexes',
                )
            }
            if player.attributes is not None
            else None
        ),
        'positions': [
            {
                'position': position.position,
                'familiarity': position.familiarity,
                'is_primary': position.is_primary,
            }
            for position in player.positions
        ],
        'styles': [
            {'style': style.style, 'suitability': style.suitability}
            for style in player.styles
        ],
        'potential': (
            {
                'true_potential': player.potential.true_potential,
                'estimated_potential': estimated_potential,
                'development_curve': player.potential.development_curve,
            }
            if player.potential is not None
            else None
        ),
        'development': (
            {
                key: getattr(development, key)
                for key in (
                    'fitness', 'fatigue', 'morale', 'confidence', 'form',
                    'professionalism', 'determination', 'injury_days_remaining',
                    'injury_severity', 'return_to_training', 'return_to_match',
                )
            }
            if development is not None
            else None
        ),
        'career': (
            {
                'appearances': career.appearances,
                'goals': career.goals,
                'assists': career.assists,
                'awards': json.loads(career.awards),
                'achievements': json.loads(career.achievements),
                'clubs': json.loads(career.clubs),
                'retired': career.retired,
            }
            if career is not None
            else None
        ),
        'valuation': {
            'market_value_usd': calculate_market_value(
                player.current_ability,
                estimated_potential,
                player.age,
                primary,
                reputation=player.reputation,
                recent_form=development.form if development is not None else 50,
                contract_years=player.contract_years,
            ),
            'development_trajectory': development_trajectory(
                player.current_ability,
                estimated_potential,
                player.age,
            ),
        },
        'engine_report': json.loads(saved_report.payload) if saved_report else None,
        'engine_runs': [json.loads(run.payload) for run in engine_runs],
        'organisation_id': player.organisation_id,
        'reputation': player.reputation,
        'contract_years': player.contract_years,
        'portrait_url': player.portrait_url,
    }


@router.get('/admin/scouting')
async def admin_scouting(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    windows = (await db.execute(select(ScoutingWindow).order_by(ScoutingWindow.starts_at))).scalars().all()
    watchlist_count = await db.scalar(select(func.count()).select_from(ScoutingWatchlist)) or 0
    activity_result = await db.execute(
        select(ScoutingWatchlist, User, Organisation, Player)
        .join(User, User.subject == ScoutingWatchlist.user_subject)
        .outerjoin(Organisation, Organisation.id == User.organisation_id)
        .join(Player, Player.id == ScoutingWatchlist.player_id)
        .order_by(ScoutingWatchlist.added_at.desc(), ScoutingWatchlist.id.desc())
        .limit(250)
    )
    activity = [
        {
            'id': watchlist.id,
            'added_at': watchlist.added_at,
            'user_email': user.email,
            'organisation_id': organisation.id if organisation else None,
            'organisation_name': organisation.name if organisation else 'No organisation',
            'player_id': player.id,
            'player_name': f'{player.first_name} {player.last_name}',
            'player_ability': player.current_ability,
        }
        for watchlist, user, organisation, player in activity_result.all()
    ]
    return {
        'watchlist_entries': watchlist_count,
        'windows': [{'id': window.id, 'starts_at': window.starts_at, 'ends_at': window.ends_at, 'created_by': window.created_by} for window in windows],
        'activity': activity,
    }


@router.get('/admin/seasons')
async def admin_seasons(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    organisations = (await db.execute(select(Organisation).order_by(Organisation.city, Organisation.name))).scalars().all()
    fixtures = (await db.execute(select(MatchFixture).order_by(MatchFixture.kickoff_at))).scalars().all()
    leagues = (await db.execute(select(League).order_by(League.created_at.desc(), League.id))).scalars().all()
    organisations_by_id = {organisation.id: organisation for organisation in organisations}
    memberships = (await db.execute(
        select(LeagueParticipant.league_id, LeagueParticipant.organisation_id)
        .order_by(LeagueParticipant.league_id, LeagueParticipant.organisation_id)
    )).all()
    members_by_league: dict[int, list[int]] = {}
    for league_id, organisation_id in memberships:
        members_by_league.setdefault(league_id, []).append(organisation_id)
    return {
        'cities': sorted({f'{organisation.city}, {organisation.country}' for organisation in organisations if organisation.city and organisation.country}),
        'organisations': [{'id': organisation.id, 'name': organisation.name, 'city': organisation.city, 'country': organisation.country, 'reputation': organisation.reputation, 'level': organisation.level} for organisation in organisations],
        'leagues': [
            {
                'id': league.id,
                'name': league.name,
                'city': league.city,
                'country': league.country,
                'season': league.season,
                'status': league.status,
                'season_starts_at': _utc_datetime(league.season_starts_at),
                'season_ends_at': (
                    _utc_datetime(league.season_starts_at) + timedelta(days=7)
                    if league.season_starts_at else None
                ),
                'organisation_ids': members_by_league.get(league.id, []),
            }
            for league in leagues
        ],
        'fixtures': [
            {
                'id': fixture.id,
                'organisation_id': fixture.organisation_id,
                'home_organisation_id': fixture.organisation_id,
                'opponent_organisation_id': fixture.opponent_organisation_id,
                'away_organisation_id': fixture.opponent_organisation_id,
                'home_name': organisations_by_id.get(fixture.organisation_id).name
                if organisations_by_id.get(fixture.organisation_id) else 'Unknown Club',
                'away_name': organisations_by_id.get(fixture.opponent_organisation_id).name
                if organisations_by_id.get(fixture.opponent_organisation_id) else fixture.opponent_name,
                'home_club': organisations_by_id.get(fixture.organisation_id).name
                if organisations_by_id.get(fixture.organisation_id) else 'Unknown Club',
                'away_club': organisations_by_id.get(fixture.opponent_organisation_id).name
                if organisations_by_id.get(fixture.opponent_organisation_id) else fixture.opponent_name,
                'opponent_name': fixture.opponent_name,
                'kickoff_at': _utc_datetime(fixture.kickoff_at),
                'status': fixture.status,
                'home_score': fixture.home_score,
                'away_score': fixture.away_score,
                'events': fixture.events or [],
                'team_stats': fixture.team_stats,
                'match_summary': {
                    'score': (
                        f'{fixture.home_score}-{fixture.away_score}'
                        if fixture.home_score is not None and fixture.away_score is not None
                        else None
                    ),
                    'result': (
                        'draw' if fixture.home_score == fixture.away_score
                        else 'home' if fixture.home_score > fixture.away_score
                        else 'away'
                    ) if fixture.home_score is not None and fixture.away_score is not None else None,
                    'played': fixture.status == 'completed',
                },
                'summary': {
                    'score': (
                        f'{fixture.home_score}-{fixture.away_score}'
                        if fixture.home_score is not None and fixture.away_score is not None
                        else None
                    ),
                    'result': (
                        'draw' if fixture.home_score == fixture.away_score
                        else 'home' if fixture.home_score > fixture.away_score
                        else 'away'
                    ) if fixture.home_score is not None and fixture.away_score is not None else None,
                    'played': fixture.status == 'completed',
                },
                'league_id': fixture.league_id,
            }
            for fixture in fixtures
        ],
    }


@router.get('/admin/engine')
async def admin_engine(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    player_count = await db.scalar(select(func.count()).select_from(Player)) or 0
    organisation_count = await db.scalar(select(func.count()).select_from(Organisation)) or 0
    return {
        'status': 'operational',
        'players_monitored': player_count,
        'organisations_monitored': organisation_count,
        'engines': [
            'ability', 'attributes', 'career', 'development', 'fatigue', 'fitness',
            'form', 'injuries', 'match_engine_integration', 'match_rating', 'morale',
            'performance', 'performance_calculator', 'personality_effects',
            'player_lifecycle', 'player_validation', 'potential', 'positions',
            'progression', 'recovery', 'retirement', 'training', 'valuation',
        ],
    }


@router.get('/admin/transfers/window')
async def get_transfer_window(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    now = datetime.now(timezone.utc)
    window = await db.scalar(select(TransferWindow).order_by(TransferWindow.created_at.desc()).limit(1))
    if window is None:
        return {'is_open': False, 'window': None}
    opens = window.opens_at if window.opens_at.tzinfo else window.opens_at.replace(tzinfo=timezone.utc)
    closes = window.closes_at if window.closes_at.tzinfo else window.closes_at.replace(tzinfo=timezone.utc)
    active = opens <= now < closes and window.status == 'open'
    status_text = 'closed' if window.status == 'closed' or now >= closes else 'scheduled' if now < opens else 'open'
    return {
        'is_open': active,
        'window': {
            'id': window.id,
            'opens_at': window.opens_at,
            'closes_at': window.closes_at,
            'status': status_text,
        },
    }


@router.post('/admin/transfers/window')
async def set_transfer_window(request: dict, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    try:
        opens_at = datetime.fromisoformat(str(request.get('opens_at', '')).replace('Z', '+00:00'))
        closes_at = datetime.fromisoformat(str(request.get('closes_at', '')).replace('Z', '+00:00'))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail='Valid opening and closing times are required') from exc
    if opens_at.tzinfo is None or closes_at.tzinfo is None:
        raise HTTPException(status_code=422, detail='Timezone required')
    if closes_at <= opens_at:
        raise HTTPException(status_code=422, detail='Transfer window must end after it opens')
    existing = (
        await db.execute(select(TransferWindow).where(TransferWindow.status == 'open'))
    ).scalars().all()
    now = datetime.now(timezone.utc)
    if any(
        (window.closes_at if window.closes_at.tzinfo else window.closes_at.replace(tzinfo=timezone.utc)) > now
        for window in existing
    ):
        raise HTTPException(status_code=409, detail='Close the current transfer window before opening another')
    window = TransferWindow(opens_at=opens_at, closes_at=closes_at, status='open', created_by=identity['subject'], created_at=datetime.now(timezone.utc))
    db.add(window)
    await db.flush()
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='open_transfer_window', target_type='transfer_window', target_id=str(window.id), before_value=None, after_value=str(request), created_at=datetime.now(timezone.utc)))
    await db.commit()
    await db.refresh(window)
    return {'id': window.id, 'opens_at': window.opens_at, 'closes_at': window.closes_at, 'status': window.status}


@router.post('/admin/transfers/window/{window_id}/close', status_code=200)
async def close_transfer_window(window_id: int, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    window = await db.get(TransferWindow, window_id)
    if window is None:
        raise HTTPException(status_code=404, detail='Transfer window not found')
    previous_status = window.status
    window.status = 'closed'
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='close_transfer_window', target_type='transfer_window', target_id=str(window_id), before_value=previous_status, after_value='closed', created_at=datetime.now(timezone.utc)))
    await db.commit()
    return {'id': window.id, 'status': window.status}


@router.post('/admin/economy/adjust')
async def admin_economy_adjust(request: dict, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    try:
        organisation_id = int(request.get('organisation_id', 0))
        cash_delta = int(request.get('cash_delta_usd', 0))
        credit_delta = int(request.get('scout_credit_delta', 0))
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail='Organisation and adjustments must be whole numbers') from exc
    if 'cash_balance_usd' in request:
        try:
            cash_delta = int(request['cash_balance_usd']) - (
                await db.get(Organisation, organisation_id)
            ).cash_balance_usd
        except (ValueError, TypeError, AttributeError) as exc:
            raise HTTPException(status_code=422, detail='Cash balance must be a whole number') from exc
    if 'scout_credits' in request:
        try:
            credit_delta = int(request['scout_credits']) - (
                await db.get(Organisation, organisation_id)
            ).scout_credits
        except (ValueError, TypeError, AttributeError) as exc:
            raise HTTPException(status_code=422, detail='Scout Credits must be a whole number') from exc
    organisation = await db.get(Organisation, organisation_id)
    if organisation is None:
        raise HTTPException(status_code=404, detail='Organisation not found')
    reason = str(request.get('reason', '')).strip()
    if cash_delta == 0 and credit_delta == 0:
        raise HTTPException(status_code=422, detail='Enter a non-zero cash or Scout Credit adjustment')
    if not reason:
        raise HTTPException(status_code=422, detail='An adjustment reason is required')
    if organisation.cash_balance_usd + cash_delta < 0:
        raise HTTPException(status_code=409, detail='Cash adjustment cannot make the balance negative')
    if organisation.scout_credits + credit_delta < 0:
        raise HTTPException(status_code=409, detail='Scout Credit adjustment cannot make the balance negative')
    before = f'{organisation.cash_balance_usd}|{organisation.scout_credits}'
    organisation.cash_balance_usd += cash_delta
    organisation.scout_credits += credit_delta
    after = f'{organisation.cash_balance_usd}|{organisation.scout_credits}'
    now = datetime.now(timezone.utc)
    if cash_delta:
        db.add(
            OrganisationTransaction(
                organisation_id=organisation_id,
                amount_usd=cash_delta,
                category='admin_adjustment',
                currency_used='USD',
                exchange_rate=1.0,
                converted_amount=float(cash_delta),
                description=f'Admin adjustment: {reason}'[:200],
                created_at=now,
            )
        )
    db.add(
        AdminAuditLog(
            admin_subject=identity['subject'],
            action='economy_adjustment',
            target_type='organisation',
            target_id=str(organisation_id),
            before_value=before,
            after_value=f'{after}; cash_delta_usd={cash_delta}; scout_credit_delta={credit_delta}; reason={reason}',
            created_at=now,
        )
    )
    await db.commit()
    return {
        'id': organisation.id,
        'cash_balance_usd': organisation.cash_balance_usd,
        'scout_credits': organisation.scout_credits,
        'cash_delta_usd': cash_delta,
        'scout_credit_delta': credit_delta,
    }


@router.post('/admin/leagues')
async def create_admin_league(request: dict, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    name = str(request.get('name', '')).strip()
    city = str(request.get('city', '')).strip()
    country = str(request.get('country', '')).strip()
    season = str(request.get('season', 'Pre-season')).strip()
    if not name or not city or not country:
        raise HTTPException(status_code=422, detail='League name, city and country are required')
    raw_ids = request.get('organisation_ids', request.get('club_ids'))
    if not isinstance(raw_ids, list) or len(raw_ids) != 25:
        raise HTTPException(status_code=422, detail='Select exactly 25 club IDs for the league')
    try:
        organisation_ids = [int(value) for value in raw_ids]
    except (TypeError, ValueError) as exc:
        raise HTTPException(status_code=422, detail='Club IDs must be whole numbers') from exc
    if len(set(organisation_ids)) != 25:
        raise HTTPException(status_code=422, detail='League club IDs must be unique')
    duplicate = await db.scalar(
        select(League.id).where(
            League.name == name,
            League.city == city,
            League.country == country,
            League.season == season,
        )
    )
    if duplicate is not None:
        raise HTTPException(status_code=409, detail='A league with this name and season already exists in this location')
    season_starts_raw = request.get('season_starts_at')
    if season_starts_raw:
        try:
            season_starts = datetime.fromisoformat(
                str(season_starts_raw).replace('Z', '+00:00')
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail='Valid season start date is required') from exc
        if season_starts.tzinfo is None:
            raise HTTPException(status_code=422, detail='Season start date must include a timezone')
    else:
        season_starts = datetime.now(timezone.utc) + timedelta(days=7)
    season_starts = season_starts.astimezone(timezone.utc)
    league = League(
        name=name,
        city=city,
        country=country,
        season=season,
        status='active',
        created_at=datetime.now(timezone.utc),
        season_starts_at=season_starts,
    )
    db.add(league)
    await db.flush()
    organisations = list((
        await db.execute(
            select(Organisation)
            .where(Organisation.id.in_(organisation_ids))
        )
    ).scalars().all())
    if len(organisations) != 25:
        raise HTTPException(status_code=422, detail='One or more selected clubs do not exist')
    location = (city.strip().casefold(), country.strip().casefold())
    if any(
        (club.city or '').strip().casefold() != location[0]
        or (club.country or '').strip().casefold() != location[1]
        for club in organisations
    ):
        raise HTTPException(status_code=422, detail='All selected clubs must belong to the league city and country')
    organisations.sort(key=lambda organisation: organisation.id)
    schedule = generate_season_schedule(organisations, league.id, season_starts)
    db.add_all(
        LeagueParticipant(league_id=league.id, organisation_id=organisation.id)
        for organisation in organisations
    )
    db.add_all(MatchFixture(**fixture) for fixture in schedule)
    db.add(
        AdminAuditLog(
            admin_subject=identity['subject'],
            action='create_league',
            target_type='league',
            target_id=str(league.id),
            before_value=None,
            after_value=(
                f'{name}; clubs={len(organisations)}; club_ids={organisation_ids}; '
                f'fixtures={len(schedule)}; season={season}'
            ),
            created_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    await db.refresh(league)
    return {
        'id': league.id,
        'name': league.name,
        'city': league.city,
        'country': league.country,
        'season': league.season,
        'status': league.status,
        'season_starts_at': season_starts,
        'season_ends_at': season_starts + timedelta(days=7),
        'clubs_enrolled': len(organisations),
        'fixtures_generated': len(schedule),
        'fixtures_total': len(schedule),
        'season_days': 7,
        'home_fixtures_per_club': 3,
        'fixtures_per_club': 6,
        'matches_per_club': 6,
        'home_matches_per_club': 3,
        'away_matches_per_club': 3,
    }


@router.get('/admin/leagues')
async def list_admin_leagues(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    leagues = (await db.execute(select(League).order_by(League.created_at.desc(), League.id))).scalars().all()
    results = []
    for league in leagues:
        participant_ids = list((await db.execute(
            select(LeagueParticipant.organisation_id).where(
                LeagueParticipant.league_id == league.id
            ).order_by(LeagueParticipant.organisation_id)
        )).scalars().all())
        results.append({
            'id': league.id,
            'name': league.name,
            'city': league.city,
            'country': league.country,
            'season': league.season,
            'status': league.status,
            'organisation_ids': participant_ids,
        })
    return results


@router.post('/admin/matches')
async def create_admin_match(request: dict, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    try:
        organisation_id = int(request.get('organisation_id', 0))
        opponent_organisation_id = int(request.get('opponent_organisation_id', 0))
        league_id = int(request.get('league_id', 0))
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail='League and club IDs must be whole numbers') from exc
    kickoff_raw = str(request.get('kickoff_at', '')).strip()
    if not organisation_id or not opponent_organisation_id or not league_id or not kickoff_raw:
        raise HTTPException(status_code=422, detail='League, home club, opponent and kickoff are required')
    organisation = await db.get(Organisation, organisation_id)
    opponent = await db.get(Organisation, opponent_organisation_id)
    league = await db.get(League, league_id)
    if organisation is None or opponent is None:
        raise HTTPException(status_code=404, detail='Selected organisation not found')
    if league is None:
        raise HTTPException(status_code=404, detail='League not found')
    if organisation.id == opponent.id:
        raise HTTPException(status_code=422, detail='A club cannot play against itself')
    location = (league.city.casefold(), league.country.casefold())
    if any(
        (club.city or '').strip().casefold() != location[0]
        or (club.country or '').strip().casefold() != location[1]
        for club in (organisation, opponent)
    ):
        raise HTTPException(status_code=422, detail='Both clubs must belong to the league location')
    members = set((await db.execute(
        select(LeagueParticipant.organisation_id).where(LeagueParticipant.league_id == league_id)
    )).scalars().all())
    if organisation_id not in members or opponent_organisation_id not in members:
        raise HTTPException(status_code=422, detail='Both clubs must be enrolled in this league')
    league_fixtures = (
        await db.execute(
            select(MatchFixture).where(MatchFixture.league_id == league_id)
        )
    ).scalars().all()
    home_home = sum(
        fixture.organisation_id == organisation_id
        for fixture in league_fixtures
    )
    opponent_away = sum(fixture.opponent_organisation_id == opponent_organisation_id for fixture in league_fixtures)
    if home_home >= 3 or opponent_away >= 3:
        raise HTTPException(
            status_code=409,
            detail='Manual fixture would exceed a club’s 3 home or away fixture limit. Remove an unplayed fixture first.',
        )
    try:
        kickoff = datetime.fromisoformat(kickoff_raw.replace('Z', '+00:00'))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail='Valid kickoff time is required') from exc
    if kickoff.tzinfo is None:
        raise HTTPException(status_code=422, detail='Timezone required')
    kickoff = kickoff.astimezone(timezone.utc)
    season_fixtures = [fixture for fixture in league_fixtures]
    if season_fixtures or league.season_starts_at:
        season_start = (
            league.season_starts_at.replace(tzinfo=timezone.utc)
            if league.season_starts_at and league.season_starts_at.tzinfo is None
            else league.season_starts_at.astimezone(timezone.utc)
            if league.season_starts_at
            else min(
                fixture.kickoff_at.replace(tzinfo=timezone.utc)
                if fixture.kickoff_at.tzinfo is None
                else fixture.kickoff_at.astimezone(timezone.utc)
                for fixture in season_fixtures
            )
        )
        if not 0 <= (kickoff.date() - season_start.date()).days < 7:
            raise HTTPException(status_code=422, detail='League fixtures must fall within the seven-day season')
        same_round_clubs = set()
        for existing in season_fixtures:
            if existing.kickoff_at.date() == kickoff.date():
                same_round_clubs.update((existing.organisation_id, existing.opponent_organisation_id))
        if organisation_id in same_round_clubs or opponent_organisation_id in same_round_clubs:
            raise HTTPException(status_code=409, detail='A club cannot be scheduled twice on the same league day')
    fixture = MatchFixture(
        organisation_id=organisation_id,
        opponent_organisation_id=opponent_organisation_id,
        opponent_name=opponent.name,
        kickoff_at=kickoff.replace(tzinfo=None),
        status='scheduled',
        league_id=league_id,
    )
    db.add(fixture)
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='create_match', target_type='fixture', target_id=opponent.name, before_value=None, after_value=str(request), created_at=datetime.now(timezone.utc)))
    await db.commit()
    await db.refresh(fixture)
    return {'id': fixture.id, 'organisation_id': fixture.organisation_id, 'opponent_organisation_id': fixture.opponent_organisation_id, 'opponent_name': fixture.opponent_name, 'kickoff_at': fixture.kickoff_at, 'status': fixture.status, 'home_score': fixture.home_score, 'away_score': fixture.away_score}


@router.delete('/admin/matches/{fixture_id}', status_code=204)
async def delete_admin_match(
    fixture_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    fixture = await db.get(MatchFixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=404, detail='Fixture not found')
    if fixture.status != 'scheduled':
        raise HTTPException(status_code=409, detail='Completed fixtures cannot be removed')
    await db.delete(fixture)
    db.add(
        AdminAuditLog(
            admin_subject=identity['subject'],
            action='delete_scheduled_match',
            target_type='fixture',
            target_id=str(fixture_id),
            before_value=f'{fixture.organisation_id} vs {fixture.opponent_name}',
            after_value=None,
            created_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    return None


@router.post('/admin/matches/{fixture_id}/result')
async def record_admin_match_result(fixture_id: int, request: dict, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    fixture = await db.get(MatchFixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=404, detail='Fixture not found')
    try:
        home_score = int(request['home_score'])
        away_score = int(request['away_score'])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(status_code=422, detail='Both scores are required')
    if home_score < 0 or away_score < 0:
        raise HTTPException(status_code=422, detail='Scores cannot be negative')
    previous_score = (
        f'{fixture.home_score}-{fixture.away_score}'
        if fixture.home_score is not None and fixture.away_score is not None
        else None
    )
    fixture.home_score = home_score
    fixture.away_score = away_score
    fixture.status = 'completed'
    db.add(AdminAuditLog(admin_subject=identity['subject'], action='record_match_result', target_type='fixture', target_id=str(fixture_id), before_value=previous_score, after_value=f'{home_score}-{away_score}', created_at=datetime.now(timezone.utc)))
    await db.commit()
    return {'id': fixture.id, 'status': fixture.status, 'home_score': fixture.home_score, 'away_score': fixture.away_score}


@router.get('/admin/matches')
async def list_admin_matches(db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    fixtures = (await db.execute(select(MatchFixture).order_by(MatchFixture.kickoff_at))).scalars().all()
    organisations = {organisation.id: organisation.name for organisation in (await db.execute(select(Organisation))).scalars().all()}
    return [{
        'id': fixture.id,
        'organisation_id': fixture.organisation_id,
        'opponent_organisation_id': fixture.opponent_organisation_id,
        'home_club': organisations.get(fixture.organisation_id, 'Unknown Club'),
        'away_club': organisations.get(fixture.opponent_organisation_id, fixture.opponent_name),
        'opponent_name': fixture.opponent_name,
        'kickoff_at': fixture.kickoff_at,
        'status': fixture.status,
        'home_score': fixture.home_score,
        'away_score': fixture.away_score,
        'league_id': fixture.league_id,
        'events': fixture.events,
        'team_stats': fixture.team_stats,
    } for fixture in fixtures]


@router.get('/admin/matches/{fixture_id}/centre')
async def admin_match_centre(
    fixture_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    fixture = await db.get(MatchFixture, fixture_id)
    if fixture is None:
        raise HTTPException(status_code=404, detail='Fixture not found')
    stats = (await db.execute(
        select(MatchPlayerStat).where(MatchPlayerStat.fixture_id == fixture_id)
    )).scalars().all()
    home = await db.get(Organisation, fixture.organisation_id)
    away = (
        await db.get(Organisation, fixture.opponent_organisation_id)
        if fixture.opponent_organisation_id else None
    )
    return {
        'id': fixture.id,
        'status': fixture.status,
        'home_club': home.name if home else None,
        'away_club': away.name if away else fixture.opponent_name,
        'kickoff_at': fixture.kickoff_at,
        'home_score': fixture.home_score,
        'away_score': fixture.away_score,
        'readiness': await fixture_readiness(db, fixture),
        'events': fixture.events or [],
        'team_stats': fixture.team_stats,
        'player_stats': [
            {
                'player_id': stat.player_id,
                'organisation_id': stat.organisation_id,
                'minutes': stat.minutes,
                'goals': stat.goals,
                'assists': stat.assists,
                'rating': stat.rating,
                'details': stat.details,
            }
            for stat in stats
        ],
    }


@router.get('/admin/engine/{player_id}')
async def admin_player_engine_results(
    player_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    service = PlayerEngineService(db)
    if await service._player(player_id) is None:
        raise HTTPException(status_code=404, detail='Player not found')
    saved_report = await db.scalar(
        select(PlayerHistory)
        .where(
            PlayerHistory.player_id == player_id,
            PlayerHistory.category == 'engine_report',
        )
        .order_by(PlayerHistory.id.desc())
        .limit(1)
    )
    saved_runs = (
        await db.execute(
            select(PlayerHistory)
            .where(
                PlayerHistory.player_id == player_id,
                PlayerHistory.category == 'engine_run',
            )
            .order_by(PlayerHistory.id.desc())
            .limit(50)
        )
    ).scalars().all()
    return {
        'player_id': player_id,
        'report': json.loads(saved_report.payload) if saved_report else None,
        'runs': [json.loads(run.payload) for run in saved_runs],
    }


def _engine_batch_response(job: EngineBatchJob) -> dict:
    return {
        'job_id': job.id,
        'status': job.status,
        'total_players': job.total_players,
        'processed_players': job.processed_players,
        'succeeded_players': job.succeeded_players,
        'skipped_players': job.skipped_players,
        'skipped_details': json.loads(job.skipped_details),
        'current_player_id': job.current_player_id,
        'error': job.error,
        'created_at': job.created_at.isoformat(),
        'updated_at': job.updated_at.isoformat(),
    }


async def process_admin_engine_batch(job_id: str) -> None:
    async with SessionLocal() as db:
        job = await db.get(EngineBatchJob, job_id)
        if job is None:
            return
        job.status = 'running'
        job.updated_at = datetime.now(timezone.utc)
        player_ids = (
            await db.execute(select(Player.id).order_by(Player.id))
        ).scalars().all()
        job.total_players = len(player_ids)
        await db.commit()

        service = PlayerEngineService(db)
        try:
            for player_id in player_ids:
                job.current_player_id = player_id
                job.updated_at = datetime.now(timezone.utc)
                await db.commit()
                try:
                    report = await service.engine_report(
                        player_id,
                        refresh=True,
                        commit=False,
                    )
                except ValueError as exc:
                    await db.rollback()
                    job = await db.get(EngineBatchJob, job_id)
                    if job is None:
                        return
                    details = json.loads(job.skipped_details)
                    if len(details) < 100:
                        details.append({'player_id': player_id, 'reason': str(exc)})
                    job.skipped_details = json.dumps(details)
                    job.skipped_players += 1
                    job.processed_players += 1
                    job.current_player_id = None
                    job.updated_at = datetime.now(timezone.utc)
                    await db.commit()
                    continue

                if report is None:
                    await db.rollback()
                    job = await db.get(EngineBatchJob, job_id)
                    if job is None:
                        return
                    details = json.loads(job.skipped_details)
                    if len(details) < 100:
                        details.append({'player_id': player_id, 'reason': 'Player not found'})
                    job.skipped_details = json.dumps(details)
                    job.skipped_players += 1
                    job.processed_players += 1
                    job.current_player_id = None
                    job.updated_at = datetime.now(timezone.utc)
                    await db.commit()
                    continue

                run = {
                    'engine': 'run_all',
                    'output': report,
                    'created_at': datetime.now(timezone.utc).isoformat(),
                }
                db.add(
                    PlayerHistory(
                        player_id=player_id,
                        category='engine_run',
                        payload=json.dumps(run),
                    )
                )
                job.succeeded_players += 1
                job.processed_players += 1
                job.current_player_id = None
                job.updated_at = datetime.now(timezone.utc)
                await db.commit()
        except Exception as exc:
            await db.rollback()
            job = await db.get(EngineBatchJob, job_id)
            if job is not None:
                job.status = 'failed'
                job.current_player_id = None
                job.error = str(exc)[:1000]
                job.updated_at = datetime.now(timezone.utc)
                await db.commit()
            raise

        job.status = 'completed'
        job.current_player_id = None
        job.updated_at = datetime.now(timezone.utc)
        db.add(
            AdminAuditLog(
                admin_subject=job.started_by,
                action='run_all_player_engines',
                target_type='player_database',
                target_id=job.id,
                before_value=None,
                after_value=(
                    f'completed={job.succeeded_players}; '
                    f'skipped={job.skipped_players}'
                ),
                created_at=datetime.now(timezone.utc),
            )
        )
        await db.commit()


@router.post('/admin/engine/run-all', status_code=202)
async def run_admin_engines_for_all_players(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    total = await db.scalar(select(func.count()).select_from(Player)) or 0
    now = datetime.now(timezone.utc)
    job = EngineBatchJob(
        id=str(uuid4()),
        started_by=identity['subject'],
        status='queued',
        total_players=total,
        processed_players=0,
        succeeded_players=0,
        skipped_players=0,
        skipped_details='[]',
        created_at=now,
        updated_at=now,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    background_tasks.add_task(process_admin_engine_batch, job.id)
    return _engine_batch_response(job)


@router.get('/admin/engine/run-all/{job_id}')
async def get_admin_engine_batch(
    job_id: str,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    job = await db.get(EngineBatchJob, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail='Engine batch job not found')
    return _engine_batch_response(job)


@router.get('/admin/leagues/{league_id}/standings')
async def admin_league_standings(
    league_id: int,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    league = await db.get(League, league_id)
    if league is None:
        raise HTTPException(status_code=404, detail='League not found')
    participant_ids = list((await db.execute(
        select(LeagueParticipant.organisation_id).where(LeagueParticipant.league_id == league_id)
    )).scalars().all())
    query = select(Organisation).order_by(Organisation.name)
    if participant_ids:
        query = query.where(Organisation.id.in_(participant_ids))
    else:
        query = query.where(
            func.lower(func.trim(Organisation.city)) == league.city.strip().lower(),
            func.lower(func.trim(Organisation.country)) == league.country.strip().lower(),
        )
    organisations = (await db.execute(query)).scalars().all()
    fixtures = (
        await db.execute(
            select(MatchFixture)
            .where(
                MatchFixture.league_id == league_id,
                MatchFixture.status == 'completed',
            )
            .order_by(MatchFixture.kickoff_at, MatchFixture.id)
        )
    ).scalars().all()
    return {
        'league': {
            'id': league.id,
            'name': league.name,
            'city': league.city,
            'country': league.country,
            'season': league.season,
        },
        'status': 'live' if fixtures else 'preseason',
        'standings': build_league_table(organisations, fixtures),
    }


@router.post('/admin/engine/{player_id}/{engine_name}')
async def run_admin_player_engine(player_id: int, engine_name: str, request: dict | None = None, db: AsyncSession = Depends(get_db), identity: dict = Depends(require_admin_role)):
    service = PlayerEngineService(db)
    player = await service._player(player_id)
    if player is None:
        raise HTTPException(status_code=404, detail='Player not found')

    engine_name = engine_name.lower()
    allowed = {
        'ability', 'attributes', 'career', 'development', 'fatigue', 'fitness',
        'form', 'injuries', 'match_engine_integration', 'match_rating', 'morale',
        'performance', 'performance_calculator', 'personality_effects',
        'player_lifecycle', 'player_validation', 'potential', 'positions',
        'progression', 'recovery', 'retirement', 'training', 'valuation', 'run_all',
    }
    if engine_name not in allowed:
        raise HTTPException(status_code=422, detail='Unknown engine')

    report = await service.engine_report(player_id, refresh=True)
    if report is None:
        raise HTTPException(status_code=404, detail='Player engine report unavailable')
    output = report if engine_name == 'run_all' else report['engines'][engine_name]
    run = {
        'engine': engine_name,
        'output': output,
        'created_at': datetime.now(timezone.utc).isoformat(),
    }
    db.add(
        PlayerHistory(
            player_id=player_id,
            category='engine_run',
            payload=json.dumps(run),
        )
    )
    db.add(
        AdminAuditLog(
            admin_subject=identity['subject'],
            action='run_player_engines' if engine_name == 'run_all' else 'run_player_engine',
            target_type='player',
            target_id=str(player_id),
            before_value=None,
            after_value=engine_name,
            created_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    return {
        'player_id': player_id,
        'engine': engine_name,
        'saved': True,
        'output': output,
        'report': report,
        'run': run,
    }


@router.get('/admin/seasons/table')
async def admin_season_table(
    league_id: int | None = None,
    db: AsyncSession = Depends(get_db),
    identity: dict = Depends(require_admin_role),
):
    if league_id is None:
        league = await db.scalar(
            select(League)
            .where(League.status == 'active')
            .order_by(League.created_at.desc(), League.id.desc())
            .limit(1)
        )
    else:
        league = await db.get(League, league_id)
        if league is None:
            raise HTTPException(status_code=404, detail='League not found')
    if league is None:
        return {'status': 'preseason', 'league': None, 'table': []}

    participant_ids = list((await db.execute(
        select(LeagueParticipant.organisation_id).where(LeagueParticipant.league_id == league.id)
    )).scalars().all())
    query = select(Organisation).order_by(Organisation.name)
    query = query.where(Organisation.id.in_(participant_ids)) if participant_ids else query.where(
        func.lower(func.trim(Organisation.city)) == league.city.strip().lower(),
        func.lower(func.trim(Organisation.country)) == league.country.strip().lower(),
    )
    organisations = (await db.execute(query)).scalars().all()
    fixtures = (
        await db.execute(
            select(MatchFixture).where(
                MatchFixture.league_id == league.id,
                MatchFixture.status == 'completed',
            )
        )
    ).scalars().all()
    return {
        'status': 'live' if fixtures else 'preseason',
        'league': {
            'id': league.id,
            'name': league.name,
            'season': league.season,
        },
        'table': build_league_table(organisations, fixtures),
    }
