"""
Rail Profile and Wear Measurement Subsystem for ITMS.

This module implements the rail profile measurement and wear analysis subsystem
for monitoring rail condition and detecting wear patterns.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import cv2
from scipy import signal
from scipy.ndimage import gaussian_filter1d

from core.config import Settings
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine, ProcessedData
from core.storage import StorageManager


@dataclass
class RailProfile:
    """Rail profile measurement data structure."""
    timestamp: float
    chainage: float
    rail_side: str  # 'left' or 'right'
    profile_points: List[Dict[str, float]]  # x, y coordinates
    wear_measurements: Dict[str, float]
    surface_condition: Dict[str, float]
    quality_score: float


@dataclass
class WearAnalysis:
    """Rail wear analysis results."""
    profile: RailProfile
    wear_rate: float
    wear_pattern: str
    maintenance_recommendations: List[str]
    replacement_priority: str


class RailProfileAnalyzer:
    """Analyze rail profile and wear data."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.RailProfileAnalyzer")
        self.profile_buffer = []
        self.wear_thresholds = {
            'light_wear': 2.0,  # mm
            'moderate_wear': 5.0,  # mm
            'severe_wear': 10.0,  # mm
            'critical_wear': 15.0  # mm
        }
        
    def analyze_profile(self, profile: RailProfile) -> WearAnalysis:
        """Analyze rail profile for wear patterns."""
        try:
            # Calculate wear rate
            wear_rate = self._calculate_wear_rate(profile)
            
            # Determine wear pattern
            wear_pattern = self._determine_wear_pattern(profile)
            
            # Generate recommendations
            recommendations = self._generate_wear_recommendations(profile, wear_rate)
            
            # Determine replacement priority
            replacement_priority = self._determine_replacement_priority(profile, wear_rate)
            
            return WearAnalysis(
                profile=profile,
                wear_rate=wear_rate,
                wear_pattern=wear_pattern,
                maintenance_recommendations=recommendations,
                replacement_priority=replacement_priority
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing rail profile: {e}")
            return WearAnalysis(
                profile=profile,
                wear_rate=0.0,
                wear_pattern="unknown",
                maintenance_recommendations=["Analysis failed"],
                replacement_priority="UNKNOWN"
            )
            
    def _calculate_wear_rate(self, profile: RailProfile) -> float:
        """Calculate wear rate based on profile measurements."""
        try:
            # Extract wear measurements
            head_wear = profile.wear_measurements.get('head_wear', 0.0)
            side_wear = profile.wear_measurements.get('side_wear', 0.0)
            gauge_face_wear = profile.wear_measurements.get('gauge_face_wear', 0.0)
            
            # Calculate total wear
            total_wear = head_wear + side_wear + gauge_face_wear
            
            # Add to buffer for trend analysis
            self.profile_buffer.append({
                'timestamp': profile.timestamp,
                'total_wear': total_wear,
                'head_wear': head_wear,
                'side_wear': side_wear,
                'gauge_face_wear': gauge_face_wear
            })
            
            # Keep only recent measurements
            if len(self.profile_buffer) > 100:
                self.profile_buffer.pop(0)
                
            # Calculate wear rate if we have enough data
            if len(self.profile_buffer) >= 2:
                time_diff = self.profile_buffer[-1]['timestamp'] - self.profile_buffer[0]['timestamp']
                wear_diff = self.profile_buffer[-1]['total_wear'] - self.profile_buffer[0]['total_wear']
                
                if time_diff > 0:
                    wear_rate = wear_diff / time_diff  # mm per second
                    return wear_rate
                    
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error calculating wear rate: {e}")
            return 0.0
            
    def _determine_wear_pattern(self, profile: RailProfile) -> str:
        """Determine the type of wear pattern."""
        try:
            head_wear = profile.wear_measurements.get('head_wear', 0.0)
            side_wear = profile.wear_measurements.get('side_wear', 0.0)
            gauge_face_wear = profile.wear_measurements.get('gauge_face_wear', 0.0)
            
            # Determine dominant wear type
            max_wear = max(head_wear, side_wear, gauge_face_wear)
            
            if max_wear == head_wear:
                return "head_wear"
            elif max_wear == side_wear:
                return "side_wear"
            elif max_wear == gauge_face_wear:
                return "gauge_face_wear"
            else:
                return "uniform_wear"
                
        except Exception as e:
            self.logger.error(f"Error determining wear pattern: {e}")
            return "unknown"
            
    def _generate_wear_recommendations(self, profile: RailProfile, wear_rate: float) -> List[str]:
        """Generate maintenance recommendations based on wear."""
        recommendations = []
        
        try:
            total_wear = sum(profile.wear_measurements.values())
            
            # Check wear thresholds
            if total_wear >= self.wear_thresholds['critical_wear']:
                recommendations.append("CRITICAL: Immediate rail replacement required")
            elif total_wear >= self.wear_thresholds['severe_wear']:
                recommendations.append("SEVERE: Plan rail replacement within 30 days")
            elif total_wear >= self.wear_thresholds['moderate_wear']:
                recommendations.append("MODERATE: Monitor wear closely, plan replacement")
            elif total_wear >= self.wear_thresholds['light_wear']:
                recommendations.append("LIGHT: Continue monitoring, normal maintenance")
            else:
                recommendations.append("MINIMAL: Normal wear, continue routine inspection")
                
            # Check wear rate
            if wear_rate > 0.001:  # High wear rate
                recommendations.append("High wear rate detected - investigate cause")
                
            # Check surface condition
            surface_roughness = profile.surface_condition.get('roughness', 0.0)
            if surface_roughness > 50.0:  # High roughness
                recommendations.append("High surface roughness - consider grinding")
                
            # Quality check
            if profile.quality_score < 0.7:
                recommendations.append("Low measurement quality - check sensor calibration")
                
        except Exception as e:
            self.logger.error(f"Error generating wear recommendations: {e}")
            recommendations.append("Unable to generate recommendations")
            
        return recommendations
        
    def _determine_replacement_priority(self, profile: RailProfile, wear_rate: float) -> str:
        """Determine rail replacement priority."""
        try:
            total_wear = sum(profile.wear_measurements.values())
            
            if total_wear >= self.wear_thresholds['critical_wear']:
                return "CRITICAL"
            elif total_wear >= self.wear_thresholds['severe_wear']:
                return "HIGH"
            elif total_wear >= self.wear_thresholds['moderate_wear']:
                return "MEDIUM"
            elif total_wear >= self.wear_thresholds['light_wear']:
                return "LOW"
            else:
                return "NONE"
                
        except Exception as e:
            self.logger.error(f"Error determining replacement priority: {e}")
            return "UNKNOWN"


class RailProfileProcessor:
    """Process rail profile data from sensors."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.RailProfileProcessor")
        
    def process_profile_data(self, sensor_data) -> Optional[RailProfile]:
        """Process raw profile data into structured format."""
        try:
            # Extract profile points from sensor data
            profile_points = self._extract_profile_points(sensor_data)
            
            # Calculate wear measurements
            wear_measurements = self._calculate_wear_measurements(profile_points)
            
            # Analyze surface condition
            surface_condition = self._analyze_surface_condition(profile_points)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(sensor_data)
            
            return RailProfile(
                timestamp=sensor_data.timestamp,
                chainage=sensor_data.chainage,
                rail_side=sensor_data.values.get('rail_side', 'unknown'),
                profile_points=profile_points,
                wear_measurements=wear_measurements,
                surface_condition=surface_condition,
                quality_score=quality_score
            )
            
        except Exception as e:
            self.logger.error(f"Error processing profile data: {e}")
            return None
            
    def _extract_profile_points(self, sensor_data) -> List[Dict[str, float]]:
        """Extract profile points from sensor data."""
        try:
            # This would typically process laser scanner data
            # For now, we'll create simulated profile points
            profile_points = []
            
            # Simulate profile points (in practice, this would come from laser scanner)
            for i in range(100):
                x = i * 0.1  # 0.1mm intervals
                y = 50 + 10 * np.sin(i * 0.1) + np.random.normal(0, 0.5)  # Simulated profile
                profile_points.append({'x': x, 'y': y})
                
            return profile_points
            
        except Exception as e:
            self.logger.error(f"Error extracting profile points: {e}")
            return []
            
    def _calculate_wear_measurements(self, profile_points: List[Dict[str, float]]) -> Dict[str, float]:
        """Calculate wear measurements from profile points."""
        try:
            # Convert to numpy arrays
            x_coords = np.array([p['x'] for p in profile_points])
            y_coords = np.array([p['y'] for p in profile_points])
            
            # Calculate wear measurements (simplified)
            # In practice, this would compare against a reference profile
            
            # Head wear (vertical wear at top of rail)
            head_wear = np.max(y_coords) - 60.0  # Assuming 60mm is new rail height
            
            # Side wear (lateral wear)
            side_wear = np.std(y_coords) * 0.5  # Simplified side wear calculation
            
            # Gauge face wear (wear on gauge side)
            gauge_face_wear = np.mean(y_coords[50:70]) - 55.0  # Simplified
            
            return {
                'head_wear': max(0.0, head_wear),
                'side_wear': max(0.0, side_wear),
                'gauge_face_wear': max(0.0, gauge_face_wear),
                'total_wear': max(0.0, head_wear + side_wear + gauge_face_wear)
            }
            
        except Exception as e:
            self.logger.error(f"Error calculating wear measurements: {e}")
            return {
                'head_wear': 0.0,
                'side_wear': 0.0,
                'gauge_face_wear': 0.0,
                'total_wear': 0.0
            }
            
    def _analyze_surface_condition(self, profile_points: List[Dict[str, float]]) -> Dict[str, float]:
        """Analyze surface condition from profile data."""
        try:
            y_coords = np.array([p['y'] for p in profile_points])
            
            # Calculate surface roughness
            roughness = np.std(y_coords)
            
            # Calculate surface waviness
            # Apply low-pass filter to get waviness
            waviness = np.std(gaussian_filter1d(y_coords, sigma=2.0))
            
            # Calculate surface defects
            defects = np.sum(np.abs(np.diff(y_coords)) > 1.0)  # Count sharp changes
            
            return {
                'roughness': roughness,
                'waviness': waviness,
                'defects': defects,
                'surface_quality': max(0.0, 1.0 - roughness / 10.0)  # Normalized quality
            }
            
        except Exception as e:
            self.logger.error(f"Error analyzing surface condition: {e}")
            return {
                'roughness': 0.0,
                'waviness': 0.0,
                'defects': 0.0,
                'surface_quality': 0.5
            }
            
    def _calculate_quality_score(self, sensor_data) -> float:
        """Calculate quality score for profile measurement."""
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


class RailProfileSubsystem:
    """Rail Profile and Wear Measurement Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = RailProfileAnalyzer(settings)
        self.processor = RailProfileProcessor(settings)
        self.is_running = False
        self.profile_count = 0
        self.last_profile = None
        
    async def start(self):
        """Start the rail profile subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Rail profile subsystem started")
        
    async def stop(self):
        """Stop the rail profile subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Rail profile subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for profile data
            profile_data = [data for data in sensor_data_list 
                          if data.data_type == "rail_profile"]
            
            if profile_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(profile_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed profile data."""
        try:
            if processed_data.data_type == "rail_profile":
                # Convert to rail profile
                profile = self.processor.process_profile_data(processed_data)
                
                if profile:
                    # Analyze the profile
                    analysis = self.analyzer.analyze_profile(profile)
                    
                    # Store the data
                    await self._store_profile_data(profile, analysis)
                    
                    # Update subsystem state
                    self.last_profile = profile
                    self.profile_count += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    async def _store_profile_data(self, profile: RailProfile, analysis: WearAnalysis):
        """Store profile data and analysis results."""
        try:
            # Store profile data
            profile_data = {
                "timestamp": profile.timestamp,
                "chainage": profile.chainage,
                "rail_side": profile.rail_side,
                "profile_points": profile.profile_points,
                "wear_measurements": profile.wear_measurements,
                "surface_condition": profile.surface_condition,
                "quality_score": profile.quality_score
            }
            
            await self.storage_manager.store_rail_profile(profile_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": profile.timestamp,
                "chainage": profile.chainage,
                "rail_side": profile.rail_side,
                "wear_rate": analysis.wear_rate,
                "wear_pattern": analysis.wear_pattern,
                "recommendations": analysis.maintenance_recommendations,
                "replacement_priority": analysis.replacement_priority
            }
            
            await self.storage_manager.store_wear_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing profile data: {e}")
            
    async def get_wear_summary(self, start_chainage: float = None, 
                             end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of wear measurements."""
        try:
            # Get profiles from storage
            profiles = await self.storage_manager.get_rail_profiles(
                start_chainage, end_chainage
            )
            
            if not profiles:
                return {"message": "No profile data available"}
                
            # Calculate wear statistics
            total_wears = [p['wear_measurements']['total_wear'] for p in profiles]
            head_wears = [p['wear_measurements']['head_wear'] for p in profiles]
            side_wears = [p['wear_measurements']['side_wear'] for p in profiles]
            
            summary = {
                "total_profiles": len(profiles),
                "chainage_range": {
                    "start": min(p['chainage'] for p in profiles),
                    "end": max(p['chainage'] for p in profiles)
                },
                "wear_statistics": {
                    "total_wear": {
                        "mean": np.mean(total_wears),
                        "std": np.std(total_wears),
                        "max": np.max(total_wears)
                    },
                    "head_wear": {
                        "mean": np.mean(head_wears),
                        "std": np.std(head_wears),
                        "max": np.max(head_wears)
                    },
                    "side_wear": {
                        "mean": np.mean(side_wears),
                        "std": np.std(side_wears),
                        "max": np.max(side_wears)
                    }
                },
                "replacement_priorities": self._calculate_priority_summary(profiles)
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting wear summary: {e}")
            return {"error": str(e)}
            
    def _calculate_priority_summary(self, profiles: List[Dict]) -> Dict[str, int]:
        """Calculate replacement priority summary."""
        summary = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0,
            "none": 0
        }
        
        for profile in profiles:
            total_wear = profile['wear_measurements']['total_wear']
            
            if total_wear >= self.analyzer.wear_thresholds['critical_wear']:
                summary['critical'] += 1
            elif total_wear >= self.analyzer.wear_thresholds['severe_wear']:
                summary['high'] += 1
            elif total_wear >= self.analyzer.wear_thresholds['moderate_wear']:
                summary['medium'] += 1
            elif total_wear >= self.analyzer.wear_thresholds['light_wear']:
                summary['low'] += 1
            else:
                summary['none'] += 1
                
        return summary
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "profile_count": self.profile_count,
            "last_profile": {
                "timestamp": self.last_profile.timestamp if self.last_profile else None,
                "chainage": self.last_profile.chainage if self.last_profile else None,
                "rail_side": self.last_profile.rail_side if self.last_profile else None
            },
            "wear_thresholds": self.analyzer.wear_thresholds
        }











