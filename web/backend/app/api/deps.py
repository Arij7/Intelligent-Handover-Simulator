"""Dependances FastAPI : acces au gestionnaire MATLAB et aux reglages."""

from fastapi import Request

from app.core.config import Settings
from app.core.matlab_manager import MatlabManager


def get_manager(request: Request) -> MatlabManager:
    return request.app.state.matlab_manager


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings
