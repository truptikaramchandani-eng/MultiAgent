"""Output formatter for RAG Agent."""

from typing import Dict, Any, List, Optional


def format_output(
    llm_response: Dict[str, Any],
    retrieval_results: List[Any],
    query: str,
    org_id: Optional[str] = None,
    session_id: Optional[str] = None
) -> Dict[str, Any]:
    """Format RAG Agent output.
    
    Args:
        llm_response: Response from LLM
        retrieval_results: Results from RAG retrieval
        query: Original query
        org_id: Organization identifier
        session_id: Session identifier
        
    Returns:
        Formatted output dictionary
    """
    # Extract answer and metadata from LLM response
    answer = llm_response.get("answer", "No answer generated")
    confidence = llm_response.get("confidence", "unknown")
    sources = llm_response.get("sources", [])
    
    # Add source metadata from retrieval results
    source_details = []
    for result in retrieval_results[:5]:  # Top 5 sources
        source_details.append({
            "content_preview": result.content[:200] + "..." if len(result.content) > 200 else result.content,
            "similarity_score": round(result.similarity_score, 3),
            "metadata": result.metadata
        })
    
    return {
        "answer": answer,
        "confidence": confidence,
        "sources": sources,
        "source_details": source_details,
        "query": query,
        "org_id": org_id,
        "session_id": session_id,
        "num_sources": len(retrieval_results)
    }
