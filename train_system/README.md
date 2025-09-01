# Indigenous Contactless Integrated Track Monitoring System (ITMS)

## Project Overview

This project implements a comprehensive, indigenous Integrated Track Monitoring System for Indian Railways that fully complies with RDSO Specification TM/IM/448, Rev. 1: 2023 and EN 13848 standards.

## Key Features

- **Track Geometry Measurement**: Gauge, alignment, unevenness, twist, cross level, curve analysis
- **Rail Profile & Wear Measurement**: Full rail profile analysis and wear detection
- **Condition Monitoring**: Track components monitoring (rail surface, fastenings, ballast, sleepers)
- **Acceleration Measurement**: Vertical & lateral acceleration monitoring
- **Infringement Measurement**: MMD/SOD compliance checking
- **Video Recording**: Synchronized rear window video recording
- **Real-time Processing**: Onboard server with real-time data filtering and analysis
- **Chainage Mapping**: Precise location tracking via axle encoder

## Technical Specifications

- **Maximum Speed**: 200 km/h
- **Sampling Rate**: 25 cm intervals
- **Accuracy**: Compliant with EN 13848 Part 2 & RDSO TM/IM/448, Rev. 1: 2023
- **Data Formats**: CSV, XML, JPEG, AVI export capabilities
- **Real-time Processing**: Required for all subsystems

## System Architecture

```
ITMS/
├── core/                    # Core system modules
│   ├── data_acquisition/    # Sensor data acquisition
│   ├── processing/         # Real-time data processing
│   ├── analysis/           # Track analysis algorithms
│   └── storage/            # Data storage and archival
├── subsystems/             # Individual monitoring subsystems
│   ├── track_geometry/     # Track geometry measurement
│   ├── rail_profile/       # Rail profile and wear
│   ├── condition_monitoring/ # Track components
│   ├── acceleration/       # Acceleration measurement
│   ├── infringement/       # MMD/SOD compliance
│   └── video_recording/    # Video recording system
├── api/                    # REST API for system control
├── web_interface/          # Web-based user interface
├── database/               # Database schemas and migrations
├── config/                 # Configuration files
├── tests/                  # Unit and integration tests
├── docs/                   # Documentation
└── deployment/             # Deployment scripts
```

## Installation & Setup

### Prerequisites

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- Node.js 16+ (for web interface)
- Docker (optional)

### Quick Start

1. Clone the repository
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Set up the database:
   ```bash
   python manage.py migrate
   ```
4. Start the system:
   ```bash
   python main.py
   ```

## Standards Compliance

- **RDSO TM/IM/448, Rev. 1: 2023**: Full compliance with Indian Railways specifications
- **EN 13848 Part 1 & 2**: European standards for track geometry measurement
- **Modular Design**: Easy maintenance and upgradability
- **Indigenous Development**: Complete control over source code and customization

## License

This project is developed for Indian Railways under the Ministry of Railways initiative for technological independence in railway infrastructure monitoring.











