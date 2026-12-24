"""Checks on the database layer itself."""

import asyncio

import pytest
import pytest_asyncio

from storage.database import DatabaseManager


@pytest_asyncio.fixture
async def db(tmp_path, monkeypatch):
    from config import settings

    monkeypatch.setattr(settings, "DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path.as_posix()}/new/t.db")
    manager = DatabaseManager()
    await manager.connect()
    await manager.create_vr_user("Ali", "U1")
    yield manager
    await manager.disconnect()


async def start(db):
    return (await db.create_session({"user_id": "U1", "user_name": "Ali"}))["session_id"]


@pytest.mark.asyncio
async def test_parallel_writes_lose_nothing(db):
    sid = await start(db)
    await asyncio.gather(
        *(db.add_conversation_message(sid, "user", str(i)) for i in range(25)),
        *(db.flag_session_risk(sid, "suicide") for _ in range(10)),
        *(start(db) for _ in range(10)),
    )
    session = await db.get_session(sid)
    assert sorted(int(m["content"]) for m in session["conversation"]) == list(range(25))
    assert len(session["safety"]["events"]) == 10
    assert (await db.get_user("U1"))["total_sessions"] == 11


@pytest.mark.asyncio
async def test_data_survives_a_restart(db):
    sid = await start(db)
    await db.add_conversation_message(sid, "user", "میں ٹھیک ہوں 🙂")
    await db.disconnect()
    await db.connect()
    assert (await db.get_session(sid))["conversation"][0]["content"] == "میں ٹھیک ہوں 🙂"


@pytest.mark.asyncio
async def test_failed_turn_saves_nothing(db):
    with pytest.raises(LookupError):
        await db.add_conversation_message("missing", "user", "hello")
    sid = await start(db)
    with pytest.raises(Exception):
        await db.add_conversation_messages(sid, [
            {"role": "user", "content": "ok"}, {"role": "assistant", "content": None}
        ])
    assert (await db.get_session(sid))["conversation"] == []


@pytest.mark.asyncio
async def test_password_hash_never_leaves_the_database_layer(db):
    await db.create_dashboard_user("Sara", "sara", "pw-123456")
    assert await db.verify_dashboard_user("sara", "wrong") is None
    for user in (await db.verify_dashboard_user("sara", "pw-123456"), await db.get_user("U1"),
                 *await db.get_all_users()):
        assert "password_hash" not in user
