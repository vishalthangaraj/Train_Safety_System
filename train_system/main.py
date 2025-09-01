#!/usr/bin/env python3
"""
Indigenous Contactless Integrated Track Monitoring System (ITMS)
Main Application Entry Point

This module serves as the primary entry point for the ITMS system,
orchestrating all subsystems and providing system-wide control.
"""

import asyncio
import logging
import signal
import sys
from pathlib import Path
from typing import Dict, Any

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from core.config import Settings, get_settings
from core.database import init_database
from core.logging import setup_logging, log_system_startup, log_system_shutdown
from api.routes import api_router, initialize_api_routes
from subsystems.track_geometry import TrackGeometrySubsystem
from subsystems.rail_profile import RailProfileSubsystem
from subsystems.condition_monitoring import ConditionMonitoringSubsystem
from subsystems.acceleration import AccelerationSubsystem
from subsystems.infringement import InfringementSubsystem
from subsystems.video_recording import VideoRecordingSubsystem
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine
from core.storage import StorageManager

# Global variables for system components
app = FastAPI(
    title="ITMS - Indigenous Track Monitoring System",
    description="Comprehensive track monitoring system for Indian Railways",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# System components
subsystems: Dict[str, Any] = {}
data_acquisition: DataAcquisitionManager = None
processing_engine: ProcessingEngine = None
storage_manager: StorageManager = None
database_manager = None

def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Include API routes
    app.include_router(api_router, prefix="/api/v1")
    
    # Mount static files for web interface
    static_path = Path(__file__).parent / "web_interface" / "static"
    if static_path.exists():
        app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    
    return app

async def initialize_subsystems(settings: Settings):
    """Initialize all ITMS subsystems."""
    global subsystems, data_acquisition, processing_engine, storage_manager, database_manager
    
    logger = logging.getLogger(__name__)
    logger.info("Initializing ITMS subsystems...")
    
    try:
        # Initialize database manager
        database_manager = await init_database(settings)
        
        # Initialize storage manager
        storage_manager = StorageManager(settings)
        await storage_manager.initialize()
        
        # Initialize data acquisition manager
        data_acquisition = DataAcquisitionManager(settings)
        await data_acquisition.initialize()
        
        # Initialize processing engine
        processing_engine = ProcessingEngine(settings)
        await processing_engine.initialize()
        
        # Initialize individual subsystems
        subsystems["track_geometry"] = TrackGeometrySubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        subsystems["rail_profile"] = RailProfileSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        subsystems["condition_monitoring"] = ConditionMonitoringSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        subsystems["acceleration"] = AccelerationSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        subsystems["infringement"] = InfringementSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        subsystems["video_recording"] = VideoRecordingSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        
        # Initialize API routes with subsystem instances
        initialize_api_routes(
            subsystems["track_geometry"],
            subsystems["rail_profile"],
            subsystems["condition_monitoring"],
            subsystems["acceleration"],
            subsystems["infringement"],
            subsystems["video_recording"],
            storage_manager
        )
        
        # Start all subsystems
        for name, subsystem in subsystems.items():
            await subsystem.start()
            logger.info(f"Started {name} subsystem")
            
    except Exception as e:
        logger.error(f"Failed to initialize subsystems: {e}")
        raise

async def shutdown_subsystems():
    """Shutdown all ITMS subsystems gracefully."""
    global subsystems, data_acquisition, processing_engine, storage_manager, database_manager
    
    logger = logging.getLogger(__name__)
    logger.info("Shutting down ITMS subsystems...")
    
    # Stop all subsystems
    for name, subsystem in subsystems.items():
        try:
            await subsystem.stop()
            logger.info(f"Stopped {name} subsystem")
        except Exception as e:
            logger.error(f"Error stopping {name} subsystem: {e}")
    
    # Stop core components
    if processing_engine:
        await processing_engine.shutdown()
    if data_acquisition:
        await data_acquisition.shutdown()
    if storage_manager:
        await storage_manager.shutdown()
    if database_manager:
        await database_manager.shutdown()

@app.on_event("startup")
async def startup_event():
    """Application startup event handler."""
    settings = get_settings()
    
    # Setup logging
    setup_logging(settings)
    logger = logging.getLogger(__name__)
    logger.info("Starting ITMS application...")
    
    # Log system startup information
    log_system_startup(settings)
    
    # Initialize subsystems
    await initialize_subsystems(settings)
    
    logger.info("ITMS application started successfully")

@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event handler."""
    await shutdown_subsystems()
    log_system_shutdown()
    logging.getLogger(__name__).info("ITMS application shutdown complete")

# System control endpoints
@app.get("/")
async def root():
    """Root endpoint with system status."""
    return {
        "system": "ITMS - Indigenous Track Monitoring System",
        "version": "1.0.0",
        "status": "operational",
        "subsystems": list(subsystems.keys())
    }

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check if all subsystems are operational
        subsystem_status = {}
        for name, subsystem in subsystems.items():
            subsystem_status[name] = await subsystem.get_status()
        
        return {
            "status": "healthy",
            "subsystems": subsystem_status,
            "timestamp": asyncio.get_event_loop().time()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Health check failed: {e}")

@app.post("/system/start")
async def start_system():
    """Start the entire ITMS system."""
    try:
        for name, subsystem in subsystems.items():
            await subsystem.start()
        return {"message": "System started successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start system: {e}")

@app.post("/system/stop")
async def stop_system():
    """Stop the entire ITMS system."""
    try:
        for name, subsystem in subsystems.items():
            await subsystem.stop()
        return {"message": "System stopped successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to stop system: {e}")

def signal_handler(signum, frame):
    """Handle system signals for graceful shutdown."""
    logger = logging.getLogger(__name__)
    logger.info(f"Received signal {signum}, initiating graceful shutdown...")
    
    # Schedule shutdown
    asyncio.create_task(shutdown_subsystems())
    sys.exit(0)

def main():
    """Main application entry point."""
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Create the application
    create_app()
    
    # Get settings
    settings = get_settings()
    
    # Start the server
    uvicorn.run(
        "main:app",
        host=settings.api.host,
        port=settings.api.port,
        reload=settings.app.debug,
        log_level=settings.logging.level.lower(),
        access_log=True
    )

if __name__ == "__main__":
    main()
