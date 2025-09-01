"""
API module for ITMS system.

This module contains the REST API functionality for the Indigenous Track Monitoring System.
"""

from .routes import api_router, initialize_api_routes

__all__ = [
    "api_router",
    "initialize_api_routes"
]











