from fastapi import APIRouter

from .routes import analysis, health, reference, simulation

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(simulation.router)
api_router.include_router(analysis.router)
api_router.include_router(reference.router)
