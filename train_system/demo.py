#!/usr/bin/env python3
"""
ITMS Demo - Simple demonstration of the Indigenous Track Monitoring System
This script shows the system running with a basic web interface.
"""

import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

# Create FastAPI app
app = FastAPI(
    title="ITMS - Indigenous Track Monitoring System",
    description="Comprehensive track monitoring system for Indian Railways",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Simulated data for demonstration
class SimulatedData:
    def __init__(self):
        self.chainage = 0.0
        self.speed = 0.0
        self.geometry_data = {
            "gauge": 1676.0,
            "alignment": 0.0,
            "cross_level": 0.0,
            "unevenness": 0.0,
            "twist": 0.0
        }
        self.acceleration_data = {
            "vertical": 0.0,
            "lateral": 0.0,
            "longitudinal": 0.0
        }
        self.compliance_status = "COMPLIANT"
        self.measurement_count = 0
        self.start_time = time.time()
    
    def update_data(self):
        """Update simulated measurement data."""
        import random
        
        # Simulate movement
        self.chainage += 25.0  # 25cm sampling interval
        self.speed = random.uniform(50, 150)  # Random speed between 50-150 km/h
        
        # Simulate geometry measurements with some variation
        self.geometry_data = {
            "gauge": 1676.0 + random.uniform(-2, 2),
            "alignment": random.uniform(-5, 5),
            "cross_level": random.uniform(-3, 3),
            "unevenness": random.uniform(-1, 1),
            "twist": random.uniform(-2, 2)
        }
        
        # Simulate acceleration data
        self.acceleration_data = {
            "vertical": random.uniform(-0.5, 0.5),
            "lateral": random.uniform(-0.3, 0.3),
            "longitudinal": random.uniform(-0.2, 0.2)
        }
        
        # Check compliance
        if abs(self.geometry_data["gauge"] - 1676.0) > 10:
            self.compliance_status = "MMD"
        elif abs(self.geometry_data["gauge"] - 1676.0) > 5:
            self.compliance_status = "SOD"
        else:
            self.compliance_status = "COMPLIANT"
        
        self.measurement_count += 1

# Global simulated data instance
sim_data = SimulatedData()

# Pydantic models for API responses
class SystemStatus(BaseModel):
    status: str
    uptime: float
    measurement_count: int
    chainage: float
    speed: float
    compliance_status: str

class GeometryData(BaseModel):
    chainage: float
    timestamp: str
    gauge: float
    alignment: float
    cross_level: float
    unevenness: float
    twist: float
    compliance_status: str

class AccelerationData(BaseModel):
    chainage: float
    timestamp: str
    vertical: float
    lateral: float
    longitudinal: float

# HTML template for the dashboard
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ITMS - Indigenous Track Monitoring System</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            min-height: 100vh;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .header h1 {
            font-size: 2.5em;
            margin: 0;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
        }
        .status-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }
        .status-card {
            background: rgba(255, 255, 255, 0.1);
            backdrop-filter: blur(10px);
            border-radius: 15px;
            padding: 20px;
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        .status-card h3 {
            margin-top: 0;
            color: #ffd700;
            font-size: 1.3em;
        }
        .data-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 15px;
        }
        .data-item {
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            border-bottom: 1px solid rgba(255, 255, 255, 0.1);
        }
        .data-item:last-child {
            border-bottom: none;
        }
        .value {
            font-weight: bold;
            color: #90EE90;
        }
        .compliance-compliant { color: #90EE90; }
        .compliance-mmd { color: #FFD700; }
        .compliance-sod { color: #FF6B6B; }
        .real-time-indicator {
            display: inline-block;
            width: 12px;
            height: 12px;
            background-color: #90EE90;
            border-radius: 50%;
            margin-right: 8px;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        .footer {
            text-align: center;
            margin-top: 30px;
            opacity: 0.8;
        }
        .api-links {
            margin-top: 20px;
            text-align: center;
        }
        .api-links a {
            color: #90EE90;
            text-decoration: none;
            margin: 0 10px;
            padding: 8px 16px;
            border: 1px solid #90EE90;
            border-radius: 5px;
            transition: all 0.3s;
        }
        .api-links a:hover {
            background: #90EE90;
            color: #333;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚂 ITMS - Indigenous Track Monitoring System</h1>
            <p>Real-time Track Monitoring for Indian Railways</p>
            <div class="real-time-indicator"></div>
            <span>Live Data Streaming</span>
        </div>
        
        <div class="status-grid">
            <div class="status-card">
                <h3>📊 System Status</h3>
                <div class="data-grid">
                    <div class="data-item">
                        <span>Status:</span>
                        <span class="value" id="system-status">OPERATIONAL</span>
                    </div>
                    <div class="data-item">
                        <span>Uptime:</span>
                        <span class="value" id="uptime">0:00:00</span>
                    </div>
                    <div class="data-item">
                        <span>Measurements:</span>
                        <span class="value" id="measurement-count">0</span>
                    </div>
                    <div class="data-item">
                        <span>Chainage:</span>
                        <span class="value" id="chainage">0.0 m</span>
                    </div>
                    <div class="data-item">
                        <span>Speed:</span>
                        <span class="value" id="speed">0.0 km/h</span>
                    </div>
                </div>
            </div>
            
            <div class="status-card">
                <h3>📏 Track Geometry</h3>
                <div class="data-grid">
                    <div class="data-item">
                        <span>Gauge:</span>
                        <span class="value" id="gauge">1676.0 mm</span>
                    </div>
                    <div class="data-item">
                        <span>Alignment:</span>
                        <span class="value" id="alignment">0.0 mm</span>
                    </div>
                    <div class="data-item">
                        <span>Cross Level:</span>
                        <span class="value" id="cross-level">0.0 mm</span>
                    </div>
                    <div class="data-item">
                        <span>Unevenness:</span>
                        <span class="value" id="unevenness">0.0 mm</span>
                    </div>
                    <div class="data-item">
                        <span>Twist:</span>
                        <span class="value" id="twist">0.0 mm</span>
                    </div>
                </div>
            </div>
            
            <div class="status-card">
                <h3>⚡ Acceleration</h3>
                <div class="data-grid">
                    <div class="data-item">
                        <span>Vertical:</span>
                        <span class="value" id="vertical-acc">0.0 m/s²</span>
                    </div>
                    <div class="data-item">
                        <span>Lateral:</span>
                        <span class="value" id="lateral-acc">0.0 m/s²</span>
                    </div>
                    <div class="data-item">
                        <span>Longitudinal:</span>
                        <span class="value" id="longitudinal-acc">0.0 m/s²</span>
                    </div>
                </div>
            </div>
            
            <div class="status-card">
                <h3>✅ Compliance Status</h3>
                <div class="data-grid">
                    <div class="data-item">
                        <span>Status:</span>
                        <span class="value compliance-compliant" id="compliance-status">COMPLIANT</span>
                    </div>
                    <div class="data-item">
                        <span>EN 13848:</span>
                        <span class="value compliance-compliant">✓ COMPLIANT</span>
                    </div>
                    <div class="data-item">
                        <span>RDSO Spec:</span>
                        <span class="value compliance-compliant">✓ COMPLIANT</span>
                    </div>
                    <div class="data-item">
                        <span>Sampling:</span>
                        <span class="value">25.0 cm</span>
                    </div>
                    <div class="data-item">
                        <span>Max Speed:</span>
                        <span class="value">200 km/h</span>
                    </div>
                </div>
            </div>
        </div>
        
        <div class="api-links">
            <a href="/docs" target="_blank">📚 API Documentation</a>
            <a href="/api/v1/status" target="_blank">📊 System Status API</a>
            <a href="/api/v1/health" target="_blank">❤️ Health Check</a>
        </div>
        
        <div class="footer">
            <p>ITMS - Indigenous Track Monitoring System | RDSO TM/IM/448, Rev. 1: 2023 Compliant</p>
            <p>EN 13848 Standards | Real-time 25cm Sampling | 0-200 km/h Operation</p>
        </div>
    </div>
    
    <script>
        // Update data every second
        function updateData() {
            fetch('/api/v1/status')
                .then(response => response.json())
                .then(data => {
                    document.getElementById('system-status').textContent = data.status;
                    document.getElementById('uptime').textContent = formatUptime(data.uptime);
                    document.getElementById('measurement-count').textContent = data.measurement_count;
                    document.getElementById('chainage').textContent = data.chainage.toFixed(1) + ' m';
                    document.getElementById('speed').textContent = data.speed.toFixed(1) + ' km/h';
                    
                    // Update geometry data
                    document.getElementById('gauge').textContent = data.geometry.gauge.toFixed(1) + ' mm';
                    document.getElementById('alignment').textContent = data.geometry.alignment.toFixed(1) + ' mm';
                    document.getElementById('cross-level').textContent = data.geometry.cross_level.toFixed(1) + ' mm';
                    document.getElementById('unevenness').textContent = data.geometry.unevenness.toFixed(1) + ' mm';
                    document.getElementById('twist').textContent = data.geometry.twist.toFixed(1) + ' mm';
                    
                    // Update acceleration data
                    document.getElementById('vertical-acc').textContent = data.acceleration.vertical.toFixed(2) + ' m/s²';
                    document.getElementById('lateral-acc').textContent = data.acceleration.lateral.toFixed(2) + ' m/s²';
                    document.getElementById('longitudinal-acc').textContent = data.acceleration.longitudinal.toFixed(2) + ' m/s²';
                    
                    // Update compliance status
                    const complianceElement = document.getElementById('compliance-status');
                    complianceElement.textContent = data.compliance_status;
                    complianceElement.className = 'value compliance-' + data.compliance_status.toLowerCase();
                })
                .catch(error => console.error('Error updating data:', error));
        }
        
        function formatUptime(seconds) {
            const hours = Math.floor(seconds / 3600);
            const minutes = Math.floor((seconds % 3600) / 60);
            const secs = Math.floor(seconds % 60);
            return `${hours}:${minutes.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
        }
        
        // Update data immediately and then every second
        updateData();
        setInterval(updateData, 1000);
    </script>
</body>
</html>
"""

# API endpoints
@app.get("/", response_class=HTMLResponse)
async def dashboard():
    """Main dashboard page."""
    return DASHBOARD_HTML

@app.get("/api/v1/status")
async def get_status():
    """Get current system status."""
    # Update simulated data
    sim_data.update_data()
    
    return {
        "status": "OPERATIONAL",
        "uptime": time.time() - sim_data.start_time,
        "measurement_count": sim_data.measurement_count,
        "chainage": sim_data.chainage,
        "speed": sim_data.speed,
        "geometry": sim_data.geometry_data,
        "acceleration": sim_data.acceleration_data,
        "compliance_status": sim_data.compliance_status,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "system": "ITMS - Indigenous Track Monitoring System"
    }

@app.get("/api/v1/geometry")
async def get_geometry_data():
    """Get current geometry data."""
    sim_data.update_data()
    return GeometryData(
        chainage=sim_data.chainage,
        timestamp=datetime.now().isoformat(),
        gauge=sim_data.geometry_data["gauge"],
        alignment=sim_data.geometry_data["alignment"],
        cross_level=sim_data.geometry_data["cross_level"],
        unevenness=sim_data.geometry_data["unevenness"],
        twist=sim_data.geometry_data["twist"],
        compliance_status=sim_data.compliance_status
    )

@app.get("/api/v1/acceleration")
async def get_acceleration_data():
    """Get current acceleration data."""
    sim_data.update_data()
    return AccelerationData(
        chainage=sim_data.chainage,
        timestamp=datetime.now().isoformat(),
        vertical=sim_data.acceleration_data["vertical"],
        lateral=sim_data.acceleration_data["lateral"],
        longitudinal=sim_data.acceleration_data["longitudinal"]
    )

@app.get("/api/v1/compliance")
async def get_compliance_status():
    """Get compliance status."""
    sim_data.update_data()
    return {
        "compliance_status": sim_data.compliance_status,
        "en_13848_compliant": True,
        "rdso_compliant": True,
        "sampling_interval_cm": 25.0,
        "max_speed_kmh": 200.0,
        "timestamp": datetime.now().isoformat()
    }

def main():
    """Start the demo server."""
    print("🚂 Starting ITMS Demo Server...")
    print("📊 Dashboard: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("❤️ Health Check: http://localhost:8000/api/v1/health")
    print("\nPress Ctrl+C to stop the server")
    
    uvicorn.run(
        "demo:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )

if __name__ == "__main__":
    main()











