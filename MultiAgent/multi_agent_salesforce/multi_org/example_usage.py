"""
Example usage of the credential encryption module.

This script demonstrates how to:
1. Store encrypted credentials for multiple Salesforce orgs
2. Retrieve and decrypt credentials
3. Validate credentials before storage
4. Sanitize sensitive data for logging
5. Create safe error messages
"""

from auth_helper import (
    AuthHelper,
    validate_credentials,
    sanitize_for_logging,
    create_safe_error_message,
    CredentialValidationError,
    CredentialEncryptionError
)


def example_basic_usage():
    """Basic example: Store and retrieve credentials."""
    print("=== Basic Usage Example ===\n")
    
    # Initialize AuthHelper
    # In production, set SALESFORCE_MASTER_KEY environment variable
    auth_helper = AuthHelper()
    
    # Store credentials for an org
    org_id = "production_org"
    username = "admin@company.com"
    password = "SecurePassword123!"
    security_token = "ABC123XYZ789TOKEN"
    
    print(f"Storing credentials for org: {org_id}")
    auth_helper.encrypt_credentials(org_id, username, password, security_token)
    print("✓ Credentials encrypted and stored\n")
    
    # Retrieve credentials
    print(f"Retrieving credentials for org: {org_id}")
    credentials = auth_helper.decrypt_credentials(org_id)
    print(f"✓ Username: {credentials['username']}")
    print(f"✓ Password: {'*' * len(credentials['password'])}")
    print(f"✓ Token: {'*' * len(credentials['security_token'])}\n")


def example_multiple_orgs():
    """Example: Managing multiple Salesforce organizations."""
    print("=== Multiple Orgs Example ===\n")
    
    auth_helper = AuthHelper()
    
    # Store credentials for multiple orgs
    orgs = [
        ("prod_org", "admin@prod.com", "ProdPass123!", "PROD_TOKEN"),
        ("sandbox_org", "admin@sandbox.com", "SandboxPass123!", "SANDBOX_TOKEN"),
        ("dev_org", "admin@dev.com", "DevPass123!", "DEV_TOKEN"),
    ]
    
    for org_id, username, password, token in orgs:
        auth_helper.encrypt_credentials(org_id, username, password, token)
        print(f"✓ Stored credentials for: {org_id}")
    
    # List all stored orgs
    print(f"\nStored organizations: {auth_helper.list_stored_orgs()}\n")
    
    # Retrieve specific org credentials
    prod_creds = auth_helper.decrypt_credentials("prod_org")
    print(f"Production org username: {prod_creds['username']}\n")


def example_credential_validation():
    """Example: Validating credentials before storage."""
    print("=== Credential Validation Example ===\n")
    
    # Valid credentials
    try:
        validate_credentials(
            "user@example.com",
            "ValidPassword123",
            "VALID_TOKEN"
        )
        print("✓ Valid credentials passed validation\n")
    except CredentialValidationError as e:
        print(f"✗ Validation failed: {e}\n")
    
    # Invalid credentials
    invalid_examples = [
        ("invalid_email", "password123", "token", "Invalid email format"),
        ("user@example.com", "short", "token", "Password too short"),
        ("user@example.com", "password123", "", "Missing security token"),
    ]
    
    for username, password, token, description in invalid_examples:
        try:
            validate_credentials(username, password, token)
            print(f"✗ {description}: Should have failed but didn't\n")
        except CredentialValidationError as e:
            print(f"✓ {description}: Correctly rejected\n")


def example_logging_sanitization():
    """Example: Sanitizing sensitive data for logging."""
    print("=== Logging Sanitization Example ===\n")
    
    # Simulate connection data with credentials
    connection_data = {
        "org_id": "prod_org",
        "username": "admin@company.com",
        "password": "SuperSecretPassword123!",
        "security_token": "ABC123XYZ789TOKEN",
        "instance_url": "https://company.my.salesforce.com",
        "api_version": "v58.0"
    }
    
    print("Original data (NEVER log this):")
    print(connection_data)
    print()
    
    # Sanitize for logging
    safe_data = sanitize_for_logging(connection_data)
    print("Sanitized data (safe to log):")
    print(safe_data)
    print()


def example_safe_error_messages():
    """Example: Creating safe error messages without exposing credentials."""
    print("=== Safe Error Messages Example ===\n")
    
    # Simulate various error scenarios
    error_scenarios = [
        (Exception("Authentication failed: invalid password"), "auth_error_org"),
        (Exception("Network connection timeout"), "network_error_org"),
        (Exception("Connection timeout after 30 seconds"), "timeout_org"),
        (Exception("Access denied: insufficient permissions"), "permission_org"),
        (Exception("Unknown error occurred"), "generic_error_org"),
    ]
    
    for error, org_id in error_scenarios:
        safe_message = create_safe_error_message(error, org_id)
        print(f"Original error: {error}")
        print(f"Safe message: {safe_message}")
        print()


def example_complete_workflow():
    """Example: Complete workflow with error handling."""
    print("=== Complete Workflow Example ===\n")
    
    auth_helper = AuthHelper()
    org_id = "workflow_org"
    
    try:
        # Step 1: Validate credentials
        username = "admin@workflow.com"
        password = "WorkflowPass123!"
        token = "WORKFLOW_TOKEN"
        
        print("Step 1: Validating credentials...")
        validate_credentials(username, password, token)
        print("✓ Credentials validated\n")
        
        # Step 2: Encrypt and store
        print("Step 2: Encrypting and storing credentials...")
        auth_helper.encrypt_credentials(org_id, username, password, token)
        print("✓ Credentials stored securely\n")
        
        # Step 3: Retrieve for use (simulated)
        print("Step 3: Retrieving credentials for connection...")
        credentials = auth_helper.decrypt_credentials(org_id)
        
        # Sanitize for logging
        safe_log = sanitize_for_logging({
            "org_id": org_id,
            "username": credentials["username"],
            "password": credentials["password"],
            "token": credentials["security_token"]
        })
        print(f"✓ Retrieved credentials (sanitized): {safe_log}\n")
        
        # Step 4: Simulate connection (would use actual Salesforce API)
        print("Step 4: Connecting to Salesforce...")
        print("✓ Connection successful (simulated)\n")
        
        # Step 5: Cleanup
        print("Step 5: Cleaning up...")
        auth_helper.delete_credentials(org_id)
        print("✓ Credentials deleted\n")
        
    except CredentialValidationError as e:
        print(f"✗ Validation error: {e}")
    except CredentialEncryptionError as e:
        safe_message = create_safe_error_message(e, org_id)
        print(f"✗ Encryption error: {safe_message}")
    except Exception as e:
        safe_message = create_safe_error_message(e, org_id)
        print(f"✗ Unexpected error: {safe_message}")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("Credential Encryption Module - Usage Examples")
    print("="*60 + "\n")
    
    example_basic_usage()
    print("\n" + "-"*60 + "\n")
    
    example_multiple_orgs()
    print("\n" + "-"*60 + "\n")
    
    example_credential_validation()
    print("\n" + "-"*60 + "\n")
    
    example_logging_sanitization()
    print("\n" + "-"*60 + "\n")
    
    example_safe_error_messages()
    print("\n" + "-"*60 + "\n")
    
    example_complete_workflow()
    
    print("="*60)
    print("All examples completed!")
    print("="*60)
