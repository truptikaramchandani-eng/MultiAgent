from __future__ import annotations
import logging
from typing import Any

# Ensure logger is defined at the module level
logger = logging.getLogger(__name__)

try:
    from simple_salesforce import Salesforce
except Exception:  # pragma: no cover - optional until live mode is used
    Salesforce = None

STANDARD_OBJECTS = ["Account", "Contact", "Opportunity", "Case", "Lead"]
MAX_FIELDS_PER_OBJECT = 12


MOCK_METADATA = {
    "objects": STANDARD_OBJECTS,
    "fields": {
        "Account": [
            {"name": "Name", "type": "string", "nillable": False},
            {"name": "Industry", "type": "picklist", "nillable": True},
            {"name": "Type", "type": "picklist", "nillable": True},
            {"name": "OwnerId", "type": "reference", "nillable": False},
        ],
        "Contact": [
            {"name": "FirstName", "type": "string", "nillable": True},
            {"name": "LastName", "type": "string", "nillable": False},
            {"name": "Email", "type": "email", "nillable": True},
            {"name": "AccountId", "type": "reference", "nillable": True},
        ],
        "Opportunity": [
            {"name": "Name", "type": "string", "nillable": False},
            {"name": "StageName", "type": "picklist", "nillable": False},
            {"name": "Amount", "type": "currency", "nillable": True},
            {"name": "CloseDate", "type": "date", "nillable": False},
            {"name": "AccountId", "type": "reference", "nillable": True},
        ],
        "Case": [
            {"name": "Subject", "type": "string", "nillable": False},
            {"name": "Status", "type": "picklist", "nillable": False},
            {"name": "Origin", "type": "picklist", "nillable": True},
            {"name": "AccountId", "type": "reference", "nillable": True},
            {"name": "ContactId", "type": "reference", "nillable": True},
        ],
        "Lead": [
            {"name": "FirstName", "type": "string", "nillable": True},
            {"name": "LastName", "type": "string", "nillable": False},
            {"name": "Company", "type": "string", "nillable": False},
            {"name": "Status", "type": "picklist", "nillable": False},
        ],
    },
    "relationships": [
        "Account -> Contact (AccountId)",
        "Account -> Opportunity (AccountId)",
        "Account -> Case (AccountId)",
        "Contact -> Case (ContactId)",
    ],
}


def authenticate(
    username: str,
    password: str,
    security_token: str | None = None,
    mode: str = "mock",
    org_type: str = "production",
) -> tuple[bool, str]:
    """Authenticate with Salesforce.
    
    Args:
        username: Salesforce username (must be valid email format)
        password: Salesforce password (minimum 8 characters)
        security_token: Security token (required for live mode)
        mode: Connection mode ("mock" or "live")
        org_type: Org type ("production" or "sandbox")
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    import re
    
    # Validate username format (must be valid email)
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    if not username or not re.match(email_pattern, username):
        return False, "Invalid username format. Must be a valid email address (e.g., user@example.com)"
    
    # Validate password (minimum 8 characters)
    if not password or len(password) < 8:
        return False, "Invalid password. Must be at least 8 characters long"
    
    if mode == "mock":
        # Mock mode: validate format but don't connect to real Salesforce
        return True, f"Mock mode: Credentials format validated (simulating {org_type} org)"
    
    # Live mode: requires security token and actual Salesforce authentication
    if not security_token:
        return False, "Security token is required for live mode"
    
    # Attempt real Salesforce connection
    if Salesforce is None:
        return False, "simple-salesforce library not installed. Run: pip install simple-salesforce"
    
    try:
        # Determine domain based on org type
        domain = "test" if org_type == "sandbox" else None
        
        # Attempt connection
        sf = Salesforce(
            username=username,
            password=password,
            security_token=security_token,
            domain=domain
        )
        return True, "Successfully authenticated with Salesforce"
            
    except Exception as e:
        error_msg = str(e)
        return False, f"Authentication failed: {error_msg}"
        if "INVALID_LOGIN" in error_msg:
            return False, "Invalid username, password, or security token"
        elif "SSL" in error_msg or "certificate" in error_msg.lower():
            return False, "SSL certificate error. Check your network connection"
        elif "timeout" in error_msg.lower():
            return False, "Connection timeout. Check your network connection"
        else:
            return False, f"Authentication failed: {error_msg}"


def _build_compact_metadata_from_describe(describes: dict[str, Any]) -> dict:
    fields: dict[str, list[dict[str, Any]]] = {}
    relationships: list[str] = []
    objects: list[str] = []

    for object_name in STANDARD_OBJECTS:
        describe = describes.get(object_name)
        if not describe:
            continue
        objects.append(object_name)
        compact_fields: list[dict[str, Any]] = []
        for field in describe.get("fields", []):
            compact_fields.append(
                {
                    "name": field.get("name"),
                    "type": field.get("type"),
                    "nillable": bool(field.get("nillable", True)),
                }
            )
            if field.get("type") == "reference":
                targets = field.get("referenceTo") or []
                for target in targets[:1]:
                    relationships.append(f"{object_name} -> {target} ({field.get('name')})")
            if len(compact_fields) >= MAX_FIELDS_PER_OBJECT:
                break
        fields[object_name] = compact_fields

    relationships = list(dict.fromkeys(relationships))[:25]
    return {"objects": objects, "fields": fields, "relationships": relationships}


def _build_compact_metadata_from_all_objects(
    describes: dict[str, Any],
    custom_objects: list[str],
    standard_objects: list[str]
) -> dict:
    """Build compact metadata from all objects including custom ones."""
    fields: dict[str, list[dict[str, Any]]] = {}
    relationships: list[str] = []
    all_objects: list[str] = []

    # Process all described objects
    for object_name, describe in describes.items():
        if not describe:
            continue
        
        all_objects.append(object_name)
        compact_fields: list[dict[str, Any]] = []
        
        for field in describe.get("fields", []):
            compact_fields.append(
                {
                    "name": field.get("name"),
                    "type": field.get("type"),
                    "nillable": bool(field.get("nillable", True)),
                }
            )
            if field.get("type") == "reference":
                targets = field.get("referenceTo") or []
                for target in targets[:1]:
                    relationships.append(f"{object_name} -> {target} ({field.get('name')})")
            if len(compact_fields) >= MAX_FIELDS_PER_OBJECT:
                break
        
        fields[object_name] = compact_fields

    relationships = list(dict.fromkeys(relationships))[:50]  # Increased limit for custom objects
    
    return {
        "objects": all_objects,
        "fields": fields,
        "relationships": relationships,
        "custom_objects": [obj for obj in all_objects if obj.endswith("__c")],
        "standard_objects": [obj for obj in all_objects if not obj.endswith("__c")]
    }


def fetch_metadata(
    username: str,
    password: str,
    security_token: str | None = None,
    mode: str = "mock",
    org_type: str = "production",
) -> dict:
    success, message = authenticate(username, password, security_token=security_token, mode=mode, org_type=org_type)
    if not success:
        raise ValueError(f"Salesforce authentication failed: {message}")
    
    if mode == "mock":
        return MOCK_METADATA

    if Salesforce is None:
        raise ValueError("simple-salesforce is not installed. Install dependencies to use live mode.")

    # Determine domain based on org type
    domain = "test" if org_type == "sandbox" else None
    
    sf = Salesforce(username=username, password=password, security_token=security_token, domain=domain)
    
    # Get ALL objects (standard + custom)
    try:
        # Get global describe to list all objects
        global_describe = sf.describe()
        all_sobjects = global_describe.get("sobjects", [])
        
        # Filter to get object names
        object_names = [obj["name"] for obj in all_sobjects if obj.get("name")]
        
        # Separate custom and standard objects
        custom_objects = [name for name in object_names if name.endswith("__c")]
        standard_objects = [name for name in object_names if not name.endswith("__c")]
        
        # Describe objects (limit to avoid timeout)
        describes: dict[str, Any] = {}
        
        # Always include standard objects
        for object_name in STANDARD_OBJECTS:
            try:
                describes[object_name] = getattr(sf, object_name).describe()
            except Exception:
                continue
        
        # Include custom objects (limit to 50 to avoid timeout)
        for object_name in custom_objects[:50]:
            try:
                describes[object_name] = sf.__getattr__(object_name).describe()
            except Exception:
                continue
        
        if not describes:
            raise ValueError("Unable to retrieve metadata for objects from Salesforce.")
        
        # Build metadata
        metadata = _build_compact_metadata_from_all_objects(describes, custom_objects, standard_objects)
        return metadata
        
    except Exception as e:
        raise ValueError(f"Failed to fetch Salesforce metadata: {str(e)}")
