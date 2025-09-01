"""
Storage Manager for ITMS system.

This module handles data storage, archival, and export functionality
for all ITMS subsystems with support for multiple formats.
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any
import sqlite3
import csv
import xml.etree.ElementTree as ET
from dataclasses import asdict

import pandas as pd
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from core.config import Settings


class StorageManager:
    """Main storage manager for ITMS system."""
    
    def __init__(self, settings: Settings):
        self.settings = settings
        self.logger = logging.getLogger(__name__)
        self.engine = None
        self.session_factory = None
        self.is_initialized = False
        
        # Create storage directories
        self._create_directories()
        
    def _create_directories(self):
        """Create necessary storage directories."""
        directories = [
            self.settings.storage.data_directory,
            self.settings.storage.video_directory,
            self.settings.storage.export_directory,
            "logs",
            "backups"
        ]
        
        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)
            
    async def initialize(self):
        """Initialize the storage manager."""
        try:
            # Create database engine
            database_url = self.settings.database.url.replace('postgresql://', 'postgresql+asyncpg://')
            self.engine = create_async_engine(database_url, echo=False)
            
            # Create session factory
            self.session_factory = sessionmaker(
                self.engine, class_=AsyncSession, expire_on_commit=False
            )
            
            # Initialize database tables
            await self._initialize_tables()
            
            self.is_initialized = True
            self.logger.info("Storage manager initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize storage manager: {e}")
            raise
            
    async def _initialize_tables(self):
        """Initialize database tables."""
        try:
            async with self.engine.begin() as conn:
                # Create tables for different data types
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS geometry_measurements (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        gauge DOUBLE PRECISION,
                        alignment DOUBLE PRECISION,
                        cross_level DOUBLE PRECISION,
                        unevenness DOUBLE PRECISION,
                        twist DOUBLE PRECISION,
                        left_height DOUBLE PRECISION,
                        right_height DOUBLE PRECISION,
                        quality_score DOUBLE PRECISION,
                        compliance_status JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS geometry_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        trend_analysis JSONB,
                        anomalies JSONB,
                        recommendations JSONB,
                        maintenance_priority VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS rail_profiles (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        rail_side VARCHAR(20),
                        profile_points JSONB,
                        wear_measurements JSONB,
                        surface_condition JSONB,
                        quality_score DOUBLE PRECISION,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS wear_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        rail_side VARCHAR(20),
                        wear_rate DOUBLE PRECISION,
                        wear_pattern VARCHAR(50),
                        recommendations JSONB,
                        replacement_priority VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS component_conditions (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        component_type VARCHAR(50),
                        condition_metrics JSONB,
                        defect_detections JSONB,
                        quality_score DOUBLE PRECISION,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS condition_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        component_type VARCHAR(50),
                        condition_rating VARCHAR(50),
                        deterioration_rate DOUBLE PRECISION,
                        recommendations JSONB,
                        replacement_priority VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS acceleration_measurements (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        vertical_acceleration DOUBLE PRECISION,
                        lateral_acceleration DOUBLE PRECISION,
                        longitudinal_acceleration DOUBLE PRECISION,
                        temperature DOUBLE PRECISION,
                        speed DOUBLE PRECISION,
                        quality_score DOUBLE PRECISION,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS ride_quality_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        ride_quality_rating VARCHAR(50),
                        comfort_index DOUBLE PRECISION,
                        vibration_levels JSONB,
                        recommendations JSONB,
                        safety_alerts JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS infringement_measurements (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        parameter VARCHAR(50),
                        measured_value DOUBLE PRECISION,
                        standard_value DOUBLE PRECISION,
                        deviation DOUBLE PRECISION,
                        mmd_limit DOUBLE PRECISION,
                        sod_limit DOUBLE PRECISION,
                        compliance_status VARCHAR(20),
                        quality_score DOUBLE PRECISION,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS infringement_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        parameter VARCHAR(50),
                        severity_level VARCHAR(50),
                        trend_analysis JSONB,
                        maintenance_priority VARCHAR(50),
                        safety_alerts JSONB,
                        corrective_actions JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS video_frames (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        frame_number INTEGER,
                        file_path VARCHAR(500),
                        resolution VARCHAR(50),
                        frame_rate DOUBLE PRECISION,
                        quality_score DOUBLE PRECISION,
                        metadata JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                await conn.execute(text("""
                    CREATE TABLE IF NOT EXISTS video_analysis (
                        id SERIAL PRIMARY KEY,
                        timestamp DOUBLE PRECISION NOT NULL,
                        chainage DOUBLE PRECISION NOT NULL,
                        frame_number INTEGER,
                        track_visibility DOUBLE PRECISION,
                        environmental_conditions JSONB,
                        anomaly_detections JSONB,
                        recording_quality VARCHAR(50),
                        recommendations JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """))
                
                # Create indexes for better performance
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_geometry_measurements_chainage 
                    ON geometry_measurements(chainage)
                """))
                
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_geometry_measurements_timestamp 
                    ON geometry_measurements(timestamp)
                """))
                
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_rail_profiles_chainage 
                    ON rail_profiles(chainage)
                """))
                
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_acceleration_measurements_chainage 
                    ON acceleration_measurements(chainage)
                """))
                
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_infringement_measurements_chainage 
                    ON infringement_measurements(chainage)
                """))
                
                await conn.execute(text("""
                    CREATE INDEX IF NOT EXISTS idx_video_frames_chainage 
                    ON video_frames(chainage)
                """))
                
        except Exception as e:
            self.logger.error(f"Error initializing database tables: {e}")
            raise
            
    # Geometry data storage methods
    async def store_geometry_measurement(self, data: Dict[str, Any]):
        """Store geometry measurement data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO geometry_measurements 
                    (timestamp, chainage, gauge, alignment, cross_level, unevenness, twist, 
                     left_height, right_height, quality_score, compliance_status)
                    VALUES (:timestamp, :chainage, :gauge, :alignment, :cross_level, :unevenness, 
                           :twist, :left_height, :right_height, :quality_score, :compliance_status)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing geometry measurement: {e}")
            
    async def store_geometry_analysis(self, data: Dict[str, Any]):
        """Store geometry analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO geometry_analysis 
                    (timestamp, chainage, trend_analysis, anomalies, recommendations, maintenance_priority)
                    VALUES (:timestamp, :chainage, :trend_analysis, :anomalies, :recommendations, :maintenance_priority)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing geometry analysis: {e}")
            
    async def get_geometry_measurements(self, start_chainage: float = None, 
                                      end_chainage: float = None) -> List[Dict]:
        """Get geometry measurements from storage."""
        try:
            query = "SELECT * FROM geometry_measurements"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting geometry measurements: {e}")
            return []
            
    # Rail profile data storage methods
    async def store_rail_profile(self, data: Dict[str, Any]):
        """Store rail profile data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO rail_profiles 
                    (timestamp, chainage, rail_side, profile_points, wear_measurements, 
                     surface_condition, quality_score)
                    VALUES (:timestamp, :chainage, :rail_side, :profile_points, :wear_measurements, 
                           :surface_condition, :quality_score)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing rail profile: {e}")
            
    async def store_wear_analysis(self, data: Dict[str, Any]):
        """Store wear analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO wear_analysis 
                    (timestamp, chainage, rail_side, wear_rate, wear_pattern, 
                     recommendations, replacement_priority)
                    VALUES (:timestamp, :chainage, :rail_side, :wear_rate, :wear_pattern, 
                           :recommendations, :replacement_priority)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing wear analysis: {e}")
            
    async def get_rail_profiles(self, start_chainage: float = None, 
                              end_chainage: float = None) -> List[Dict]:
        """Get rail profiles from storage."""
        try:
            query = "SELECT * FROM rail_profiles"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting rail profiles: {e}")
            return []
            
    # Component condition data storage methods
    async def store_component_condition(self, data: Dict[str, Any]):
        """Store component condition data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO component_conditions 
                    (timestamp, chainage, component_type, condition_metrics, defect_detections, quality_score)
                    VALUES (:timestamp, :chainage, :component_type, :condition_metrics, :defect_detections, :quality_score)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing component condition: {e}")
            
    async def store_condition_analysis(self, data: Dict[str, Any]):
        """Store condition analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO condition_analysis 
                    (timestamp, chainage, component_type, condition_rating, deterioration_rate, 
                     recommendations, replacement_priority)
                    VALUES (:timestamp, :chainage, :component_type, :condition_rating, :deterioration_rate, 
                           :recommendations, :replacement_priority)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing condition analysis: {e}")
            
    async def get_component_conditions(self, start_chainage: float = None, 
                                     end_chainage: float = None) -> List[Dict]:
        """Get component conditions from storage."""
        try:
            query = "SELECT * FROM component_conditions"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting component conditions: {e}")
            return []
            
    # Acceleration data storage methods
    async def store_acceleration_measurement(self, data: Dict[str, Any]):
        """Store acceleration measurement data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO acceleration_measurements 
                    (timestamp, chainage, vertical_acceleration, lateral_acceleration, 
                     longitudinal_acceleration, temperature, speed, quality_score)
                    VALUES (:timestamp, :chainage, :vertical_acceleration, :lateral_acceleration, 
                           :longitudinal_acceleration, :temperature, :speed, :quality_score)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing acceleration measurement: {e}")
            
    async def store_ride_quality_analysis(self, data: Dict[str, Any]):
        """Store ride quality analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO ride_quality_analysis 
                    (timestamp, chainage, ride_quality_rating, comfort_index, vibration_levels, 
                     recommendations, safety_alerts)
                    VALUES (:timestamp, :chainage, :ride_quality_rating, :comfort_index, :vibration_levels, 
                           :recommendations, :safety_alerts)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing ride quality analysis: {e}")
            
    async def get_acceleration_measurements(self, start_chainage: float = None, 
                                          end_chainage: float = None) -> List[Dict]:
        """Get acceleration measurements from storage."""
        try:
            query = "SELECT * FROM acceleration_measurements"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting acceleration measurements: {e}")
            return []
            
    # Infringement data storage methods
    async def store_infringement_measurement(self, data: Dict[str, Any]):
        """Store infringement measurement data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO infringement_measurements 
                    (timestamp, chainage, parameter, measured_value, standard_value, deviation, 
                     mmd_limit, sod_limit, compliance_status, quality_score)
                    VALUES (:timestamp, :chainage, :parameter, :measured_value, :standard_value, :deviation, 
                           :mmd_limit, :sod_limit, :compliance_status, :quality_score)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing infringement measurement: {e}")
            
    async def store_infringement_analysis(self, data: Dict[str, Any]):
        """Store infringement analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO infringement_analysis 
                    (timestamp, chainage, parameter, severity_level, trend_analysis, 
                     maintenance_priority, safety_alerts, corrective_actions)
                    VALUES (:timestamp, :chainage, :parameter, :severity_level, :trend_analysis, 
                           :maintenance_priority, :safety_alerts, :corrective_actions)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing infringement analysis: {e}")
            
    async def get_infringement_measurements(self, start_chainage: float = None, 
                                          end_chainage: float = None) -> List[Dict]:
        """Get infringement measurements from storage."""
        try:
            query = "SELECT * FROM infringement_measurements"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting infringement measurements: {e}")
            return []
            
    # Video data storage methods
    async def store_video_frame(self, data: Dict[str, Any]):
        """Store video frame data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO video_frames 
                    (timestamp, chainage, frame_number, file_path, resolution, frame_rate, 
                     quality_score, metadata)
                    VALUES (:timestamp, :chainage, :frame_number, :file_path, :resolution, :frame_rate, 
                           :quality_score, :metadata)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing video frame: {e}")
            
    async def store_video_analysis(self, data: Dict[str, Any]):
        """Store video analysis data."""
        try:
            async with self.session_factory() as session:
                await session.execute(text("""
                    INSERT INTO video_analysis 
                    (timestamp, chainage, frame_number, track_visibility, environmental_conditions, 
                     anomaly_detections, recording_quality, recommendations)
                    VALUES (:timestamp, :chainage, :frame_number, :track_visibility, :environmental_conditions, 
                           :anomaly_detections, :recording_quality, :recommendations)
                """), data)
                await session.commit()
                
        except Exception as e:
            self.logger.error(f"Error storing video analysis: {e}")
            
    async def get_video_frames(self, start_chainage: float = None, 
                             end_chainage: float = None) -> List[Dict]:
        """Get video frames from storage."""
        try:
            query = "SELECT * FROM video_frames"
            params = {}
            
            if start_chainage is not None and end_chainage is not None:
                query += " WHERE chainage BETWEEN :start_chainage AND :end_chainage"
                params['start_chainage'] = start_chainage
                params['end_chainage'] = end_chainage
            elif start_chainage is not None:
                query += " WHERE chainage >= :start_chainage"
                params['start_chainage'] = start_chainage
            elif end_chainage is not None:
                query += " WHERE chainage <= :end_chainage"
                params['end_chainage'] = end_chainage
                
            query += " ORDER BY chainage"
            
            async with self.session_factory() as session:
                result = await session.execute(text(query), params)
                rows = result.fetchall()
                
                return [dict(row._mapping) for row in rows]
                
        except Exception as e:
            self.logger.error(f"Error getting video frames: {e}")
            return []
            
    # Data export methods
    async def export_data_csv(self, data_type: str, start_chainage: float = None, 
                            end_chainage: float = None) -> str:
        """Export data to CSV format."""
        try:
            # Get data based on type
            if data_type == "geometry":
                data = await self.get_geometry_measurements(start_chainage, end_chainage)
            elif data_type == "rail_profiles":
                data = await self.get_rail_profiles(start_chainage, end_chainage)
            elif data_type == "acceleration":
                data = await self.get_acceleration_measurements(start_chainage, end_chainage)
            elif data_type == "infringement":
                data = await self.get_infringement_measurements(start_chainage, end_chainage)
            elif data_type == "video":
                data = await self.get_video_frames(start_chainage, end_chainage)
            else:
                raise ValueError(f"Unknown data type: {data_type}")
                
            if not data:
                return ""
                
            # Create CSV file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{data_type}_data_{timestamp}.csv"
            filepath = Path(self.settings.storage.export_directory) / filename
            
            # Write CSV
            with open(filepath, 'w', newline='') as csvfile:
                if data:
                    fieldnames = data[0].keys()
                    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                    writer.writeheader()
                    writer.writerows(data)
                    
            return str(filepath)
            
        except Exception as e:
            self.logger.error(f"Error exporting data to CSV: {e}")
            return ""
            
    async def export_data_xml(self, data_type: str, start_chainage: float = None, 
                            end_chainage: float = None) -> str:
        """Export data to XML format."""
        try:
            # Get data based on type
            if data_type == "geometry":
                data = await self.get_geometry_measurements(start_chainage, end_chainage)
            elif data_type == "rail_profiles":
                data = await self.get_rail_profiles(start_chainage, end_chainage)
            elif data_type == "acceleration":
                data = await self.get_acceleration_measurements(start_chainage, end_chainage)
            elif data_type == "infringement":
                data = await self.get_infringement_measurements(start_chainage, end_chainage)
            elif data_type == "video":
                data = await self.get_video_frames(start_chainage, end_chainage)
            else:
                raise ValueError(f"Unknown data type: {data_type}")
                
            if not data:
                return ""
                
            # Create XML file
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{data_type}_data_{timestamp}.xml"
            filepath = Path(self.settings.storage.export_directory) / filename
            
            # Create XML structure
            root = ET.Element("ITMSData")
            root.set("data_type", data_type)
            root.set("export_timestamp", timestamp)
            
            if start_chainage is not None:
                root.set("start_chainage", str(start_chainage))
            if end_chainage is not None:
                root.set("end_chainage", str(end_chainage))
                
            # Add data records
            for record in data:
                record_elem = ET.SubElement(root, "record")
                for key, value in record.items():
                    if value is not None:
                        field_elem = ET.SubElement(record_elem, key)
                        if isinstance(value, (dict, list)):
                            field_elem.text = json.dumps(value)
                        else:
                            field_elem.text = str(value)
                            
            # Write XML file
            tree = ET.ElementTree(root)
            tree.write(filepath, encoding='utf-8', xml_declaration=True)
            
            return str(filepath)
            
        except Exception as e:
            self.logger.error(f"Error exporting data to XML: {e}")
            return ""
            
    async def cleanup_old_data(self):
        """Clean up old data based on retention settings."""
        try:
            # Calculate cutoff dates
            data_cutoff = datetime.now() - timedelta(days=self.settings.storage.data_retention_days)
            video_cutoff = datetime.now() - timedelta(days=self.settings.storage.video_retention_days)
            
            # Clean up old data
            async with self.session_factory() as session:
                # Clean geometry data
                await session.execute(text("""
                    DELETE FROM geometry_measurements 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                await session.execute(text("""
                    DELETE FROM geometry_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                # Clean rail profile data
                await session.execute(text("""
                    DELETE FROM rail_profiles 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                await session.execute(text("""
                    DELETE FROM wear_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                # Clean component condition data
                await session.execute(text("""
                    DELETE FROM component_conditions 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                await session.execute(text("""
                    DELETE FROM condition_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                # Clean acceleration data
                await session.execute(text("""
                    DELETE FROM acceleration_measurements 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                await session.execute(text("""
                    DELETE FROM ride_quality_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                # Clean infringement data
                await session.execute(text("""
                    DELETE FROM infringement_measurements 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                await session.execute(text("""
                    DELETE FROM infringement_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": data_cutoff})
                
                # Clean video data
                await session.execute(text("""
                    DELETE FROM video_frames 
                    WHERE created_at < :cutoff
                """), {"cutoff": video_cutoff})
                
                await session.execute(text("""
                    DELETE FROM video_analysis 
                    WHERE created_at < :cutoff
                """), {"cutoff": video_cutoff})
                
                await session.commit()
                
            self.logger.info("Old data cleanup completed")
            
        except Exception as e:
            self.logger.error(f"Error cleaning up old data: {e}")
            
    async def shutdown(self):
        """Shutdown the storage manager."""
        try:
            if self.engine:
                await self.engine.dispose()
            self.logger.info("Storage manager shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Error shutting down storage manager: {e}")











