"""
Enhanced Multi-Channel Notification System v10.0.0
Supports email, Slack, webhooks, SMS, and custom notification handlers
with template-based messaging, delivery tracking, and retry mechanisms.
"""

import smtplib
import json
import requests
import logging
import asyncio
import hashlib
import hmac
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable, Union, Tuple
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime, timedelta
import ssl
import threading
import time
import queue
import uuid
from urllib.parse import urlparse
from dataclasses import dataclass, field, asdict
from enum import Enum
from jinja2 import Template, Environment, FileSystemLoader
import re

logger = logging.getLogger('notifications')


class NotificationStatus(Enum):
    """Notification delivery status."""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class NotificationPriority(Enum):
    """Notification priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


@dataclass
class NotificationMessage:
    """Enhanced notification message with metadata and tracking."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    channels: List[str] = field(default_factory=list)
    priority: NotificationPriority = NotificationPriority.NORMAL
    template: Optional[str] = None
    template_data: Dict[str, Any] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)
    
    # Tracking and delivery
    created_at: datetime = field(default_factory=datetime.now)
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    status: NotificationStatus = NotificationStatus.PENDING
    retry_count: int = 0
    max_retries: int = 3
    retry_delay: int = 60  # seconds
    
    # Correlation and context
    correlation_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    source: str = "system"
    
    # Delivery tracking
    delivery_attempts: List[Dict[str, Any]] = field(default_factory=list)
    delivery_confirmations: Dict[str, bool] = field(default_factory=dict)


@dataclass
class NotificationTemplate:
    """Notification template definition."""
    id: str
    name: str
    channel: str
    subject_template: str
    body_template: str
    content_type: str = "text"  # text, html, markdown
    variables: List[str] = field(default_factory=list)
    default_values: Dict[str, Any] = field(default_factory=dict)


class TemplateEngine:
    """Template engine for notification messages."""
    
    def __init__(self, template_dir: Optional[Path] = None):
        self.template_dir = template_dir or Path("src/notifications/templates")
        self.template_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize Jinja2 environment
        try:
            self.env = Environment(
                loader=FileSystemLoader(str(self.template_dir)),
                autoescape=True
            )
        except Exception:
            self.env = None
            logger.warning("Template directory not found, using inline templates")
            
        self.templates = {}
        self._load_templates()
        
    def _load_templates(self) -> None:
        """Load templates from filesystem."""
        if not self.template_dir.exists():
            self._create_default_templates()
            return
            
        for template_file in self.template_dir.glob("*.json"):
            try:
                with open(template_file, 'r', encoding='utf-8') as f:
                    template_data = json.load(f)
                    template = NotificationTemplate(**template_data)
                    self.templates[template.id] = template
            except Exception as e:
                logger.error(f"Failed to load template {template_file}: {e}")
                
    def _create_default_templates(self) -> None:
        """Create default notification templates."""
        default_templates = [
            NotificationTemplate(
                id="alert_email",
                name="Alert Email Template",
                channel="email",
                subject_template="🚨 {{ alert_type }} Alert: {{ title }}",
                body_template="""
                <h2>{{ title }}</h2>
                <p><strong>Alert Type:</strong> {{ alert_type }}</p>
                <p><strong>Severity:</strong> {{ severity }}</p>
                <p><strong>Time:</strong> {{ timestamp }}</p>
                <p><strong>Description:</strong></p>
                <p>{{ message }}</p>
                
                {% if details %}
                <h3>Details:</h3>
                <ul>
                {% for key, value in details.items() %}
                    <li><strong>{{ key }}:</strong> {{ value }}</li>
                {% endfor %}
                </ul>
                {% endif %}
                
                <p><em>This is an automated notification from the Filename Manipulator system.</em></p>
                """,
                content_type="html",
                variables=["title", "alert_type", "severity", "timestamp", "message", "details"]
            ),
            NotificationTemplate(
                id="task_completion_slack",
                name="Task Completion Slack Template",
                channel="slack",
                subject_template="Task Completed",
                body_template="""
                :white_check_mark: *Task Completed Successfully*
                
                *Task:* {{ task_name }}
                *Duration:* {{ duration }}
                *Files Processed:* {{ files_processed }}
                *Status:* {{ status }}
                
                {% if summary %}
                *Summary:*
                {{ summary }}
                {% endif %}
                """,
                content_type="markdown",
                variables=["task_name", "duration", "files_processed", "status", "summary"]
            ),
            NotificationTemplate(
                id="webhook_generic",
                name="Generic Webhook Template",
                channel="webhook",
                subject_template="{{ event_type }}",
                body_template="""
                {
                    "event_type": "{{ event_type }}",
                    "timestamp": "{{ timestamp }}",
                    "source": "{{ source }}",
                    "data": {{ data | tojson }}
                }
                """,
                content_type="json",
                variables=["event_type", "timestamp", "source", "data"]
            )
        ]
        
        for template in default_templates:
            self.templates[template.id] = template
            # Save to file
            template_file = self.template_dir / f"{template.id}.json"
            with open(template_file, 'w', encoding='utf-8') as f:
                json.dump(asdict(template), f, indent=2, default=str)
                
    def render_template(self, template_id: str, **kwargs) -> Tuple[str, str]:
        """Render template with provided data."""
        if template_id not in self.templates:
            raise ValueError(f"Template '{template_id}' not found")
            
        template = self.templates[template_id]
        
        # Merge default values with provided data
        template_data = {**template.default_values, **kwargs}
        
        try:
            if self.env:
                # Use Jinja2 for advanced templating
                subject_tmpl = self.env.from_string(template.subject_template)
                body_tmpl = self.env.from_string(template.body_template)
                
                subject = subject_tmpl.render(**template_data)
                body = body_tmpl.render(**template_data)
            else:
                # Simple string replacement fallback
                subject = self._simple_render(template.subject_template, template_data)
                body = self._simple_render(template.body_template, template_data)
                
            return subject, body
            
        except Exception as e:
            logger.error(f"Template rendering failed for {template_id}: {e}")
            return template.subject_template, template.body_template
            
    def _simple_render(self, template_str: str, data: Dict[str, Any]) -> str:
        """Simple template rendering fallback."""
        result = template_str
        for key, value in data.items():
            placeholder = f"{{{{ {key} }}}}"
            result = result.replace(placeholder, str(value))
        return result

class NotificationHandler:
    """Base class for notification handlers."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get('enabled', True)
    
    def send(self, title: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Send notification. Return True if successful."""
        raise NotImplementedError
    
    def format_message(self, title: str, message: str, data: Dict[str, Any] = None) -> str:
        """Format message for this notification type."""
        return message

class EmailNotificationHandler(NotificationHandler):
    """Email notification handler."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.smtp_server = config.get('smtp_server', 'smtp.gmail.com')
        self.smtp_port = config.get('smtp_port', 587)
        self.username = config.get('username')
        self.password = config.get('password')
        self.from_email = config.get('from_email', self.username)
        self.to_emails = config.get('to_emails', [])
        self.use_tls = config.get('use_tls', True)
        
        if not self.username or not self.password:
            logger.warning("Email notifications configured but missing username/password")
            self.enabled = False
    
    def send(self, title: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Send email notification."""
        if not self.enabled or not self.to_emails:
            return False
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.from_email
            msg['To'] = ', '.join(self.to_emails)
            msg['Subject'] = title
            
            # Format message body
            formatted_message = self.format_message(title, message, data)
            msg.attach(MIMEText(formatted_message, 'plain'))
            
            # Send email
            context = ssl.create_default_context()
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls(context=context)
                server.login(self.username, self.password)
                server.send_message(msg)
            
            logger.info(f"Email notification sent: {title}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return False
    
    def format_message(self, title: str, message: str, data: Dict[str, Any] = None) -> str:
        """Format email message with processing details."""
        lines = [
            f"Filename Manipulator Notification",
            f"=" * 40,
            f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"Title: {title}",
            "",
            message,
            ""
        ]
        
        if data and 'stats' in data:
            stats = data['stats']
            lines.extend([
                "Processing Statistics:",
                f"- Files Processed: {stats.get('files_processed', 0)}",
                f"- Files Renamed: {stats.get('files_renamed', 0)}",
                f"- Errors: {stats.get('errors_encountered', 0)}",
                f"- Processing Time: {stats.get('elapsed_time', 0):.2f}s",
                ""
            ])
        
        if data and 'config' in data:
            config_info = data['config']
            directory = config_info.get('directory', 'Unknown')
            lines.extend([
                "Configuration:",
                f"- Directory: {directory}",
                f"- Dry Run: {config_info.get('dry_run', False)}",
                ""
            ])
        
        return '\n'.join(lines)

class WebhookNotificationHandler(NotificationHandler):
    """Webhook notification handler."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.url = config.get('url')
        self.method = config.get('method', 'POST').upper()
        self.headers = config.get('headers', {'Content-Type': 'application/json'})
        self.timeout = config.get('timeout', 30)
        self.verify_ssl = config.get('verify_ssl', True)
        
        if not self.url:
            logger.warning("Webhook notifications configured but missing URL")
            self.enabled = False
        
        # Validate URL
        try:
            parsed = urlparse(self.url)
            if not parsed.scheme or not parsed.netloc:
                raise ValueError("Invalid URL format")
        except Exception as e:
            logger.error(f"Invalid webhook URL: {e}")
            self.enabled = False
    
    def send(self, title: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Send webhook notification."""
        if not self.enabled:
            return False
        
        try:
            # Prepare payload
            payload = {
                'timestamp': datetime.now().isoformat(),
                'title': title,
                'message': message,
                'source': 'filename-manipulator',
                'data': data or {}
            }
            
            # Send request
            response = requests.request(
                method=self.method,
                url=self.url,
                json=payload,
                headers=self.headers,
                timeout=self.timeout,
                verify=self.verify_ssl
            )
            
            response.raise_for_status()
            logger.info(f"Webhook notification sent: {title}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {e}")
            return False

class SlackNotificationHandler(NotificationHandler):
    """Slack notification handler using webhooks."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.webhook_url = config.get('webhook_url')
        self.channel = config.get('channel')
        self.username = config.get('username', 'Filename Manipulator')
        self.icon_emoji = config.get('icon_emoji', ':file_folder:')
        
        if not self.webhook_url:
            logger.warning("Slack notifications configured but missing webhook URL")
            self.enabled = False
    
    def send(self, title: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Send Slack notification."""
        if not self.enabled:
            return False
        
        try:
            # Format Slack message
            slack_message = self.format_message(title, message, data)
            
            payload = {
                'text': slack_message,
                'username': self.username,
                'icon_emoji': self.icon_emoji
            }
            
            if self.channel:
                payload['channel'] = self.channel
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=30
            )
            
            response.raise_for_status()
            logger.info(f"Slack notification sent: {title}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")
            return False
    
    def format_message(self, title: str, message: str, data: Dict[str, Any] = None) -> str:
        """Format message for Slack with rich formatting."""
        lines = [
            f"*{title}*",
            message
        ]
        
        if data and 'stats' in data:
            stats = data['stats']
            lines.extend([
                "",
                "*Processing Statistics:*",
                f"• Files Processed: `{stats.get('files_processed', 0)}`",
                f"• Files Renamed: `{stats.get('files_renamed', 0)}`",
                f"• Errors: `{stats.get('errors_encountered', 0)}`",
                f"• Time: `{stats.get('elapsed_time', 0):.2f}s`"
            ])
        
        return '\n'.join(lines)

class CustomNotificationHandler(NotificationHandler):
    """Custom notification handler for user-defined functions."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.handler_function = config.get('handler_function')
        
        if not callable(self.handler_function):
            logger.warning("Custom notification handler is not callable")
            self.enabled = False
    
    def send(self, title: str, message: str, data: Dict[str, Any] = None) -> bool:
        """Send notification using custom handler function."""
        if not self.enabled:
            return False
        
        try:
            result = self.handler_function(title, message, data)
            return bool(result)
        except Exception as e:
            logger.error(f"Custom notification handler failed: {e}")
            return False

class NotificationManager:
    """Manages multiple notification handlers."""
    
    def __init__(self, config: Dict[str, Any] = None):
        self.config = config or {}
        self.handlers = []
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup notification handlers from configuration."""
        notifications_config = self.config.get('notifications', {})
        
        # Email notifications
        if 'email' in notifications_config:
            email_config = notifications_config['email']
            if email_config.get('enabled', False):
                self.handlers.append(EmailNotificationHandler(email_config))
        
        # Webhook notifications
        if 'webhook' in notifications_config:
            webhook_config = notifications_config['webhook']
            if webhook_config.get('enabled', False):
                self.handlers.append(WebhookNotificationHandler(webhook_config))
        
        # Slack notifications
        if 'slack' in notifications_config:
            slack_config = notifications_config['slack']
            if slack_config.get('enabled', False):
                self.handlers.append(SlackNotificationHandler(slack_config))
        
        # Custom notifications
        if 'custom' in notifications_config:
            custom_configs = notifications_config['custom']
            if isinstance(custom_configs, list):
                for custom_config in custom_configs:
                    if custom_config.get('enabled', False):
                        self.handlers.append(CustomNotificationHandler(custom_config))
        
        logger.info(f"Initialized {len(self.handlers)} notification handlers")
    
    def send_notification(self, title: str, message: str, data: Dict[str, Any] = None, 
                         notification_types: List[str] = None) -> Dict[str, bool]:
        """Send notification through configured handlers."""
        results = {}
        
        if not self.handlers:
            logger.debug("No notification handlers configured")
            return results
        
        for handler in self.handlers:
            handler_type = type(handler).__name__.replace('NotificationHandler', '').lower()
            
            # Skip if specific types requested and this isn't one of them
            if notification_types and handler_type not in notification_types:
                continue
            
            try:
                success = handler.send(title, message, data)
                results[handler_type] = success
            except Exception as e:
                logger.error(f"Notification handler {handler_type} failed: {e}")
                results[handler_type] = False
        
        return results
    
    def notify_start(self, directory: str, config: Dict[str, Any]):
        """Send notification when processing starts."""
        title = "Filename Processing Started"
        message = f"Starting filename processing for directory: {directory}"
        data = {'config': config, 'stage': 'start'}
        
        return self.send_notification(title, message, data)
    
    def notify_completion(self, stats: Dict[str, Any], config: Dict[str, Any]):
        """Send notification when processing completes."""
        files_processed = stats.get('files_processed', 0)
        files_renamed = stats.get('files_renamed', 0)
        errors = stats.get('errors_encountered', 0)
        
        if errors > 0:
            title = "Filename Processing Completed with Errors"
            message = f"Processing completed with {errors} errors. {files_renamed}/{files_processed} files renamed."
        else:
            title = "Filename Processing Completed Successfully"
            message = f"Processing completed successfully. {files_renamed}/{files_processed} files renamed."
        
        data = {'stats': stats, 'config': config, 'stage': 'completion'}
        
        return self.send_notification(title, message, data)
    
    def notify_error(self, error_message: str, config: Dict[str, Any]):
        """Send notification when a critical error occurs."""
        title = "Filename Processing Error"
        message = f"An error occurred during filename processing: {error_message}"
        data = {'config': config, 'stage': 'error', 'error': error_message}
        
        return self.send_notification(title, message, data)
    
    def add_custom_handler(self, handler_function: Callable):
        """Add a custom notification handler function."""
        config = {'handler_function': handler_function, 'enabled': True}
        self.handlers.append(CustomNotificationHandler(config))

# Convenience functions for testing notifications
# Convenience functions for testing notifications
def test_notifications(config: Dict[str, Any]) -> Dict[str, bool]:
    """Test all configured notification handlers."""
    manager = NotificationManager(config)
    
    test_title = "Filename Manipulator Test Notification"
    test_message = "This is a test notification to verify your notification configuration."
    test_data = {
        'stats': {
            'files_processed': 42,
            'files_renamed': 38,
            'errors_encountered': 0,
            'elapsed_time': 12.34
        },
        'config': {'directory': '/test/directory', 'dry_run': True}
    }
    
    return manager.send_notification(test_title, test_message, test_data)

def send_quick_notification(title: str, message: str, config: Dict[str, Any]) -> Dict[str, bool]:
    """Send a quick notification without setting up a manager."""
    manager = NotificationManager(config)
    return manager.send_notification(title, message)
