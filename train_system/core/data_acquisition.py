"""
Data Acquisition Manager for ITMS system.

This module handles real-time data acquisition from all sensors and hardware
components, including laser sensors, accelerometers, encoders, and cameras.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict

import numpy as np
import serial
import cv2
from pydantic import BaseModel

from core.config import Settings


@dataclass
class SensorData:
    """Data structure for sensor readings."""
    timestamp: float
    chainage: float  # Distance in meters
    sensor_id: str
    data_type: str
    values: Dict[str, float]
    quality: float  # Data quality indicator (0-1)
    calibration_applied: bool = False


class LaserSensorData(BaseModel):
    """Laser sensor data model."""
    left_rail_height: float
    right_rail_height: float
    gauge_width: float
    cross_level: float
    alignment: float
    quality_score: float


class AccelerometerData(BaseModel):
    """Accelerometer data model."""
    vertical_acceleration: float
    lateral_acceleration: float
    longitudinal_acceleration: float
    temperature: float
    quality_score: float


class EncoderData(BaseModel):
    """Axle encoder data model."""
    distance: float
    speed: float
    direction: int  # 1 for forward, -1 for backward
    pulse_count: int
    quality_score: float


class CameraData(BaseModel):
    """Camera data model."""
    frame_timestamp: float
    frame_number: int
    resolution: str
    file_path: str
    quality_score: float


class SensorInterface:
    """Base class for sensor interfaces."""
    
    def __init__(self, sensor_id: str, settings: Settings):
        self.sensor_id = sensor_id
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.{sensor_id}")
        self.is_connected = False
        self.calibration_data = {}
        self.last_reading = None
        
    async def connect(self) -> bool:
        """Connect to the sensor."""
        raise NotImplementedError
        
    async def disconnect(self) -> bool:
        """Disconnect from the sensor."""
        raise NotImplementedError
        
    async def read_data(self) -> Optional[SensorData]:
        """Read data from the sensor."""
        raise NotImplementedError
        
    async def calibrate(self) -> bool:
        """Calibrate the sensor."""
        raise NotImplementedError
        
    def apply_calibration(self, raw_data: Dict[str, float]) -> Dict[str, float]:
        """Apply calibration to raw sensor data."""
        if not self.calibration_data:
            return raw_data
            
        calibrated_data = {}
        for key, value in raw_data.items():
            if key in self.calibration_data:
                # Apply linear calibration: y = mx + b
                m = self.calibration_data[key].get('slope', 1.0)
                b = self.calibration_data[key].get('offset', 0.0)
                calibrated_data[key] = m * value + b
            else:
                calibrated_data[key] = value
                
        return calibrated_data


class LaserSensorInterface(SensorInterface):
    """Interface for laser-based track geometry sensors."""
    
    def __init__(self, settings: Settings):
        super().__init__("laser_sensor", settings)
        self.serial_connection = None
        self.port = settings.hardware.laser_sensor_port
        self.baud_rate = 115200
        
    async def connect(self) -> bool:
        """Connect to the laser sensor."""
        try:
            self.serial_connection = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=1.0
            )
            self.is_connected = True
            self.logger.info(f"Connected to laser sensor on {self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to laser sensor: {e}")
            return False
            
    async def disconnect(self) -> bool:
        """Disconnect from the laser sensor."""
        try:
            if self.serial_connection:
                self.serial_connection.close()
                self.is_connected = False
                self.logger.info("Disconnected from laser sensor")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from laser sensor: {e}")
            return False
            
    async def read_data(self) -> Optional[SensorData]:
        """Read data from the laser sensor."""
        if not self.is_connected:
            return None
            
        try:
            # Read raw data from serial port
            if self.serial_connection.in_waiting > 0:
                raw_data = self.serial_connection.readline().decode('utf-8').strip()
                parsed_data = self._parse_laser_data(raw_data)
                
                if parsed_data:
                    # Apply calibration
                    calibrated_data = self.apply_calibration(parsed_data)
                    
                    # Create sensor data object
                    sensor_data = SensorData(
                        timestamp=time.time(),
                        chainage=0.0,  # Will be updated by encoder
                        sensor_id=self.sensor_id,
                        data_type="track_geometry",
                        values=calibrated_data,
                        quality=calibrated_data.get('quality_score', 0.8),
                        calibration_applied=True
                    )
                    
                    self.last_reading = sensor_data
                    return sensor_data
                    
        except Exception as e:
            self.logger.error(f"Error reading laser sensor data: {e}")
            
        return None
        
    def _parse_laser_data(self, raw_data: str) -> Optional[Dict[str, float]]:
        """Parse raw laser sensor data."""
        try:
            # Example format: "LH:123.45,RH:123.67,GW:1435.2,CL:0.22,AL:1.45,Q:0.95"
            data_parts = raw_data.split(',')
            parsed = {}
            
            for part in data_parts:
                if ':' in part:
                    key, value = part.split(':')
                    parsed[key] = float(value)
                    
            return parsed
        except Exception as e:
            self.logger.error(f"Error parsing laser data: {e}")
            return None
            
    async def calibrate(self) -> bool:
        """Calibrate the laser sensor."""
        try:
            # Load calibration data from file
            cal_file = Path(self.settings.hardware.laser_calibration_file)
            if cal_file.exists():
                with open(cal_file, 'r') as f:
                    self.calibration_data = json.load(f)
                self.logger.info("Loaded laser sensor calibration data")
                return True
            else:
                self.logger.warning("No calibration file found for laser sensor")
                return False
        except Exception as e:
            self.logger.error(f"Error loading laser sensor calibration: {e}")
            return False


class AccelerometerInterface(SensorInterface):
    """Interface for accelerometer sensors."""
    
    def __init__(self, settings: Settings):
        super().__init__("accelerometer", settings)
        self.serial_connection = None
        self.port = settings.hardware.accelerometer_port
        self.baud_rate = 9600
        
    async def connect(self) -> bool:
        """Connect to the accelerometer."""
        try:
            self.serial_connection = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=1.0
            )
            self.is_connected = True
            self.logger.info(f"Connected to accelerometer on {self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to accelerometer: {e}")
            return False
            
    async def disconnect(self) -> bool:
        """Disconnect from the accelerometer."""
        try:
            if self.serial_connection:
                self.serial_connection.close()
                self.is_connected = False
                self.logger.info("Disconnected from accelerometer")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from accelerometer: {e}")
            return False
            
    async def read_data(self) -> Optional[SensorData]:
        """Read data from the accelerometer."""
        if not self.is_connected:
            return None
            
        try:
            if self.serial_connection.in_waiting > 0:
                raw_data = self.serial_connection.readline().decode('utf-8').strip()
                parsed_data = self._parse_accelerometer_data(raw_data)
                
                if parsed_data:
                    calibrated_data = self.apply_calibration(parsed_data)
                    
                    sensor_data = SensorData(
                        timestamp=time.time(),
                        chainage=0.0,
                        sensor_id=self.sensor_id,
                        data_type="acceleration",
                        values=calibrated_data,
                        quality=calibrated_data.get('quality_score', 0.9),
                        calibration_applied=True
                    )
                    
                    self.last_reading = sensor_data
                    return sensor_data
                    
        except Exception as e:
            self.logger.error(f"Error reading accelerometer data: {e}")
            
        return None
        
    def _parse_accelerometer_data(self, raw_data: str) -> Optional[Dict[str, float]]:
        """Parse raw accelerometer data."""
        try:
            # Example format: "VA:0.12,LA:-0.05,LO:0.03,T:25.5,Q:0.92"
            data_parts = raw_data.split(',')
            parsed = {}
            
            for part in data_parts:
                if ':' in part:
                    key, value = part.split(':')
                    parsed[key] = float(value)
                    
            return parsed
        except Exception as e:
            self.logger.error(f"Error parsing accelerometer data: {e}")
            return None
            
    async def calibrate(self) -> bool:
        """Calibrate the accelerometer."""
        try:
            cal_file = Path(self.settings.hardware.accelerometer_calibration_file)
            if cal_file.exists():
                with open(cal_file, 'r') as f:
                    self.calibration_data = json.load(f)
                self.logger.info("Loaded accelerometer calibration data")
                return True
            else:
                self.logger.warning("No calibration file found for accelerometer")
                return False
        except Exception as e:
            self.logger.error(f"Error loading accelerometer calibration: {e}")
            return False


class EncoderInterface(SensorInterface):
    """Interface for axle encoder."""
    
    def __init__(self, settings: Settings):
        super().__init__("encoder", settings)
        self.serial_connection = None
        self.port = settings.hardware.encoder_port
        self.baud_rate = 9600
        self.pulses_per_meter = 1000  # Configure based on encoder specifications
        self.total_distance = 0.0
        
    async def connect(self) -> bool:
        """Connect to the encoder."""
        try:
            self.serial_connection = serial.Serial(
                port=self.port,
                baudrate=self.baud_rate,
                timeout=1.0
            )
            self.is_connected = True
            self.logger.info(f"Connected to encoder on {self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to encoder: {e}")
            return False
            
    async def disconnect(self) -> bool:
        """Disconnect from the encoder."""
        try:
            if self.serial_connection:
                self.serial_connection.close()
                self.is_connected = False
                self.logger.info("Disconnected from encoder")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from encoder: {e}")
            return False
            
    async def read_data(self) -> Optional[SensorData]:
        """Read data from the encoder."""
        if not self.is_connected:
            return None
            
        try:
            if self.serial_connection.in_waiting > 0:
                raw_data = self.serial_connection.readline().decode('utf-8').strip()
                parsed_data = self._parse_encoder_data(raw_data)
                
                if parsed_data:
                    # Update total distance
                    self.total_distance += parsed_data.get('distance', 0.0)
                    parsed_data['total_distance'] = self.total_distance
                    
                    sensor_data = SensorData(
                        timestamp=time.time(),
                        chainage=self.total_distance,
                        sensor_id=self.sensor_id,
                        data_type="position",
                        values=parsed_data,
                        quality=parsed_data.get('quality_score', 0.95),
                        calibration_applied=True
                    )
                    
                    self.last_reading = sensor_data
                    return sensor_data
                    
        except Exception as e:
            self.logger.error(f"Error reading encoder data: {e}")
            
        return None
        
    def _parse_encoder_data(self, raw_data: str) -> Optional[Dict[str, float]]:
        """Parse raw encoder data."""
        try:
            # Example format: "P:1000,S:45.2,D:1,Q:0.98"
            data_parts = raw_data.split(',')
            parsed = {}
            
            for part in data_parts:
                if ':' in part:
                    key, value = part.split(':')
                    if key == 'P':  # Pulse count
                        parsed['pulse_count'] = int(value)
                        parsed['distance'] = int(value) / self.pulses_per_meter
                    elif key == 'S':  # Speed
                        parsed['speed'] = float(value)
                    elif key == 'D':  # Direction
                        parsed['direction'] = int(value)
                    elif key == 'Q':  # Quality
                        parsed['quality_score'] = float(value)
                        
            return parsed
        except Exception as e:
            self.logger.error(f"Error parsing encoder data: {e}")
            return None


class CameraInterface(SensorInterface):
    """Interface for video recording camera."""
    
    def __init__(self, settings: Settings):
        super().__init__("camera", settings)
        self.camera = None
        self.port = settings.hardware.camera_port
        self.resolution = settings.hardware.video_resolution
        self.fps = settings.hardware.video_fps
        self.frame_count = 0
        self.recording = False
        
    async def connect(self) -> bool:
        """Connect to the camera."""
        try:
            self.camera = cv2.VideoCapture(self.port)
            if not self.camera.isOpened():
                raise Exception("Failed to open camera")
                
            # Set camera properties
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
            self.camera.set(cv2.CAP_PROP_FPS, self.fps)
            
            self.is_connected = True
            self.logger.info(f"Connected to camera on {self.port}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to connect to camera: {e}")
            return False
            
    async def disconnect(self) -> bool:
        """Disconnect from the camera."""
        try:
            if self.camera:
                self.camera.release()
                self.is_connected = False
                self.logger.info("Disconnected from camera")
            return True
        except Exception as e:
            self.logger.error(f"Error disconnecting from camera: {e}")
            return False
            
    async def read_data(self) -> Optional[SensorData]:
        """Read frame from the camera."""
        if not self.is_connected or not self.recording:
            return None
            
        try:
            ret, frame = self.camera.read()
            if ret:
                # Save frame to file
                timestamp = time.time()
                frame_filename = f"frame_{self.frame_count:06d}_{timestamp:.3f}.jpg"
                frame_path = Path(self.settings.storage.video_directory) / frame_filename
                
                cv2.imwrite(str(frame_path), frame)
                
                # Calculate frame quality (simplified)
                quality = self._calculate_frame_quality(frame)
                
                sensor_data = SensorData(
                    timestamp=timestamp,
                    chainage=0.0,
                    sensor_id=self.sensor_id,
                    data_type="video_frame",
                    values={
                        'frame_number': self.frame_count,
                        'file_path': str(frame_path),
                        'quality_score': quality
                    },
                    quality=quality,
                    calibration_applied=False
                )
                
                self.frame_count += 1
                self.last_reading = sensor_data
                return sensor_data
                
        except Exception as e:
            self.logger.error(f"Error reading camera data: {e}")
            
        return None
        
    def _calculate_frame_quality(self, frame) -> float:
        """Calculate frame quality score."""
        try:
            # Simple quality calculation based on brightness and contrast
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            contrast = np.std(gray)
            
            # Normalize quality score (0-1)
            quality = min(1.0, (brightness / 255.0 + contrast / 100.0) / 2.0)
            return quality
        except Exception:
            return 0.5
            
    async def start_recording(self) -> bool:
        """Start video recording."""
        self.recording = True
        self.logger.info("Started video recording")
        return True
        
    async def stop_recording(self) -> bool:
        """Stop video recording."""
        self.recording = False
        self.logger.info("Stopped video recording")
        return True


class DataAcquisitionManager:
    """Main data acquisition manager."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        self.sensors: Dict[str, SensorInterface] = {}
        self.data_callbacks: List[Callable] = []
        self.is_running = False
        self.acquisition_task = None
        
    async def initialize(self):
        """Initialize the data acquisition manager."""
        self.logger.info("Initializing data acquisition manager...")
        
        # Initialize sensors
        self.sensors["laser"] = LaserSensorInterface(self.settings)
        self.sensors["accelerometer"] = AccelerometerInterface(self.settings)
        self.sensors["encoder"] = EncoderInterface(self.settings)
        self.sensors["camera"] = CameraInterface(self.settings)
        
        # Connect to all sensors
        for sensor_id, sensor in self.sensors.items():
            if await sensor.connect():
                await sensor.calibrate()
            else:
                self.logger.error(f"Failed to connect to {sensor_id} sensor")
                
    async def start_acquisition(self):
        """Start data acquisition."""
        if self.is_running:
            return
            
        self.is_running = True
        self.acquisition_task = asyncio.create_task(self._acquisition_loop())
        self.logger.info("Started data acquisition")
        
    async def stop_acquisition(self):
        """Stop data acquisition."""
        if not self.is_running:
            return
            
        self.is_running = False
        if self.acquisition_task:
            self.acquisition_task.cancel()
            try:
                await self.acquisition_task
            except asyncio.CancelledError:
                pass
        self.logger.info("Stopped data acquisition")
        
    async def _acquisition_loop(self):
        """Main data acquisition loop."""
        while self.is_running:
            try:
                # Read data from all sensors
                sensor_data_list = []
                
                for sensor_id, sensor in self.sensors.items():
                    if sensor.is_connected:
                        data = await sensor.read_data()
                        if data:
                            sensor_data_list.append(data)
                            
                # Update chainage for all data based on encoder
                if sensor_data_list:
                    encoder_data = next(
                        (data for data in sensor_data_list if data.sensor_id == "encoder"),
                        None
                    )
                    
                    if encoder_data:
                        chainage = encoder_data.values.get('total_distance', 0.0)
                        for data in sensor_data_list:
                            data.chainage = chainage
                            
                # Notify callbacks
                for callback in self.data_callbacks:
                    try:
                        await callback(sensor_data_list)
                    except Exception as e:
                        self.logger.error(f"Error in data callback: {e}")
                        
                # Sleep based on sampling interval
                await asyncio.sleep(0.1)  # 10Hz sampling rate
                
            except Exception as e:
                self.logger.error(f"Error in acquisition loop: {e}")
                await asyncio.sleep(1.0)
                
    def add_data_callback(self, callback: Callable):
        """Add a callback function for data notifications."""
        self.data_callbacks.append(callback)
        
    def remove_data_callback(self, callback: Callable):
        """Remove a callback function."""
        if callback in self.data_callbacks:
            self.data_callbacks.remove(callback)
            
    async def get_sensor_status(self) -> Dict[str, Dict]:
        """Get status of all sensors."""
        status = {}
        for sensor_id, sensor in self.sensors.items():
            status[sensor_id] = {
                "connected": sensor.is_connected,
                "last_reading": sensor.last_reading.timestamp if sensor.last_reading else None,
                "calibrated": bool(sensor.calibration_data)
            }
        return status
        
    async def shutdown(self):
        """Shutdown the data acquisition manager."""
        await self.stop_acquisition()
        
        # Disconnect all sensors
        for sensor_id, sensor in self.sensors.items():
            await sensor.disconnect()
            
        self.logger.info("Data acquisition manager shutdown complete")











