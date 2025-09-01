#!/usr/bin/env python3
"""
ITMS Sensor Connection Demo
This script demonstrates real-time sensor connections and reactions
for the Indigenous Track Monitoring System.
"""

import time
import threading
import random
import math
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass
from enum import Enum

class SensorType(Enum):
    """Sensor types for ITMS"""
    LASER_GAUGE_LEFT = "Laser Gauge Left"
    LASER_GAUGE_RIGHT = "Laser Gauge Right"
    LASER_ALIGNMENT = "Laser Alignment"
    LASER_CROSS_LEVEL = "Laser Cross Level"
    IMU_ACCELEROMETER = "IMU Accelerometer"
    IMU_GYROSCOPE = "IMU Gyroscope"
    ENCODER = "Axle Encoder"
    GPS = "GPS Receiver"
    CAMERA_FRONT = "Front Camera"
    CAMERA_REAR = "Rear Camera"
    SCANNER_3D_LEFT = "3D Scanner Left"
    SCANNER_3D_RIGHT = "3D Scanner Right"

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
class SensorReading:
    """Sensor reading data"""
    timestamp: float
    value: float
    unit: str
    quality: float
    status: str
    alert_level: AlertLevel

@dataclass
class TrackGeometry:
    """Track geometry measurements"""
    gauge: float  # mm
    alignment: float  # mm
    cross_level: float  # mm
    twist: float  # mm
    unevenness: float  # mm

@dataclass
class Acceleration:
    """Acceleration measurements"""
    vertical: float  # m/s²
    lateral: float  # m/s²
    longitudinal: float  # m/s²

class SensorSimulator:
    """Simulates real sensor behavior and reactions"""
    
    def __init__(self):
        self.sensors: Dict[SensorType, Dict] = {}
        self.running = False
        self.chainage = 0.0  # meters
        self.speed = 0.0  # km/h
        self.alerts: List[str] = []
        self.reactions: List[str] = []
        self.measurement_active = False  # Only true when sensors are connected
        
        # Initialize sensors
        self._init_sensors()
        
    def _init_sensors(self):
        """Initialize sensor configurations"""
        self.sensors = {
            SensorType.LASER_GAUGE_LEFT: {
                'port': 'COM1',
                'baudrate': 115200,
                'address': 1,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'calibration_factor': 1.0,
                'baseline': 838.0,  # mm (half of 1676mm gauge)
                'connected': False,
                'measurement_count': 0
            },
            SensorType.LASER_GAUGE_RIGHT: {
                'port': 'COM2',
                'baudrate': 115200,
                'address': 2,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'calibration_factor': 1.0,
                'baseline': 838.0,  # mm (half of 1676mm gauge)
                'connected': False,
                'measurement_count': 0
            },
            SensorType.LASER_ALIGNMENT: {
                'port': 'COM3',
                'baudrate': 115200,
                'address': 3,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'calibration_factor': 1.0,
                'baseline': 0.0,  # mm
                'connected': False,
                'measurement_count': 0
            },
            SensorType.LASER_CROSS_LEVEL: {
                'port': 'COM4',
                'baudrate': 115200,
                'address': 4,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'calibration_factor': 1.0,
                'baseline': 0.0,  # mm
                'connected': False,
                'measurement_count': 0
            },
            SensorType.IMU_ACCELEROMETER: {
                'port': 'SPI0',
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'calibration_factor': 1.0,
                'baseline': 9.81,  # m/s² (gravity)
                'connected': False,
                'measurement_count': 0
            },
            SensorType.ENCODER: {
                'port': 'COM5',
                'baudrate': 9600,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'pulses_per_revolution': 1000,
                'wheel_diameter': 0.92,  # meters
                'connected': False,
                'measurement_count': 0
            },
            SensorType.GPS: {
                'port': 'COM6',
                'baudrate': 4800,
                'status': ConnectionStatus.DISCONNECTED,
                'last_reading': None,
                'latitude': 28.6139,  # Delhi coordinates
                'longitude': 77.2090,
                'connected': False,
                'measurement_count': 0
            }
        }
    
    def connect_sensors(self) -> bool:
        """Connect to all sensors"""
        print("🔌 Connecting to ITMS sensors...")
        print("=" * 60)
        print("📋 IMPORTANT: Measurements will ONLY start when sensors are connected!")
        print("=" * 60)
        
        success_count = 0
        total_sensors = len(self.sensors)
        
        for sensor_type, config in self.sensors.items():
            print(f"📡 Connecting to {sensor_type.value} on {config['port']}...")
            
            # Simulate connection process
            config['status'] = ConnectionStatus.CONNECTING
            time.sleep(0.5)  # Simulate connection time
            
            # Simulate connection success/failure
            if random.random() > 0.1:  # 90% success rate
                config['status'] = ConnectionStatus.CONNECTED
                config['connected'] = True
                success_count += 1
                print(f"   ✅ {sensor_type.value} connected successfully")
                
                # Simulate calibration
                print(f"   🔧 Calibrating {sensor_type.value}...")
                config['status'] = ConnectionStatus.CALIBRATING
                time.sleep(0.3)
                config['status'] = ConnectionStatus.CONNECTED
                print(f"   ✅ {sensor_type.value} calibrated and ready for measurements")
                
            else:
                config['status'] = ConnectionStatus.ERROR
                config['connected'] = False
                print(f"   ❌ Failed to connect to {sensor_type.value}")
                print(f"   ⚠️  No measurements possible from {sensor_type.value}")
        
        print("=" * 60)
        print(f"📊 Connection Summary: {success_count}/{total_sensors} sensors connected")
        
        # Check if we can start measurements
        if success_count > 0:
            self.measurement_active = True
            print(f"🚀 Measurement system ACTIVATED - {success_count} sensors ready")
            self.reactions.append(f"📊 Measurement system started with {success_count} connected sensors")
        else:
            print("❌ NO SENSORS CONNECTED - Measurements cannot start")
            self.reactions.append("❌ Measurement system disabled - no sensors connected")
        
        print()
        return success_count > 0
    
    def start_monitoring(self):
        """Start real-time sensor monitoring"""
        if not self.running:
            self.running = True
            self.monitoring_thread = threading.Thread(target=self._monitoring_loop)
            self.monitoring_thread.daemon = True
            self.monitoring_thread.start()
            
            if self.measurement_active:
                print("🚀 Started real-time sensor monitoring")
                print("📊 Measurements are ACTIVE - sensors are connected")
            else:
                print("⚠️  Monitoring started but NO MEASUREMENTS - sensors not connected")
            print()
    
    def stop_monitoring(self):
        """Stop sensor monitoring"""
        self.running = False
        if hasattr(self, 'monitoring_thread'):
            self.monitoring_thread.join()
        print("🛑 Stopped sensor monitoring")
    
    def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Only update chainage and speed if we have connected sensors
                if self.measurement_active:
                    self.chainage += self.speed * 0.277778 * 0.1  # Convert km/h to m/s, 100ms interval
                    self.speed = 50 + random.uniform(-10, 10)  # 40-60 km/h
                
                # Read from all connected sensors
                connected_sensors = 0
                for sensor_type, config in self.sensors.items():
                    if config['connected'] and config['status'] == ConnectionStatus.CONNECTED:
                        connected_sensors += 1
                        reading = self._read_sensor(sensor_type, config)
                        if reading:
                            config['last_reading'] = reading
                            config['measurement_count'] += 1
                            
                            # Check for alerts and reactions
                            self._check_alerts(sensor_type, reading)
                
                # Process track geometry only if we have connected sensors
                if connected_sensors >= 4:  # Need at least 4 sensors for geometry
                    geometry = self._calculate_geometry()
                    if geometry:
                        self._check_geometry_compliance(geometry)
                
                # Process acceleration if IMU is connected
                if self.sensors[SensorType.IMU_ACCELEROMETER]['connected']:
                    acceleration = self._calculate_acceleration()
                    if acceleration:
                        self._check_ride_quality(acceleration)
                
                time.sleep(0.1)  # 10Hz monitoring rate
                
            except Exception as e:
                print(f"⚠️ Monitoring error: {str(e)}")
                time.sleep(1.0)
    
    def _read_sensor(self, sensor_type: SensorType, config: Dict) -> Optional[SensorReading]:
        """Read data from a specific sensor - ONLY if connected"""
        if not config['connected']:
            return None
            
        try:
            timestamp = time.time()
            quality = random.uniform(0.8, 1.0)
            alert_level = AlertLevel.NORMAL
            
            if sensor_type in [SensorType.LASER_GAUGE_LEFT, SensorType.LASER_GAUGE_RIGHT]:
                # Simulate laser distance measurement
                base_distance = config['baseline']
                noise = random.uniform(-2, 2)  # ±2mm noise
                value = base_distance + noise
                unit = "mm"
                
                # Add some realistic variations
                if self.chainage > 100 and self.chainage < 150:
                    value += 5  # Simulate track defect
                    alert_level = AlertLevel.WARNING
                
            elif sensor_type == SensorType.LASER_ALIGNMENT:
                # Simulate alignment measurement
                value = random.uniform(-5, 5)  # ±5mm alignment
                unit = "mm"
                
                # Add alignment issues
                if self.chainage > 200 and self.chainage < 250:
                    value = 8  # Simulate alignment problem
                    alert_level = AlertLevel.CRITICAL
                
            elif sensor_type == SensorType.LASER_CROSS_LEVEL:
                # Simulate cross-level measurement
                value = random.uniform(-3, 3)  # ±3mm cross-level
                unit = "mm"
                
            elif sensor_type == SensorType.IMU_ACCELEROMETER:
                # Simulate acceleration measurement
                value = random.uniform(-0.5, 0.5)  # ±0.5 m/s²
                unit = "m/s²"
                
                # Add ride quality issues
                if self.chainage > 300 and self.chainage < 350:
                    value = 0.8  # High acceleration
                    alert_level = AlertLevel.WARNING
                
            elif sensor_type == SensorType.ENCODER:
                # Simulate encoder pulses
                pulses = int(self.chainage * 1000 / (math.pi * config['wheel_diameter']))
                value = pulses
                unit = "pulses"
                
            elif sensor_type == SensorType.GPS:
                # Simulate GPS coordinates
                value = config['latitude'] + random.uniform(-0.0001, 0.0001)
                unit = "deg"
                
            else:
                return None
            
            return SensorReading(
                timestamp=timestamp,
                value=value,
                unit=unit,
                quality=quality,
                status="OK",
                alert_level=alert_level
            )
            
        except Exception as e:
            print(f"⚠️ Error reading {sensor_type.value}: {str(e)}")
            return None
    
    def _calculate_geometry(self) -> Optional[TrackGeometry]:
        """Calculate track geometry from sensor readings - ONLY if sensors are connected"""
        try:
            left_laser = self.sensors[SensorType.LASER_GAUGE_LEFT]
            right_laser = self.sensors[SensorType.LASER_GAUGE_RIGHT]
            alignment_laser = self.sensors[SensorType.LASER_ALIGNMENT]
            cross_level_laser = self.sensors[SensorType.LASER_CROSS_LEVEL]
            
            # Check if all required sensors are connected
            if not all([left_laser['connected'], right_laser['connected'], 
                       alignment_laser['connected'], cross_level_laser['connected']]):
                return None
            
            if all([left_laser['last_reading'], right_laser['last_reading'], 
                   alignment_laser['last_reading'], cross_level_laser['last_reading']]):
                gauge = left_laser['last_reading'].value + right_laser['last_reading'].value
                alignment = alignment_laser['last_reading'].value
                cross_level = cross_level_laser['last_reading'].value
                
                # Calculate twist (simplified)
                twist = random.uniform(-2, 2)
                
                # Calculate unevenness
                unevenness = random.uniform(-1, 1)
                
                return TrackGeometry(
                    gauge=gauge,
                    alignment=alignment,
                    cross_level=cross_level,
                    twist=twist,
                    unevenness=unevenness
                )
            
            return None
            
        except Exception as e:
            print(f"⚠️ Error calculating geometry: {str(e)}")
            return None
    
    def _calculate_acceleration(self) -> Optional[Acceleration]:
        """Calculate acceleration from IMU - ONLY if connected"""
        try:
            imu_config = self.sensors[SensorType.IMU_ACCELEROMETER]
            
            if not imu_config['connected']:
                return None
                
            imu_reading = imu_config['last_reading']
            
            if imu_reading:
                vertical = imu_reading.value
                lateral = random.uniform(-0.3, 0.3)
                longitudinal = random.uniform(-0.2, 0.2)
                
                return Acceleration(
                    vertical=vertical,
                    lateral=lateral,
                    longitudinal=longitudinal
                )
            
            return None
            
        except Exception as e:
            print(f"⚠️ Error calculating acceleration: {str(e)}")
            return None
    
    def _check_alerts(self, sensor_type: SensorType, reading: SensorReading):
        """Check for sensor-specific alerts"""
        if reading.alert_level != AlertLevel.NORMAL:
            alert_msg = f"🚨 {sensor_type.value}: {reading.value:.2f} {reading.unit} - {reading.alert_level.value}"
            if alert_msg not in self.alerts:
                self.alerts.append(alert_msg)
                self.reactions.append(f"📋 Logged alert from {sensor_type.value}")
    
    def _check_geometry_compliance(self, geometry: TrackGeometry):
        """Check track geometry compliance with RDSO standards"""
        alerts = []
        reactions = []
        
        # Check gauge compliance
        gauge_deviation = abs(geometry.gauge - 1676.0)
        if gauge_deviation > 10:
            alerts.append(f"🚨 MMD ALERT: Gauge deviation {gauge_deviation:.1f}mm")
            reactions.append("🔧 Immediate track maintenance required")
        elif gauge_deviation > 5:
            alerts.append(f"⚠️ SOD WARNING: Gauge deviation {gauge_deviation:.1f}mm")
            reactions.append("📋 Schedule track inspection")
        
        # Check alignment
        if abs(geometry.alignment) > 8:
            alerts.append(f"🚨 ALIGNMENT ALERT: {geometry.alignment:.1f}mm deviation")
            reactions.append("🔧 Track alignment correction needed")
        
        # Check cross-level
        if abs(geometry.cross_level) > 4:
            alerts.append(f"⚠️ CROSS-LEVEL WARNING: {geometry.cross_level:.1f}mm")
            reactions.append("📋 Monitor cross-level trend")
        
        # Check twist
        if abs(geometry.twist) > 2:
            alerts.append(f"🚨 TWIST ALERT: {geometry.twist:.1f}mm")
            reactions.append("🔧 Immediate twist correction required")
        
        # Add alerts and reactions
        for alert in alerts:
            if alert not in self.alerts:
                self.alerts.append(alert)
        
        for reaction in reactions:
            if reaction not in self.reactions:
                self.reactions.append(reaction)
    
    def _check_ride_quality(self, acceleration: Acceleration):
        """Check ride quality based on acceleration"""
        alerts = []
        reactions = []
        
        # Check vertical acceleration
        if abs(acceleration.vertical) > 0.4:
            alerts.append(f"⚠️ RIDE QUALITY WARNING: Vertical acceleration {acceleration.vertical:.2f}m/s²")
            reactions.append("📋 Investigate track roughness")
        
        if abs(acceleration.vertical) > 0.6:
            alerts.append(f"🚨 RIDE QUALITY ALERT: High vertical acceleration {acceleration.vertical:.2f}m/s²")
            reactions.append("🔧 Immediate track maintenance required")
        
        # Check lateral acceleration
        if abs(acceleration.lateral) > 0.3:
            alerts.append(f"⚠️ LATERAL ACCELERATION WARNING: {acceleration.lateral:.2f}m/s²")
            reactions.append("📋 Check track alignment and superelevation")
        
        # Add alerts and reactions
        for alert in alerts:
            if alert not in self.alerts:
                self.alerts.append(alert)
        
        for reaction in reactions:
            if reaction not in self.reactions:
                self.reactions.append(reaction)
    
    def get_sensor_status(self) -> Dict[SensorType, ConnectionStatus]:
        """Get status of all sensors"""
        return {sensor_type: config['status'] for sensor_type, config in self.sensors.items()}
    
    def get_latest_readings(self) -> Dict[SensorType, SensorReading]:
        """Get latest readings from all sensors"""
        return {sensor_type: config['last_reading'] for sensor_type, config in self.sensors.items() 
                if config['last_reading'] is not None and config['connected']}
    
    def get_alerts(self) -> List[str]:
        """Get current alerts"""
        return self.alerts[-10:]  # Keep last 10 alerts
    
    def get_reactions(self) -> List[str]:
        """Get system reactions"""
        return self.reactions[-10:]  # Keep last 10 reactions
    
    def get_connected_sensors_count(self) -> int:
        """Get count of connected sensors"""
        return sum(1 for config in self.sensors.values() if config['connected'])
    
    def get_total_measurements(self) -> int:
        """Get total measurement count from all sensors"""
        return sum(config['measurement_count'] for config in self.sensors.values())
    
    def print_status(self):
        """Print current system status"""
        print("\n" + "=" * 80)
        print("🚂 ITMS SENSOR MONITORING STATUS")
        print("=" * 80)
        
        # Print measurement system status
        if self.measurement_active:
            print(f"📊 MEASUREMENT SYSTEM: 🟢 ACTIVE ({self.get_connected_sensors_count()} sensors connected)")
            print(f"📈 Total Measurements: {self.get_total_measurements()}")
        else:
            print("📊 MEASUREMENT SYSTEM: 🔴 INACTIVE (no sensors connected)")
        
        # Print sensor status
        print("\n📡 SENSOR CONNECTIONS:")
        for sensor_type, config in self.sensors.items():
            status_icon = "✅" if config['connected'] else "❌"
            measurement_info = f" ({config['measurement_count']} readings)" if config['connected'] else " (no measurements)"
            print(f"   {status_icon} {sensor_type.value}: {config['status'].value}{measurement_info}")
        
        # Print latest readings only for connected sensors
        connected_readings = self.get_latest_readings()
        if connected_readings:
            print("\n📊 LATEST SENSOR READINGS (Connected Sensors Only):")
            for sensor_type, reading in connected_readings.items():
                if reading:
                    print(f"   {sensor_type.value}: {reading.value:.3f} {reading.unit} ({reading.alert_level.value})")
        else:
            print("\n📊 LATEST SENSOR READINGS: No readings available (sensors not connected)")
        
        # Print system information
        if self.measurement_active:
            print(f"\n📍 SYSTEM INFO:")
            print(f"   Chainage: {self.chainage:.1f} m")
            print(f"   Speed: {self.speed:.1f} km/h")
            print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        else:
            print(f"\n📍 SYSTEM INFO:")
            print(f"   Chainage: 0.0 m (no movement - sensors not connected)")
            print(f"   Speed: 0.0 km/h (no movement - sensors not connected)")
            print(f"   Time: {datetime.now().strftime('%H:%M:%S')}")
        
        # Print alerts
        alerts = self.get_alerts()
        if alerts:
            print(f"\n🚨 ACTIVE ALERTS ({len(alerts)}):")
            for alert in alerts:
                print(f"   {alert}")
        
        # Print reactions
        reactions = self.get_reactions()
        if reactions:
            print(f"\n🔧 SYSTEM REACTIONS ({len(reactions)}):")
            for reaction in reactions:
                print(f"   {reaction}")
        
        print("=" * 80)

def main():
    """Main demonstration function"""
    print("🚂 ITMS Sensor Connection and Measurement Demo")
    print("=" * 60)
    print("This demo shows how the ITMS system ONLY starts measurements")
    print("when sensors are actually connected to their ports.")
    print("=" * 60)
    
    # Create sensor simulator
    simulator = SensorSimulator()
    
    try:
        # Connect to sensors
        if simulator.connect_sensors():
            print("✅ Sensors connected successfully!")
            
            # Start monitoring
            simulator.start_monitoring()
            
            # Monitor for 30 seconds
            print("\n🔄 Starting real-time monitoring...")
            print("Press Ctrl+C to stop")
            print()
            
            for i in range(30):
                time.sleep(1)
                
                # Print status every 5 seconds
                if (i + 1) % 5 == 0:
                    simulator.print_status()
            
            # Stop monitoring
            simulator.stop_monitoring()
            
        else:
            print("❌ No sensors connected")
            print("⚠️  Measurements cannot start without connected sensors")
            print("🔌 Please check hardware connections and try again")
    
    except KeyboardInterrupt:
        print("\n\n🛑 Demo stopped by user")
        simulator.stop_monitoring()
    
    except Exception as e:
        print(f"\n❌ Demo error: {str(e)}")
        simulator.stop_monitoring()
    
    finally:
        print("\n🔌 Disconnecting all sensors...")
        print("✅ Demo completed")

if __name__ == "__main__":
    main()
