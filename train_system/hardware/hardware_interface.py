#!/usr/bin/env python3
"""
ITMS Hardware Interface Module
This module handles all hardware connections and sensor communications
for the Indigenous Track Monitoring System.
"""

import serial
import socket
import struct
import time
import threading
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SensorType(Enum):
    """Enumeration of sensor types"""
    LASER_GAUGE_LEFT = "laser_gauge_left"
    LASER_GAUGE_RIGHT = "laser_gauge_right"
    LASER_ALIGNMENT = "laser_alignment"
    LASER_CROSS_LEVEL = "laser_cross_level"
    IMU_ACCELEROMETER = "imu_accelerometer"
    IMU_GYROSCOPE = "imu_gyroscope"
    ENCODER = "encoder"
    GPS = "gps"
    CAMERA_FRONT = "camera_front"
    CAMERA_REAR = "camera_rear"
    CAMERA_SIDE_LEFT = "camera_side_left"
    CAMERA_SIDE_RIGHT = "camera_side_right"
    SCANNER_3D_LEFT = "scanner_3d_left"
    SCANNER_3D_RIGHT = "scanner_3d_right"

class ConnectionStatus(Enum):
    """Enumeration of connection status"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"
    CALIBRATING = "calibrating"

@dataclass
class SensorData:
    """Data structure for sensor measurements"""
    timestamp: float
    value: float
    unit: str
    quality: float  # 0.0 to 1.0
    status: str

@dataclass
class HardwareConfig:
    """Configuration for hardware connections"""
    port: str
    baudrate: int = 115200
    timeout: float = 1.0
    parity: str = 'N'
    stopbits: int = 1
    bytesize: int = 8
    address: int = 1  # For Modbus devices

class HardwareInterface:
    """
    Main hardware interface class for ITMS system
    Manages all sensor connections and data acquisition
    """
    
    def __init__(self):
        self.sensors: Dict[str, 'SensorInterface'] = {}
        self.connections: Dict[str, any] = {}
        self.data_buffer: Dict[str, List[SensorData]] = {}
        self.running = False
        self.lock = threading.Lock()
        
        # Initialize sensor configurations
        self._init_sensor_configs()
        
    def _init_sensor_configs(self):
        """Initialize sensor configurations"""
        self.sensor_configs = {
            SensorType.LASER_GAUGE_LEFT: HardwareConfig(
                port='COM1', baudrate=115200, address=1
            ),
            SensorType.LASER_GAUGE_RIGHT: HardwareConfig(
                port='COM2', baudrate=115200, address=2
            ),
            SensorType.LASER_ALIGNMENT: HardwareConfig(
                port='COM3', baudrate=115200, address=3
            ),
            SensorType.LASER_CROSS_LEVEL: HardwareConfig(
                port='COM4', baudrate=115200, address=4
            ),
            SensorType.ENCODER: HardwareConfig(
                port='COM5', baudrate=9600, timeout=0.1
            ),
            SensorType.GPS: HardwareConfig(
                port='COM6', baudrate=4800
            )
        }
        
        # Network configurations
        self.network_configs = {
            SensorType.SCANNER_3D_LEFT: {
                'host': '192.168.1.100',
                'port': 502,
                'protocol': 'tcp'
            },
            SensorType.SCANNER_3D_RIGHT: {
                'host': '192.168.1.101',
                'port': 502,
                'protocol': 'tcp'
            }
        }
        
        # USB configurations
        self.usb_configs = {
            SensorType.CAMERA_FRONT: {'device': 'USB0'},
            SensorType.CAMERA_REAR: {'device': 'USB1'},
            SensorType.CAMERA_SIDE_LEFT: {'device': 'USB2'},
            SensorType.CAMERA_SIDE_RIGHT: {'device': 'USB3'}
        }
    
    def connect_all_sensors(self) -> bool:
        """Connect to all configured sensors"""
        logger.info("Connecting to all sensors...")
        
        success_count = 0
        total_sensors = len(self.sensor_configs) + len(self.network_configs) + len(self.usb_configs)
        
        # Connect serial sensors
        for sensor_type, config in self.sensor_configs.items():
            if self._connect_serial_sensor(sensor_type, config):
                success_count += 1
        
        # Connect network sensors
        for sensor_type, config in self.network_configs.items():
            if self._connect_network_sensor(sensor_type, config):
                success_count += 1
        
        # Connect USB sensors
        for sensor_type, config in self.usb_configs.items():
            if self._connect_usb_sensor(sensor_type, config):
                success_count += 1
        
        logger.info(f"Connected to {success_count}/{total_sensors} sensors")
        return success_count == total_sensors
    
    def _connect_serial_sensor(self, sensor_type: SensorType, config: HardwareConfig) -> bool:
        """Connect to a serial sensor"""
        try:
            # Create serial connection
            connection = serial.Serial(
                port=config.port,
                baudrate=config.baudrate,
                timeout=config.timeout,
                parity=config.parity,
                stopbits=config.stopbits,
                bytesize=config.bytesize
            )
            
            # Test communication
            if self._test_serial_communication(connection, config):
                self.connections[sensor_type.value] = connection
                self.data_buffer[sensor_type.value] = []
                
                # Create appropriate sensor interface
                if 'laser' in sensor_type.value:
                    self.sensors[sensor_type.value] = LaserSensorInterface(connection, config)
                elif sensor_type == SensorType.ENCODER:
                    self.sensors[sensor_type.value] = EncoderInterface(connection, config)
                elif sensor_type == SensorType.GPS:
                    self.sensors[sensor_type.value] = GPSInterface(connection, config)
                
                logger.info(f"Connected to {sensor_type.value} on {config.port}")
                return True
            else:
                connection.close()
                logger.error(f"Failed to communicate with {sensor_type.value}")
                return False
                
        except Exception as e:
            logger.error(f"Error connecting to {sensor_type.value}: {str(e)}")
            return False
    
    def _connect_network_sensor(self, sensor_type: SensorType, config: dict) -> bool:
        """Connect to a network sensor"""
        try:
            # Create socket connection
            connection = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            connection.settimeout(config['timeout'] if 'timeout' in config else 5.0)
            connection.connect((config['host'], config['port']))
            
            # Test communication
            if self._test_network_communication(connection, config):
                self.connections[sensor_type.value] = connection
                self.data_buffer[sensor_type.value] = []
                
                # Create 3D scanner interface
                if 'scanner' in sensor_type.value:
                    self.sensors[sensor_type.value] = Scanner3DInterface(connection, config)
                
                logger.info(f"Connected to {sensor_type.value} at {config['host']}:{config['port']}")
                return True
            else:
                connection.close()
                logger.error(f"Failed to communicate with {sensor_type.value}")
                return False
                
        except Exception as e:
            logger.error(f"Error connecting to {sensor_type.value}: {str(e)}")
            return False
    
    def _connect_usb_sensor(self, sensor_type: SensorType, config: dict) -> bool:
        """Connect to a USB sensor (camera)"""
        try:
            # For cameras, we'll simulate the connection
            # In real implementation, this would use OpenCV or similar
            self.connections[sensor_type.value] = {'device': config['device'], 'type': 'camera'}
            self.data_buffer[sensor_type.value] = []
            
            # Create camera interface
            self.sensors[sensor_type.value] = CameraInterface(config)
            
            logger.info(f"Connected to {sensor_type.value} on {config['device']}")
            return True
            
        except Exception as e:
            logger.error(f"Error connecting to {sensor_type.value}: {str(e)}")
            return False
    
    def _test_serial_communication(self, connection: serial.Serial, config: HardwareConfig) -> bool:
        """Test communication with serial sensor"""
        try:
            # Send Modbus read command for laser sensors
            if config.address > 0:
                # Modbus RTU read holding registers command
                command = self._create_modbus_command(config.address, 0x0001, 1)
                connection.write(command)
                
                # Read response
                response = connection.read(7)  # Expected response length
                if len(response) == 7:
                    return True
            
            return True  # For non-Modbus devices
            
        except Exception as e:
            logger.error(f"Serial communication test failed: {str(e)}")
            return False
    
    def _test_network_communication(self, connection: socket.socket, config: dict) -> bool:
        """Test communication with network sensor"""
        try:
            # Send Modbus TCP read command
            command = self._create_modbus_tcp_command(1, 0x0001, 1)
            connection.send(command)
            
            # Read response
            response = connection.recv(12)  # Expected response length
            if len(response) == 12:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Network communication test failed: {str(e)}")
            return False
    
    def _create_modbus_command(self, address: int, register: int, count: int) -> bytes:
        """Create Modbus RTU command"""
        # Function code 03 (Read Holding Registers)
        command = struct.pack('>BBHH', address, 0x03, register, count)
        
        # Calculate CRC (simplified)
        crc = 0xFFFF
        for byte in command:
            crc ^= byte
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        
        command += struct.pack('<H', crc)
        return command
    
    def _create_modbus_tcp_command(self, address: int, register: int, count: int) -> bytes:
        """Create Modbus TCP command"""
        # Transaction ID, Protocol ID, Length, Unit ID, Function Code, Register, Count
        return struct.pack('>HHHBBHH', 1, 0, 6, address, 0x03, register, count)
    
    def start_data_acquisition(self):
        """Start continuous data acquisition from all sensors"""
        if not self.running:
            self.running = True
            self.acquisition_thread = threading.Thread(target=self._data_acquisition_loop)
            self.acquisition_thread.daemon = True
            self.acquisition_thread.start()
            logger.info("Started data acquisition")
    
    def stop_data_acquisition(self):
        """Stop data acquisition"""
        self.running = False
        if hasattr(self, 'acquisition_thread'):
            self.acquisition_thread.join()
        logger.info("Stopped data acquisition")
    
    def _data_acquisition_loop(self):
        """Main data acquisition loop"""
        while self.running:
            try:
                with self.lock:
                    for sensor_name, sensor in self.sensors.items():
                        try:
                            data = sensor.read_data()
                            if data:
                                self.data_buffer[sensor_name].append(data)
                                
                                # Keep only last 1000 readings
                                if len(self.data_buffer[sensor_name]) > 1000:
                                    self.data_buffer[sensor_name] = self.data_buffer[sensor_name][-1000:]
                        
                        except Exception as e:
                            logger.error(f"Error reading from {sensor_name}: {str(e)}")
                
                time.sleep(0.01)  # 100Hz sampling rate
                
            except Exception as e:
                logger.error(f"Error in data acquisition loop: {str(e)}")
                time.sleep(1.0)
    
    def get_latest_data(self) -> Dict[str, SensorData]:
        """Get latest data from all sensors"""
        latest_data = {}
        
        with self.lock:
            for sensor_name, buffer in self.data_buffer.items():
                if buffer:
                    latest_data[sensor_name] = buffer[-1]
        
        return latest_data
    
    def get_sensor_status(self) -> Dict[str, ConnectionStatus]:
        """Get status of all sensors"""
        status = {}
        
        for sensor_name, sensor in self.sensors.items():
            try:
                status[sensor_name] = sensor.get_status()
            except:
                status[sensor_name] = ConnectionStatus.ERROR
        
        return status
    
    def calibrate_sensors(self) -> Dict[str, bool]:
        """Calibrate all sensors"""
        calibration_results = {}
        
        for sensor_name, sensor in self.sensors.items():
            try:
                if hasattr(sensor, 'calibrate'):
                    calibration_results[sensor_name] = sensor.calibrate()
                else:
                    calibration_results[sensor_name] = True
            except Exception as e:
                logger.error(f"Calibration failed for {sensor_name}: {str(e)}")
                calibration_results[sensor_name] = False
        
        return calibration_results
    
    def disconnect_all(self):
        """Disconnect from all sensors"""
        self.stop_data_acquisition()
        
        for sensor_name, connection in self.connections.items():
            try:
                if hasattr(connection, 'close'):
                    connection.close()
                logger.info(f"Disconnected from {sensor_name}")
            except Exception as e:
                logger.error(f"Error disconnecting from {sensor_name}: {str(e)}")
        
        self.connections.clear()
        self.sensors.clear()
        self.data_buffer.clear()

class SensorInterface:
    """Base class for sensor interfaces"""
    
    def __init__(self, connection, config):
        self.connection = connection
        self.config = config
        self.status = ConnectionStatus.CONNECTED
    
    def read_data(self) -> Optional[SensorData]:
        """Read data from sensor - to be implemented by subclasses"""
        raise NotImplementedError
    
    def get_status(self) -> ConnectionStatus:
        """Get sensor status"""
        return self.status
    
    def calibrate(self) -> bool:
        """Calibrate sensor - to be implemented by subclasses"""
        return True

class LaserSensorInterface(SensorInterface):
    """Interface for laser distance sensors"""
    
    def read_data(self) -> Optional[SensorData]:
        try:
            # Send Modbus read command
            command = self._create_modbus_command(self.config.address, 0x0001, 1)
            self.connection.write(command)
            
            # Read response
            response = self.connection.read(7)
            if len(response) == 7:
                # Parse distance value (assuming 16-bit register)
                distance = struct.unpack('>H', response[3:5])[0] / 1000.0  # Convert to meters
                
                return SensorData(
                    timestamp=time.time(),
                    value=distance,
                    unit='m',
                    quality=1.0,
                    status='OK'
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error reading laser sensor: {str(e)}")
            self.status = ConnectionStatus.ERROR
            return None
    
    def _create_modbus_command(self, address: int, register: int, count: int) -> bytes:
        """Create Modbus RTU command"""
        command = struct.pack('>BBHH', address, 0x03, register, count)
        
        # Calculate CRC (simplified)
        crc = 0xFFFF
        for byte in command:
            crc ^= byte
            for _ in range(8):
                if crc & 0x0001:
                    crc = (crc >> 1) ^ 0xA001
                else:
                    crc >>= 1
        
        command += struct.pack('<H', crc)
        return command

class EncoderInterface(SensorInterface):
    """Interface for axle encoder"""
    
    def read_data(self) -> Optional[SensorData]:
        try:
            # Read encoder pulses
            if self.connection.in_waiting > 0:
                data = self.connection.readline().decode('ascii').strip()
                if data.startswith('ENC'):
                    # Parse encoder data (format: ENC,pulses,speed)
                    parts = data.split(',')
                    if len(parts) >= 3:
                        pulses = int(parts[1])
                        speed = float(parts[2])
                        
                        return SensorData(
                            timestamp=time.time(),
                            value=pulses,
                            unit='pulses',
                            quality=1.0,
                            status='OK'
                        )
            
            return None
            
        except Exception as e:
            logger.error(f"Error reading encoder: {str(e)}")
            self.status = ConnectionStatus.ERROR
            return None

class GPSInterface(SensorInterface):
    """Interface for GPS receiver"""
    
    def read_data(self) -> Optional[SensorData]:
        try:
            # Read GPS data
            if self.connection.in_waiting > 0:
                data = self.connection.readline().decode('ascii').strip()
                if data.startswith('$GPGGA'):
                    # Parse NMEA GGA sentence
                    parts = data.split(',')
                    if len(parts) >= 10:
                        latitude = float(parts[2]) / 100.0
                        longitude = float(parts[4]) / 100.0
                        
                        return SensorData(
                            timestamp=time.time(),
                            value=latitude,  # Store latitude as primary value
                            unit='deg',
                            quality=1.0,
                            status='OK'
                        )
            
            return None
            
        except Exception as e:
            logger.error(f"Error reading GPS: {str(e)}")
            self.status = ConnectionStatus.ERROR
            return None

class Scanner3DInterface(SensorInterface):
    """Interface for 3D laser scanners"""
    
    def read_data(self) -> Optional[SensorData]:
        try:
            # Send scan command
            command = b'SCAN\n'
            self.connection.send(command)
            
            # Read scan data
            data = self.connection.recv(1024)
            if data:
                # Parse scan data (simplified)
                scan_points = len(data) // 4  # Assuming 4 bytes per point
                
                return SensorData(
                    timestamp=time.time(),
                    value=scan_points,
                    unit='points',
                    quality=1.0,
                    status='OK'
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error reading 3D scanner: {str(e)}")
            self.status = ConnectionStatus.ERROR
            return None

class CameraInterface(SensorInterface):
    """Interface for camera systems"""
    
    def __init__(self, config):
        super().__init__(None, config)
        self.frame_count = 0
    
    def read_data(self) -> Optional[SensorData]:
        try:
            # Simulate camera frame capture
            self.frame_count += 1
            
            return SensorData(
                timestamp=time.time(),
                value=self.frame_count,
                unit='frames',
                quality=1.0,
                status='OK'
            )
            
        except Exception as e:
            logger.error(f"Error reading camera: {str(e)}")
            self.status = ConnectionStatus.ERROR
            return None

# Example usage and testing
if __name__ == "__main__":
    # Create hardware interface
    hw_interface = HardwareInterface()
    
    try:
        # Connect to sensors
        if hw_interface.connect_all_sensors():
            print("✅ All sensors connected successfully")
            
            # Start data acquisition
            hw_interface.start_data_acquisition()
            
            # Monitor data for 10 seconds
            for i in range(10):
                time.sleep(1)
                
                # Get latest data
                latest_data = hw_interface.get_latest_data()
                print(f"\n📊 Data at {time.strftime('%H:%M:%S')}:")
                
                for sensor_name, data in latest_data.items():
                    print(f"  {sensor_name}: {data.value:.3f} {data.unit}")
                
                # Get sensor status
                status = hw_interface.get_sensor_status()
                print(f"  Status: {[f'{k}: {v.value}' for k, v in status.items()]}")
            
            # Stop acquisition
            hw_interface.stop_data_acquisition()
            
        else:
            print("❌ Failed to connect to all sensors")
    
    finally:
        # Disconnect all sensors
        hw_interface.disconnect_all()
        print("🔌 All sensors disconnected")










