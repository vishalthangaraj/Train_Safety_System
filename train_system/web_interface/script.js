// ITMS - Indigenous Track Monitoring System JavaScript

class ITMSInterface {
    constructor() {
        this.startTime = Date.now();
        this.updateInterval = 1000; // 1 second
        this.alerts = [];
        this.previousValues = {};
        this.settings = {
            updateFrequency: 1,
            alertSound: 'enabled',
            theme: 'dark'
        };
        
        this.init();
    }

    init() {
        this.loadSettings();
        this.setupEventListeners();
        this.startDataUpdates();
        this.updateUptime();
    }

    loadSettings() {
        const savedSettings = localStorage.getItem('itms-settings');
        if (savedSettings) {
            this.settings = { ...this.settings, ...JSON.parse(savedSettings) };
        }
    }

    saveSettings() {
        localStorage.setItem('itms-settings', JSON.stringify(this.settings));
    }

    setupEventListeners() {
        // Control buttons
        document.getElementById('reset-btn').addEventListener('click', () => this.resetMeasurements());
        document.getElementById('export-btn').addEventListener('click', () => this.exportData());
        document.getElementById('settings-btn').addEventListener('click', () => this.showSettings());
        document.getElementById('help-btn').addEventListener('click', () => this.showHelp());

        // Modal close buttons
        document.getElementById('close-settings').addEventListener('click', () => this.hideModal('settings-modal'));
        document.getElementById('close-help').addEventListener('click', () => this.hideModal('help-modal'));
        document.getElementById('close-help-btn').addEventListener('click', () => this.hideModal('help-modal'));
        document.getElementById('cancel-settings').addEventListener('click', () => this.hideModal('settings-modal'));
        document.getElementById('save-settings').addEventListener('click', () => this.saveSettingsModal());

        // Close modals when clicking outside
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal) {
                    this.hideModal(modal.id);
                }
            });
        });

        // Settings form
        document.getElementById('update-frequency').addEventListener('change', (e) => {
            this.settings.updateFrequency = parseInt(e.target.value);
            this.updateInterval = this.settings.updateFrequency * 1000;
        });

        document.getElementById('alert-sound').addEventListener('change', (e) => {
            this.settings.alertSound = e.target.value;
        });

        document.getElementById('theme-selector').addEventListener('change', (e) => {
            this.settings.theme = e.target.value;
            this.applyTheme();
        });
    }

    startDataUpdates() {
        this.updateData();
        setInterval(() => this.updateData(), this.updateInterval);
    }

    updateData() {
        // Simulate real-time data updates
        const data = this.generateSimulatedData();
        this.updateDisplay(data);
        this.checkAlerts(data);
        this.updateLastUpdate();
    }

    generateSimulatedData() {
        const chainage = (Date.now() - this.startTime) / 1000 * 25; // 25cm per second
        const speed = 50 + Math.random() * 100; // 50-150 km/h

        const geometryData = {
            gauge: 1676.0 + (Math.random() - 0.5) * 4, // ±2mm variation
            alignment: (Math.random() - 0.5) * 10, // ±5mm variation
            cross_level: (Math.random() - 0.5) * 6, // ±3mm variation
            unevenness: (Math.random() - 0.5) * 2, // ±1mm variation
            twist: (Math.random() - 0.5) * 4 // ±2mm variation
        };

        const accelerationData = {
            vertical: (Math.random() - 0.5) * 1, // ±0.5 m/s²
            lateral: (Math.random() - 0.5) * 0.6, // ±0.3 m/s²
            longitudinal: (Math.random() - 0.5) * 0.4 // ±0.2 m/s²
        };

        // Determine compliance status
        let complianceStatus = 'COMPLIANT';
        if (Math.abs(geometryData.gauge - 1676.0) > 10) {
            complianceStatus = 'MMD';
        } else if (Math.abs(geometryData.gauge - 1676.0) > 5) {
            complianceStatus = 'SOD';
        }

        return {
            chainage,
            speed,
            geometry: geometryData,
            acceleration: accelerationData,
            complianceStatus,
            measurementCount: Math.floor(chainage / 0.25) // 25cm intervals
        };
    }

    updateDisplay(data) {
        // Update system status
        document.getElementById('system-status').textContent = 'OPERATIONAL';
        document.getElementById('system-status').className = 'value status-operational';
        
        document.getElementById('measurement-count').textContent = data.measurementCount.toLocaleString();
        document.getElementById('chainage').textContent = `${data.chainage.toFixed(1)} m`;
        document.getElementById('speed').textContent = `${data.speed.toFixed(1)} km/h`;

        // Update compliance status
        const complianceElement = document.getElementById('compliance-status');
        complianceElement.textContent = data.complianceStatus;
        complianceElement.className = `value ${data.complianceStatus.toLowerCase()}`;

        // Update geometry data
        this.updateMetric('gauge', data.geometry.gauge, 'mm');
        this.updateMetric('alignment', data.geometry.alignment, 'mm');
        this.updateMetric('cross-level', data.geometry.cross_level, 'mm');
        this.updateMetric('unevenness', data.geometry.unevenness, 'mm');
        this.updateMetric('twist', data.geometry.twist, 'mm');

        // Update acceleration data
        this.updateMetric('vertical-acc', data.acceleration.vertical, 'm/s²');
        this.updateMetric('lateral-acc', data.acceleration.lateral, 'm/s²');
        this.updateMetric('longitudinal-acc', data.acceleration.longitudinal, 'm/s²');
    }

    updateMetric(elementId, value, unit) {
        const element = document.getElementById(elementId);
        const previousValue = this.previousValues[elementId] || value;
        
        // Update value
        element.textContent = value.toFixed(unit === 'm/s²' ? 2 : 1);
        
        // Update trend indicator
        const trendElement = document.getElementById(elementId.replace('-acc', '') + '-trend');
        if (trendElement) {
            const diff = value - previousValue;
            const trendIcon = trendElement.querySelector('i');
            
            if (Math.abs(diff) < 0.01) {
                trendIcon.className = 'fas fa-minus';
                trendElement.className = 'metric-trend trend-stable';
            } else if (diff > 0) {
                trendIcon.className = 'fas fa-arrow-up';
                trendElement.className = 'metric-trend trend-up';
            } else {
                trendIcon.className = 'fas fa-arrow-down';
                trendElement.className = 'metric-trend trend-down';
            }
        }
        
        this.previousValues[elementId] = value;
    }

    checkAlerts(data) {
        const newAlerts = [];

        // Check gauge deviation
        const gaugeDeviation = Math.abs(data.geometry.gauge - 1676.0);
        if (gaugeDeviation > 10) {
            newAlerts.push({
                type: 'MMD',
                message: `MMD ALERT: Gauge deviation ${gaugeDeviation.toFixed(1)}mm at chainage ${data.chainage.toFixed(1)}m`,
                severity: 'high'
            });
        } else if (gaugeDeviation > 5) {
            newAlerts.push({
                type: 'SOD',
                message: `SOD WARNING: Gauge deviation ${gaugeDeviation.toFixed(1)}mm at chainage ${data.chainage.toFixed(1)}m`,
                severity: 'medium'
            });
        }

        // Check acceleration
        if (Math.abs(data.acceleration.vertical) > 0.4) {
            newAlerts.push({
                type: 'RIDE_QUALITY',
                message: `RIDE QUALITY ALERT: High vertical acceleration ${data.acceleration.vertical.toFixed(2)}m/s²`,
                severity: 'medium'
            });
        }

        // Check twist
        if (Math.abs(data.geometry.twist) > 1.5) {
            newAlerts.push({
                type: 'TWIST',
                message: `TWIST ALERT: Excessive twist ${data.geometry.twist.toFixed(1)}mm`,
                severity: 'medium'
            });
        }

        // Add new alerts
        newAlerts.forEach(alert => {
            if (!this.alerts.some(existing => existing.message === alert.message)) {
                this.alerts.push(alert);
                if (this.settings.alertSound === 'enabled') {
                    this.playAlertSound();
                }
            }
        });

        // Keep only last 10 alerts
        if (this.alerts.length > 10) {
            this.alerts = this.alerts.slice(-10);
        }

        this.updateAlertsDisplay();
    }

    updateAlertsDisplay() {
        const alertsList = document.getElementById('alerts-list');
        
        if (this.alerts.length === 0) {
            alertsList.innerHTML = `
                <div class="no-alerts">
                    <i class="fas fa-check-circle"></i>
                    <p>No active alerts</p>
                    <span>All systems operating within normal parameters</span>
                </div>
            `;
        } else {
            alertsList.innerHTML = this.alerts.slice(-3).map(alert => `
                <div class="alert-item ${alert.severity === 'medium' ? 'warning' : ''}">
                    <i class="fas fa-${alert.type === 'MMD' ? 'exclamation-triangle' : 'exclamation-circle'}"></i>
                    <div class="alert-content">
                        <h4>${alert.type}</h4>
                        <p>${alert.message}</p>
                    </div>
                </div>
            `).join('');
        }
    }

    playAlertSound() {
        // Create a simple alert sound
        const audioContext = new (window.AudioContext || window.webkitAudioContext)();
        const oscillator = audioContext.createOscillator();
        const gainNode = audioContext.createGain();
        
        oscillator.connect(gainNode);
        gainNode.connect(audioContext.destination);
        
        oscillator.frequency.setValueAtTime(800, audioContext.currentTime);
        oscillator.frequency.setValueAtTime(600, audioContext.currentTime + 0.1);
        
        gainNode.gain.setValueAtTime(0.1, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.2);
        
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.2);
    }

    updateUptime() {
        setInterval(() => {
            const uptime = Date.now() - this.startTime;
            const hours = Math.floor(uptime / 3600000);
            const minutes = Math.floor((uptime % 3600000) / 60000);
            const seconds = Math.floor((uptime % 60000) / 1000);
            
            document.getElementById('uptime').textContent = 
                `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
        }, 1000);
    }

    updateLastUpdate() {
        const now = new Date();
        document.getElementById('last-update').textContent = 
            `Last Update: ${now.toLocaleTimeString()}`;
    }

    resetMeasurements() {
        this.startTime = Date.now();
        this.alerts = [];
        this.previousValues = {};
        this.updateAlertsDisplay();
        
        // Show confirmation
        this.showNotification('Measurements reset successfully', 'success');
    }

    exportData() {
        const data = {
            timestamp: new Date().toISOString(),
            uptime: Date.now() - this.startTime,
            measurementCount: parseInt(document.getElementById('measurement-count').textContent.replace(',', '')),
            chainage: parseFloat(document.getElementById('chainage').textContent),
            speed: parseFloat(document.getElementById('speed').textContent),
            geometry: {
                gauge: parseFloat(document.getElementById('gauge').textContent),
                alignment: parseFloat(document.getElementById('alignment').textContent),
                cross_level: parseFloat(document.getElementById('cross-level').textContent),
                unevenness: parseFloat(document.getElementById('unevenness').textContent),
                twist: parseFloat(document.getElementById('twist').textContent)
            },
            acceleration: {
                vertical: parseFloat(document.getElementById('vertical-acc').textContent),
                lateral: parseFloat(document.getElementById('lateral-acc').textContent),
                longitudinal: parseFloat(document.getElementById('longitudinal-acc').textContent)
            },
            complianceStatus: document.getElementById('compliance-status').textContent,
            alerts: this.alerts
        };

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `itms_data_${new Date().toISOString().slice(0, 19).replace(/:/g, '-')}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        this.showNotification('Data exported successfully', 'success');
    }

    showSettings() {
        document.getElementById('update-frequency').value = this.settings.updateFrequency;
        document.getElementById('alert-sound').value = this.settings.alertSound;
        document.getElementById('theme-selector').value = this.settings.theme;
        
        document.getElementById('settings-modal').classList.add('show');
    }

    saveSettingsModal() {
        this.settings.updateFrequency = parseInt(document.getElementById('update-frequency').value);
        this.settings.alertSound = document.getElementById('alert-sound').value;
        this.settings.theme = document.getElementById('theme-selector').value;
        
        this.saveSettings();
        this.applyTheme();
        this.updateInterval = this.settings.updateFrequency * 1000;
        
        this.hideModal('settings-modal');
        this.showNotification('Settings saved successfully', 'success');
    }

    showHelp() {
        document.getElementById('help-modal').classList.add('show');
    }

    hideModal(modalId) {
        document.getElementById(modalId).classList.remove('show');
    }

    applyTheme() {
        if (this.settings.theme === 'light') {
            document.body.style.background = 'linear-gradient(135deg, #f8fafc 0%, #e2e8f0 50%, #cbd5e1 100%)';
            document.body.style.color = '#1e293b';
        } else {
            document.body.style.background = 'linear-gradient(135deg, #0f1419 0%, #1a2332 50%, #2d3748 100%)';
            document.body.style.color = '#ffffff';
        }
    }

    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.innerHTML = `
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'info-circle'}"></i>
            <span>${message}</span>
        `;
        
        // Add notification styles
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: ${type === 'success' ? 'rgba(34, 197, 94, 0.9)' : 'rgba(96, 165, 250, 0.9)'};
            color: white;
            padding: 15px 20px;
            border-radius: 8px;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
            display: flex;
            align-items: center;
            gap: 10px;
            z-index: 10000;
            animation: slideInRight 0.3s ease;
            font-weight: 500;
        `;
        
        document.body.appendChild(notification);
        
        setTimeout(() => {
            notification.style.animation = 'slideOutRight 0.3s ease';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }
}

// Add notification animations to CSS
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from { transform: translateX(100%); opacity: 0; }
        to { transform: translateX(0); opacity: 1; }
    }
    
    @keyframes slideOutRight {
        from { transform: translateX(0); opacity: 1; }
        to { transform: translateX(100%); opacity: 0; }
    }
`;
document.head.appendChild(style);

// Initialize the interface when the page loads
document.addEventListener('DOMContentLoaded', () => {
    new ITMSInterface();
});

// Handle page visibility changes to pause/resume updates
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        console.log('ITMS interface paused (page hidden)');
    } else {
        console.log('ITMS interface resumed (page visible)');
    }
});

// Handle window resize for responsive design
window.addEventListener('resize', () => {
    // Trigger any responsive adjustments if needed
    console.log('Window resized, checking responsive layout...');
});

// Export for potential external use
window.ITMSInterface = ITMSInterface;






