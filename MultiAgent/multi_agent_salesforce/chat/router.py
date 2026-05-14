"""Query router for intelligent intent classification.

This module classifies user queries and routes them to appropriate handlers
using keyword matching and confidence scoring.

**Validates: Requirements 5.1, 6.1, 7.1, 8.1, 9.1-9.4**
"""

from __future__ import annotations

import logging
import sys
import time
from typing import Dict, List, Any
from pathlib import Path

# Ensure root directory is in sys.path for worker processes
def _fix_paths():
    import sys
    from pathlib import Path
    current = Path(__file__).resolve().parent
    for _ in range(5):
        if (current / "core").exists() or (current / "multi_agent_salesforce" / "core").exists():
            if str(current) not in sys.path:
                sys.path.insert(0, str(current))
            return True
        current = current.parent
    return False

_fix_paths()

from .models import IntentResult, HandlerResponse, Message


logger = logging.getLogger(__name__)


# Intent classification patterns
INTENT_PATTERNS = {
    "salesforce_metadata": {
        "keywords": [
            "list lightning", "show lightning", "get lightning", "fetch lightning",
            "list lwc", "show lwc", "get lwc", "fetch lwc",
            "list apex", "show apex", "get apex", "fetch apex",
            "list flow", "show flow", "get flow", "fetch flow",
            "list trigger", "show trigger", "get trigger", "fetch trigger",
            "list validation", "show validation", "get validation", "fetch validation",
            "list workflow", "show workflow", "get workflow", "fetch workflow",
            "list aura", "show aura", "get aura", "fetch aura",
            "list email template", "list custom label", "list permission set",
            "list visualforce", "show visualforce", "get visualforce",
            "list static resource", "show static resource",
            "list custom application", "show custom application",
            "show me all", "get me all", "fetch all", "display all",
            "get me list", "show me list", "give me list", "list all",
            "show all", "get all", "list of",
            "lightning web component", "lightning component", "lwc",
            "apex class", "apex classes", "apex trigger", "apex triggers", "apex", "trigger", "triggers",
            "apexclass", "apexclasses", "apextrigger", "apextriggers",
            "flow", "flows", "validation rule", "validation rules", "validationrule", "validationrules",
            "workflow rule", "workflow rules", "workflowrule", "workflowrules", "aura component", "aura",
            "email template", "custom label", "permission set",
            "visualforce", "vf page", "static resource",
            "custom application", "custom tab",
            "from org", "in org", "in the org", "from salesforce",
            "in salesforce", "from my org", "in my org"
        ],
        "confidence_threshold": 0.25
    },
    "salesforce_org": {
        "keywords": [
            "list objects", "show objects", "custom objects", "standard objects",
            "org metadata", "describe", "fields", "salesforce objects",
            "object list", "schema", "relationships", "list all objects"
        ],
        "confidence_threshold": 0.3
    },
    "requirement_analysis": {
        "keywords": [
            "create", "build", "develop", "implement", "design",
            "requirement", "requirements", "solution", "architecture",
            "business requirement", "functional requirement",
            "analyze", "analysis", "uploaded document", "document analysis"
        ],
        "confidence_threshold": 0.2
    },
    "knowledge_base": {
        "keywords": [
            "what is", "how to", "explain", "documentation", "guide",
            "tutorial", "best practice", "help", "learn", "understand",
            "tell me about", "show me how"
        ],
        "confidence_threshold": 0.3
    },
    "general_qa": {
        "keywords": [],
        "confidence_threshold": 0.0
    }
}


class QueryRouter:
    def __init__(self, handlers: Dict[str, Any]):
        self.handlers = handlers
        self.patterns = INTENT_PATTERNS
        logger.info(f"QueryRouter initialized with {len(handlers)} handlers")
    
    def classify_intent(self, query: str, context: List[Message] = None) -> IntentResult:
        start_time = time.time()
        query_lower = query.lower()
        
        if "analyze the uploaded requirement documents:" in query_lower or "--- file:" in query_lower:
            return IntentResult(
                intent="requirement_analysis",
                confidence=1.0,
                keywords_matched=["document_header_bypass"],
                processing_time_ms=0.0
            )
        
        intent_scores = {}
        matched_keywords = {}
        
        for intent_name, pattern in self.patterns.items():
            keywords = pattern["keywords"]
            if not keywords:
                intent_scores[intent_name] = 0.0
                matched_keywords[intent_name] = []
                continue
            
            matches = []
            match_score = 0.0
            for keyword in keywords:
                if keyword.lower() in query_lower:
                    matches.append(keyword)
                    word_count = len(keyword.split())
                    match_score += (word_count * 2.0 if word_count > 1 else 1.0)
            
            if matches:
                confidence = min(1.0, 0.3 + (match_score * 0.1))
                context_indicators = ["from org", "in org", "in the org", "from salesforce", "in salesforce", "from my org", "in my org"]
                if intent_name == "salesforce_metadata" and all(m.lower() in context_indicators for m in matches):
                    confidence *= 0.3
            else:
                confidence = 0.0
            
            if intent_name == "requirement_analysis":
                if "**Attached Documents:**" in query or "Analyze the uploaded Requirement documents:" in query:
                    confidence = 0.95
                elif "--- File:" in query:
                    confidence = 0.90
            
            intent_scores[intent_name] = confidence
            matched_keywords[intent_name] = matches
        
        best_intent = max(intent_scores.items(), key=lambda x: x[1])
        intent_name = best_intent[0]
        confidence = best_intent[1]
        
        threshold = self.patterns[intent_name]["confidence_threshold"]
        if confidence < threshold and intent_name != "general_qa":
            intent_name = "general_qa"
            confidence = 0.5
            matched_keywords[intent_name] = []
        
        processing_time_ms = (time.time() - start_time) * 1000
        return IntentResult(
            intent=intent_name,
            confidence=confidence,
            keywords_matched=matched_keywords[intent_name],
            processing_time_ms=processing_time_ms
        )
    
    def route_query(self, query: str, intent: IntentResult, context: Dict[str, Any] = None) -> HandlerResponse:
        handler = self.handlers.get(intent.intent)
        if not handler:
            return HandlerResponse(content="", source="System", error=f"No handler found for {intent.intent}")
        try:
            response = handler.handle(query, context or {})
            response.metadata["intent"] = intent.to_dict()
            return response
        except Exception as e:
            logger.error(f"Handler error: {e}")
            return HandlerResponse(content="", source=f"{intent.intent} handler", error=str(e))
    
    def process_query(self, query: str, context: Dict[str, Any] = None, message_context: List[Message] = None) -> HandlerResponse:
        intent = self.classify_intent(query, message_context)
        return self.route_query(query, intent, context)
    
    def __repr__(self) -> str:
        return f"QueryRouter(handlers={list(self.handlers.keys())})"
