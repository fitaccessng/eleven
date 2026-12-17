import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.api.routes.system import (
    close_transfer_window,
    get_transfer_window,
    set_transfer_window,
)
from app.models import AdminAuditLog, Base, TransferWindow


def test_admin_can_schedule_and_close_transfer_window_with_audit():
    async def exercise():
        engine = create_async_engine('sqlite+aiosqlite:///:memory:')
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        try:
            session_factory = async_sessionmaker(engine, expire_on_commit=False)
            async with session_factory() as db:
                now = datetime.now(timezone.utc)
                identity = {'subject': 'admin-1'}
                window = await set_transfer_window(
                    {
                        'opens_at': (now - timedelta(hours=1)).isoformat(),
                        'closes_at': (now + timedelta(days=1)).isoformat(),
                    },
                    db,
                    identity,
                )
                state = await get_transfer_window(db, identity)
                assert state['is_open'] is True
                assert state['window']['id'] == window['id']
                assert state['window']['status'] == 'open'

                await close_transfer_window(window['id'], db, identity)
                closed = await get_transfer_window(db, identity)
                assert closed['is_open'] is False
                assert closed['window']['status'] == 'closed'

                record = await db.get(TransferWindow, window['id'])
                audit = (
                    await db.scalars(
                        select(AdminAuditLog).order_by(AdminAuditLog.id)
                    )
                ).all()
                assert record is not None and record.status == 'closed'
                assert [entry.action for entry in audit] == [
                    'open_transfer_window',
                    'close_transfer_window',
                ]
                assert audit[0].target_id == str(window['id'])
        finally:
            await engine.dispose()

    asyncio.run(exercise())
