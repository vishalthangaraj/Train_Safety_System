"""
API Routes for ITMS system.

This module provides REST API endpoints for system control,
data access, and monitoring functionality.
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from fastapi import APIRouter, HTTPException, BackgroundTasks, Query, Depends
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from core.config import Settings, get_settings
from core.logging import get_logger
from subsystems.track_geometry import TrackGeometrySubsystem
from subsystems.rail_profile import RailProfileSubsystem
from subsystems.condition_monitoring import ConditionMonitoringSubsystem
from subsystems.acceleration import AccelerationSubsystem
from subsystems.infringement import InfringementSubsystem
from subsystems.video_recording import VideoRecordingSubsystem
from core.storage import StorageManager


# Create API router
api_router = APIRouter(prefix="/api/v1", tags=["ITMS API"])

# Global subsystem instances (will be set during initialization)
track_geometry_subsystem: Optional[TrackGeometrySubsystem] = None
rail_profile_subsystem: Optional[RailProfileSubsystem] = None
condition_monitoring_subsystem: Optional[ConditionMonitoringSubsystem] = None
acceleration_subsystem: Optional[AccelerationSubsystem] = None
infringement_subsystem: Optional[InfringementSubsystem] = None
video_recording_subsystem: Optional[VideoRecordingSubsystem] = None
storage_manager: Optional[StorageManager] = None

# Pydantic models for API requests/responses
class SystemStatusResponse(BaseModel):
    """System status response model."""
    status: str = Field(..., description="System status")
    timestamp: datetime = Field(..., description="Status timestamp")
    subsystems: Dict[str, Dict[str, Any]] = Field(..., description="Subsystem statuses")
    uptime: float = Field(..., description="System uptime in seconds")
    version: str = Field(..., description="System version")


class SubsystemStatusResponse(BaseModel):
    """Subsystem status response model."""
    name: str = Field(..., description="Subsystem name")
    status: str = Field(..., description="Subsystem status")
    is_running: bool = Field(..., description="Whether subsystem is running")
    measurement_count: int = Field(..., description="Number of measurements taken")
    last_measurement: Optional[datetime] = Field(None, description="Last measurement time")
    error_count: int = Field(0, description="Number of errors encountered")


class DataExportRequest(BaseModel):
    """Data export request model."""
    data_type: str = Field(..., description="Type of data to export")
    format: str = Field(..., description="Export format (CSV, XML)")
    start_chainage: Optional[float] = Field(None, description="Start chainage")
    end_chainage: Optional[float] = Field(None, description="End chainage")


class DataExportResponse(BaseModel):
    """Data export response model."""
    success: bool = Field(..., description="Export success status")
    file_path: Optional[str] = Field(None, description="Exported file path")
    record_count: Optional[int] = Field(None, description="Number of records exported")
    error_message: Optional[str] = Field(None, description="Error message if failed")


class SystemControlRequest(BaseModel):
    """System control request model."""
    action: str = Field(..., description="Action to perform (start, stop, restart)")
    subsystems: Optional[List[str]] = Field(None, description="Specific subsystems to control")


class SystemControlResponse(BaseModel):
    """System control response model."""
    success: bool = Field(..., description="Control action success status")
    message: str = Field(..., description="Response message")
    affected_subsystems: List[str] = Field(..., description="Affected subsystems")


class GeometryDataResponse(BaseModel):
    """Geometry data response model."""
    measurements: List[Dict[str, Any]] = Field(..., description="Geometry measurements")
    summary: Dict[str, Any] = Field(..., description="Data summary")
    total_count: int = Field(..., description="Total number of measurements")


class ComplianceCheckResponse(BaseModel):
    """Compliance check response model."""
    parameter: str = Field(..., description="Checked parameter")
    measured_value: float = Field(..., description="Measured value")
    standard_value: float = Field(..., description="Standard value")
    compliance_status: str = Field(..., description="Compliance status")
    deviation: float = Field(..., description="Deviation from standard")


# Dependency functions
def get_settings_dependency() -> Settings:
    """Get settings dependency."""
    return get_settings()


def get_logger_dependency() -> logging.Logger:
    """Get logger dependency."""
    return get_logger("api")


# System control endpoints
@api_router.get("/status", response_model=SystemStatusResponse)
async def get_system_status(
    settings: Settings = Depends(get_settings_dependency),
    logger: logging.Logger = Depends(get_logger_dependency)
) -> SystemStatusResponse:
    """Get overall system status."""
    try:
        # Get subsystem statuses
        subsystems = {}
        
        if track_geometry_subsystem:
            subsystems["track_geometry"] = await track_geometry_subsystem.get_status()
        if rail_profile_subsystem:
            subsystems["rail_profile"] = await rail_profile_subsystem.get_status()
        if condition_monitoring_subsystem:
            subsystems["condition_monitoring"] = await condition_monitoring_subsystem.get_status()
        if acceleration_subsystem:
            subsystems["acceleration"] = await acceleration_subsystem.get_status()
        if infringement_subsystem:
            subsystems["infringement"] = await infringement_subsystem.get_status()
        if video_recording_subsystem:
            subsystems["video_recording"] = await video_recording_subsystem.get_status()
            
        # Calculate overall status
        running_count = sum(1 for sub in subsystems.values() if sub.get("is_running", False))
        total_count = len(subsystems)
        
        if running_count == total_count:
            status = "RUNNING"
        elif running_count > 0:
            status = "PARTIAL"
        else:
            status = "STOPPED"
            
        return SystemStatusResponse(
            status=status,
            timestamp=datetime.now(),
            subsystems=subsystems,
            uptime=0.0,  # TODO: Calculate actual uptime
            version=settings.app.version
        )
        
    except Exception as e:
        logger.error(f"Error getting system status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get system status: {str(e)}")


@api_router.post("/control", response_model=SystemControlResponse)
async def control_system(
    request: SystemControlRequest,
    background_tasks: BackgroundTasks,
    logger: logging.Logger = Depends(get_logger_dependency)
) -> SystemControlResponse:
    """Control system operation."""
    try:
        affected_subsystems = []
        
        if request.action == "start":
            # Start all subsystems or specific ones
            subsystems_to_start = request.subsystems or [
                "track_geometry", "rail_profile", "condition_monitoring",
                "acceleration", "infringement", "video_recording"
            ]
            
            for subsystem_name in subsystems_to_start:
                if subsystem_name == "track_geometry" and track_geometry_subsystem:
                    await track_geometry_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "rail_profile" and rail_profile_subsystem:
                    await rail_profile_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "condition_monitoring" and condition_monitoring_subsystem:
                    await condition_monitoring_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "acceleration" and acceleration_subsystem:
                    await acceleration_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "infringement" and infringement_subsystem:
                    await infringement_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "video_recording" and video_recording_subsystem:
                    await video_recording_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                    
            message = f"Started {len(affected_subsystems)} subsystems"
            
        elif request.action == "stop":
            # Stop all subsystems or specific ones
            subsystems_to_stop = request.subsystems or [
                "track_geometry", "rail_profile", "condition_monitoring",
                "acceleration", "infringement", "video_recording"
            ]
            
            for subsystem_name in subsystems_to_stop:
                if subsystem_name == "track_geometry" and track_geometry_subsystem:
                    await track_geometry_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "rail_profile" and rail_profile_subsystem:
                    await rail_profile_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "condition_monitoring" and condition_monitoring_subsystem:
                    await condition_monitoring_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "acceleration" and acceleration_subsystem:
                    await acceleration_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "infringement" and infringement_subsystem:
                    await infringement_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "video_recording" and video_recording_subsystem:
                    await video_recording_subsystem.stop()
                    affected_subsystems.append(subsystem_name)
                    
            message = f"Stopped {len(affected_subsystems)} subsystems"
            
        elif request.action == "restart":
            # Restart all subsystems or specific ones
            subsystems_to_restart = request.subsystems or [
                "track_geometry", "rail_profile", "condition_monitoring",
                "acceleration", "infringement", "video_recording"
            ]
            
            for subsystem_name in subsystems_to_restart:
                if subsystem_name == "track_geometry" and track_geometry_subsystem:
                    await track_geometry_subsystem.stop()
                    await track_geometry_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "rail_profile" and rail_profile_subsystem:
                    await rail_profile_subsystem.stop()
                    await rail_profile_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "condition_monitoring" and condition_monitoring_subsystem:
                    await condition_monitoring_subsystem.stop()
                    await condition_monitoring_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "acceleration" and acceleration_subsystem:
                    await acceleration_subsystem.stop()
                    await acceleration_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "infringement" and infringement_subsystem:
                    await infringement_subsystem.stop()
                    await infringement_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                elif subsystem_name == "video_recording" and video_recording_subsystem:
                    await video_recording_subsystem.stop()
                    await video_recording_subsystem.start()
                    affected_subsystems.append(subsystem_name)
                    
            message = f"Restarted {len(affected_subsystems)} subsystems"
            
        else:
            raise HTTPException(status_code=400, detail=f"Invalid action: {request.action}")
            
        return SystemControlResponse(
            success=True,
            message=message,
            affected_subsystems=affected_subsystems
        )
        
    except Exception as e:
        logger.error(f"Error controlling system: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to control system: {str(e)}")


# Subsystem status endpoints
@api_router.get("/subsystems/{subsystem_name}/status", response_model=SubsystemStatusResponse)
async def get_subsystem_status(
    subsystem_name: str,
    logger: logging.Logger = Depends(get_logger_dependency)
) -> SubsystemStatusResponse:
    """Get specific subsystem status."""
    try:
        if subsystem_name == "track_geometry" and track_geometry_subsystem:
            status = await track_geometry_subsystem.get_status()
        elif subsystem_name == "rail_profile" and rail_profile_subsystem:
            status = await rail_profile_subsystem.get_status()
        elif subsystem_name == "condition_monitoring" and condition_monitoring_subsystem:
            status = await condition_monitoring_subsystem.get_status()
        elif subsystem_name == "acceleration" and acceleration_subsystem:
            status = await acceleration_subsystem.get_status()
        elif subsystem_name == "infringement" and infringement_subsystem:
            status = await infringement_subsystem.get_status()
        elif subsystem_name == "video_recording" and video_recording_subsystem:
            status = await video_recording_subsystem.get_status()
        else:
            raise HTTPException(status_code=404, detail=f"Subsystem {subsystem_name} not found")
            
        return SubsystemStatusResponse(
            name=subsystem_name,
            status=status.get("status", "UNKNOWN"),
            is_running=status.get("is_running", False),
            measurement_count=status.get("measurement_count", 0),
            last_measurement=status.get("last_measurement"),
            error_count=status.get("error_count", 0)
        )
        
    except Exception as e:
        logger.error(f"Error getting subsystem status: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get subsystem status: {str(e)}")


# Data access endpoints
@api_router.get("/data/geometry", response_model=GeometryDataResponse)
async def get_geometry_data(
    start_chainage: Optional[float] = Query(None, description="Start chainage"),
    end_chainage: Optional[float] = Query(None, description="End chainage"),
    limit: int = Query(100, description="Maximum number of records to return"),
    logger: logging.Logger = Depends(get_logger_dependency)
) -> GeometryDataResponse:
    """Get track geometry data."""
    try:
        if not storage_manager:
            raise HTTPException(status_code=503, detail="Storage manager not available")
            
        # Get geometry measurements
        measurements = await storage_manager.get_geometry_measurements(start_chainage, end_chainage)
        
        # Limit results
        if limit and len(measurements) > limit:
            measurements = measurements[:limit]
            
        # Get summary from track geometry subsystem
        summary = {}
        if track_geometry_subsystem:
            summary = await track_geometry_subsystem.get_geometry_summary(start_chainage, end_chainage)
            
        return GeometryDataResponse(
            measurements=measurements,
            summary=summary,
            total_count=len(measurements)
        )
        
    except Exception as e:
        logger.error(f"Error getting geometry data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get geometry data: {str(e)}")


@api_router.get("/data/rail_profiles")
async def get_rail_profile_data(
    start_chainage: Optional[float] = Query(None, description="Start chainage"),
    end_chainage: Optional[float] = Query(None, description="End chainage"),
    rail_side: Optional[str] = Query(None, description="Rail side (left/right)"),
    limit: int = Query(100, description="Maximum number of records to return"),
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Get rail profile data."""
    try:
        if not storage_manager:
            raise HTTPException(status_code=503, detail="Storage manager not available")
            
        # Get rail profile data
        profiles = await storage_manager.get_rail_profiles(start_chainage, end_chainage)
        
        # Filter by rail side if specified
        if rail_side:
            profiles = [p for p in profiles if p.get("rail_side") == rail_side]
            
        # Limit results
        if limit and len(profiles) > limit:
            profiles = profiles[:limit]
            
        # Get summary from rail profile subsystem
        summary = {}
        if rail_profile_subsystem:
            summary = await rail_profile_subsystem.get_wear_summary(start_chainage, end_chainage)
            
        return {
            "profiles": profiles,
            "summary": summary,
            "total_count": len(profiles)
        }
        
    except Exception as e:
        logger.error(f"Error getting rail profile data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get rail profile data: {str(e)}")


@api_router.get("/data/acceleration")
async def get_acceleration_data(
    start_chainage: Optional[float] = Query(None, description="Start chainage"),
    end_chainage: Optional[float] = Query(None, description="End chainage"),
    limit: int = Query(100, description="Maximum number of records to return"),
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Get acceleration data."""
    try:
        if not storage_manager:
            raise HTTPException(status_code=503, detail="Storage manager not available")
            
        # Get acceleration measurements
        measurements = await storage_manager.get_acceleration_measurements(start_chainage, end_chainage)
        
        # Limit results
        if limit and len(measurements) > limit:
            measurements = measurements[:limit]
            
        # Get summary from acceleration subsystem
        summary = {}
        if acceleration_subsystem:
            summary = await acceleration_subsystem.get_ride_quality_summary(start_chainage, end_chainage)
            
        return {
            "measurements": measurements,
            "summary": summary,
            "total_count": len(measurements)
        }
        
    except Exception as e:
        logger.error(f"Error getting acceleration data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get acceleration data: {str(e)}")


@api_router.get("/data/infringement")
async def get_infringement_data(
    start_chainage: Optional[float] = Query(None, description="Start chainage"),
    end_chainage: Optional[float] = Query(None, description="End chainage"),
    parameter: Optional[str] = Query(None, description="Specific parameter"),
    limit: int = Query(100, description="Maximum number of records to return"),
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Get infringement data."""
    try:
        if not storage_manager:
            raise HTTPException(status_code=503, detail="Storage manager not available")
            
        # Get infringement measurements
        measurements = await storage_manager.get_infringement_measurements(start_chainage, end_chainage)
        
        # Filter by parameter if specified
        if parameter:
            measurements = [m for m in measurements if m.get("parameter") == parameter]
            
        # Limit results
        if limit and len(measurements) > limit:
            measurements = measurements[:limit]
            
        # Get summary from infringement subsystem
        summary = {}
        if infringement_subsystem:
            summary = await infringement_subsystem.get_infringement_summary(start_chainage, end_chainage)
            
        return {
            "measurements": measurements,
            "summary": summary,
            "total_count": len(measurements)
        }
        
    except Exception as e:
        logger.error(f"Error getting infringement data: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get infringement data: {str(e)}")


# Data export endpoints
@api_router.post("/export", response_model=DataExportResponse)
async def export_data(
    request: DataExportRequest,
    background_tasks: BackgroundTasks,
    logger: logging.Logger = Depends(get_logger_dependency)
) -> DataExportResponse:
    """Export data in specified format."""
    try:
        if not storage_manager:
            raise HTTPException(status_code=503, detail="Storage manager not available")
            
        if request.format.upper() == "CSV":
            file_path = await storage_manager.export_data_csv(
                request.data_type,
                request.start_chainage,
                request.end_chainage
            )
        elif request.format.upper() == "XML":
            file_path = await storage_manager.export_data_xml(
                request.data_type,
                request.start_chainage,
                request.end_chainage
            )
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported format: {request.format}")
            
        if file_path:
            # Get record count
            record_count = 0
            if request.data_type == "geometry":
                data = await storage_manager.get_geometry_measurements(
                    request.start_chainage, request.end_chainage
                )
                record_count = len(data)
            elif request.data_type == "rail_profiles":
                data = await storage_manager.get_rail_profiles(
                    request.start_chainage, request.end_chainage
                )
                record_count = len(data)
            elif request.data_type == "acceleration":
                data = await storage_manager.get_acceleration_measurements(
                    request.start_chainage, request.end_chainage
                )
                record_count = len(data)
            elif request.data_type == "infringement":
                data = await storage_manager.get_infringement_measurements(
                    request.start_chainage, request.end_chainage
                )
                record_count = len(data)
            elif request.data_type == "video":
                data = await storage_manager.get_video_frames(
                    request.start_chainage, request.end_chainage
                )
                record_count = len(data)
                
            return DataExportResponse(
                success=True,
                file_path=file_path,
                record_count=record_count
            )
        else:
            return DataExportResponse(
                success=False,
                error_message="Failed to export data"
            )
            
    except Exception as e:
        logger.error(f"Error exporting data: {e}")
        return DataExportResponse(
            success=False,
            error_message=str(e)
        )


@api_router.get("/export/{file_path:path}")
async def download_exported_file(
    file_path: str,
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Download exported file."""
    try:
        settings = get_settings()
        full_path = Path(settings.storage.export_directory) / file_path
        
        if not full_path.exists():
            raise HTTPException(status_code=404, detail="File not found")
            
        return FileResponse(
            path=str(full_path),
            filename=file_path,
            media_type="application/octet-stream"
        )
        
    except Exception as e:
        logger.error(f"Error downloading file: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")


# Compliance check endpoints
@api_router.get("/compliance/check/{parameter}", response_model=ComplianceCheckResponse)
async def check_compliance(
    parameter: str,
    measured_value: float = Query(..., description="Measured value"),
    logger: logging.Logger = Depends(get_logger_dependency)
) -> ComplianceCheckResponse:
    """Check compliance for a specific parameter."""
    try:
        settings = get_settings()
        
        # Get standard values and limits
        standard_value = 0.0
        mmd_limit = 0.0
        sod_limit = 0.0
        
        if parameter == "gauge":
            standard_value = 1676.0  # mm
            mmd_limit = settings.compliance.mmd_limits.get("gauge", 10.0)
            sod_limit = settings.compliance.sod_limits.get("gauge", 5.0)
        elif parameter == "alignment":
            standard_value = 0.0  # mm
            mmd_limit = settings.compliance.mmd_limits.get("alignment", 10.0)
            sod_limit = settings.compliance.sod_limits.get("alignment", 5.0)
        elif parameter == "cross_level":
            standard_value = 0.0  # mm
            mmd_limit = settings.compliance.mmd_limits.get("cross_level", 15.0)
            sod_limit = settings.compliance.sod_limits.get("cross_level", 10.0)
        elif parameter == "twist":
            standard_value = 0.0  # mm
            mmd_limit = settings.compliance.mmd_limits.get("twist", 8.0)
            sod_limit = settings.compliance.sod_limits.get("twist", 5.0)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown parameter: {parameter}")
            
        # Calculate deviation
        deviation = abs(measured_value - standard_value)
        
        # Determine compliance status
        if deviation <= sod_limit:
            compliance_status = "COMPLIANT"
        elif deviation <= mmd_limit:
            compliance_status = "MMD"
        else:
            compliance_status = "SOD"
            
        return ComplianceCheckResponse(
            parameter=parameter,
            measured_value=measured_value,
            standard_value=standard_value,
            compliance_status=compliance_status,
            deviation=deviation
        )
        
    except Exception as e:
        logger.error(f"Error checking compliance: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to check compliance: {str(e)}")


# Health check endpoint
@api_router.get("/health")
async def health_check(
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Health check endpoint."""
    try:
        # Check if all subsystems are available
        subsystems_health = {}
        
        if track_geometry_subsystem:
            subsystems_health["track_geometry"] = "available"
        else:
            subsystems_health["track_geometry"] = "unavailable"
            
        if rail_profile_subsystem:
            subsystems_health["rail_profile"] = "available"
        else:
            subsystems_health["rail_profile"] = "unavailable"
            
        if condition_monitoring_subsystem:
            subsystems_health["condition_monitoring"] = "available"
        else:
            subsystems_health["condition_monitoring"] = "unavailable"
            
        if acceleration_subsystem:
            subsystems_health["acceleration"] = "available"
        else:
            subsystems_health["acceleration"] = "unavailable"
            
        if infringement_subsystem:
            subsystems_health["infringement"] = "available"
        else:
            subsystems_health["infringement"] = "unavailable"
            
        if video_recording_subsystem:
            subsystems_health["video_recording"] = "available"
        else:
            subsystems_health["video_recording"] = "unavailable"
            
        if storage_manager:
            subsystems_health["storage"] = "available"
        else:
            subsystems_health["storage"] = "unavailable"
            
        return {
            "status": "healthy",
            "timestamp": datetime.now(),
            "subsystems": subsystems_health
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unhealthy")


# Configuration endpoints
@api_router.get("/config")
async def get_configuration(
    settings: Settings = Depends(get_settings_dependency),
    logger: logging.Logger = Depends(get_logger_dependency)
):
    """Get system configuration (non-sensitive)."""
    try:
        return {
            "app": {
                "version": settings.app.version,
                "environment": settings.app.environment,
                "debug": settings.app.debug
            },
            "hardware": {
                "sampling_interval_cm": settings.hardware.sampling_interval_cm,
                "max_speed_kmh": settings.hardware.max_speed_kmh
            },
            "compliance": {
                "en_13848_compliance": settings.compliance.en_13848_compliance,
                "rdso_compliance": settings.compliance.rdso_compliance
            },
            "api": {
                "host": settings.api.host,
                "port": settings.api.port
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting configuration: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get configuration: {str(e)}")


# Initialize function to set global subsystem instances
def initialize_api_routes(
    track_geometry: TrackGeometrySubsystem,
    rail_profile: RailProfileSubsystem,
    condition_monitoring: ConditionMonitoringSubsystem,
    acceleration: AccelerationSubsystem,
    infringement: InfringementSubsystem,
    video_recording: VideoRecordingSubsystem,
    storage: StorageManager
):
    """Initialize API routes with subsystem instances."""
    global track_geometry_subsystem, rail_profile_subsystem, condition_monitoring_subsystem
    global acceleration_subsystem, infringement_subsystem, video_recording_subsystem, storage_manager
    
    track_geometry_subsystem = track_geometry
    rail_profile_subsystem = rail_profile
    condition_monitoring_subsystem = condition_monitoring
    acceleration_subsystem = acceleration
    infringement_subsystem = infringement
    video_recording_subsystem = video_recording
    storage_manager = storage











