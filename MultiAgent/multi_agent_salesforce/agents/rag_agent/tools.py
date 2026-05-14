"""Tools for RAG Agent."""

from knowledge_base.retriever import RAGTool, RAGToolConfig
from knowledge_base.retriever.rag_engine import RAGEngineConfig
from knowledge_base.vector_store.chroma_store import VectorStoreConfig


_rag_tool_instance = None


def get_rag_tool() -> RAGTool:
    """Get or create RAG Tool instance (singleton).
    
    Returns:
        RAGTool instance
    """
    global _rag_tool_instance
    
    if _rag_tool_instance is None:
        config = RAGToolConfig(
            rag_engine_config=RAGEngineConfig(
                vector_store_config=VectorStoreConfig(
                    persist_directory="knowledge_base/vector_store/",
                    collection_name="salesforce_knowledge"
                ),
                default_top_k=5,
                default_similarity_threshold=0.7
            )
        )
        _rag_tool_instance = RAGTool(config=config)
    
    return _rag_tool_instance
