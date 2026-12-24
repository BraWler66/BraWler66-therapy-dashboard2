"""Looks up the code Unity uses to load a place."""

from config import settings
from session import simulations
from storage.database import db_manager


class SimulationService:
    """Looks up the code Unity uses to load a simulation"""

    async def get_simulation_code(self, simulation_type: str) -> str:
        simulation = await db_manager.get_simulation_by_type(simulation_type)
        if simulation and simulation.get("simulation_code"):
            return simulation["simulation_code"]
        entry = simulations.CATALOGUE.get(simulation_type)
        return entry["code"] if entry else settings.DEFAULT_SIMULATION_CODE


simulation_service = SimulationService()
