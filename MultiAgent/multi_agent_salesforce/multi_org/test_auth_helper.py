"""
Unit tests for credential encryption module.

Tests cover:
- AES-256 encryption/decryption
- Credential storage and retrieval
- Credential validation
- Logging sanitization
- Error message safety
"""

import pytest
import json
import os
from pathlib import Path
from unittest.mock import patch, MagicMock
from multi_agent_salesforce.multi_org.auth_helper import (
    AuthHelper,
    sanitize_for_logging,
    validate_credentials,
    create_safe_error_message,
    CredentialEncryptionError,
    CredentialValidationError
)


class TestAuthHelper:
    """Test suite for AuthHelper class."""
    
    @pytest.fixture
    def temp_credentials_file(self, tmp_path):
        """Create a temporary credentials file for testing."""
        return tmp_path / "test_credentials.enc"
    
    @pytest.fixture
    def auth_helper(self, temp_credentials_file):
        """Create AuthHelper instance with test credentials file."""
        return AuthHelper(
            credentials_file=temp_credentials_file,
            master_key="test_master_key_12345"
        )
    
    def test_encrypt_and_decrypt_credentials(self, auth_helper):
        """Test that credentials can be encrypted and decrypted correctly."""
        # Arrange
        org_id = "test_org_001"
        username = "user@example.com"
        password = "SecurePassword123!"
        security_token = "ABC123TOKEN"
        
        # Act
        auth_helper.encrypt_credentials(org_id, username, password, security_token)
        decrypted = auth_helper.decrypt_credentials(org_id)
        
        # Assert
        assert decrypted["username"] == username
        assert decrypted["password"] == password
        assert decrypted["security_token"] == security_token
    
    def test_encrypt_multiple_orgs(self, auth_helper):
        """Test storing credentials for multiple organizations."""
        # Arrange
        orgs = [
            ("org1", "user1@example.com", "pass1", "token1"),
            ("org2", "user2@example.com", "pass2", "token2"),
            ("org3", "user3@example.com", "pass3", "token3"),
        ]
        
        # Act
        for org_id, username, password, token in orgs:
            auth_helper.encrypt_credentials(org_id, username, password, token)
        
        # Assert
        stored_orgs = auth_helper.list_stored_orgs()
        assert len(stored_orgs) == 3
        assert "org1" in stored_orgs
        assert "org2" in stored_orgs
        assert "org3" in stored_orgs
        
        # Verify each org's credentials
        for org_id, username, password, token in orgs:
            decrypted = auth_helper.decrypt_credentials(org_id)
            assert decrypted["username"] == username
            assert decrypted["password"] == password
            assert decrypted["security_token"] == token
    
    def test_decrypt_nonexistent_org(self, auth_helper):
        """Test that decrypting non-existent org raises error."""
        with pytest.raises(CredentialEncryptionError, match="No credentials found"):
            auth_helper.decrypt_credentials("nonexistent_org")
    
    def test_delete_credentials(self, auth_helper):
        """Test deleting stored credentials."""
        # Arrange
        org_id = "test_org_delete"
        auth_helper.encrypt_credentials(org_id, "user@example.com", "pass", "token")
        
        # Act
        result = auth_helper.delete_credentials(org_id)
        
        # Assert
        assert result is True
        assert org_id not in auth_helper.list_stored_orgs()
        
        with pytest.raises(CredentialEncryptionError):
            auth_helper.decrypt_credentials(org_id)
    
    def test_delete_nonexistent_credentials(self, auth_helper):
        """Test deleting non-existent credentials returns False."""
        result = auth_helper.delete_credentials("nonexistent_org")
        assert result is False
    
    def test_credentials_persist_across_instances(self, temp_credentials_file):
        """Test that credentials persist when creating new AuthHelper instance."""
        # Arrange
        org_id = "persist_test_org"
        username = "persist@example.com"
        password = "PersistPass123"
        token = "PERSIST_TOKEN"
        master_key = "consistent_master_key"
        
        # Act - Store with first instance
        helper1 = AuthHelper(temp_credentials_file, master_key)
        helper1.encrypt_credentials(org_id, username, password, token)
        
        # Act - Retrieve with second instance
        helper2 = AuthHelper(temp_credentials_file, master_key)
        decrypted = helper2.decrypt_credentials(org_id)
        
        # Assert
        assert decrypted["username"] == username
        assert decrypted["password"] == password
        assert decrypted["security_token"] == token
    
    def test_different_master_keys_produce_different_encryption(self, temp_credentials_file):
        """Test that different master keys produce different encrypted data."""
        # Arrange
        org_id = "test_org"
        username = "user@example.com"
        password = "password123"
        token = "token123"
        
        # Act
        helper1 = AuthHelper(temp_credentials_file, "master_key_1")
        helper1.encrypt_credentials(org_id, username, password, token)
        
        # Read encrypted data
        with open(temp_credentials_file, 'r') as f:
            encrypted1 = json.load(f)[org_id]
        
        # Encrypt with different key
        helper2 = AuthHelper(temp_credentials_file, "master_key_2")
        helper2.encrypt_credentials(org_id, username, password, token)
        
        with open(temp_credentials_file, 'r') as f:
            encrypted2 = json.load(f)[org_id]
        
        # Assert
        assert encrypted1 != encrypted2
    
    def test_encryption_produces_different_output_each_time(self, auth_helper):
        """Test that encryption uses random IV, producing different ciphertext each time."""
        # Arrange
        org_id = "test_org"
        username = "user@example.com"
        password = "password123"
        token = "token123"
        
        # Act - Encrypt twice
        auth_helper.encrypt_credentials(org_id, username, password, token)
        with open(auth_helper.credentials_file, 'r') as f:
            encrypted1 = json.load(f)[org_id]
        
        auth_helper.encrypt_credentials(org_id, username, password, token)
        with open(auth_helper.credentials_file, 'r') as f:
            encrypted2 = json.load(f)[org_id]
        
        # Assert - Different ciphertext due to random IV
        assert encrypted1 != encrypted2
        
        # But decryption should still work
        decrypted = auth_helper.decrypt_credentials(org_id)
        assert decrypted["username"] == username
    
    def test_corrupted_file_handling(self, temp_credentials_file, auth_helper):
        """Test that corrupted credentials file is handled gracefully."""
        # Arrange - Create corrupted file
        with open(temp_credentials_file, 'w') as f:
            f.write("corrupted data {not valid json")
        
        # Act - Should return empty list instead of crashing
        orgs = auth_helper.list_stored_orgs()
        
        # Assert
        assert orgs == []
    
    def test_atomic_file_write(self, auth_helper):
        """Test that credentials are written atomically."""
        # Arrange
        org_id = "atomic_test_org"
        
        # Act
        auth_helper.encrypt_credentials(org_id, "user@example.com", "pass", "token")
        
        # Assert - File should exist and be valid JSON
        assert auth_helper.credentials_file.exists()
        with open(auth_helper.credentials_file, 'r') as f:
            data = json.load(f)
            assert org_id in data
        
        # Temp file should not exist
        temp_file = auth_helper.credentials_file.with_suffix('.tmp')
        assert not temp_file.exists()


class TestSanitizeForLogging:
    """Test suite for sanitize_for_logging function."""
    
    def test_sanitize_password(self):
        """Test that passwords are redacted in logs."""
        # Arrange
        data = {
            "username": "user@example.com",
            "password": "SecretPassword123"
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["username"] == "user@example.com"
        assert sanitized["password"] == "***REDACTED***"
    
    def test_sanitize_security_token(self):
        """Test that security tokens are redacted in logs."""
        # Arrange
        data = {
            "username": "user@example.com",
            "security_token": "ABC123TOKEN"
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["security_token"] == "***REDACTED***"
    
    def test_sanitize_multiple_sensitive_fields(self):
        """Test that multiple sensitive fields are redacted."""
        # Arrange
        data = {
            "username": "user@example.com",
            "password": "pass123",
            "security_token": "token123",
            "api_key": "key123",
            "org_id": "org_001"
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["username"] == "user@example.com"
        assert sanitized["org_id"] == "org_001"
        assert sanitized["password"] == "***REDACTED***"
        assert sanitized["security_token"] == "***REDACTED***"
        assert sanitized["api_key"] == "***REDACTED***"
    
    def test_sanitize_nested_dict(self):
        """Test that nested dictionaries are sanitized recursively."""
        # Arrange
        data = {
            "org_info": {
                "org_id": "org_001",
                "credentials": {
                    "username": "user@example.com",
                    "password": "secret"
                }
            }
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["org_info"]["org_id"] == "org_001"
        assert sanitized["org_info"]["credentials"]["username"] == "user@example.com"
        assert sanitized["org_info"]["credentials"]["password"] == "***REDACTED***"
    
    def test_sanitize_list_of_dicts(self):
        """Test that lists of dictionaries are sanitized."""
        # Arrange
        data = {
            "orgs": [
                {"org_id": "org1", "password": "pass1"},
                {"org_id": "org2", "password": "pass2"}
            ]
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["orgs"][0]["org_id"] == "org1"
        assert sanitized["orgs"][0]["password"] == "***REDACTED***"
        assert sanitized["orgs"][1]["org_id"] == "org2"
        assert sanitized["orgs"][1]["password"] == "***REDACTED***"
    
    def test_sanitize_custom_sensitive_keys(self):
        """Test sanitization with custom sensitive keys."""
        # Arrange
        data = {
            "username": "user@example.com",
            "custom_secret": "secret_value"
        }
        
        # Act
        sanitized = sanitize_for_logging(data, sensitive_keys=["custom_secret"])
        
        # Assert
        assert sanitized["username"] == "user@example.com"
        assert sanitized["custom_secret"] == "***REDACTED***"
    
    def test_sanitize_case_insensitive(self):
        """Test that sanitization is case-insensitive."""
        # Arrange
        data = {
            "Password": "pass1",
            "PASSWORD": "pass2",
            "PaSsWoRd": "pass3"
        }
        
        # Act
        sanitized = sanitize_for_logging(data)
        
        # Assert
        assert sanitized["Password"] == "***REDACTED***"
        assert sanitized["PASSWORD"] == "***REDACTED***"
        assert sanitized["PaSsWoRd"] == "***REDACTED***"


class TestValidateCredentials:
    """Test suite for validate_credentials function."""
    
    def test_valid_credentials(self):
        """Test that valid credentials pass validation."""
        # Should not raise exception
        validate_credentials(
            "user@example.com",
            "SecurePassword123",
            "ABC123TOKEN"
        )
    
    def test_invalid_username_no_at_symbol(self):
        """Test that username without @ symbol fails validation."""
        with pytest.raises(CredentialValidationError, match="valid email"):
            validate_credentials("invalid_username", "password123", "token")
    
    def test_invalid_username_empty(self):
        """Test that empty username fails validation."""
        with pytest.raises(CredentialValidationError, match="valid email"):
            validate_credentials("", "password123", "token")
    
    def test_invalid_password_too_short(self):
        """Test that short password fails validation."""
        with pytest.raises(CredentialValidationError, match="at least 8 characters"):
            validate_credentials("user@example.com", "short", "token")
    
    def test_invalid_password_empty(self):
        """Test that empty password fails validation."""
        with pytest.raises(CredentialValidationError, match="at least 8 characters"):
            validate_credentials("user@example.com", "", "token")
    
    def test_invalid_token_empty(self):
        """Test that empty security token fails validation."""
        with pytest.raises(CredentialValidationError, match="Security token is required"):
            validate_credentials("user@example.com", "password123", "")
    
    def test_multiple_validation_errors(self):
        """Test that multiple validation errors are reported together."""
        with pytest.raises(CredentialValidationError) as exc_info:
            validate_credentials("", "short", "")
        
        error_message = str(exc_info.value)
        assert "email" in error_message
        assert "8 characters" in error_message
        assert "token" in error_message


class TestCreateSafeErrorMessage:
    """Test suite for create_safe_error_message function."""
    
    def test_authentication_error(self):
        """Test that authentication errors produce safe messages."""
        error = Exception("Authentication failed: invalid password")
        message = create_safe_error_message(error, "org_001")
        
        assert "org_001" in message
        assert "Authentication failed" in message
        assert "password" not in message.lower() or "verify your credentials" in message
    
    def test_network_error(self):
        """Test that network errors produce safe messages."""
        error = Exception("Network connection failed")
        message = create_safe_error_message(error, "org_002")
        
        assert "org_002" in message
        assert "Network error" in message or "connection" in message.lower()
    
    def test_timeout_error(self):
        """Test that timeout errors produce safe messages."""
        error = Exception("Connection timeout after 30 seconds")
        message = create_safe_error_message(error, "org_003")
        
        assert "org_003" in message
        assert "timeout" in message.lower()
    
    def test_permission_error(self):
        """Test that permission errors produce safe messages."""
        error = Exception("Access denied: insufficient permissions")
        message = create_safe_error_message(error, "org_004")
        
        assert "org_004" in message
        assert "Access denied" in message or "permission" in message.lower()
    
    def test_generic_error(self):
        """Test that generic errors produce safe messages."""
        error = Exception("Unknown error occurred")
        message = create_safe_error_message(error, "org_005")
        
        assert "org_005" in message
        assert "Failed to connect" in message
    
    def test_error_message_does_not_expose_credentials(self):
        """Test that error messages never expose credentials."""
        # Even if the original error contains credentials, they should not appear
        error = Exception("Login failed with password: SecretPass123 and token: ABC123")
        message = create_safe_error_message(error, "org_006")
        
        # The safe message should not contain the actual credentials
        assert "SecretPass123" not in message
        assert "ABC123" not in message
        assert "org_006" in message


class TestAES256Encryption:
    """Test suite to verify AES-256 encryption properties."""
    
    def test_encryption_key_length(self, tmp_path):
        """Test that encryption uses 256-bit (32-byte) key."""
        auth_helper = AuthHelper(tmp_path / "test.enc", "test_key")
        
        # The derived key should be 32 bytes (256 bits)
        assert len(auth_helper._encryption_key) == 32
    
    def test_iv_randomness(self, tmp_path):
        """Test that each encryption uses a different IV."""
        auth_helper = AuthHelper(tmp_path / "test.enc", "test_key")
        
        # Encrypt the same data twice
        encrypted1 = auth_helper._encrypt_data("test data")
        encrypted2 = auth_helper._encrypt_data("test data")
        
        # The encrypted outputs should be different due to random IV
        assert encrypted1 != encrypted2
        
        # But both should decrypt to the same plaintext
        decrypted1 = auth_helper._decrypt_data(encrypted1)
        decrypted2 = auth_helper._decrypt_data(encrypted2)
        assert decrypted1 == decrypted2 == "test data"
    
    def test_encryption_decryption_roundtrip(self, tmp_path):
        """Test that encryption and decryption are inverse operations."""
        auth_helper = AuthHelper(tmp_path / "test.enc", "test_key")
        
        test_data = [
            "simple text",
            "text with special chars: !@#$%^&*()",
            "unicode text: 你好世界 🌍",
            "long text: " + "a" * 10000,
            '{"json": "data", "nested": {"key": "value"}}'
        ]
        
        for data in test_data:
            encrypted = auth_helper._encrypt_data(data)
            decrypted = auth_helper._decrypt_data(encrypted)
            assert decrypted == data
