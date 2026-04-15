"""
Comprehensive tests for the security module.
Tests encryption, credential management, privilege escalation, and audit logging.
"""

import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, Mock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "src"))

from src.core.security import (
    CRYPTOGRAPHY_AVAILABLE,
    AuditEvent,
    CredentialManager,
    EncryptionManager,
    PrivilegeLevel,
    PrivilegeManager,
    SecurityAuditor,
    SecurityConfig,
    SecurityContext,
    SecurityError,
    SecurityManager,
    SecuritySession,
    get_security_manager,
    initialize_security,
)


class TestSecurityConfig:
    """Test SecurityConfig dataclass."""

    def test_default_config(self):
        """Test default security configuration."""
        config = SecurityConfig()

        assert config.user_space_only is True
        assert config.allow_privilege_escalation is False
        assert config.required_privilege_level == PrivilegeLevel.USER
        assert config.audit_enabled is True
        assert config.encryption_enabled is True

    def test_custom_config(self):
        """Test custom security configuration."""
        config = SecurityConfig(
            user_space_only=False,
            allow_privilege_escalation=True,
            required_privilege_level=PrivilegeLevel.ADMIN,
            enterprise_mode=True,
        )

        assert config.user_space_only is False
        assert config.allow_privilege_escalation is True
        assert config.required_privilege_level == PrivilegeLevel.ADMIN
        assert config.enterprise_mode is True

    def test_password_policy(self):
        """Test default password policy."""
        config = SecurityConfig()

        assert config.password_policy["min_length"] == 8
        assert config.password_policy["require_uppercase"] is True
        assert config.password_policy["require_numbers"] is True


class TestAuditEvent:
    """Test AuditEvent dataclass."""

    def test_audit_event_creation(self):
        """Test creating audit event."""
        event = AuditEvent(
            event_type="login", user="testuser", action="authentication", status="success"
        )

        assert event.event_type == "login"
        assert event.user == "testuser"
        assert event.action == "authentication"
        assert event.status == "success"


class TestSecuritySession:
    """Test SecuritySession dataclass."""

    def test_session_creation(self):
        """Test creating security session."""
        session = SecuritySession(
            session_id="test123", user="testuser", privilege_level=PrivilegeLevel.USER
        )

        assert session.session_id == "test123"
        assert session.user == "testuser"
        assert session.privilege_level == PrivilegeLevel.USER


@pytest.mark.skipif(not CRYPTOGRAPHY_AVAILABLE, reason="cryptography not installed")
class TestEncryptionManager:
    """Test EncryptionManager class."""

    @pytest.fixture
    def encryption_manager(self):
        """Create EncryptionManager instance."""
        return EncryptionManager()

    def test_initialization(self, encryption_manager):
        """Test EncryptionManager initialization."""
        assert encryption_manager is not None

    def test_generate_key(self, encryption_manager):
        """Test key generation."""
        key = encryption_manager.generate_key()
        assert key is not None
        assert len(key) > 0

    def test_encrypt_decrypt_string(self, encryption_manager):
        """Test string encryption and decryption."""
        original = "sensitive_data_12345"

        encrypted = encryption_manager.encrypt_string(original)
        assert encrypted != original
        assert len(encrypted) > 0

        decrypted = encryption_manager.decrypt_string(encrypted)
        assert decrypted == original

    def test_encrypt_decrypt_bytes(self, encryption_manager):
        """Test bytes encryption and decryption."""
        original = b"binary_data_12345"

        encrypted = encryption_manager.encrypt_bytes(original)
        assert encrypted != original

        decrypted = encryption_manager.decrypt_bytes(encrypted)
        assert decrypted == original

    def test_hash_password(self, encryption_manager):
        """Test password hashing."""
        password = "MySecureP@ss123"

        hashed = encryption_manager.hash_password(password)
        assert hashed != password
        assert len(hashed) > 0

        # Same password should produce different hash (salt)
        hashed2 = encryption_manager.hash_password(password)
        assert hashed != hashed2

    def test_verify_password(self, encryption_manager):
        """Test password verification."""
        password = "MySecureP@ss123"

        hashed = encryption_manager.hash_password(password)

        # Correct password should verify
        assert encryption_manager.verify_password(password, hashed) is True

        # Wrong password should not verify
        assert encryption_manager.verify_password("WrongPassword", hashed) is False


class TestCredentialManager:
    """Test CredentialManager class."""

    @pytest.fixture
    def credential_manager(self):
        """Create CredentialManager instance."""
        return CredentialManager(app_name="test_app")

    def test_initialization(self, credential_manager):
        """Test CredentialManager initialization."""
        assert credential_manager is not None
        assert credential_manager.app_name == "test_app"

    @patch("keyring.set_password")
    @patch("keyring.get_password")
    def test_store_and_retrieve_credential(self, mock_get, mock_set, credential_manager):
        """Test storing and retrieving credentials."""
        mock_get.return_value = "test_password"

        # Store credential
        credential_manager.store_credential("test_user", "test_password")
        mock_set.assert_called_once()

        # Retrieve credential
        password = credential_manager.get_credential("test_user")
        assert password == "test_password"

    @patch("keyring.delete_password")
    def test_delete_credential(self, mock_delete, credential_manager):
        """Test deleting credentials."""
        credential_manager.delete_credential("test_user")
        mock_delete.assert_called_once()


class TestPrivilegeManager:
    """Test PrivilegeManager class."""

    @pytest.fixture
    def privilege_manager(self):
        """Create PrivilegeManager instance."""
        config = SecurityConfig()
        return PrivilegeManager(config)

    def test_initialization(self, privilege_manager):
        """Test PrivilegeManager initialization."""
        assert privilege_manager is not None

    def test_get_current_privilege_level(self, privilege_manager):
        """Test getting current privilege level."""
        level = privilege_manager.get_current_privilege_level()
        assert level in [PrivilegeLevel.USER, PrivilegeLevel.ADMIN]

    def test_is_admin(self, privilege_manager):
        """Test admin check."""
        is_admin = privilege_manager.is_admin()
        assert isinstance(is_admin, bool)

    def test_can_elevate_privileges(self, privilege_manager):
        """Test privilege elevation check."""
        can_elevate = privilege_manager.can_elevate_privileges()
        assert isinstance(can_elevate, bool)

    def test_request_elevation_not_allowed(self):
        """Test privilege elevation when not allowed."""
        config = SecurityConfig(allow_privilege_escalation=False)
        manager = PrivilegeManager(config)

        result = manager.request_elevation()
        assert result is False


class TestSecurityAuditor:
    """Test SecurityAuditor class."""

    @pytest.fixture
    def security_auditor(self, tmp_path):
        """Create SecurityAuditor instance."""
        audit_log = tmp_path / "audit.log"
        return SecurityAuditor(audit_log_path=str(audit_log))

    def test_initialization(self, security_auditor):
        """Test SecurityAuditor initialization."""
        assert security_auditor is not None

    def test_log_event(self, security_auditor):
        """Test logging audit event."""
        event = AuditEvent(
            event_type="test", user="testuser", action="test_action", status="success"
        )

        # Should not raise exception
        security_auditor.log_event(event)

    def test_log_authentication(self, security_auditor):
        """Test logging authentication event."""
        security_auditor.log_authentication("testuser", success=True)

        # Should create audit entry

    def test_log_access(self, security_auditor):
        """Test logging access event."""
        security_auditor.log_access("testuser", "/path/to/file", granted=True)

        # Should create audit entry

    def test_get_recent_events(self, security_auditor):
        """Test retrieving recent audit events."""
        # Log some events
        event = AuditEvent(
            event_type="test", user="testuser", action="test_action", status="success"
        )
        security_auditor.log_event(event)

        # Get recent events
        events = security_auditor.get_recent_events(limit=10)
        assert isinstance(events, list)


class TestSecurityManager:
    """Test SecurityManager class."""

    @pytest.fixture
    def security_manager(self, tmp_path):
        """Create SecurityManager instance."""
        config = SecurityConfig()
        return SecurityManager(
            app_name="test_app", config=config, audit_log_path=str(tmp_path / "audit.log")
        )

    def test_initialization(self, security_manager):
        """Test SecurityManager initialization."""
        assert security_manager is not None
        assert security_manager.app_name == "test_app"

    def test_validate_path_safe(self, security_manager):
        """Test path validation for safe paths."""
        safe_path = Path.cwd() / "test.txt"

        result = security_manager.validate_path(safe_path)
        assert result is True

    def test_validate_path_traversal(self, security_manager):
        """Test path validation blocks traversal attacks."""
        malicious_path = Path("../../etc/passwd")

        with pytest.raises(SecurityError):
            security_manager.validate_path(malicious_path, base_path=Path.cwd())

    def test_sanitize_filename(self, security_manager):
        """Test filename sanitization."""
        dangerous_name = 'file<>:"|?*.txt'

        safe_name = security_manager.sanitize_filename(dangerous_name)
        assert "<" not in safe_name
        assert ">" not in safe_name
        assert ":" not in safe_name

    def test_validate_input_safe(self, security_manager):
        """Test input validation for safe input."""
        safe_input = "normal_text_123"

        result = security_manager.validate_input(safe_input)
        assert result is True

    def test_validate_input_dangerous(self, security_manager):
        """Test input validation blocks dangerous patterns."""
        dangerous_inputs = [
            "<script>alert('xss')</script>",
            "'; DROP TABLE users; --",
            "../../../etc/passwd",
        ]

        for dangerous in dangerous_inputs:
            with pytest.raises(SecurityError):
                security_manager.validate_input(dangerous, strict=True)

    def test_create_session(self, security_manager):
        """Test session creation."""
        session = security_manager.create_session("testuser", PrivilegeLevel.USER)

        assert session is not None
        assert session.user == "testuser"
        assert session.privilege_level == PrivilegeLevel.USER

    def test_validate_session(self, security_manager):
        """Test session validation."""
        session = security_manager.create_session("testuser", PrivilegeLevel.USER)

        # Valid session
        assert security_manager.validate_session(session.session_id) is True

        # Invalid session
        assert security_manager.validate_session("invalid_id") is False

    def test_revoke_session(self, security_manager):
        """Test session revocation."""
        session = security_manager.create_session("testuser", PrivilegeLevel.USER)

        # Revoke session
        security_manager.revoke_session(session.session_id)

        # Session should no longer be valid
        assert security_manager.validate_session(session.session_id) is False


class TestSecurityIntegration:
    """Integration tests for security components."""

    def test_initialize_security(self, tmp_path):
        """Test security initialization."""
        config = {"security": {"user_space_only": True, "audit_enabled": True}}

        manager = initialize_security("test_app", config)

        assert manager is not None
        assert isinstance(manager, SecurityManager)

    def test_get_security_manager(self):
        """Test getting global security manager."""
        manager = get_security_manager()

        # May be None if not initialized
        assert manager is None or isinstance(manager, SecurityManager)


class TestSecurityEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_password(self):
        """Test handling empty password."""
        if CRYPTOGRAPHY_AVAILABLE:
            manager = EncryptionManager()

            # Should handle gracefully or raise appropriate error
            try:
                manager.hash_password("")
            except (ValueError, SecurityError):
                pass  # Expected

    def test_very_long_password(self):
        """Test handling very long password."""
        if CRYPTOGRAPHY_AVAILABLE:
            manager = EncryptionManager()

            long_password = "a" * 10000
            hashed = manager.hash_password(long_password)

            assert hashed is not None

    def test_unicode_in_filename(self):
        """Test sanitizing unicode filenames."""
        config = SecurityConfig()
        manager = SecurityManager("test_app", config)

        unicode_name = "文件名_ファイル.txt"
        sanitized = manager.sanitize_filename(unicode_name)

        assert sanitized is not None

    def test_null_bytes_in_path(self):
        """Test blocking null bytes in paths."""
        config = SecurityConfig()
        manager = SecurityManager("test_app", config)

        malicious_path = "file\x00.txt"

        with pytest.raises(SecurityError):
            manager.validate_input(malicious_path, strict=True)
