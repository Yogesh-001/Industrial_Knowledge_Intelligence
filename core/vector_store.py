"""
Vector Store — ChromaDB-based Document Embedding & Retrieval

Manages document embeddings using sentence-transformers and ChromaDB
for fast semantic search with metadata filtering.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

from config import settings, CHROMA_DB_DIR

logger = logging.getLogger(__name__)


class VectorStore:
    """
    ChromaDB-backed vector store for industrial document search.
    
    Uses sentence-transformers for embedding and ChromaDB for
    storage and similarity search with metadata filtering.
    """
    
    COLLECTION_NAME = "industrial_knowledge"
    
    def __init__(self):
        self._client = None
        self._collection = None
        self._embedding_fn = None
        self._initialized = False
    
    def _ensure_initialized(self):
        """Lazy initialization of ChromaDB and embedding model."""
        if self._initialized:
            return
        
        import chromadb
        from chromadb.utils import embedding_functions
        
        # Initialize ChromaDB persistent client
        self._client = chromadb.PersistentClient(path=str(CHROMA_DB_DIR))
        
        # Use sentence-transformers for embeddings
        self._embedding_fn = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=settings.embedding_model,
        )
        
        # Get or create collection
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        
        self._initialized = True
        logger.info(
            f"VectorStore initialized: {self._collection.count()} documents in collection"
        )
    
    def add_documents(
        self, 
        chunks: List[Dict[str, Any]], 
        source_file: str = "",
        doc_type: str = ""
    ):
        """
        Add document chunks to the vector store.
        
        Args:
            chunks: List of chunk dicts with 'text', 'chunk_id', 'chunk_index' keys
            source_file: Source filename
            doc_type: Document type classification
        """
        self._ensure_initialized()
        
        if not chunks:
            return
        
        ids = []
        documents = []
        metadatas = []
        
        for chunk in chunks:
            chunk_id = chunk.get("chunk_id", f"{source_file}_{chunk.get('chunk_index', 0)}")
            
            ids.append(chunk_id)
            documents.append(chunk["text"])
            metadatas.append({
                "source_file": source_file,
                "doc_type": doc_type,
                "chunk_index": chunk.get("chunk_index", 0),
            })
        
        # Upsert to handle re-ingestion
        self._collection.upsert(
            ids=ids,
            documents=documents,
            metadatas=metadatas,
        )
        
        logger.info(f"Added {len(chunks)} chunks from {source_file} to vector store")
    
    def search(
        self,
        query: str,
        top_k: int = None,
        doc_type_filter: str = None,
        source_filter: str = None,
    ) -> List[Dict[str, Any]]:
        """
        Search for relevant document chunks.
        
        Args:
            query: Natural language search query
            top_k: Number of results to return
            doc_type_filter: Filter by document type
            source_filter: Filter by source filename
            
        Returns:
            List of results with text, metadata, and distance scores
        """
        self._ensure_initialized()
        
        top_k = top_k or settings.retrieval_top_k
        
        # Build where clause for filtering
        where = None
        if doc_type_filter:
            where = {"doc_type": doc_type_filter}
        elif source_filter:
            where = {"source_file": source_filter}
        
        try:
            results = self._collection.query(
                query_texts=[query],
                n_results=min(top_k, self._collection.count()) if self._collection.count() > 0 else top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
        except Exception as e:
            logger.error(f"Search error: {e}")
            return []
        
        # Format results
        formatted = []
        if results and results["documents"]:
            for i, (doc, meta, dist) in enumerate(zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            )):
                # Convert cosine distance to similarity score
                similarity = 1 - dist
                
                formatted.append({
                    "text": doc,
                    "source_file": meta.get("source_file", "Unknown"),
                    "doc_type": meta.get("doc_type", "Unknown"),
                    "chunk_index": meta.get("chunk_index", 0),
                    "similarity": round(similarity, 4),
                    "rank": i + 1,
                })
        
        return formatted
    
    def get_stats(self) -> Dict[str, Any]:
        """Get vector store statistics."""
        self._ensure_initialized()
        
        count = self._collection.count()
        
        return {
            "total_chunks": count,
            "collection_name": self.COLLECTION_NAME,
            "embedding_model": settings.embedding_model,
        }
    
    def clear(self):
        """Clear all documents from the collection."""
        self._ensure_initialized()
        
        # Delete and recreate collection
        self._client.delete_collection(self.COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store cleared")
