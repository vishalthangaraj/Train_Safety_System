"""
Condition Monitoring Subsystem for ITMS.

This module implements the track components condition monitoring subsystem
for monitoring rail surface, fastenings, ballast, and sleepers.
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
class ComponentCondition:
    """Track component condition data structure."""
    timestamp: float
    chainage: float
    component_type: str  # 'rail_surface', 'fastening', 'ballast', 'sleeper'
    condition_metrics: Dict[str, float]
    defect_detections: List[Dict[str, Any]]
    quality_score: float


@dataclass
class ConditionAnalysis:
    """Component condition analysis results."""
    component: ComponentCondition
    condition_rating: str  # 'excellent', 'good', 'fair', 'poor', 'critical'
    deterioration_rate: float
    maintenance_recommendations: List[str]
    replacement_priority: str


class ConditionAnalyzer:
    """Analyze track component conditions."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.ConditionAnalyzer")
        self.condition_buffer = []
        self.condition_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'fair': 0.5,
            'poor': 0.3,
            'critical': 0.1
        }
        
    def analyze_condition(self, component: ComponentCondition) -> ConditionAnalysis:
        """Analyze component condition."""
        try:
            # Calculate condition rating
            condition_rating = self._calculate_condition_rating(component)
            
            # Calculate deterioration rate
            deterioration_rate = self._calculate_deterioration_rate(component)
            
            # Generate recommendations
            recommendations = self._generate_condition_recommendations(component, condition_rating)
            
            # Determine replacement priority
            replacement_priority = self._determine_replacement_priority(component, condition_rating)
            
            return ConditionAnalysis(
                component=component,
                condition_rating=condition_rating,
                deterioration_rate=deterioration_rate,
                maintenance_recommendations=recommendations,
                replacement_priority=replacement_priority
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing component condition: {e}")
            return ConditionAnalysis(
                component=component,
                condition_rating="unknown",
                deterioration_rate=0.0,
                maintenance_recommendations=["Analysis failed"],
                replacement_priority="UNKNOWN"
            )
            
    def _calculate_condition_rating(self, component: ComponentCondition) -> str:
        """Calculate overall condition rating."""
        try:
            # Calculate overall condition score
            metrics = component.condition_metrics
            overall_score = 0.0
            total_weight = 0.0
            
            # Weight different metrics based on component type
            if component.component_type == "rail_surface":
                weights = {
                    'surface_roughness': 0.3,
                    'crack_density': 0.3,
                    'corrosion_level': 0.2,
                    'wear_level': 0.2
                }
            elif component.component_type == "fastening":
                weights = {
                    'tightness': 0.4,
                    'corrosion_level': 0.3,
                    'damage_level': 0.3
                }
            elif component.component_type == "ballast":
                weights = {
                    'fouling_level': 0.4,
                    'compaction': 0.3,
                    'contamination': 0.3
                }
            elif component.component_type == "sleeper":
                weights = {
                    'crack_density': 0.4,
                    'rot_level': 0.3,
                    'spacing': 0.3
                }
            else:
                weights = {'overall_condition': 1.0}
                
            # Calculate weighted score
            for metric, weight in weights.items():
                if metric in metrics:
                    # Normalize metric to 0-1 scale (higher is better)
                    normalized_value = self._normalize_metric(metric, metrics[metric])
                    overall_score += normalized_value * weight
                    total_weight += weight
                    
            if total_weight > 0:
                overall_score /= total_weight
            else:
                overall_score = component.quality_score
                
            # Determine rating based on score
            if overall_score >= self.condition_thresholds['excellent']:
                return "excellent"
            elif overall_score >= self.condition_thresholds['good']:
                return "good"
            elif overall_score >= self.condition_thresholds['fair']:
                return "fair"
            elif overall_score >= self.condition_thresholds['poor']:
                return "poor"
            else:
                return "critical"
                
        except Exception as e:
            self.logger.error(f"Error calculating condition rating: {e}")
            return "unknown"
            
    def _normalize_metric(self, metric: str, value: float) -> float:
        """Normalize metric value to 0-1 scale."""
        try:
            # Define normalization ranges for different metrics
            normalization_ranges = {
                'surface_roughness': (0.0, 100.0),  # Lower is better
                'crack_density': (0.0, 10.0),       # Lower is better
                'corrosion_level': (0.0, 1.0),      # Lower is better
                'wear_level': (0.0, 1.0),           # Lower is better
                'tightness': (0.0, 1.0),            # Higher is better
                'damage_level': (0.0, 1.0),         # Lower is better
                'fouling_level': (0.0, 1.0),        # Lower is better
                'compaction': (0.0, 1.0),           # Higher is better
                'contamination': (0.0, 1.0),        # Lower is better
                'rot_level': (0.0, 1.0),            # Lower is better
                'spacing': (0.0, 1.0)               # Higher is better
            }
            
            if metric in normalization_ranges:
                min_val, max_val = normalization_ranges[metric]
                
                # Clamp value to range
                clamped_value = max(min_val, min(max_val, value))
                
                # Normalize to 0-1
                normalized = (clamped_value - min_val) / (max_val - min_val)
                
                # For metrics where lower is better, invert the scale
                if metric in ['surface_roughness', 'crack_density', 'corrosion_level', 
                            'wear_level', 'damage_level', 'fouling_level', 'contamination', 'rot_level']:
                    normalized = 1.0 - normalized
                    
                return normalized
            else:
                # Default normalization
                return max(0.0, min(1.0, value))
                
        except Exception as e:
            self.logger.error(f"Error normalizing metric {metric}: {e}")
            return 0.5
            
    def _calculate_deterioration_rate(self, component: ComponentCondition) -> float:
        """Calculate deterioration rate based on historical data."""
        try:
            # Add to buffer
            self.condition_buffer.append({
                'timestamp': component.timestamp,
                'component_type': component.component_type,
                'overall_score': component.quality_score
            })
            
            # Keep only recent measurements
            if len(self.condition_buffer) > 100:
                self.condition_buffer.pop(0)
                
            # Calculate deterioration rate if we have enough data
            if len(self.condition_buffer) >= 2:
                # Filter for same component type
                component_data = [d for d in self.condition_buffer 
                                if d['component_type'] == component.component_type]
                
                if len(component_data) >= 2:
                    time_diff = component_data[-1]['timestamp'] - component_data[0]['timestamp']
                    score_diff = component_data[-1]['overall_score'] - component_data[0]['overall_score']
                    
                    if time_diff > 0:
                        deterioration_rate = -score_diff / time_diff  # Negative because deterioration reduces score
                        return deterioration_rate
                        
            return 0.0
            
        except Exception as e:
            self.logger.error(f"Error calculating deterioration rate: {e}")
            return 0.0
            
    def _generate_condition_recommendations(self, component: ComponentCondition, 
                                          condition_rating: str) -> List[str]:
        """Generate maintenance recommendations based on condition."""
        recommendations = []
        
        try:
            # Base recommendations on condition rating
            if condition_rating == "critical":
                recommendations.append("CRITICAL: Immediate replacement required")
            elif condition_rating == "poor":
                recommendations.append("POOR: Plan replacement within 30 days")
            elif condition_rating == "fair":
                recommendations.append("FAIR: Monitor closely, plan maintenance")
            elif condition_rating == "good":
                recommendations.append("GOOD: Continue routine maintenance")
            elif condition_rating == "excellent":
                recommendations.append("EXCELLENT: Continue current maintenance schedule")
                
            # Component-specific recommendations
            if component.component_type == "rail_surface":
                surface_roughness = component.condition_metrics.get('surface_roughness', 0.0)
                if surface_roughness > 50.0:
                    recommendations.append("High surface roughness - consider grinding")
                    
                crack_density = component.condition_metrics.get('crack_density', 0.0)
                if crack_density > 5.0:
                    recommendations.append("High crack density - investigate cause")
                    
            elif component.component_type == "fastening":
                tightness = component.condition_metrics.get('tightness', 1.0)
                if tightness < 0.7:
                    recommendations.append("Low fastening tightness - retighten required")
                    
            elif component.component_type == "ballast":
                fouling_level = component.condition_metrics.get('fouling_level', 0.0)
                if fouling_level > 0.7:
                    recommendations.append("High ballast fouling - cleaning required")
                    
            elif component.component_type == "sleeper":
                crack_density = component.condition_metrics.get('crack_density', 0.0)
                if crack_density > 3.0:
                    recommendations.append("High sleeper crack density - replacement needed")
                    
            # Check for defects
            if component.defect_detections:
                recommendations.append(f"Detected {len(component.defect_detections)} defects requiring attention")
                
            # Quality check
            if component.quality_score < 0.7:
                recommendations.append("Low measurement quality - check sensor calibration")
                
        except Exception as e:
            self.logger.error(f"Error generating condition recommendations: {e}")
            recommendations.append("Unable to generate recommendations")
            
        return recommendations
        
    def _determine_replacement_priority(self, component: ComponentCondition, 
                                      condition_rating: str) -> str:
        """Determine replacement priority based on condition."""
        try:
            if condition_rating == "critical":
                return "CRITICAL"
            elif condition_rating == "poor":
                return "HIGH"
            elif condition_rating == "fair":
                return "MEDIUM"
            elif condition_rating == "good":
                return "LOW"
            elif condition_rating == "excellent":
                return "NONE"
            else:
                return "UNKNOWN"
                
        except Exception as e:
            self.logger.error(f"Error determining replacement priority: {e}")
            return "UNKNOWN"


class ConditionProcessor:
    """Process condition monitoring data from sensors."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.ConditionProcessor")
        
    def process_condition_data(self, sensor_data) -> Optional[ComponentCondition]:
        """Process raw condition data into structured format."""
        try:
            # Extract condition metrics based on component type
            component_type = sensor_data.values.get('component_type', 'unknown')
            condition_metrics = self._extract_condition_metrics(sensor_data, component_type)
            
            # Detect defects
            defect_detections = self._detect_defects(sensor_data, component_type)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(sensor_data)
            
            return ComponentCondition(
                timestamp=sensor_data.timestamp,
                chainage=sensor_data.chainage,
                component_type=component_type,
                condition_metrics=condition_metrics,
                defect_detections=defect_detections,
                quality_score=quality_score
            )
            
        except Exception as e:
            self.logger.error(f"Error processing condition data: {e}")
            return None
            
    def _extract_condition_metrics(self, sensor_data, component_type: str) -> Dict[str, float]:
        """Extract condition metrics from sensor data."""
        try:
            metrics = {}
            
            if component_type == "rail_surface":
                metrics = {
                    'surface_roughness': sensor_data.values.get('roughness', 0.0),
                    'crack_density': sensor_data.values.get('crack_density', 0.0),
                    'corrosion_level': sensor_data.values.get('corrosion', 0.0),
                    'wear_level': sensor_data.values.get('wear', 0.0)
                }
            elif component_type == "fastening":
                metrics = {
                    'tightness': sensor_data.values.get('tightness', 1.0),
                    'corrosion_level': sensor_data.values.get('corrosion', 0.0),
                    'damage_level': sensor_data.values.get('damage', 0.0)
                }
            elif component_type == "ballast":
                metrics = {
                    'fouling_level': sensor_data.values.get('fouling', 0.0),
                    'compaction': sensor_data.values.get('compaction', 1.0),
                    'contamination': sensor_data.values.get('contamination', 0.0)
                }
            elif component_type == "sleeper":
                metrics = {
                    'crack_density': sensor_data.values.get('crack_density', 0.0),
                    'rot_level': sensor_data.values.get('rot', 0.0),
                    'spacing': sensor_data.values.get('spacing', 1.0)
                }
            else:
                metrics = {
                    'overall_condition': sensor_data.values.get('condition', 0.5)
                }
                
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error extracting condition metrics: {e}")
            return {}
            
    def _detect_defects(self, sensor_data, component_type: str) -> List[Dict[str, Any]]:
        """Detect defects in components."""
        try:
            defects = []
            
            # Extract defect detection data
            defect_data = sensor_data.values.get('defects', [])
            
            if isinstance(defect_data, list):
                for defect in defect_data:
                    if isinstance(defect, dict):
                        defects.append({
                            'type': defect.get('type', 'unknown'),
                            'severity': defect.get('severity', 'medium'),
                            'location': defect.get('location', 'unknown'),
                            'confidence': defect.get('confidence', 0.5)
                        })
                        
            # Additional defect detection based on metrics
            metrics = self._extract_condition_metrics(sensor_data, component_type)
            
            if component_type == "rail_surface":
                if metrics.get('crack_density', 0.0) > 8.0:
                    defects.append({
                        'type': 'excessive_cracking',
                        'severity': 'high',
                        'location': 'rail_surface',
                        'confidence': 0.8
                    })
                    
            elif component_type == "fastening":
                if metrics.get('tightness', 1.0) < 0.5:
                    defects.append({
                        'type': 'loose_fastening',
                        'severity': 'high',
                        'location': 'fastening',
                        'confidence': 0.9
                    })
                    
            elif component_type == "ballast":
                if metrics.get('fouling_level', 0.0) > 0.8:
                    defects.append({
                        'type': 'severe_fouling',
                        'severity': 'medium',
                        'location': 'ballast',
                        'confidence': 0.7
                    })
                    
            elif component_type == "sleeper":
                if metrics.get('crack_density', 0.0) > 5.0:
                    defects.append({
                        'type': 'sleeper_cracking',
                        'severity': 'high',
                        'location': 'sleeper',
                        'confidence': 0.8
                    })
                    
            return defects
            
        except Exception as e:
            self.logger.error(f"Error detecting defects: {e}")
            return []
            
    def _calculate_quality_score(self, sensor_data) -> float:
        """Calculate quality score for condition measurement."""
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


class ConditionMonitoringSubsystem:
    """Track Components Condition Monitoring Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = ConditionAnalyzer(settings)
        self.processor = ConditionProcessor(settings)
        self.is_running = False
        self.condition_count = 0
        self.last_condition = None
        
    async def start(self):
        """Start the condition monitoring subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Condition monitoring subsystem started")
        
    async def stop(self):
        """Stop the condition monitoring subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        self.logger.info("Condition monitoring subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for condition data
            condition_data = [data for data in sensor_data_list 
                            if data.data_type == "condition_monitoring"]
            
            if condition_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(condition_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed condition data."""
        try:
            if processed_data.data_type == "condition_monitoring":
                # Convert to component condition
                condition = self.processor.process_condition_data(processed_data)
                
                if condition:
                    # Analyze the condition
                    analysis = self.analyzer.analyze_condition(condition)
                    
                    # Store the data
                    await self._store_condition_data(condition, analysis)
                    
                    # Update subsystem state
                    self.last_condition = condition
                    self.condition_count += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    async def _store_condition_data(self, condition: ComponentCondition, 
                                  analysis: ConditionAnalysis):
        """Store condition data and analysis results."""
        try:
            # Store condition data
            condition_data = {
                "timestamp": condition.timestamp,
                "chainage": condition.chainage,
                "component_type": condition.component_type,
                "condition_metrics": condition.condition_metrics,
                "defect_detections": condition.defect_detections,
                "quality_score": condition.quality_score
            }
            
            await self.storage_manager.store_component_condition(condition_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": condition.timestamp,
                "chainage": condition.chainage,
                "component_type": condition.component_type,
                "condition_rating": analysis.condition_rating,
                "deterioration_rate": analysis.deterioration_rate,
                "recommendations": analysis.maintenance_recommendations,
                "replacement_priority": analysis.replacement_priority
            }
            
            await self.storage_manager.store_condition_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing condition data: {e}")
            
    async def get_condition_summary(self, start_chainage: float = None, 
                                  end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of condition measurements."""
        try:
            # Get conditions from storage
            conditions = await self.storage_manager.get_component_conditions(
                start_chainage, end_chainage
            )
            
            if not conditions:
                return {"message": "No condition data available"}
                
            # Calculate statistics by component type
            summary = {
                "total_measurements": len(conditions),
                "chainage_range": {
                    "start": min(c['chainage'] for c in conditions),
                    "end": max(c['chainage'] for c in conditions)
                },
                "component_summary": {}
            }
            
            # Group by component type
            component_groups = {}
            for condition in conditions:
                comp_type = condition['component_type']
                if comp_type not in component_groups:
                    component_groups[comp_type] = []
                component_groups[comp_type].append(condition)
                
            # Calculate statistics for each component type
            for comp_type, comp_conditions in component_groups.items():
                quality_scores = [c['quality_score'] for c in comp_conditions]
                
                summary["component_summary"][comp_type] = {
                    "count": len(comp_conditions),
                    "average_quality": np.mean(quality_scores),
                    "condition_ratings": self._calculate_rating_summary(comp_conditions)
                }
                
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting condition summary: {e}")
            return {"error": str(e)}
            
    def _calculate_rating_summary(self, conditions: List[Dict]) -> Dict[str, int]:
        """Calculate condition rating summary."""
        summary = {
            "excellent": 0,
            "good": 0,
            "fair": 0,
            "poor": 0,
            "critical": 0
        }
        
        for condition in conditions:
            # This would typically come from analysis data
            # For now, we'll estimate based on quality score
            quality = condition['quality_score']
            if quality >= 0.9:
                summary['excellent'] += 1
            elif quality >= 0.7:
                summary['good'] += 1
            elif quality >= 0.5:
                summary['fair'] += 1
            elif quality >= 0.3:
                summary['poor'] += 1
            else:
                summary['critical'] += 1
                
        return summary
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "condition_count": self.condition_count,
            "last_condition": {
                "timestamp": self.last_condition.timestamp if self.last_condition else None,
                "chainage": self.last_condition.chainage if self.last_condition else None,
                "component_type": self.last_condition.component_type if self.last_condition else None
            },
            "condition_thresholds": self.analyzer.condition_thresholds
        }











