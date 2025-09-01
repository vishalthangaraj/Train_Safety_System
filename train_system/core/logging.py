"""
Logging module for ITMS system.

This module provides centralized logging configuration and utilities
for the ITMS system with support for different log levels and outputs.
"""

import logging
import logging.handlers
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

from core.config import Settings


class ITMSFormatter(logging.Formatter):
    """Custom formatter for ITMS logs."""
    
    def __init__(self):
        super().__init__(
            fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
    def format(self, record):
        # Add subsystem information if available
        if hasattr(record, 'subsystem'):
            record.name = f"{record.name}.{record.subsystem}"
            
        return super().format(record)


def setup_logging(settings: Settings) -> None:
    """Setup logging configuration for the ITMS system."""
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(settings.logging.level)
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(settings.logging.console_level)
    console_formatter = ITMSFormatter()
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)
    
    # File handler for general logs
    general_log_file = log_dir / f"itms_{datetime.now().strftime('%Y%m%d')}.log"
    file_handler = logging.handlers.RotatingFileHandler(
        general_log_file,
        maxBytes=settings.logging.max_file_size,
        backupCount=settings.logging.backup_count
    )
    file_handler.setLevel(settings.logging.file_level)
    file_formatter = ITMSFormatter()
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)
    
    # Error log handler
    error_log_file = log_dir / f"itms_errors_{datetime.now().strftime('%Y%m%d')}.log"
    error_handler = logging.handlers.RotatingFileHandler(
        error_log_file,
        maxBytes=settings.logging.max_file_size,
        backupCount=settings.logging.backup_count
    )
    error_handler.setLevel(logging.ERROR)
    error_formatter = ITMSFormatter()
    error_handler.setFormatter(error_formatter)
    root_logger.addHandler(error_handler)
    
    # Subsystem-specific loggers
    subsystems = [
        "track_geometry",
        "rail_profile", 
        "condition_monitoring",
        "acceleration",
        "infringement",
        "video_recording",
        "data_acquisition",
        "processing",
        "storage"
    ]
    
    for subsystem in subsystems:
        logger = logging.getLogger(f"itms.{subsystem}")
        logger.setLevel(settings.logging.level)
        
        # Subsystem-specific log file
        subsystem_log_file = log_dir / f"itms_{subsystem}_{datetime.now().strftime('%Y%m%d')}.log"
        subsystem_handler = logging.handlers.RotatingFileHandler(
            subsystem_log_file,
            maxBytes=settings.logging.max_file_size,
            backupCount=settings.logging.backup_count
        )
        subsystem_handler.setLevel(settings.logging.file_level)
        subsystem_formatter = ITMSFormatter()
        subsystem_handler.setFormatter(subsystem_formatter)
        logger.addHandler(subsystem_handler)
        
    # Set specific log levels for external libraries
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.pool").setLevel(logging.WARNING)
    logging.getLogger("asyncio").setLevel(logging.WARNING)
    logging.getLogger("uvicorn").setLevel(logging.INFO)
    logging.getLogger("fastapi").setLevel(logging.INFO)
    
    # Log startup message
    logger = logging.getLogger("itms")
    logger.info("ITMS logging system initialized")
    logger.info(f"Log level: {settings.logging.level}")
    logger.info(f"Console level: {settings.logging.console_level}")
    logger.info(f"File level: {settings.logging.file_level}")


def get_logger(name: str, subsystem: Optional[str] = None) -> logging.Logger:
    """Get a logger instance with optional subsystem information."""
    logger = logging.getLogger(f"itms.{name}")
    
    if subsystem:
        # Add subsystem information to log records
        class SubsystemLogger(logging.LoggerAdapter):
            def process(self, msg, kwargs):
                kwargs['extra'] = kwargs.get('extra', {})
                kwargs['extra']['subsystem'] = subsystem
                return msg, kwargs
                
        return SubsystemLogger(logger, {})
        
    return logger


def log_system_startup(settings: Settings) -> None:
    """Log system startup information."""
    logger = get_logger("system")
    
    logger.info("=" * 60)
    logger.info("ITMS - Indigenous Track Monitoring System")
    logger.info("System Startup")
    logger.info("=" * 60)
    
    logger.info(f"Application Version: {settings.app.version}")
    logger.info(f"Environment: {settings.app.environment}")
    logger.info(f"Debug Mode: {settings.app.debug}")
    
    logger.info("Configuration:")
    logger.info(f"  Database URL: {settings.database.url}")
    logger.info(f"  Redis URL: {settings.redis.url}")
    logger.info(f"  API Host: {settings.api.host}")
    logger.info(f"  API Port: {settings.api.port}")
    
    logger.info("Hardware Settings:")
    logger.info(f"  Sampling Interval: {settings.hardware.sampling_interval_cm} cm")
    logger.info(f"  Max Speed: {settings.hardware.max_speed_kmh} km/h")
    logger.info(f"  Laser Sensor Port: {settings.hardware.laser_sensor_port}")
    logger.info(f"  Accelerometer Port: {settings.hardware.accelerometer_port}")
    logger.info(f"  Encoder Port: {settings.hardware.encoder_port}")
    
    logger.info("Compliance Settings:")
    logger.info(f"  EN 13848 Compliance: {settings.compliance.en_13848_compliance}")
    logger.info(f"  RDSO Compliance: {settings.compliance.rdso_compliance}")
    logger.info(f"  MMD Limits: {settings.compliance.mmd_limits}")
    logger.info(f"  SOD Limits: {settings.compliance.sod_limits}")
    
    logger.info("=" * 60)


def log_system_shutdown() -> None:
    """Log system shutdown information."""
    logger = get_logger("system")
    
    logger.info("=" * 60)
    logger.info("ITMS - System Shutdown")
    logger.info(f"Shutdown Time: {datetime.now()}")
    logger.info("=" * 60)


def log_subsystem_status(subsystem_name: str, status: dict) -> None:
    """Log subsystem status information."""
    logger = get_logger("subsystem", subsystem_name)
    
    logger.info(f"Subsystem Status - {subsystem_name.upper()}")
    for key, value in status.items():
        logger.info(f"  {key}: {value}")


def log_data_acquisition_event(sensor_id: str, data_type: str, chainage: float, 
                             quality: float) -> None:
    """Log data acquisition events."""
    logger = get_logger("data_acquisition")
    
    logger.debug(f"Data acquired - Sensor: {sensor_id}, Type: {data_type}, "
                f"Chainage: {chainage:.2f}, Quality: {quality:.2f}")


def log_processing_event(data_type: str, chainage: float, processing_time: float,
                        quality_metrics: dict) -> None:
    """Log data processing events."""
    logger = get_logger("processing")
    
    logger.debug(f"Data processed - Type: {data_type}, Chainage: {chainage:.2f}, "
                f"Time: {processing_time:.3f}s, Quality: {quality_metrics}")


def log_storage_event(operation: str, data_type: str, chainage: float, 
                     success: bool, error: Optional[str] = None) -> None:
    """Log storage operations."""
    logger = get_logger("storage")
    
    if success:
        logger.debug(f"Storage {operation} - Type: {data_type}, Chainage: {chainage:.2f}")
    else:
        logger.error(f"Storage {operation} failed - Type: {data_type}, "
                    f"Chainage: {chainage:.2f}, Error: {error}")


def log_compliance_check(parameter: str, measured_value: float, 
                        standard_value: float, compliance_status: str) -> None:
    """Log compliance check results."""
    logger = get_logger("compliance")
    
    if compliance_status == "COMPLIANT":
        logger.debug(f"Compliance check passed - {parameter}: {measured_value:.3f} "
                    f"(Standard: {standard_value:.3f})")
    else:
        logger.warning(f"Compliance check failed - {parameter}: {measured_value:.3f} "
                      f"(Standard: {standard_value:.3f}, Status: {compliance_status})")


def log_anomaly_detection(data_type: str, chainage: float, anomaly_type: str,
                         severity: str, details: dict) -> None:
    """Log anomaly detection events."""
    logger = get_logger("anomaly")
    
    logger.warning(f"Anomaly detected - Type: {data_type}, Chainage: {chainage:.2f}, "
                  f"Anomaly: {anomaly_type}, Severity: {severity}, Details: {details}")


def log_maintenance_alert(component: str, chainage: float, alert_type: str,
                         priority: str, recommendation: str) -> None:
    """Log maintenance alerts."""
    logger = get_logger("maintenance")
    
    logger.info(f"Maintenance alert - Component: {component}, Chainage: {chainage:.2f}, "
               f"Type: {alert_type}, Priority: {priority}, Recommendation: {recommendation}")


def log_safety_alert(alert_type: str, chainage: float, severity: str, 
                    description: str) -> None:
    """Log safety alerts."""
    logger = get_logger("safety")
    
    logger.critical(f"SAFETY ALERT - Type: {alert_type}, Chainage: {chainage:.2f}, "
                   f"Severity: {severity}, Description: {description}")


def log_performance_metrics(operation: str, duration: float, 
                          additional_metrics: Optional[dict] = None) -> None:
    """Log performance metrics."""
    logger = get_logger("performance")
    
    metrics_str = f"Operation: {operation}, Duration: {duration:.3f}s"
    if additional_metrics:
        metrics_str += f", Additional: {additional_metrics}"
        
    logger.info(metrics_str)


def log_export_event(export_type: str, data_type: str, file_path: str,
                    record_count: int, success: bool) -> None:
    """Log data export events."""
    logger = get_logger("export")
    
    if success:
        logger.info(f"Export completed - Type: {export_type}, Data: {data_type}, "
                   f"File: {file_path}, Records: {record_count}")
    else:
        logger.error(f"Export failed - Type: {export_type}, Data: {data_type}, "
                    f"File: {file_path}")


def log_error_with_context(error: Exception, context: dict) -> None:
    """Log errors with additional context information."""
    logger = get_logger("error")
    
    logger.error(f"Error occurred: {str(error)}")
    logger.error(f"Error type: {type(error).__name__}")
    logger.error(f"Context: {context}")
    
    # Log stack trace for debugging
    import traceback
    logger.error(f"Stack trace: {traceback.format_exc()}")


def cleanup_old_logs(retention_days: int = 30) -> None:
    """Clean up old log files."""
    logger = get_logger("maintenance")
    
    try:
        log_dir = Path("logs")
        if not log_dir.exists():
            return
            
        cutoff_date = datetime.now().timestamp() - (retention_days * 24 * 3600)
        deleted_count = 0
        
        for log_file in log_dir.glob("*.log"):
            if log_file.stat().st_mtime < cutoff_date:
                log_file.unlink()
                deleted_count += 1
                
        if deleted_count > 0:
            logger.info(f"Cleaned up {deleted_count} old log files")
            
    except Exception as e:
        logger.error(f"Error cleaning up old logs: {e}")











