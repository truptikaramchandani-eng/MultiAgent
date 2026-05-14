"""Quick test for invalid username."""

from shared_tools.tools_impl import validate_salesforce_connection

print("Testing with invalid username 'invalid'...")
result = validate_salesforce_connection(
    username='invalid',
    password='password123',
    mode='mock'
)

print(f"Status: {result['status']}")
print(f"Connected: {result['connected']}")
print(f"Message: {result['message']}")
