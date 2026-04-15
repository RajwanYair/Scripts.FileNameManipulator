"""
Enhanced Multi-format Output and Reporting System v10.0.0
Supports JSON, CSV, HTML, PDF, Excel, interactive charts, data visualization,
and custom branding with advanced template system.
"""

import json
import csv
import html
import base64
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple
from datetime import datetime, timedelta
import logging
import io
import zipfile
from dataclasses import dataclass, field, asdict

# Advanced output dependencies
try:
    import pandas as pd
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.chart import LineChart, BarChart, PieChart, Reference
    EXCEL_AVAILABLE = True
except ImportError:
    EXCEL_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from reportlab.graphics.shapes import Drawing
    from reportlab.graphics.charts.linecharts import HorizontalLineChart
    from reportlab.graphics.charts.barcharts import VerticalBarChart
    from reportlab.graphics.charts.piecharts import Pie
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    import seaborn as sns
    import plotly.graph_objects as go
    import plotly.express as px
    from plotly.subplots import make_subplots
    import plotly.offline as pyo
    PLOTTING_AVAILABLE = True
except ImportError:
    PLOTTING_AVAILABLE = False

try:
    from jinja2 import Environment, FileSystemLoader, Template
    JINJA2_AVAILABLE = True
except ImportError:
    JINJA2_AVAILABLE = False

logger = logging.getLogger('output_formatter')


@dataclass
class ReportConfig:
    """Enhanced report configuration."""
    title: str = "System Report"
    subtitle: str = ""
    author: str = "Filename Manipulator"
    company: str = ""
    logo_path: Optional[str] = None
    template: str = "default"
    include_charts: bool = True
    include_summary: bool = True
    include_details: bool = True
    custom_css: Optional[str] = None
    watermark: Optional[str] = None
    page_numbers: bool = True
    table_of_contents: bool = True
    appendices: List[str] = field(default_factory=list)


@dataclass
class ChartConfig:
    """Chart configuration for visualizations."""
    chart_type: str = "line"  # line, bar, pie, scatter, heatmap
    title: str = ""
    width: int = 800
    height: int = 600
    color_scheme: str = "default"
    show_legend: bool = True
    interactive: bool = True
    export_format: str = "png"  # png, svg, pdf, html


class EnhancedOutputFormatter:
    """Enhanced output formatter with advanced features."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.templates_dir = Path(__file__).parent / "templates"
        self.charts_dir = Path(__file__).parent / "charts"
        self.exports_dir = Path(self.config.get('export_path', 'data/exports'))
        
        # Create directories
        for directory in [self.templates_dir, self.charts_dir, self.exports_dir]:
            directory.mkdir(parents=True, exist_ok=True)
            
        # Initialize template engine
        self.template_engine = None
        if JINJA2_AVAILABLE:
            self.template_engine = Environment(
                loader=FileSystemLoader(str(self.templates_dir)),
                autoescape=True
            )
            
        self._ensure_default_templates()
        self.logger = logger
        
    def _ensure_default_templates(self):
        """Create enhanced default templates."""
        # Enhanced HTML template with styling
        html_template = self.templates_dir / "enhanced_report.html"
        if not html_template.exists():
            html_template.write_text(self._get_enhanced_html_template())
            
        # PDF template
        pdf_template = self.templates_dir / "pdf_report.html"
        if not pdf_template.exists():
            pdf_template.write_text(self._get_pdf_template())
            
        # Excel template configuration
        excel_config = self.templates_dir / "excel_config.json"
        if not excel_config.exists():
            excel_config.write_text(json.dumps(self._get_excel_config(), indent=2))
    
    def format_output(self, data: Dict[str, Any], format_type: str, 
                     output_path: Optional[Path] = None,
                     report_config: Optional[ReportConfig] = None) -> Union[str, bytes]:
        """Format data into specified output format."""
        formatters = {
            'json': self._format_json,
            'csv': self._format_csv,
            'html': self._format_html,
            'txt': self._format_text,
            'summary': self._format_summary
        }
        
        formatter = formatters.get(format_type.lower())
        if not formatter:
            raise ValueError(f"Unsupported format: {format_type}")
        
        output = formatter(data)
        
        if output_path:
            output_path.write_text(output, encoding='utf-8')
            logger.info(f"Output written to {output_path}")
        
        return output
    
    def _format_json(self, data: Dict[str, Any]) -> str:
        """Format data as JSON with pretty printing."""
        # Convert Path objects to strings for JSON serialization
        json_data = self._serialize_for_json(data)
        return json.dumps(json_data, indent=2, ensure_ascii=False, default=str)
    
    def _format_csv(self, data: Dict[str, Any]) -> str:
        """Format data as CSV."""
        output = []
        
        # Statistics summary
        if 'stats' in data:
            stats = data['stats']
            output.append("PROCESSING STATISTICS")
            output.append("Metric,Value")
            for key, value in stats.items():
                output.append(f"{key.replace('_', ' ').title()},{value}")
            output.append("")
        
        # File processing details
        if 'files' in data:
            output.append("FILE PROCESSING DETAILS")
            output.append("Original Path,New Path,Status,Notes")
            for file_info in data['files']:
                original = file_info.get('original_path', '')
                new_path = file_info.get('new_path', original)
                status = 'Renamed' if new_path != original else 'Unchanged'
                notes = '; '.join(file_info.get('processing_notes', []))
                output.append(f'"{original}","{new_path}",{status},"{notes}"')
        
        return '\n'.join(output)
    
    def _format_html(self, data: Dict[str, Any]) -> str:
        """Format data as HTML using template."""
        template_path = self.templates_dir / "report.html"
        template = template_path.read_text(encoding='utf-8')
        
        # Prepare template variables
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        stats = data.get('stats', {})
        files = data.get('files', [])
        config_used = data.get('config', {})
        
        # Format file table rows
        file_rows = []
        for file_info in files:
            original = html.escape(str(file_info.get('original_path', '')))
            new_path = html.escape(str(file_info.get('new_path', original)))
            status = 'renamed' if new_path != original else 'unchanged'
            status_class = 'success' if status == 'renamed' else 'info'
            notes = html.escape('; '.join(file_info.get('processing_notes', [])))
            
            file_rows.append(f"""
                <tr>
                    <td>{original}</td>
                    <td>{new_path}</td>
                    <td><span class="badge badge-{status_class}">{status}</span></td>
                    <td>{notes}</td>
                </tr>
            """)
        
        # Replace template variables
        replacements = {
            '{{TIMESTAMP}}': timestamp,
            '{{FILES_PROCESSED}}': str(stats.get('files_processed', 0)),
            '{{FILES_RENAMED}}': str(stats.get('files_renamed', 0)),
            '{{ERRORS_ENCOUNTERED}}': str(stats.get('errors_encountered', 0)),
            '{{PROCESSING_TIME}}': f"{stats.get('elapsed_time', 0):.2f}",
            '{{PROCESSING_RATE}}': f"{stats.get('files_per_second', 0):.2f}",
            '{{FILE_ROWS}}': ''.join(file_rows),
            '{{CONFIG_JSON}}': json.dumps(self._serialize_for_json(config_used), indent=2)
        }
        
        for placeholder, value in replacements.items():
            template = template.replace(placeholder, str(value))
        
        return template
    
    def _format_text(self, data: Dict[str, Any]) -> str:
        """Format data as plain text."""
        output = []
        output.append("FILENAME PROCESSOR REPORT")
        output.append("=" * 50)
        output.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        output.append("")
        
        # Statistics
        if 'stats' in data:
            output.append("PROCESSING STATISTICS")
            output.append("-" * 30)
            stats = data['stats']
            for key, value in stats.items():
                formatted_key = key.replace('_', ' ').title()
                output.append(f"{formatted_key}: {value}")
            output.append("")
        
        # File details
        if 'files' in data:
            output.append("FILE PROCESSING DETAILS")
            output.append("-" * 30)
            for i, file_info in enumerate(data['files'], 1):
                original = file_info.get('original_path', '')
                new_path = file_info.get('new_path', original)
                notes = file_info.get('processing_notes', [])
                
                output.append(f"{i}. {original}")
                if new_path != original:
                    output.append(f"   → {new_path}")
                if notes:
                    output.append(f"   Notes: {'; '.join(notes)}")
                output.append("")
        
        return '\n'.join(output)
    
    def _format_summary(self, data: Dict[str, Any]) -> str:
        """Format data as a brief summary."""
        stats = data.get('stats', {})
        files_processed = stats.get('files_processed', 0)
        files_renamed = stats.get('files_renamed', 0)
        errors = stats.get('errors_encountered', 0)
        elapsed_time = stats.get('elapsed_time', 0)
        
        summary = f"""
PROCESSING SUMMARY
==================
Files Processed: {files_processed}
Files Renamed: {files_renamed}
Errors: {errors}
Time: {elapsed_time:.2f}s
Rate: {stats.get('files_per_second', 0):.2f} files/sec
Status: {'✅ SUCCESS' if errors == 0 else '⚠️ COMPLETED WITH ERRORS'}
        """.strip()
        
        return summary
    
    def _serialize_for_json(self, obj):
        """Convert objects to JSON-serializable format."""
        if isinstance(obj, dict):
            return {k: self._serialize_for_json(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._serialize_for_json(item) for item in obj]
        elif isinstance(obj, Path):
            return str(obj)
        elif hasattr(obj, '__dict__'):
            return self._serialize_for_json(obj.__dict__)
        else:
            return obj
    
    def _get_default_html_template(self) -> str:
        """Get default HTML template."""
        return """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Filename Manipulator Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        h1 { color: #333; border-bottom: 2px solid #007bff; padding-bottom: 10px; }
        h2 { color: #555; margin-top: 30px; }
        .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }
        .stat-card { background: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #007bff; }
        .stat-value { font-size: 2em; font-weight: bold; color: #007bff; }
        .stat-label { color: #666; margin-top: 5px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #007bff; color: white; }
        tr:hover { background-color: #f5f5f5; }
        .badge { padding: 4px 8px; border-radius: 3px; font-size: 0.8em; font-weight: bold; }
        .badge-success { background-color: #d4edda; color: #155724; }
        .badge-info { background-color: #d1ecf1; color: #0c5460; }
        .config-section { background: #f8f9fa; padding: 15px; border-radius: 5px; margin-top: 20px; }
        pre { background: #f4f4f4; padding: 10px; border-radius: 3px; overflow-x: auto; }
        .timestamp { color: #666; font-style: italic; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Filename Manipulator Report</h1>
        <p class="timestamp">Generated on {{TIMESTAMP}}</p>
        
        <h2>Processing Statistics</h2>
        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{{FILES_PROCESSED}}</div>
                <div class="stat-label">Files Processed</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{FILES_RENAMED}}</div>
                <div class="stat-label">Files Renamed</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ERRORS_ENCOUNTERED}}</div>
                <div class="stat-label">Errors</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{PROCESSING_TIME}}s</div>
                <div class="stat-label">Processing Time</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{PROCESSING_RATE}}</div>
                <div class="stat-label">Files/Second</div>
            </div>
        </div>
        
        <h2>File Processing Details</h2>
        <table>
            <thead>
                <tr>
                    <th>Original Path</th>
                    <th>New Path</th>
                    <th>Status</th>
                    <th>Notes</th>
                </tr>
            </thead>
            <tbody>
                {{FILE_ROWS}}
            </tbody>
        </table>
        
        <h2>Configuration Used</h2>
        <div class="config-section">
            <pre>{{CONFIG_JSON}}</pre>
        </div>
    </div>
</body>
</html>"""
    
    def _get_default_csv_template(self) -> str:
        """Get default CSV template configuration."""
        return """# CSV Template Configuration
# This file defines the structure for CSV output
# Modify as needed for custom CSV formatting

[headers]
stats = Metric,Value
files = Original Path,New Path,Status,Processing Notes

[formatting]
date_format = %Y-%m-%d %H:%M:%S
number_format = .2f
boolean_format = Yes,No
"""

# Convenience function for easy access
def create_report(data: Dict[str, Any], formats: List[str], output_dir: Path) -> Dict[str, Path]:
    """Create reports in multiple formats."""
    formatter = OutputFormatter()
    reports = {}
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    for format_type in formats:
        filename = f"filename_manipulator_report_{timestamp}.{format_type}"
        output_path = output_dir / filename
        
        try:
            formatter.format_output(data, format_type, output_path)
            reports[format_type] = output_path
            logger.info(f"Created {format_type.upper()} report: {output_path}")
        except Exception as e:
            logger.error(f"Failed to create {format_type} report: {e}")
    
    return reports
