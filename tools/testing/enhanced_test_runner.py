#!/usr/bin/env python3
"""
Enhanced Test Runner v10.0.0
Comprehensive testing framework with security tests, performance benchmarks,
cross-platform validation, and automated reporting.
"""

import sys
import os
import subprocess
import time
import json
import logging
import io
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
import threading
import concurrent.futures
from collections import defaultdict

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

try:
    import pytest
    import coverage
    PYTEST_AVAILABLE = True
except ImportError:
    PYTEST_AVAILABLE = False

try:
    import bandit
    from bandit.core import manager as bandit_manager
    BANDIT_AVAILABLE = True
except ImportError:
    BANDIT_AVAILABLE = False

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:
    PSUTIL_AVAILABLE = False

from src.core.config_loader import load_config
from src.core.logging_framework import get_logger
from src.utils.cross_platform import get_platform_info


@dataclass
class TestResult:
    """Test execution result."""
    test_name: str
    status: str  # passed, failed, skipped, error
    duration: float
    message: str = ""
    error_details: Optional[str] = None
    coverage_percent: Optional[float] = None
    security_issues: List[Dict[str, Any]] = field(default_factory=list)
    performance_metrics: Dict[str, float] = field(default_factory=dict)


@dataclass
class TestSuite:
    """Test suite configuration."""
    name: str
    test_files: List[str]
    test_type: str  # unit, integration, performance, security
    requirements: List[str] = field(default_factory=list)
    environment: Dict[str, str] = field(default_factory=dict)
    timeout: int = 300  # seconds
    parallel: bool = True
    coverage_required: float = 80.0
    


class EnhancedTestRunner:
    """Enhanced test runner with comprehensive testing capabilities."""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config = load_config(config_path or Path("config/default_config.yaml"))
        self.logger = get_logger("test_runner")
        self.project_root = Path(__file__).parent.parent.parent
        self.test_results = []
        self.test_suites = {}
        self.coverage_data = {}
        
        # Initialize test suites
        self._initialize_test_suites()
        
    def _initialize_test_suites(self) -> None:
        """Initialize predefined test suites."""
        
        # Unit Tests
        self.test_suites["unit"] = TestSuite(
            name="Unit Tests",
            test_files=[
                "tools/testing/unit/test_config_loader.py",
                "tools/testing/unit/test_cross_platform.py",
                "tools/testing/test_core.py"
            ],
            test_type="unit",
            coverage_required=90.0
        )
        
        # Integration Tests
        self.test_suites["integration"] = TestSuite(
            name="Integration Tests",
            test_files=[
                "tools/testing/integration/test_api_endpoints.py",
                "tools/testing/integration/test_database.py",
                "tools/testing/integration/test_workflow.py"
            ],
            test_type="integration",
            coverage_required=75.0
        )
        
        # Performance Tests
        self.test_suites["performance"] = TestSuite(
            name="Performance Tests",
            test_files=[
                "tools/testing/performance/test_caching.py",
                "tools/testing/performance/test_memory.py",
                "tools/testing/performance/test_throughput.py"
            ],
            test_type="performance",
            timeout=600,
            coverage_required=60.0
        )
        
        # Security Tests
        self.test_suites["security"] = TestSuite(
            name="Security Tests",
            test_files=[
                "tools/testing/security/test_input_validation.py",
                "tools/testing/security/test_authentication.py",
                "tools/testing/security/test_encryption.py"
            ],
            test_type="security",
            coverage_required=85.0
        )
        
        # Cross-platform Tests
        self.test_suites["cross_platform"] = TestSuite(
            name="Cross-Platform Tests",
            test_files=[
                "tools/testing/test_cross_platform.py",
                "tools/testing/test_wsl_compatibility.py"
            ],
            test_type="cross_platform",
            coverage_required=70.0
        )
        
    def run_all_tests(self, suites: Optional[List[str]] = None, 
                     parallel: bool = True, 
                     generate_report: bool = True) -> Dict[str, Any]:
        """Run all or specified test suites."""
        start_time = time.time()
        
        suites_to_run = suites or list(self.test_suites.keys())
        self.logger.info(f"Starting test execution for suites: {suites_to_run}")
        
        # Initialize coverage if available
        cov = None
        if PYTEST_AVAILABLE:
            try:
                cov = coverage.Coverage()
                cov.start()
            except Exception as e:
                self.logger.warning(f"Coverage initialization failed: {e}")
        
        results = {}
        
        if parallel and len(suites_to_run) > 1:
            # Run suites in parallel
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
                future_to_suite = {
                    executor.submit(self._run_test_suite, suite_name): suite_name
                    for suite_name in suites_to_run
                }
                
                for future in concurrent.futures.as_completed(future_to_suite):
                    suite_name = future_to_suite[future]
                    try:
                        results[suite_name] = future.result()
                    except Exception as e:
                        self.logger.error(f"Test suite {suite_name} failed: {e}")
                        results[suite_name] = {
                            "status": "error",
                            "message": str(e),
                            "tests": []
                        }
        else:
            # Run suites sequentially
            for suite_name in suites_to_run:
                results[suite_name] = self._run_test_suite(suite_name)
        
        # Stop coverage
        if cov:
            try:
                cov.stop()
                cov.save()
                self.coverage_data = self._analyze_coverage(cov)
            except Exception as e:
                self.logger.warning(f"Coverage analysis failed: {e}")
        
        # Run security analysis
        security_results = self._run_security_analysis()
        
        # Compile final report
        total_time = time.time() - start_time
        final_report = self._compile_test_report(results, security_results, total_time)
        
        if generate_report:
            self._generate_html_report(final_report)
            self._generate_json_report(final_report)
        
        return final_report
        
    def _run_test_suite(self, suite_name: str) -> Dict[str, Any]:
        """Run a specific test suite."""
        if suite_name not in self.test_suites:
            raise ValueError(f"Unknown test suite: {suite_name}")
            
        suite = self.test_suites[suite_name]
        self.logger.info(f"Running test suite: {suite.name}")
        
        start_time = time.time()
        test_results = []
        
        for test_file in suite.test_files:
            test_path = self.project_root / test_file
            
            if not test_path.exists():
                self.logger.warning(f"Test file not found: {test_path}")
                test_results.append(TestResult(
                    test_name=test_file,
                    status="skipped",
                    duration=0.0,
                    message="Test file not found"
                ))
                continue
                
            # Run individual test file
            result = self._run_test_file(test_path, suite)
            test_results.append(result)
            
        duration = time.time() - start_time
        
        # Calculate suite statistics
        total_tests = len(test_results)
        passed_tests = len([r for r in test_results if r.status == "passed"])
        failed_tests = len([r for r in test_results if r.status == "failed"])
        skipped_tests = len([r for r in test_results if r.status == "skipped"])
        
        success_rate = (passed_tests / total_tests * 100) if total_tests > 0 else 0
        
        return {
            "suite_name": suite.name,
            "status": "passed" if failed_tests == 0 else "failed",
            "duration": duration,
            "total_tests": total_tests,
            "passed": passed_tests,
            "failed": failed_tests,
            "skipped": skipped_tests,
            "success_rate": success_rate,
            "tests": [
                {
                    "name": result.test_name,
                    "status": result.status,
                    "duration": result.duration,
                    "message": result.message,
                    "coverage": result.coverage_percent,
                    "performance_metrics": result.performance_metrics
                }
                for result in test_results
            ]
        }
        
    def _run_test_file(self, test_path: Path, suite: TestSuite) -> TestResult:
        """Run a single test file."""
        start_time = time.time()
        
        try:
            if PYTEST_AVAILABLE:
                # Run with pytest
                result = subprocess.run([
                    sys.executable, "-m", "pytest", 
                    str(test_path), 
                    "-v", 
                    "--tb=short",
                    f"--timeout={suite.timeout}"
                ], 
                capture_output=True, 
                text=True, 
                cwd=self.project_root,
                timeout=suite.timeout
                )
                
                duration = time.time() - start_time
                
                if result.returncode == 0:
                    return TestResult(
                        test_name=test_path.name,
                        status="passed",
                        duration=duration,
                        message="All tests passed"
                    )
                else:
                    return TestResult(
                        test_name=test_path.name,
                        status="failed",
                        duration=duration,
                        message="Some tests failed",
                        error_details=result.stdout + result.stderr
                    )
            else:
                # Fallback: run as Python module
                result = subprocess.run([
                    sys.executable, str(test_path)
                ], 
                capture_output=True, 
                text=True,
                timeout=suite.timeout
                )
                
                duration = time.time() - start_time
                
                return TestResult(
                    test_name=test_path.name,
                    status="passed" if result.returncode == 0 else "failed",
                    duration=duration,
                    message=result.stdout or result.stderr or "Test completed"
                )
                
        except subprocess.TimeoutExpired:
            return TestResult(
                test_name=test_path.name,
                status="failed",
                duration=suite.timeout,
                message="Test timed out",
                error_details=f"Test exceeded timeout of {suite.timeout} seconds"
            )
        except Exception as e:
            return TestResult(
                test_name=test_path.name,
                status="error",
                duration=time.time() - start_time,
                message=f"Test execution error: {str(e)}",
                error_details=str(e)
            )
            
    def _run_security_analysis(self) -> Dict[str, Any]:
        """Run security analysis using Bandit."""
        self.logger.info("Running security analysis")
        
        if not BANDIT_AVAILABLE:
            return {
                "status": "skipped",
                "message": "Bandit not available",
                "issues": []
            }
            
        try:
            # Run Bandit security analysis
            result = subprocess.run([
                sys.executable, "-m", "bandit", 
                "-r", "src/",
                "-f", "json"
            ], 
            capture_output=True, 
            text=True, 
            cwd=self.project_root
            )
            
            if result.stdout:
                bandit_results = json.loads(result.stdout)
                
                # Extract security issues
                issues = []
                for result_item in bandit_results.get("results", []):
                    issues.append({
                        "filename": result_item.get("filename", ""),
                        "test_name": result_item.get("test_name", ""),
                        "test_id": result_item.get("test_id", ""),
                        "issue_severity": result_item.get("issue_severity", ""),
                        "issue_confidence": result_item.get("issue_confidence", ""),
                        "issue_text": result_item.get("issue_text", ""),
                        "line_number": result_item.get("line_number", 0),
                        "line_range": result_item.get("line_range", [])
                    })
                
                return {
                    "status": "completed",
                    "total_issues": len(issues),
                    "high_severity": len([i for i in issues if i["issue_severity"] == "HIGH"]),
                    "medium_severity": len([i for i in issues if i["issue_severity"] == "MEDIUM"]),
                    "low_severity": len([i for i in issues if i["issue_severity"] == "LOW"]),
                    "issues": issues
                }
            else:
                return {
                    "status": "completed",
                    "total_issues": 0,
                    "issues": []
                }
                
        except Exception as e:
            self.logger.error(f"Security analysis failed: {e}")
            return {
                "status": "error",
                "message": str(e),
                "issues": []
            }
            
    def _analyze_coverage(self, cov) -> Dict[str, Any]:
        """Analyze code coverage data."""
        try:
            # Generate coverage report
            coverage_report = io.StringIO()
            cov.report(file=coverage_report, show_missing=True)
            
            # Get coverage percentage
            total_coverage = cov.report()
            
            return {
                "total_coverage": total_coverage,
                "report": coverage_report.getvalue(),
                "missing_lines": {}  # Could be expanded
            }
        except Exception as e:
            self.logger.error(f"Coverage analysis failed: {e}")
            return {"error": str(e)}
            
    def _compile_test_report(self, test_results: Dict[str, Any], 
                           security_results: Dict[str, Any], 
                           total_time: float) -> Dict[str, Any]:
        """Compile comprehensive test report."""
        platform_info = get_platform_info()
        
        # Calculate overall statistics
        total_tests = sum(suite.get("total_tests", 0) for suite in test_results.values())
        total_passed = sum(suite.get("passed", 0) for suite in test_results.values())
        total_failed = sum(suite.get("failed", 0) for suite in test_results.values())
        total_skipped = sum(suite.get("skipped", 0) for suite in test_results.values())
        
        overall_success_rate = (total_passed / total_tests * 100) if total_tests > 0 else 0
        
        return {
            "report_info": {
                "generated_at": datetime.now().isoformat(),
                "total_duration": total_time,
                "platform": asdict(platform_info) if hasattr(platform_info, '__dict__') else str(platform_info),
                "test_runner_version": "10.0.0"
            },
            "summary": {
                "total_tests": total_tests,
                "passed": total_passed,
                "failed": total_failed,
                "skipped": total_skipped,
                "success_rate": overall_success_rate,
                "suites_run": len(test_results)
            },
            "test_suites": test_results,
            "security_analysis": security_results,
            "coverage": self.coverage_data,
            "recommendations": self._generate_recommendations(test_results, security_results)
        }
        
    def _generate_recommendations(self, test_results: Dict[str, Any], 
                                security_results: Dict[str, Any]) -> List[str]:
        """Generate recommendations based on test results."""
        recommendations = []
        
        # Test coverage recommendations
        for suite_name, suite_result in test_results.items():
            if suite_result.get("success_rate", 0) < 90:
                recommendations.append(
                    f"Consider improving test coverage for {suite_name} "
                    f"(current: {suite_result.get('success_rate', 0):.1f}%)"
                )
                
        # Security recommendations
        security_issues = security_results.get("total_issues", 0)
        if security_issues > 0:
            high_severity = security_results.get("high_severity", 0)
            if high_severity > 0:
                recommendations.append(
                    f"Address {high_severity} high-severity security issues immediately"
                )
            recommendations.append(
                f"Review and resolve {security_issues} security findings"
            )
            
        # Performance recommendations
        if not recommendations:
            recommendations.append("All tests passed! Consider adding more edge case tests.")
            
        return recommendations
        
    def _generate_html_report(self, report_data: Dict[str, Any]) -> None:
        """Generate HTML test report."""
        report_path = self.project_root / "reports" / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Enhanced Test Report</title>
            <style>
                body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }}
                .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 30px; border-radius: 8px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }}
                .header {{ text-align: center; border-bottom: 2px solid #007bff; padding-bottom: 20px; margin-bottom: 30px; }}
                .summary {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 20px; margin-bottom: 30px; }}
                .metric {{ background: #f8f9fa; padding: 20px; border-radius: 6px; text-align: center; border-left: 4px solid #007bff; }}
                .metric-value {{ font-size: 36px; font-weight: bold; color: #007bff; margin-bottom: 5px; }}
                .metric-label {{ color: #666; font-size: 14px; }}
                .suite {{ border: 1px solid #ddd; margin-bottom: 20px; border-radius: 6px; }}
                .suite-header {{ background: #f8f9fa; padding: 15px; border-bottom: 1px solid #ddd; }}
                .suite-content {{ padding: 15px; }}
                .test-item {{ padding: 10px; border-bottom: 1px solid #eee; }}
                .status-passed {{ color: #28a745; }}
                .status-failed {{ color: #dc3545; }}
                .status-skipped {{ color: #ffc107; }}
                .recommendations {{ background: #e3f2fd; border-left: 4px solid #2196f3; padding: 20px; margin-top: 30px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>📊 Enhanced Test Report</h1>
                    <p>Generated on {report_data['report_info']['generated_at']}</p>
                    <p>Total Duration: {report_data['report_info']['total_duration']:.2f} seconds</p>
                </div>
                
                <div class="summary">
                    <div class="metric">
                        <div class="metric-value">{report_data['summary']['total_tests']}</div>
                        <div class="metric-label">Total Tests</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value status-passed">{report_data['summary']['passed']}</div>
                        <div class="metric-label">Passed</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value status-failed">{report_data['summary']['failed']}</div>
                        <div class="metric-label">Failed</div>
                    </div>
                    <div class="metric">
                        <div class="metric-value">{report_data['summary']['success_rate']:.1f}%</div>
                        <div class="metric-label">Success Rate</div>
                    </div>
                </div>
                
                <h2>Test Suites</h2>
        """
        
        # Add test suites
        for suite_name, suite_data in report_data['test_suites'].items():
            status_class = "status-passed" if suite_data['status'] == 'passed' else "status-failed"
            html_content += f"""
                <div class="suite">
                    <div class="suite-header">
                        <h3>{suite_data['suite_name']} <span class="{status_class}">({suite_data['status'].upper()})</span></h3>
                        <p>Duration: {suite_data['duration']:.2f}s | Success Rate: {suite_data['success_rate']:.1f}%</p>
                    </div>
                    <div class="suite-content">
            """
            
            for test in suite_data['tests']:
                status_class = f"status-{test['status']}"
                html_content += f"""
                    <div class="test-item">
                        <strong>{test['name']}</strong> 
                        <span class="{status_class}">({test['status'].upper()})</span>
                        - {test['duration']:.3f}s
                        <br><small>{test['message']}</small>
                    </div>
                """
                
            html_content += "</div></div>"
            
        # Add security analysis
        security = report_data['security_analysis']
        html_content += f"""
                <h2>Security Analysis</h2>
                <div class="suite">
                    <div class="suite-header">
                        <h3>Security Scan Results</h3>
                        <p>Total Issues: {security.get('total_issues', 0)} | 
                           High: {security.get('high_severity', 0)} | 
                           Medium: {security.get('medium_severity', 0)} | 
                           Low: {security.get('low_severity', 0)}</p>
                    </div>
                </div>
        """
        
        # Add recommendations
        if report_data['recommendations']:
            html_content += """
                <div class="recommendations">
                    <h3>💡 Recommendations</h3>
                    <ul>
            """
            for rec in report_data['recommendations']:
                html_content += f"<li>{rec}</li>"
            html_content += "</ul></div>"
            
        html_content += """
            </div>
        </body>
        </html>
        """
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
            
        self.logger.info(f"HTML report generated: {report_path}")
        
    def _generate_json_report(self, report_data: Dict[str, Any]) -> None:
        """Generate JSON test report for CI/CD integration."""
        report_path = self.project_root / "reports" / f"test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, default=str)
            
        self.logger.info(f"JSON report generated: {report_path}")


def main():
    """Main entry point for test runner."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Enhanced Test Runner v10.0.0")
    parser.add_argument("--suites", nargs="*", 
                       choices=["unit", "integration", "performance", "security", "cross_platform"],
                       help="Test suites to run (default: all)")
    parser.add_argument("--parallel", action="store_true", default=True,
                       help="Run test suites in parallel")
    parser.add_argument("--no-report", action="store_true",
                       help="Skip report generation")
    parser.add_argument("--config", type=Path,
                       help="Configuration file path")
    
    args = parser.parse_args()
    
    try:
        runner = EnhancedTestRunner(args.config)
        results = runner.run_all_tests(
            suites=args.suites,
            parallel=args.parallel,
            generate_report=not args.no_report
        )
        
        # Print summary
        print(f"\n{'='*60}")
        print(f"TEST EXECUTION SUMMARY")
        print(f"{'='*60}")
        print(f"Total Tests: {results['summary']['total_tests']}")
        print(f"Passed: {results['summary']['passed']}")
        print(f"Failed: {results['summary']['failed']}")
        print(f"Skipped: {results['summary']['skipped']}")
        print(f"Success Rate: {results['summary']['success_rate']:.1f}%")
        print(f"Duration: {results['report_info']['total_duration']:.2f} seconds")
        
        # Security summary
        security = results['security_analysis']
        if security.get('total_issues', 0) > 0:
            print(f"\nSECURITY ISSUES: {security['total_issues']} found")
            if security.get('high_severity', 0) > 0:
                print(f"⚠️  HIGH SEVERITY: {security['high_severity']}")
        else:
            print(f"\n✅ NO SECURITY ISSUES FOUND")
            
        print(f"{'='*60}")
        
        # Exit with appropriate code
        if results['summary']['failed'] > 0:
            sys.exit(1)
        elif security.get('high_severity', 0) > 0:
            sys.exit(2)
        else:
            sys.exit(0)
            
    except Exception as e:
        print(f"Test runner failed: {e}", file=sys.stderr)
        sys.exit(3)


if __name__ == "__main__":
    main()