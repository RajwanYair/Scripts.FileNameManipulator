# Enhanced Deployment Guide v10.0.0

This comprehensive guide provides detailed instructions for deploying the Enhanced Filename Manipulator application in various environments using the Universal Project Enhancement Framework.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Environment Setup](#environment-setup)
3. [Development Deployment](#development-deployment)
4. [Staging Deployment](#staging-deployment)
5. [Production Deployment](#production-deployment)
6. [Container Deployment](#container-deployment)
7. [Cloud Deployment](#cloud-deployment)
8. [Monitoring & Maintenance](#monitoring--maintenance)
9. [Troubleshooting](#troubleshooting)
10. [Security Considerations](#security-considerations)

## Prerequisites

### System Requirements
- **Operating System**: Linux (Ubuntu 20.04+), Windows 10+, macOS 10.15+
- **Python**: 3.9+ (recommended: 3.11+)
- **Memory**: Minimum 2GB RAM (recommended: 4GB+)
- **Storage**: Minimum 1GB free space
- **Network**: Internet connection for dependency installation

### Software Dependencies
- **Docker**: 20.10+ and Docker Compose 2.0+
- **Git**: For version control
- **PostgreSQL**: 12+ (for production database)
- **Redis**: 6.0+ (for caching and sessions)
- **Nginx**: 1.18+ (for reverse proxy)

### Development Tools
```bash
# Install development dependencies
pip install -r requirements.txt
pip install pytest coverage black flake8 mypy bandit
```

## Environment Setup

### 1. Environment Variables

Create environment-specific configuration files:

**Development (.env.development)**
```bash
# Application Configuration
APP_ENV=development
APP_DEBUG=true
APP_LOG_LEVEL=DEBUG
APP_PORT=8000
APP_HOST=0.0.0.0

# Database Configuration
DATABASE_URL=sqlite:///data/development.db
REDIS_URL=redis://localhost:6379/0

# Security Configuration
SECRET_KEY=your-development-secret-key
ENCRYPTION_KEY=your-32-byte-encryption-key
SESSION_TIMEOUT=3600

# Performance Configuration
CACHE_TTL=300
MAX_WORKERS=4
MEMORY_LIMIT=1024MB

# Monitoring Configuration
ENABLE_MONITORING=true
METRICS_INTERVAL=60
ALERT_EMAIL=dev@example.com

# Integration Configuration
API_RATE_LIMIT=1000
ENABLE_WEB_INTERFACE=true
NOTIFICATION_CHANNELS=email,slack
```

**Production (.env.production)**
```bash
# Application Configuration
APP_ENV=production
APP_DEBUG=false
APP_LOG_LEVEL=INFO
APP_PORT=8000
APP_HOST=0.0.0.0

# Database Configuration
DATABASE_URL=postgresql://user:password@postgres:5432/filename_manipulator
REDIS_URL=redis://redis:6379/0

# Security Configuration
SECRET_KEY=${SECRET_KEY}
ENCRYPTION_KEY=${ENCRYPTION_KEY}
SESSION_TIMEOUT=1800
SSL_CERT_PATH=/certs/server.crt
SSL_KEY_PATH=/certs/server.key

# Performance Configuration
CACHE_TTL=600
MAX_WORKERS=8
MEMORY_LIMIT=2048MB
ENABLE_ASYNC=true

# Monitoring Configuration
ENABLE_MONITORING=true
METRICS_INTERVAL=30
ALERT_EMAIL=${ALERT_EMAIL}
SLACK_WEBHOOK=${SLACK_WEBHOOK}

# Integration Configuration
API_RATE_LIMIT=10000
ENABLE_WEB_INTERFACE=true
NOTIFICATION_CHANNELS=email,slack,teams
```

### 2. Configuration Management

```bash
# Load environment-specific configuration
export $(cat .env.production | grep -v '^#' | xargs)

# Validate configuration
python -c "from src.core.config_loader import ConfigManager; ConfigManager().validate_config()"
```

## Development Deployment

### Local Development Setup

```bash
# 1. Clone repository
git clone https://github.com/your-username/enhanced-filename-manipulator.git
cd enhanced-filename-manipulator

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# venv\Scripts\activate   # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Setup configuration
cp .env.development.example .env.development
# Edit .env.development with your settings

# 5. Initialize database
python -c "from src.core.monitoring import MonitoringSystem; MonitoringSystem().setup_database()"

# 6. Run application
python -m src.cli.cli_entry --config config/development.yaml
```

### Development with Docker

```bash
# Build development image
docker build -f deployment/Dockerfile --target development -t filename-manipulator:dev .

# Run development container
docker run -p 8000:8000 -v $(pwd):/app --env-file .env.development filename-manipulator:dev
```

## Staging Deployment

### Docker Compose Staging

```yaml
# docker-compose.staging.yml
version: '3.8'

services:
  app:
    image: filename-manipulator:staging
    build:
      context: .
      dockerfile: deployment/Dockerfile
      target: production
    ports:
      - "8000:8000"
    environment:
      - APP_ENV=staging
    env_file:
      - .env.staging
    volumes:
      - ./data:/app/data
      - ./logs:/app/logs
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: filename_manipulator_staging
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./deployment/nginx.conf:/etc/nginx/nginx.conf
      - ./certs:/etc/nginx/certs
    depends_on:
      - app
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

```bash
# Deploy to staging
docker-compose -f docker-compose.staging.yml up -d

# Health check
curl http://localhost/health

# View logs
docker-compose -f docker-compose.staging.yml logs -f app
```

## Production Deployment

### High Availability Setup

```yaml
# docker-compose.production.yml
version: '3.8'

services:
  app:
    image: filename-manipulator:latest
    deploy:
      replicas: 3
      update_config:
        parallelism: 1
        delay: 10s
        failure_action: rollback
      restart_policy:
        condition: on-failure
        delay: 5s
        max_attempts: 3
    environment:
      - APP_ENV=production
    env_file:
      - .env.production
    volumes:
      - app_data:/app/data
      - app_logs:/app/logs
    networks:
      - app-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: filename_manipulator
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./deployment/postgres/init.sql:/docker-entrypoint-initdb.d/init.sql
    networks:
      - app-network
    deploy:
      replicas: 1
      placement:
        constraints: [node.role == manager]

  redis:
    image: redis:7-alpine
    command: redis-server --appendonly yes --requirepass ${REDIS_PASSWORD}
    volumes:
      - redis_data:/data
    networks:
      - app-network
    deploy:
      replicas: 1

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./deployment/nginx.prod.conf:/etc/nginx/nginx.conf
      - ./certs:/etc/nginx/certs
      - nginx_logs:/var/log/nginx
    networks:
      - app-network
    deploy:
      replicas: 2

  monitoring:
    image: prom/prometheus:latest
    ports:
      - "9090:9090"
    volumes:
      - ./deployment/prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    networks:
      - app-network

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=${GRAFANA_PASSWORD}
    volumes:
      - grafana_data:/var/lib/grafana
    networks:
      - app-network

networks:
  app-network:
    driver: overlay
    attachable: true

volumes:
  app_data:
  app_logs:
  postgres_data:
  redis_data:
  nginx_logs:
  prometheus_data:
  grafana_data:
```

### Production Deployment Commands

```bash
# Initialize Docker Swarm (if not already done)
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.production.yml filename-manipulator

# Scale services
docker service scale filename-manipulator_app=5

# Update service
docker service update --image filename-manipulator:v2.0.0 filename-manipulator_app

# Monitor services
docker service ls
docker service logs filename-manipulator_app
```

## Container Deployment

### Kubernetes Deployment

```yaml
# k8s/namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: filename-manipulator
```

```yaml
# k8s/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: filename-manipulator
  namespace: filename-manipulator
spec:
  replicas: 3
  selector:
    matchLabels:
      app: filename-manipulator
  template:
    metadata:
      labels:
        app: filename-manipulator
    spec:
      containers:
      - name: app
        image: filename-manipulator:latest
        ports:
        - containerPort: 8000
        env:
        - name: APP_ENV
          value: "production"
        envFrom:
        - configMapRef:
            name: app-config
        - secretRef:
            name: app-secrets
        volumeMounts:
        - name: data-volume
          mountPath: /app/data
        - name: logs-volume
          mountPath: /app/logs
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
      volumes:
      - name: data-volume
        persistentVolumeClaim:
          claimName: data-pvc
      - name: logs-volume
        persistentVolumeClaim:
          claimName: logs-pvc
```

```bash
# Deploy to Kubernetes
kubectl apply -f k8s/

# Scale deployment
kubectl scale deployment filename-manipulator --replicas=5 -n filename-manipulator

# Check status
kubectl get pods -n filename-manipulator
kubectl logs -l app=filename-manipulator -n filename-manipulator
```

## Cloud Deployment

### AWS ECS with Fargate

```json
{
  "family": "filename-manipulator",
  "networkMode": "awsvpc",
  "requiresCompatibilities": ["FARGATE"],
  "cpu": "512",
  "memory": "1024",
  "executionRoleArn": "arn:aws:iam::account:role/ecsTaskExecutionRole",
  "taskRoleArn": "arn:aws:iam::account:role/ecsTaskRole",
  "containerDefinitions": [
    {
      "name": "filename-manipulator",
      "image": "your-ecr-repo/filename-manipulator:latest",
      "portMappings": [
        {
          "containerPort": 8000,
          "protocol": "tcp"
        }
      ],
      "environment": [
        {
          "name": "APP_ENV",
          "value": "production"
        }
      ],
      "secrets": [
        {
          "name": "SECRET_KEY",
          "valueFrom": "arn:aws:secretsmanager:region:account:secret:app-secrets:SecretKey::"
        }
      ],
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "/ecs/filename-manipulator",
          "awslogs-region": "us-west-2",
          "awslogs-stream-prefix": "ecs"
        }
      },
      "healthCheck": {
        "command": ["CMD-SHELL", "curl -f http://localhost:8000/health || exit 1"],
        "interval": 30,
        "timeout": 5,
        "retries": 3
      }
    }
  ]
}
```

### Azure Container Instances

```yaml
apiVersion: 2019-12-01
location: eastus
name: filename-manipulator-aci
properties:
  containers:
  - name: filename-manipulator
    properties:
      image: your-acr.azurecr.io/filename-manipulator:latest
      resources:
        requests:
          cpu: 1
          memoryInGb: 2
      ports:
      - port: 8000
        protocol: TCP
      environmentVariables:
      - name: APP_ENV
        value: production
      - name: SECRET_KEY
        secureValue: your-secret-key
  osType: Linux
  restartPolicy: Always
  ipAddress:
    type: Public
    ports:
    - protocol: tcp
      port: 8000
    dnsNameLabel: filename-manipulator
```

## Monitoring & Maintenance

### Health Checks

```bash
# Application health
curl http://localhost:8000/health

# Detailed health with metrics
curl http://localhost:8000/health/detailed

# Database health
curl http://localhost:8000/health/database

# Performance metrics
curl http://localhost:8000/metrics
```

### Log Management

```bash
# View application logs
docker logs filename-manipulator_app_1

# Follow logs in real-time
docker logs -f filename-manipulator_app_1

# Export logs
docker logs filename-manipulator_app_1 > app.log 2>&1
```

### Backup Procedures

```bash
# Database backup
docker exec filename-manipulator_postgres_1 pg_dump -U username filename_manipulator > backup.sql

# Data backup
docker cp filename-manipulator_app_1:/app/data ./backup/data

# Configuration backup
cp -r config ./backup/config
```

### Update Procedures

```bash
# 1. Backup current state
./scripts/backup.sh

# 2. Pull new image
docker pull filename-manipulator:latest

# 3. Update service (zero-downtime)
docker service update --image filename-manipulator:latest filename-manipulator_app

# 4. Verify deployment
curl http://localhost/health
```

## Troubleshooting

### Common Issues

**Issue: Application won't start**
```bash
# Check logs
docker logs container-name

# Verify configuration
python -c "from src.core.config_loader import ConfigManager; ConfigManager().validate_config()"

# Check file permissions
ls -la /app/data /app/logs
```

**Issue: Database connection failed**
```bash
# Test database connectivity
docker exec app-container python -c "from src.core.config_loader import ConfigManager; cm = ConfigManager(); print(cm.config.database.url)"

# Check database status
docker exec postgres-container pg_isready
```

**Issue: High memory usage**
```bash
# Monitor memory usage
docker stats

# Check memory leaks
python -c "from src.core.performance import MemoryManager; MemoryManager().get_memory_stats()"
```

### Performance Tuning

```bash
# Optimize cache settings
export CACHE_TTL=1800
export MAX_CACHE_SIZE=1000

# Tune worker processes
export MAX_WORKERS=8
export WORKER_TIMEOUT=300

# Enable async processing
export ENABLE_ASYNC=true
export ASYNC_QUEUE_SIZE=1000
```

## Security Considerations

### SSL/TLS Configuration

```nginx
# nginx SSL configuration
server {
    listen 443 ssl http2;
    server_name your-domain.com;

    ssl_certificate /etc/nginx/certs/server.crt;
    ssl_certificate_key /etc/nginx/certs/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512;
    ssl_prefer_server_ciphers off;

    location / {
        proxy_pass http://app:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### Security Scanning

```bash
# Container security scan
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  aquasec/trivy:latest image filename-manipulator:latest

# Dependency vulnerability scan
safety check -r requirements.txt

# Code security scan
bandit -r src/
```

### Access Control

```bash
# Create restricted user
useradd -r -s /bin/false -d /app appuser

# Set proper permissions
chown -R appuser:appuser /app/data /app/logs
chmod 750 /app/data /app/logs
```

---

For additional support, please refer to the project documentation or create an issue in the repository.