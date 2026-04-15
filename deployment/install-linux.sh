#!/bin/bash
# Universal Project - Linux Deployment Script
# Automated installation and configuration for Linux systems

set -euo pipefail

# Configuration
APP_NAME="universal-project"
APP_VERSION="1.0.0"
INSTALL_DIR="/opt/universal-project"
SERVICE_USER="universal-project"
SERVICE_NAME="universal-project"
CONFIG_DIR="/etc/universal-project"
LOG_DIR="/var/log/universal-project"
DATA_DIR="/var/lib/universal-project"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if running as root
check_root() {
    if [[ $EUID -ne 0 ]]; then
        log_error "This script must be run as root"
        exit 1
    fi
}

# Detect Linux distribution
detect_distro() {
    if [[ -f /etc/os-release ]]; then
        . /etc/os-release
        DISTRO=$ID
        VERSION=$VERSION_ID
    else
        log_error "Cannot detect Linux distribution"
        exit 1
    fi
    
    log_info "Detected distribution: $DISTRO $VERSION"
}

# Install system dependencies
install_dependencies() {
    log_info "Installing system dependencies..."
    
    case $DISTRO in
        ubuntu|debian)
            apt-get update
            apt-get install -y python3 python3-pip python3-venv curl systemd nginx-light
            ;;
        centos|rhel|fedora)
            if command -v dnf &> /dev/null; then
                dnf install -y python3 python3-pip curl systemd nginx
            else
                yum install -y python3 python3-pip curl systemd nginx
            fi
            ;;
        *)
            log_warning "Unsupported distribution: $DISTRO"
            log_info "Please install manually: python3, python3-pip, python3-venv, curl, systemd"
            ;;
    esac
    
    log_success "System dependencies installed"
}

# Create system user
create_user() {
    if ! id "$SERVICE_USER" &>/dev/null; then
        log_info "Creating service user: $SERVICE_USER"
        useradd --system --home-dir "$INSTALL_DIR" --shell /bin/false "$SERVICE_USER"
        log_success "Service user created"
    else
        log_info "Service user already exists: $SERVICE_USER"
    fi
}

# Create directories
create_directories() {
    log_info "Creating application directories..."
    
    mkdir -p "$INSTALL_DIR"
    mkdir -p "$CONFIG_DIR"
    mkdir -p "$LOG_DIR"
    mkdir -p "$DATA_DIR"
    mkdir -p "$DATA_DIR/reports"
    
    # Set ownership and permissions
    chown -R "$SERVICE_USER:$SERVICE_USER" "$INSTALL_DIR" "$LOG_DIR" "$DATA_DIR"
    chmod 755 "$CONFIG_DIR"
    chmod 750 "$LOG_DIR" "$DATA_DIR"
    
    log_success "Directories created"
}

# Install application
install_application() {
    log_info "Installing application..."
    
    # Copy application files
    cp -r ../src "$INSTALL_DIR/"
    cp -r ../config "$INSTALL_DIR/"
    cp -r ../web "$INSTALL_DIR/"
    cp ../requirements.txt "$INSTALL_DIR/"
    cp ../main_entry_point.py "$INSTALL_DIR/"
    
    # Create virtual environment
    python3 -m venv "$INSTALL_DIR/venv"
    source "$INSTALL_DIR/venv/bin/activate"
    
    # Install Python dependencies
    pip install --upgrade pip
    pip install -r "$INSTALL_DIR/requirements.txt"
    
    # Set ownership
    chown -R "$SERVICE_USER:$SERVICE_USER" "$INSTALL_DIR"
    
    log_success "Application installed"
}

# Create systemd service
create_service() {
    log_info "Creating systemd service..."
    
    cat > "/etc/systemd/system/$SERVICE_NAME.service" << EOF
[Unit]
Description=Universal Project - Enterprise Filename Manipulator
After=network.target
Wants=network.target

[Service]
Type=exec
User=$SERVICE_USER
Group=$SERVICE_USER
WorkingDirectory=$INSTALL_DIR
Environment=PYTHONPATH=$INSTALL_DIR
Environment=APP_ENV=production
ExecStart=$INSTALL_DIR/venv/bin/python -m uvicorn src.integrations.api_interface:create_api --host 0.0.0.0 --port 8000 --factory
ExecReload=/bin/kill -HUP \$MAINPID
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
SyslogIdentifier=$SERVICE_NAME

# Security settings
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=$LOG_DIR $DATA_DIR $CONFIG_DIR
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
AmbientCapabilities=CAP_NET_BIND_SERVICE

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    systemctl enable "$SERVICE_NAME"
    
    log_success "Systemd service created"
}

# Configure nginx (optional)
configure_nginx() {
    if command -v nginx &> /dev/null; then
        log_info "Configuring nginx reverse proxy..."
        
        cat > "/etc/nginx/sites-available/$APP_NAME" << EOF
server {
    listen 80;
    server_name localhost;
    
    client_max_body_size 100M;
    
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_cache_bypass \$http_upgrade;
        proxy_read_timeout 86400;
    }
    
    location /static/ {
        alias $INSTALL_DIR/web/static/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }
    
    access_log $LOG_DIR/nginx-access.log;
    error_log $LOG_DIR/nginx-error.log;
}
EOF
        
        # Enable site if using sites-enabled pattern
        if [[ -d /etc/nginx/sites-enabled ]]; then
            ln -sf "/etc/nginx/sites-available/$APP_NAME" "/etc/nginx/sites-enabled/"
        fi
        
        # Test nginx configuration
        if nginx -t; then
            systemctl reload nginx
            log_success "Nginx configured"
        else
            log_warning "Nginx configuration test failed"
        fi
    else
        log_info "Nginx not found, skipping reverse proxy setup"
    fi
}

# Create default configuration
create_config() {
    log_info "Creating default configuration..."
    
    cat > "$CONFIG_DIR/production.yaml" << EOF
application:
  name: "Universal Project"
  version: "$APP_VERSION"
  environment: "production"
  debug: false

logging:
  level: "INFO"
  file: "$LOG_DIR/app.log"
  max_file_size: "100MB"
  backup_count: 5
  format: "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s"

security:
  secret_key: "$(openssl rand -base64 32)"
  session_timeout: 3600
  max_login_attempts: 5

api:
  host: "0.0.0.0"
  port: 8000
  workers: 4
  max_request_size: 104857600  # 100MB

storage:
  data_directory: "$DATA_DIR"
  reports_directory: "$DATA_DIR/reports"
  temp_directory: "/tmp/universal-project"
  
performance:
  cache_enabled: true
  cache_size: 1000
  async_enabled: true
  max_concurrent_tasks: 10
EOF
    
    chown "$SERVICE_USER:$SERVICE_USER" "$CONFIG_DIR/production.yaml"
    chmod 640 "$CONFIG_DIR/production.yaml"
    
    log_success "Configuration created"
}

# Setup log rotation
setup_log_rotation() {
    log_info "Setting up log rotation..."
    
    cat > "/etc/logrotate.d/$APP_NAME" << EOF
$LOG_DIR/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 $SERVICE_USER $SERVICE_USER
    postrotate
        systemctl reload $SERVICE_NAME > /dev/null 2>&1 || true
    endscript
}
EOF
    
    log_success "Log rotation configured"
}

# Create backup script
create_backup_script() {
    log_info "Creating backup script..."
    
    cat > "/usr/local/bin/$APP_NAME-backup" << 'EOF'
#!/bin/bash
# Universal Project Backup Script

BACKUP_DIR="/opt/backups/universal-project"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/backup_$TIMESTAMP.tar.gz"

mkdir -p "$BACKUP_DIR"

# Create backup
tar -czf "$BACKUP_FILE" \
    -C / \
    opt/universal-project/config \
    var/lib/universal-project \
    etc/universal-project

# Keep only last 30 backups
find "$BACKUP_DIR" -name "backup_*.tar.gz" -mtime +30 -delete

echo "Backup created: $BACKUP_FILE"
EOF
    
    chmod +x "/usr/local/bin/$APP_NAME-backup"
    
    # Create backup cron job
    echo "0 2 * * * root /usr/local/bin/$APP_NAME-backup" > "/etc/cron.d/$APP_NAME-backup"
    
    log_success "Backup script created"
}

# Firewall configuration
configure_firewall() {
    if command -v ufw &> /dev/null; then
        log_info "Configuring UFW firewall..."
        ufw allow 80/tcp
        ufw allow 443/tcp
        ufw allow 8000/tcp
        log_success "UFW firewall configured"
    elif command -v firewall-cmd &> /dev/null; then
        log_info "Configuring firewalld..."
        firewall-cmd --permanent --add-port=80/tcp
        firewall-cmd --permanent --add-port=443/tcp
        firewall-cmd --permanent --add-port=8000/tcp
        firewall-cmd --reload
        log_success "Firewalld configured"
    else
        log_warning "No supported firewall found. Please configure manually."
    fi
}

# Start services
start_services() {
    log_info "Starting services..."
    
    systemctl start "$SERVICE_NAME"
    sleep 5
    
    if systemctl is-active --quiet "$SERVICE_NAME"; then
        log_success "Universal Project service started"
    else
        log_error "Failed to start Universal Project service"
        systemctl status "$SERVICE_NAME"
        exit 1
    fi
}

# Installation summary
installation_summary() {
    echo
    echo "=========================================="
    echo "  Universal Project Installation Complete"
    echo "=========================================="
    echo
    echo "Application installed in: $INSTALL_DIR"
    echo "Configuration directory: $CONFIG_DIR"
    echo "Log directory: $LOG_DIR"
    echo "Data directory: $DATA_DIR"
    echo "Service user: $SERVICE_USER"
    echo "Service name: $SERVICE_NAME"
    echo
    echo "Service status:"
    systemctl status "$SERVICE_NAME" --no-pager -l
    echo
    echo "Web interface: http://localhost"
    echo "API endpoint: http://localhost:8000"
    echo "Health check: http://localhost:8000/health"
    echo
    echo "Useful commands:"
    echo "  Start service:     systemctl start $SERVICE_NAME"
    echo "  Stop service:      systemctl stop $SERVICE_NAME"
    echo "  Service status:    systemctl status $SERVICE_NAME"
    echo "  View logs:         journalctl -u $SERVICE_NAME -f"
    echo "  Configuration:     $CONFIG_DIR/production.yaml"
    echo "  Create backup:     /usr/local/bin/$APP_NAME-backup"
    echo
}

# Rollback function
rollback() {
    log_warning "Rolling back installation..."
    
    systemctl stop "$SERVICE_NAME" 2>/dev/null || true
    systemctl disable "$SERVICE_NAME" 2>/dev/null || true
    rm -f "/etc/systemd/system/$SERVICE_NAME.service"
    systemctl daemon-reload
    
    rm -rf "$INSTALL_DIR"
    rm -rf "$CONFIG_DIR"
    rm -rf "$LOG_DIR"
    rm -rf "$DATA_DIR"
    
    userdel "$SERVICE_USER" 2>/dev/null || true
    
    rm -f "/etc/nginx/sites-enabled/$APP_NAME" 2>/dev/null || true
    rm -f "/etc/nginx/sites-available/$APP_NAME" 2>/dev/null || true
    rm -f "/etc/logrotate.d/$APP_NAME" 2>/dev/null || true
    rm -f "/usr/local/bin/$APP_NAME-backup" 2>/dev/null || true
    rm -f "/etc/cron.d/$APP_NAME-backup" 2>/dev/null || true
    
    log_success "Rollback completed"
}

# Main installation function
main() {
    log_info "Starting Universal Project installation..."
    
    # Trap for cleanup on error
    trap rollback ERR
    
    check_root
    detect_distro
    install_dependencies
    create_user
    create_directories
    install_application
    create_service
    configure_nginx
    create_config
    setup_log_rotation
    create_backup_script
    configure_firewall
    start_services
    
    # Remove trap on success
    trap - ERR
    
    installation_summary
}

# Run main function
main "$@"