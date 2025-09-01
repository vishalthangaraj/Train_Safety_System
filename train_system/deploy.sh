#!/bin/bash

# ITMS - Indigenous Track Monitoring System
# Deployment Script

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="ITMS"
PROJECT_DIR="/opt/itms"
SERVICE_USER="itms"
SERVICE_NAME="itms"
PYTHON_VERSION="3.8"
DATABASE_NAME="itms_db"
DATABASE_USER="itms_user"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        print_error "This script must be run as root"
        exit 1
    fi
}

# Function to check system requirements
check_system_requirements() {
    print_status "Checking system requirements..."
    
    # Check OS
    if [[ ! -f /etc/os-release ]]; then
        print_error "Cannot determine operating system"
        exit 1
    fi
    
    source /etc/os-release
    if [[ "$ID" != "ubuntu" && "$ID" != "debian" ]]; then
        print_warning "This script is designed for Ubuntu/Debian systems"
        read -p "Continue anyway? (y/N): " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            exit 1
        fi
    fi
    
    # Check Python version
    if ! command -v python3.8 &> /dev/null; then
        print_error "Python 3.8 is required but not installed"
        exit 1
    fi
    
    print_success "System requirements check passed"
}

# Function to install system dependencies
install_system_dependencies() {
    print_status "Installing system dependencies..."
    
    apt update
    
    # Install Python and development tools
    apt install -y python3.8 python3.8-venv python3.8-dev python3-pip
    
    # Install PostgreSQL
    apt install -y postgresql postgresql-contrib
    
    # Install Redis
    apt install -y redis-server
    
    # Install other dependencies
    apt install -y build-essential libpq-dev nginx curl git
    
    print_success "System dependencies installed"
}

# Function to create service user
create_service_user() {
    print_status "Creating service user..."
    
    if id "$SERVICE_USER" &>/dev/null; then
        print_warning "User $SERVICE_USER already exists"
    else
        useradd -r -s /bin/bash -d $PROJECT_DIR $SERVICE_USER
        print_success "Service user created"
    fi
}

# Function to setup PostgreSQL
setup_postgresql() {
    print_status "Setting up PostgreSQL..."
    
    # Start PostgreSQL service
    systemctl start postgresql
    systemctl enable postgresql
    
    # Create database and user
    sudo -u postgres psql -c "CREATE USER $DATABASE_USER WITH PASSWORD 'itms_password';" || true
    sudo -u postgres psql -c "CREATE DATABASE $DATABASE_NAME OWNER $DATABASE_USER;" || true
    sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE $DATABASE_NAME TO $DATABASE_USER;" || true
    
    print_success "PostgreSQL setup completed"
}

# Function to setup Redis
setup_redis() {
    print_status "Setting up Redis..."
    
    # Start Redis service
    systemctl start redis-server
    systemctl enable redis-server
    
    print_success "Redis setup completed"
}

# Function to deploy application
deploy_application() {
    print_status "Deploying application..."
    
    # Create project directory
    mkdir -p $PROJECT_DIR
    chown $SERVICE_USER:$SERVICE_USER $PROJECT_DIR
    
    # Copy application files
    if [[ -d "core" && -d "subsystems" ]]; then
        cp -r * $PROJECT_DIR/
    else
        print_error "Application files not found in current directory"
        exit 1
    fi
    
    # Set ownership
    chown -R $SERVICE_USER:$SERVICE_USER $PROJECT_DIR
    
    # Create virtual environment
    sudo -u $SERVICE_USER python3.8 -m venv $PROJECT_DIR/venv
    
    # Install Python dependencies
    sudo -u $SERVICE_USER $PROJECT_DIR/venv/bin/pip install --upgrade pip
    sudo -u $SERVICE_USER $PROJECT_DIR/venv/bin/pip install -r $PROJECT_DIR/requirements.txt
    
    print_success "Application deployed"
}

# Function to create environment file
create_environment_file() {
    print_status "Creating environment configuration..."
    
    cat > $PROJECT_DIR/.env << EOF
# Database Configuration
DATABASE_URL=postgresql://$DATABASE_USER:itms_password@localhost:5432/$DATABASE_NAME

# Redis Configuration
REDIS_URL=redis://localhost:6379

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000

# Hardware Configuration
LASER_SENSOR_PORT=/dev/ttyUSB0
ACCELEROMETER_PORT=/dev/ttyUSB1
ENCODER_PORT=/dev/ttyUSB2
CAMERA_DEVICE=/dev/video0

# Logging Configuration
LOG_LEVEL=INFO
LOG_CONSOLE_LEVEL=INFO
LOG_FILE_LEVEL=DEBUG

# Storage Configuration
DATA_DIRECTORY=/opt/itms/data
VIDEO_DIRECTORY=/opt/itms/video
EXPORT_DIRECTORY=/opt/itms/exports
DATA_RETENTION_DAYS=365
VIDEO_RETENTION_DAYS=30

# Compliance Configuration
EN_13848_COMPLIANCE=true
RDSO_COMPLIANCE=true
MMD_LIMITS={"gauge": 10.0, "alignment": 10.0, "cross_level": 15.0, "twist": 8.0}
SOD_LIMITS={"gauge": 5.0, "alignment": 5.0, "cross_level": 10.0, "twist": 5.0}
EOF
    
    chown $SERVICE_USER:$SERVICE_USER $PROJECT_DIR/.env
    print_success "Environment configuration created"
}

# Function to create systemd service
create_systemd_service() {
    print_status "Creating systemd service..."
    
    cat > /etc/systemd/system/$SERVICE_NAME.service << EOF
[Unit]
Description=ITMS Track Monitoring System
After=network.target postgresql.service redis.service
Wants=postgresql.service redis.service

[Service]
Type=simple
User=$SERVICE_USER
Group=$SERVICE_USER
WorkingDirectory=$PROJECT_DIR
Environment=PATH=$PROJECT_DIR/venv/bin
ExecStart=$PROJECT_DIR/venv/bin/python main.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF
    
    # Reload systemd and enable service
    systemctl daemon-reload
    systemctl enable $SERVICE_NAME
    
    print_success "Systemd service created"
}

# Function to setup Nginx
setup_nginx() {
    print_status "Setting up Nginx..."
    
    cat > /etc/nginx/sites-available/$SERVICE_NAME << EOF
server {
    listen 80;
    server_name _;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
    }

    location /static/ {
        alias $PROJECT_DIR/web_interface/static/;
    }

    location /exports/ {
        alias $PROJECT_DIR/exports/;
        autoindex on;
    }
}
EOF
    
    # Enable site
    ln -sf /etc/nginx/sites-available/$SERVICE_NAME /etc/nginx/sites-enabled/
    
    # Remove default site
    rm -f /etc/nginx/sites-enabled/default
    
    # Test configuration
    nginx -t
    
    # Start Nginx
    systemctl start nginx
    systemctl enable nginx
    
    print_success "Nginx setup completed"
}

# Function to create directories
create_directories() {
    print_status "Creating necessary directories..."
    
    mkdir -p $PROJECT_DIR/{data,video,exports,logs}
    chown -R $SERVICE_USER:$SERVICE_USER $PROJECT_DIR
    
    print_success "Directories created"
}

# Function to test installation
test_installation() {
    print_status "Testing installation..."
    
    # Test Python environment
    if sudo -u $SERVICE_USER $PROJECT_DIR/venv/bin/python test_startup.py; then
        print_success "Application test passed"
    else
        print_warning "Application test failed - check logs for details"
    fi
    
    # Test database connection
    if sudo -u postgres psql -d $DATABASE_NAME -c "SELECT 1;" > /dev/null 2>&1; then
        print_success "Database connection test passed"
    else
        print_warning "Database connection test failed"
    fi
    
    # Test Redis connection
    if redis-cli ping > /dev/null 2>&1; then
        print_success "Redis connection test passed"
    else
        print_warning "Redis connection test failed"
    fi
}

# Function to start services
start_services() {
    print_status "Starting services..."
    
    systemctl start $SERVICE_NAME
    systemctl start nginx
    
    print_success "Services started"
}

# Function to show status
show_status() {
    print_status "Checking service status..."
    
    echo
    echo "Service Status:"
    echo "==============="
    systemctl status $SERVICE_NAME --no-pager -l
    echo
    echo "Nginx Status:"
    echo "============="
    systemctl status nginx --no-pager -l
    echo
    echo "PostgreSQL Status:"
    echo "=================="
    systemctl status postgresql --no-pager -l
    echo
    echo "Redis Status:"
    echo "============="
    systemctl status redis-server --no-pager -l
}

# Function to show usage
show_usage() {
    echo "Usage: $0 [OPTION]"
    echo
    echo "Options:"
    echo "  install     Install and setup ITMS system"
    echo "  start       Start ITMS services"
    echo "  stop        Stop ITMS services"
    echo "  restart     Restart ITMS services"
    echo "  status      Show service status"
    echo "  test        Test installation"
    echo "  uninstall   Remove ITMS system"
    echo "  help        Show this help message"
    echo
    echo "Examples:"
    echo "  $0 install    # Install and setup the system"
    echo "  $0 start      # Start all services"
    echo "  $0 status     # Check service status"
}

# Function to uninstall
uninstall() {
    print_warning "This will remove the ITMS system and all its data"
    read -p "Are you sure? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
    
    print_status "Uninstalling ITMS system..."
    
    # Stop services
    systemctl stop $SERVICE_NAME 2>/dev/null || true
    systemctl disable $SERVICE_NAME 2>/dev/null || true
    
    # Remove systemd service
    rm -f /etc/systemd/system/$SERVICE_NAME.service
    systemctl daemon-reload
    
    # Remove Nginx configuration
    rm -f /etc/nginx/sites-enabled/$SERVICE_NAME
    rm -f /etc/nginx/sites-available/$SERVICE_NAME
    
    # Remove application files
    rm -rf $PROJECT_DIR
    
    # Remove database
    sudo -u postgres psql -c "DROP DATABASE IF EXISTS $DATABASE_NAME;" 2>/dev/null || true
    sudo -u postgres psql -c "DROP USER IF EXISTS $DATABASE_USER;" 2>/dev/null || true
    
    # Remove service user
    userdel -r $SERVICE_USER 2>/dev/null || true
    
    print_success "ITMS system uninstalled"
}

# Main installation function
install() {
    print_status "Starting ITMS installation..."
    
    check_root
    check_system_requirements
    install_system_dependencies
    create_service_user
    setup_postgresql
    setup_redis
    deploy_application
    create_environment_file
    create_directories
    create_systemd_service
    setup_nginx
    test_installation
    start_services
    
    print_success "ITMS installation completed successfully!"
    echo
    echo "System Information:"
    echo "==================="
    echo "Application URL: http://$(hostname -I | awk '{print $1}')"
    echo "API Documentation: http://$(hostname -I | awk '{print $1}')/docs"
    echo "Service User: $SERVICE_USER"
    echo "Project Directory: $PROJECT_DIR"
    echo "Database: $DATABASE_NAME"
    echo
    echo "Useful Commands:"
    echo "================"
    echo "Check status: $0 status"
    echo "View logs: journalctl -u $SERVICE_NAME -f"
    echo "Restart service: $0 restart"
    echo
}

# Main script logic
case "${1:-}" in
    install)
        install
        ;;
    start)
        systemctl start $SERVICE_NAME
        print_success "ITMS service started"
        ;;
    stop)
        systemctl stop $SERVICE_NAME
        print_success "ITMS service stopped"
        ;;
    restart)
        systemctl restart $SERVICE_NAME
        print_success "ITMS service restarted"
        ;;
    status)
        show_status
        ;;
    test)
        test_installation
        ;;
    uninstall)
        uninstall
        ;;
    help|--help|-h)
        show_usage
        ;;
    *)
        print_error "Unknown option: $1"
        echo
        show_usage
        exit 1
        ;;
esac











