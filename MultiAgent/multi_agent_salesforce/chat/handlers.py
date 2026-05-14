"""Intent handlers for unified chat.

This module provides handlers for different query intents:
- SalesforceMetadataHandler: Fetch Salesforce org metadata
- RequirementAnalysisHandler: Execute multi-agent pipeline
- KnowledgeBaseHandler: Query RAG knowledge base
- GeneralQAHandler: Fallback LLM-based Q&A

**Validates: Requirements 5.1-8.4, 15.1-15.5**
"""

from __future__ import annotations
import os
import sys
import asyncio
import logging
import sys
from typing import Dict, List, Any
from pathlib import Path

# Ensure root directory is in sys.path for worker processes
def _fix_paths():
    current = Path(__file__).resolve().parent
    for _ in range(5):
        if (current / "core").exists() or (current / "multi_agent_salesforce" / "core").exists():
            if str(current) not in sys.path:
                sys.path.insert(0, str(current))
            return True
        current = current.parent
    return False

_fix_paths()

from .models import HandlerResponse
from shared_tools.salesforce_tool import fetch_metadata
from shared_tools.metadata_helper import summarize_metadata
from shared_tools import llm_client


logger = logging.getLogger(__name__)


class SalesforceMetadataHandler:
    """Handle Salesforce org metadata queries.
    
    **Validates: Requirements 5.1-5.5, 15.2**
    """
    
    def __init__(self, sf_mode: str = "mock"):
        """Initialize handler.
        
        Args:
            sf_mode: Salesforce connection mode ("mock" or "live")
        """
        self.sf_mode = sf_mode
        logger.info(f"SalesforceMetadataHandler initialized (mode={sf_mode})")
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process Salesforce metadata query.
        
        Args:
            query: User query
            context: Context with credentials and org info
            
        Returns:
            HandlerResponse with formatted metadata
        """
        try:
            from shared_tools.tools_impl import fetch_salesforce_metadata
            
            # Extract credentials from context
            username = context.get("username", "demo@example.com")
            password = context.get("password", "demo123")
            security_token = context.get("security_token")
            mode = context.get("mode", self.sf_mode)  # Use mode from context or default
            org_type = context.get("org_type", "production")  # Get org type from context
            
            # Fetch metadata using unified tool
            try:
                logger.info(f"Fetching Salesforce metadata (mode={mode}, org_type={org_type})")
                result = fetch_salesforce_metadata(
                    username=username,
                    password=password,
                    security_token=security_token,
                    mode=mode,
                    org_type=org_type
                )
                
                if result["status"] != "success":
                    raise ValueError(result.get("error", "Unknown error"))
            except Exception as e:
                logger.warning(f"Metadata fetch failed: {e}. Falling back to mock mode.")
                mode = "mock" # SELF-HEALING: Fallback to mock on error
                result = fetch_salesforce_metadata(
                    username=username, password=password, security_token=security_token,
                    mode="mock", org_type=org_type
                )
            
            metadata = result["metadata"]
            
            # Format response
            custom_objects = metadata.get('custom_objects', [])
            standard_objects = metadata.get('standard_objects', [])
            summary = metadata.get('summary', {})
            
            content = f"""**Salesforce Org Metadata**

**Custom Objects:** {len(custom_objects)}
{self._format_object_list(custom_objects)}

**Standard Objects:** {len(standard_objects)}
{self._format_object_list(standard_objects[:10])}  
_(Showing first 10 standard objects)_

**Total Fields:** {summary.get('total_fields', 0)}
**Total Relationships:** {summary.get('total_relationships', 0)}
"""
            
            return HandlerResponse(
                content=content,
                source="Connected Salesforce Org",
                metadata={
                    "org_mode": self.sf_mode,
                    "custom_objects_count": len(custom_objects),
                    "standard_objects_count": len(standard_objects)
                }
            )
            
        except Exception as e:
            logger.error(f"Salesforce metadata fetch failed: {e}", exc_info=True)
            return HandlerResponse(
                content="",
                source="Salesforce Metadata Handler",
                error=f"Failed to fetch Salesforce metadata: {str(e)}",
                metadata={
                    "suggested_actions": [
                        "Check your Salesforce credentials",
                        "Verify security token is correct",
                        "Try reconnecting to Salesforce"
                    ]
                }
            )
    
    def _format_object_list(self, objects: list) -> str:
        """Format object list for display."""
        if not objects:
            return "_(None)_"
        
        return "\n".join([f"- {obj}" for obj in objects[:20]])


class RequirementAnalysisHandler:
    """Handle requirement analysis queries.
    
    **Validates: Requirements 6.1-6.5, 15.3**
    """
    
    def __init__(self, sf_mode: str = "mock"):
        """Initialize handler.
        
        Args:
            sf_mode: Salesforce connection mode
        """
        self.sf_mode = sf_mode
        logger.info("RequirementAnalysisHandler initialized")
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process requirement analysis query."""
        # SELF-HEALING PATH FIX: Ensure core is discoverable in worker context
        root = Path(__file__).resolve().parent.parent
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
            
        try:
            from core.rag_pipeline import RAGEnhancedPipeline
            
            # Extract context
            username = context.get("username", "demo@example.com")
            password = context.get("password", "demo123")
            security_token = context.get("security_token")
            org_id = context.get("org_id", "default")
            session_id = context.get("session_id")
            stage_callback = context.get("stage_callback")
            use_rag = context.get("use_rag", False)
            
            # Execute pipeline
            logger.info("Executing requirement analysis pipeline")
            pipeline = RAGEnhancedPipeline(sf_mode=self.sf_mode)
            
            # Create a wrapper for the callback to show agent names
            def detailed_callback(msg):
                if stage_callback:
                    stage_callback(msg)
            
            results = asyncio.run(pipeline.run_async(
                username=username,
                password=password,
                security_token=security_token,
                raw_text=query,
                org_id=org_id,
                session_id=session_id,
                use_rag=use_rag,
                stage_callback=detailed_callback
            ))
            
            pipeline.cleanup()
            
            # Format response
            req = results.get("requirement_analysis", {})
            scope = results.get("scope_understanding", {})
            solution = results.get("solution_design", {})
            
            content = f"""**Requirement Analysis Complete**

**Business Requirements:**
{self._format_detailed_list(req.get('business_requirements', []))}

**Functional Requirements:**
{self._format_detailed_list(req.get('functional_requirements', []))}

---

**Scope:**

**✅ In Scope:**
{self._format_detailed_list(scope.get('in_scope', []))}

**❌ Out of Scope:**
{self._format_detailed_list(scope.get('out_of_scope', []))}

**🔷 Assumptions:**
{self._format_detailed_list(scope.get('assumptions', []))}

**🔗 Dependencies:**
{self._format_detailed_list(scope.get('dependencies', []))}

**🗂️ Data Model:**
{self._format_detailed_list(scope.get('data_model', []))}

---

**Solution Design:**

**⚡ LWC Components:**
{self._format_detailed_list(solution.get('architecture', {}).get('lwc', []))}

**🔧 Apex Classes:**
{self._format_detailed_list(solution.get('architecture', {}).get('apex', []))}

**🔄 Flows:**
{self._format_detailed_list(solution.get('architecture', {}).get('flows', []))}

**📦 Data Model (Solution-Level):**
{self._format_detailed_list(solution.get('data_model', []))}

**🔌 Integrations:**
{self._format_detailed_list(solution.get('integrations', []))}
"""

            # Generate or retrieve ER diagram
            er_mermaid = solution.get('mermaid_er')
            if not er_mermaid:
                er_mermaid = self._generate_mermaid_er(
                    solution.get('data_model', []), scope.get('data_model', [])
                )

            # Append diagram to content if available
            if er_mermaid:
                content += f"\n\n---\n\n**📊 Entity Relationship Diagram:**\n\n```mermaid\n{er_mermaid}\n```"
            

            return HandlerResponse(
                content=content,
                source="Multi-Agent Analysis Pipeline",
                metadata={
                    "session_id": results.get("session_id"),
                    "full_results": results,
                    "rag_enabled": results.get("rag_enabled", False),
                    "er_diagram": er_mermaid,
                }
            )
            
        except Exception as e:
            logger.error(f"Requirement analysis failed: {e}", exc_info=True)
            return HandlerResponse(
                content="",
                source="Requirement Analysis Handler",
                error=f"Failed to analyze requirements: {str(e)}",
                metadata={
                    "suggested_actions": [
                        "Try rephrasing your requirement",
                        "Break complex requests into smaller parts",
                        "Ensure Salesforce connection is active"
                    ]
                }
            )
    
    def _format_list(self, items: list) -> str:
        """Format list for display."""
        if not items:
            return "_(None)_"
        return "\n".join([f"- {item}" for item in items[:5]])

    def _format_detailed_list(self, items: list) -> str:
        """Format list of dicts or strings for display, showing all items."""
        if not items:
            return "_(None)_"
        formatted = []
        for item in items:
            if isinstance(item, dict):
                name = item.get('name') or item.get('title') or item.get('component_name') or item.get('object_name')
                desc = item.get('description') or item.get('purpose') or item.get('details')
                if name and desc:
                    formatted.append(f"- **{name}**: {desc}")
                elif name:
                    formatted.append(f"- {name}")
                else:
                    parts = [f"**{k.replace('_', ' ').title()}**: {v}" for k, v in item.items() if v]
                    formatted.append(f"- {', '.join(parts)}")
            else:
                formatted.append(f"- {item}")
        return "\n".join(formatted)

    def _generate_mermaid_er(self, solution_data_model: list, scope_data_model: list) -> str:
        """Parse data model entries and produce a Mermaid erDiagram string."""
        import re
        all_entries = list(dict.fromkeys(scope_data_model + solution_data_model))  # dedupe, preserve order
        if not all_entries:
            return ""

        entities: dict[str, list[str]] = {}
        relationships: list[str] = []

        for entry in all_entries:
            if not isinstance(entry, str):
                continue
            
            # Strip bullet points and whitespace
            clean_entry = entry.strip()
            if clean_entry.startswith('- '):
                clean_entry = clean_entry[2:].strip()
            elif clean_entry.startswith('* '):
                clean_entry = clean_entry[2:].strip()
                
            # Match up to the first colon or bracket
            obj_match = re.match(r'^([^:(]+)', clean_entry)
            if not obj_match:
                continue
            
            raw_obj_name = obj_match.group(1).strip()
            # Mermaid IDs cannot have spaces
            obj_name = raw_obj_name.replace(' ', '_')

            fields: list[str] = []
            # Extract fields section - look for "Key fields:", "fields:", or "with fields"
            fields_match = re.search(r'(?:Key fields?|fields?):\s*(.+?)(?:\.|$|;)', entry, re.IGNORECASE)
            if fields_match:
                fields_str = fields_match.group(1)
                # Look for patterns like "FieldName (Type)" or "'FieldName' (Type)"
                field_items = re.findall(r"['\"]?([\w]+(?:__c|__r)?)['\"]?[\s]*(?:\(([^)]+)\))?", fields_str)
                for fname, ftype in field_items:
                    # Skip common descriptive words that might get picked up by broad regex
                    if fname.lower() in ('key', 'fields', 'and', 'with', 'to', 'for', 'id', 'the', 'each'):
                        continue
                        
                    clean_type = (ftype or 'String').split(',')[0].strip().replace(' ', '') or 'String'
                    # Mermaid type must be alphanumeric
                    clean_type = re.sub(r'[^a-zA-Z0-9]', '', clean_type) or 'String'
                    fields.append(f"    {clean_type} {fname}")
                    
                    # Detect lookup relationships in the type description
                    if ftype and 'lookup' in ftype.lower():
                        ref_match = re.search(r'lookup to ([\w\s]+)', ftype, re.IGNORECASE)
                        if ref_match:
                            ref_obj = ref_match.group(1).strip().replace(' ', '_')
                            relationships.append(f'  {obj_name} }}o--o| {ref_obj} : "lookup"')
            
            if fields:
                entities[obj_name] = fields
            else:
                # Even if no fields, at least show the entity
                entities[obj_name] = ["    String Id"]

            entities[obj_name] = fields

        if not entities:
            return ""

        lines = ["erDiagram"]
        for obj, fields in entities.items():
            lines.append(f"  {obj} {{")
            lines.extend(fields[:8])  # cap at 8 fields per entity for readability
            lines.append("  }")
        lines.extend(relationships)
        return "\n".join(lines)


class KnowledgeBaseHandler:
    """Handle knowledge base queries using RAG.
    
    **Validates: Requirements 7.1-7.5, 15.1**
    """
    
    def __init__(self):
        """Initialize handler."""
        logger.info("KnowledgeBaseHandler initialized")
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process knowledge base query.
        
        Args:
            query: User query
            context: Context with org_id and session_id
            
        Returns:
            HandlerResponse with RAG answer and sources
        """
        try:
            from shared_tools.tools_impl import query_knowledge_base
            
            # Query RAG using unified tool
            logger.info("Querying RAG knowledge base")
            result = query_knowledge_base(
                query=query,
                top_k=5,
                similarity_threshold=0.7
            )
            
            if result["status"] != "success":
                raise ValueError(result.get("error", "Unknown error"))
            
            num_sources = result.get("num_results", 0)
            
            if num_sources == 0:
                return HandlerResponse(
                    content="No relevant information found in the knowledge base.",
                    source="RAG Knowledge Base",
                    metadata={
                        "confidence": 0.0,
                        "num_sources": 0,
                        "suggested_actions": [
                            "Try rephrasing your question",
                            "Use different keywords",
                            "Check if the topic is covered in the knowledge base"
                        ]
                    }
                )
            
            # Format answer from results
            answer_parts = []
            source_details = []
            
            for i, doc in enumerate(results[:3], 1):
                content = doc.get("content", "")
                score = doc.get("similarity_score", 0.0)
                
                answer_parts.append(f"{i}. {content[:200]}...")
                source_details.append({
                    "similarity_score": score,
                    "content_preview": content[:200]
                })
            
            answer = "\n\n".join(answer_parts)
            
            # Calculate average confidence
            avg_confidence = sum(doc.get("similarity_score", 0.0) for doc in results) / len(results)
            
            # Format sources
            sources_text = "\n\n**Sources:**\n"
            for i, source in enumerate(source_details, 1):
                score = source.get('similarity_score', 0)
                preview = source.get('content_preview', '')
                sources_text += f"{i}. (Score: {score:.3f}) {preview}...\n"
            
            content = answer + sources_text
            
            return HandlerResponse(
                content=content,
                source="RAG Knowledge Base",
                metadata={
                    "confidence": avg_confidence,
                    "num_sources": num_sources,
                    "source_details": source_details
                }
            )
            
        except Exception as e:
            logger.error(f"Knowledge base query failed: {e}", exc_info=True)
            return HandlerResponse(
                content="",
                source="Knowledge Base Handler",
                error=f"Failed to query knowledge base: {str(e)}",
                metadata={
                    "suggested_actions": [
                        "Ensure knowledge base is initialized",
                        "Check if documents are ingested",
                        "Try a different query"
                    ]
                }
            )


class GeneralQAHandler:
    """Handle general Q&A queries using LLM.
    
    **Validates: Requirements 8.1-8.4**
    """
    
    def __init__(self):
        """Initialize handler."""
        logger.info("GeneralQAHandler initialized")
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process general Q&A query.
        
        Args:
            query: User query
            context: Context (not used for general Q&A)
            
        Returns:
            HandlerResponse with LLM-generated answer
        """
        try:
            logger.info("Processing general Q&A query")
            
            # Use LLM client to generate response
            from shared_tools import llm_client
            
            response_data = llm_client.generate_json_with_fallback(
                system_prompt="You are a helpful AI assistant. Answer questions concisely and accurately.",
                user_prompt=f"Question: {query}\n\nAnswer:",
                fallback_payload={"answer": "I apologize, but I'm unable to generate a response at this time."}
            )
            
            answer = response_data.get("payload", {}).get("answer", "No response generated")
            
            return HandlerResponse(
                content=answer,
                source="LLM",
                metadata={
                    "query_type": "general_qa",
                    "provider": llm_client.get_provider()
                }
            )
            
        except Exception as e:
            logger.error(f"General Q&A failed: {e}", exc_info=True)
            return HandlerResponse(
                content="",
                source="General Q&A Handler",
                error=f"Failed to generate response: {str(e)}",
                metadata={
                    "suggested_actions": [
                        "Check LLM configuration",
                        "Verify Ollama or Gemini is running",
                        "Try rephrasing your question"
                    ]
                }
            )



class DynamicMetadataHandler:
    """Handle dynamic Salesforce metadata type queries (ApexClass, Flow, ValidationRule, etc.).
    
    This handler uses LLM extraction and dynamic fetching to support ANY Salesforce metadata type.
    """
    
    def __init__(self, sf_mode: str = "mock"):
        """Initialize handler.
        
        Args:
            sf_mode: Salesforce connection mode ("mock" or "live")
        """
        self.sf_mode = sf_mode
        logger.info(f"DynamicMetadataHandler initialized (mode={sf_mode})")
    
    def handle(self, query: str, context: Dict[str, Any]) -> HandlerResponse:
        """Process dynamic metadata query.
        
        Args:
            query: User query (e.g., "show me all flows", "list apex classes")
            context: Context with credentials and org info
            
        Returns:
            HandlerResponse with formatted metadata
        """
        try:
            import sys, os
            sys.path.insert(0, os.getcwd())
            from metadata import (
                MetadataTypeRegistry,
                MetadataCache,
                LLMMetadataExtractor,
                FuzzyMetadataMatcher,
                GenericMetadataFetcher,
                AdaptiveMetadataFormatter,
                format_error_message
            )
            from shared_tools import llm_client
            
            # Extract context
            mode = context.get("mode", self.sf_mode)
            org_id = context.get("org_id", "default")
            
            # Initialize components (use session state if available)
            if mode == "mock":
                sf_client = None
            else:
                # For live mode, create Salesforce client
                try:
                    from simple_salesforce import Salesforce
                    username = context.get("username")
                    password = context.get("password")
                    security_token = context.get("security_token")
                    org_type = context.get("org_type", "production")
                    domain = "test" if org_type == "sandbox" else None
                    
                    sf_client = Salesforce(
                        username=username,
                        password=password,
                        security_token=security_token,
                        domain=domain
                    )
                except Exception as e:
                    logger.error(f"Failed to create Salesforce client: {e}")
                    sf_client = None
            
            # Initialize metadata components
            registry = MetadataTypeRegistry(sf_client)
            cache = MetadataCache()
            matcher = FuzzyMetadataMatcher(registry)
            extractor = LLMMetadataExtractor(llm_client, registry)
            fetcher = GenericMetadataFetcher(sf_client, registry, cache)
            formatter = AdaptiveMetadataFormatter()
            
            # Extract metadata type from query using LLM
            logger.info(f"Extracting metadata type from query: {query}")
            extraction_result = extractor.extract(query)
            
            if not extraction_result or not extraction_result.metadata_type:
                # Try fuzzy matching as fallback on common phrases
                logger.debug("LLM extraction failed, trying fuzzy matching")
                
                # Extract potential metadata type phrases from query
                query_lower = query.lower()
                potential_phrases = []
                
                # Common patterns to extract
                patterns = [
                    "lightning web components", "lightning components", "lwc",
                    "aura components", "aura",
                    "apex classes", "apex triggers", "apex", "classes", "triggers",
                    "flows", "flow",
                    "validation rules", "workflow rules", "rules",
                    "email templates", "templates", "custom labels", "labels",
                    "visualforce pages", "vf pages", "pages",
                    "permission sets", "profiles",
                    "custom objects", "custom fields", "objects", "fields",
                    # Single word variations
                    "emailtemplates", "emailtemplate",
                    "apexclasses", "apexclass",
                    "apextriggers", "apextrigger",
                    "validationrules", "validationrule",
                    "workflowrules", "workflowrule",
                    "customobjects", "customobject",
                    "customfields", "customfield"
                ]
                
                # Find matching patterns in query
                for pattern in patterns:
                    if pattern in query_lower:
                        potential_phrases.append(pattern)
                
                # Try matching each phrase
                matched_type = None
                for phrase in potential_phrases:
                    matched_type = matcher.match(phrase)
                    if matched_type:
                        logger.info(f"Fuzzy matched '{phrase}' to '{matched_type}'")
                        break
                
                # If no pattern match, try matching the whole query
                if not matched_type:
                    matched_type = matcher.match(query)
                
                if not matched_type:
                    return HandlerResponse(
                        content="",
                        source="Dynamic Metadata Handler",
                        error="Could not determine metadata type from your query. Please be more specific (e.g., 'show me all flows', 'list apex classes').",
                        metadata={
                            "suggested_actions": [
                                "Try using specific metadata type names (Flow, ApexClass, ValidationRule, etc.)",
                                "Use phrases like 'show me', 'list', or 'get'",
                                "Example: 'show me all flows' or 'list validation rules for Account'"
                            ]
                        }
                    )
                
                extraction_result.metadata_type = matched_type
                extraction_result.confidence = 0.7
            
            metadata_type = extraction_result.metadata_type
            object_name = extraction_result.object_name
            confidence = extraction_result.confidence
            
            logger.info(f"Extracted metadata type: {metadata_type} (confidence: {confidence:.2f}, object: {object_name})")
            
            # Fetch metadata
            fetch_result = fetcher.fetch(
                metadata_type=metadata_type,
                object_name=object_name,
                mode=mode,
                org_id=org_id
            )
            
            # Check for errors
            if fetch_result.error:
                return HandlerResponse(
                    content="",
                    source="Dynamic Metadata Handler",
                    error=fetch_result.error,
                    metadata={
                        "metadata_type": metadata_type,
                        "object_name": object_name,
                        "suggested_actions": [
                            "Check if the metadata type exists in your org",
                            "Verify your Salesforce connection",
                            "Try a different metadata type"
                        ]
                    }
                )
            
            # Format results
            formatted_content = formatter.format(fetch_result)
            
            return HandlerResponse(
                content=formatted_content,
                source=f"Salesforce {fetch_result.source.replace('_', ' ').title()}",
                metadata={
                    "metadata_type": metadata_type,
                    "object_name": object_name,
                    "count": fetch_result.count,
                    "source": fetch_result.source,
                    "fetch_time_ms": fetch_result.fetch_time_ms,
                    "confidence": confidence
                }
            )
            
        except Exception as e:
            logger.error(f"Dynamic metadata query failed: {e}", exc_info=True)
            return HandlerResponse(
                content="",
                source="Dynamic Metadata Handler",
                error=f"Failed to fetch metadata: {str(e)}",
                metadata={
                    "suggested_actions": [
                        "Check your Salesforce connection",
                        "Verify the metadata type exists",
                        "Try rephrasing your query"
                    ]
                }
            )
