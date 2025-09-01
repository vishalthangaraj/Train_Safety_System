"""
Track Geometry Subsystem for ITMS.

This module implements the track geometry measurement and analysis subsystem
that complies with EN 13848 and RDSO standards for track monitoring.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd
from scipy import signal
from scipy.ndimage import gaussian_filter1d

from core.config import Settings
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine, ProcessedData
from core.storage import StorageManager


@dataclass
class GeometryMeasurement:
    """Track geometry measurement data structure."""
    timestamp: float
    chainage: float
    gauge: float
    alignment: float
    cross_level: float
    unevenness: float
    twist: float
    left_height: float
    right_height: float
    quality_score: float
    compliance_status: Dict[str, str]


@dataclass
class GeometryAnalysis:
    """Track geometry analysis results."""
    measurement: GeometryMeasurement
    trend_analysis: Dict[str, float]
    anomaly_detection: List[Dict[str, Any]]
    recommendations: List[str]
    maintenance_priority: str


class TrackGeometryAnalyzer:
    """Analyze track geometry data for trends and anomalies."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.TrackGeometryAnalyzer")
        self.analysis_window = 1000  # Number of measurements for trend analysis
        self.measurement_buffer = []
        
    def analyze_geometry_data(self, measurements: List[GeometryMeasurement]) -> List[GeometryAnalysis]:
        """Analyze track geometry measurements."""
        analyses = []
        
        try:
            for measurement in measurements:
                # Add to buffer
                self.measurement_buffer.append(measurement)
                
                # Keep only recent measurements
                if len(self.measurement_buffer) > self.analysis_window:
                    self.measurement_buffer.pop(0)
                    
                # Perform analysis
                analysis = self._perform_analysis(measurement)
                analyses.append(analysis)
                
        except Exception as e:
            self.logger.error(f"Error analyzing geometry data: {e}")
            
        return analyses
        
    def _perform_analysis(self, measurement: GeometryMeasurement) -> GeometryAnalysis:
        """Perform comprehensive analysis on a single measurement."""
        try:
            # Trend analysis
            trend_analysis = self._analyze_trends(measurement)
            
            # Anomaly detection
            anomalies = self._detect_anomalies(measurement)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(measurement, trend_analysis, anomalies)
            
            # Determine maintenance priority
            maintenance_priority = self._determine_maintenance_priority(measurement, anomalies)
            
            return GeometryAnalysis(
                measurement=measurement,
                trend_analysis=trend_analysis,
                anomaly_detection=anomalies,
                recommendations=recommendations,
                maintenance_priority=maintenance_priority
            )
            
        except Exception as e:
            self.logger.error(f"Error performing analysis: {e}")
            return GeometryAnalysis(
                measurement=measurement,
                trend_analysis={},
                anomaly_detection=[],
                recommendations=["Analysis failed"],
                maintenance_priority="UNKNOWN"
            )
            
    def _analyze_trends(self, measurement: GeometryMeasurement) -> Dict[str, float]:
        """Analyze trends in geometry parameters."""
        trends = {}
        
        try:
            if len(self.measurement_buffer) < 10:
                return trends
                
            # Convert buffer to arrays for analysis
            chainages = [m.chainage for m in self.measurement_buffer]
            gauges = [m.gauge for m in self.measurement_buffer]
            alignments = [m.alignment for m in self.measurement_buffer]
            cross_levels = [m.cross_level for m in self.measurement_buffer]
            
            # Calculate trends (slope of linear fit)
            trends['gauge_trend'] = self._calculate_trend(chainages, gauges)
            trends['alignment_trend'] = self._calculate_trend(chainages, alignments)
            trends['cross_level_trend'] = self._calculate_trend(chainages, cross_levels)
            
            # Calculate rate of change
            trends['gauge_rate'] = self._calculate_rate_of_change(gauges)
            trends['alignment_rate'] = self._calculate_rate_of_change(alignments)
            trends['cross_level_rate'] = self._calculate_rate_of_change(cross_levels)
            
        except Exception as e:
            self.logger.error(f"Error in trend analysis: {e}")
            
        return trends
        
    def _calculate_trend(self, x: List[float], y: List[float]) -> float:
        """Calculate trend (slope) using linear regression."""
        try:
            if len(x) < 2:
                return 0.0
                
            # Simple linear regression
            n = len(x)
            sum_x = sum(x)
            sum_y = sum(y)
            sum_xy = sum(x[i] * y[i] for i in range(n))
            sum_x2 = sum(x[i] ** 2 for i in range(n))
            
            slope = (n * sum_xy - sum_x * sum_y) / (n * sum_x2 - sum_x ** 2)
            return slope
            
        except Exception:
            return 0.0
            
    def _calculate_rate_of_change(self, values: List[float]) -> float:
        """Calculate rate of change of values."""
        try:
            if len(values) < 2:
                return 0.0
                
            # Calculate average rate of change
            changes = [values[i] - values[i-1] for i in range(1, len(values))]
            return np.mean(changes)
            
        except Exception:
            return 0.0
            
    def _detect_anomalies(self, measurement: GeometryMeasurement) -> List[Dict[str, Any]]:
        """Detect anomalies in geometry measurements."""
        anomalies = []
        
        try:
            # Check for sudden changes
            if len(self.measurement_buffer) >= 2:
                prev_measurement = self.measurement_buffer[-2]
                
                # Gauge anomaly
                gauge_change = abs(measurement.gauge - prev_measurement.gauge)
                if gauge_change > 5.0:  # 5mm sudden change
                    anomalies.append({
                        "type": "sudden_gauge_change",
                        "parameter": "gauge",
                        "change": gauge_change,
                        "severity": "high" if gauge_change > 10.0 else "medium",
                        "timestamp": measurement.timestamp
                    })
                    
                # Alignment anomaly
                alignment_change = abs(measurement.alignment - prev_measurement.alignment)
                if alignment_change > 3.0:  # 3mm sudden change
                    anomalies.append({
                        "type": "sudden_alignment_change",
                        "parameter": "alignment",
                        "change": alignment_change,
                        "severity": "high" if alignment_change > 6.0 else "medium",
                        "timestamp": measurement.timestamp
                    })
                    
            # Check for statistical outliers
            if len(self.measurement_buffer) >= 10:
                gauge_values = [m.gauge for m in self.measurement_buffer]
                alignment_values = [m.alignment for m in self.measurement_buffer]
                
                # Gauge outlier
                gauge_mean = np.mean(gauge_values)
                gauge_std = np.std(gauge_values)
                if abs(measurement.gauge - gauge_mean) > 3 * gauge_std:
                    anomalies.append({
                        "type": "gauge_outlier",
                        "parameter": "gauge",
                        "value": measurement.gauge,
                        "expected_range": [gauge_mean - 3*gauge_std, gauge_mean + 3*gauge_std],
                        "severity": "medium",
                        "timestamp": measurement.timestamp
                    })
                    
                # Alignment outlier
                alignment_mean = np.mean(alignment_values)
                alignment_std = np.std(alignment_values)
                if abs(measurement.alignment - alignment_mean) > 3 * alignment_std:
                    anomalies.append({
                        "type": "alignment_outlier",
                        "parameter": "alignment",
                        "value": measurement.alignment,
                        "expected_range": [alignment_mean - 3*alignment_std, alignment_mean + 3*alignment_std],
                        "severity": "medium",
                        "timestamp": measurement.timestamp
                    })
                    
        except Exception as e:
            self.logger.error(f"Error in anomaly detection: {e}")
            
        return anomalies
        
    def _generate_recommendations(self, measurement: GeometryMeasurement, 
                                trends: Dict[str, float], 
                                anomalies: List[Dict[str, Any]]) -> List[str]:
        """Generate maintenance recommendations."""
        recommendations = []
        
        try:
            # Check compliance status
            for param, status in measurement.compliance_status.items():
                if status.get("status") == "SOD":
                    recommendations.append(f"Immediate attention required for {param}")
                elif status.get("status") == "MMD":
                    recommendations.append(f"Monitor {param} closely")
                    
            # Check trends
            if abs(trends.get('gauge_trend', 0)) > 0.001:  # 1mm per meter
                recommendations.append("Gauge is trending away from standard")
                
            if abs(trends.get('alignment_trend', 0)) > 0.001:
                recommendations.append("Alignment is trending away from standard")
                
            # Check anomalies
            if anomalies:
                recommendations.append(f"Detected {len(anomalies)} anomalies requiring investigation")
                
            # General recommendations
            if measurement.quality_score < 0.7:
                recommendations.append("Low data quality - consider sensor maintenance")
                
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {e}")
            recommendations.append("Unable to generate recommendations")
            
        return recommendations
        
    def _determine_maintenance_priority(self, measurement: GeometryMeasurement, 
                                     anomalies: List[Dict[str, Any]]) -> str:
        """Determine maintenance priority level."""
        try:
            # Check for SOD violations
            sod_violations = sum(1 for status in measurement.compliance_status.values() 
                               if status.get("status") == "SOD")
            if sod_violations > 0:
                return "CRITICAL"
                
            # Check for high severity anomalies
            high_severity_anomalies = sum(1 for anomaly in anomalies 
                                        if anomaly.get("severity") == "high")
            if high_severity_anomalies > 0:
                return "HIGH"
                
            # Check for MMD violations
            mmd_violations = sum(1 for status in measurement.compliance_status.values() 
                               if status.get("status") == "MMD")
            if mmd_violations > 0:
                return "MEDIUM"
                
            return "LOW"
            
        except Exception as e:
            self.logger.error(f"Error determining maintenance priority: {e}")
            return "UNKNOWN"


class TrackGeometrySubsystem:
    """Track Geometry Measurement Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = TrackGeometryAnalyzer(settings)
        self.is_running = False
        self.measurement_count = 0
        self.last_measurement = None
        
    async def start(self):
        """Start the track geometry subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Track geometry subsystem started")
        
    async def stop(self):
        """Stop the track geometry subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Track geometry subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for geometry data
            geometry_data = [data for data in sensor_data_list 
                           if data.data_type == "track_geometry"]
            
            if geometry_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(geometry_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed geometry data."""
        try:
            if processed_data.data_type == "track_geometry":
                # Convert to geometry measurement
                measurement = self._convert_to_measurement(processed_data)
                
                if measurement:
                    # Analyze the measurement
                    analysis = self.analyzer._perform_analysis(measurement)
                    
                    # Store the data
                    await self._store_geometry_data(measurement, analysis)
                    
                    # Update subsystem state
                    self.last_measurement = measurement
                    self.measurement_count += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    def _convert_to_measurement(self, processed_data: ProcessedData) -> Optional[GeometryMeasurement]:
        """Convert processed data to geometry measurement."""
        try:
            values = processed_data.processed_values
            
            return GeometryMeasurement(
                timestamp=processed_data.timestamp,
                chainage=processed_data.chainage,
                gauge=values.get('gauge', 1435.0),
                alignment=values.get('alignment', 0.0),
                cross_level=values.get('cross_level', 0.0),
                unevenness=values.get('unevenness', 0.0),
                twist=values.get('twist', 0.0),
                left_height=values.get('left_height', 0.0),
                right_height=values.get('right_height', 0.0),
                quality_score=processed_data.quality_metrics.get('overall_quality', 0.8),
                compliance_status=processed_data.compliance_status
            )
            
        except Exception as e:
            self.logger.error(f"Error converting to measurement: {e}")
            return None
            
    async def _store_geometry_data(self, measurement: GeometryMeasurement, 
                                 analysis: GeometryAnalysis):
        """Store geometry data and analysis results."""
        try:
            # Store measurement data
            measurement_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "gauge": measurement.gauge,
                "alignment": measurement.alignment,
                "cross_level": measurement.cross_level,
                "unevenness": measurement.unevenness,
                "twist": measurement.twist,
                "left_height": measurement.left_height,
                "right_height": measurement.right_height,
                "quality_score": measurement.quality_score,
                "compliance_status": measurement.compliance_status
            }
            
            await self.storage_manager.store_geometry_measurement(measurement_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "trend_analysis": analysis.trend_analysis,
                "anomalies": analysis.anomaly_detection,
                "recommendations": analysis.recommendations,
                "maintenance_priority": analysis.maintenance_priority
            }
            
            await self.storage_manager.store_geometry_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing geometry data: {e}")
            
    async def get_geometry_summary(self, start_chainage: float = None, 
                                 end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of geometry measurements."""
        try:
            # Get measurements from storage
            measurements = await self.storage_manager.get_geometry_measurements(
                start_chainage, end_chainage
            )
            
            if not measurements:
                return {"message": "No geometry data available"}
                
            # Calculate statistics
            gauges = [m['gauge'] for m in measurements]
            alignments = [m['alignment'] for m in measurements]
            cross_levels = [m['cross_level'] for m in measurements]
            
            summary = {
                "total_measurements": len(measurements),
                "chainage_range": {
                    "start": min(m['chainage'] for m in measurements),
                    "end": max(m['chainage'] for m in measurements)
                },
                "gauge_statistics": {
                    "mean": np.mean(gauges),
                    "std": np.std(gauges),
                    "min": np.min(gauges),
                    "max": np.max(gauges)
                },
                "alignment_statistics": {
                    "mean": np.mean(alignments),
                    "std": np.std(alignments),
                    "min": np.min(alignments),
                    "max": np.max(alignments)
                },
                "cross_level_statistics": {
                    "mean": np.mean(cross_levels),
                    "std": np.std(cross_levels),
                    "min": np.min(cross_levels),
                    "max": np.max(cross_levels)
                },
                "compliance_summary": self._calculate_compliance_summary(measurements)
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting geometry summary: {e}")
            return {"error": str(e)}
            
    def _calculate_compliance_summary(self, measurements: List[Dict]) -> Dict[str, int]:
        """Calculate compliance summary statistics."""
        summary = {
            "normal": 0,
            "mmd": 0,
            "sod": 0
        }
        
        for measurement in measurements:
            for param, status in measurement.get('compliance_status', {}).items():
                status_value = status.get('status', 'NORMAL')
                summary[status_value.lower()] += 1
                
        return summary
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "measurement_count": self.measurement_count,
            "last_measurement": {
                "timestamp": self.last_measurement.timestamp if self.last_measurement else None,
                "chainage": self.last_measurement.chainage if self.last_measurement else None
            },
            "compliance_standards": {
                "rdso": self.settings.compliance.rdso_specification,
                "en_13848": self.settings.compliance.en_13848_compliance
            }
        }











