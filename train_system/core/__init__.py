"""
Core module for ITMS system.

This module contains the core functionality for the Indigenous Track Monitoring System.
"""

from .config import Settings, get_settings
from .data_acquisition import DataAcquisitionManager, SensorData
from .processing import ProcessingEngine, ProcessedData
from .storage import StorageManager
from .database import DatabaseManager, init_database, get_database_manager, shutdown_database
from .logging import setup_logging, get_logger

__all__ = [
    "Settings",
    "get_settings",
    "DataAcquisitionManager",
    "SensorData",
    "ProcessingEngine",
    "ProcessedData",
    "StorageManager",
    "DatabaseManager",
    "init_database",
    "get_database_manager",
    "shutdown_database",
    "setup_logging",
    "get_logger"
]











