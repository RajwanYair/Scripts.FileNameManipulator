"""
Security framework for user-space execution, privilege escalation, encryption, and enterprise features.
Enhanced with comprehensive security measures following universal framework principles v10.0.0.
"""
import os
import sys
import json
import keyring
import getpass
import hashlib
import secrets
import hmac
import base64
from pathlib import Path
from typing import Dict, Any, Optional, List, Union, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import re

try:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.backends import default_backend
    from cryptography.fernet import Fernet
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False

from src.utils.cross_platform import get_platform_info
from src.core.logging_framework import ErrorCategory


class SecurityError(Exception):
    """Security-related exceptions."""
    pass


class PrivilegeLevel(Enum):
    """Privilege escalation levels."""
    USER = "user"
    ELEVATED = "elevated"
    ADMIN = "admin"
    SYSTEM = "system"


class SecurityContext(Enum):
    """Security context types."""
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    ENTERPRISE = "enterprise"
    RESTRICTED = "restricted"


@dataclass
class SecurityConfig:
    """Enhanced security configuration settings."""
    user_space_only: bool = True
    allow_privilege_escalation: bool = False
    required_privilege_level: PrivilegeLevel = PrivilegeLevel.USER
    audit_enabled: bool = True
    credential_storage_enabled: bool = True
    enterprise_mode: bool = False
    encryption_enabled: bool = True
    input_validation: str = "strict"
    path_traversal_protection: bool = True
    file_access_restrictions: bool = True
    secure_temp_files: bool = True
    session_timeout: int = 3600  # seconds
    max_login_attempts: int = 3
    password_policy: Dict[str, Any] = field(default_factory=lambda: {
        "min_length": 8,
        "require_uppercase": True,
        "require_lowercase": True,
        "require_numbers": True,
        "require_symbols": True
    })


@dataclass
class AuditEvent:
    """Security audit event structure."""
    timestamp: datetime
    event_type: str
    user_id: Optional[str]
    action: str
    resource: Optional[str]
    result: str  # success, failure, blocked
    details: Dict[str, Any]
    ip_address: Optional[str] = None
    session_id: Optional[str] = None
    risk_level: str = "low"  # low, medium, high, critical


@dataclass
class SecuritySession:
    """Security session management."""
    session_id: str
    user_id: str
    created_at: datetime
    last_accessed: datetime
    ip_address: Optional[str]
    permissions: List[str]
    expires_at: datetime
    is_active: bool = True


class EncryptionManager:
    """
    Advanced encryption manager for securing sensitive data.
    Supports both symmetric and asymmetric encryption.
    """
    
    def __init__(self, config: SecurityConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._encryption_key = None
        self._key_file_path = Path.home() / ".secure" / "encryption.key"
        
    def initialize_encryption(self) -> None:
        """Initialize encryption system with key generation or loading."""
        if not CRYPTOGRAPHY_AVAILABLE:
            self.logger.warning("Cryptography library not available, encryption disabled")
            return
            
        if not self.config.encryption_enabled:
            self.logger.info("Encryption disabled in configuration")
            return
            
        try:
            # Ensure secure directory exists
            self._key_file_path.parent.mkdir(parents=True, exist_ok=True)
            
            if self._key_file_path.exists():
                self._load_encryption_key()
            else:
                self._generate_encryption_key()
                
            self.logger.info("Encryption system initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize encryption: {e}")
            raise SecurityError(f"Encryption initialization failed: {e}")
            
    def _generate_encryption_key(self) -> None:
        """Generate and securely store a new encryption key."""
        key = Fernet.generate_key()
        
        # Store key securely
        with open(self._key_file_path, 'wb') as f:
            f.write(key)
            
        # Set restrictive permissions
        self._key_file_path.chmod(0o600)
        self._encryption_key = key
        self.logger.info("New encryption key generated and stored")
        
    def _load_encryption_key(self) -> None:
        """Load existing encryption key."""
        with open(self._key_file_path, 'rb') as f:
            self._encryption_key = f.read()
        self.logger.debug("Encryption key loaded from secure storage")
        
    def encrypt_data(self, data: Union[str, bytes]) -> str:
        """Encrypt data using Fernet symmetric encryption."""
        if not self._encryption_key:
            raise SecurityError("Encryption not initialized")
            
        if isinstance(data, str):
            data = data.encode('utf-8')
            
        f = Fernet(self._encryption_key)
        encrypted_data = f.encrypt(data)
        return base64.b64encode(encrypted_data).decode('utf-8')
        
    def decrypt_data(self, encrypted_data: str) -> str:
        """Decrypt data using Fernet symmetric encryption."""
        if not self._encryption_key:
            raise SecurityError("Encryption not initialized")
            
        try:
            encrypted_bytes = base64.b64decode(encrypted_data.encode('utf-8'))
            f = Fernet(self._encryption_key)
            decrypted_bytes = f.decrypt(encrypted_bytes)
            return decrypted_bytes.decode('utf-8')
        except Exception as e:
            raise SecurityError(f"Decryption failed: {e}")
            
    def generate_hash(self, data: str, salt: Optional[str] = None) -> tuple:
        """Generate secure hash with salt."""
        if salt is None:
            salt = secrets.token_hex(16)
        
        # Use PBKDF2 for password hashing
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt.encode('utf-8'),
            iterations=100000,
            backend=default_backend()
        )
        hash_value = kdf.derive(data.encode('utf-8'))
        return base64.b64encode(hash_value).decode('utf-8'), salt
        
    def verify_hash(self, data: str, hash_value: str, salt: str) -> bool:
        """Verify data against hash."""
        computed_hash, _ = self.generate_hash(data, salt)
        return hmac.compare_digest(hash_value, computed_hash)


class CredentialManager:
    """
    Enhanced credential storage using platform-native mechanisms.
    Follows principle of least privilege and secure defaults.
    """
    
    def __init__(self, app_name: str):
        self.app_name = app_name
        self.logger = logging.getLogger(__name__)
        
    def store_credential(self, service: str, username: str, password: str) -> bool:
        """Store credential securely using system keyring."""
        try:
            keyring.set_password(f"{self.app_name}.{service}", username, password)
            self.logger.info(f"Credential stored for service: {service}", 
                           username=username)
            return True
        except Exception as e:
            self.logger.error(
                f"Failed to store credential for service: {service}",
                exception=e,
                category=ErrorCategory.SYSTEM,
                suggestions=["Check system keyring availability", 
                           "Verify user permissions"]
            )
            return False
            
    def get_credential(self, service: str, username: str) -> Optional[str]:
        """Retrieve credential from secure storage."""
        try:
            password = keyring.get_password(f"{self.app_name}.{service}", username)
            if password:
                self.logger.debug(f"Retrieved credential for service: {service}",
                                username=username)
            return password
        except Exception as e:
            self.logger.error(
                f"Failed to retrieve credential for service: {service}",
                exception=e,
                category=ErrorCategory.SYSTEM
            )
            return None
            
    def delete_credential(self, service: str, username: str) -> bool:
        """Delete credential from secure storage."""
        try:
            keyring.delete_password(f"{self.app_name}.{service}", username)
            self.logger.info(f"Deleted credential for service: {service}",
                           username=username)
            return True
        except Exception as e:
            self.logger.error(
                f"Failed to delete credential for service: {service}",
                exception=e,
                category=ErrorCategory.SYSTEM
            )
            return False
            
    def list_services(self) -> List[str]:
        """List available credential services."""
        # This is a simplified implementation
        # Real implementation would query the keyring
        return []


class PrivilegeManager:
    """
    Manage privilege escalation following security-first principles.
    Implements selective escalation only when required.
    """
    
    def __init__(self, config: SecurityConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._current_level = PrivilegeLevel.USER
        
    def get_current_privilege_level(self) -> PrivilegeLevel:
        """Get current privilege level."""
        return self._current_level
        
    def is_admin(self) -> bool:
        """Check if running with administrative privileges."""
        platform_info = get_platform_info()
        
        try:
            if platform_info.is_windows:
                import ctypes
                return ctypes.windll.shell32.IsUserAnAdmin() != 0
            else:
                return os.geteuid() == 0
        except Exception as e:
            self.logger.warning(
                "Failed to check admin privileges",
                exception=e,
                category=ErrorCategory.SYSTEM
            )
            return False
            
    def require_privilege_level(self, required_level: PrivilegeLevel) -> bool:
        """
        Check if current privilege level meets requirements.
        Returns True if sufficient, False otherwise.
        """
        if not self.config.allow_privilege_escalation:
            if required_level != PrivilegeLevel.USER:
                self.logger.error(
                    f"Privilege escalation disabled but {required_level.value} required",
                    category=ErrorCategory.PERMISSION,
                    suggestions=[
                        "Enable privilege escalation in configuration",
                        "Run with appropriate privileges",
                        "Use user-space alternative"
                    ]
                )
                return False
                
        current_is_admin = self.is_admin()
        
        # Check privilege requirements
        if required_level == PrivilegeLevel.ADMIN and not current_is_admin:
            self.logger.error(
                "Administrative privileges required",
                category=ErrorCategory.PERMISSION,
                suggestions=[
                    "Run as administrator/root",
                    "Use sudo/runas",
                    "Check if user-space alternative exists"
                ]
            )
            return False
            
        return True
        
    def request_elevation(self, reason: str) -> bool:
        """
        Request privilege elevation with user consent.
        Returns True if elevation successful, False otherwise.
        """
        if not self.config.allow_privilege_escalation:
            self.logger.error(
                "Privilege escalation is disabled",
                category=ErrorCategory.PERMISSION
            )
            return False
            
        self.logger.warning(
            f"Privilege elevation requested: {reason}",
            category=ErrorCategory.PERMISSION,
            user_action_required=True,
            suggestions=["Review the operation requiring elevation"]
        )
        
        # In a real implementation, this would:
        # 1. Show user consent dialog
        # 2. Use platform-specific elevation (UAC, sudo, etc.)
        # 3. Restart with elevated privileges if needed
        
        return False  # Stub implementation


class EnterpriseNetworkManager:
    """
    Enterprise network configuration and proxy management.
    Handles corporate environments and security policies.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self._proxy_config = None
        
    def detect_corporate_environment(self) -> bool:
        """Detect if running in corporate environment."""
        indicators = [
            # Domain membership
            os.getenv("USERDNSDOMAIN") is not None,
            # Corporate proxy environment variables
            any(var in os.environ for var in ["HTTP_PROXY", "HTTPS_PROXY", "CORPORATE_PROXY"]),
            # Common corporate domain patterns
            any(domain in os.getenv("USERDNSDOMAIN", "").lower() 
                for domain in [".corp", ".corporate", ".internal"]),
        ]
        
        is_corporate = any(indicators)
        if is_corporate:
            self.logger.info("Corporate environment detected")
            
        return is_corporate
        
    def configure_proxy(self) -> Dict[str, Any]:
        """Configure proxy settings for corporate environments."""
        if self._proxy_config:
            return self._proxy_config
            
        proxy_config = {
            "enabled": False,
            "http_proxy": None,
            "https_proxy": None,
            "no_proxy": "localhost,127.0.0.1,.local",
            "auth_required": False
        }
        
        # Check configuration
        network_config = self.config.get("network", {})
        proxy_settings = network_config.get("proxy", {})
        
        if proxy_settings.get("enabled", False):
            proxy_url = proxy_settings.get("url")
            if proxy_url:
                proxy_config.update({
                    "enabled": True,
                    "http_proxy": proxy_url,
                    "https_proxy": proxy_url,
                    "auth_required": bool(proxy_settings.get("auth"))
                })
                
        # Check environment variables
        env_http_proxy = os.getenv("HTTP_PROXY") or os.getenv("http_proxy")
        env_https_proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
        
        if env_http_proxy or env_https_proxy:
            proxy_config.update({
                "enabled": True,
                "http_proxy": env_http_proxy,
                "https_proxy": env_https_proxy
            })
            
        self._proxy_config = proxy_config
        
        if proxy_config["enabled"]:
            self.logger.info("Proxy configuration applied",
                           http_proxy=proxy_config["http_proxy"],
                           https_proxy=proxy_config["https_proxy"])
                           
        return proxy_config
        
    def apply_network_configuration(self) -> None:
        """Apply enterprise network configuration."""
        proxy_config = self.configure_proxy()
        
        if proxy_config["enabled"]:
            # Apply proxy settings to environment
            if proxy_config["http_proxy"]:
                os.environ["HTTP_PROXY"] = proxy_config["http_proxy"]
                os.environ["http_proxy"] = proxy_config["http_proxy"]
                
            if proxy_config["https_proxy"]:
                os.environ["HTTPS_PROXY"] = proxy_config["https_proxy"]
                os.environ["https_proxy"] = proxy_config["https_proxy"]
                
            if proxy_config["no_proxy"]:
                os.environ["NO_PROXY"] = proxy_config["no_proxy"]
                os.environ["no_proxy"] = proxy_config["no_proxy"]


class SecurityAuditor:
    """
    Security auditing and compliance reporting.
    Tracks security-relevant operations and access patterns.
    """
    
    def __init__(self, config: SecurityConfig, audit_file: Optional[Path] = None):
        self.config = config
        self.audit_file = audit_file
        self.logger = logging.getLogger(__name__)
        
    def log_security_event(self, event_type: str, details: Dict[str, Any]) -> None:
        """Log security-relevant event."""
        if not self.config.audit_enabled:
            return
            
        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "user": getpass.getuser(),
            "platform": get_platform_info().system,
            "details": details
        }
        
        if self.audit_file:
            try:
                with open(self.audit_file, "a", encoding="utf-8") as f:
                    f.write(json.dumps(audit_entry) + "\n")
            except Exception as e:
                self.logger.error(
                    "Failed to write audit log",
                    exception=e,
                    category=ErrorCategory.FILE_SYSTEM
                )
                
        self.logger.info(f"Security event: {event_type}", **details)
        
    def audit_privilege_request(self, level: PrivilegeLevel, reason: str) -> None:
        """Audit privilege escalation requests."""
        self.log_security_event("privilege_request", {
            "requested_level": level.value,
            "reason": reason,
            "current_admin": PrivilegeManager(self.config).is_admin()
        })
        
    def audit_credential_access(self, service: str, action: str) -> None:
        """Audit credential storage access."""
        self.log_security_event("credential_access", {
            "service": service,
            "action": action
        })


class SecurityManager:
    """
    Main security manager coordinating all security components.
    Provides unified interface for security operations.
    """
    
    def __init__(self, app_name: str, config: Dict[str, Any]):
        self.app_name = app_name
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Parse security configuration
        security_config = config.get("security", {})
        self.security_config = SecurityConfig(
            user_space_only=security_config.get("user_space", True),
            allow_privilege_escalation=security_config.get("privilege_escalation") != "none",
            audit_enabled=security_config.get("audit_enabled", False)
        )
        
        # Initialize components
        self.credential_manager = CredentialManager(app_name)
        self.privilege_manager = PrivilegeManager(self.security_config)
        self.network_manager = EnterpriseNetworkManager(config)
        self.auditor = SecurityAuditor(self.security_config)
        
        # Apply initial configuration
        self._initialize_security()
        
    def _initialize_security(self) -> None:
        """Initialize security subsystems."""
        self.logger.info("Initializing security framework",
                        user_space_only=self.security_config.user_space_only,
                        audit_enabled=self.security_config.audit_enabled)
        
        # Apply network configuration
        if self.network_manager.detect_corporate_environment():
            self.network_manager.apply_network_configuration()
            
        # Log initialization
        self.auditor.log_security_event("security_init", {
            "app_name": self.app_name,
            "user_space_only": self.security_config.user_space_only,
            "privilege_escalation_allowed": self.security_config.allow_privilege_escalation
        })
        
    def require_privilege_level(self, level: PrivilegeLevel, reason: str = "") -> bool:
        """Require specific privilege level for operation."""
        self.auditor.audit_privilege_request(level, reason)
        return self.privilege_manager.require_privilege_level(level)
        
    def get_credential(self, service: str, username: str) -> Optional[str]:
        """Get credential with auditing."""
        self.auditor.audit_credential_access(service, "retrieve")
        return self.credential_manager.get_credential(service, username)
        
    def store_credential(self, service: str, username: str, password: str) -> bool:
        """Store credential with auditing."""
        self.auditor.audit_credential_access(service, "store")
        return self.credential_manager.store_credential(service, username, password)


# Global security manager instance (initialized by application)
security_manager: Optional[SecurityManager] = None


def initialize_security(app_name: str, config: Dict[str, Any]) -> SecurityManager:
    """Initialize global security manager."""
    global security_manager
    security_manager = SecurityManager(app_name, config)
    return security_manager


def get_security_manager() -> Optional[SecurityManager]:
    """Get the global security manager instance."""
    return security_manager