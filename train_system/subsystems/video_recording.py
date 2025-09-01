"""
Video Recording Subsystem for ITMS.

This module implements the video recording subsystem for synchronized
rear window video recording and analysis.
"""

import asyncio
import logging
import time
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import cv2
from scipy import signal

from core.config import Settings
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine, ProcessedData
from core.storage import StorageManager


@dataclass
class VideoFrame:
    """Video frame data structure."""
    timestamp: float
    chainage: float
    frame_number: int
    file_path: str
    resolution: str
    frame_rate: float
    quality_score: float
    metadata: Dict[str, Any]


@dataclass
class VideoAnalysis:
    """Video analysis results."""
    frame: VideoFrame
    track_visibility: float
    environmental_conditions: Dict[str, float]
    anomaly_detections: List[Dict[str, Any]]
    recording_quality: str
    recommendations: List[str]


class VideoAnalyzer:
    """Analyze video frames for track monitoring."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.VideoAnalyzer")
        self.frame_buffer = []
        
    def analyze_video_frame(self, frame: VideoFrame) -> VideoAnalysis:
        """Analyze video frame for track monitoring."""
        try:
            # Analyze track visibility
            track_visibility = self._analyze_track_visibility(frame)
            
            # Analyze environmental conditions
            environmental_conditions = self._analyze_environmental_conditions(frame)
            
            # Detect anomalies
            anomaly_detections = self._detect_anomalies(frame)
            
            # Assess recording quality
            recording_quality = self._assess_recording_quality(frame)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(frame, track_visibility, 
                                                          environmental_conditions, anomaly_detections)
            
            return VideoAnalysis(
                frame=frame,
                track_visibility=track_visibility,
                environmental_conditions=environmental_conditions,
                anomaly_detections=anomaly_detections,
                recording_quality=recording_quality,
                recommendations=recommendations
            )
            
        except Exception as e:
            self.logger.error(f"Error analyzing video frame: {e}")
            return VideoAnalysis(
                frame=frame,
                track_visibility=0.0,
                environmental_conditions={},
                anomaly_detections=[],
                recording_quality="unknown",
                recommendations=["Analysis failed"]
            )
            
    def _analyze_track_visibility(self, frame: VideoFrame) -> float:
        """Analyze track visibility in the video frame."""
        try:
            # Load the image
            image_path = Path(frame.file_path)
            if not image_path.exists():
                return 0.0
                
            image = cv2.imread(str(image_path))
            if image is None:
                return 0.0
                
            # Convert to grayscale
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Apply edge detection to find track lines
            edges = cv2.Canny(gray, 50, 150)
            
            # Apply Hough line detection
            lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50, 
                                  minLineLength=100, maxLineGap=10)
            
            if lines is not None:
                # Count horizontal lines (potential track lines)
                horizontal_lines = 0
                for line in lines:
                    x1, y1, x2, y2 = line[0]
                    if abs(y2 - y1) < 20:  # Horizontal line threshold
                        horizontal_lines += 1
                        
                # Calculate visibility score based on detected lines
                visibility_score = min(1.0, horizontal_lines / 10.0)
                return visibility_score
            else:
                return 0.0
                
        except Exception as e:
            self.logger.error(f"Error analyzing track visibility: {e}")
            return 0.0
            
    def _analyze_environmental_conditions(self, frame: VideoFrame) -> Dict[str, float]:
        """Analyze environmental conditions in the video frame."""
        try:
            # Load the image
            image_path = Path(frame.file_path)
            if not image_path.exists():
                return {}
                
            image = cv2.imread(str(image_path))
            if image is None:
                return {}
                
            conditions = {}
            
            # Analyze brightness
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            conditions['brightness'] = brightness / 255.0
            
            # Analyze contrast
            contrast = np.std(gray)
            conditions['contrast'] = contrast / 255.0
            
            # Analyze blur (using Laplacian variance)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            conditions['sharpness'] = min(1.0, laplacian_var / 1000.0)
            
            # Analyze color distribution
            hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
            
            # Analyze saturation
            saturation = np.mean(hsv[:, :, 1])
            conditions['saturation'] = saturation / 255.0
            
            # Analyze hue distribution for weather conditions
            hue = hsv[:, :, 0]
            
            # Check for overcast conditions (grayish)
            gray_pixels = np.sum((hue < 30) | (hue > 150))
            total_pixels = hue.size
            conditions['overcast_level'] = gray_pixels / total_pixels
            
            return conditions
            
        except Exception as e:
            self.logger.error(f"Error analyzing environmental conditions: {e}")
            return {}
            
    def _detect_anomalies(self, frame: VideoFrame) -> List[Dict[str, Any]]:
        """Detect anomalies in the video frame."""
        try:
            anomalies = []
            
            # Load the image
            image_path = Path(frame.file_path)
            if not image_path.exists():
                return anomalies
                
            image = cv2.imread(str(image_path))
            if image is None:
                return anomalies
                
            # Check for extreme brightness/contrast
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            brightness = np.mean(gray)
            contrast = np.std(gray)
            
            if brightness < 30:
                anomalies.append({
                    "type": "low_brightness",
                    "severity": "medium",
                    "value": brightness,
                    "threshold": 30,
                    "description": "Frame too dark for proper analysis"
                })
                
            if brightness > 220:
                anomalies.append({
                    "type": "high_brightness",
                    "severity": "medium",
                    "value": brightness,
                    "threshold": 220,
                    "description": "Frame too bright, possible overexposure"
                })
                
            if contrast < 20:
                anomalies.append({
                    "type": "low_contrast",
                    "severity": "medium",
                    "value": contrast,
                    "threshold": 20,
                    "description": "Low contrast may affect track detection"
                })
                
            # Check for motion blur
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            if laplacian_var < 100:
                anomalies.append({
                    "type": "motion_blur",
                    "severity": "high",
                    "value": laplacian_var,
                    "threshold": 100,
                    "description": "Motion blur detected, may affect analysis"
                })
                
            # Check for track visibility
            track_visibility = self._analyze_track_visibility(frame)
            if track_visibility < 0.3:
                anomalies.append({
                    "type": "poor_track_visibility",
                    "severity": "high",
                    "value": track_visibility,
                    "threshold": 0.3,
                    "description": "Poor track visibility in frame"
                })
                
            return anomalies
            
        except Exception as e:
            self.logger.error(f"Error detecting anomalies: {e}")
            return []
            
    def _assess_recording_quality(self, frame: VideoFrame) -> str:
        """Assess overall recording quality."""
        try:
            # Load the image
            image_path = Path(frame.file_path)
            if not image_path.exists():
                return "poor"
                
            image = cv2.imread(str(image_path))
            if image is None:
                return "poor"
                
            # Analyze various quality metrics
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            brightness = np.mean(gray)
            contrast = np.std(gray)
            laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
            track_visibility = self._analyze_track_visibility(frame)
            
            # Calculate quality score
            quality_score = 0.0
            
            # Brightness score (optimal range: 50-200)
            if 50 <= brightness <= 200:
                quality_score += 0.25
            elif 30 <= brightness <= 220:
                quality_score += 0.15
                
            # Contrast score
            if contrast > 30:
                quality_score += 0.25
            elif contrast > 20:
                quality_score += 0.15
                
            # Sharpness score
            if laplacian_var > 200:
                quality_score += 0.25
            elif laplacian_var > 100:
                quality_score += 0.15
                
            # Track visibility score
            quality_score += track_visibility * 0.25
            
            # Determine quality rating
            if quality_score >= 0.8:
                return "excellent"
            elif quality_score >= 0.6:
                return "good"
            elif quality_score >= 0.4:
                return "fair"
            elif quality_score >= 0.2:
                return "poor"
            else:
                return "unacceptable"
                
        except Exception as e:
            self.logger.error(f"Error assessing recording quality: {e}")
            return "unknown"
            
    def _generate_recommendations(self, frame: VideoFrame, track_visibility: float,
                                environmental_conditions: Dict[str, float],
                                anomalies: List[Dict[str, Any]]) -> List[str]:
        """Generate recommendations based on video analysis."""
        try:
            recommendations = []
            
            # Check track visibility
            if track_visibility < 0.3:
                recommendations.append("CRITICAL: Poor track visibility - check camera positioning")
            elif track_visibility < 0.6:
                recommendations.append("WARNING: Low track visibility - consider camera adjustment")
                
            # Check environmental conditions
            if environmental_conditions.get('brightness', 0.5) < 0.2:
                recommendations.append("LOW: Poor lighting conditions - consider additional lighting")
            elif environmental_conditions.get('brightness', 0.5) > 0.8:
                recommendations.append("HIGH: Overexposure detected - adjust camera settings")
                
            if environmental_conditions.get('contrast', 0.5) < 0.2:
                recommendations.append("LOW: Poor contrast - check camera settings")
                
            if environmental_conditions.get('sharpness', 0.5) < 0.3:
                recommendations.append("MEDIUM: Image blur detected - check camera focus")
                
            # Check for anomalies
            if anomalies:
                critical_anomalies = [a for a in anomalies if a.get('severity') == 'high']
                if critical_anomalies:
                    recommendations.append(f"CRITICAL: {len(critical_anomalies)} critical anomalies detected")
                    
            # Quality-based recommendations
            if frame.quality_score < 0.7:
                recommendations.append("MEDIUM: Low frame quality - check camera calibration")
                
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating recommendations: {e}")
            return ["Unable to generate recommendations"]


class VideoProcessor:
    """Process video data from sensors."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(f"{__name__}.VideoProcessor")
        
    def process_video_data(self, sensor_data) -> Optional[VideoFrame]:
        """Process raw video data into structured format."""
        try:
            # Extract video frame information
            frame_number = sensor_data.values.get('frame_number', 0)
            file_path = sensor_data.values.get('file_path', '')
            resolution = sensor_data.values.get('resolution', '1920x1080')
            frame_rate = sensor_data.values.get('frame_rate', 30.0)
            
            # Calculate quality score
            quality_score = self._calculate_quality_score(sensor_data)
            
            # Extract metadata
            metadata = self._extract_metadata(sensor_data)
            
            return VideoFrame(
                timestamp=sensor_data.timestamp,
                chainage=sensor_data.chainage,
                frame_number=frame_number,
                file_path=file_path,
                resolution=resolution,
                frame_rate=frame_rate,
                quality_score=quality_score,
                metadata=metadata
            )
            
        except Exception as e:
            self.logger.error(f"Error processing video data: {e}")
            return None
            
    def _calculate_quality_score(self, sensor_data) -> float:
        """Calculate quality score for video frame."""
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
            
    def _extract_metadata(self, sensor_data) -> Dict[str, Any]:
        """Extract metadata from sensor data."""
        try:
            metadata = {}
            
            # Extract available metadata
            for key, value in sensor_data.values.items():
                if key not in ['frame_number', 'file_path', 'resolution', 'frame_rate']:
                    metadata[key] = value
                    
            return metadata
            
        except Exception as e:
            self.logger.error(f"Error extracting metadata: {e}")
            return {}


class VideoRecordingSubsystem:
    """Video Recording Subsystem."""
    
    def __init__(self, settings: Settings, data_acquisition: DataAcquisitionManager,
                 processing_engine: ProcessingEngine, storage_manager: StorageManager):
        self.settings = settings
        self.data_acquisition = data_acquisition
        self.processing_engine = processing_engine
        self.storage_manager = storage_manager
        self.logger = logging.getLogger(__name__)
        
        self.analyzer = VideoAnalyzer(settings)
        self.processor = VideoProcessor(settings)
        self.is_running = False
        self.frame_count = 0
        self.last_frame = None
        self.recording_session = None
        
    async def start(self):
        """Start the video recording subsystem."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Register data callback
        self.data_acquisition.add_data_callback(self._handle_sensor_data)
        
        # Register processing callback
        self.processing_engine.add_processed_data_callback(self._handle_processed_data)
        
        # Start recording session
        self.recording_session = {
            'start_time': time.time(),
            'session_id': f"session_{int(time.time())}",
            'total_frames': 0,
            'quality_summary': {}
        }
        
        self.logger.info("Video recording subsystem started")
        
    async def stop(self):
        """Stop the video recording subsystem."""
        if not self.is_running:
            return
            
        self.is_running = False
        
        # Remove callbacks
        self.data_acquisition.remove_data_callback(self._handle_sensor_data)
        self.processing_engine.remove_processed_data_callback(self._handle_processed_data)
        
        # End recording session
        if self.recording_session:
            self.recording_session['end_time'] = time.time()
            self.recording_session['duration'] = (
                self.recording_session['end_time'] - self.recording_session['start_time']
            )
            
        self.logger.info("Video recording subsystem stopped")
        
    async def _handle_sensor_data(self, sensor_data_list):
        """Handle incoming sensor data."""
        try:
            # Filter for video data
            video_data = [data for data in sensor_data_list 
                         if data.data_type == "video_frame"]
            
            if video_data:
                # Process the data
                processed_data_list = await self.processing_engine.process_sensor_data(video_data)
                
        except Exception as e:
            self.logger.error(f"Error handling sensor data: {e}")
            
    async def _handle_processed_data(self, processed_data: ProcessedData):
        """Handle processed video data."""
        try:
            if processed_data.data_type == "video_frame":
                # Convert to video frame
                frame = self.processor.process_video_data(processed_data)
                
                if frame:
                    # Analyze the frame
                    analysis = self.analyzer.analyze_video_frame(frame)
                    
                    # Store the data
                    await self._store_video_data(frame, analysis)
                    
                    # Update subsystem state
                    self.last_frame = frame
                    self.frame_count += 1
                    
                    # Update recording session
                    if self.recording_session:
                        self.recording_session['total_frames'] += 1
                    
        except Exception as e:
            self.logger.error(f"Error handling processed data: {e}")
            
    async def _store_video_data(self, frame: VideoFrame, analysis: VideoAnalysis):
        """Store video data and analysis results."""
        try:
            # Store frame data
            frame_data = {
                "timestamp": frame.timestamp,
                "chainage": frame.chainage,
                "frame_number": frame.frame_number,
                "file_path": frame.file_path,
                "resolution": frame.resolution,
                "frame_rate": frame.frame_rate,
                "quality_score": frame.quality_score,
                "metadata": frame.metadata
            }
            
            await self.storage_manager.store_video_frame(frame_data)
            
            # Store analysis results
            analysis_data = {
                "timestamp": frame.timestamp,
                "chainage": frame.chainage,
                "frame_number": frame.frame_number,
                "track_visibility": analysis.track_visibility,
                "environmental_conditions": analysis.environmental_conditions,
                "anomaly_detections": analysis.anomaly_detections,
                "recording_quality": analysis.recording_quality,
                "recommendations": analysis.recommendations
            }
            
            await self.storage_manager.store_video_analysis(analysis_data)
            
        except Exception as e:
            self.logger.error(f"Error storing video data: {e}")
            
    async def get_video_summary(self, start_chainage: float = None, 
                              end_chainage: float = None) -> Dict[str, Any]:
        """Get summary of video recordings."""
        try:
            # Get frames from storage
            frames = await self.storage_manager.get_video_frames(
                start_chainage, end_chainage
            )
            
            if not frames:
                return {"message": "No video data available"}
                
            # Calculate statistics
            quality_scores = [f['quality_score'] for f in frames]
            track_visibilities = [f.get('track_visibility', 0.0) for f in frames]
            
            summary = {
                "total_frames": len(frames),
                "chainage_range": {
                    "start": min(f['chainage'] for f in frames),
                    "end": max(f['chainage'] for f in frames)
                },
                "quality_statistics": {
                    "mean_quality": np.mean(quality_scores),
                    "min_quality": np.min(quality_scores),
                    "max_quality": np.max(quality_scores)
                },
                "track_visibility_statistics": {
                    "mean_visibility": np.mean(track_visibilities),
                    "min_visibility": np.min(track_visibilities),
                    "max_visibility": np.max(track_visibilities)
                },
                "recording_quality_distribution": self._calculate_quality_distribution(frames)
            }
            
            return summary
            
        except Exception as e:
            self.logger.error(f"Error getting video summary: {e}")
            return {"error": str(e)}
            
    def _calculate_quality_distribution(self, frames: List[Dict]) -> Dict[str, int]:
        """Calculate recording quality distribution."""
        distribution = {
            "excellent": 0,
            "good": 0,
            "fair": 0,
            "poor": 0,
            "unacceptable": 0
        }
        
        for frame in frames:
            quality = frame.get('recording_quality', 'unknown')
            if quality in distribution:
                distribution[quality] += 1
                
        return distribution
        
    async def get_status(self) -> Dict[str, Any]:
        """Get subsystem status."""
        return {
            "running": self.is_running,
            "frame_count": self.frame_count,
            "last_frame": {
                "timestamp": self.last_frame.timestamp if self.last_frame else None,
                "chainage": self.last_frame.chainage if self.last_frame else None,
                "frame_number": self.last_frame.frame_number if self.last_frame else None,
                "quality": self.last_frame.quality_score if self.last_frame else None
            },
            "recording_session": self.recording_session
        }











