"""
Configuration management for ITMS system.

This module handles all configuration settings, environment variables,
and compliance parameters for the Indigenous Track Monitoring System.
"""

import os
from functools import lru_cache
from pathlib import Path
from typing import Optional, List

from pydantic import Field, validator
from pydantic_settings import BaseSettings


class DatabaseSettings(BaseSettings):
    """Database configuration settings."""
    
    host: str = Field(default="localhost", env="DB_HOST")
    port: int = Field(default=5432, env="DB_PORT")
    name: str = Field(default="itms_db", env="DB_NAME")
    user: str = Field(default="itms_user", env="DB_USER")
    password: str = Field(default="itms_password", env="DB_PASSWORD")
    pool_size: int = Field(default=10, env="DB_POOL_SIZE")
    max_overflow: int = Field(default=20, env="DB_MAX_OVERFLOW")
    
    @property
    def url(self) -> str:
        """Get database URL."""
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.name}"


class RedisSettings(BaseSettings):
    """Redis configuration settings."""
    
    host: str = Field(default="localhost", env="REDIS_HOST")
    port: int = Field(default=6379, env="REDIS_PORT")
    password: Optional[str] = Field(default=None, env="REDIS_PASSWORD")
    db: int = Field(default=0, env="REDIS_DB")
    
    @property
    def url(self) -> str:
        """Get Redis URL."""
        if self.password:
            return f"redis://:{self.password}@{self.host}:{self.port}/{self.db}"
        return f"redis://{self.host}:{self.port}/{self.db}"


class HardwareSettings(BaseSettings):
    """Hardware configuration settings."""
    
    # Sensor configurations
    sampling_interval_cm: float = Field(default=25.0, env="SAMPLING_INTERVAL_CM")
    max_speed_kmh: float = Field(default=200.0, env="MAX_SPEED_KMH")
    
    # Sensor ports and addresses
    laser_sensor_port: str = Field(default="/dev/ttyUSB0", env="LASER_SENSOR_PORT")
    accelerometer_port: str = Field(default="/dev/ttyUSB1", env="ACCELEROMETER_PORT")
    encoder_port: str = Field(default="/dev/ttyUSB2", env="ENCODER_PORT")
    camera_port: str = Field(default="/dev/video0", env="CAMERA_PORT")
    
    # Sensor calibration parameters
    laser_calibration_file: str = Field(default="config/laser_calibration.json", env="LASER_CALIBRATION_FILE")
    accelerometer_calibration_file: str = Field(default="config/accelerometer_calibration.json", env="ACCELEROMETER_CALIBRATION_FILE")
    
    # Video recording settings
    video_resolution: str = Field(default="1920x1080", env="VIDEO_RESOLUTION")
    video_fps: int = Field(default=30, env="VIDEO_FPS")
    video_codec: str = Field(default="H.264", env="VIDEO_CODEC")
    
    @validator("sampling_interval_cm")
    def validate_sampling_interval(cls, v):
        """Validate sampling interval is 25cm as per requirements."""
        if v != 25.0:
            raise ValueError("Sampling interval must be 25cm as per RDSO specifications")
        return v
    
    @validator("max_speed_kmh")
    def validate_max_speed(cls, v):
        """Validate maximum speed is 200 km/h as per requirements."""
        if v != 200.0:
            raise ValueError("Maximum speed must be 200 km/h as per RDSO specifications")
        return v


class ComplianceSettings(BaseSettings):
    """Compliance and standards configuration."""
    
    # Standards compliance
    rdso_specification: str = Field(default="TM/IM/448, Rev. 1: 2023", env="RDSO_SPECIFICATION")
    en_13848_compliance: bool = Field(default=True, env="EN_13848_COMPLIANCE")
    
    # Accuracy requirements (in mm)
    gauge_accuracy: float = Field(default=0.5, env="GAUGE_ACCURACY")
    alignment_accuracy: float = Field(default=1.0, env="ALIGNMENT_ACCURACY")
    unevenness_accuracy: float = Field(default=0.5, env="UNEVENNESS_ACCURACY")
    twist_accuracy: float = Field(default=0.5, env="TWIST_ACCURACY")
    cross_level_accuracy: float = Field(default=0.5, env="CROSS_LEVEL_ACCURACY")
    
    # MMD/SOD limits
    mmd_gauge_limit: float = Field(default=15.0, env="MMD_GAUGE_LIMIT")
    sod_gauge_limit: float = Field(default=25.0, env="SOD_GAUGE_LIMIT")
    mmd_alignment_limit: float = Field(default=10.0, env="MMD_ALIGNMENT_LIMIT")
    sod_alignment_limit: float = Field(default=20.0, env="SOD_ALIGNMENT_LIMIT")


class ProcessingSettings(BaseSettings):
    """Data processing configuration."""
    
    # Real-time processing
    enable_real_time_processing: bool = Field(default=True, env="ENABLE_REAL_TIME_PROCESSING")
    processing_buffer_size: int = Field(default=1000, env="PROCESSING_BUFFER_SIZE")
    
    # Filtering parameters
    noise_reduction_enabled: bool = Field(default=True, env="NOISE_REDUCTION_ENABLED")
    kalman_filter_enabled: bool = Field(default=True, env="KALMAN_FILTER_ENABLED")
    wavelet_filter_enabled: bool = Field(default=True, env="WAVELET_FILTER_ENABLED")
    
    # Analysis parameters
    analysis_window_size: int = Field(default=100, env="ANALYSIS_WINDOW_SIZE")
    trend_analysis_enabled: bool = Field(default=True, env="TREND_ANALYSIS_ENABLED")
    anomaly_detection_enabled: bool = Field(default=True, env="ANOMALY_DETECTION_ENABLED")


class StorageSettings(BaseSettings):
    """Data storage configuration."""
    
    # Data storage paths
    data_directory: str = Field(default="data", env="DATA_DIRECTORY")
    video_directory: str = Field(default="data/videos", env="VIDEO_DIRECTORY")
    export_directory: str = Field(default="data/exports", env="EXPORT_DIRECTORY")
    
    # Data retention
    data_retention_days: int = Field(default=365, env="DATA_RETENTION_DAYS")
    video_retention_days: int = Field(default=90, env="VIDEO_RETENTION_DAYS")
    
    # Export formats
    export_formats: List[str] = Field(default=["CSV", "XML", "JPEG", "AVI"], env="EXPORT_FORMATS")
    
    # Backup settings
    backup_enabled: bool = Field(default=True, env="BACKUP_ENABLED")
    backup_interval_hours: int = Field(default=24, env="BACKUP_INTERVAL_HOURS")
    backup_retention_days: int = Field(default=30, env="BACKUP_RETENTION_DAYS")


class APISettings(BaseSettings):
    """API configuration settings."""
    
    host: str = Field(default="0.0.0.0", env="API_HOST")
    port: int = Field(default=8000, env="API_PORT")
    debug: bool = Field(default=False, env="DEBUG")
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    
    # Security settings
    secret_key: str = Field(default="your-secret-key-here", env="SECRET_KEY")
    access_token_expire_minutes: int = Field(default=30, env="ACCESS_TOKEN_EXPIRE_MINUTES")
    
    # CORS settings
    allowed_origins: List[str] = Field(default=["*"], env="ALLOWED_ORIGINS")
    allowed_methods: List[str] = Field(default=["GET", "POST", "PUT", "DELETE"], env="ALLOWED_METHODS")


class Settings(BaseSettings):
    """Main application settings."""
    
    # Application info
    app_name: str = "ITMS - Indigenous Track Monitoring System"
    app_version: str = "1.0.0"
    app_description: str = "Comprehensive track monitoring system for Indian Railways"
    
    # Environment
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # Sub-settings
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    hardware: HardwareSettings = HardwareSettings()
    compliance: ComplianceSettings = ComplianceSettings()
    processing: ProcessingSettings = ProcessingSettings()
    storage: StorageSettings = StorageSettings()
    api: APISettings = APISettings()
    
    # Convenience properties
    @property
    def host(self) -> str:
        return self.api.host
    
    @property
    def port(self) -> int:
        return self.api.port
    
    @property
    def debug(self) -> bool:
        return self.api.debug
    
    @property
    def log_level(self) -> str:
        return self.api.log_level
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


def create_directories(settings: Settings):
    """Create necessary directories for the application."""
    directories = [
        settings.storage.data_directory,
        settings.storage.video_directory,
        settings.storage.export_directory,
        "logs",
        "config",
        "temp"
    ]
    
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)


def validate_compliance(settings: Settings) -> bool:
    """Validate that settings comply with RDSO and EN 13848 standards."""
    
    # Check sampling interval
    if settings.hardware.sampling_interval_cm != 25.0:
        raise ValueError("Sampling interval must be 25cm as per RDSO specifications")
    
    # Check maximum speed
    if settings.hardware.max_speed_kmh != 200.0:
        raise ValueError("Maximum speed must be 200 km/h as per RDSO specifications")
    
    # Check accuracy requirements
    if settings.compliance.gauge_accuracy > 1.0:
        raise ValueError("Gauge accuracy must be within 1mm as per EN 13848")
    
    if settings.compliance.alignment_accuracy > 2.0:
        raise ValueError("Alignment accuracy must be within 2mm as per EN 13848")
    
    # Check EN 13848 compliance
    if not settings.compliance.en_13848_compliance:
        raise ValueError("System must comply with EN 13848 standards")
    
    return True
