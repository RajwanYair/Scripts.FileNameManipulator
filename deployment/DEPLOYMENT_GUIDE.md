# Universal Project - Deployment Guide

This guide provides comprehensive instructions for deploying Universal Project across different environments and platforms.

## 📋 Prerequisites

### System Requirements
- **Python**: 3.8 or higher
- **Memory**: Minimum 512MB RAM (2GB recommended)
- **Storage**: 1GB free disk space
- **Network**: HTTP/HTTPS access for web interface

### Platform Support
- ✅ Windows 10/11, Windows Server 2019+
- ✅ Ubuntu 18.04+, Debian 10+
- ✅ CentOS 7+, RHEL 7+, Fedora 30+
- ✅ macOS 10.15+ (Catalina)
- ✅ Docker (Linux containers)

## 🚀 Quick Start

### Option 1: Automated Installation (Recommended)

#### Windows
```cmd
# Download and run as Administrator
curl -O https://github.com/universalproject/universal-project/raw/main/deployment/install-windows.bat
install-windows.bat
```

#### Linux
```bash
# Download and run as root
curl -O https://github.com/universalproject/universal-project/raw/main/deployment/install-linux.sh
chmod +x install-linux.sh
sudo ./install-linux.sh
```

### Option 2: Docker Deployment
```bash
# Clone repository
git clone https://github.com/universalproject/universal-project.git
cd universal-project

# Basic deployment
docker-compose -f deployment/docker-compose.yml up -d

# Production deployment with all services
docker-compose -f deployment/docker-compose.yml \
  --profile with-redis \
  --profile with-database \
  --profile with-nginx \
  --profile with-monitoring \
  up -d
```

### Option 3: Manual Installation
```bash
# Clone repository
git clone https://github.com/universalproject/universal-project.git
cd universal-project

# Install dependencies
pip install -r requirements.txt

# Run application
python main_entry_point.py --help
```

## 📦 Package Installation

### Python Package (PyPI)
```bash
pip install universal-project
universal-project --version
```

### Windows MSI Installer
1. Download `universal-project-{version}.msi` from releases
2. Run installer as Administrator
3. Follow installation wizard
4. Application will be available in Start Menu

### Debian/Ubuntu Package
```bash
# Download DEB package
wget https://github.com/universalproject/universal-project/releases/download/v1.0.0/universal-project_1.0.0_all.deb

# Install package
sudo dpkg -i universal-project_1.0.0_all.deb
sudo apt-get install -f  # Fix dependencies if needed

# Run application
universal-project --help
```

### RPM Package (RHEL/CentOS/Fedora)
```bash
# Download RPM package
wget https://github.com/universalproject/universal-project/releases/download/v1.0.0/universal-project-1.0.0-1.noarch.rpm

# Install package
sudo rpm -ivh universal-project-1.0.0-1.noarch.rpm
# OR
sudo dnf install universal-project-1.0.0-1.noarch.rpm

# Run application
universal-project --help
```

## 🌐 Web Interface Deployment

### Standalone Web Server
```bash
# Start web interface on port 8000
python -m uvicorn src.integrations.api_interface:create_api --host 0.0.0.0 --port 8000 --factory

# Access web interface
open http://localhost:8000
```

### Behind Reverse Proxy (nginx)

#### nginx Configuration
```nginx
server {
    listen 80;
    server_name yourdomain.com;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
    }
    
    location /static/ {
        alias /opt/universal-project/web/static/;
        expires 30d;
    }
}
```

#### Apache Configuration
```apache
<VirtualHost *:80>
    ServerName yourdomain.com
    
    ProxyPreserveHost On
    ProxyPass / http://127.0.0.1:8000/
    ProxyPassReverse / http://127.0.0.1:8000/
    
    # WebSocket support
    RewriteEngine on
    RewriteCond %{HTTP:Upgrade} websocket [NC]
    RewriteRule .* ws://127.0.0.1:8000%{REQUEST_URI} [P]
</VirtualHost>
```

## 🐳 Docker Deployment

### Single Container
```bash
# Build image
docker build -t universal-project -f deployment/Dockerfile .

# Run container
docker run -d \
  --name universal-project \
  -p 8000:8000 \
  -v $(pwd)/config:/app/config \
  -v $(pwd)/data:/app/data \
  universal-project
```

### Docker Compose Profiles

#### Basic Deployment
```bash
docker-compose up -d
```

#### With Redis Caching
```bash
docker-compose --profile with-redis up -d
```

#### With Database
```bash
docker-compose --profile with-database up -d
```

#### Full Production Stack
```bash
docker-compose \
  --profile with-redis \
  --profile with-database \
  --profile with-nginx \
  --profile with-monitoring \
  up -d
```

### Docker Swarm Deployment
```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c deployment/docker-compose.yml universal-project
```

## ☸️ Kubernetes Deployment

### Namespace and Resources
```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: universal-project
---
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: universal-project
  namespace: universal-project
spec:
  replicas: 3
  selector:
    matchLabels:
      app: universal-project
  template:
    metadata:
      labels:
        app: universal-project
    spec:
      containers:
      - name: universal-project
        image: universal-project:latest
        ports:
        - containerPort: 8000
        env:
        - name: APP_ENV
          value: "production"
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
---
# k8s/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: universal-project-service
  namespace: universal-project
spec:
  selector:
    app: universal-project
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8000
  type: LoadBalancer
```

### Deploy to Kubernetes
```bash
# Apply manifests
kubectl apply -f k8s/

# Check deployment
kubectl get pods -n universal-project
kubectl get services -n universal-project

# Access application
kubectl port-forward -n universal-project service/universal-project-service 8000:80
```

## 🔧 Configuration

### Environment Variables
```bash
# Application settings
export APP_ENV=production
export LOG_LEVEL=INFO
export CONFIG_PATH=/path/to/config.yaml

# API settings
export API_HOST=0.0.0.0
export API_PORT=8000

# Security settings
export SECRET_KEY=your-secret-key-here
export SESSION_TIMEOUT=3600

# Database settings (if using database)
export DATABASE_URL=postgresql://user:pass@localhost/dbname

# Redis settings (if using Redis)
export REDIS_URL=redis://localhost:6379/0
```

### Configuration Files

#### Production Configuration (`config/production.yaml`)
```yaml
application:
  name: "Universal Project"
  environment: "production"
  debug: false

logging:
  level: "INFO"
  file: "/var/log/universal-project/app.log"
  max_file_size: "100MB"
  backup_count: 5

security:
  secret_key: "${SECRET_KEY}"
  session_timeout: 3600
  max_login_attempts: 5

api:
  host: "0.0.0.0"
  port: 8000
  workers: 4

storage:
  data_directory: "/var/lib/universal-project"
  reports_directory: "/var/lib/universal-project/reports"

performance:
  cache_enabled: true
  cache_size: 1000
  async_enabled: true
```

## 🔒 Security Considerations

### SSL/TLS Configuration
```bash
# Generate self-signed certificate (development)
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes

# Use with uvicorn
uvicorn src.integrations.api_interface:create_api \
  --host 0.0.0.0 \
  --port 8443 \
  --ssl-keyfile key.pem \
  --ssl-certfile cert.pem \
  --factory
```

### Firewall Configuration

#### Ubuntu/Debian (UFW)
```bash
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw allow 8000/tcp
sudo ufw enable
```

#### CentOS/RHEL (firewalld)
```bash
sudo firewall-cmd --permanent --add-port=80/tcp
sudo firewall-cmd --permanent --add-port=443/tcp
sudo firewall-cmd --permanent --add-port=8000/tcp
sudo firewall-cmd --reload
```

#### Windows Firewall
```cmd
netsh advfirewall firewall add rule name="Universal Project HTTP" dir=in action=allow protocol=TCP localport=80
netsh advfirewall firewall add rule name="Universal Project HTTPS" dir=in action=allow protocol=TCP localport=443
netsh advfirewall firewall add rule name="Universal Project API" dir=in action=allow protocol=TCP localport=8000
```

## 📊 Monitoring and Logging

### Health Checks
```bash
# Basic health check
curl -f http://localhost:8000/health

# Detailed system info
curl http://localhost:8000/info
```

### Log Files
- **Application logs**: `/var/log/universal-project/app.log`
- **Access logs**: `/var/log/universal-project/access.log`
- **Error logs**: `/var/log/universal-project/error.log`

### Prometheus Metrics
```bash
# Access metrics endpoint
curl http://localhost:8000/metrics
```

### Log Rotation
```bash
# Configure logrotate (Linux)
sudo tee /etc/logrotate.d/universal-project << EOF
/var/log/universal-project/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 universal-project universal-project
    postrotate
        systemctl reload universal-project > /dev/null 2>&1 || true
    endscript
}
EOF
```

## 🔄 Backup and Recovery

### Backup Script
```bash
#!/bin/bash
# Backup script
BACKUP_DIR="/opt/backups/universal-project"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_$TIMESTAMP.tar.gz"

mkdir -p "$BACKUP_DIR"

# Create backup
tar -czf "$BACKUP_FILE" \
    /opt/universal-project/config \
    /var/lib/universal-project \
    /etc/universal-project

echo "Backup created: $BACKUP_FILE"
```

### Automated Backups (cron)
```bash
# Add to crontab
echo "0 2 * * * root /usr/local/bin/universal-project-backup" | sudo tee /etc/cron.d/universal-project-backup
```

### Restore from Backup
```bash
# Stop service
sudo systemctl stop universal-project

# Restore from backup
tar -xzf backup_20231215_020000.tar.gz -C /

# Start service
sudo systemctl start universal-project
```

## 🚨 Troubleshooting

### Common Issues

#### Port Already in Use
```bash
# Find process using port 8000
sudo lsof -i :8000
# OR
sudo netstat -tlnp | grep :8000

# Kill process
sudo kill -9 <PID>
```

#### Permission Denied
```bash
# Fix file permissions
sudo chown -R universal-project:universal-project /opt/universal-project
sudo chmod -R 755 /opt/universal-project
```

#### Python Dependencies
```bash
# Reinstall dependencies
pip install --force-reinstall -r requirements.txt

# Check for conflicts
pip check
```

### Service Management

#### Linux (systemd)
```bash
# Check service status
sudo systemctl status universal-project

# View logs
sudo journalctl -u universal-project -f

# Restart service
sudo systemctl restart universal-project
```

#### Windows (Service)
```cmd
# Check service status
sc query UniversalProject

# Start service
net start UniversalProject

# Stop service
net stop UniversalProject
```

## 🔧 Performance Tuning

### Resource Optimization
```yaml
# Optimized configuration
performance:
  cache_enabled: true
  cache_size: 10000
  async_enabled: true
  max_concurrent_tasks: 20
  
api:
  workers: 8  # Number of CPU cores
  worker_connections: 1000
  max_request_size: 104857600  # 100MB
```

### Database Optimization (if using PostgreSQL)
```sql
-- PostgreSQL optimizations
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
ALTER SYSTEM SET maintenance_work_mem = '64MB';
SELECT pg_reload_conf();
```

## 📞 Support and Maintenance

### Regular Maintenance Tasks
1. **Daily**: Check logs, monitor disk space
2. **Weekly**: Review performance metrics, update dependencies
3. **Monthly**: Backup verification, security updates
4. **Quarterly**: Full system review, capacity planning

### Getting Help
- **Documentation**: [https://docs.universalproject.com](https://docs.universalproject.com)
- **Issues**: [https://github.com/universalproject/universal-project/issues](https://github.com/universalproject/universal-project/issues)
- **Community**: [https://community.universalproject.com](https://community.universalproject.com)
- **Commercial Support**: support@universalproject.com

## 📈 Scaling Considerations

### Horizontal Scaling
- Use load balancer (nginx, HAProxy, AWS ALB)
- Deploy multiple application instances
- Implement session persistence (Redis/database)
- Use container orchestration (Kubernetes, Docker Swarm)

### Vertical Scaling
- Increase server resources (CPU, RAM)
- Optimize application configuration
- Use SSD storage for better I/O performance
- Enable application-level caching

---

*This deployment guide covers the essential aspects of deploying Universal Project in various environments. For specific use cases or advanced configurations, please refer to the detailed documentation or contact support.*