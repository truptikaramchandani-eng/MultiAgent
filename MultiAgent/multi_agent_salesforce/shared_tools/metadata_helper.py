from __future__ import annotations


def summarize_metadata(metadata: dict) -> dict:
    objects = metadata.get("objects", [])
    fields = metadata.get("fields", {})
    relationships = metadata.get("relationships", [])
    return {
        "object_count": len(objects),
        "objects": objects,
        "fields_per_object": {obj: len(fields.get(obj, [])) for obj in objects[:5]},
        "relationship_count": len(relationships),
        "sample_relationships": relationships[:8],
    }


def compact_metadata_for_llm(metadata: dict, max_objects: int = 30, max_fields: int = 15) -> dict:
    objects = metadata.get("objects", [])[:max_objects]
    fields = metadata.get("fields", {})
    compact_fields = {obj: fields.get(obj, [])[:max_fields] for obj in objects}
    relationships = metadata.get("relationships", [])[:25]
    return {"objects": objects, "fields": compact_fields, "relationships": relationships}
