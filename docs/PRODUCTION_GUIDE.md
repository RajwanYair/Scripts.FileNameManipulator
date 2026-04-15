# Filename Manipulator - Production Deployment Guide

This guide provides comprehensive instructions for deploying the Filename Manipulator in production environments.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Configuration](#configuration)
4. [Deployment Options](#deployment-options)
5. [Monitoring & Logging](#monitoring--logging)
6. [Security Considerations](#security-considerations)
7. [Performance Optimization](#performance-optimization)
8. [Backup & Recovery](#backup--recovery)
9. [Troubleshooting](#troubleshooting)
10. [Maintenance](#maintenance)

## Prerequisites

### System Requirements

- **Python**: 3.8 or higher (3.11+ recommended)
- **Operating System**: Windows, Linux, macOS, or WSL
- **Memory**: Minimum 512MB RAM (2GB+ recommended for large directories)
- **Storage**: Varies based on directory size and output formats
- **Network**: Required only for notifications (email, webhooks)

### Dependencies

Install required Python packages:

```bash
pip install -r requirements.txt
```

Core dependencies:
- `pyyaml` - YAML configuration support
- `tqdm` - Progress tracking
- `requests` - Webhook notifications (optional)

## Installation

### Option 1: Portable Installation

1. **Download and Extract**
   ```bash
   # Download the project
   git clone <repository-url>
   cd filename-manipulator
   ```

2. **Setup Virtual Environment**
   ```bash
   python -m venv venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/macOS
   source venv/bin/activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

### Option 2: System Installation

1. **Install as Python Package**
   ```bash
   pip install -e .
   ```

2. **Create System Service (Linux)**
   ```bash
   sudo cp scripts/filename-manipulator.service /etc/systemd/system/
   sudo systemctl enable filename-manipulator
   ```

### Option 3: Container Deployment

1. **Build Docker Image**
   ```bash
   docker build -t filename-manipulator .
   ```

2. **Run Container**
   ```bash
   docker run -v /path/to/files:/data filename-manipulator
   ```

## Configuration

### Environment-Specific Configuration

Create environment-specific configuration files:

- `config/production.yaml` - Production settings
- `config/staging.yaml` - Staging environment
- `config/development.yaml` - Development settings

### Configuration Hierarchy

The system loads configuration in this order:
1. Default configuration (`config/default_config.yaml`)
2. Environment-specific config
3. User config (`~/.filename-manipulator/config.yaml`)
4. Environment variables
5. Command-line arguments

### Environment Variables

Set these environment variables for production:

```bash
# Core Configuration
FILENAME_PROCESSOR_CONFIG=/path/to/config.yaml
FILENAME_PROCESSOR_LOG_LEVEL=INFO
FILENAME_PROCESSOR_LOG_FILE=/var/log/filename-manipulator.log

# Notification Settings
EMAIL_USERNAME=notifications@company.com
EMAIL_PASSWORD=secure-app-password
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...

# Performance Settings
MAX_WORKERS=4
BATCH_SIZE=1000
MEMORY_LIMIT=2048
```

### Sample Production Configuration

```yaml
# config/production.yaml
processing:
  batch_size: 1000
  max_workers: 4
  memory_limit_mb: 2048
  enable_progress_bar: false  # Disable in automated environments

logging:
  level: INFO
  file: /var/log/filename-manipulator/app.log
  max_size_mb: 100
  backup_count: 5
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

output:
  formats: ["json", "csv"]
  directory: /var/log/filename-manipulator/reports
  include_detailed_logs: true

notifications:
  email:
    enabled: true
    smtp_server: smtp.company.com
    smtp_port: 587
    username: ${EMAIL_USERNAME}
    password: ${EMAIL_PASSWORD}
    from_email: filename-manipulator@company.com
    to_emails:
      - operations@company.com
      - admin@company.com
  
  slack:
    enabled: true
    webhook_url: ${SLACK_WEBHOOK_URL}
    channel: "#operations"
    username: "Filename Processor"

security:
  restrict_directories:
    - /etc
    - /var/lib
    - /usr/bin
  max_directory_depth: 10
  file_size_limit_mb: 1024

performance:
  cache_enabled: true
  cache_directory: /var/cache/filename-manipulator
  temp_directory: /tmp/filename-manipulator
  cleanup_on_exit: true
```

## Deployment Options

### 1. Scheduled Processing (Cron)

Create a cron job for regular processing:

```bash
# Edit crontab
crontab -e

# Add entry for daily processing at 2 AM
0 2 * * * /usr/local/bin/filename-manipulator --config /etc/filename-manipulator/config.yaml --directory /data/shared
```

### 2. Service Deployment

**Systemd Service (Linux):**

```ini
# /etc/systemd/system/filename-manipulator.service
[Unit]
Description=Filename Processor Service
After=network.target

[Service]
Type=simple
User=filename-manipulator
Group=filename-manipulator
WorkingDirectory=/opt/filename-manipulator
Environment=FILENAME_PROCESSOR_CONFIG=/etc/filename-manipulator/config.yaml
ExecStart=/opt/filename-manipulator/venv/bin/python filename_manipulator.py --config $FILENAME_PROCESSOR_CONFIG
Restart=on-failure
RestartSec=30

[Install]
WantedBy=multi-user.target
```

**Windows Service:**

Use `python-windows-service` or `nssm` to create a Windows service.

### 3. Web Interface Deployment

Deploy with a web framework for remote management:

```bash
pip install flask gunicorn
gunicorn --bind 0.0.0.0:8000 web_interface:app
```

### 4. Container Orchestration

**Docker Compose:**

```yaml
# docker-compose.yml
version: '3.8'

services:
  filename-manipulator:
    build: .
    volumes:
      - ./data:/data
      - ./config:/config
      - ./logs:/logs
    environment:
      - FILENAME_PROCESSOR_CONFIG=/config/production.yaml
    restart: unless-stopped
    
  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf
    depends_on:
      - filename-manipulator
```

**Kubernetes:**

```yaml
# k8s-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: filename-manipulator
spec:
  replicas: 2
  selector:
    matchLabels:
      app: filename-manipulator
  template:
    metadata:
      labels:
        app: filename-manipulator
    spec:
      containers:
      - name: filename-manipulator
        image: filename-manipulator:latest
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
        volumeMounts:
        - name: data-volume
          mountPath: /data
        - name: config-volume
          mountPath: /config
```

## Monitoring & Logging

### Centralized Logging

**ELK Stack Integration:**

```yaml
# logstash.conf
input {
  file {
    path => "/var/log/filename-manipulator/*.log"
    type => "filename-manipulator"
  }
}

filter {
  if [type] == "filename-manipulator" {
    grok {
      match => { "message" => "%{TIMESTAMP_ISO8601:timestamp} - %{WORD:logger} - %{LOGLEVEL:level} - %{GREEDYDATA:message}" }
    }
  }
}

output {
  elasticsearch {
    hosts => ["elasticsearch:9200"]
    index => "filename-manipulator-%{+YYYY.MM.dd}"
  }
}
```

**Prometheus Metrics:**

Add metrics collection to track performance:

```python
# Add to src/monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge

FILES_PROCESSED = Counter('files_processed_total', 'Total files processed')
PROCESSING_TIME = Histogram('processing_duration_seconds', 'Time spent processing files')
ACTIVE_WORKERS = Gauge('active_workers', 'Number of active worker threads')
```

### Health Checks

Implement health check endpoints:

```python
# src/monitoring/health.py
def health_check():
    """Return system health status."""
    return {
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'uptime': get_uptime(),
        'memory_usage': get_memory_usage(),
        'disk_space': get_disk_space()
    }
```

## Security Considerations

### File System Security

1. **Restricted Directory Access**
   ```yaml
   security:
     restrict_directories:
       - /etc
       - /var/lib
       - /usr/bin
       - /home
     allowed_directories:
       - /data/processing
       - /tmp/uploads
   ```

2. **File Permission Validation**
   ```python
   def validate_file_permissions(file_path):
       """Ensure safe file operations."""
       if not os.access(file_path, os.R_OK | os.W_OK):
           raise PermissionError(f"Insufficient permissions: {file_path}")
   ```

### Input Sanitization

1. **Path Traversal Prevention**
   ```python
   def sanitize_path(user_path):
       """Prevent directory traversal attacks."""
       normalized = os.path.normpath(user_path)
       if '..' in normalized or normalized.startswith('/'):
           raise ValueError("Invalid path")
       return normalized
   ```

2. **Filename Validation**
   ```python
   def validate_filename(filename):
       """Validate filename safety."""
       dangerous_chars = ['<', '>', ':', '"', '|', '?', '*']
       if any(char in filename for char in dangerous_chars):
           raise ValueError("Filename contains dangerous characters")
   ```

### Network Security

1. **HTTPS for Webhooks**
   ```yaml
   notifications:
     webhook:
       url: https://secure-endpoint.com/webhook
       verify_ssl: true
       timeout: 30
   ```

2. **Email Security**
   ```yaml
   notifications:
     email:
       smtp_server: smtp.gmail.com
       smtp_port: 587
       use_tls: true
       use_ssl: false
   ```

## Performance Optimization

### Memory Management

1. **Batch Processing**
   ```yaml
   processing:
     batch_size: 1000  # Process files in batches
     memory_limit_mb: 2048
     enable_memory_monitoring: true
   ```

2. **Memory Profiling**
   ```bash
   # Monitor memory usage
   python -m memory_profiler filename_manipulator.py
   ```

### CPU Optimization

1. **Multi-threading**
   ```yaml
   processing:
     max_workers: 4  # Adjust based on CPU cores
     thread_pool_executor: true
   ```

2. **CPU Profiling**
   ```bash
   # Profile CPU usage
   python -m cProfile -o profile.stats filename_manipulator.py
   ```

### I/O Optimization

1. **Asynchronous I/O**
   ```python
   import asyncio
   import aiofiles
   
   async def process_file_async(file_path):
       async with aiofiles.open(file_path, mode='r') as f:
           content = await f.read()
           # Process content
   ```

2. **Disk Cache Management**
   ```yaml
   performance:
     cache_enabled: true
     cache_size_mb: 512
     cache_ttl_hours: 24
   ```

## Backup & Recovery

### Configuration Backup

1. **Automated Config Backup**
   ```bash
   #!/bin/bash
   # backup-config.sh
   DATE=$(date +%Y%m%d_%H%M%S)
   tar -czf "/backup/filename-manipulator-config-${DATE}.tar.gz" /etc/filename-manipulator/
   ```

2. **Version Control**
   ```bash
   # Store configs in git
   cd /etc/filename-manipulator
   git init
   git add .
   git commit -m "Initial configuration"
   ```

### Data Recovery

1. **Transaction Logging**
   ```python
   def log_file_operation(operation, old_path, new_path):
       """Log file operations for recovery."""
       transaction_log.append({
           'timestamp': datetime.now().isoformat(),
           'operation': operation,
           'old_path': str(old_path),
           'new_path': str(new_path)
       })
   ```

2. **Rollback Capability**
   ```python
   def rollback_operations(transaction_log):
       """Rollback file operations."""
       for operation in reversed(transaction_log):
           if operation['operation'] == 'rename':
               os.rename(operation['new_path'], operation['old_path'])
   ```

## Troubleshooting

### Common Issues

1. **Permission Errors**
   ```bash
   # Check file permissions
   ls -la /path/to/files
   
   # Fix permissions
   sudo chown -R filename-manipulator:filename-manipulator /data
   sudo chmod -R 755 /data
   ```

2. **Memory Issues**
   ```bash
   # Monitor memory usage
   top -p $(pgrep -f filename-manipulator)
   
   # Reduce batch size in config
   batch_size: 500
   ```

3. **Network Connectivity**
   ```bash
   # Test webhook connectivity
   curl -X POST "https://webhook-url.com/test" -d '{"test": true}'
   
   # Test email SMTP
   telnet smtp.gmail.com 587
   ```

### Debugging

1. **Enable Debug Logging**
   ```yaml
   logging:
     level: DEBUG
     console_output: true
   ```

2. **Verbose Mode**
   ```bash
   python filename_manipulator.py --verbose --debug
   ```

3. **Trace Execution**
   ```bash
   python -m trace --trace filename_manipulator.py
   ```

## Maintenance

### Regular Tasks

1. **Log Rotation**
   ```bash
   # /etc/logrotate.d/filename-manipulator
   /var/log/filename-manipulator/*.log {
       daily
       rotate 30
       compress
       delaycompress
       missingok
       notifempty
       postrotate
           systemctl reload filename-manipulator
       endscript
   }
   ```

2. **Cache Cleanup**
   ```bash
   #!/bin/bash
   # cleanup-cache.sh
   find /var/cache/filename-manipulator -type f -mtime +7 -delete
   ```

3. **System Updates**
   ```bash
   # Update dependencies
   pip install --upgrade -r requirements.txt
   
   # Security updates
   sudo apt update && sudo apt upgrade
   ```

### Monitoring Checklist

- [ ] Disk space usage
- [ ] Memory consumption
- [ ] CPU utilization
- [ ] Network connectivity
- [ ] Log file sizes
- [ ] Cache directory size
- [ ] Service uptime
- [ ] Error rates
- [ ] Processing performance

### Performance Tuning

1. **Benchmark Testing**
   ```bash
   # Create benchmark script
   python scripts/benchmark.py --directory /test-data --iterations 10
   ```

2. **Configuration Optimization**
   ```yaml
   # Tune based on environment
   processing:
     batch_size: 2000      # Increase for better throughput
     max_workers: 8        # Match CPU cores
     memory_limit_mb: 4096 # Increase for large directories
   ```

## Support & Documentation

### Additional Resources

- [Configuration Reference](CONFIG_REFERENCE.md)
- [API Documentation](API_DOCS.md)
- [Troubleshooting Guide](TROUBLESHOOTING.md)
- [Security Best Practices](SECURITY.md)

### Getting Help

1. **Check logs first**: Review application and system logs
2. **Verify configuration**: Ensure all settings are correct
3. **Test connectivity**: Verify network access for notifications
4. **Performance monitoring**: Check resource usage
5. **Contact support**: Provide logs and configuration when requesting help

### Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines on:
- Reporting bugs
- Suggesting features
- Contributing code
- Documentation improvements
