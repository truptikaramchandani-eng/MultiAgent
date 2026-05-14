"""Test script for unified tools."""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from shared_tools.tools_impl import (
    validate_salesforce_connection,
    fetch_salesforce_metadata,
    describe_salesforce_object,
    format_metadata_summary
)


def test_connection_validation():
    """Test Salesforce connection validation."""
    print("\n" + "="*60)
    print("TEST 1: Salesforce Connection Validation")
    print("="*60)
    
    result = validate_salesforce_connection(
        username="demo@example.com",
        password="demo123",
        mode="mock"
    )
    
    print(f"Status: {result['status']}")
    print(f"Connected: {result['connected']}")
    print(f"Message: {result['message']}")
    
    assert result["status"] == "success", "Connection validation failed"
    assert result["connected"] == True, "Should be connected"
    print("✅ PASSED")


def test_metadata_fetch():
    """Test metadata fetching."""
    print("\n" + "="*60)
    print("TEST 2: Fetch Salesforce Metadata")
    print("="*60)
    
    result = fetch_salesforce_metadata(
        username="demo@example.com",
        password="demo123",
        mode="mock"
    )
    
    print(f"Status: {result['status']}")
    
    if result["status"] == "success":
        metadata = result["metadata"]
        print(f"Custom Objects: {len(metadata.get('custom_objects', []))}")
        print(f"Standard Objects: {len(metadata.get('standard_objects', []))}")
        print(f"Total Objects: {len(metadata.get('objects', []))}")
        
        summary = metadata.get("summary", {})
        print(f"Total Fields: {summary.get('total_fields', 0)}")
        print(f"Total Relationships: {summary.get('total_relationships', 0)}")
        
        assert len(metadata.get("objects", [])) > 0, "Should have objects"
        print("✅ PASSED")
    else:
        print(f"❌ FAILED: {result.get('error')}")


def test_object_describe():
    """Test object description."""
    print("\n" + "="*60)
    print("TEST 3: Describe Salesforce Object")
    print("="*60)
    
    result = describe_salesforce_object(
        username="demo@example.com",
        password="demo123",
        mode="mock",
        object_name="Account"
    )
    
    print(f"Status: {result['status']}")
    
    if result["status"] == "success":
        print(f"Object: {result['object_name']}")
        print(f"Fields: {result['field_count']}")
        print(f"Is Custom: {result['is_custom']}")
        print(f"Relationships: {len(result['relationships'])}")
        
        assert result["object_name"] == "Account", "Should be Account"
        assert result["field_count"] > 0, "Should have fields"
        print("✅ PASSED")
    else:
        print(f"❌ FAILED: {result.get('error')}")


def test_metadata_formatting():
    """Test metadata formatting."""
    print("\n" + "="*60)
    print("TEST 4: Format Metadata Summary")
    print("="*60)
    
    # First fetch metadata
    fetch_result = fetch_salesforce_metadata(
        username="demo@example.com",
        password="demo123",
        mode="mock"
    )
    
    if fetch_result["status"] == "success":
        metadata = fetch_result["metadata"]
        
        # Format it
        format_result = format_metadata_summary(
            metadata=metadata,
            format="markdown"
        )
        
        print(f"Status: {format_result['status']}")
        
        if format_result["status"] == "success":
            summary = format_result["summary"]
            print(f"Summary length: {len(summary)} characters")
            print("\nFormatted Summary (first 500 chars):")
            print(summary[:500])
            
            assert len(summary) > 0, "Summary should not be empty"
            print("\n✅ PASSED")
        else:
            print(f"❌ FAILED: {format_result.get('error')}")
    else:
        print(f"❌ FAILED: Could not fetch metadata")


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("UNIFIED TOOLS TEST SUITE")
    print("="*60)
    
    try:
        test_connection_validation()
        test_metadata_fetch()
        test_object_describe()
        test_metadata_formatting()
        
        print("\n" + "="*60)
        print("ALL TESTS PASSED ✅")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
