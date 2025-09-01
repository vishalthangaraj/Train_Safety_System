"""
Database module for ITMS system.

This module handles database initialization, connection management,
and provides database utilities for the ITMS system.
"""

import asyncio
import logging
from typing import Optional
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncEngine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from core.config import Settings


class DatabaseManager:
    """Database manager for ITMS system."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        self.engine: Optional[AsyncEngine] = None
        self.session_factory = None
        self.is_initialized = False
        
    async def initialize(self):
        """Initialize the database connection."""
        try:
            # Create async engine
            database_url = self.settings.database.url.replace('postgresql://', 'postgresql+asyncpg://')
            
            self.engine = create_async_engine(
                database_url,
                echo=self.settings.database.echo,
                pool_size=self.settings.database.pool_size,
                max_overflow=self.settings.database.max_overflow,
                pool_pre_ping=True,
                pool_recycle=3600
            )
            
            # Create session factory
            self.session_factory = sessionmaker(
                self.engine,
                expire_on_commit=False
            )
            
            # Test connection
            await self._test_connection()
            
            self.is_initialized = True
            self.logger.info("Database initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise
            
    async def _test_connection(self):
        """Test database connection."""
        try:
            async with self.engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            self.logger.info("Database connection test successful")
            
        except Exception as e:
            self.logger.error(f"Database connection test failed: {e}")
            raise
            
    async def get_session(self):
        """Get a database session."""
        if not self.is_initialized:
            raise RuntimeError("Database not initialized")
            
        return self.session_factory()
        
    async def execute_query(self, query: str, params: dict = None):
        """Execute a raw SQL query."""
        try:
            async with self.engine.begin() as conn:
                result = await conn.execute(text(query), params or {})
                return result
                
        except Exception as e:
            self.logger.error(f"Error executing query: {e}")
            raise
            
    async def execute_many(self, query: str, params_list: list):
        """Execute a query with multiple parameter sets."""
        try:
            async with self.engine.begin() as conn:
                for params in params_list:
                    await conn.execute(text(query), params)
                    
        except Exception as e:
            self.logger.error(f"Error executing batch query: {e}")
            raise
            
    async def check_health(self) -> bool:
        """Check database health."""
        try:
            async with self.engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                return result is not None
                
        except Exception as e:
            self.logger.error(f"Database health check failed: {e}")
            return False
            
    async def get_database_info(self) -> dict:
        """Get database information."""
        try:
            info = {
                "database_url": self.settings.database.url,
                "pool_size": self.settings.database.pool_size,
                "max_overflow": self.settings.database.max_overflow,
                "is_initialized": self.is_initialized
            }
            
            if self.engine:
                info["pool_status"] = {
                    "checked_in": self.engine.pool.checkedin(),
                    "checked_out": self.engine.pool.checkedout(),
                    "overflow": self.engine.pool.overflow(),
                    "invalid": self.engine.pool.invalid()
                }
                
            return info
            
        except Exception as e:
            self.logger.error(f"Error getting database info: {e}")
            return {"error": str(e)}
            
    async def shutdown(self):
        """Shutdown the database connection."""
        try:
            if self.engine:
                await self.engine.dispose()
            self.logger.info("Database shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error shutting down database: {e}")


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


async def init_database(settings: Settings) -> DatabaseManager:
    """Initialize the global database manager."""
    global _db_manager
    
    if _db_manager is None:
        _db_manager = DatabaseManager(settings)
        await _db_manager.initialize()
        
    return _db_manager


async def get_database_manager() -> DatabaseManager:
    """Get the global database manager instance."""
    if _db_manager is None:
        raise RuntimeError("Database not initialized. Call init_database() first.")
        
    return _db_manager


async def shutdown_database():
    """Shutdown the global database manager."""
    global _db_manager
    
    if _db_manager:
        await _db_manager.shutdown()
        _db_manager = None











