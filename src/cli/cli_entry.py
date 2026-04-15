"""
Unified CLI entry point with comprehensive command routing and help.
Implements the universal framework's single entry point pattern.
"""

import argparse
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Import core components
from src.core.config_loader import ConfigurationError, load_config
from src.core.logging_framework import get_logger, setup_logging_from_config
from src.utils.cross_platform import get_platform_info


@dataclass
class CommandResult:
    """Result of command execution."""

    success: bool
    message: str = ""
    exit_code: int = 0
    data: Optional[Dict[str, Any]] = None


class BaseCommand:
    """Base class for CLI commands."""

    def __init__(self, config: Dict[str, Any], logger):
        self.config = config
        self.logger = logger

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute the command. Override in subclasses."""
        raise NotImplementedError("Subclasses must implement execute method")

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add command-specific arguments. Override in subclasses."""
        pass


class InfoCommand(BaseCommand):
    """Command to display system and application information."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument(
            "--detailed", action="store_true", help="Show detailed system information"
        )
        parser.add_argument(
            "--config", action="store_true", help="Show current configuration"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Display system and application information."""
        platform_info = get_platform_info()
        app_info = self.config.get("application", {})

        info_lines = [
            f"Application: {app_info.get('name', 'Unknown')} v{app_info.get('version', '0.0.0')}",
            f"Environment: {app_info.get('environment', 'default')}",
            f"Platform: {platform_info.system} {platform_info.release}",
            f"Architecture: {platform_info.machine} ({platform_info.architecture})",
            f"Python: {platform_info.python_version}",
        ]

        if args.detailed:
            info_lines.extend(
                [
                    f"Processor: {platform_info.processor}",
                    f"WSL: {platform_info.is_wsl}",
                    f"Docker: {platform_info.is_docker}",
                    f"VM: {platform_info.is_vm}",
                    f"Admin: {platform_info.is_windows and 'Unknown' or 'Check needed'}",
                ]
            )

        if args.config:
            info_lines.append("\nCurrent Configuration:")
            self._add_config_info(info_lines, self.config)

        return CommandResult(success=True, message="\n".join(info_lines))

    def _add_config_info(
        self, lines: List[str], config: Dict[str, Any], prefix: str = "  "
    ) -> None:
        """Add configuration information to info lines."""
        for key, value in config.items():
            if isinstance(value, dict):
                lines.append(f"{prefix}{key}:")
                self._add_config_info(lines, value, prefix + "  ")
            else:
                lines.append(f"{prefix}{key}: {value}")


class ConfigCommand(BaseCommand):
    """Command to manage configuration."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        subparsers = parser.add_subparsers(dest="config_action", required=True)

        # Show config
        show_parser = subparsers.add_parser("show", help="Show current configuration")
        show_parser.add_argument("--key", help="Show specific configuration key")

        # Validate config
        validate_parser = subparsers.add_parser(
            "validate", help="Validate configuration"
        )
        validate_parser.add_argument("--file", help="Configuration file to validate")

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute configuration management command."""
        if args.config_action == "show":
            return self._show_config(args)
        elif args.config_action == "validate":
            return self._validate_config(args)
        else:
            return CommandResult(
                success=False,
                message=f"Unknown config action: {args.config_action}",
                exit_code=1,
            )

    def _show_config(self, args: argparse.Namespace) -> CommandResult:
        """Show configuration."""
        if args.key:
            # Show specific key
            keys = args.key.split(".")
            value = self.config
            try:
                for key in keys:
                    value = value[key]
                return CommandResult(success=True, message=f"{args.key}: {value}")
            except KeyError:
                return CommandResult(
                    success=False,
                    message=f"Configuration key not found: {args.key}",
                    exit_code=1,
                )
        else:
            # Show all config
            import json

            return CommandResult(
                success=True, message=json.dumps(self.config, indent=2)
            )

    def _validate_config(self, args: argparse.Namespace) -> CommandResult:
        """Validate configuration."""
        try:
            if args.file:
                # Validate specific file
                config_path = Path(args.file)
                if not config_path.exists():
                    return CommandResult(
                        success=False,
                        message=f"Configuration file not found: {args.file}",
                        exit_code=1,
                    )
                # Load and validate the file
                load_config("default", config_path)
            else:
                # Validate current config
                pass  # Already validated during load

            return CommandResult(success=True, message="Configuration is valid")
        except ConfigurationError as e:
            return CommandResult(
                success=False,
                message=f"Configuration validation failed: {e.message}",
                exit_code=1,
            )


class DeduplicateCommand(BaseCommand):
    """Command to find and manage duplicate files."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("directory", help="Directory to scan for duplicates")
        parser.add_argument(
            "--strategy",
            choices=["smart", "quick", "full", "size"],
            default="smart",
            help="Deduplication strategy",
        )
        parser.add_argument("--export", help="Export results to file (json, csv, txt)")
        parser.add_argument(
            "--auto-delete",
            action="store_true",
            help="Automatically delete duplicates (keeps oldest)",
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Find duplicate files."""
        from src.core.deduplication import find_and_report_duplicates

        directory = Path(args.directory)
        if not directory.exists():
            return CommandResult(
                success=False,
                message=f"Directory not found: {args.directory}",
                exit_code=1,
            )

        self.logger.info(
            f"Scanning {directory} for duplicates using {args.strategy} strategy"
        )

        result = find_and_report_duplicates(directory, self.config, args.strategy)
        stats = result["stats"]
        duplicates = result["duplicates"]

        output_lines = [
            f"\nDuplicate Scan Results:",
            f"  Total duplicate files: {stats['total_duplicate_files']}",
            f"  Unique file groups: {stats['unique_file_count']}",
            f"  Wasted space: {stats['wasted_space_mb']} MB ({stats['wasted_space_gb']} GB)",
        ]

        if duplicates:
            output_lines.append(f"\nFound {len(duplicates)} groups of duplicates:")
            for i, (hash_val, sigs) in enumerate(list(duplicates.items())[:10], 1):
                output_lines.append(f"\n  Group {i} (Hash: {hash_val[:16]}...):")
                for sig in sigs[:5]:
                    output_lines.append(f"    - {sig.path}")
                if len(sigs) > 5:
                    output_lines.append(f"    ... and {len(sigs) - 5} more files")

            if len(duplicates) > 10:
                output_lines.append(f"\n  ... and {len(duplicates) - 10} more groups")

        # Export if requested
        if args.export:
            export_path = Path(args.export)
            format_type = export_path.suffix[1:] or "txt"
            result["engine"].export_duplicates(duplicates, export_path, format_type)
            output_lines.append(f"\nResults exported to {export_path}")

        return CommandResult(success=True, message="\n".join(output_lines), data=stats)


class AsyncProcessCommand(BaseCommand):
    """Command for high-performance async batch processing."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("directory", help="Directory to process")
        parser.add_argument(
            "--operation",
            required=True,
            choices=["sanitize", "rename", "organize"],
            help="Operation to perform",
        )
        parser.add_argument("--pattern", default="*", help="File pattern to match")
        parser.add_argument(
            "--recursive", action="store_true", help="Process recursively"
        )
        parser.add_argument(
            "--max-concurrent",
            type=int,
            default=10,
            help="Maximum concurrent operations",
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute async batch processing."""
        import asyncio

        from src.core.async_engine import process_directory_async
        from src.filename_manipulator import FilenameManipulator

        directory = Path(args.directory)
        if not directory.exists():
            return CommandResult(
                success=False,
                message=f"Directory not found: {args.directory}",
                exit_code=1,
            )

        # Create operation function
        manipulator = FilenameManipulator(self.config)

        def operation_func(file_path):
            if args.operation == "sanitize":
                new_name = manipulator.sanitize_filename(file_path.name)
                return {"original": file_path.name, "sanitized": new_name}
            return None

        # Update config with args
        config = self.config.copy()
        config["async_max_concurrent"] = args.max_concurrent

        # Run async processing
        self.logger.info(f"Starting async processing of {directory}")
        stats = asyncio.run(
            process_directory_async(
                directory, operation_func, config, args.pattern, args.recursive
            )
        )

        output_lines = [
            f"\nAsync Processing Results:",
            f"  Total tasks: {stats.total_tasks}",
            f"  Completed: {stats.completed}",
            f"  Failed: {stats.failed}",
            f"  Processing rate: {stats.tasks_per_second():.2f} files/sec",
            f"  Total bytes processed: {stats.total_bytes_processed / (1024**2):.2f} MB",
        ]

        return CommandResult(success=True, message="\n".join(output_lines))


class DatabaseCommand(BaseCommand):
    """Command to manage file metadata database."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        subparsers = parser.add_subparsers(dest="db_action", required=True)

        # Index directory
        index_parser = subparsers.add_parser("index", help="Index files in directory")
        index_parser.add_argument("directory", help="Directory to index")
        index_parser.add_argument("--recursive", action="store_true")

        # Search
        search_parser = subparsers.add_parser("search", help="Search indexed files")
        search_parser.add_argument("query", help="Search query")
        search_parser.add_argument("--limit", type=int, default=100)

        # Stats
        stats_parser = subparsers.add_parser("stats", help="Show database statistics")

        # Export
        export_parser = subparsers.add_parser("export", help="Export database")
        export_parser.add_argument("output", help="Output file path")

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute database command."""
        from src.core.database import DatabaseManager, FileRecord

        db = DatabaseManager(self.config)

        if args.db_action == "index":
            return self._index_directory(db, args)
        elif args.db_action == "search":
            return self._search_files(db, args)
        elif args.db_action == "stats":
            return self._show_stats(db, args)
        elif args.db_action == "export":
            return self._export_db(db, args)

        return CommandResult(
            success=False, message="Unknown database action", exit_code=1
        )

    def _index_directory(self, db: "DatabaseManager", args) -> CommandResult:
        """Index files in directory."""
        from src.core.deduplication import DeduplicationEngine

        directory = Path(args.directory)
        if not directory.exists():
            return CommandResult(
                success=False,
                message=f"Directory not found: {args.directory}",
                exit_code=1,
            )

        # Collect files
        if args.recursive:
            files = list(directory.rglob("*"))
        else:
            files = list(directory.glob("*"))

        files = [f for f in files if f.is_file()]

        self.logger.info(f"Indexing {len(files)} files...")

        # Index files with hash computation
        dedup = DeduplicationEngine(self.config)
        indexed_count = 0

        for file_path in files:
            try:
                sig = dedup.generate_signature(file_path)
                if sig:
                    record = FileRecord(
                        path=str(file_path),
                        filename=file_path.name,
                        size=sig.size,
                        hash_md5=sig.md5_hash,
                        hash_sha256=sig.sha256_hash,
                        created_at=datetime.fromtimestamp(
                            file_path.stat().st_ctime
                        ).isoformat(),
                        modified_at=datetime.fromtimestamp(
                            sig.modified_time
                        ).isoformat(),
                    )
                    db.add_file(record)
                    indexed_count += 1
            except Exception as e:
                self.logger.error(f"Error indexing {file_path}: {e}")

        return CommandResult(
            success=True, message=f"Successfully indexed {indexed_count} files"
        )

    def _search_files(self, db: "DatabaseManager", args) -> CommandResult:
        """Search for files."""
        results = db.search_files(args.query, args.limit)

        if not results:
            return CommandResult(success=True, message="No results found")

        output_lines = [f"\nFound {len(results)} matches:"]
        for record in results[:20]:
            output_lines.append(f"  - {record.path} ({record.size} bytes)")

        if len(results) > 20:
            output_lines.append(f"  ... and {len(results) - 20} more")

        return CommandResult(success=True, message="\n".join(output_lines))

    def _show_stats(self, db: "DatabaseManager", args) -> CommandResult:
        """Show database statistics."""
        stats = db.get_stats()

        output_lines = [
            "\nDatabase Statistics:",
            f"  Total files: {stats['total_files']}",
            f"  Unique files: {stats['unique_files']}",
            f"  Duplicate files: {stats['duplicate_count']}",
            f"  Total size: {stats['total_size_gb']} GB",
            f"  Total operations: {stats['total_operations']}",
        ]

        return CommandResult(success=True, message="\n".join(output_lines))

    def _export_db(self, db: "DatabaseManager", args) -> CommandResult:
        """Export database."""
        output_path = Path(args.output)
        db.export_to_json(output_path)
        return CommandResult(
            success=True, message=f"Database exported to {output_path}"
        )


class MonitoringCommand(BaseCommand):
    """Monitoring and analytics management command"""

    def get_name(self) -> str:
        return "monitoring"

    def get_description(self) -> str:
        return "Monitor system health and analytics"

    def add_arguments(self, parser: argparse.ArgumentParser):
        """Add monitoring command arguments"""
        subparsers = parser.add_subparsers(dest="monitoring_action", required=True)

        # System status
        status_parser = subparsers.add_parser(
            "status", help="Show monitoring system status"
        )

        # Metrics
        metrics_parser = subparsers.add_parser("metrics", help="Show system metrics")
        metrics_parser.add_argument("--metric", help="Specific metric to show")
        metrics_parser.add_argument(
            "--days", type=int, default=1, help="Days of data to show"
        )

        # User analytics
        analytics_parser = subparsers.add_parser(
            "analytics", help="Show user analytics"
        )
        analytics_parser.add_argument("--user", help="Specific user ID")
        analytics_parser.add_argument(
            "--days", type=int, default=7, help="Days of data to analyze"
        )

        # Alerts
        alerts_parser = subparsers.add_parser("alerts", help="Manage alerts")
        alert_action = alerts_parser.add_subparsers(dest="alert_action", required=True)
        alert_action.add_parser("list", help="List alert rules")
        alert_action.add_parser("check", help="Check alert conditions")

        # Dashboard
        dashboard_parser = subparsers.add_parser(
            "dashboard", help="Generate dashboard data"
        )
        dashboard_parser.add_argument(
            "--days", type=int, default=7, help="Days of data"
        )
        dashboard_parser.add_argument(
            "--format",
            choices=["json", "summary"],
            default="summary",
            help="Output format",
        )

        # Charts
        chart_parser = subparsers.add_parser(
            "chart", help="Generate performance charts"
        )
        chart_parser.add_argument("metric", help="Metric to chart")
        chart_parser.add_argument("--days", type=int, default=7, help="Days of data")
        chart_parser.add_argument("--output", help="Output file path")

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute monitoring command."""
        try:
            from src.core.monitoring import get_monitoring_system

            monitoring = get_monitoring_system()

            if args.monitoring_action == "status":
                return self._show_status(monitoring)
            elif args.monitoring_action == "metrics":
                return self._show_metrics(monitoring, args)
            elif args.monitoring_action == "analytics":
                return self._show_analytics(monitoring, args)
            elif args.monitoring_action == "alerts":
                return self._manage_alerts(monitoring, args)
            elif args.monitoring_action == "dashboard":
                return self._generate_dashboard(monitoring, args)
            elif args.monitoring_action == "chart":
                return self._generate_chart(monitoring, args)
            else:
                return CommandResult(
                    success=False,
                    message=f"Unknown monitoring action: {args.monitoring_action}",
                    exit_code=1,
                )

        except ImportError as e:
            return CommandResult(
                success=False,
                message=f"Monitoring system not available: {e}",
                exit_code=1,
            )
        except Exception as e:
            return CommandResult(
                success=False, message=f"Monitoring command failed: {e}", exit_code=1
            )

    def _show_status(self, monitoring) -> CommandResult:
        """Show monitoring system status"""
        status = monitoring.get_status()

        print("Monitoring System Status:")
        print(
            f"  Health Monitor: {'Running' if status['health_monitor_running'] else 'Stopped'}"
        )
        print(
            f"  Alert Rules: {status['active_alert_rules']}/{status['total_alert_rules']} active"
        )
        print(f"  Metrics Buffer: {status['metrics_buffer_size']} entries")

        return CommandResult(success=True, message="Status displayed")

    def _show_metrics(self, monitoring, args) -> CommandResult:
        """Show system metrics"""
        from datetime import datetime, timedelta

        if args.metric:
            # Show specific metric
            end_time = datetime.now()
            start_time = end_time - timedelta(days=args.days)
            metrics = monitoring.metrics_collector.get_metrics(
                args.metric, start_time, end_time
            )

            if not metrics:
                print(f"No data found for metric: {args.metric}")
                return CommandResult(success=True, message="No data available")

            print(f"Metric: {args.metric} (last {args.days} days)")
            print("-" * 50)

            # Show latest values
            recent_metrics = metrics[-10:] if len(metrics) > 10 else metrics
            for metric in recent_metrics:
                print(
                    f"  {metric.timestamp.strftime('%Y-%m-%d %H:%M:%S')}: {metric.value:.2f}"
                )

            # Statistics
            values = [m.value for m in metrics]
            print(f"\nStatistics:")
            print(f"  Count: {len(values)}")
            print(f"  Average: {sum(values) / len(values):.2f}")
            print(f"  Min: {min(values):.2f}")
            print(f"  Max: {max(values):.2f}")
        else:
            # Show available metrics
            print("Available metrics:")
            # This would require a method to list available metrics
            print("  Use --metric to specify a metric to view")
            print("  Common metrics: system.cpu.percent, system.memory.percent")

        return CommandResult(success=True, message="Metrics displayed")

    def _show_analytics(self, monitoring, args) -> CommandResult:
        """Show user analytics"""
        if args.user:
            analytics = monitoring.user_analytics.get_user_analytics(
                args.user, args.days
            )

            print(f"User Analytics: {args.user} (last {args.days} days)")
            print("-" * 50)
            print(f"Total Sessions: {analytics['total_sessions']}")
            print("Event Counts:")
            for event_type, count in analytics["event_counts"].items():
                print(f"  {event_type}: {count}")
        else:
            print("User analytics summary:")
            print("Use --user <user_id> to view specific user analytics")

        return CommandResult(success=True, message="Analytics displayed")

    def _manage_alerts(self, monitoring, args) -> CommandResult:
        """Manage alert rules"""
        if args.alert_action == "list":
            print("Alert Rules:")
            print("-" * 40)
            for rule in monitoring.alert_manager.rules.values():
                status = "Enabled" if rule.enabled else "Disabled"
                last_triggered = (
                    rule.last_triggered.strftime("%Y-%m-%d %H:%M:%S")
                    if rule.last_triggered
                    else "Never"
                )
                print(f"  {rule.name} ({status})")
                print(f"    Condition: {rule.metric} {rule.condition} {rule.threshold}")
                print(f"    Last triggered: {last_triggered}")
                print()
        elif args.alert_action == "check":
            print("Checking alert conditions...")
            monitoring.alert_manager.check_alerts(monitoring.metrics_collector)
            print("Alert check completed")

        return CommandResult(success=True, message="Alert management completed")

    def _generate_dashboard(self, monitoring, args) -> CommandResult:
        """Generate dashboard data"""
        dashboard_data = monitoring.business_intelligence.generate_dashboard_data(
            args.days
        )

        if args.format == "json":
            import json

            print(json.dumps(dashboard_data, indent=2, default=str))
        else:
            # Summary format
            print(f"Business Intelligence Dashboard (last {args.days} days)")
            print("=" * 60)

            # System performance
            perf = dashboard_data["system_performance"]
            print(f"System Performance:")
            print(f"  Average CPU: {perf['avg_cpu']:.1f}%")
            print(f"  Average Memory: {perf['avg_memory']:.1f}%")

            # User analytics
            analytics = dashboard_data["user_analytics"]
            print(f"\nUser Analytics:")
            print(
                f"  Daily Active Users: {len(analytics['daily_active_users'])} days of data"
            )
            print(f"  Popular Events:")
            for event, count in analytics["popular_events"][:5]:
                print(f"    {event}: {count}")

        return CommandResult(success=True, message="Dashboard generated")

    def _generate_chart(self, monitoring, args) -> CommandResult:
        """Generate performance chart"""
        from pathlib import Path

        output_path = Path(args.output) if args.output else None
        chart = monitoring.business_intelligence.create_performance_chart(
            args.metric, args.days, output_path
        )

        if chart:
            if output_path:
                print(f"Chart saved to: {output_path}")
            else:
                print(f"Chart generated for {args.metric}")
                print("Use --output to save the chart to a file")
        else:
            return CommandResult(
                success=False,
                message=f"Failed to generate chart for {args.metric}",
                exit_code=1,
            )

        return CommandResult(success=True, message="Chart generated")


class PerformanceCommand(BaseCommand):
    """Command to manage performance optimization and monitoring."""

    def add_arguments(self, parser: argparse.ArgumentParser) -> None:
        subparsers = parser.add_subparsers(dest="perf_action", required=True)

        # Show performance statistics
        stats_parser = subparsers.add_parser(
            "stats", help="Show performance statistics"
        )
        stats_parser.add_argument("--function", help="Show stats for specific function")
        stats_parser.add_argument("--export", help="Export stats to JSON file")

        # Performance report
        report_parser = subparsers.add_parser(
            "report", help="Generate performance report"
        )
        report_parser.add_argument(
            "--format", choices=["text", "json"], default="text", help="Report format"
        )

        # Cache management
        cache_parser = subparsers.add_parser("cache", help="Manage performance cache")
        cache_action = cache_parser.add_subparsers(dest="cache_action", required=True)
        cache_action.add_parser("stats", help="Show cache statistics")
        cache_action.add_parser("clear", help="Clear cache")

        # System monitoring
        system_parser = subparsers.add_parser("system", help="Show system performance")
        system_parser.add_argument(
            "--watch", action="store_true", help="Watch system metrics in real-time"
        )

        # Performance test/demo
        test_parser = subparsers.add_parser("test", help="Run performance tests")
        test_parser.add_argument(
            "--demo", action="store_true", help="Run performance demonstration"
        )

    def execute(self, args: argparse.Namespace) -> CommandResult:
        """Execute performance management command."""
        try:
            from src.core.monitoring import cleanup_monitoring, get_monitoring_system
            from src.core.performance import (
                cleanup_performance,
                get_performance_optimizer,
            )

            optimizer = get_performance_optimizer(self.config)

            if args.perf_action == "stats":
                return self._show_stats(optimizer, args)
            elif args.perf_action == "report":
                return self._generate_report(optimizer, args)
            elif args.perf_action == "cache":
                return self._manage_cache(optimizer, args)
            elif args.perf_action == "system":
                return self._show_system(optimizer, args)
            elif args.perf_action == "test":
                return self._run_tests(args)
            else:
                return CommandResult(
                    success=False,
                    message=f"Unknown performance action: {args.perf_action}",
                    exit_code=1,
                )

        except ImportError as e:
            return CommandResult(
                success=False,
                message=f"Performance optimization not available: {e}",
                exit_code=1,
            )
        except Exception as e:
            return CommandResult(
                success=False, message=f"Performance command failed: {e}", exit_code=1
            )

    def _show_stats(self, optimizer, args) -> CommandResult:
        """Show performance statistics."""
        stats = optimizer.monitor.get_function_stats(args.function)

        if not stats:
            return CommandResult(
                success=True, message="No performance statistics available yet"
            )

        if args.function:
            message = f"Performance Statistics for '{args.function}':\n"
        else:
            message = "Overall Performance Statistics:\n"

        message += f"  Call Count: {stats.get('call_count', 0)}\n"
        message += (
            f"  Average Execution Time: {stats.get('avg_execution_time', 0):.3f}s\n"
        )
        message += f"  Min Execution Time: {stats.get('min_execution_time', 0):.3f}s\n"
        message += f"  Max Execution Time: {stats.get('max_execution_time', 0):.3f}s\n"
        message += (
            f"  Average Memory Usage: {stats.get('avg_memory_usage', 0):,} bytes\n"
        )
        message += f"  Cache Hit Rate: {stats.get('cache_hit_rate', 0):.2%}"

        if args.export:
            import json
            from pathlib import Path

            export_path = Path(args.export)
            with open(export_path, "w") as f:
                json.dump(stats, f, indent=2)
            message += f"\n\nStatistics exported to: {export_path}"

        return CommandResult(success=True, message=message)

    def _generate_report(self, optimizer, args) -> CommandResult:
        """Generate performance report."""
        report = optimizer.get_performance_report()

        if args.format == "json":
            import json

            message = json.dumps(report, indent=2)
        else:
            # Text format
            cache_stats = report.get("cache_statistics", {})
            system_stats = report.get("system_statistics", {})

            message = "📊 Performance Report\n"
            message += "=" * 50 + "\n\n"

            message += "Cache Performance:\n"
            message += f"  Hit Rate: {cache_stats.get('hit_rate', 0):.2%}\n"
            message += f"  Cache Size: {cache_stats.get('size', 0)}/{cache_stats.get('max_size', 0)}\n"
            message += f"  Total Requests: {cache_stats.get('total_requests', 0)}\n\n"

            if system_stats:
                message += "System Performance:\n"
                message += f"  Current CPU: {system_stats.get('current_cpu', 0):.1f}%\n"
                message += (
                    f"  Current Memory: {system_stats.get('current_memory', 0):.1f}%\n"
                )
                message += f"  Average CPU: {system_stats.get('avg_cpu', 0):.1f}%\n"
                message += (
                    f"  Average Memory: {system_stats.get('avg_memory', 0):.1f}%\n\n"
                )

            recommendations = report.get("recommendations", [])
            if recommendations:
                message += "Recommendations:\n"
                for rec in recommendations:
                    message += f"  • {rec}\n"

        return CommandResult(success=True, message=message)

    def _manage_cache(self, optimizer, args) -> CommandResult:
        """Manage performance cache."""
        if args.cache_action == "stats":
            stats = optimizer.cache.stats()
            message = "Cache Statistics:\n"
            message += f"  Size: {stats['size']}/{stats['max_size']}\n"
            message += f"  Hit Rate: {stats['hit_rate']:.2%}\n"
            message += f"  Hits: {stats['hit_count']}\n"
            message += f"  Misses: {stats['miss_count']}\n"
            message += f"  Total Requests: {stats['total_requests']}\n"

            if stats["most_accessed"]:
                message += "\n  Most Accessed Items:\n"
                for key, count in list(stats["most_accessed"].items())[:5]:
                    message += f"    {key}: {count} accesses\n"

            return CommandResult(success=True, message=message)

        elif args.cache_action == "clear":
            optimizer.cache.clear()
            return CommandResult(success=True, message="Cache cleared successfully")

        return CommandResult(success=False, message="Unknown cache action", exit_code=1)

    def _show_system(self, optimizer, args) -> CommandResult:
        """Show system performance metrics."""
        system_stats = optimizer.monitor.get_system_stats()

        if not system_stats:
            return CommandResult(
                success=True,
                message="No system metrics available yet. Please wait a moment for data collection.",
            )

        message = "💻 System Performance Metrics\n"
        message += "=" * 40 + "\n"
        message += f"CPU Usage: {system_stats.get('current_cpu', 0):.1f}% (avg: {system_stats.get('avg_cpu', 0):.1f}%)\n"
        message += f"Memory Usage: {system_stats.get('current_memory', 0):.1f}% (avg: {system_stats.get('avg_memory', 0):.1f}%)\n"
        message += (
            f"Memory Available: {system_stats.get('memory_available', 0):,} bytes\n"
        )
        message += f"Process Count: {system_stats.get('process_count', 0)}\n"

        disk_usage = system_stats.get("disk_usage", {})
        if disk_usage:
            message += "\nDisk Usage:\n"
            for mount, usage in disk_usage.items():
                message += f"  {mount}: {usage:.1f}%\n"

        if args.watch:
            message += "\nNote: Use Ctrl+C to stop watching. Real-time monitoring available in web interface."

        return CommandResult(success=True, message=message)

    def _run_tests(self, args) -> CommandResult:
        """Run performance tests."""
        if args.demo:
            try:
                # Import and run the performance demo
                import subprocess
                import sys
                from pathlib import Path

                project_root = Path(__file__).parent.parent.parent
                demo_script = project_root / "tools" / "testing" / "test_performance.py"

                if demo_script.exists():
                    result = subprocess.run(
                        [sys.executable, str(demo_script)],
                        capture_output=True,
                        text=True,
                    )
                    if result.returncode == 0:
                        return CommandResult(success=True, message=result.stdout)
                    else:
                        return CommandResult(
                            success=False,
                            message=result.stderr,
                            exit_code=result.returncode,
                        )
                else:
                    return CommandResult(
                        success=False,
                        message="Performance demo script not found",
                        exit_code=1,
                    )
            except Exception as e:
                return CommandResult(
                    success=False,
                    message=f"Failed to run performance demo: {e}",
                    exit_code=1,
                )
        else:
            return CommandResult(
                success=True, message="Use --demo flag to run performance demonstration"
            )


class UniversalCLI:
    """
    Universal CLI implementation following the framework specifications.
    Provides unified entry point with comprehensive help and error handling.
    """

    def __init__(self):
        self.config = {}
        self.logger = None
        self.commands = {}

    def run(self, args: Optional[List[str]] = None) -> int:
        """Main CLI entry point."""
        try:
            # Parse initial arguments to get environment and config options
            parser = self._create_base_parser()

            # Parse known args first to handle global options
            parsed_args, remaining = parser.parse_known_args(args)

            # Load configuration
            self.config = self._load_configuration(parsed_args)

            # Setup logging
            self.logger = setup_logging_from_config(self.config)

            # Register commands
            self._register_commands()

            # Parse full arguments with commands
            full_parser = self._create_full_parser()
            final_args = full_parser.parse_args(args)

            # Execute command
            result = self._execute_command(final_args)

            # Output result
            if result.message:
                if result.success:
                    print(result.message)
                else:
                    print(f"Error: {result.message}", file=sys.stderr)

            # Check for collected errors
            if self.logger and self.logger.has_errors():
                error_summary = self.logger.get_error_summary()
                if error_summary["critical_errors"] > 0:
                    print(
                        f"\nCritical errors encountered: {error_summary['critical_errors']}",
                        file=sys.stderr,
                    )
                    return max(result.exit_code, 2)

            return result.exit_code

        except KeyboardInterrupt:
            print("\nOperation cancelled by user", file=sys.stderr)
            return 130
        except Exception as e:
            print(f"Unexpected error: {str(e)}", file=sys.stderr)
            if "--debug" in (args or sys.argv):
                import traceback

                traceback.print_exc()
            return 1

    def _create_base_parser(self) -> argparse.ArgumentParser:
        """Create base argument parser for global options."""
        parser = argparse.ArgumentParser(
            description="Universal Project Management Tool", add_help=False
        )

        parser.add_argument(
            "--config", type=Path, help="Path to user configuration file"
        )
        parser.add_argument(
            "--environment",
            "--env",
            default="default",
            help="Configuration environment (default: default)",
        )
        parser.add_argument("--debug", action="store_true", help="Enable debug output")
        parser.add_argument(
            "--quiet", "-q", action="store_true", help="Suppress non-essential output"
        )
        parser.add_argument("--version", action="version", version="%(prog)s 1.0.0")

        return parser

    def _create_full_parser(self) -> argparse.ArgumentParser:
        """Create full argument parser with all commands."""
        parser = argparse.ArgumentParser(
            description="Universal Project Management Tool",
            formatter_class=argparse.RawDescriptionHelpFormatter,
            epilog="""
Examples:
  %(prog)s info                    # Show system information
  %(prog)s info --detailed         # Show detailed system info
  %(prog)s config show             # Show current configuration
  %(prog)s config validate         # Validate configuration
  %(prog)s monitoring status       # Show monitoring system status
  %(prog)s monitoring metrics      # Show available metrics
  %(prog)s monitoring dashboard    # Generate business intelligence dashboard
  %(prog)s monitoring alerts list # List configured alert rules
  %(prog)s performance stats       # Show performance statistics
  %(prog)s performance report      # Generate performance report
  %(prog)s performance cache stats # Show cache statistics
  %(prog)s performance system      # Show system metrics
  %(prog)s performance test --demo # Run performance demonstration
  
For more help on a specific command, use:
  %(prog)s COMMAND --help
            """,
        )

        # Add global arguments
        self._add_global_arguments(parser)

        # Add subcommands
        subparsers = parser.add_subparsers(
            dest="command",
            title="Available Commands",
            description="Use these commands to interact with the application",
            help="Command to execute",
        )

        # Register command parsers
        for name, command_class in self.commands.items():
            cmd_parser = subparsers.add_parser(
                name, help=command_class.__doc__ or f"{name} command"
            )
            # Create temporary instance to get arguments
            temp_cmd = command_class(self.config, self.logger)
            temp_cmd.add_arguments(cmd_parser)

        return parser

    def _add_global_arguments(self, parser: argparse.ArgumentParser) -> None:
        """Add global arguments to parser."""
        parser.add_argument(
            "--config", type=Path, help="Path to user configuration file"
        )
        parser.add_argument(
            "--environment",
            "--env",
            default="default",
            help="Configuration environment (default: default)",
        )
        parser.add_argument("--debug", action="store_true", help="Enable debug output")
        parser.add_argument(
            "--quiet", "-q", action="store_true", help="Suppress non-essential output"
        )
        parser.add_argument("--version", action="version", version="1.0.0")

    def _load_configuration(self, args: argparse.Namespace) -> Dict[str, Any]:
        """Load configuration based on arguments."""
        try:
            cli_overrides = {}

            # Add debug override
            if hasattr(args, "debug") and args.debug:
                cli_overrides["logging"] = {"level": "DEBUG"}

            # Add quiet override
            if hasattr(args, "quiet") and args.quiet:
                cli_overrides["logging"] = {"level": "WARNING"}

            return load_config(
                environment=getattr(args, "environment", "default"),
                user_config=getattr(args, "config", None),
                cli_overrides=cli_overrides,
            )
        except ConfigurationError as e:
            print(f"Configuration error: {e.message}", file=sys.stderr)
            if e.suggestion:
                print(f"Suggestion: {e.suggestion}", file=sys.stderr)
            sys.exit(1)

    def _register_commands(self) -> None:
        """Register available commands."""
        self.commands = {
            "info": InfoCommand,
            "config": ConfigCommand,
            "monitoring": MonitoringCommand,
            "performance": PerformanceCommand,
            "deduplicate": DeduplicateCommand,
            "async-process": AsyncProcessCommand,
            "database": DatabaseCommand,
        }

    def _execute_command(self, args: argparse.Namespace) -> CommandResult:
        """Execute the specified command."""
        if not args.command:
            return CommandResult(
                success=False,
                message="No command specified. Use --help for available commands.",
                exit_code=1,
            )

        if args.command not in self.commands:
            return CommandResult(
                success=False, message=f"Unknown command: {args.command}", exit_code=1
            )

        # Create and execute command
        command_class = self.commands[args.command]
        command = command_class(self.config, self.logger)

        return command.execute(args)


# Global CLI instance
cli = UniversalCLI()


def run(args: Optional[List[str]] = None) -> int:
    """Run the CLI with optional arguments."""
    return cli.run(args)
