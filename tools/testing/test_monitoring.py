#!/usr/bin/env python3
"""
Universal Project Enhancement Framework v9.0.0
Monitoring and Analytics Demonstration

This script demonstrates the comprehensive monitoring, analytics, and
business intelligence capabilities of the Universal Project.
"""

import asyncio
import logging
import time
from pathlib import Path
import uuid
import sys
import os

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.core.monitoring import get_monitoring_system, cleanup_monitoring
from src.core.logging_framework import get_logger


class MonitoringDemo:
    """Comprehensive monitoring and analytics demonstration"""
    
    def __init__(self):
        self.logger = get_logger("monitoring_demo")
        self.monitoring = get_monitoring_system()
        
    def run_metrics_demo(self):
        """Demonstrate metrics collection"""
        print("Metrics Collection Demo")
        print("=" * 40)
        
        # Record various application metrics
        metrics = [
            ("app.requests.total", 150),
            ("app.requests.success", 145),
            ("app.requests.error", 5),
            ("app.response_time.avg", 0.235),
            ("app.users.active", 42),
            ("app.cache.hit_rate", 0.85),
            ("app.database.connections", 8),
            ("app.memory.usage", 85.2)
        ]
        
        print("Recording application metrics...")
        for metric_name, value in metrics:
            self.monitoring.metrics_collector.record_metric(
                metric_name, value, 
                tags={"environment": "demo", "version": "v9.0.0"},
                source="demo_app"
            )
            print(f"  {metric_name}: {value}")
        
        print(f"\nMetrics recorded: {len(metrics)}")
        print("Metrics are now available for analysis and alerting")
        
    def run_user_analytics_demo(self):
        """Demonstrate user analytics tracking"""
        print("\nUser Analytics Demo")
        print("=" * 40)
        
        # Simulate user sessions and events
        users = ["user_001", "user_002", "user_003"]
        events = [
            "login", "view_dashboard", "create_file", "upload_file", 
            "share_file", "download_file", "logout"
        ]
        
        print("Simulating user sessions...")
        for user_id in users:
            session_id = self.monitoring.user_analytics.start_session(user_id)
            print(f"  Started session for {user_id}: {session_id}")
            
            # Track various user events
            for event in events[:4]:  # Simulate partial sessions
                self.monitoring.user_analytics.track_event(
                    user_id, session_id, event, 
                    {"page": "main", "feature": event},
                    duration_ms=None
                )
        
        # Get analytics for a user
        print(f"\nUser Analytics for {users[0]}:")
        analytics = self.monitoring.user_analytics.get_user_analytics(users[0], days=1)
        print(f"  Total Sessions: {analytics['total_sessions']}")
        print("  Event Counts:")
        for event_type, count in analytics['event_counts'].items():
            print(f"    {event_type}: {count}")
    
    def run_alert_demo(self):
        """Demonstrate alert system"""
        print("\nAlert System Demo")
        print("=" * 40)
        
        # Add custom alert rules
        from src.core.monitoring import AlertRule
        
        custom_alerts = [
            AlertRule(
                id="high_error_rate",
                name="High Error Rate",
                metric="app.requests.error",
                condition="gt",
                threshold=10.0,
                duration=30
            ),
            AlertRule(
                id="low_cache_hit_rate",
                name="Low Cache Hit Rate",
                metric="app.cache.hit_rate",
                condition="lt",
                threshold=0.7,
                duration=60
            )
        ]
        
        print("Adding custom alert rules...")
        for alert in custom_alerts:
            self.monitoring.alert_manager.add_rule(alert)
            print(f"  Added: {alert.name}")
        
        # Add alert callback
        def alert_callback(alert_data):
            print(f"ALERT TRIGGERED: {alert_data['message']}")
        
        self.monitoring.alert_manager.add_callback(alert_callback)
        
        # Trigger an alert by recording high error rate
        print("\nTriggering alert by recording high error rate...")
        self.monitoring.metrics_collector.record_metric("app.requests.error", 15.0)
        
        # Check alerts
        self.monitoring.alert_manager.check_alerts(self.monitoring.metrics_collector)
        
    def run_system_health_demo(self):
        """Demonstrate system health monitoring"""
        print("\nSystem Health Monitoring Demo")
        print("=" * 40)
        
        print("Starting system health monitoring...")
        self.monitoring.health_monitor.start_monitoring()
        
        # Let it collect some data
        print("Collecting system metrics for 15 seconds...")
        time.sleep(15)
        
        # Check recent metrics
        from datetime import datetime, timedelta
        end_time = datetime.now()
        start_time = end_time - timedelta(seconds=20)
        
        cpu_metrics = self.monitoring.metrics_collector.get_metrics(
            "system.cpu.percent", start_time, end_time
        )
        memory_metrics = self.monitoring.metrics_collector.get_metrics(
            "system.memory.percent", start_time, end_time
        )
        
        print(f"\nCollected {len(cpu_metrics)} CPU measurements")
        print(f"Collected {len(memory_metrics)} memory measurements")
        
        if cpu_metrics:
            avg_cpu = sum(m.value for m in cpu_metrics) / len(cpu_metrics)
            print(f"Average CPU usage: {avg_cpu:.1f}%")
        
        if memory_metrics:
            avg_memory = sum(m.value for m in memory_metrics) / len(memory_metrics)
            print(f"Average memory usage: {avg_memory:.1f}%")
    
    def run_business_intelligence_demo(self):
        """Demonstrate business intelligence dashboard"""
        print("\nBusiness Intelligence Demo")
        print("=" * 40)
        
        # Generate dashboard data
        dashboard_data = self.monitoring.business_intelligence.generate_dashboard_data(days=1)
        
        print("Business Intelligence Dashboard:")
        print("-" * 35)
        
        # System performance
        perf = dashboard_data['system_performance']
        print(f"System Performance:")
        print(f"  Average CPU: {perf['avg_cpu']:.1f}%")
        print(f"  Average Memory: {perf['avg_memory']:.1f}%")
        print(f"  CPU trend points: {len(perf['cpu_trend'])}")
        print(f"  Memory trend points: {len(perf['memory_trend'])}")
        
        # User analytics
        analytics = dashboard_data['user_analytics']
        print(f"\nUser Analytics:")
        print(f"  Daily active users data: {len(analytics['daily_active_users'])} days")
        print(f"  Popular events:")
        for event, count in analytics['popular_events'][:3]:
            print(f"    {event}: {count}")
        
        # Try to create a performance chart
        try:
            chart_path = Path("demo_cpu_chart.png")
            chart = self.monitoring.business_intelligence.create_performance_chart(
                "system.cpu.percent", days=1, output_path=chart_path
            )
            if chart and chart_path.exists():
                print(f"\nPerformance chart saved to: {chart_path}")
            else:
                print("\nNo data available for chart generation")
        except Exception as e:
            print(f"\nChart generation skipped: {e}")
    
    def run_comprehensive_status_demo(self):
        """Show comprehensive system status"""
        print("\nComprehensive System Status")
        print("=" * 40)
        
        status = self.monitoring.get_status()
        
        print("Monitoring System Status:")
        print(f"  Health Monitor: {'Running' if status['health_monitor_running'] else 'Stopped'}")
        print(f"  Alert Rules: {status['active_alert_rules']}/{status['total_alert_rules']} active")
        print(f"  Metrics Buffer: {status['metrics_buffer_size']} entries")
        
        # Show alert rules
        print("\nConfigured Alert Rules:")
        for rule in self.monitoring.alert_manager.rules.values():
            status_text = "Enabled" if rule.enabled else "Disabled"
            last_triggered = rule.last_triggered.strftime('%H:%M:%S') if rule.last_triggered else "Never"
            print(f"  {rule.name} ({status_text}) - Last: {last_triggered}")
    
    def run_all_demos(self):
        """Run all monitoring and analytics demonstrations"""
        print("Universal Project - Monitoring & Analytics Demo")
        print("=" * 60)
        
        try:
            # Start monitoring system
            self.monitoring.start()
            
            # Run individual demos
            self.run_metrics_demo()
            self.run_user_analytics_demo()
            self.run_alert_demo()
            self.run_system_health_demo()
            self.run_business_intelligence_demo()
            self.run_comprehensive_status_demo()
            
            print("\nAll monitoring and analytics demos completed successfully!")
            
        except Exception as e:
            self.logger.error(f"Demo failed: {e}")
            print(f"Demo failed: {e}")
        
        finally:
            # Cleanup
            self.monitoring.stop()


def main():
    """Main demonstration function"""
    demo = MonitoringDemo()
    demo.run_all_demos()


if __name__ == "__main__":
    main()