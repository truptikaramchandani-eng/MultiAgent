"""RAG Agent for knowledge-based question answering.

This agent uses RAG (Retrieval-Augmented Generation) to answer questions
by retrieving relevant context from the knowledge base.

**Validates: Requirements 6.1, 6.2, 6.3, 6.4**
"""

from __future__ import annotations

import asyncio
import logging
from typing import Dict, Any, Optional

from .formatter import format_output
from .prompt import SYSTEM_PROMPT
from .tools import get_rag_tool
from shared_tools.llm_client import generate_json_with_fallback


logger = logging.getLogger(__name__)


class RAGAgent:
    """RAG Agent for knowledge-based Q&A.
    
    **Validates: Requirements 6.1, 6.2, 6.3, 6.4**
    """
    
    name = "rag_agent"
    
    def __init__(self, rag_tool=None):
        """Initialize RAG Agent.
        
        Args:
            rag_tool: Optional RAG tool instance (creates default if not provided)
        """
        self.rag_tool = rag_tool or get_rag_tool()
        logger.info("RAG Agent initialized")
    
    async def run_async(
        self,
        query: str,
        org_id: Optional[str] = None,
        session_id: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """Run RAG Agent asynchronously.
        
        **Validates: Requirements 6.1, 6.2, 6.3, 6.4**
        
        Args:
            query: User query
            org_id: Optional organization identifier for filtering
            session_id: Optional session identifier
            top_k: Number of context chunks to retrieve
            
        Returns:
            Dictionary with answer and metadata
        """
        logger.info(f"RAG Agent query: '{query[:50]}...', org_id={org_id}")
        
        try:
            # Step 1: Retrieve relevant context from knowledge base
            # **Validates: Requirement 6.2** (retrieve context)
            context_data = await self.rag_tool.query_with_context(
                query=query,
                org_id=org_id,
                top_k=top_k
            )
            
            context = context_data["context"]
            num_results = context_data["num_results"]
            
            logger.info(f"Retrieved {num_results} context chunks")
            
            # Step 2: Generate answer using LLM with context
            # **Validates: Requirement 6.3** (generate answer with context)
            user_prompt = self._build_prompt(query, context)
            
            response = generate_json_with_fallback(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
                fallback_payload={
                    "answer": "I don't have enough information to answer that question.",
                    "confidence": "low",
                    "sources": []
                }
            )
            
            # Step 3: Format output
            # **Validates: Requirement 6.4** (return formatted answer)
            result = format_output(
                response["payload"],
                context_data["results"],
                query,
                org_id,
                session_id
            )
            
            logger.info(f"RAG Agent completed: confidence={result.get('confidence')}")
            
            return result
            
        except Exception as e:
            logger.error(f"RAG Agent error: {e}", exc_info=True)
            return {
                "answer": f"Error processing query: {str(e)}",
                "confidence": "error",
                "sources": [],
                "error": str(e)
            }
    
    def run(
        self,
        query: str,
        org_id: Optional[str] = None,
        session_id: Optional[str] = None,
        top_k: int = 5
    ) -> Dict[str, Any]:
        """Run RAG Agent synchronously (wrapper for async).
        
        Args:
            query: User query
            org_id: Optional organization identifier
            session_id: Optional session identifier
            top_k: Number of context chunks to retrieve
            
        Returns:
            Dictionary with answer and metadata
        """
        return asyncio.run(
            self.run_async(query, org_id, session_id, top_k)
        )
    
    def _build_prompt(self, query: str, context: str) -> str:
        """Build prompt with query and context.
        
        Args:
            query: User query
            context: Retrieved context
            
        Returns:
            Formatted prompt string
        """
        return f"""Answer the following question using the provided context.

Context:
{context}

Question: {query}

Provide your answer in JSON format with the following keys:
- answer: Your detailed answer to the question
- confidence: Your confidence level (high/medium/low)
- sources: List of source references used (extract from context metadata)

If the context doesn't contain enough information, say so clearly and provide what partial information you can."""
