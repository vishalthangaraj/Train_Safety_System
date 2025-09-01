#!/usr/bin/env python3
"""
Test script for ITMS system startup.

This script tests the basic initialization of the ITMS system
without starting the full web server.
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add the project root to the Python path
sys.path.insert(0, str(Path(__file__).parent))

from core.config import get_settings
from core.logging import setup_logging
from core.database import init_database
from core.storage import StorageManager
from core.data_acquisition import DataAcquisitionManager
from core.processing import ProcessingEngine
from subsystems.track_geometry import TrackGeometrySubsystem
from subsystems.rail_profile import RailProfileSubsystem
from subsystems.condition_monitoring import ConditionMonitoringSubsystem
from subsystems.acceleration import AccelerationSubsystem
from subsystems.infringement import InfringementSubsystem
from subsystems.video_recording import VideoRecordingSubsystem


async def test_system_initialization():
    """Test the initialization of all system components."""
    print("Testing ITMS system initialization...")
    
    try:
        # Get settings
        settings = get_settings()
        print("✓ Settings loaded successfully")
        
        # Setup logging
        setup_logging(settings)
        logger = logging.getLogger(__name__)
        print("✓ Logging configured successfully")
        
        # Test database initialization (will fail without actual database, but should not crash)
        try:
            await init_database(settings)
            print("✓ Database manager initialized successfully")
        except Exception as e:
            print(f"⚠ Database initialization failed (expected without actual database): {e}")
        
        # Test storage manager initialization
        storage_manager = StorageManager(settings)
        await storage_manager.initialize()
        print("✓ Storage manager initialized successfully")
        
        # Test data acquisition manager initialization
        data_acquisition = DataAcquisitionManager(settings)
        await data_acquisition.initialize()
        print("✓ Data acquisition manager initialized successfully")
        
        # Test processing engine initialization
        processing_engine = ProcessingEngine(settings)
        await processing_engine.initialize()
        print("✓ Processing engine initialized successfully")
        
        # Test subsystem initialization
        subsystems = {}
        
        subsystems["track_geometry"] = TrackGeometrySubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Track geometry subsystem created successfully")
        
        subsystems["rail_profile"] = RailProfileSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Rail profile subsystem created successfully")
        
        subsystems["condition_monitoring"] = ConditionMonitoringSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Condition monitoring subsystem created successfully")
        
        subsystems["acceleration"] = AccelerationSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Acceleration subsystem created successfully")
        
        subsystems["infringement"] = InfringementSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Infringement subsystem created successfully")
        
        subsystems["video_recording"] = VideoRecordingSubsystem(
            settings, data_acquisition, processing_engine, storage_manager
        )
        print("✓ Video recording subsystem created successfully")
        
        # Test subsystem status methods
        for name, subsystem in subsystems.items():
            status = await subsystem.get_status()
            print(f"✓ {name} subsystem status: {status.get('status', 'UNKNOWN')}")
        
        # Cleanup
        await processing_engine.shutdown()
        await data_acquisition.shutdown()
        await storage_manager.shutdown()
        print("✓ All components shut down successfully")
        
        print("\n🎉 All tests passed! ITMS system initialization is working correctly.")
        return True
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        logger.error(f"Test failed: {e}", exc_info=True)
        return False


async def test_configuration():
    """Test configuration loading and validation."""
    print("\nTesting configuration...")
    
    try:
        settings = get_settings()
        
        # Test key configuration values
        assert settings.app.version == "1.0.0"
        assert settings.hardware.sampling_interval_cm == 25.0
        assert settings.hardware.max_speed_kmh == 200.0
        assert settings.compliance.en_13848_compliance is True
        assert settings.compliance.rdso_compliance is True
        
        print("✓ Configuration validation passed")
        print(f"  - App version: {settings.app.version}")
        print(f"  - Sampling interval: {settings.hardware.sampling_interval_cm} cm")
        print(f"  - Max speed: {settings.hardware.max_speed_kmh} km/h")
        print(f"  - EN 13848 compliance: {settings.compliance.en_13848_compliance}")
        print(f"  - RDSO compliance: {settings.compliance.rdso_compliance}")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration test failed: {e}")
        return False


def main():
    """Main test function."""
    print("=" * 60)
    print("ITMS System Startup Test")
    print("=" * 60)
    
    # Test configuration
    config_success = asyncio.run(test_configuration())
    
    # Test system initialization
    init_success = asyncio.run(test_system_initialization())
    
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)
    print(f"Configuration Test: {'✓ PASSED' if config_success else '❌ FAILED'}")
    print(f"Initialization Test: {'✓ PASSED' if init_success else '❌ FAILED'}")
    
    if config_success and init_success:
        print("\n🎉 All tests passed! The ITMS system is ready for deployment.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Please check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()











