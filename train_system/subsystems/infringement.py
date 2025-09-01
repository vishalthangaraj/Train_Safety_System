"""
Infringement Measurement Subsystem for ITMS.

This module implements the infringement measurement subsystem for monitoring
MMD/SOD compliance and detecting track geometry infringements.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from scipy import signal

from core.config import Settings
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine, ProcessedData
from core.storage import StorageManager


@dataclass
class InfringementMeasurement:
    """Infringement measurement data structure."""
    timestamp: float
    chainage: float
    parameter: str  # 'gauge', 'alignment', 'cross_level', 'twist', 'unevenness'
    measured_value: float
    standard_value: float
    deviation: float
    mmd_limit: float
    sod_limit: float
    compliance_status: str  # 'NORMAL', 'MMD', 'SOD'
    quality_score: float


@dataclass
class InfringementAnalysis:
    """Infringement analysis results."""
    measurement: InfringementMeasurement
    severity_level: str  # 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
    trend_analysis: Dict[str, float]
    maintenance_priority: str
    safety_alerts: List[str]
    corrective_actions: List[str]


class InfringementAnalyzer:
    """Analyze track geometry infringements."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.InfringementAnalyzer")
        self.infringement_buffer = []
        
        # Standard values for different parameters
        self.standard_values = {
            'gauge': 1435.0,  # mm
            'alignment': 0.0,  # mm
            'cross_level': 0.0,  # mm
            'twist': 0.0,  # mm
            'unevenness': 0.0  # mm
        }
        
    def analyze_infringement(self, measurement: InfringementMeasurement) -> InfringementAnalysis:
        """Analyze infringement measurement."""
        try:
            # Calculate severity level
            severity_level = self._calculate_severity_level(measurement)
            
            # Analyze trends
            trend_analysis = self._analyze_trends(measurement)
            
            # Determine maintenance priority
            maintenance_priority = self._determine_maintenance_priority(measurement, severity_level)
            
            # Check for safety alerts
            safety_alerts = self._check_safety_alerts(measurement, severity_level)
            
            # Generate corrective actions
            corrective_actions = self._generate_corrective_actions(measurement, severity_level)
            
            return InfringementAnalysis(
                measurement=measurement,
                severity_level=severity_level,
                trend_analysis=trend_analysis,
                maintenance_priority=maintenance_priority,
                safety_alerts=safety_alerts,
                corrective_actions=corrective_actions
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing infringement: {e}")
            return InfringementAnalysis(
                measurement=measurement,
                severity_level="UNKNOWN",
                trend_analysis={},
                maintenance_priority="UNKNOWN",
                safety_alerts=["Analysis failed"],
                corrective_actions=["Unable to generate actions"]
            )
            
    def _calculate_severity_level(self, measurement: InfringementMeasurement) -> str:
        """Calculate severity level based on deviation and limits."""
        try:
            deviation = abs(measurement.deviation)
            
            if deviation <= measurement.mmd_limit:
                return "LOW"
            elif deviation <= measurement.sod_limit:
                return "MEDIUM"
            elif deviation <= measurement.sod_limit * 1.5:
                return "HIGH"
            else:
                return "CRITICAL"
                
        except Exception as e:
            self.logger.error(f"Error calculating severity level: {e}")
            return "UNKNOWN"
            
    def _analyze_trends(self, measurement: InfringementMeasurement) -> Dict[str, float]:
        """Analyze trends in infringement data."""
        try:
            # Add to buffer
            self.infringement_buffer.append({
                'timestamp': measurement.timestamp,
                'parameter': measurement.parameter,
                'deviation': measurement.deviation,
                'chainage': measurement.chainage
            })
            
            # Keep only recent measurements
            if len(self.infringement_buffer) > 1000:
                self.infringement_buffer.pop(0)
                
            trends = {}
            
            if len(self.infringement_buffer) >= 10:
                # Filter for same parameter
                parameter_data = [d for d in self.infringement_buffer 
                                if d['parameter'] == measurement.parameter]
                
                if len(parameter_data) >= 5:
                    # Calculate trend (rate of change)
                    deviations = [d['deviation'] for d in parameter_data]
                    chainages = [d['chainage'] for d in parameter_data]
                    
                    # Linear regression for trend
                    trend_slope = self._calculate_trend_slope(chainages, deviations)
                    trends['trend_slope'] = trend_slope
                    
                    # Calculate rate of change
                    if len(deviations) >= 2:
                        rate_of_change = (deviations[-1] - deviations[0]) / len(deviations)
                        trends['rate_of_change'] = rate_of_change
                        
                    # Calculate moving average
                    window_size = min(10, len(deviations))
                    moving_avg = np.mean(deviations[-window_size:])
                    trends['moving_average'] = moving_avg
                    
                    # Calculate trend direction
                    if trend_slope > 0.001:
                        trends['trend_direction'] = "INCREASING"
                    elif trend_slope < -0.001:
                        trends['trend_direction'] = "DECREASING"
                    else:
                        trends['trend_direction'] = "STABLE"
                        
            return trends
            
        except Exception as e:
            self.logger.error(f"Error analyzing trends: {e}")
            return {}
            
    def _calculate_trend_slope(self, x: List[float], y: List[float]) -> float:
        """Calculate trend slope using linear regression."""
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
            
    def _determine_maintenance_priority(self, measurement: InfringementMeasurement, 
                                      severity_level: str) -> str:
        """Determine maintenance priority based on infringement severity."""
        try:
            if severity_level == "CRITICAL":
                return "IMMEDIATE"
            elif severity_level == "HIGH":
                return "URGENT"
            elif severity_level == "MEDIUM":
                return "HIGH"
            elif severity_level == "LOW":
                return "MEDIUM"
            else:
                return "LOW"
                
        except Exception as e:
            self.logger.error(f"Error determining maintenance priority: {e}")
            return "UNKNOWN"
            
    def _check_safety_alerts(self, measurement: InfringementMeasurement, 
                           severity_level: str) -> List[str]:
        """Check for safety-related alerts."""
        alerts = []
        
        try:
            # Check for SOD violations
            if measurement.compliance_status == "SOD":
                alerts.append(f"CRITICAL: SOD violation detected for {measurement.parameter}")
                
            # Check for critical severity
            if severity_level == "CRITICAL":
                alerts.append(f"CRITICAL: Extreme deviation in {measurement.parameter}")
                
            # Check for sudden changes
            if len(self.infringement_buffer) >= 2:
                prev_measurement = next(
                    (m for m in reversed(self.infringement_buffer[:-1]) 
                     if m['parameter'] == measurement.parameter), None
                )
                
                if prev_measurement:
                    deviation_change = abs(measurement.deviation - prev_measurement['deviation'])
                    
                    if deviation_change > measurement.mmd_limit:
                        alerts.append(f"WARNING: Sudden change in {measurement.parameter} deviation")
                        
            # Parameter-specific alerts
            if measurement.parameter == "gauge":
                if abs(measurement.deviation) > 25.0:  # mm
                    alerts.append("CRITICAL: Excessive gauge deviation - safety risk")
                    
            elif measurement.parameter == "alignment":
                if abs(measurement.deviation) > 20.0:  # mm
                    alerts.append("CRITICAL: Excessive alignment deviation - derailment risk")
                    
            elif measurement.parameter == "cross_level":
                if abs(measurement.deviation) > 15.0:  # mm
                    alerts.append("CRITICAL: Excessive cross level deviation - stability risk")
                    
        except Exception as e:
            self.logger.error(f"Error checking safety alerts: {e}")
            
        return alerts
        
    def _generate_corrective_actions(self, measurement: InfringementMeasurement, 
                                   severity_level: str) -> List[str]:
        """Generate corrective actions based on infringement."""
        actions = []
        
        try:
            # Base actions on severity level
            if severity_level == "CRITICAL":
                actions.append("IMMEDIATE: Stop train operations on this section")
                actions.append("IMMEDIATE: Deploy emergency maintenance team")
                actions.append("IMMEDIATE: Conduct detailed track inspection")
                
            elif severity_level == "HIGH":
                actions.append("URGENT: Reduce train speed on this section")
                actions.append("URGENT: Schedule maintenance within 24 hours")
                actions.append("URGENT: Increase monitoring frequency")
                
            elif severity_level == "MEDIUM":
                actions.append("HIGH: Plan maintenance within 7 days")
                actions.append("HIGH: Monitor trend closely")
                actions.append("HIGH: Prepare maintenance resources")
                
            elif severity_level == "LOW":
                actions.append("MEDIUM: Continue routine monitoring")
                actions.append("MEDIUM: Plan maintenance in next cycle")
                
            # Parameter-specific actions
            if measurement.parameter == "gauge":
                if measurement.deviation > 0:
                    actions.append(f"Corrective: Adjust gauge to standard {measurement.standard_value}mm")
                else:
                    actions.append(f"Corrective: Expand gauge to standard {measurement.standard_value}mm")
                    
            elif measurement.parameter == "alignment":
                if measurement.deviation > 0:
                    actions.append("Corrective: Adjust alignment to reduce deviation")
                else:
                    actions.append("Corrective: Adjust alignment to reduce deviation")
                    
            elif measurement.parameter == "cross_level":
                actions.append("Corrective: Adjust cross level to eliminate deviation")
                
            elif measurement.parameter == "twist":
                actions.append("Corrective: Adjust track twist to eliminate deviation")
                
            elif measurement.parameter == "unevenness":
                actions.append("Corrective: Perform track tamping to reduce unevenness")
                
        except Exception as e:
            self.logger.error(f"Error generating corrective actions: {e}")
            actions.append("Unable to generate corrective actions")
            
        return actions


class InfringementProcessor:
    """Process infringement data from sensors."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.InfringementProcessor")
        
    def process_infringement_data(self, sensor_data) -> Optional[InfringementMeasurement]:
        """Process raw infringement data into structured format."""
        try:
            # Extract parameter information
            parameter = sensor_data.values.get('parameter', 'unknown')
            measured_value = sensor_data.values.get('measured_value', 0.0)
            
            # Get standard value and limits
            standard_value = self._get_standard_value(parameter)
            mmd_limit = self._get_mmd_limit(parameter)
            sod_limit = self._get_sod_limit(parameter)
            
            # Calculate deviation
            deviation = measured_value - standard_value
            
            # Determine compliance status
            compliance_status = self._determine_compliance_status(deviation, mmd_limit, sod_limit)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(sensor_data)
            
            return InfringementMeasurement(
                timestamp=sensor_data.timestamp,
                chainage=sensor_data.chainage,
                parameter=parameter,
                measured_value=measured_value,
                standard_value=standard_value,
                deviation=deviation,
                mmd_limit=mmd_limit,
                sod_limit=sod_limit,
                compliance_status=compliance_status,
                quality_score=quality_score
            )
            
        except Exception as e:
            self.logger.error(f"Error processing infringement data: {e}")
            return None
            
    def _get_standard_value(self, parameter: str) -> float:
        """Get standard value for parameter."""
        standard_values = {
            'gauge': 1435.0,
            'alignment': 0.0,
            'cross_level': 0.0,
            'twist': 0.0,
            'unevenness': 0.0
        }
        return standard_values.get(parameter, 0.0)
        
    def _get_mmd_limit(self, parameter: str) -> float:
        """Get MMD limit for parameter."""
        mmd_limits = {
            'gauge': 15.0,  # mm
            'alignment': 10.0,  # mm
            'cross_level': 8.0,  # mm
            'twist': 3.0,  # mm
            'unevenness': 5.0  # mm
        }
        return mmd_limits.get(parameter, 10.0)
        
    def _get_sod_limit(self, parameter: str) -> float:
        """Get SOD limit for parameter."""
        sod_limits = {
            'gauge': 25.0,  # mm
            'alignment': 20.0,  # mm
            'cross_level': 15.0,  # mm
            'twist': 6.0,  # mm
            'unevenness': 10.0  # mm
        }
        return sod_limits.get(parameter, 20.0)
        
    def _determine_compliance_status(self, deviation: float, mmd_limit: float, sod_limit: float) -> str:
        """Determine compliance status based on deviation and limits."""
        abs_deviation = abs(deviation)
        
        if abs_deviation <= mmd_limit:
            return "NORMAL"
        elif abs_deviation <= sod_limit:
            return "MMD"
        else:
            return "SOD"
            
    def _calculate_quality_score(self, sensor_data) -> float:
        """Calculate quality score for infringement measurement."""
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


class InfringementSubsystem:
    """Infringement Measurement Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = InfringementAnalyzer(settings)
        self.processor = InfringementProcessor(settings)
        self.is_running = False
        self.measurement_count = 0
        self.last_measurement = None
        
    async def start(self):
        """Start the infringement subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Infringement subsystem started")
        
    async def stop(self):
        """Stop the infringement subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Infringement subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for infringement data
            infringement_data = [data for data in sensor_data_list 
                               if data.data_type == "infringement"]
            
            if infringement_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(infringement_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed infringement data."""
        try:
            if processed_data.data_type == "infringement":
                # Convert to infringement measurement
                measurement = self.processor.process_infringement_data(processed_data)
                
                if measurement:
                    # Analyze the measurement
                    analysis = self.analyzer.analyze_infringement(measurement)
                    
                    # Store the data
                    await self._store_infringement_data(measurement, analysis)
                    
                    # Update subsystem state
                    self.last_measurement = measurement
                    self.measurement_count += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    async def _store_infringement_data(self, measurement: InfringementMeasurement, 
                                     analysis: InfringementAnalysis):
        """Store infringement data and analysis results."""
        try:
            # Store measurement data
            measurement_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "parameter": measurement.parameter,
                "measured_value": measurement.measured_value,
                "standard_value": measurement.standard_value,
                "deviation": measurement.deviation,
                "mmd_limit": measurement.mmd_limit,
                "sod_limit": measurement.sod_limit,
                "compliance_status": measurement.compliance_status,
                "quality_score": measurement.quality_score
            }
            
            await self.storage_manager.store_infringement_measurement(measurement_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": measurement.timestamp,
                "chainage": measurement.chainage,
                "parameter": measurement.parameter,
                "severity_level": analysis.severity_level,
                "trend_analysis": analysis.trend_analysis,
                "maintenance_priority": analysis.maintenance_priority,
                "safety_alerts": analysis.safety_alerts,
                "corrective_actions": analysis.corrective_actions
            }
            
            await self.storage_manager.store_infringement_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing infringement data: {e}")
            
    async def get_infringement_summary(self, start_chainage: float = None, 
                                     end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of infringement measurements."""
        try:
            # Get measurements from storage
            measurements = await self.storage_manager.get_infringement_measurements(
                start_chainage, end_chainage
            )
            
            if not measurements:
                return {"message": "No infringement data available"}
                
            # Calculate statistics by parameter
            summary = {
                "total_measurements": len(measurements),
                "chainage_range": {
                    "start": min(m['chainage'] for m in measurements),
                    "end": max(m['chainage'] for m in measurements)
                },
                "parameter_summary": {}
            }
            
            # Group by parameter
            parameter_groups = {}
            for measurement in measurements:
                param = measurement['parameter']
                if param not in parameter_groups:
                    parameter_groups[param] = []
                parameter_groups[param].append(measurement)
                
            # Calculate statistics for each parameter
            for param, param_measurements in parameter_groups.items():
                deviations = [m['deviation'] for m in param_measurements]
                compliance_statuses = [m['compliance_status'] for m in param_measurements]
                
                summary["parameter_summary"][param] = {
                    "count": len(param_measurements),
                    "deviation_statistics": {
                        "mean": np.mean(deviations),
                        "std": np.std(deviations),
                        "max": np.max(deviations),
                        "min": np.min(deviations)
                    },
                    "compliance_summary": self._calculate_compliance_summary(compliance_statuses)
                }
                
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting infringement summary: {e}")
            return {"error": str(e)}
            
    def _calculate_compliance_summary(self, compliance_statuses: List[str]) -> Dict[str, int]:
        """Calculate compliance status summary."""
        summary = {
            "normal": 0,
            "mmd": 0,
            "sod": 0
        }
        
        for status in compliance_statuses:
            status_lower = status.lower()
            if status_lower in summary:
                summary[status_lower] += 1
                
        return summary
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "measurement_count": self.measurement_count,
            "last_measurement": {
                "timestamp": self.last_measurement.timestamp if self.last_measurement else None,
                "chainage": self.last_measurement.chainage if self.last_measurement else None,
                "parameter": self.last_measurement.parameter if self.last_measurement else None,
                "compliance_status": self.last_measurement.compliance_status if self.last_measurement else None
            },
            "standard_values": self.analyzer.standard_values
        }











