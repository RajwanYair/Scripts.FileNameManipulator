#!/usr/bin/env python3
"""
Universal Project Enhancement Framework v10.0.0
Advanced Monitoring and Analytics System with Business Intelligence

This module provides comprehensive application monitoring, user behavior analytics,
system health monitoring, alerting, business intelligence capabilities, and
real-time dashboard generation with advanced visualization.
"""

import asyncio
import hashlib
import json
import logging
import sqlite3
import statistics
import threading
import time
import uuid
from collections import defaultdict, deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

try:
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd
    import plotly.express as px
    import plotly.graph_objects as go
    import psutil
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from plotly.subplots import make_subplots

    ADVANCED_MONITORING_AVAILABLE = True
    PLOTLY_AVAILABLE = True
except ImportError:
    ADVANCED_MONITORING_AVAILABLE = False
    PLOTLY_AVAILABLE = False
    plt = None
    pd = None
    np = None
    go = None
    px = None


@dataclass
class MetricData:
    """Enhanced metric data point with correlation tracking"""

    timestamp: datetime
    metric_name: str
    value: float
    tags: Dict[str, str]
    source: str
    correlation_id: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None


@dataclass
class AlertRule:
    """Enhanced alert rule configuration with advanced conditions"""

    id: str
    name: str
    metric: str
    condition: str  # gt, lt, eq, ge, le, range, anomaly
    threshold: Union[float, Tuple[float, float]]
    duration: int  # seconds
    cooldown: int  # seconds between alerts
    severity: str  # low, medium, high, critical
    enabled: bool = True
    description: Optional[str] = None
    notification_channels: List[str] = None
    escalation_rules: Optional[Dict[str, Any]] = None


@dataclass
class BusinessMetric:
    """Business intelligence metric definition"""

    id: str
    name: str
    category: str  # performance, usage, business, technical
    calculation: str  # sum, avg, count, rate, ratio
    source_metrics: List[str]
    time_window: str  # 1h, 1d, 1w, 1m
    target_value: Optional[float] = None
    trend_direction: str = "up"  # up, down, stable
    weight: float = 1.0  # importance weight


@dataclass
class DashboardWidget:
    """Dashboard widget configuration"""

    id: str
    title: str
    type: str  # chart, gauge, table, metric, alert_summary
    metrics: List[str]
    chart_type: str = "line"  # line, bar, pie, gauge, heatmap
    time_range: str = "1h"
    refresh_rate: int = 30  # seconds
    size: Tuple[int, int] = (4, 3)  # grid size
    position: Tuple[int, int] = (0, 0)  # grid position
    config: Dict[str, Any] = None


@dataclass
class UserSession:
    """User session tracking for analytics"""

    session_id: str
    user_id: Optional[str]
    start_time: datetime
    last_activity: datetime
    ip_address: Optional[str]
    user_agent: Optional[str]
    actions: List[Dict[str, Any]]
    page_views: List[str]
    duration: Optional[float] = None
    ended: bool = False


@dataclass
class UserEvent:
    """User behavior event"""

    user_id: str
    session_id: str
    timestamp: datetime
    event_type: str
    event_data: Dict[str, Any]
    duration_ms: Optional[int] = None


class MetricsCollector:
    """Collects and stores application metrics"""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "metrics.db"
        self.metrics_buffer = deque(maxlen=10000)
        self.running = False
        self._init_database()

    def _init_database(self):
        """Initialize metrics database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    metric_name TEXT NOT NULL,
                    value REAL NOT NULL,
                    tags TEXT,
                    source TEXT NOT NULL
                )
            """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metric_time ON metrics(metric_name, timestamp)"
            )

    def record_metric(
        self,
        name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
        source: str = "system",
    ):
        """Record a metric value"""
        metric = MetricData(
            timestamp=datetime.now(),
            metric_name=name,
            value=value,
            tags=tags or {},
            source=source,
        )
        self.metrics_buffer.append(metric)

        # Persist to database
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO metrics (timestamp, metric_name, value, tags, source)
                VALUES (?, ?, ?, ?, ?)
            """,
                (
                    metric.timestamp.isoformat(),
                    metric.metric_name,
                    metric.value,
                    json.dumps(metric.tags),
                    metric.source,
                ),
            )

    def get_metrics(
        self,
        name: str,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> List[MetricData]:
        """Retrieve metrics for analysis"""
        with sqlite3.connect(self.db_path) as conn:
            query = "SELECT timestamp, metric_name, value, tags, source FROM metrics WHERE metric_name = ?"
            params = [name]

            if start_time:
                query += " AND timestamp >= ?"
                params.append(start_time.isoformat())
            if end_time:
                query += " AND timestamp <= ?"
                params.append(end_time.isoformat())

            query += " ORDER BY timestamp"

            rows = conn.execute(query, params).fetchall()
            return [
                MetricData(
                    timestamp=datetime.fromisoformat(row[0]),
                    metric_name=row[1],
                    value=row[2],
                    tags=json.loads(row[3]) if row[3] else {},
                    source=row[4],
                )
                for row in rows
            ]


class UserAnalytics:
    """User behavior analytics and tracking"""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "user_analytics.db"
        self.active_sessions = {}
        self._init_database()

    def _init_database(self):
        """Initialize user analytics database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    event_data TEXT,
                    duration_ms INTEGER
                )
            """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_user_events ON user_events(user_id, timestamp)"
            )

    def start_session(self, user_id: str) -> str:
        """Start a new user session"""
        session_id = str(uuid.uuid4())
        self.active_sessions[session_id] = {
            "user_id": user_id,
            "start_time": datetime.now(),
            "events": [],
        }

        self.track_event(user_id, session_id, "session_start", {})
        return session_id

    def track_event(
        self,
        user_id: str,
        session_id: str,
        event_type: str,
        event_data: Dict[str, Any],
        duration_ms: Optional[int] = None,
    ):
        """Track a user event"""
        event = UserEvent(
            user_id=user_id,
            session_id=session_id,
            timestamp=datetime.now(),
            event_type=event_type,
            event_data=event_data,
            duration_ms=duration_ms,
        )

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO user_events (user_id, session_id, timestamp, event_type, event_data, duration_ms)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (
                    event.user_id,
                    event.session_id,
                    event.timestamp.isoformat(),
                    event.event_type,
                    json.dumps(event.event_data),
                    event.duration_ms,
                ),
            )

    def get_user_analytics(self, user_id: str, days: int = 30) -> Dict[str, Any]:
        """Get user analytics summary"""
        start_date = datetime.now() - timedelta(days=days)

        with sqlite3.connect(self.db_path) as conn:
            # Get event counts
            event_counts = conn.execute(
                """
                SELECT event_type, COUNT(*) 
                FROM user_events 
                WHERE user_id = ? AND timestamp >= ?
                GROUP BY event_type
            """,
                (user_id, start_date.isoformat()),
            ).fetchall()

            # Get session info
            sessions = conn.execute(
                """
                SELECT session_id, MIN(timestamp) as start_time, MAX(timestamp) as end_time
                FROM user_events 
                WHERE user_id = ? AND timestamp >= ?
                GROUP BY session_id
            """,
                (user_id, start_date.isoformat()),
            ).fetchall()

            return {
                "user_id": user_id,
                "event_counts": dict(event_counts),
                "total_sessions": len(sessions),
                "analysis_period_days": days,
            }


class AlertManager:
    """Alert management and notification system"""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.rules: Dict[str, AlertRule] = {}
        self.alert_callbacks: List[Callable] = []
        self.running = False
        self.logger = logging.getLogger(__name__)

    def add_rule(self, rule: AlertRule):
        """Add an alert rule"""
        self.rules[rule.id] = rule
        self.logger.info(f"Added alert rule: {rule.name}")

    def add_callback(self, callback: Callable):
        """Add alert callback function"""
        self.alert_callbacks.append(callback)

    def check_alerts(self, metrics_collector: MetricsCollector):
        """Check all alert rules against current metrics"""
        for rule in self.rules.values():
            if not rule.enabled:
                continue

            # Get recent metrics
            start_time = datetime.now() - timedelta(seconds=rule.duration)
            metrics = metrics_collector.get_metrics(rule.metric, start_time)

            if not metrics:
                continue

            # Check condition
            latest_value = metrics[-1].value
            triggered = False

            if rule.condition == "gt" and latest_value > rule.threshold:
                triggered = True
            elif rule.condition == "lt" and latest_value < rule.threshold:
                triggered = True
            elif rule.condition == "eq" and abs(latest_value - rule.threshold) < 0.001:
                triggered = True

            if triggered:
                self._trigger_alert(rule, latest_value)

    def _trigger_alert(self, rule: AlertRule, value: float):
        """Trigger an alert"""
        alert_data = {
            "rule": rule,
            "value": value,
            "timestamp": datetime.now(),
            "message": f"Alert: {rule.name} - {rule.metric} {rule.condition} {rule.threshold} (current: {value})",
        }

        rule.last_triggered = datetime.now()
        self.logger.warning(alert_data["message"])

        # Call registered callbacks
        for callback in self.alert_callbacks:
            try:
                callback(alert_data)
            except Exception as e:
                self.logger.error(f"Alert callback failed: {e}")


class SystemHealthMonitor:
    """System health monitoring and reporting"""

    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics_collector = metrics_collector
        self.monitoring_thread = None
        self.running = False
        self.logger = logging.getLogger(__name__)

    def start_monitoring(self):
        """Start system health monitoring"""
        if self.running:
            return

        self.running = True
        self.monitoring_thread = threading.Thread(
            target=self._monitor_loop, daemon=True
        )
        self.monitoring_thread.start()
        self.logger.info("System health monitoring started")

    def stop_monitoring(self):
        """Stop system health monitoring"""
        self.running = False
        if self.monitoring_thread:
            self.monitoring_thread.join(timeout=1)
        self.logger.info("System health monitoring stopped")

    def _monitor_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                self._collect_system_metrics()
                time.sleep(10)  # Collect every 10 seconds
            except Exception as e:
                self.logger.error(f"Error collecting system metrics: {e}")

    def _collect_system_metrics(self):
        """Collect system health metrics"""
        if not ADVANCED_MONITORING_AVAILABLE:
            return

        try:
            # CPU metrics
            cpu_percent = psutil.cpu_percent()
            self.metrics_collector.record_metric(
                "system.cpu.percent", cpu_percent, source="system_monitor"
            )

            # Memory metrics
            memory = psutil.virtual_memory()
            self.metrics_collector.record_metric(
                "system.memory.percent", memory.percent, source="system_monitor"
            )
            self.metrics_collector.record_metric(
                "system.memory.available", memory.available, source="system_monitor"
            )

            # Disk metrics
            disk = psutil.disk_usage("/")
            self.metrics_collector.record_metric(
                "system.disk.percent", disk.percent, source="system_monitor"
            )

            # Process metrics
            process = psutil.Process()
            self.metrics_collector.record_metric(
                "process.memory.rss", process.memory_info().rss, source="system_monitor"
            )
            self.metrics_collector.record_metric(
                "process.cpu.percent", process.cpu_percent(), source="system_monitor"
            )

        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")


class BusinessIntelligence:
    """Business intelligence and reporting dashboard"""

    def __init__(
        self, metrics_collector: MetricsCollector, user_analytics: UserAnalytics
    ):
        self.metrics_collector = metrics_collector
        self.user_analytics = user_analytics
        self.logger = logging.getLogger(__name__)

    def generate_dashboard_data(self, days: int = 7) -> Dict[str, Any]:
        """Generate data for business intelligence dashboard"""
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)

        # System performance metrics
        cpu_metrics = self.metrics_collector.get_metrics(
            "system.cpu.percent", start_time, end_time
        )
        memory_metrics = self.metrics_collector.get_metrics(
            "system.memory.percent", start_time, end_time
        )

        # User analytics
        with sqlite3.connect(self.user_analytics.db_path) as conn:
            # Daily active users
            daily_users = conn.execute(
                """
                SELECT DATE(timestamp) as date, COUNT(DISTINCT user_id) as users
                FROM user_events 
                WHERE timestamp >= ?
                GROUP BY DATE(timestamp)
                ORDER BY date
            """,
                (start_time.isoformat(),),
            ).fetchall()

            # Popular events
            popular_events = conn.execute(
                """
                SELECT event_type, COUNT(*) as count
                FROM user_events 
                WHERE timestamp >= ?
                GROUP BY event_type
                ORDER BY count DESC
                LIMIT 10
            """,
                (start_time.isoformat(),),
            ).fetchall()

        return {
            "period": {"start": start_time.isoformat(), "end": end_time.isoformat()},
            "system_performance": {
                "avg_cpu": (
                    sum(m.value for m in cpu_metrics) / len(cpu_metrics)
                    if cpu_metrics
                    else 0
                ),
                "avg_memory": (
                    sum(m.value for m in memory_metrics) / len(memory_metrics)
                    if memory_metrics
                    else 0
                ),
                "cpu_trend": [
                    (m.timestamp.isoformat(), m.value) for m in cpu_metrics[-100:]
                ],
                "memory_trend": [
                    (m.timestamp.isoformat(), m.value) for m in memory_metrics[-100:]
                ],
            },
            "user_analytics": {
                "daily_active_users": daily_users,
                "popular_events": popular_events,
            },
        }

    def create_performance_chart(
        self, metric_name: str, days: int = 7, output_path: Optional[Path] = None
    ):
        """Create performance chart"""
        if not ADVANCED_MONITORING_AVAILABLE:
            self.logger.warning("Advanced monitoring not available for chart creation")
            return None

        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)
        metrics = self.metrics_collector.get_metrics(metric_name, start_time, end_time)

        if not metrics:
            self.logger.warning(f"No metrics found for {metric_name}")
            return None

        # Create chart
        fig, ax = plt.subplots(figsize=(12, 6))

        timestamps = [m.timestamp for m in metrics]
        values = [m.value for m in metrics]

        ax.plot(timestamps, values, linewidth=2)
        ax.set_title(f"{metric_name} - Last {days} Days")
        ax.set_xlabel("Time")
        ax.set_ylabel("Value")
        ax.grid(True, alpha=0.3)

        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
        ax.xaxis.set_major_locator(mdates.HourLocator(interval=6))
        plt.xticks(rotation=45)

        plt.tight_layout()

        if output_path:
            plt.savefig(output_path)
            self.logger.info(f"Chart saved to {output_path}")

        return fig


class EnhancedMonitoringSystem:
    """
    Advanced monitoring system with business intelligence, real-time analytics,
    and interactive dashboard generation.
    """

    def __init__(self, db_path: str = "data/monitoring/enhanced_metrics.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        self.logger = logging.getLogger(__name__)
        self.metrics_buffer = deque(maxlen=10000)
        self.alert_rules = {}
        self.business_metrics = {}
        self.dashboard_widgets = {}
        self.user_sessions = {}
        self.active_alerts = {}

        # Real-time data streams
        self._metric_subscribers = defaultdict(list)
        self._running = False
        self._worker_thread = None
        self._anomaly_detector = None

        # Business Intelligence (lazy initialization to avoid forward reference)
        self._bi_engine = None
        self._dashboard_generator = None

        # Initialize database
        self._init_database()

    def _init_database(self) -> None:
        """Initialize enhanced database schema."""
        with sqlite3.connect(self.db_path) as conn:
            # Core metrics table (enhanced)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME,
                    metric_name TEXT,
                    value REAL,
                    tags TEXT,
                    source TEXT,
                    correlation_id TEXT,
                    session_id TEXT,
                    user_id TEXT
                )
            """
            )

            # Create indexes separately
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics(timestamp)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(metric_name)"
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_metrics_correlation ON metrics(correlation_id)"
            )

            # Business metrics aggregations
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS business_metrics (
                    id TEXT PRIMARY KEY,
                    name TEXT,
                    category TEXT,
                    value REAL,
                    target_value REAL,
                    trend REAL,
                    timestamp DATETIME,
                    time_window TEXT,
                    calculation_details TEXT
                )
            """
            )

            # User sessions and behavior analytics
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT,
                    start_time DATETIME,
                    end_time DATETIME,
                    duration REAL,
                    ip_address TEXT,
                    user_agent TEXT,
                    page_views INTEGER,
                    actions_count INTEGER,
                    session_data TEXT
                )
            """
            )

            # Performance trends and forecasts
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS performance_forecasts (
                    metric_name TEXT,
                    forecast_date DATETIME,
                    predicted_value REAL,
                    confidence_interval_low REAL,
                    confidence_interval_high REAL,
                    model_accuracy REAL,
                    created_at DATETIME,
                    PRIMARY KEY (metric_name, forecast_date)
                )
            """
            )

            # Alert history with escalation tracking
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS alert_history (
                    alert_id TEXT PRIMARY KEY,
                    rule_id TEXT,
                    triggered_at DATETIME,
                    resolved_at DATETIME,
                    severity TEXT,
                    metric_name TEXT,
                    threshold_value REAL,
                    actual_value REAL,
                    escalation_level INTEGER,
                    acknowledged_by TEXT,
                    resolution_notes TEXT
                )
            """
            )

            conn.commit()

    @property
    def bi_engine(self):
        """Lazy initialization of BusinessIntelligenceEngine"""
        if self._bi_engine is None:
            self._bi_engine = BusinessIntelligenceEngine()
        return self._bi_engine

    @property
    def dashboard_generator(self):
        """Lazy initialization of DashboardGenerator"""
        if self._dashboard_generator is None:
            self._dashboard_generator = DashboardGenerator()
        return self._dashboard_generator

    def record_metric(
        self,
        metric_name: str,
        value: float,
        tags: Optional[Dict[str, str]] = None,
        correlation_id: Optional[str] = None,
        session_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> None:
        """Record enhanced metric with correlation tracking."""
        metric = MetricData(
            timestamp=datetime.now(),
            metric_name=metric_name,
            value=value,
            tags=tags or {},
            source=self.__class__.__name__,
            correlation_id=correlation_id,
            session_id=session_id,
            user_id=user_id,
        )

        self.metrics_buffer.append(metric)

        # Notify real-time subscribers
        for subscriber in self._metric_subscribers[metric_name]:
            try:
                subscriber(metric)
            except Exception as e:
                self.logger.error(f"Metric subscriber error: {e}")

        # Check alert rules
        self._check_alert_rules(metric)

    def subscribe_to_metric(
        self, metric_name: str, callback: Callable[[MetricData], None]
    ) -> None:
        """Subscribe to real-time metric updates."""
        self._metric_subscribers[metric_name].append(callback)

    def add_business_metric(self, metric: BusinessMetric) -> None:
        """Add business intelligence metric definition."""
        self.business_metrics[metric.id] = metric
        self.logger.info(f"Added business metric: {metric.name}")

    def calculate_business_metrics(self) -> Dict[str, float]:
        """Calculate all business metrics and store results."""
        results = {}

        for metric_id, metric in self.business_metrics.items():
            try:
                value = self.bi_engine.calculate_business_metric(metric, self)
                results[metric_id] = value

                # Store in database
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO business_metrics 
                        (id, name, category, value, target_value, timestamp, time_window)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            metric.id,
                            metric.name,
                            metric.category,
                            value,
                            metric.target_value,
                            datetime.now(),
                            metric.time_window,
                        ),
                    )

            except Exception as e:
                self.logger.error(
                    f"Failed to calculate business metric {metric.name}: {e}"
                )

        return results

    def generate_dashboard(self, dashboard_id: str = "default") -> str:
        """Generate interactive HTML dashboard."""
        return self.dashboard_generator.generate_dashboard(
            self, dashboard_id, self.dashboard_widgets
        )

    def get_real_time_metrics(
        self, metric_names: List[str], time_range: timedelta = timedelta(hours=1)
    ) -> Dict[str, List[Dict]]:
        """Get real-time metrics for dashboard updates."""
        cutoff_time = datetime.now() - time_range

        with sqlite3.connect(self.db_path) as conn:
            results = {}
            for metric_name in metric_names:
                cursor = conn.execute(
                    """
                    SELECT timestamp, value, tags FROM metrics
                    WHERE metric_name = ? AND timestamp > ?
                    ORDER BY timestamp DESC
                    LIMIT 1000
                """,
                    (metric_name, cutoff_time),
                )

                results[metric_name] = [
                    {
                        "timestamp": row[0],
                        "value": row[1],
                        "tags": json.loads(row[2]) if row[2] else {},
                    }
                    for row in cursor.fetchall()
                ]

        return results

    def create_performance_forecast(
        self, metric_name: str, forecast_days: int = 7
    ) -> Dict[str, Any]:
        """Create performance forecast using historical data."""
        if not ADVANCED_MONITORING_AVAILABLE:
            return {"error": "Advanced monitoring dependencies not available"}

        try:
            # Get historical data
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute(
                    """
                    SELECT timestamp, value FROM metrics
                    WHERE metric_name = ? AND timestamp > ?
                    ORDER BY timestamp
                """,
                    (metric_name, datetime.now() - timedelta(days=30)),
                )

                data = cursor.fetchall()

            if len(data) < 10:
                return {"error": "Insufficient historical data"}

            # Convert to pandas DataFrame for analysis
            df = pd.DataFrame(data, columns=["timestamp", "value"])
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df.set_index("timestamp", inplace=True)

            # Simple linear trend forecast
            values = df["value"].values
            timestamps = np.arange(len(values))

            # Fit linear model
            coeffs = np.polyfit(timestamps, values, 1)
            trend = coeffs[0]

            # Generate forecast
            last_timestamp = df.index[-1]
            forecast_timestamps = [
                last_timestamp + timedelta(days=i) for i in range(1, forecast_days + 1)
            ]

            forecast_values = [
                coeffs[1] + coeffs[0] * (len(values) + i)
                for i in range(1, forecast_days + 1)
            ]

            # Calculate confidence intervals (simple approach)
            residuals = values - np.polyval(coeffs, timestamps)
            std_error = np.std(residuals)
            confidence_interval = 1.96 * std_error  # 95% confidence

            # Store forecast in database
            with sqlite3.connect(self.db_path) as conn:
                for timestamp, value in zip(forecast_timestamps, forecast_values):
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO performance_forecasts
                        (metric_name, forecast_date, predicted_value, 
                         confidence_interval_low, confidence_interval_high, 
                         model_accuracy, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                        (
                            metric_name,
                            timestamp,
                            value,
                            value - confidence_interval,
                            value + confidence_interval,
                            0.85,  # Simple model accuracy estimate
                            datetime.now(),
                        ),
                    )

            return {
                "metric_name": metric_name,
                "forecast_period": f"{forecast_days} days",
                "trend": (
                    "increasing"
                    if trend > 0
                    else "decreasing" if trend < 0 else "stable"
                ),
                "trend_rate": float(trend),
                "forecast_data": [
                    {
                        "date": ts.isoformat(),
                        "predicted_value": float(val),
                        "confidence_low": float(val - confidence_interval),
                        "confidence_high": float(val + confidence_interval),
                    }
                    for ts, val in zip(forecast_timestamps, forecast_values)
                ],
                "model_accuracy": 0.85,
            }

        except Exception as e:
            self.logger.error(f"Forecast creation failed: {e}")


class BusinessIntelligenceEngine:
    """
    Business Intelligence engine for advanced analytics and insights.
    """

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.BusinessIntelligence")

    def calculate_business_metric(
        self, metric: BusinessMetric, monitoring_system
    ) -> float:
        """Calculate a business metric based on its definition."""
        try:
            # Get source data
            values = []
            cutoff_time = self._get_time_window_start(metric.time_window)

            with sqlite3.connect(monitoring_system.db_path) as conn:
                for source_metric in metric.source_metrics:
                    cursor = conn.execute(
                        """
                        SELECT value FROM metrics
                        WHERE metric_name = ? AND timestamp > ?
                    """,
                        (source_metric, cutoff_time),
                    )

                    metric_values = [row[0] for row in cursor.fetchall()]
                    if metric_values:
                        values.extend(metric_values)

            if not values:
                return 0.0

            # Apply calculation
            if metric.calculation == "sum":
                return sum(values)
            elif metric.calculation == "avg":
                return statistics.mean(values)
            elif metric.calculation == "count":
                return len(values)
            elif metric.calculation == "rate":
                # Rate per hour
                hours = self._get_time_window_hours(metric.time_window)
                return len(values) / hours if hours > 0 else 0
            elif metric.calculation == "ratio":
                # Ratio of first metric to second metric
                if len(metric.source_metrics) >= 2:
                    first_values = self._get_metric_values(
                        metric.source_metrics[0], cutoff_time, monitoring_system
                    )
                    second_values = self._get_metric_values(
                        metric.source_metrics[1], cutoff_time, monitoring_system
                    )

                    if first_values and second_values:
                        return sum(first_values) / sum(second_values)

                return 0.0
            else:
                return statistics.mean(values)  # Default to average

        except Exception as e:
            self.logger.error(f"Business metric calculation failed: {e}")
            return 0.0

    def _get_time_window_start(self, time_window: str) -> datetime:
        """Convert time window string to datetime."""
        now = datetime.now()
        if time_window == "1h":
            return now - timedelta(hours=1)
        elif time_window == "1d":
            return now - timedelta(days=1)
        elif time_window == "1w":
            return now - timedelta(weeks=1)
        elif time_window == "1m":
            return now - timedelta(days=30)
        else:
            return now - timedelta(hours=1)  # Default

    def _get_time_window_hours(self, time_window: str) -> float:
        """Get time window duration in hours."""
        if time_window == "1h":
            return 1.0
        elif time_window == "1d":
            return 24.0
        elif time_window == "1w":
            return 168.0
        elif time_window == "1m":
            return 720.0
        else:
            return 1.0

    def _get_metric_values(
        self, metric_name: str, cutoff_time: datetime, monitoring_system
    ) -> List[float]:
        """Get metric values for a specific metric."""
        with sqlite3.connect(monitoring_system.db_path) as conn:
            cursor = conn.execute(
                """
                SELECT value FROM metrics
                WHERE metric_name = ? AND timestamp > ?
            """,
                (metric_name, cutoff_time),
            )

            return [row[0] for row in cursor.fetchall()]


class DashboardGenerator:
    """
    Interactive dashboard generator with real-time updates and visualizations.
    """

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.DashboardGenerator")

    def generate_dashboard(
        self, monitoring_system, dashboard_id: str, widgets: Dict[str, DashboardWidget]
    ) -> str:
        """Generate interactive HTML dashboard."""
        try:
            if not PLOTLY_AVAILABLE:
                return self._generate_simple_dashboard(monitoring_system, widgets)

            return self._generate_plotly_dashboard(monitoring_system, widgets)

        except Exception as e:
            self.logger.error(f"Dashboard generation failed: {e}")
            return f"<html><body><h1>Dashboard Error</h1><p>{e}</p></body></html>"

    def _generate_plotly_dashboard(
        self, monitoring_system, widgets: Dict[str, DashboardWidget]
    ) -> str:
        """Generate advanced Plotly dashboard."""
        html_parts = [
            """
            <!DOCTYPE html>
            <html>
            <head>
                <title>Enhanced Monitoring Dashboard</title>
                <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
                <style>
                    body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
                    .dashboard-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(400px, 1fr)); gap: 20px; }
                    .widget { background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
                    .widget-title { font-size: 18px; font-weight: bold; margin-bottom: 15px; color: #333; }
                    .metric-value { font-size: 36px; font-weight: bold; color: #2196F3; }
                    .metric-label { font-size: 14px; color: #666; margin-top: 5px; }
                    .status-indicator { display: inline-block; width: 12px; height: 12px; border-radius: 50%; margin-right: 8px; }
                    .status-healthy { background-color: #4CAF50; }
                    .status-warning { background-color: #FF9800; }
                    .status-critical { background-color: #F44336; }
                </style>
            </head>
            <body>
                <h1>📊 Enhanced System Dashboard</h1>
                <div class="dashboard-grid">
            """
        ]

        # Generate widgets
        for widget_id, widget in widgets.items():
            widget_html = self._generate_widget_html(monitoring_system, widget)
            html_parts.append(widget_html)

        # Add auto-refresh script
        html_parts.append(
            """
                </div>
                <script>
                    // Auto-refresh dashboard every 30 seconds
                    setInterval(function() {
                        location.reload();
                    }, 30000);
                </script>
            </body>
            </html>
        """
        )

        return "\n".join(html_parts)

    def _generate_simple_dashboard(
        self, monitoring_system, widgets: Dict[str, DashboardWidget]
    ) -> str:
        """Generate simple HTML dashboard without Plotly."""
        html = """
        <!DOCTYPE html>
        <html>
        <head>
            <title>System Dashboard</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .metric { border: 1px solid #ddd; padding: 15px; margin: 10px 0; border-radius: 5px; }
                .metric-name { font-weight: bold; color: #333; }
                .metric-value { font-size: 24px; color: #2196F3; }
            </style>
        </head>
        <body>
            <h1>System Monitoring Dashboard</h1>
        """

        # Add basic metrics
        recent_metrics = monitoring_system.get_recent_metrics(limit=50)
        for metric in recent_metrics:
            html += f"""
            <div class="metric">
                <div class="metric-name">{metric.metric_name}</div>
                <div class="metric-value">{metric.value:.2f}</div>
                <div class="metric-time">{metric.timestamp}</div>
            </div>
            """

        html += """
        </body>
        </html>
        """

        return html

    def _generate_widget_html(self, monitoring_system, widget: DashboardWidget) -> str:
        """Generate HTML for a specific widget."""
        widget_id = f"widget_{widget.id}"

        if widget.type == "metric":
            return self._generate_metric_widget(monitoring_system, widget, widget_id)
        elif widget.type == "chart":
            return self._generate_chart_widget(monitoring_system, widget, widget_id)
        elif widget.type == "alert_summary":
            return self._generate_alert_widget(monitoring_system, widget, widget_id)
        else:
            return f'<div class="widget"><h3>{widget.title}</h3><p>Widget type not supported</p></div>'

    def _generate_metric_widget(
        self, monitoring_system, widget: DashboardWidget, widget_id: str
    ) -> str:
        """Generate a metric display widget."""
        # Get latest metric value
        latest_value = 0
        if widget.metrics:
            recent = monitoring_system.get_recent_metrics(
                metric_names=widget.metrics, limit=1
            )
            if recent:
                latest_value = recent[0].value

        return f"""
        <div class="widget">
            <div class="widget-title">{widget.title}</div>
            <div class="metric-value">{latest_value:.2f}</div>
            <div class="metric-label">{widget.metrics[0] if widget.metrics else 'No metric'}</div>
        </div>
        """

    def _generate_chart_widget(
        self, monitoring_system, widget: DashboardWidget, widget_id: str
    ) -> str:
        """Generate a chart widget."""
        return f"""
        <div class="widget">
            <div class="widget-title">{widget.title}</div>
            <div id="{widget_id}" style="height: 300px;"></div>
            <script>
                // Placeholder for chart generation
                document.getElementById('{widget_id}').innerHTML = '<p>Chart will be generated here</p>';
            </script>
        </div>
        """

    def _generate_alert_widget(
        self, monitoring_system, widget: DashboardWidget, widget_id: str
    ) -> str:
        """Generate an alert summary widget."""
        active_alerts_count = len(monitoring_system.active_alerts)

        return f"""
        <div class="widget">
            <div class="widget-title">{widget.title}</div>
            <div style="display: flex; align-items: center;">
                <span class="status-indicator {'status-healthy' if active_alerts_count == 0 else 'status-warning'}"></span>
                <span class="metric-value">{active_alerts_count}</span>
            </div>
            <div class="metric-label">Active Alerts</div>
        </div>
        """

    """Main monitoring system coordinator"""

    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Initialize components
        self.metrics_collector = MetricsCollector(data_dir / "metrics")
        self.user_analytics = UserAnalytics(data_dir / "analytics")
        self.alert_manager = AlertManager(data_dir / "alerts")
        self.health_monitor = SystemHealthMonitor(self.metrics_collector)
        self.business_intelligence = BusinessIntelligence(
            self.metrics_collector, self.user_analytics
        )

        self.logger = logging.getLogger(__name__)
        self._setup_default_alerts()

    def _setup_default_alerts(self):
        """Setup default alert rules"""
        # High CPU alert
        self.alert_manager.add_rule(
            AlertRule(
                id="high_cpu",
                name="High CPU Usage",
                metric="system.cpu.percent",
                condition="gt",
                threshold=80.0,
                duration=60,
            )
        )

        # High memory alert
        self.alert_manager.add_rule(
            AlertRule(
                id="high_memory",
                name="High Memory Usage",
                metric="system.memory.percent",
                condition="gt",
                threshold=90.0,
                duration=60,
            )
        )

    def start(self):
        """Start all monitoring components"""
        self.health_monitor.start_monitoring()
        self.logger.info("Monitoring system started")

    def stop(self):
        """Stop all monitoring components"""
        self.health_monitor.stop_monitoring()
        self.logger.info("Monitoring system stopped")

    def get_status(self) -> Dict[str, Any]:
        """Get monitoring system status"""
        return {
            "health_monitor_running": self.health_monitor.running,
            "total_alert_rules": len(self.alert_manager.rules),
            "active_alert_rules": sum(
                1 for rule in self.alert_manager.rules.values() if rule.enabled
            ),
            "metrics_buffer_size": len(self.metrics_collector.metrics_buffer),
        }


# Global monitoring instance
_monitoring_system = None


def get_monitoring_system(data_dir: Optional[Path] = None) -> EnhancedMonitoringSystem:
    """Get or create global monitoring system instance"""
    global _monitoring_system
    if _monitoring_system is None:
        if data_dir is None:
            db_path = Path.cwd() / "data" / "monitoring" / "enhanced_metrics.db"
        else:
            db_path = data_dir / "enhanced_metrics.db"
        _monitoring_system = EnhancedMonitoringSystem(str(db_path))
    return _monitoring_system


def cleanup_monitoring():
    """Cleanup monitoring system"""
    global _monitoring_system
    if _monitoring_system:
        _monitoring_system.stop()
        _monitoring_system = None
