#!/usr/bin/env python3
"""
ITMS Camera and IoT Sensors Demo
This script demonstrates how cameras and IoT sensors work together
for comprehensive track monitoring in the ITMS system.
"""

import time
import threading
import random
import math
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class SensorType(Enum):
    """Camera and IoT sensor types"""
    # Camera Systems
    CAMERA_FRONT = "Front Camera"
    CAMERA_REAR = "Rear Camera"
    CAMERA_SIDE_LEFT = "Side Camera Left"
    CAMERA_SIDE_RIGHT = "Side Camera Right"
    CAMERA_UNDER = "Under Carriage Camera"
    
    # IoT Sensors
    LASER_GAUGE_LEFT = "Laser Gauge Left"
    LASER_GAUGE_RIGHT = "Laser Gauge Right"
    LASER_ALIGNMENT = "Laser Alignment"
    LASER_CROSS_LEVEL = "Laser Cross Level"
    IMU_ACCELEROMETER = "IMU Accelerometer"
    IMU_GYROSCOPE = "IMU Gyroscope"
    ENCODER = "Axle Encoder"
    GPS = "GPS Receiver"
    SCANNER_3D_LEFT = "3D Scanner Left"
    SCANNER_3D_RIGHT = "3D Scanner Right"
    
    # Additional IoT Sensors
    TEMPERATURE_SENSOR = "Temperature Sensor"
    HUMIDITY_SENSOR = "Humidity Sensor"
    VIBRATION_SENSOR = "Vibration Sensor"
    STRAIN_GAUGE = "Strain Gauge"
    ULTRASONIC_SENSOR = "Ultrasonic Sensor"

class ConnectionStatus(Enum):
    """Connection status"""
    DISCONNECTED = "❌ Disconnected"
    CONNECTING = "🔄 Connecting..."
    CONNECTED = "✅ Connected"
    ERROR = "⚠️ Error"
    CALIBRATING = "🔧 Calibrating"

class AlertLevel(Enum):
    """Alert levels"""
    NORMAL = "🟢 Normal"
    WARNING = "🟡 Warning"
    CRITICAL = "🔴 Critical"
    EMERGENCY = "🚨 Emergency"

@dataclass
class CameraFrame:
    """Camera frame data"""
    timestamp: float
    frame_number: int
    resolution: Tuple[int, int]
    format: str  # JPEG, AVI, etc.
    file_size: int
    quality: float
    detection_results: List[str]

@dataclass
class IoTReading:
    """IoT sensor reading data"""
    timestamp: float
    value: float
    unit: str
    quality: float
    status: str
    alert_level: AlertLevel
    sensor_id: str

@dataclass
class TrackDefect:
    """Track defect detection result"""
    defect_type: str
    severity: str
    location: str
    confidence: float
    timestamp: float
    image_reference: str

class CameraIoTSystem:
    """Integrated Camera and IoT Sensor System"""
    
    def __init__(self):
        self.cameras: Dict[SensorType, Dict] = {}
        self.iot_sensors: Dict[SensorType, Dict] = {}
        self.running = False
        self.chainage = 0.0
        self.speed = 0.0
        self.alerts: List[str] = []
        self.defects: List[TrackDefect] = []
        self.frame_count = 0
        
        # Initialize cameras and IoT sensors
        self._init_cameras()
        self._init_iot_sensors()
        
    def _init_cameras(self):
        """Initialize camera systems"""
        self.cameras = {
            SensorType.CAMERA_FRONT: {
                'port': 'USB0',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'resolution': (3840, 2160),  # 4K
                'fps': 30,
                'format': 'JPEG',
                'frame_count': 0,
                'last_frame': None,
                'purpose': 'Track ahead monitoring'
            },
            SensorType.CAMERA_REAR: {
                'port': 'USB1',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'resolution': (3840, 2160),  # 4K
                'fps': 30,
                'format': 'JPEG',
                'frame_count': 0,
                'last_frame': None,
                'purpose': 'Track behind monitoring'
            },
            SensorType.CAMERA_SIDE_LEFT: {
                'port': 'USB2',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'resolution': (1920, 1080),  # Full HD
                'fps': 25,
                'format': 'JPEG',
                'frame_count': 0,
                'last_frame': None,
                'purpose': 'Left rail monitoring'
            },
            SensorType.CAMERA_SIDE_RIGHT: {
                'port': 'USB3',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'resolution': (1920, 1080),  # Full HD
                'fps': 25,
                'format': 'JPEG',
                'frame_count': 0,
                'last_frame': None,
                'purpose': 'Right rail monitoring'
            },
            SensorType.CAMERA_UNDER: {
                'port': 'USB4',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'resolution': (2560, 1440),  # 2K
                'fps': 20,
                'format': 'JPEG',
                'frame_count': 0,
                'last_frame': None,
                'purpose': 'Under carriage inspection'
            }
        }
    
    def _init_iot_sensors(self):
        """Initialize IoT sensors"""
        self.iot_sensors = {
            # Laser Sensors (IoT)
            SensorType.LASER_GAUGE_LEFT: {
                'port': 'COM1',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 115200,
                'address': 1,
                'baseline': 838.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Left rail distance measurement'
            },
            SensorType.LASER_GAUGE_RIGHT: {
                'port': 'COM2',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 115200,
                'address': 2,
                'baseline': 838.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Right rail distance measurement'
            },
            SensorType.LASER_ALIGNMENT: {
                'port': 'COM3',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 115200,
                'address': 3,
                'baseline': 0.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Track alignment measurement'
            },
            SensorType.LASER_CROSS_LEVEL: {
                'port': 'COM4',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 115200,
                'address': 4,
                'baseline': 0.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Cross level measurement'
            },
            
            # IMU Sensors (IoT)
            SensorType.IMU_ACCELEROMETER: {
                'port': 'SPI0',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baseline': 9.81,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Acceleration measurement'
            },
            SensorType.IMU_GYROSCOPE: {
                'port': 'SPI1',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baseline': 0.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Angular velocity measurement'
            },
            
            # Position Sensors (IoT)
            SensorType.ENCODER: {
                'port': 'COM5',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 9600,
                'pulses_per_revolution': 1000,
                'wheel_diameter': 0.92,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Distance and speed measurement'
            },
            SensorType.GPS: {
                'port': 'COM6',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baudrate': 4800,
                'latitude': 28.6139,
                'longitude': 77.2090,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Location tracking'
            },
            
            # 3D Scanners (IoT)
            SensorType.SCANNER_3D_LEFT: {
                'port': 'Ethernet',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'ip': '192.168.1.100',
                'port_number': 502,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Left rail 3D profile scanning'
            },
            SensorType.SCANNER_3D_RIGHT: {
                'port': 'Ethernet',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'ip': '192.168.1.101',
                'port_number': 502,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Right rail 3D profile scanning'
            },
            
            # Environmental Sensors (IoT)
            SensorType.TEMPERATURE_SENSOR: {
                'port': 'I2C0',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'address': 0x48,
                'baseline': 25.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Environmental temperature monitoring'
            },
            SensorType.HUMIDITY_SENSOR: {
                'port': 'I2C1',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'address': 0x27,
                'baseline': 60.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Environmental humidity monitoring'
            },
            
            # Vibration Sensors (IoT)
            SensorType.VIBRATION_SENSOR: {
                'port': 'SPI2',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baseline': 0.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Track vibration monitoring'
            },
            SensorType.STRAIN_GAUGE: {
                'port': 'ADC0',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baseline': 0.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Track stress monitoring'
            },
            SensorType.ULTRASONIC_SENSOR: {
                'port': 'GPIO',
                'status': ConnectionStatus.DISCONNECTED,
                'connected': False,
                'baseline': 100.0,
                'reading_count': 0,
                'last_reading': None,
                'purpose': 'Obstacle detection'
            }
        }
    
    def connect_all_devices(self) -> bool:
        """Connect to all cameras and IoT sensors"""
        print("🔌 Connecting to ITMS Camera and IoT Sensor System...")
        print("=" * 70)
        print("📹 CAMERAS: Visual monitoring and defect detection")
        print("📡 IoT SENSORS: Real-time data acquisition and monitoring")
        print("=" * 70)
        
        # Connect cameras
        print("\n📹 Connecting Cameras...")
        camera_success = self._connect_cameras()
        
        # Connect IoT sensors
        print("\n📡 Connecting IoT Sensors...")
        iot_success = self._connect_iot_sensors()
        
        # Summary
        total_devices = len(self.cameras) + len(self.iot_sensors)
        connected_devices = sum(1 for c in self.cameras.values() if c['connected']) + \
                          sum(1 for s in self.iot_sensors.values() if s['connected'])
        
        print("\n" + "=" * 70)
        print(f"📊 CONNECTION SUMMARY:")
        print(f"   📹 Cameras: {sum(1 for c in self.cameras.values() if c['connected'])}/{len(self.cameras)} connected")
        print(f"   📡 IoT Sensors: {sum(1 for s in self.iot_sensors.values() if s['connected'])}/{len(self.iot_sensors)} connected")
        print(f"   🔗 Total: {connected_devices}/{total_devices} devices connected")
        
        if connected_devices > 0:
            print(f"🚀 System ACTIVATED - {connected_devices} devices ready for monitoring")
            return True
        else:
            print("❌ NO DEVICES CONNECTED - System cannot operate")
            return False
    
    def _connect_cameras(self) -> int:
        """Connect to camera systems"""
        success_count = 0
        
        for camera_type, config in self.cameras.items():
            print(f"   📹 Connecting {camera_type.value} on {config['port']}...")
            
            config['status'] = ConnectionStatus.CONNECTING
            time.sleep(0.3)
            
            if random.random() > 0.05:  # 95% success rate for cameras
                config['status'] = ConnectionStatus.CONNECTED
                config['connected'] = True
                success_count += 1
                print(f"      ✅ {camera_type.value} connected ({config['resolution'][0]}x{config['resolution'][1]}, {config['fps']}fps)")
                
                # Simulate camera initialization
                print(f"      🔧 Initializing {camera_type.value}...")
                time.sleep(0.2)
                print(f"      ✅ {camera_type.value} ready for {config['purpose']}")
            else:
                config['status'] = ConnectionStatus.ERROR
                config['connected'] = False
                print(f"      ❌ Failed to connect {camera_type.value}")
        
        return success_count
    
    def _connect_iot_sensors(self) -> int:
        """Connect to IoT sensors"""
        success_count = 0
        
        for sensor_type, config in self.iot_sensors.items():
            print(f"   📡 Connecting {sensor_type.value} on {config['port']}...")
            
            config['status'] = ConnectionStatus.CONNECTING
            time.sleep(0.2)
            
            if random.random() > 0.1:  # 90% success rate for IoT sensors
                config['status'] = ConnectionStatus.CONNECTED
                config['connected'] = True
                success_count += 1
                print(f"      ✅ {sensor_type.value} connected")
                
                # Simulate sensor calibration
                print(f"      🔧 Calibrating {sensor_type.value}...")
                time.sleep(0.2)
                print(f"      ✅ {sensor_type.value} calibrated for {config['purpose']}")
            else:
                config['status'] = ConnectionStatus.ERROR
                config['connected'] = False
                print(f"      ❌ Failed to connect {sensor_type.value}")
        
        return success_count
    
    def start_monitoring(self):
        """Start integrated camera and IoT monitoring"""
        if not self.running:
            self.running = True
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop)
            self.monitoring_thread.daemon = True
            self.monitoring_thread.start()
            
            connected_cameras = sum(1 for c in self.cameras.values() if c['connected'])
            connected_sensors = sum(1 for s in self.iot_sensors.values() if s['connected'])
            
            print(f"\n🚀 Started integrated monitoring system")
            print(f"   📹 {connected_cameras} cameras active")
            print(f"   📡 {connected_sensors} IoT sensors active")
            print(f"   🔄 Real-time data fusion and analysis running")
    
    def stop_monitoring(self):
        """Stop monitoring"""
        self.running = False
        if hasattr(self, 'monitoring_thread'):
            self.monitoring_thread.join()
        print("🛑 Stopped monitoring system")
    
    def _monitoring_loop(self):
        """Main monitoring loop - integrates camera and IoT data"""
        while self.running:
            try:
                # Update position
                self.chainage += self.speed * 0.277778 * 0.1
                self.speed = 50 + random.uniform(-10, 10)
                
                # Capture camera frames
                self._capture_camera_frames()
                
                # Read IoT sensor data
                self._read_iot_sensors()
                
                # Perform integrated analysis
                self._integrated_analysis()
                
                time.sleep(0.1)  # 10Hz monitoring
                
            except Exception as e:
                print(f"⚠️ Monitoring error: {str(e)}")
                time.sleep(1.0)
    
    def _capture_camera_frames(self):
        """Capture frames from connected cameras"""
        for camera_type, config in self.cameras.items():
            if config['connected']:
                self.frame_count += 1
                
                # Simulate frame capture
                frame = CameraFrame(
                    timestamp=time.time(),
                    frame_number=self.frame_count,
                    resolution=config['resolution'],
                    format=config['format'],
                    file_size=random.randint(500000, 2000000),  # 500KB to 2MB
                    quality=random.uniform(0.8, 1.0),
                    detection_results=self._simulate_defect_detection(camera_type)
                )
                
                config['last_frame'] = frame
                config['frame_count'] += 1
                
                # Log significant detections
                if frame.detection_results:
                    for detection in frame.detection_results:
                        self.alerts.append(f"📹 {camera_type.value}: {detection}")
    
    def _read_iot_sensors(self):
        """Read data from connected IoT sensors"""
        for sensor_type, config in self.iot_sensors.items():
            if config['connected']:
                # Simulate sensor reading
                reading = self._simulate_sensor_reading(sensor_type, config)
                if reading:
                    config['last_reading'] = reading
                    config['reading_count'] += 1
                    
                    # Check for alerts
                    if reading.alert_level != AlertLevel.NORMAL:
                        self.alerts.append(f"📡 {sensor_type.value}: {reading.value:.2f} {reading.unit} - {reading.alert_level.value}")
    
    def _simulate_defect_detection(self, camera_type: SensorType) -> List[str]:
        """Simulate defect detection from camera frames"""
        detections = []
        
        # Simulate different defects based on camera position
        if camera_type == SensorType.CAMERA_FRONT:
            if random.random() < 0.05:  # 5% chance
                detections.append("Crack detected in rail surface")
            if random.random() < 0.03:  # 3% chance
                detections.append("Missing rail fastening")
                
        elif camera_type == SensorType.CAMERA_SIDE_LEFT:
            if random.random() < 0.04:  # 4% chance
                detections.append("Rail wear detected")
            if random.random() < 0.02:  # 2% chance
                detections.append("Ballast contamination")
                
        elif camera_type == SensorType.CAMERA_SIDE_RIGHT:
            if random.random() < 0.04:  # 4% chance
                detections.append("Rail wear detected")
            if random.random() < 0.02:  # 2% chance
                detections.append("Ballast contamination")
                
        elif camera_type == SensorType.CAMERA_UNDER:
            if random.random() < 0.06:  # 6% chance
                detections.append("Sleeper damage detected")
            if random.random() < 0.03:  # 3% chance
                detections.append("Track geometry anomaly")
        
        return detections
    
    def _simulate_sensor_reading(self, sensor_type: SensorType, config: Dict) -> Optional[IoTReading]:
        """Simulate IoT sensor reading"""
        try:
            timestamp = time.time()
            quality = random.uniform(0.85, 1.0)
            alert_level = AlertLevel.NORMAL
            
            if sensor_type in [SensorType.LASER_GAUGE_LEFT, SensorType.LASER_GAUGE_RIGHT]:
                value = config['baseline'] + random.uniform(-2, 2)
                unit = "mm"
                
                # Simulate gauge defects
                if self.chainage > 100 and self.chainage < 150:
                    value += 8
                    alert_level = AlertLevel.WARNING
                    
            elif sensor_type in [SensorType.LASER_ALIGNMENT, SensorType.LASER_CROSS_LEVEL]:
                value = random.uniform(-5, 5)
                unit = "mm"
                
                # Simulate alignment issues
                if self.chainage > 200 and self.chainage < 250:
                    value = 10
                    alert_level = AlertLevel.CRITICAL
                    
            elif sensor_type == SensorType.IMU_ACCELEROMETER:
                value = random.uniform(-0.5, 0.5)
                unit = "m/s²"
                
                # Simulate ride quality issues
                if self.chainage > 300 and self.chainage < 350:
                    value = 0.8
                    alert_level = AlertLevel.WARNING
                    
            elif sensor_type == SensorType.TEMPERATURE_SENSOR:
                value = config['baseline'] + random.uniform(-5, 5)
                unit = "°C"
                
            elif sensor_type == SensorType.HUMIDITY_SENSOR:
                value = config['baseline'] + random.uniform(-10, 10)
                unit = "%"
                
            elif sensor_type == SensorType.VIBRATION_SENSOR:
                value = random.uniform(0, 0.5)
                unit = "g"
                
                if value > 0.3:
                    alert_level = AlertLevel.WARNING
                    
            elif sensor_type == SensorType.STRAIN_GAUGE:
                value = random.uniform(-100, 100)
                unit = "με"
                
            elif sensor_type == SensorType.ULTRASONIC_SENSOR:
                value = random.uniform(50, 150)
                unit = "cm"
                
                if value < 80:  # Obstacle detected
                    alert_level = AlertLevel.WARNING
                    
            else:
                value = config.get('baseline', 0) + random.uniform(-1, 1)
                unit = "units"
            
            return IoTReading(
                timestamp=timestamp,
                value=value,
                unit=unit,
                quality=quality,
                status="OK",
                alert_level=alert_level,
                sensor_id=sensor_type.value
            )
            
        except Exception as e:
            print(f"⚠️ Error reading {sensor_type.value}: {str(e)}")
            return None
    
    def _integrated_analysis(self):
        """Perform integrated analysis using both camera and IoT data"""
        # Combine camera and sensor data for comprehensive analysis
        camera_detections = []
        sensor_alerts = []
        
        # Collect camera detections
        for camera_type, config in self.cameras.items():
            if config['connected'] and config['last_frame']:
                camera_detections.extend(config['last_frame'].detection_results)
        
        # Collect sensor alerts
        for sensor_type, config in self.iot_sensors.items():
            if config['connected'] and config['last_reading']:
                if config['last_reading'].alert_level != AlertLevel.NORMAL:
                    sensor_alerts.append(f"{sensor_type.value}: {config['last_reading'].value:.2f} {config['last_reading'].unit}")
        
        # Perform correlation analysis
        if camera_detections and sensor_alerts:
            # Create integrated defect record
            defect = TrackDefect(
                defect_type="Integrated Detection",
                severity="Medium",
                location=f"Chainage {self.chainage:.1f}m",
                confidence=0.85,
                timestamp=time.time(),
                image_reference=f"Frame_{self.frame_count}"
            )
            self.defects.append(defect)
            
            # Log integrated findings
            self.alerts.append(f"🔍 INTEGRATED ANALYSIS: {len(camera_detections)} visual + {len(sensor_alerts)} sensor alerts")
    
    def print_status(self):
        """Print comprehensive system status"""
        print("\n" + "=" * 80)
        print("🚂 ITMS CAMERA & IoT SENSOR SYSTEM STATUS")
        print("=" * 80)
        
        # System overview
        connected_cameras = sum(1 for c in self.cameras.values() if c['connected'])
        connected_sensors = sum(1 for s in self.iot_sensors.values() if s['connected'])
        total_frames = sum(c['frame_count'] for c in self.cameras.values())
        total_readings = sum(s['reading_count'] for s in self.iot_sensors.values())
        
        print(f"📊 SYSTEM OVERVIEW:")
        print(f"   📹 Cameras: {connected_cameras}/{len(self.cameras)} connected")
        print(f"   📡 IoT Sensors: {connected_sensors}/{len(self.iot_sensors)} connected")
        print(f"   🎬 Total Frames: {total_frames}")
        print(f"   📈 Total Readings: {total_readings}")
        
        # Camera status
        print(f"\n📹 CAMERA STATUS:")
        for camera_type, config in self.cameras.items():
            status_icon = "✅" if config['connected'] else "❌"
            frame_info = f" ({config['frame_count']} frames)" if config['connected'] else ""
            print(f"   {status_icon} {camera_type.value}: {config['status'].value}{frame_info}")
        
        # IoT sensor status
        print(f"\n📡 IoT SENSOR STATUS:")
        for sensor_type, config in self.iot_sensors.items():
            status_icon = "✅" if config['connected'] else "❌"
            reading_info = f" ({config['reading_count']} readings)" if config['connected'] else ""
            print(f"   {status_icon} {sensor_type.value}: {config['status'].value}{reading_info}")
        
        # Recent detections
        if self.alerts:
            print(f"\n🚨 RECENT DETECTIONS ({len(self.alerts)}):")
            for alert in self.alerts[-5:]:  # Show last 5
                print(f"   {alert}")
        
        # System info
        print(f"\n📍 SYSTEM INFO:")
        print(f"   Chainage: {self.chainage:.1f} m")
        print(f"   Speed: {self.speed:.1f} km/h")
        print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        
        print("=" * 80)

def main():
    """Main demonstration function"""
    print("🚂 ITMS Camera & IoT Sensor Integration Demo")
    print("=" * 60)
    print("This demo shows how cameras and IoT sensors work together")
    print("for comprehensive track monitoring and defect detection.")
    print("=" * 60)
    
    # Create system
    system = CameraIoTSystem()
    
    try:
        # Connect devices
        if system.connect_all_devices():
            print("\n✅ System connected successfully!")
            
            # Start monitoring
            system.start_monitoring()
            
            # Monitor for 30 seconds
            print("\n🔄 Starting integrated monitoring...")
            print("Press Ctrl+C to stop")
            print()
            
            for i in range(30):
                time.sleep(1)
                
                # Print status every 5 seconds
                if (i + 1) % 5 == 0:
                    system.print_status()
            
            # Stop monitoring
            system.stop_monitoring()
            
        else:
            print("❌ No devices connected")
            print("⚠️  System cannot operate without connected devices")
    
    except KeyboardInterrupt:
        print("\n\n🛑 Demo stopped by user")
        system.stop_monitoring()
    
    except Exception as e:
        print(f"\n❌ Demo error: {str(e)}")
        system.stop_monitoring()
    
    finally:
        print("\n🔌 Disconnecting all devices...")
        print("✅ Demo completed")

if __name__ == "__main__":
    main()
