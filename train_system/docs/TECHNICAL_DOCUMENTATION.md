# ITMS - Indigenous Track Monitoring System
## Technical Documentation

### Table of Contents
1. [System Overview](#system-overview)
2. [Architecture](#architecture)
3. [Technical Specifications](#technical-specifications)
4. [Installation & Setup](#installation--setup)
5. [Configuration](#configuration)
6. [API Documentation](#api-documentation)
7. [Subsystem Details](#subsystem-details)
8. [Data Flow](#data-flow)
9. [Compliance Standards](#compliance-standards)
10. [Testing](#testing)
11. [Deployment](#deployment)
12. [Maintenance](#maintenance)

---

## System Overview

The Indigenous Contactless Integrated Track Monitoring System (ITMS) is a comprehensive software solution designed for Indian Railways to monitor track geometry, rail profiles, component conditions, and other critical parameters in real-time. The system fully complies with RDSO Specification TM/IM/448, Rev. 1: 2023 and EN 13848 standards.

### Key Features
- **Real-time Data Acquisition**: 25cm sampling interval at speeds up to 200 km/h
- **Multi-subsystem Architecture**: Modular design for easy maintenance and upgrades
- **Compliance Monitoring**: Automated checking against EN 13848 and RDSO standards
- **Data Export**: Support for CSV, XML, JPEG, and AVI formats
- **Web-based Interface**: REST API for system control and data access
- **Comprehensive Logging**: Detailed logging for troubleshooting and audit trails

---

## Architecture

### High-Level Architecture
```
┌─────────────────────────────────────────────────────────────┐
│                    ITMS System                              │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Web API   │  │   Storage   │  │   Logging   │        │
│  │   Layer     │  │   Manager   │  │   System    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│                    Core Processing Layer                    │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Data      │  │ Processing  │  │ Database    │        │
│  │Acquisition  │  │  Engine     │  │  Manager    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│                    Subsystem Layer                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Track     │  │    Rail     │  │ Condition   │        │
│  │ Geometry    │  │   Profile   │  │ Monitoring  │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │Acceleration │  │Infringement │  │   Video     │        │
│  │ Monitoring  │  │ Monitoring  │  │ Recording   │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│                    Hardware Interface Layer                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Laser     │  │Accelerometer│  │  Encoder    │        │
│  │  Sensors    │  │  Sensors    │  │  Sensors    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

### Component Details

#### 1. Core Layer
- **Data Acquisition Manager**: Handles real-time sensor data collection
- **Processing Engine**: Performs data filtering, analysis, and compliance checking
- **Storage Manager**: Manages data persistence and export functionality
- **Database Manager**: Handles database connections and operations

#### 2. Subsystem Layer
- **Track Geometry Subsystem**: Monitors gauge, alignment, cross-level, etc.
- **Rail Profile Subsystem**: Analyzes rail wear and profile measurements
- **Condition Monitoring Subsystem**: Monitors track component conditions
- **Acceleration Subsystem**: Measures ride quality and vibration
- **Infringement Subsystem**: Checks compliance against MMD/SOD limits
- **Video Recording Subsystem**: Manages synchronized video recording

#### 3. API Layer
- **REST API**: Provides system control and data access endpoints
- **Web Interface**: User-friendly web-based control interface

---

## Technical Specifications

### Performance Requirements
- **Sampling Interval**: 25 cm (as per RDSO specifications)
- **Maximum Speed**: 200 km/h
- **Real-time Processing**: < 100ms latency for critical measurements
- **Data Storage**: Support for terabytes of measurement data
- **Concurrent Users**: Support for multiple simultaneous API connections

### Hardware Requirements
- **CPU**: Multi-core processor (4+ cores recommended)
- **RAM**: 16GB minimum, 32GB recommended
- **Storage**: SSD storage for database and video files
- **Network**: Gigabit Ethernet for data transmission
- **Sensors**: Laser sensors, accelerometers, encoders, cameras

### Software Requirements
- **Operating System**: Linux (Ubuntu 20.04+ recommended)
- **Python**: 3.8+
- **Database**: PostgreSQL 12+
- **Redis**: 6.0+ (for caching and task queue)

---

## Installation & Setup

### Prerequisites
```bash
# Update system packages
sudo apt update && sudo apt upgrade -y

# Install Python 3.8+
sudo apt install python3.8 python3.8-venv python3.8-dev

# Install PostgreSQL
sudo apt install postgresql postgresql-contrib

# Install Redis
sudo apt install redis-server

# Install system dependencies
sudo apt install build-essential libpq-dev
```

### Installation Steps
```bash
# Clone the repository
git clone <repository-url>
cd train_system

# Create virtual environment
python3.8 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your configuration

# Initialize database
python -c "from core.database import init_database; from core.config import get_settings; import asyncio; asyncio.run(init_database(get_settings()))"

# Run tests
python test_startup.py
```

### Environment Configuration
Create a `.env` file with the following variables:
```env
# Database Configuration
DATABASE_URL=postgresql://username:password@localhost:5432/itms_db

# Redis Configuration
REDIS_URL=redis://localhost:6379

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Hardware Configuration
LASER_SENSOR_PORT=/dev/ttyUSB0
ACCELEROMETER_PORT=/dev/ttyUSB1
ENCODER_PORT=/dev/ttyUSB2

# Logging Configuration
LOG_LEVEL=INFO
LOG_CONSOLE_LEVEL=INFO
LOG_FILE_LEVEL=DEBUG
```

---

## Configuration

### Configuration Classes

#### AppSettings
```python
class AppSettings(BaseSettings):
    name: str = "ITMS"
    version: str = "1.0.0"
    environment: str = "production"
    debug: bool = False
```

#### HardwareSettings
```python
class HardwareSettings(BaseSettings):
    sampling_interval_cm: float = 25.0  # RDSO requirement
    max_speed_kmh: float = 200.0
    laser_sensor_port: str = "/dev/ttyUSB0"
    accelerometer_port: str = "/dev/ttyUSB1"
    encoder_port: str = "/dev/ttyUSB2"
    camera_device: str = "/dev/video0"
```

#### ComplianceSettings
```python
class ComplianceSettings(BaseSettings):
    en_13848_compliance: bool = True
    rdso_compliance: bool = True
    mmd_limits: Dict[str, float] = {
        "gauge": 10.0,
        "alignment": 10.0,
        "cross_level": 15.0,
        "twist": 8.0
    }
    sod_limits: Dict[str, float] = {
        "gauge": 5.0,
        "alignment": 5.0,
        "cross_level": 10.0,
        "twist": 5.0
    }
```

---

## API Documentation

### Base URL
```
http://localhost:8000/api/v1
```

### Authentication
Currently, the API does not require authentication. For production deployment, implement proper authentication mechanisms.

### Endpoints

#### System Control
- `GET /status` - Get overall system status
- `POST /control` - Control system operation (start/stop/restart)
- `GET /health` - Health check endpoint

#### Subsystem Status
- `GET /subsystems/{subsystem_name}/status` - Get specific subsystem status

#### Data Access
- `GET /data/geometry` - Get track geometry data
- `GET /data/rail_profiles` - Get rail profile data
- `GET /data/acceleration` - Get acceleration data
- `GET /data/infringement` - Get infringement data

#### Data Export
- `POST /export` - Export data in CSV/XML format
- `GET /export/{file_path}` - Download exported file

#### Compliance
- `GET /compliance/check/{parameter}` - Check compliance for specific parameter

#### Configuration
- `GET /config` - Get system configuration

### Example API Usage

#### Start System
```bash
curl -X POST "http://localhost:8000/api/v1/control" \
  -H "Content-Type: application/json" \
  -d '{"action": "start"}'
```

#### Get System Status
```bash
curl "http://localhost:8000/api/v1/status"
```

#### Export Geometry Data
```bash
curl -X POST "http://localhost:8000/api/v1/export" \
  -H "Content-Type: application/json" \
  -d '{
    "data_type": "geometry",
    "format": "CSV",
    "start_chainage": 0.0,
    "end_chainage": 1000.0
  }'
```

---

## Subsystem Details

### 1. Track Geometry Subsystem

**Purpose**: Monitor track geometry parameters including gauge, alignment, cross-level, unevenness, and twist.

**Key Features**:
- Real-time geometry measurement processing
- Compliance checking against EN 13848 standards
- Trend analysis and anomaly detection
- Maintenance priority assessment

**Data Structure**:
```python
@dataclass
class GeometryMeasurement:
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
```

### 2. Rail Profile Subsystem

**Purpose**: Analyze rail profiles and wear patterns for both left and right rails.

**Key Features**:
- Rail profile point extraction
- Wear measurement calculation
- Surface condition analysis
- Replacement priority assessment

**Data Structure**:
```python
@dataclass
class RailProfile:
    timestamp: float
    chainage: float
    rail_side: str  # "left" or "right"
    profile_points: List[Tuple[float, float]]
    wear_measurements: Dict[str, float]
    surface_condition: Dict[str, float]
    quality_score: float
```

### 3. Condition Monitoring Subsystem

**Purpose**: Monitor the condition of track components including rails, fastenings, ballast, and sleepers.

**Key Features**:
- Component condition assessment
- Defect detection and classification
- Deterioration rate calculation
- Maintenance scheduling recommendations

### 4. Acceleration Subsystem

**Purpose**: Measure ride quality and vibration levels for passenger comfort assessment.

**Key Features**:
- Vertical, lateral, and longitudinal acceleration measurement
- Ride quality rating calculation
- Comfort index computation
- Safety alert generation

### 5. Infringement Subsystem

**Purpose**: Check compliance against MMD (Maintenance Management Decision) and SOD (Speed of Decision) limits.

**Key Features**:
- Real-time compliance checking
- Severity level assessment
- Trend analysis
- Corrective action recommendations

### 6. Video Recording Subsystem

**Purpose**: Manage synchronized video recording for visual inspection and documentation.

**Key Features**:
- Frame-by-frame video recording
- Track visibility assessment
- Environmental condition monitoring
- Anomaly detection in video feeds

---

## Data Flow

### 1. Data Acquisition Flow
```
Sensors → Data Acquisition Manager → Processing Engine → Subsystems → Storage
```

### 2. Processing Flow
```
Raw Data → Filtering → Analysis → Compliance Check → Storage → API
```

### 3. Real-time Processing
- Sensor data is acquired at 25cm intervals
- Data is immediately processed and analyzed
- Compliance checks are performed in real-time
- Results are stored and made available via API

### 4. Data Storage
- **Database**: PostgreSQL for structured data
- **File System**: For video files and exports
- **Cache**: Redis for frequently accessed data

---

## Compliance Standards

### EN 13848 Standards
The system implements EN 13848 Part 1 & 2 standards for track geometry measurement:

- **Gauge**: Standard 1676mm ± tolerances
- **Alignment**: Lateral alignment measurement
- **Cross-level**: Vertical alignment between rails
- **Twist**: Rate of change of cross-level
- **Unevenness**: Vertical track irregularities

### RDSO TM/IM/448, Rev. 1: 2023
Compliance with Indian Railways specifications:

- **Sampling Interval**: 25cm mandatory
- **Speed Range**: 0-200 km/h
- **Accuracy Requirements**: As specified in the standard
- **Data Formats**: Standardized output formats

### MMD/SOD Limits
- **MMD (Maintenance Management Decision)**: Limits requiring maintenance planning
- **SOD (Speed of Decision)**: Limits requiring immediate action

---

## Testing

### Unit Testing
```bash
# Run unit tests
python -m pytest tests/unit/

# Run with coverage
python -m pytest tests/unit/ --cov=core --cov=subsystems
```

### Integration Testing
```bash
# Run integration tests
python -m pytest tests/integration/

# Test API endpoints
python -m pytest tests/api/
```

### System Testing
```bash
# Run system startup test
python test_startup.py

# Test full system initialization
python -m pytest tests/system/
```

### Performance Testing
```bash
# Test data processing performance
python tests/performance/test_processing.py

# Test API response times
python tests/performance/test_api.py
```

---

## Deployment

### Production Deployment

#### 1. System Requirements
- **Operating System**: Ubuntu 20.04 LTS
- **Hardware**: As specified in technical requirements
- **Network**: Stable internet connection for updates

#### 2. Installation
```bash
# Install system dependencies
sudo apt update
sudo apt install python3.8 python3.8-venv postgresql redis-server nginx

# Clone and setup application
git clone <repository-url>
cd train_system
python3.8 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup database
sudo -u postgres createdb itms_db
sudo -u postgres createuser itms_user
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE itms_db TO itms_user;"

# Configure environment
cp .env.example .env
# Edit .env with production settings
```

#### 3. Service Configuration
Create systemd service file `/etc/systemd/system/itms.service`:
```ini
[Unit]
Description=ITMS Track Monitoring System
After=network.target postgresql.service redis.service

[Service]
Type=simple
User=itms
WorkingDirectory=/opt/itms
Environment=PATH=/opt/itms/venv/bin
ExecStart=/opt/itms/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

#### 4. Nginx Configuration
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

#### 5. Start Services
```bash
# Enable and start services
sudo systemctl enable itms
sudo systemctl start itms
sudo systemctl enable nginx
sudo systemctl start nginx
```

### Docker Deployment
```bash
# Build Docker image
docker build -t itms .

# Run with Docker Compose
docker-compose up -d
```

---

## Maintenance

### Regular Maintenance Tasks

#### 1. Database Maintenance
```bash
# Backup database
pg_dump itms_db > backup_$(date +%Y%m%d).sql

# Clean old data
python -c "from core.storage import StorageManager; from core.config import get_settings; import asyncio; asyncio.run(StorageManager(get_settings()).cleanup_old_data())"
```

#### 2. Log Management
```bash
# Clean old logs
python -c "from core.logging import cleanup_old_logs; cleanup_old_logs(30)"
```

#### 3. System Monitoring
- Monitor disk space usage
- Check database performance
- Monitor API response times
- Review error logs regularly

### Troubleshooting

#### Common Issues

1. **Database Connection Errors**
   - Check PostgreSQL service status
   - Verify database credentials in .env
   - Check network connectivity

2. **Sensor Communication Issues**
   - Verify sensor connections
   - Check serial port permissions
   - Review sensor calibration

3. **Performance Issues**
   - Monitor system resources
   - Check database query performance
   - Review log files for errors

#### Log Analysis
```bash
# View recent logs
tail -f logs/itms_$(date +%Y%m%d).log

# Search for errors
grep -i error logs/itms_*.log

# Check subsystem status
curl http://localhost:8000/api/v1/status
```

### Updates and Upgrades

#### 1. Application Updates
```bash
# Backup current installation
cp -r /opt/itms /opt/itms_backup_$(date +%Y%m%d)

# Update code
cd /opt/itms
git pull origin main

# Update dependencies
source venv/bin/activate
pip install -r requirements.txt

# Restart service
sudo systemctl restart itms
```

#### 2. Database Migrations
```bash
# Run database migrations
python -c "from core.database import run_migrations; import asyncio; asyncio.run(run_migrations())"
```

---

## Security Considerations

### Network Security
- Use HTTPS in production
- Implement proper firewall rules
- Restrict access to sensitive endpoints
- Use VPN for remote access

### Data Security
- Encrypt sensitive configuration data
- Implement proper backup encryption
- Use secure database connections
- Regular security audits

### Access Control
- Implement user authentication
- Role-based access control
- Audit logging for all operations
- Regular access reviews

---

## Performance Optimization

### Database Optimization
- Regular database maintenance
- Proper indexing strategies
- Query optimization
- Connection pooling

### Application Optimization
- Async processing for I/O operations
- Efficient data structures
- Memory management
- Caching strategies

### Hardware Optimization
- SSD storage for database
- Sufficient RAM for caching
- Network optimization
- Regular hardware maintenance

---

## Future Enhancements

### Planned Features
1. **Machine Learning Integration**: Predictive maintenance using ML models
2. **Mobile Application**: Mobile app for field operations
3. **Advanced Analytics**: Enhanced data visualization and reporting
4. **Integration APIs**: Integration with other railway systems
5. **Cloud Deployment**: Cloud-based deployment options

### Scalability Improvements
1. **Microservices Architecture**: Break down into microservices
2. **Load Balancing**: Implement load balancing for high availability
3. **Distributed Processing**: Distributed data processing capabilities
4. **Real-time Streaming**: Real-time data streaming capabilities

---

## Support and Contact

### Technical Support
- **Documentation**: This technical documentation
- **API Documentation**: Available at `/docs` when system is running
- **Logs**: Check log files for detailed error information
- **Testing**: Use provided test scripts for validation

### Contact Information
- **Development Team**: [Contact Information]
- **Support Email**: [Support Email]
- **Issue Tracking**: [Issue Tracker URL]

---

## Appendix

### A. Configuration Reference
Complete configuration options and their descriptions.

### B. API Reference
Detailed API endpoint documentation with examples.

### C. Database Schema
Complete database schema documentation.

### D. Troubleshooting Guide
Common issues and their solutions.

### E. Performance Benchmarks
System performance benchmarks and optimization guidelines.











