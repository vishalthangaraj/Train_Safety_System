#!/usr/bin/env python3
"""
ITMS Simple Demo - Shows the Indigenous Track Monitoring System status and detection commands
This script displays real-time monitoring data using only built-in Python libraries.
"""

import time
import random
import json
from datetime import datetime
import os
import sys

class ITMSDemo:
    def __init__(self):
        self.chainage = 0.0
        self.speed = 0.0
        self.measurement_count = 0
        self.start_time = time.time()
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
        self.alerts = []
        
    def update_data(self):
        """Update simulated measurement data."""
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
        
        # Check compliance and generate alerts
        self.check_compliance()
        
        self.measurement_count += 1
        
    def check_compliance(self):
        """Check compliance status and generate alerts."""
        gauge_deviation = abs(self.geometry_data["gauge"] - 1676.0)
        
        if gauge_deviation > 10:
            self.compliance_status = "MMD"
            if len(self.alerts) < 5:  # Keep only last 5 alerts
                self.alerts.append(f"MMD ALERT: Gauge deviation {gauge_deviation:.1f}mm at chainage {self.chainage:.1f}m")
        elif gauge_deviation > 5:
            self.compliance_status = "SOD"
            if len(self.alerts) < 5:
                self.alerts.append(f"SOD WARNING: Gauge deviation {gauge_deviation:.1f}mm at chainage {self.chainage:.1f}m")
        else:
            self.compliance_status = "COMPLIANT"
            
        # Check for other anomalies
        if abs(self.acceleration_data["vertical"]) > 0.4:
            if len(self.alerts) < 5:
                self.alerts.append(f"RIDE QUALITY ALERT: High vertical acceleration {self.acceleration_data['vertical']:.2f}m/s²")
                
        if abs(self.geometry_data["twist"]) > 1.5:
            if len(self.alerts) < 5:
                self.alerts.append(f"TWIST ALERT: Excessive twist {self.geometry_data['twist']:.1f}mm")
    
    def clear_screen(self):
        """Clear the console screen."""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def display_header(self):
        """Display the system header."""
        print("=" * 80)
        print("🚂 ITMS - INDIGENOUS TRACK MONITORING SYSTEM")
        print("📊 Real-time Track Monitoring for Indian Railways")
        print("=" * 80)
        print(f"🕒 Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️  Uptime: {self.format_uptime()}")
        print("=" * 80)
    
    def format_uptime(self):
        """Format uptime in HH:MM:SS."""
        uptime = time.time() - self.start_time
        hours = int(uptime // 3600)
        minutes = int((uptime % 3600) // 60)
        seconds = int(uptime % 60)
        return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
    
    def display_system_status(self):
        """Display system status information."""
        print("\n📊 SYSTEM STATUS")
        print("-" * 40)
        print(f"Status:          {'🟢 OPERATIONAL' if self.compliance_status == 'COMPLIANT' else '🟡 WARNING' if self.compliance_status == 'SOD' else '🔴 ALERT'}")
        print(f"Measurements:    {self.measurement_count:,}")
        print(f"Chainage:        {self.chainage:.1f} m")
        print(f"Speed:           {self.speed:.1f} km/h")
        print(f"Compliance:      {self.compliance_status}")
    
    def display_geometry_data(self):
        """Display track geometry measurements."""
        print("\n📏 TRACK GEOMETRY")
        print("-" * 40)
        print(f"Gauge:           {self.geometry_data['gauge']:.1f} mm")
        print(f"Alignment:       {self.geometry_data['alignment']:+.1f} mm")
        print(f"Cross Level:     {self.geometry_data['cross_level']:+.1f} mm")
        print(f"Unevenness:      {self.geometry_data['unevenness']:+.1f} mm")
        print(f"Twist:           {self.geometry_data['twist']:+.1f} mm")
    
    def display_acceleration_data(self):
        """Display acceleration measurements."""
        print("\n⚡ ACCELERATION")
        print("-" * 40)
        print(f"Vertical:        {self.acceleration_data['vertical']:+.2f} m/s²")
        print(f"Lateral:         {self.acceleration_data['lateral']:+.2f} m/s²")
        print(f"Longitudinal:    {self.acceleration_data['longitudinal']:+.2f} m/s²")
    
    def display_compliance_status(self):
        """Display compliance information."""
        print("\n✅ COMPLIANCE STATUS")
        print("-" * 40)
        print(f"EN 13848:        {'✓ COMPLIANT' if self.compliance_status == 'COMPLIANT' else '⚠️  WARNING' if self.compliance_status == 'SOD' else '❌ VIOLATION'}")
        print(f"RDSO Spec:       {'✓ COMPLIANT' if self.compliance_status == 'COMPLIANT' else '⚠️  WARNING' if self.compliance_status == 'SOD' else '❌ VIOLATION'}")
        print(f"Sampling:        25.0 cm")
        print(f"Max Speed:       200 km/h")
    
    def display_alerts(self):
        """Display current alerts and warnings."""
        if self.alerts:
            print("\n🚨 ALERTS & WARNINGS")
            print("-" * 40)
            for alert in self.alerts[-3:]:  # Show last 3 alerts
                print(f"• {alert}")
        else:
            print("\n✅ NO ACTIVE ALERTS")
            print("-" * 40)
            print("All systems operating within normal parameters")
    
    def display_commands(self):
        """Display available commands."""
        print("\n🎮 AVAILABLE COMMANDS")
        print("-" * 40)
        print("Press 'q' to quit")
        print("Press 'r' to reset measurements")
        print("Press 'a' to view all alerts")
        print("Press 's' to save current data")
        print("Press 'h' to view this help")
    
    def display_all_alerts(self):
        """Display all stored alerts."""
        self.clear_screen()
        print("🚨 ALL ALERTS & WARNINGS")
        print("=" * 60)
        if self.alerts:
            for i, alert in enumerate(self.alerts, 1):
                print(f"{i:2d}. {alert}")
        else:
            print("No alerts recorded.")
        print("\nPress Enter to return to main display...")
        input()
    
    def save_data(self):
        """Save current data to file."""
        data = {
            "timestamp": datetime.now().isoformat(),
            "chainage": self.chainage,
            "speed": self.speed,
            "geometry": self.geometry_data,
            "acceleration": self.acceleration_data,
            "compliance_status": self.compliance_status,
            "measurement_count": self.measurement_count,
            "alerts": self.alerts
        }
        
        filename = f"itms_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        try:
            with open(filename, 'w') as f:
                json.dump(data, f, indent=2)
            print(f"\n💾 Data saved to {filename}")
        except Exception as e:
            print(f"\n❌ Error saving data: {e}")
        
        time.sleep(2)
    
    def run(self):
        """Main demo loop."""
        print("🚂 Starting ITMS Demo...")
        print("Press 'q' to quit, 'h' for help")
        time.sleep(2)
        
        while True:
            try:
                # Update data
                self.update_data()
                
                # Clear screen and display
                self.clear_screen()
                self.display_header()
                self.display_system_status()
                self.display_geometry_data()
                self.display_acceleration_data()
                self.display_compliance_status()
                self.display_alerts()
                self.display_commands()
                
                # Check for user input (non-blocking)
                if sys.platform == 'win32':
                    import msvcrt
                    if msvcrt.kbhit():
                        key = msvcrt.getch().decode('utf-8').lower()
                        if key == 'q':
                            print("\n🛑 Shutting down ITMS Demo...")
                            break
                        elif key == 'r':
                            self.measurement_count = 0
                            self.chainage = 0.0
                            self.alerts = []
                            print("\n🔄 Measurements reset!")
                            time.sleep(1)
                        elif key == 'a':
                            self.display_all_alerts()
                        elif key == 's':
                            self.save_data()
                        elif key == 'h':
                            print("\n📖 Help - Available commands:")
                            print("q: Quit the demo")
                            print("r: Reset measurements")
                            print("a: View all alerts")
                            print("s: Save current data")
                            print("h: Show this help")
                            time.sleep(3)
                else:
                    # For non-Windows systems, just continue
                    pass
                
                # Wait before next update
                time.sleep(1)
                
            except KeyboardInterrupt:
                print("\n🛑 Shutting down ITMS Demo...")
                break
            except Exception as e:
                print(f"\n❌ Error: {e}")
                time.sleep(2)

def main():
    """Main function."""
    demo = ITMSDemo()
    demo.run()

if __name__ == "__main__":
    main()










