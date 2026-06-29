"""
RAG Engine — Retrieval-Augmented Generation Pipeline for Industrial Knowledge

Multi-stage RAG pipeline: Query Understanding → Retrieval → 
Knowledge Graph Context → Generation with Citations → Confidence Scoring
"""

import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

from config import get_llm_client, settings
from core.vector_store import VectorStore
from core.knowledge_graph import KnowledgeGraph

logger = logging.getLogger(__name__)


@dataclass
class RAGResponse:
    """Structured RAG response with citations and metadata."""
    answer: str = ""
    sources: List[Dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.0
    query_type: str = "general"
    graph_context: str = ""
    processing_time: float = 0.0
    suggested_followups: List[str] = field(default_factory=list)


# ──────────────────────────────────────────────────────────────────────
# System Prompts
# ──────────────────────────────────────────────────────────────────────
RAG_SYSTEM_PROMPT = """You are an Expert Industrial Knowledge Copilot — an AI assistant for industrial plant operations, maintenance, and engineering.

Your knowledge comes from the plant's actual documents: maintenance records, inspection reports, operating procedures, equipment manuals, and incident reports. You answer questions based ONLY on the provided context.

RULES:
1. Answer based ONLY on the provided document context. Never make up information.
2. If the context doesn't contain enough information, say so clearly.
3. Always cite your sources using [Source: filename] notation.
4. Include specific data points (temperatures, pressures, dates, equipment tags) when available.
5. For safety-critical questions, always emphasize consulting the latest approved procedures.
6. Use professional industrial engineering language.
7. Structure your responses clearly with headers and bullet points when appropriate.

RESPONSE FORMAT:
- Start with a direct answer
- Provide supporting details with citations
- End with relevant recommendations or cautions if applicable"""

RAG_QUERY_PROMPT = """Based on the following context from plant documents, answer the user's question.

DOCUMENT CONTEXT:
{context}

KNOWLEDGE GRAPH CONTEXT:
{graph_context}

USER QUESTION: {query}

Provide a comprehensive, well-cited answer. Use [Source: filename] for citations."""

QUERY_CLASSIFIER_PROMPT = """Classify this industrial query into one category:
- "maintenance": Equipment maintenance, repair, work orders, PM schedules
- "inspection": Equipment inspection, NDT, thickness testing, statutory compliance
- "safety": Safety procedures, incidents, near-misses, emergency response
- "operations": Operating procedures, startup/shutdown, process parameters
- "compliance": Regulatory compliance, OISD, PESO, Factory Act
- "equipment": Equipment specifications, manuals, troubleshooting
- "general": General knowledge queries

Query: {query}

Return ONLY the category name, nothing else."""

FOLLOWUP_PROMPT = """Based on this Q&A about industrial operations, suggest 3 relevant follow-up questions.

Question: {query}
Answer: {answer}

Return 3 brief follow-up questions, one per line. No numbering or bullets."""


class RAGEngine:
    """
    Multi-stage RAG pipeline for industrial knowledge queries.
    
    Combines vector search retrieval with knowledge graph context
    to generate accurate, cited answers to industrial queries.
    """
    
    def __init__(
        self, 
        vector_store: VectorStore = None, 
        knowledge_graph: KnowledgeGraph = None,
        provider: Optional[str] = None
    ):
        self.vector_store = vector_store or VectorStore()
        self.knowledge_graph = knowledge_graph or KnowledgeGraph()
        self.llm = get_llm_client(provider)
        self.conversation_history: List[Dict[str, str]] = []
    
    def query(
        self, 
        query: str, 
        top_k: int = None,
        doc_type_filter: str = None,
        include_graph_context: bool = True,
    ) -> RAGResponse:
        """
        Execute a full RAG query pipeline.
        
        Pipeline stages:
        1. Query classification
        2. Vector store retrieval
        3. Knowledge graph context enrichment
        4. LLM generation with citations
        5. Confidence scoring
        6. Follow-up suggestions
        
        Args:
            query: User's natural language question
            top_k: Number of documents to retrieve
            doc_type_filter: Optional filter by document type
            include_graph_context: Whether to include knowledge graph context
            
        Returns:
            RAGResponse with answer, sources, confidence, and suggestions
        """
        start_time = time.time()
        response = RAGResponse()
        
        top_k = top_k or settings.retrieval_top_k
        
        # Stage 1: Classify query
        try:
            response.query_type = self._classify_query(query)
            logger.info(f"Query classified as: {response.query_type}")
        except Exception:
            response.query_type = "general"
        
        # Stage 2: Retrieve relevant documents
        search_results = self.vector_store.search(
            query=query,
            top_k=top_k,
            doc_type_filter=doc_type_filter,
        )
        
        if not search_results:
            response.answer = (
                "I don't have enough information in the document corpus to answer this question. "
                "Please try uploading relevant documents first, or rephrase your query."
            )
            response.confidence = 0.0
            response.processing_time = time.time() - start_time
            return response
        
        # Build context from retrieved documents
        context = self._build_context(search_results)
        response.sources = search_results
        
        # Stage 3: Enrich with knowledge graph context
        graph_context = ""
        if include_graph_context and self.knowledge_graph.graph.number_of_nodes() > 0:
            graph_context = self.knowledge_graph.get_context_for_query(query)
            response.graph_context = graph_context
        
        # Stage 4: Generate answer
        prompt = RAG_QUERY_PROMPT.format(
            context=context,
            graph_context=graph_context or "No knowledge graph context available.",
            query=query,
        )
        
        try:
            answer = self.llm.generate(
                prompt=prompt,
                system_prompt=RAG_SYSTEM_PROMPT,
                max_tokens=1500,
                temperature=0.2,
            )
            response.answer = answer
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            response.answer = f"Error generating response: {str(e)}"
            response.confidence = 0.0
            response.processing_time = time.time() - start_time
            return response
        
        # Stage 5: Calculate confidence
        avg_similarity = sum(r["similarity"] for r in search_results) / len(search_results)
        response.confidence = round(min(avg_similarity * 1.2, 1.0), 2)  # Scale up slightly, cap at 1.0
        
        # Stage 6: Generate follow-up suggestions
        try:
            response.suggested_followups = self._generate_followups(query, answer)
        except Exception:
            response.suggested_followups = []
        
        # Track conversation
        self.conversation_history.append({"role": "user", "content": query})
        self.conversation_history.append({"role": "assistant", "content": answer})
        
        response.processing_time = round(time.time() - start_time, 2)
        
        logger.info(
            f"RAG query completed in {response.processing_time}s, "
            f"confidence={response.confidence}, sources={len(search_results)}"
        )
        
        return response
    
    def _classify_query(self, query: str) -> str:
        """Classify the query type for targeted retrieval."""
        prompt = QUERY_CLASSIFIER_PROMPT.format(query=query)
        
        result = self.llm.generate(
            prompt=prompt,
            system_prompt="You are a query classifier. Return only the category name.",
            max_tokens=20,
            temperature=0.0,
        )
        
        category = result.strip().lower().strip('"\'')
        valid = {"maintenance", "inspection", "safety", "operations", "compliance", "equipment", "general"}
        return category if category in valid else "general"
    
    def _build_context(self, results: List[Dict]) -> str:
        """Build structured context from search results."""
        context_parts = []
        
        for i, result in enumerate(results, 1):
            part = f"[Document {i}] (Source: {result['source_file']}, "
            part += f"Type: {result['doc_type']}, "
            part += f"Relevance: {result['similarity']:.0%})\n"
            part += result["text"]
            context_parts.append(part)
        
        return "\n\n---\n\n".join(context_parts)
    
    def _generate_followups(self, query: str, answer: str) -> List[str]:
        """Generate suggested follow-up questions."""
        prompt = FOLLOWUP_PROMPT.format(query=query, answer=answer[:500])
        
        result = self.llm.generate(
            prompt=prompt,
            system_prompt="Generate follow-up questions for industrial operations context.",
            max_tokens=200,
            temperature=0.5,
        )
        
        followups = [q.strip() for q in result.strip().split("\n") if q.strip()]
        return followups[:3]
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
