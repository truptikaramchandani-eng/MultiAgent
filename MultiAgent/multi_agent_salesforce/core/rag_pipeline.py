"""Enhanced Multi-Agent Pipeline with RAG integration.

This module provides an orchestrator that integrates RAG capabilities
into the existing multi-agent pipeline for knowledge-augmented responses.

**Validates: Requirements 7.1, 7.2, 7.3, 7.4, 9.1, 9.2**
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional, Callable

from core.executor import PipelineExecutor
from agents.rag_agent import RAGAgent
from session import SessionManager, MemoryManager, MessageRole
from shared_tools.document_parser import parse_requirement_text
from shared_tools.metadata_helper import compact_metadata_for_llm, summarize_metadata
from shared_tools.salesforce_tool import fetch_metadata


LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    filename=str(LOG_DIR / "rag_pipeline.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s - %(message)s",
)
logger = logging.getLogger(__name__)


class RAGEnhancedPipeline:
    """Enhanced pipeline with RAG and session management.
    
    **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 9.1, 9.2**
    """
    
    def __init__(self, sf_mode: str = "mock") -> None:
        """Initialize RAG-enhanced pipeline.
        
        Args:
            sf_mode: Salesforce mode (mock or real)
        """
        self.sf_mode = sf_mode
        self.executor = PipelineExecutor()
        self.rag_agent = RAGAgent()
        self.session_manager = SessionManager()
        self.memory_manager = MemoryManager()
        
        logger.info("RAG-Enhanced Pipeline initialized")
    
    async def run_async(
        self,
        username: str,
        password: str,
        security_token: Optional[str] = None,
        raw_text: Optional[str] = None,
        file_path: Optional[str] = None,
        org_id: Optional[str] = None,
        session_id: Optional[str] = None,
        use_rag: bool = True,
        stage_callback: Optional[Callable] = None,
    ) -> Dict[str, Any]:
        """Run pipeline asynchronously with RAG enhancement.
        
        **Validates: Requirements 7.1, 7.2, 7.3, 7.4, 9.1, 9.2**
        
        Args:
            username: Salesforce username
            password: Salesforce password
            security_token: Salesforce security token
            raw_text: Raw requirement text
            file_path: Path to requirement file
            org_id: Organization identifier
            session_id: Session identifier (creates new if not provided)
            use_rag: Whether to use RAG for context augmentation
            stage_callback: Optional callback for stage updates
            
        Returns:
            Dictionary with pipeline results
        """
        logger.info(f"RAG Pipeline run started: org_id={org_id}, use_rag={use_rag}")
        
        # Step 1: Create or get session
        if session_id:
            session = self.session_manager.get_session(session_id)
            if not session:
                logger.warning(f"Session {session_id} not found, creating new")
                session = self.session_manager.create_session(org_id=org_id or "default")
        else:
            session = self.session_manager.create_session(org_id=org_id or "default")
        
        session_id = session.session_id
        logger.info(f"Using session: {session_id}")
        
        # Step 2: Parse requirement text
        requirement_text = parse_requirement_text(raw_text=raw_text, file_path=file_path)
        
        # Step 3: Store user message in memory
        await self.memory_manager.add_message(
            session_id=session_id,
            role=MessageRole.USER,
            content=requirement_text,
            metadata={"type": "requirement"}
        )
        
        # Step 4: Fetch Salesforce metadata
        if stage_callback:
            stage_callback("Fetching Salesforce metadata...")
        
        metadata = fetch_metadata(
            username,
            password,
            security_token=security_token,
            mode=self.sf_mode,
        )
        compact_metadata = compact_metadata_for_llm(metadata)
        
        # Step 5: Get RAG context if enabled
        rag_context = None
        rag_results = None
        
        if use_rag:
            if stage_callback:
                stage_callback("Retrieving knowledge base context...")
            
            try:
                # Query RAG for relevant context
                rag_response = await self.rag_agent.run_async(
                    query=requirement_text,
                    org_id=org_id,
                    session_id=session_id,
                    top_k=5
                )
                
                rag_context = rag_response.get("answer")
                rag_results = rag_response
                
                logger.info(f"RAG context retrieved: {len(rag_response.get('source_details', []))} sources")
                
            except Exception as e:
                logger.error(f"RAG retrieval failed: {e}", exc_info=True)
                rag_context = None
        
        # Step 6: Execute pipeline with RAG context
        if stage_callback:
            stage_callback("Executing agent pipeline...")
        
        # Augment requirement text with RAG context if available
        augmented_requirement = requirement_text
        if rag_context:
            augmented_requirement = f"""{requirement_text}

[Knowledge Base Context]
{rag_context}
"""
        
        outputs = self.executor.execute(
            augmented_requirement,
            compact_metadata,
            stage_callback=stage_callback
        )
        
        # Step 7: Store assistant response in memory
        await self.memory_manager.add_message(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content=str(outputs),
            metadata={"type": "pipeline_output"}
        )
        
        # Step 8: Build result
        result = {
            "run_at": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "org_id": org_id,
            "metadata_summary": summarize_metadata(metadata),
            "requirement_analysis": outputs["requirement"],
            "scope_understanding": outputs["scope"],
            "solution_design": outputs["solution"],
            "rag_enabled": use_rag,
            "rag_context": rag_results if use_rag else None,
        }
        
        logger.info("RAG Pipeline run completed successfully")
        
        return result
    
    def run(
        self,
        username: str,
        password: str,
        security_token: Optional[str] = None,
        raw_text: Optional[str] = None,
        file_path: Optional[str] = None,
        org_id: Optional[str] = None,
        session_id: Optional[str] = None,
        use_rag: bool = True,
        stage_callback: Optional[Callable] = None,
    ) -> Dict[str, Any]:
        """Run pipeline synchronously (wrapper for async).
        
        Args:
            username: Salesforce username
            password: Salesforce password
            security_token: Salesforce security token
            raw_text: Raw requirement text
            file_path: Path to requirement file
            org_id: Organization identifier
            session_id: Session identifier
            use_rag: Whether to use RAG
            stage_callback: Optional callback for stage updates
            
        Returns:
            Dictionary with pipeline results
        """
        return asyncio.run(
            self.run_async(
                username=username,
                password=password,
                security_token=security_token,
                raw_text=raw_text,
                file_path=file_path,
                org_id=org_id,
                session_id=session_id,
                use_rag=use_rag,
                stage_callback=stage_callback
            )
        )
    
    async def query_rag(
        self,
        query: str,
        org_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Query RAG agent directly.
        
        Args:
            query: User query
            org_id: Organization identifier
            session_id: Session identifier
            
        Returns:
            RAG response dictionary
        """
        logger.info(f"Direct RAG query: '{query[:50]}...'")
        
        # Create session if needed
        if not session_id:
            session = self.session_manager.create_session(org_id=org_id or "default")
            session_id = session.session_id
        
        # Store query in memory
        await self.memory_manager.add_message(
            session_id=session_id,
            role=MessageRole.USER,
            content=query,
            metadata={"type": "rag_query"}
        )
        
        # Get RAG response
        response = await self.rag_agent.run_async(
            query=query,
            org_id=org_id,
            session_id=session_id
        )
        
        # Store response in memory
        await self.memory_manager.add_message(
            session_id=session_id,
            role=MessageRole.ASSISTANT,
            content=response.get("answer", ""),
            metadata={"type": "rag_response"}
        )
        
        return response
    
    def get_session_history(self, session_id: str) -> Dict[str, Any]:
        """Get conversation history for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Dictionary with session history
        """
        history = asyncio.run(
            self.memory_manager.get_history(session_id)
        )
        
        if not history:
            return {"session_id": session_id, "messages": [], "found": False}
        
        return {
            "session_id": session_id,
            "messages": [msg.to_dict() for msg in history.messages],
            "found": True,
            "message_count": len(history.messages)
        }
    
    def cleanup(self) -> None:
        """Cleanup resources."""
        logger.info("Cleaning up RAG Pipeline resources")
        self.session_manager.stop_cleanup_task()
        self.memory_manager.stop_auto_save_task()
