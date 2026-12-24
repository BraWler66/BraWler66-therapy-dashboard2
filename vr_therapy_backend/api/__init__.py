"""The web API. Importing it registers every website route."""

from api import admin_accounts, visitor, web_sessions, admin_overview  # noqa: F401
from api.router import dashboard_router  # noqa: F401
