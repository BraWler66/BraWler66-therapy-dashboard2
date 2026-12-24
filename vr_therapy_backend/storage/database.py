"""
Database layer for VR sessions, web sessions, users and admins.

Uses SQLAlchemy, so the engine is a setting. The default is a private SQLite file in
data/, which needs no server or account. For several servers, point DATABASE_URL at
PostgreSQL (postgresql+asyncpg://...).
"""

import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON, Boolean, Column, Float, ForeignKey, Integer, MetaData, String, Table, Text,
    event, func, insert, select, text, update
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from common.auth import generate_user_id, generate_visitor_id, hash_password, verify_password
from config import settings

logger = logging.getLogger(__name__)

metadata = MetaData()

# Times are UTC in ISO format, which sorts correctly as text.
users = Table(
    "users", metadata,
    Column("user_id", String(64), primary_key=True),
    Column("name", String(200), nullable=False),
    Column("username", String(100), unique=True),
    Column("password_hash", String(200)),
    Column("email", String(200)),
    Column("phone", String(50)),
    Column("notes", Text),
    Column("user_type", String(20), nullable=False, index=True),  # vr or dashboard
    Column("is_active", Boolean, nullable=False, default=True),
    Column("created_at", String(32), nullable=False),
    Column("last_login", String(32), index=True),
    Column("total_sessions", Integer, nullable=False, default=0),
    Column("total_downloads", Integer, nullable=False, default=0),
)

sessions = Table(
    "sessions", metadata,
    Column("conversation_id", Integer, primary_key=True, autoincrement=True),
    Column("session_id", String(40), nullable=False, unique=True),
    Column("user_id", String(64), ForeignKey("users.user_id"), nullable=False, index=True),
    Column("user_name", String(200), nullable=False),
    Column("session_type", String(10), nullable=False),  # vr or web
    Column("status", String(20), nullable=False, index=True),
    Column("start_time", String(32), nullable=False, index=True),
    Column("end_time", String(32)),
    Column("last_activity", String(32)),
    Column("analysis", JSON(none_as_null=True)),
    Column("simulation_selection", JSON(none_as_null=True)),
    Column("simulation_available", Boolean),
    Column("offered_simulation", String(100)),
    Column("simulation_code", String(100)),
    Column("user_accepted_simulation", Boolean),
    Column("simulation_completed", Boolean),
    Column("simulation_end_time", String(32)),
    Column("post_questionnaire", JSON(none_as_null=True)),
    Column("has_report", Boolean, nullable=False, default=False),
    Column("risk_flagged_at", String(32), index=True),
    Column("safety", JSON(none_as_null=True)),
    Column("metadata", JSON),
)

messages = Table(
    "messages", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("session_id", String(40), ForeignKey("sessions.session_id"), nullable=False, index=True),
    Column("role", String(20), nullable=False),
    Column("content", Text, nullable=False),
    Column("timestamp", String(32), nullable=False),
    Column("tags", JSON, nullable=False),
    Column("tag_confidence", Float),
)

reports = Table(
    "reports", metadata,
    Column("report_id", String(60), primary_key=True),
    Column("session_id", String(40), ForeignKey("sessions.session_id"), nullable=False, index=True),
    Column("user_id", String(64), nullable=False, index=True),
    Column("user_name", String(200), nullable=False),
    Column("generated_at", String(32), nullable=False, index=True),
    Column("content", JSON, nullable=False),
)

simulations = Table(
    "simulations", metadata,
    Column("simulation_id", String(40), primary_key=True),
    Column("simulation_type", String(100), nullable=False, unique=True),
    Column("simulation_code", String(100), nullable=False),
    Column("description", Text),
    Column("duration_minutes", Integer),
    Column("intensity_levels", JSON),
    Column("vr_assets", JSON),
    Column("created_at", String(32), nullable=False),
    Column("updated_at", String(32), nullable=False),
)

admins = Table(
    "admins", metadata,
    Column("admin_id", String(40), primary_key=True),
    Column("username", String(100), nullable=False, unique=True),
    Column("password_hash", String(200), nullable=False),
    Column("is_active", Boolean, nullable=False, default=True),
    Column("created_at", String(32), nullable=False),
    Column("last_login", String(32)),
    Column("expires_at", String(32)),
)

downloads = Table(
    "downloads", metadata,
    Column("download_id", String(40), primary_key=True),
    Column("user_id", String(64), nullable=False, index=True),
    Column("session_id", String(40), nullable=False),
    Column("report_id", String(60), nullable=False),
    Column("download_type", String(20), nullable=False),
    Column("timestamp", String(32), nullable=False, index=True),
)


model_runs = Table(
    "model_runs", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("session_id", String(40), ForeignKey("sessions.session_id"), nullable=False, index=True),
    Column("step", String(20), nullable=False),
    Column("engine", String(40), nullable=False),
    Column("milliseconds", Float, nullable=False),
    Column("result", String(200)),
    Column("confidence", Float),
    Column("ok", Boolean, nullable=False),
    Column("timestamp", String(32), nullable=False),
)


def _now() -> str:
    return datetime.utcnow().isoformat()


def ensure_str_keys(d):
    """Recursively convert all dict keys to strings, as JSON requires."""
    if isinstance(d, dict):
        return {str(k): ensure_str_keys(v) for k, v in d.items()}
    if isinstance(d, list):
        return [ensure_str_keys(i) for i in d]
    return d


class DatabaseManager:
    """All reads and writes. Errors are raised, never reported as "not found"."""

    def __init__(self):
        self.engine: Optional[AsyncEngine] = None

    # ========================= CONNECTION =========================

    @property
    def is_connected(self) -> bool:
        return self.engine is not None

    async def connect(self):
        """Open the database, creating the file and tables on first use."""
        url = make_url(settings.DATABASE_URL)
        is_sqlite = url.get_backend_name() == "sqlite"
        if is_sqlite and url.database and url.database != ":memory:":
            Path(url.database).parent.mkdir(parents=True, exist_ok=True)
        engine = create_async_engine(url, pool_pre_ping=not is_sqlite)

        if is_sqlite:
            @event.listens_for(engine.sync_engine, "connect")
            def configure(connection, _record):
                cursor = connection.cursor()
                cursor.execute("PRAGMA journal_mode=WAL")  # reads never wait for a write
                cursor.execute("PRAGMA busy_timeout=10000")
                cursor.execute("PRAGMA foreign_keys=ON")
                cursor.close()

        try:
            async with engine.begin() as connection:
                await connection.run_sync(metadata.create_all)
        except Exception as e:
            await engine.dispose()
            logger.error(f"Failed to open the database: {type(e).__name__}: {str(e)[:300]}")
            raise
        self.engine = engine
        logger.info(f"Database ready ({url.get_backend_name()})")

    async def disconnect(self):
        if self.engine:
            await self.engine.dispose()
            self.engine = None

    async def reset(self):
        """Delete every table and create them again, empty."""
        async with self.engine.begin() as connection:
            await connection.run_sync(metadata.drop_all)
            await connection.run_sync(metadata.create_all)

    async def check_connection(self) -> bool:
        try:
            async with self.engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return True
        except Exception as e:
            logger.error(f"Database connection check failed: {e}")
            return False

    # ========================= HELPERS =========================

    @asynccontextmanager
    async def _write(self):
        async with self.engine.begin() as connection:
            yield connection

    async def _all(self, query) -> List[Dict[str, Any]]:
        async with self.engine.connect() as connection:
            return [dict(row) for row in (await connection.execute(query)).mappings()]

    async def _one(self, query) -> Optional[Dict[str, Any]]:
        rows = await self._all(query.limit(1))
        return rows[0] if rows else None

    async def _count(self, table, *conditions) -> int:
        async with self.engine.connect() as connection:
            query = select(func.count()).select_from(table).where(*conditions)
            return (await connection.execute(query)).scalar_one()

    async def _with_messages(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Attach each session's conversation, in order."""
        by_id = {row["session_id"]: row for row in rows}
        for row in rows:
            row["conversation"] = []
            row["conversation_id"] = str(row["conversation_id"])
        ids = list(by_id)
        for start in range(0, len(ids), 500):
            query = (
                select(messages).where(messages.c.session_id.in_(ids[start:start + 500]))
                .order_by(messages.c.id)
            )
            for message in await self._all(query):
                message.pop("id")
                by_id[message.pop("session_id")]["conversation"].append(message)
        return rows

    # ========================= USERS =========================

    async def create_vr_user(
        self, name: str, user_id: str, email: Optional[str] = None
    ) -> Dict[str, Any]:
        """Register a headset user, who has no password."""
        async with self._write() as connection:
            await connection.execute(insert(users).values(
                user_id=user_id, name=name, email=email, user_type="vr", created_at=_now()
            ))
        logger.info(f"VR user created: {user_id}")
        return await self.get_user(user_id)

    async def create_dashboard_user(
        self,
        name: str,
        username: str,
        password: str,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        notes: Optional[str] = None,
        visitor: bool = False
    ) -> Dict[str, Any]:
        """Create a user who signs in on the website, and can also use VR."""
        password_hash = hash_password(password)
        # Short IDs collide, so try others until one is free
        for _ in range(200):
            user_id = generate_visitor_id() if visitor else generate_user_id()
            if await self.get_user(user_id):
                continue
            try:
                async with self._write() as connection:
                    await connection.execute(insert(users).values(
                        user_id=user_id, name=name, username=username,
                        password_hash=password_hash, email=email, phone=phone, notes=notes,
                        user_type="dashboard", created_at=_now()
                    ))
            except IntegrityError:
                if await self.get_user_by_username(username):
                    raise
                continue
            logger.info(f"Dashboard user created: {user_id}")
            return await self.get_user(user_id)
        raise RuntimeError("No free user ID is available")

    async def _touch_login(self, user_id: str) -> None:
        async with self._write() as connection:
            await connection.execute(
                update(users).where(users.c.user_id == user_id).values(last_login=_now())
            )

    async def verify_vr_user(self, name: str, user_id: str) -> Optional[Dict[str, Any]]:
        """
        Check a spoken name and ID. Users created on the dashboard can also log in
        to VR. Returns None when the ID is unknown, and raises PermissionError when
        the name does not match or the account is deactivated.
        """
        user = await self.get_user(user_id)
        if not user:
            return None

        # Speech recognition varies case, spacing and punctuation
        def simplify(value: str) -> str:
            return "".join(c for c in value.lower() if c.isalnum())

        if simplify(user["name"]) != simplify(name):
            logger.warning(f"VR login refused, name does not match: {user_id}")
            raise PermissionError("Name and user ID do not match")
        if not user["is_active"]:
            logger.warning(f"Inactive user attempted VR login: {user_id}")
            raise PermissionError("Account deactivated")
        await self._touch_login(user_id)
        return user

    async def verify_dashboard_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        user = await self._one(select(users).where(
            users.c.username == username, users.c.user_type == "dashboard"
        ))
        if not user or not user["is_active"] or not verify_password(password, user["password_hash"]):
            logger.warning("Dashboard login refused")
            return None
        await self._touch_login(user["user_id"])
        user.pop("password_hash")
        return user

    async def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get any user by ID, without the password hash."""
        user = await self._one(select(users).where(users.c.user_id == user_id))
        if user:
            user.pop("password_hash")
        return user

    async def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        user = await self._one(select(users).where(users.c.username == username))
        if user:
            user.pop("password_hash")
        return user

    async def get_all_users(
        self,
        skip: int = 0,
        limit: int = 100,
        include_inactive: bool = False,
        user_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """user_type: 'vr', 'dashboard', or None for all"""
        query = select(users).order_by(users.c.created_at.desc()).offset(skip).limit(limit)
        if not include_inactive:
            query = query.where(users.c.is_active.is_(True))
        if user_type:
            query = query.where(users.c.user_type == user_type)
        rows = await self._all(query)
        for row in rows:
            row.pop("password_hash")
        return rows

    async def update_user(self, user_id: str, update_data: Dict[str, Any]) -> bool:
        async with self._write() as connection:
            result = await connection.execute(
                update(users).where(users.c.user_id == user_id).values(**update_data)
            )
        return result.rowcount > 0

    async def deactivate_user(self, user_id: str) -> bool:
        return await self.update_user(user_id, {"is_active": False})

    async def activate_user(self, user_id: str) -> bool:
        return await self.update_user(user_id, {"is_active": True})

    # ========================= SESSIONS =========================

    async def create_session(self, session_data: Dict[str, Any]) -> Dict[str, Any]:
        """Start a VR or web session. The database numbers the conversation."""
        session_id = f"SESSION_{uuid.uuid4().hex[:16].upper()}"
        user_id = session_data["user_id"]
        async with self._write() as connection:
            await connection.execute(insert(sessions).values({
                "session_id": session_id,
                "user_id": user_id,
                "user_name": session_data["user_name"],
                "session_type": session_data.get("session_type", "vr"),
                "status": "active",
                "start_time": _now(),
                "metadata": session_data.get("metadata", {}),
            }))
            await connection.execute(
                update(users).where(users.c.user_id == user_id)
                .values(total_sessions=users.c.total_sessions + 1)
            )
        logger.info(f"Session created: {session_id}")
        return await self.get_session(session_id)

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        rows = await self._all(select(sessions).where(sessions.c.session_id == session_id))
        return (await self._with_messages(rows))[0] if rows else None

    async def update_session(self, session_id: str, update_data: Dict[str, Any]) -> bool:
        """Update session fields. Returns False when the session does not exist."""
        async with self._write() as connection:
            result = await connection.execute(
                update(sessions).where(sessions.c.session_id == session_id)
                .values(ensure_str_keys(update_data))
            )
        return result.rowcount > 0

    async def add_conversation_messages(
        self, session_id: str, new_messages: List[Dict[str, Any]]
    ) -> None:
        """Append messages in one transaction, so a turn is never half saved."""
        now = _now()
        async with self._write() as connection:
            result = await connection.execute(
                update(sessions).where(sessions.c.session_id == session_id).values(last_activity=now)
            )
            if result.rowcount == 0:
                raise LookupError(f"Session not found: {session_id}")
            await connection.execute(insert(messages), [
                {
                    "session_id": session_id, "role": m["role"], "content": m["content"],
                    "timestamp": now, "tags": m.get("tags") or [],
                }
                for m in new_messages
            ])

    async def add_conversation_message(
        self, session_id: str, role: str, content: str, tags: Optional[List[str]] = None
    ) -> bool:
        await self.add_conversation_messages(
            session_id, [{"role": role, "content": content, "tags": tags}]
        )
        return True

    async def save_message_tags(self, session_id: str, conversation: List[Dict[str, Any]]) -> None:
        """Store the tags of a conversation read earlier with get_session."""
        async with self._write() as connection:
            ids = (await connection.execute(
                select(messages.c.id).where(messages.c.session_id == session_id)
                .order_by(messages.c.id)
            )).scalars().all()
            for message_id, message in zip(ids, conversation):
                await connection.execute(
                    update(messages).where(messages.c.id == message_id).values(
                        tags=message.get("tags") or [],
                        tag_confidence=message.get("tag_confidence")
                    )
                )

    async def add_model_run(self, run: Dict[str, Any]) -> None:
        async with self._write() as connection:
            await connection.execute(insert(model_runs), [{**run, "timestamp": _now()}])

    async def get_model_runs(self, session_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Runs in the order they happened, for one session or for all."""
        query = select(model_runs).order_by(model_runs.c.id)
        if session_id:
            query = query.where(model_runs.c.session_id == session_id)
        return await self._all(query)

    async def flag_session_risk(self, session_id: str, category: str) -> None:
        """Record an emergency escalation. A flag is never cleared automatically."""
        now = _now()
        async with self._write() as connection:
            # Writing first takes the lock, so two flags cannot overwrite each other
            await connection.execute(
                update(sessions).where(sessions.c.session_id == session_id)
                .values(risk_flagged_at=func.coalesce(sessions.c.risk_flagged_at, now))
            )
            current = (await connection.execute(
                select(sessions.c.safety).where(sessions.c.session_id == session_id)
            )).scalar_one_or_none()
            safety = current or {
                "flagged": True, "category": category, "first_flagged_at": now, "events": []
            }
            safety = {**safety, "events": [*safety["events"], {"category": category, "timestamp": now}]}
            await connection.execute(
                update(sessions).where(sessions.c.session_id == session_id).values(safety=safety)
            )

    async def get_flagged_sessions(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Sessions with an emergency escalation, newest first"""
        c = sessions.c
        return await self._all(
            select(c.session_id, c.user_id, c.user_name, c.session_type, c.start_time, c.status, c.safety)
            .where(c.risk_flagged_at.is_not(None)).order_by(c.risk_flagged_at.desc()).limit(limit)
        )

    async def get_conversation_history(self, session_id: str) -> List[Dict[str, Any]]:
        session = await self.get_session(session_id)
        return session["conversation"] if session else []

    async def get_user_sessions(
        self, user_id: str, limit: int = 10, session_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """session_type: 'vr', 'web', or None for all. Newest first."""
        query = (
            select(sessions).where(sessions.c.user_id == user_id)
            .order_by(sessions.c.start_time.desc()).limit(limit)
        )
        if session_type:
            query = query.where(sessions.c.session_type == session_type)
        return await self._with_messages(await self._all(query))

    async def get_all_sessions(
        self,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        session_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        query = select(sessions).order_by(sessions.c.start_time.desc()).offset(skip).limit(limit)
        if status:
            query = query.where(sessions.c.status == status)
        if session_type:
            query = query.where(sessions.c.session_type == session_type)
        return await self._with_messages(await self._all(query))

    async def end_session(self, session_id: str) -> bool:
        async with self._write() as connection:
            result = await connection.execute(
                update(sessions)
                .where(sessions.c.session_id == session_id, sessions.c.status == "active")
                .values(status="ended", end_time=_now())
            )
        return result.rowcount > 0

    # ========================= SIMULATIONS =========================

    async def create_simulation(self, simulation_data: Dict[str, Any]) -> Dict[str, Any]:
        now = _now()
        row = {
            "simulation_id": f"SIM_{uuid.uuid4().hex[:12].upper()}",
            "simulation_type": simulation_data["simulation_type"],
            "simulation_code": simulation_data["simulation_code"],
            "description": simulation_data.get("description", ""),
            "duration_minutes": simulation_data.get("duration_minutes", 2),
            "intensity_levels": simulation_data.get(
                "intensity_levels", ["mild", "moderate", "hard", "extreme"]
            ),
            "vr_assets": simulation_data.get("vr_assets", {}),
            "created_at": now,
            "updated_at": now,
        }
        async with self._write() as connection:
            await connection.execute(insert(simulations).values(row))
        return row

    async def get_simulation_by_type(self, simulation_type: str) -> Optional[Dict[str, Any]]:
        return await self._one(
            select(simulations).where(simulations.c.simulation_type == simulation_type)
        )

    async def get_all_simulations(self) -> List[Dict[str, Any]]:
        return await self._all(select(simulations))

    # ========================= REPORTS =========================

    async def save_final_report(self, session_id: str, report_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a report. Generating it again replaces the earlier one."""
        report = ensure_str_keys(report_data)
        row = {
            "session_id": session_id,
            "user_id": report["user_info"]["user_id"],
            "user_name": report["user_info"]["user_name"],
            "generated_at": report["generated_at"],
            "content": report,
        }
        matches = reports.c.report_id == report["report_id"]
        async with self._write() as connection:
            result = await connection.execute(update(reports).where(matches).values(row))
            if result.rowcount == 0:
                await connection.execute(insert(reports).values(report_id=report["report_id"], **row))
            await connection.execute(
                update(sessions).where(sessions.c.session_id == session_id).values(has_report=True)
            )
        return report

    async def get_final_report(self, session_id: str) -> Optional[Dict[str, Any]]:
        row = await self._one(
            select(reports.c.content).where(reports.c.session_id == session_id)
            .order_by(reports.c.generated_at.desc())
        )
        return row["content"] if row else None

    async def get_user_reports(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        rows = await self._all(
            select(reports.c.content).where(reports.c.user_id == user_id)
            .order_by(reports.c.generated_at.desc()).limit(limit)
        )
        return [row["content"] for row in rows]

    # ========================= ADMINS =========================

    async def create_admin(self, username: str, password: str) -> Dict[str, Any]:
        row = {
            "admin_id": f"ADMIN_{uuid.uuid4().hex[:8].upper()}",
            "username": username,
            "is_active": True,
            "created_at": _now(),
            "last_login": None,
            "expires_at": (
                datetime.utcnow() + timedelta(hours=settings.ADMIN_CREDENTIAL_HOURS)
            ).isoformat(),
        }
        async with self._write() as connection:
            await connection.execute(
                insert(admins).values(password_hash=hash_password(password), **row)
            )
        logger.info(f"Admin created: {username}")
        return row

    async def verify_admin(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        admin = await self._one(select(admins).where(admins.c.username == username))
        if not admin or not verify_password(password, admin.pop("password_hash")):
            return None
        if not admin["is_active"]:
            return None
        if admin["expires_at"] and admin["expires_at"] < _now():
            logger.warning(f"Expired admin credentials used: {username}")
            return None
        async with self._write() as connection:
            await connection.execute(
                update(admins).where(admins.c.admin_id == admin["admin_id"]).values(last_login=_now())
            )
        return admin

    # ========================= DOWNLOADS =========================

    async def track_report_download(
        self, user_id: str, session_id: str, report_id: str, download_type: str = "pdf"
    ) -> Dict[str, Any]:
        row = {
            "download_id": f"DL_{uuid.uuid4().hex[:12].upper()}",
            "user_id": user_id,
            "session_id": session_id,
            "report_id": report_id,
            "download_type": download_type,
            "timestamp": _now(),
        }
        async with self._write() as connection:
            await connection.execute(insert(downloads).values(row))
            await connection.execute(
                update(users).where(users.c.user_id == user_id)
                .values(total_downloads=users.c.total_downloads + 1)
            )
        return row

    async def get_user_downloads(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        return await self._all(
            select(downloads).where(downloads.c.user_id == user_id)
            .order_by(downloads.c.timestamp.desc()).limit(limit)
        )

    # ========================= STATISTICS =========================

    async def get_stats(self) -> Dict[str, Any]:
        """Row counts"""
        return {
            "users_count": await self._count(users),
            "vr_users_count": await self._count(users, users.c.user_type == "vr"),
            "dashboard_users_count": await self._count(users, users.c.user_type == "dashboard"),
            "sessions_count": await self._count(sessions),
            "vr_sessions_count": await self._count(sessions, sessions.c.session_type == "vr"),
            "web_sessions_count": await self._count(sessions, sessions.c.session_type == "web"),
            "active_sessions": await self._count(sessions, sessions.c.status == "active"),
            "reports_count": await self._count(reports),
            "simulations_count": await self._count(simulations),
            "downloads_count": await self._count(downloads),
        }

    async def _average_minutes(self) -> float:
        rows = await self._all(
            select(sessions.c.start_time, sessions.c.end_time)
            .where(sessions.c.status == "completed", sessions.c.end_time.is_not(None))
        )
        minutes = [
            (datetime.fromisoformat(r["end_time"]) - datetime.fromisoformat(r["start_time"]))
            .total_seconds() / 60 for r in rows
        ]
        return round(sum(minutes) / len(minutes), 2) if minutes else 0.0

    async def get_dashboard_statistics(self) -> Dict[str, Any]:
        """Totals for the admin dashboard, VR and web together"""
        now = datetime.utcnow()
        today = now.replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
        week = (now - timedelta(days=7)).isoformat()
        month = (now - timedelta(days=30)).isoformat()
        started = sessions.c.start_time
        total_users = await self._count(users)
        active_users = await self._count(users, users.c.is_active.is_(True))
        session_count = func.count().label("session_count")
        return {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": total_users - active_users,
            "new_users_this_week": await self._count(users, users.c.created_at >= week),
            "total_sessions": await self._count(sessions),
            "active_sessions": await self._count(sessions, sessions.c.status == "active"),
            "completed_sessions": await self._count(sessions, sessions.c.status == "completed"),
            "total_reports_generated": await self._count(reports),
            "total_downloads": await self._count(downloads),
            "sessions_today": await self._count(sessions, started >= today),
            "sessions_this_week": await self._count(sessions, started >= week),
            "sessions_this_month": await self._count(sessions, started >= month),
            "average_session_duration": await self._average_minutes(),
            "most_active_users": await self._all(
                select(sessions.c.user_id, func.max(sessions.c.user_name).label("user_name"), session_count)
                .group_by(sessions.c.user_id)
                .order_by(session_count.desc(), sessions.c.user_id).limit(5)
            ),
        }

    async def get_system_statistics(self) -> Dict[str, Any]:
        async with self.engine.connect() as connection:
            conversations = (await connection.execute(
                select(func.count(func.distinct(messages.c.session_id)))
            )).scalar_one()
        return {
            "total_users": await self._count(users),
            "total_sessions": await self._count(sessions),
            "active_sessions": await self._count(sessions, sessions.c.status == "active"),
            "completed_sessions": await self._count(sessions, sessions.c.status == "completed"),
            "total_conversations": conversations,
            "average_session_duration_minutes": await self._average_minutes(),
        }

    async def get_user_statistics(self, user_id: str) -> Dict[str, Any]:
        user = await self.get_user(user_id)
        if not user:
            return {}
        mine = sessions.c.user_id == user_id
        total = await self._count(sessions, mine)
        completed = await self._count(sessions, mine, sessions.c.status == "completed")
        latest = await self._one(
            select(sessions.c.start_time).where(mine).order_by(sessions.c.start_time.desc())
        )
        return {
            "user_id": user_id,
            "user_name": user["name"],
            "total_sessions": total,
            "completed_sessions": completed,
            "success_rate": round(completed / total * 100, 2) if total else 0,
            "last_session": latest["start_time"] if latest else None,
        }

    async def get_recent_activity(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Recent logins, sessions, reports and downloads for admin monitoring"""
        activities = []

        def add(kind, key, row, timestamp, description, details):
            activities.append({
                "activity_id": f"{kind}:{key}",
                "activity_type": kind,
                "action": kind,
                "description": description,
                "user_id": row["user_id"],
                "user_name": row["user_name"] or "Unknown",
                "timestamp": timestamp,
                "details": details,
            })

        u, s, r, d = users.c, sessions.c, reports.c, downloads.c
        for row in await self._all(
            select(u.user_id, u.name.label("user_name"), u.last_login, u.user_type)
            .where(u.last_login.is_not(None)).order_by(u.last_login.desc()).limit(limit)
        ):
            add("login", row["user_id"], row, row["last_login"], "Logged in",
                {"user_type": row["user_type"]})
        for row in await self._all(
            select(s.session_id, s.user_id, s.user_name, s.start_time, s.session_type)
            .order_by(s.start_time.desc()).limit(limit)
        ):
            kind = "VR" if row["session_type"] == "vr" else "web"
            add("session_created", row["session_id"], row, row["start_time"],
                f"Started a {kind} session",
                {"session_id": row["session_id"], "session_type": row["session_type"]})
        for row in await self._all(
            select(r.report_id, r.session_id, r.user_id, r.user_name, r.generated_at)
            .order_by(r.generated_at.desc()).limit(limit)
        ):
            add("report_generated", row["report_id"], row, row["generated_at"],
                "Generated a report", {"session_id": row["session_id"]})
        for row in await self._all(
            select(downloads, u.name.label("user_name"))
            .join_from(downloads, users, d.user_id == u.user_id, isouter=True)
            .order_by(d.timestamp.desc()).limit(limit)
        ):
            add("report_downloaded", row["download_id"], row, row["timestamp"],
                "Downloaded a report", {"session_id": row["session_id"]})

        activities.sort(key=lambda a: a["timestamp"], reverse=True)
        return activities[:limit]


# Initialize global database manager
db_manager = DatabaseManager()
