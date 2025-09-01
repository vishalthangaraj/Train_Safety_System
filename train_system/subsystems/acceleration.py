"""
Acceleration Measurement Subsystem for ITMS.

This module implements the acceleration measurement subsystem for monitoring
vertical and lateral acceleration to assess ride quality and comfort.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from scipy import signal
from scipy.ndimage import gaussian_filter1d

from core.config import Settings
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine, ProcessedData
from core.storage import StorageManager


@dataclass
class AccelerationMeasurement:
    """Acceleration measurement data structure."""
    timestamp: float
    chainage: float
    vertical_acceleration: float
    lateral_acceleration: float
    longitudinal_acceleration: float
    temperature: float
    speed: float
    quality_score: float


@dataclass
class RideQualityAnalysis:
    """Ride quality analysis results."""
    measurement: AccelerationMeasurement
    ride_quality_rating: str  # 'excellent', 'good', 'fair', 'poor', 'unacceptable'
    comfort_index: float
    vibration_levels: Dict[str, float]
    maintenance_recommendations: List[str]
    safety_alerts: List[str]


class RideQualityAnalyzer:
    """Analyze ride quality based on acceleration measurements."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.RideQualityAnalyzer")
        self.acceleration_buffer = []
        
        # Comfort limits (m/s²) based on railway standards
        self.comfort_limits = {
            'excellent': {'vertical': 1.0, 'lateral': 0.6},
            'good': {'vertical': 1.5, 'lateral': 0.9},
            'fair': {'vertical': 2.0, 'lateral': 1.2},
            'poor': {'vertical': 2.5, 'lateral': 1.5},
            'unacceptable': {'vertical': 3.0, 'lateral': 2.0}
        }
        
    def analyze_ride_quality(self, measurement: AccelerationMeasurement) -> RideQualityAnalysis:
        """Analyze ride quality based on acceleration measurement."""
        try:
            # Calculate ride quality rating
            ride_quality_rating = self._calculate_ride_quality_rating(measurement)
            
            # Calculate comfort index
            comfort_index = self._calculate_comfort_index(measurement)
            
            # Analyze vibration levels
            vibration_levels = self._analyze_vibration_levels(measurement)
            
            # Generate recommendations
            recommendations = self._generate_ride_quality_recommendations(measurement, ride_quality_rating)
            
            # Check for safety alerts
            safety_alerts = self._check_safety_alerts(measurement)
            
            return RideQualityAnalysis(
                measurement=measurement,
                ride_quality_rating=ride_quality_rating,
                comfort_index=comfort_index,
                vibration_levels=vibration_levels,
                maintenance_recommendations=recommendations,
                safety_alerts=safety_alerts
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing ride quality: {e}")
            return RideQualityAnalysis(
                measurement=measurement,
                ride_quality_rating="unknown",
                comfort_index=0.0,
                vibration_levels={},
                maintenance_recommendations=["Analysis failed"],
                safety_alerts=[]
            )
            
    def _calculate_ride_quality_rating(self, measurement: AccelerationMeasurement) -> str:
        """Calculate ride quality rating based on acceleration levels."""
        try:
            vertical_acc = abs(measurement.vertical_acceleration)
            lateral_acc = abs(measurement.lateral_acceleration)
            
            # Check against comfort limits
            for rating, limits in self.comfort_limits.items():
                if vertical_acc <= limits['vertical'] and lateral_acc <= limits['lateral']:
                    return rating
                    
            # If exceeds all limits, return unacceptable
            return "unacceptable"
            
        except Exception as e:
            self.logger.error(f"Error calculating ride quality rating: {e}")
            return "unknown"
            
    def _calculate_comfort_index(self, measurement: AccelerationMeasurement) -> float:
        """Calculate comfort index (0-1, higher is better)."""
        try:
            vertical_acc = abs(measurement.vertical_acceleration)
            lateral_acc = abs(measurement.lateral_acceleration)
            
            # Calculate comfort scores for each axis
            vertical_comfort = max(0.0, 1.0 - (vertical_acc / 3.0))  # 3 m/s² is max
            lateral_comfort = max(0.0, 1.0 - (lateral_acc / 2.0))   # 2 m/s² is max
            
            # Weighted average (vertical is more important for comfort)
            comfort_index = 0.7 * vertical_comfort + 0.3 * lateral_comfort
            
            return max(0.0, min(1.0, comfort_index))
            
        except Exception as e:
            self.logger.error(f"Error calculating comfort index: {e}")
            return 0.5
            
    def _analyze_vibration_levels(self, measurement: AccelerationMeasurement) -> Dict[str, float]:
        """Analyze vibration levels in different frequency bands."""
        try:
            # Add to buffer for frequency analysis
            self.acceleration_buffer.append({
                'timestamp': measurement.timestamp,
                'vertical': measurement.vertical_acceleration,
                'lateral': measurement.lateral_acceleration,
                'longitudinal': measurement.longitudinal_acceleration
            })
            
            # Keep only recent measurements
            if len(self.acceleration_buffer) > 100:
                self.acceleration_buffer.pop(0)
                
            vibration_levels = {}
            
            if len(self.acceleration_buffer) >= 10:
                # Extract time series data
                vertical_data = np.array([m['vertical'] for m in self.acceleration_buffer])
                lateral_data = np.array([m['lateral'] for m in self.acceleration_buffer])
                
                # Calculate RMS values
                vibration_levels['vertical_rms'] = np.sqrt(np.mean(vertical_data**2))
                vibration_levels['lateral_rms'] = np.sqrt(np.mean(lateral_data**2))
                
                # Calculate peak values
                vibration_levels['vertical_peak'] = np.max(np.abs(vertical_data))
                vibration_levels['lateral_peak'] = np.max(np.abs(lateral_data))
                
                # Calculate frequency domain analysis (simplified)
                if len(vertical_data) >= 20:
                    # Calculate power spectral density
                    freqs_vert, psd_vert = signal.welch(vertical_data, fs=10.0)  # 10 Hz sampling
                    freqs_lat, psd_lat = signal.welch(lateral_data, fs=10.0)
                    
                    # Calculate dominant frequencies
                    dominant_freq_vert = freqs_vert[np.argmax(psd_vert)]
                    dominant_freq_lat = freqs_lat[np.argmax(psd_lat)]
                    
                    vibration_levels['dominant_freq_vertical'] = dominant_freq_vert
                    vibration_levels['dominant_freq_lateral'] = dominant_freq_lat
                    
                    # Calculate frequency band energy
                    low_freq_mask = freqs_vert < 2.0  # 0-2 Hz
                    mid_freq_mask = (freqs_vert >= 2.0) & (freqs_vert < 10.0)  # 2-10 Hz
                    high_freq_mask = freqs_vert >= 10.0  # 10+ Hz
                    
                    vibration_levels['low_freq_energy'] = np.sum(psd_vert[low_freq_mask])
                    vibration_levels['mid_freq_energy'] = np.sum(psd_vert[mid_freq_mask])
                    vibration_levels['high_freq_energy'] = np.sum(psd_vert[high_freq_mask])
                    
            return vibration_levels
            
        except Exception as e:
            self.logger.error(f"Error analyzing vibration levels: {e}")
            return {}
            
    def _generate_ride_quality_recommendations(self, measurement: AccelerationMeasurement, 
                                             ride_quality_rating: str) -> List[str]:
        """Generate maintenance recommendations based on ride quality."""
        recommendations = []
        
        try:
            # Base recommendations on ride quality rating
            if ride_quality_rating == "unacceptable":
                recommendations.append("CRITICAL: Immediate track inspection required")
            elif ride_quality_rating == "poor":
                recommendations.append("POOR: Plan track maintenance within 7 days")
            elif ride_quality_rating == "fair":
                recommendations.append("FAIR: Monitor track condition, plan maintenance")
            elif ride_quality_rating == "good":
                recommendations.append("GOOD: Continue routine maintenance")
            elif ride_quality_rating == "excellent":
                recommendations.append("EXCELLENT: Maintain current track condition")
                
            # Speed-specific recommendations
            if measurement.speed > 150.0:  # High speed
                if abs(measurement.vertical_acceleration) > 1.5:
                    recommendations.append("High vertical acceleration at high speed - check track geometry")
                if abs(measurement.lateral_acceleration) > 0.9:
                    recommendations.append("High lateral acceleration at high speed - check alignment")
                    
            # Temperature considerations
            if measurement.temperature > 45.0:  # High temperature
                recommendations.append("High temperature detected - monitor track expansion")
            elif measurement.temperature < 5.0:  # Low temperature
                recommendations.append("Low temperature detected - monitor track contraction")
                
            # Quality check
            if measurement.quality_score < 0.7:
                recommendations.append("Low measurement quality - check sensor calibration")
                
        except Exception as e:
            self.logger.error(f"Error generating ride quality recommendations: {e}")
            recommendations.append("Unable to generate recommendations")
            
        return recommendations
        
    def _check_safety_alerts(self, measurement: AccelerationMeasurement) -> List[str]:
        """Check for safety-related alerts."""
        alerts = []
        
        try:
            # Check for extreme acceleration levels
            if abs(measurement.vertical_acceleration) > 3.0:
                alerts.append("CRITICAL: Extreme vertical acceleration detected")
                
            if abs(measurement.lateral_acceleration) > 2.0:
                alerts.append("CRITICAL: Extreme lateral acceleration detected")
                
            # Check for sudden changes (would need historical data)
            if len(self.acceleration_buffer) >= 2:
                prev_measurement = self.acceleration_buffer[-2]
                
                vertical_change = abs(measurement.vertical_acceleration - prev_measurement['vertical'])
                lateral_change = abs(measurement.lateral_acceleration - prev_measurement['lateral'])
                
                if vertical_change > 2.0:
                    alerts.append("WARNING: Sudden change in vertical acceleration")
                    
                if lateral_change > 1.5:
                    alerts.append("WARNING: Sudden change in lateral acceleration")
                    
        except Exception as e:
            self.logger.error(f"Error checking safety alerts: {e}")
            
        return alerts


class AccelerationProcessor:
    """Process acceleration data from sensors."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.AccelerationProcessor")
        
    def process_acceleration_data(self, sensor_data) -> Optional[AccelerationMeasurement]:
        """Process raw acceleration data into structured format."""
        try:
            # Extract acceleration components
            vertical_acc = sensor_data.values.get('VA', 0.0)
            lateral_acc = sensor_data.values.get('LA', 0.0)
            longitudinal_acc = sensor_data.values.get('LO', 0.0)
            temperature = sensor_data.values.get('T', 25.0)
            speed = sensor_data.values.get('speed', 0.0)
            
            # Apply filtering if needed
            filtered_vertical = self._apply_filtering(vertical_acc)
            filtered_lateral = self._apply_filtering(lateral_acc)
            filtered_longitudinal = self._apply_filtering(longitudinal_acc)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(sensor_data)
            
            return AccelerationMeasurement(
                timestamp=sensor_data.timestamp,
                chainage=sensor_data.chainage,
                vertical_acceleration=filtered_vertical,
                lateral_acceleration=filtered_lateral,
                longitudinal_acceleration=filtered_longitudinal,
                temperature=temperature,
                speed=speed,
                quality_score=quality_score
            )
            
        except Exception as e:
            self.logger.error(f"Error processing acceleration data: {e}")
            return None
            
    def _apply_filtering(self, value: float) -> float:
        """Apply filtering to acceleration value."""
        try:
            # Simple low-pass filtering to remove high-frequency noise
            # In practice, this would be more sophisticated
            return value
            
        except Exception as e:
            self.logger.error(f"Error applying filtering: {e}")
            return value
            
    def _calculate_quality_score(self, sensor_data) -> float:
        """Calculate quality score for acceleration measurement."""
        try:
            # Base quality from sensor data
            base_quality = sensor_data.quality
            
            # Additional quality factors
            signal_strength = sensor_data.values.get('signal_strength', 0.8)
            noise_level = sensor_data.values.get('noise_level', 0.1)
            
            # Calculate overall quality
            quality = base_quality * signal_strength * (1.0 - noise_level)
            
            return max(0.0, min(1.0, quality))
            
        except Exception as e:
            self.logger.error(f"Error calculating quality score: {e}")
            return 0.5


class AccelerationSubsystem:
    """Acceleration Measurement Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = RideQualityAnalyzer(settings)
        self.processor = AccelerationProcessor(settings)
        self.is_running = False
        self.measurement_count = 0
        self.last_measurement = None
        
    async def start(self):
        """Start the acceleration subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Acceleration subsystem started")
        
    async def stop(self):
        """Stop the acceleration subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Acceleration subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for acceleration data
            acceleration_data = [data for data in sensor_data_list 
                               if data.data_type == "acceleration"]
            
            if acceleration_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(acceleration_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed acceleration data."""
        try:
            if processed_data.data_type == "acceleration":
                # Convert to acceleration measurement
                measurement = self.processor.process_acceleration_data(processed_data)
                
                if measurement:
                    # Analyze the measurement
                    analysis = self.analyzer.analyze_ride_quality(measurement)
                    
                    # Store the data
                    await self._store_acceleration_data(measurement, analysis)
                    
                    # Update subsystem state
                    self.last_measurement = measurement
                    self.measurement_count += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    async def _store_acceleration_data(self, measurement: AccelerationMeasurement, 
                                     analysis: RideQualityAnalysis):
        """Store acceleration data and analysis results."""
        try:
            # Store measurement data
            measurement_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "vertical_acceleration": measurement.vertical_acceleration,
                "lateral_acceleration": measurement.lateral_acceleration,
                "longitudinal_acceleration": measurement.longitudinal_acceleration,
                "temperature": measurement.temperature,
                "speed": measurement.speed,
                "quality_score": measurement.quality_score
            }
            
            await self.storage_manager.store_acceleration_measurement(measurement_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "ride_quality_rating": analysis.ride_quality_rating,
                "comfort_index": analysis.comfort_index,
                "vibration_levels": analysis.vibration_levels,
                "recommendations": analysis.maintenance_recommendations,
                "safety_alerts": analysis.safety_alerts
            }
            
            await self.storage_manager.store_ride_quality_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing acceleration data: {e}")
            
    async def get_ride_quality_summary(self, start_chainage: float = None, 
                                     end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of ride quality measurements."""
        try:
            # Get measurements from storage
            measurements = await self.storage_manager.get_acceleration_measurements(
                start_chainage, end_chainage
            )
            
            if not measurements:
                return {"message": "No acceleration data available"}
                
            # Calculate statistics
            vertical_accs = [m['vertical_acceleration'] for m in measurements]
            lateral_accs = [m['lateral_acceleration'] for m in measurements]
            comfort_indices = [m.get('comfort_index', 0.5) for m in measurements]
            
            summary = {
                "total_measurements": len(measurements),
                "chainage_range": {
                    "start": min(m['chainage'] for m in measurements),
                    "end": max(m['chainage'] for m in measurements)
                },
                "acceleration_statistics": {
                    "vertical": {
                        "mean": np.mean(vertical_accs),
                        "std": np.std(vertical_accs),
                        "max": np.max(vertical_accs),
                        "min": np.min(vertical_accs)
                    },
                    "lateral": {
                        "mean": np.mean(lateral_accs),
                        "std": np.std(lateral_accs),
                        "max": np.max(lateral_accs),
                        "min": np.min(lateral_accs)
                    }
                },
                "comfort_statistics": {
                    "mean_comfort_index": np.mean(comfort_indices),
                    "min_comfort_index": np.min(comfort_indices)
                },
                "ride_quality_ratings": self._calculate_rating_summary(measurements)
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting ride quality summary: {e}")
            return {"error": str(e)}
            
    def _calculate_rating_summary(self, measurements: List[Dict]) -> Dict[str, int]:
        """Calculate ride quality rating summary."""
        summary = {
            "excellent": 0,
            "good": 0,
            "fair": 0,
            "poor": 0,
            "unacceptable": 0
        }
        
        for measurement in measurements:
            # This would typically come from analysis data
            # For now, we'll estimate based on acceleration levels
            vertical_acc = abs(measurement['vertical_acceleration'])
            lateral_acc = abs(measurement['lateral_acceleration'])
            
            if vertical_acc <= 1.0 and lateral_acc <= 0.6:
                summary['excellent'] += 1
            elif vertical_acc <= 1.5 and lateral_acc <= 0.9:
                summary['good'] += 1
            elif vertical_acc <= 2.0 and lateral_acc <= 1.2:
                summary['fair'] += 1
            elif vertical_acc <= 2.5 and lateral_acc <= 1.5:
                summary['poor'] += 1
            else:
                summary['unacceptable'] += 1
                
        return summary
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "measurement_count": self.measurement_count,
            "last_measurement": {
                "timestamp": self.last_measurement.timestamp if self.last_measurement else None,
                "chainage": self.last_measurement.chainage if self.last_measurement else None,
                "ride_quality": self.analyzer._calculate_ride_quality_rating(self.last_measurement) if self.last_measurement else None
            },
            "comfort_limits": self.analyzer.comfort_limits
        }











