"""
Credential encryption and validation module for Multi-Org Salesforce connections.

This module provides AES-256 encryption/decryption for Salesforce credentials
and validation to prevent logging passwords/tokens in plain text.

**Validates: Requirements 23.1, 23.2, 1.6**
"""

import os
import json
import base64
from pathlib import Path
from typing import Dict, Optional
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes


class CredentialEncryptionError(Exception):
    """Raised when credential encryption/decryption fails."""
    pass


class CredentialValidationError(Exception):
    """Raised when credential validation fails."""
    pass


class AuthHelper:
    """
    Handles secure credential storage and retrieval using AES-256 encryption.
    
    **Validates: Requirements 23.1, 23.2**
    """
    
    def __init__(self, credentials_file: Optional[Path] = None, master_key: Optional[str] = None):
        """
        Initialize AuthHelper with credentials file path and master key.
        
        Args:
            credentials_file: Path to encrypted credentials file. 
                            Defaults to multi_org/credentials.enc
            master_key: Master encryption key. If not provided, uses environment 
                       variable SALESFORCE_MASTER_KEY or generates a new key.
        """
        if credentials_file is None:
            self.credentials_file = Path(__file__).parent / "credentials.enc"
        else:
            self.credentials_file = Path(credentials_file)
        
        # Get or generate master key
        if master_key is None:
            master_key = os.environ.get("SALESFORCE_MASTER_KEY")
            
            if master_key is None:
                # Check for persisted key file
                key_file = self.credentials_file.parent / ".master_key"
                if key_file.exists():
                    with open(key_file, 'r') as f:
                        master_key = f.read().strip()
                else:
                    # Generate a new key
                    master_key = base64.urlsafe_b64encode(os.urandom(32)).decode('utf-8')
                    # Save it for next time
                    with open(key_file, 'w') as f:
                        f.write(master_key)
                    print(f"INFO: Generated and persisted new master key to {key_file}")
        
        self.master_key = master_key
        self._encryption_key = self._derive_key(master_key)
    
    def _derive_key(self, master_key: str, salt: Optional[bytes] = None) -> bytes:
        """
        Derive a 256-bit encryption key from master key using PBKDF2.
        
        Args:
            master_key: Master password/key
            salt: Salt for key derivation. If None, uses fixed salt.
        
        Returns:
            32-byte encryption key
        """
        if salt is None:
            # Use fixed salt for deterministic key derivation
            # In production, consider storing salt with encrypted data
            salt = b'salesforce_multi_org_salt_v1'
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,  # 256 bits
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        return kdf.derive(master_key.encode('utf-8'))
    
    def encrypt_credentials(self, org_id: str, username: str, password: str, 
                          security_token: str) -> None:
        """
        Encrypt and store Salesforce credentials for an organization.
        
        **Validates: Requirement 23.1** - Encrypt credentials at rest using AES-256
        
        Args:
            org_id: Unique identifier for the Salesforce organization
            username: Salesforce username
            password: Salesforce password
            security_token: Salesforce security token
        
        Raises:
            CredentialEncryptionError: If encryption fails
        """
        try:
            # Load existing credentials
            all_credentials = self._load_encrypted_file()
            
            # Prepare credential data
            credential_data = {
                "username": username,
                "password": password,
                "security_token": security_token
            }
            
            # Encrypt the credential data
            encrypted_data = self._encrypt_data(json.dumps(credential_data))
            
            # Store encrypted credentials
            all_credentials[org_id] = encrypted_data
            
            # Save to file
            self._save_encrypted_file(all_credentials)
            
        except Exception as e:
            raise CredentialEncryptionError(
                f"Failed to encrypt credentials for org {org_id}: {str(e)}"
            )
    
    def decrypt_credentials(self, org_id: str) -> Dict[str, str]:
        """
        Decrypt and retrieve Salesforce credentials for an organization.
        
        **Validates: Requirement 23.1** - Decrypt credentials from encrypted storage
        
        Args:
            org_id: Unique identifier for the Salesforce organization
        
        Returns:
            Dictionary with keys: username, password, security_token
        
        Raises:
            CredentialEncryptionError: If decryption fails or org not found
        """
        try:
            # Load encrypted credentials
            all_credentials = self._load_encrypted_file()
            
            if org_id not in all_credentials:
                raise CredentialEncryptionError(
                    f"No credentials found for org {org_id}"
                )
            
            # Decrypt the credential data
            encrypted_data = all_credentials[org_id]
            decrypted_json = self._decrypt_data(encrypted_data)
            
            return json.loads(decrypted_json)
            
        except json.JSONDecodeError as e:
            raise CredentialEncryptionError(
                f"Failed to parse decrypted credentials for org {org_id}: {str(e)}"
            )
        except Exception as e:
            raise CredentialEncryptionError(
                f"Failed to decrypt credentials for org {org_id}: {str(e)}"
            )
    
    def delete_credentials(self, org_id: str) -> bool:
        """
        Delete stored credentials for an organization.
        
        Args:
            org_id: Unique identifier for the Salesforce organization
        
        Returns:
            True if credentials were deleted, False if org not found
        """
        try:
            all_credentials = self._load_encrypted_file()
            
            if org_id in all_credentials:
                del all_credentials[org_id]
                self._save_encrypted_file(all_credentials)
                return True
            
            return False
            
        except Exception as e:
            raise CredentialEncryptionError(
                f"Failed to delete credentials for org {org_id}: {str(e)}"
            )
    
    def list_stored_orgs(self) -> list[str]:
        """
        List all organization IDs with stored credentials.
        
        Returns:
            List of org IDs
        """
        try:
            all_credentials = self._load_encrypted_file()
            return list(all_credentials.keys())
        except Exception:
            return []
    
    def _encrypt_data(self, plaintext: str) -> str:
        """
        Encrypt plaintext using AES-256-CBC.
        
        Args:
            plaintext: Data to encrypt
        
        Returns:
            Base64-encoded encrypted data with IV prepended
        """
        # Generate random IV (Initialization Vector)
        iv = os.urandom(16)
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(self._encryption_key),
            modes.CBC(iv),
            backend=default_backend()
        )
        encryptor = cipher.encryptor()
        
        # Pad plaintext to block size (128 bits = 16 bytes)
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(plaintext.encode('utf-8')) + padder.finalize()
        
        # Encrypt
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        # Prepend IV to ciphertext and encode as base64
        encrypted_data = iv + ciphertext
        return base64.b64encode(encrypted_data).decode('utf-8')
    
    def _decrypt_data(self, encrypted_data: str) -> str:
        """
        Decrypt data encrypted with AES-256-CBC.
        
        Args:
            encrypted_data: Base64-encoded encrypted data with IV prepended
        
        Returns:
            Decrypted plaintext
        """
        # Decode from base64
        encrypted_bytes = base64.b64decode(encrypted_data.encode('utf-8'))
        
        # Extract IV (first 16 bytes)
        iv = encrypted_bytes[:16]
        ciphertext = encrypted_bytes[16:]
        
        # Create cipher
        cipher = Cipher(
            algorithms.AES(self._encryption_key),
            modes.CBC(iv),
            backend=default_backend()
        )
        decryptor = cipher.decryptor()
        
        # Decrypt
        padded_plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Unpad
        unpadder = padding.PKCS7(128).unpadder()
        plaintext = unpadder.update(padded_plaintext) + unpadder.finalize()
        
        return plaintext.decode('utf-8')
    
    def _load_encrypted_file(self) -> Dict[str, str]:
        """
        Load encrypted credentials from file.
        
        Returns:
            Dictionary mapping org_id to encrypted credential data
        """
        if not self.credentials_file.exists():
            return {}
        
        try:
            with open(self.credentials_file, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            # File is corrupted, return empty dict
            return {}
    
    def _save_encrypted_file(self, credentials: Dict[str, str]) -> None:
        """
        Save encrypted credentials to file atomically.
        
        Args:
            credentials: Dictionary mapping org_id to encrypted credential data
        """
        # Ensure directory exists
        self.credentials_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Write to temporary file first (atomic write)
        temp_file = self.credentials_file.with_suffix('.tmp')
        with open(temp_file, 'w') as f:
            json.dump(credentials, f, indent=2)
        
        # Rename to actual file (atomic on POSIX systems)
        temp_file.replace(self.credentials_file)


def sanitize_for_logging(data: Dict[str, any], sensitive_keys: Optional[list[str]] = None) -> Dict[str, any]:
    """
    Sanitize sensitive data for logging by masking passwords and tokens.
    
    **Validates: Requirement 23.2** - Do not log passwords or security tokens in plain text
    **Validates: Requirement 1.6** - Return descriptive errors without exposing credentials
    
    Args:
        data: Dictionary containing potentially sensitive data
        sensitive_keys: List of keys to mask. Defaults to common credential keys.
    
    Returns:
        Dictionary with sensitive values masked
    
    Example:
        >>> sanitize_for_logging({"username": "user@example.com", "password": "secret123"})
        {"username": "user@example.com", "password": "***REDACTED***"}
    """
    if sensitive_keys is None:
        sensitive_keys = [
            'password', 'security_token', 'token', 'secret', 'api_key',
            'access_token', 'refresh_token', 'client_secret', 'private_key'
        ]
    
    sanitized = {}
    for key, value in data.items():
        # Check if key contains sensitive information
        is_sensitive = any(sensitive_key in key.lower() for sensitive_key in sensitive_keys)
        
        if is_sensitive:
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            # Recursively sanitize nested dictionaries
            sanitized[key] = sanitize_for_logging(value, sensitive_keys)
        elif isinstance(value, list):
            # Sanitize lists of dictionaries
            sanitized[key] = [
                sanitize_for_logging(item, sensitive_keys) if isinstance(item, dict) else item
                for item in value
            ]
        else:
            sanitized[key] = value
    
    return sanitized


def validate_credentials(username: str, password: str, security_token: str) -> None:
    """
    Validate credential format before storage or use.
    
    **Validates: Requirement 23.2** - Prevent logging invalid credentials
    
    Args:
        username: Salesforce username (email format)
        password: Salesforce password
        security_token: Salesforce security token
    
    Raises:
        CredentialValidationError: If credentials are invalid
    """
    errors = []
    
    # Validate username (should be email format)
    if not username or '@' not in username:
        errors.append("Username must be a valid email address")
    
    # Validate password (non-empty)
    if not password or len(password) < 8:
        errors.append("Password must be at least 8 characters")
    
    # Validate security token (non-empty)
    if not security_token:
        errors.append("Security token is required")
    
    if errors:
        raise CredentialValidationError(
            f"Credential validation failed: {'; '.join(errors)}"
        )


def create_safe_error_message(error: Exception, org_id: str) -> str:
    """
    Create a user-friendly error message without exposing credentials.
    
    **Validates: Requirement 1.6** - Return descriptive error without exposing credentials
    
    Args:
        error: The original exception
        org_id: Organization identifier
    
    Returns:
        Safe error message for user display
    """
    error_str = str(error).lower()
    
    # Map common error patterns to user-friendly messages
    # Check timeout first before network/connection to avoid false matches
    if 'timeout' in error_str:
        return f"Connection timeout for org '{org_id}'. Please try again."
    elif 'authentication' in error_str or 'login' in error_str:
        return f"Authentication failed for org '{org_id}'. Please verify your credentials."
    elif 'network' in error_str or 'connection' in error_str:
        return f"Network error connecting to org '{org_id}'. Please check your connection."
    elif 'permission' in error_str or 'access' in error_str:
        return f"Access denied for org '{org_id}'. Please verify your permissions."
    else:
        return f"Failed to connect to org '{org_id}'. Please check your configuration."
