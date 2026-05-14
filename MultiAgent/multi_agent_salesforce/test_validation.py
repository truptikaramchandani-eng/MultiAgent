"""Test script to verify credential validation."""

from shared_tools.tools_impl import validate_salesforce_connection

print("=" * 60)
print("TESTING CREDENTIAL VALIDATION")
print("=" * 60)

# Test 1: Invalid email format
print("\n1. Testing invalid email format...")
result = validate_salesforce_connection(
    username="notanemail",
    password="password123",
    mode="mock"
)
print(f"   Status: {result['status']}")
print(f"   Message: {result['message']}")
assert result['status'] == 'error', "Should fail with invalid email"
print("   ✅ PASSED")

# Test 2: Short password
print("\n2. Testing short password...")
result = validate_salesforce_connection(
    username="user@example.com",
    password="short",
    mode="mock"
)
print(f"   Status: {result['status']}")
print(f"   Message: {result['message']}")
assert result['status'] == 'error', "Should fail with short password"
print("   ✅ PASSED")

# Test 3: Valid credentials in mock mode
print("\n3. Testing valid credentials (mock mode)...")
result = validate_salesforce_connection(
    username="demo@example.com",
    password="password123",
    mode="mock"
)
print(f"   Status: {result['status']}")
print(f"   Message: {result['message']}")
assert result['status'] == 'success', "Should succeed with valid format"
assert 'Mock mode' in result['message'], "Should indicate mock mode"
print("   ✅ PASSED")

# Test 4: Valid credentials in live mode (no security token)
print("\n4. Testing live mode without security token...")
result = validate_salesforce_connection(
    username="demo@example.com",
    password="password123",
    mode="live"
)
print(f"   Status: {result['status']}")
print(f"   Message: {result['message']}")
assert result['status'] == 'error', "Should fail without security token in live mode"
print("   ✅ PASSED")

# Test 5: Valid credentials in live mode (with security token)
print("\n5. Testing live mode with security token...")
result = validate_salesforce_connection(
    username="demo@example.com",
    password="password123",
    security_token="abc123xyz",
    mode="live"
)
print(f"   Status: {result['status']}")
print(f"   Message: {result['message']}")
assert result['status'] == 'success', "Should succeed with all required fields"
assert 'Live mode' in result['message'], "Should indicate live mode"
print("   ✅ PASSED")

print("\n" + "=" * 60)
print("ALL TESTS PASSED! ✅")
print("=" * 60)
