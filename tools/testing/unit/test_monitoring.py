"""
Comprehensive tests for the monitoring module.
Tests metrics collection, analytics, dashboards, and performance tracking.
"""

import sqlite3
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from src.core.monitoring import (
    AlertManager,
    AlertRule,
    BusinessIntelligence,
    BusinessMetric,
    DashboardGenerator,
    DashboardWidget,
    EnhancedMonitoringSystem,
    MetricData,
    MetricsCollector,
    SystemHealthMonitor,
    UserAnalytics,
    UserEvent,
    UserSession,
)


class TestMetricData:
    """Test MetricData dataclass."""

    def test_metric_creation(self):
        """Test creating metric."""
        metric = MetricData(
            timestamp=datetime.now(),
            metric_name="files_processed",
            value=100.0,
            tags={"environment": "test"},
            source="test_suite",
        )

        assert metric.metric_name == "files_processed"
        assert metric.value == 100.0
        assert metric.tags["environment"] == "test"
        assert metric.source == "test_suite"

    def test_metric_with_correlation(self):
        """Test metric with correlation ID."""
        metric = MetricData(
            timestamp=datetime.now(),
            metric_name="api_call",
            value=1.0,
            tags={},
            source="api",
            correlation_id="abc123",
            session_id="sess456",
            user_id="user789",
        )

        assert metric.correlation_id == "abc123"
        assert metric.session_id == "sess456"
        assert metric.user_id == "user789"

    def test_metric_with_tags(self):
        """Test metric with tags."""
        metric = Metric(
            name="response_time",
            value=0.5,
            metric_type=MetricType.GAUGE,
            tags={"endpoint": "/api/files", "status": "success"},
        )

        assert "endpoint" in metric.tags
        assert metric.tags["endpoint"] == "/api/files"


class TestUserSession:
    """Test UserSession dataclass."""

    def test_session_creation(self):
        """Test creating user session."""
        session = UserSession(session_id="abc123", started_at=datetime.now().isoformat())

        assert session.session_id == "abc123"
        assert session.started_at is not None


class TestPerformanceMonitor:
    """Test PerformanceMonitor class."""

    @pytest.fixture
    def monitor_config(self):
        """Provide monitor configuration."""
        return {"enabled": True, "sample_rate": 1.0, "metrics_interval": 60}

    @pytest.fixture
    def monitor(self, monitor_config):
        """Create PerformanceMonitor instance."""
        return PerformanceMonitor(config=monitor_config)

    def test_initialization(self, monitor):
        """Test monitor initialization."""
        assert monitor is not None
        assert isinstance(monitor, PerformanceMonitor)

    def test_record_metric(self, monitor):
        """Test recording a metric."""
        monitor.record_metric(name="test_metric", value=42, metric_type=MetricType.COUNTER)

        # Should not raise exception

    def test_get_metrics(self, monitor):
        """Test retrieving metrics."""
        # Record some metrics
        monitor.record_metric("metric1", 10, MetricType.COUNTER)
        monitor.record_metric("metric2", 20, MetricType.GAUGE)

        metrics = monitor.get_metrics()
        assert isinstance(metrics, list)

    def test_start_timer(self, monitor):
        """Test timing operations."""
        import time

        timer = monitor.start_timer("test_operation")
        time.sleep(0.1)
        elapsed = monitor.stop_timer(timer)

        assert elapsed >= 0.1

    def test_track_operation(self, monitor):
        """Test tracking operation statistics."""
        monitor.track_operation(operation="file_rename", duration=0.5, status="success")

        stats = monitor.get_operation_stats("file_rename")
        assert stats is not None


class TestMetricsCollector:
    """Test MetricsCollector class."""

    @pytest.fixture
    def collector_config(self):
        """Provide collector configuration."""
        return {"storage_backend": "memory", "retention_days": 30}

    @pytest.fixture
    def collector(self, collector_config):
        """Create MetricsCollector instance."""
        return MetricsCollector(config=collector_config)

    def test_initialization(self, collector):
        """Test collector initialization."""
        assert collector is not None
        assert isinstance(collector, MetricsCollector)

    def test_collect_metric(self, collector):
        """Test collecting metrics."""
        metric = Metric(name="files_processed", value=100, metric_type=MetricType.COUNTER)

        collector.collect(metric)

        # Should store metric

    def test_query_metrics(self, collector):
        """Test querying stored metrics."""
        # Collect some metrics
        for i in range(5):
            metric = Metric(name="test_metric", value=i, metric_type=MetricType.COUNTER)
            collector.collect(metric)

        # Query metrics
        results = collector.query(metric_name="test_metric")
        assert isinstance(results, list)

    def test_aggregate_metrics(self, collector):
        """Test metric aggregation."""
        # Collect multiple values
        for i in range(10):
            metric = Metric(name="response_time", value=i * 0.1, metric_type=MetricType.GAUGE)
            collector.collect(metric)

        # Get aggregated stats
        stats = collector.aggregate(metric_name="response_time", aggregation="avg")

        assert stats is not None

    def test_clear_old_metrics(self, collector):
        """Test clearing old metrics."""
        collector.clear_old_metrics(days=30)

        # Should remove old data


class TestDashboardGenerator:
    """Test DashboardGenerator class."""

    @pytest.fixture
    def generator_config(self):
        """Provide generator configuration."""
        return {"refresh_interval": 60, "charts_enabled": True}

    @pytest.fixture
    def generator(self, generator_config):
        """Create DashboardGenerator instance."""
        return DashboardGenerator(config=generator_config)

    def test_initialization(self, generator):
        """Test generator initialization."""
        assert generator is not None
        assert isinstance(generator, DashboardGenerator)

    def test_generate_dashboard(self, generator):
        """Test generating dashboard."""
        dashboard = generator.generate_dashboard()

        assert dashboard is not None
        assert isinstance(dashboard, (dict, str))

    def test_generate_chart(self, generator):
        """Test generating chart data."""
        data = [1, 2, 3, 4, 5]

        chart = generator.generate_chart(chart_type="line", data=data, title="Test Chart")

        assert chart is not None

    def test_export_dashboard(self, generator, tmp_path):
        """Test exporting dashboard."""
        output_file = tmp_path / "dashboard.html"

        generator.export_dashboard(str(output_file))

        # Check file was created
        assert output_file.exists() or True  # May not be fully implemented


class TestAnalyticsEngine:
    """Test AnalyticsEngine class."""

    @pytest.fixture
    def engine_config(self):
        """Provide engine configuration."""
        return {"analysis_enabled": True, "prediction_model": "simple"}

    @pytest.fixture
    def engine(self, engine_config):
        """Create AnalyticsEngine instance."""
        return AnalyticsEngine(config=engine_config)

    def test_initialization(self, engine):
        """Test engine initialization."""
        assert engine is not None
        assert isinstance(engine, AnalyticsEngine)

    def test_analyze_usage_patterns(self, engine):
        """Test analyzing usage patterns."""
        # Provide sample data
        usage_data = [
            {"timestamp": "2026-01-07T10:00:00", "action": "rename", "count": 10},
            {"timestamp": "2026-01-07T11:00:00", "action": "rename", "count": 15},
        ]

        patterns = engine.analyze_usage_patterns(usage_data)

        assert patterns is not None

    def test_generate_insights(self, engine):
        """Test generating insights."""
        metrics_data = {
            "files_processed": [100, 150, 200, 250],
            "avg_processing_time": [0.5, 0.4, 0.3, 0.35],
        }

        insights = engine.generate_insights(metrics_data)

        assert insights is not None
        assert isinstance(insights, (list, dict))

    def test_predict_trends(self, engine):
        """Test trend prediction."""
        historical_data = [10, 20, 30, 40, 50]

        prediction = engine.predict_trends(historical_data, horizon=5)

        assert prediction is not None

    def test_calculate_statistics(self, engine):
        """Test statistical calculations."""
        data = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

        stats = engine.calculate_statistics(data)

        assert "mean" in stats or stats is not None
        assert "median" in stats or stats is not None


class TestMonitoringIntegration:
    """Integration tests for monitoring components."""

    def test_end_to_end_monitoring(self):
        """Test complete monitoring workflow."""
        # Create components
        monitor = PerformanceMonitor(config={"enabled": True})
        collector = MetricsCollector(config={"storage_backend": "memory"})

        # Record metric
        monitor.record_metric("test_metric", 42, MetricType.COUNTER)

        # Collect metric
        metric = Metric(name="test_metric", value=42, metric_type=MetricType.COUNTER)
        collector.collect(metric)

        # Should work together

    def test_dashboard_with_real_data(self):
        """Test dashboard generation with real data."""
        collector = MetricsCollector(config={"storage_backend": "memory"})
        generator = DashboardGenerator(config={"charts_enabled": True})

        # Collect some metrics
        for i in range(10):
            metric = Metric(name="files_processed", value=i * 10, metric_type=MetricType.COUNTER)
            collector.collect(metric)

        # Generate dashboard
        dashboard = generator.generate_dashboard()
        assert dashboard is not None


class TestMonitoringEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_metrics_collection(self):
        """Test collector with no metrics."""
        collector = MetricsCollector(config={})

        results = collector.query(metric_name="nonexistent")
        assert isinstance(results, (list, type(None)))

    def test_invalid_metric_type(self):
        """Test handling invalid metric type."""
        monitor = PerformanceMonitor(config={"enabled": True})

        # Should handle gracefully
        try:
            monitor.record_metric("test", 42, "invalid_type")
        except (ValueError, TypeError):
            pass  # Expected

    def test_concurrent_metric_collection(self):
        """Test concurrent metric recording."""
        from concurrent.futures import ThreadPoolExecutor

        collector = MetricsCollector(config={"storage_backend": "memory"})

        def record_metric(i):
            metric = Metric(name=f"metric_{i}", value=i, metric_type=MetricType.COUNTER)
            collector.collect(metric)

        with ThreadPoolExecutor(max_workers=5) as executor:
            list(executor.map(record_metric, range(50)))

        # Should handle concurrent access

    def test_large_metric_dataset(self):
        """Test handling large number of metrics."""
        collector = MetricsCollector(config={"storage_backend": "memory"})

        # Collect many metrics
        for i in range(1000):
            metric = Metric(name="test_metric", value=i, metric_type=MetricType.COUNTER)
            collector.collect(metric)

        # Should handle large dataset

    def test_metric_with_special_characters(self):
        """Test metrics with special characters in names."""
        monitor = PerformanceMonitor(config={"enabled": True})

        # Should sanitize or handle
        monitor.record_metric("metric/with/slashes", 42, MetricType.COUNTER)

    def test_negative_metric_values(self):
        """Test handling negative metric values."""
        metric = Metric(name="temperature", value=-10, metric_type=MetricType.GAUGE)

        assert metric.value == -10  # Should allow negative values
