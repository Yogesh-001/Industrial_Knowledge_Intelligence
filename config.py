"""
Industrial Knowledge Intelligence — Configuration Module

Provides a unified LLM provider abstraction supporting:
- HuggingFace InferenceClient (default, free)
- OpenAI API (optional fallback)

Usage:
    from config import get_llm_client, settings
    client = get_llm_client()
    response = client.generate("Your prompt here")
"""

import os
import json
import logging
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional, Literal
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────
# Project Paths
# ──────────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_DOCS_DIR = DATA_DIR / "sample_documents"
REGULATIONS_DIR = DATA_DIR / "regulations"
KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"
CHROMA_DB_DIR = KNOWLEDGE_BASE_DIR / "chroma_db"
GRAPH_DB_DIR = KNOWLEDGE_BASE_DIR / "graph_db"

# Ensure directories exist
for d in [SAMPLE_DOCS_DIR, REGULATIONS_DIR, KNOWLEDGE_BASE_DIR, CHROMA_DB_DIR, GRAPH_DB_DIR]:
    d.mkdir(parents=True, exist_ok=True)


# ──────────────────────────────────────────────────────────────────────
# Settings
# ──────────────────────────────────────────────────────────────────────
@dataclass
class Settings:
    """Application settings loaded from environment variables."""
    
    # LLM Provider
    llm_provider: str = os.getenv("LLM_PROVIDER", "huggingface")
    
    # HuggingFace
    hf_api_token: str = os.getenv("HF_API_TOKEN", "")
    hf_model_id: str = os.getenv("HF_MODEL_ID", "deepseek-ai/DeepSeek-V3-0324")
    hf_provider: str = os.getenv("HF_PROVIDER", "novita")
    
    # OpenAI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    
    # Embedding
    embedding_model: str = "all-MiniLM-L6-v2"
    
    # Document Processing
    chunk_size: int = 512
    chunk_overlap: int = 64
    
    # RAG
    retrieval_top_k: int = 5
    min_confidence: float = 0.3
    
    # App
    app_title: str = "Industrial Knowledge Intelligence"
    app_subtitle: str = "Unified Asset & Operations Brain"
    server_port: int = 7860


settings = Settings()


# ──────────────────────────────────────────────────────────────────────
# LLM Provider Abstraction
# ──────────────────────────────────────────────────────────────────────
class LLMClient:
    """
    Unified LLM client that wraps HuggingFace InferenceClient or OpenAI.
    
    Automatically selects provider based on settings or constructor arg.
    """
    
    def __init__(self, provider: Optional[str] = None):
        self.provider = provider or settings.llm_provider
        self._client = None
        self._initialize()
    
    def _initialize(self):
        """Initialize the appropriate LLM client."""
        if self.provider == "openai":
            self._init_openai()
        else:
            self._init_huggingface()
    
    def _init_huggingface(self):
        """Initialize HuggingFace InferenceClient."""
        from huggingface_hub import InferenceClient
        
        token = settings.hf_api_token if settings.hf_api_token else None
        self._client = InferenceClient(
            provider=settings.hf_provider,
            model=settings.hf_model_id,
            token=token,
            timeout=60,
        )
        self.model_name = settings.hf_model_id
        logger.info(f"Initialized HuggingFace InferenceClient with model: {self.model_name} (provider: {settings.hf_provider})")
    
    def _init_openai(self):
        """Initialize OpenAI client."""
        from openai import OpenAI
        
        self._client = OpenAI(api_key=settings.openai_api_key)
        self.model_name = settings.openai_model
        logger.info(f"Initialized OpenAI client with model: {self.model_name}")
    
    def generate(
        self,
        prompt: str,
        system_prompt: str = "You are a helpful industrial engineering AI assistant.",
        max_tokens: int = 1024,
        temperature: float = 0.3,
        json_mode: bool = False,
    ) -> str:
        """
        Generate a response from the LLM.
        
        Args:
            prompt: The user prompt
            system_prompt: System-level instruction
            max_tokens: Maximum tokens to generate
            temperature: Sampling temperature (lower = more deterministic)
            json_mode: If True, request JSON output format
            
        Returns:
            Generated text response
        """
        if self.provider == "openai":
            return self._generate_openai(prompt, system_prompt, max_tokens, temperature, json_mode)
        else:
            return self._generate_huggingface(prompt, system_prompt, max_tokens, temperature, json_mode)
    
    def _generate_huggingface(
        self, prompt: str, system_prompt: str, 
        max_tokens: int, temperature: float, json_mode: bool
    ) -> str:
        """Generate using HuggingFace InferenceClient."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        
        try:
            response = self._client.chat_completion(
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"HuggingFace generation error: {e}")
            raise
    
    def _generate_openai(
        self, prompt: str, system_prompt: str,
        max_tokens: int, temperature: float, json_mode: bool
    ) -> str:
        """Generate using OpenAI API."""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt},
        ]
        
        kwargs = {
            "model": self.model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        
        try:
            response = self._client.chat.completions.create(**kwargs)
            return response.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"OpenAI generation error: {e}")
            raise


# ──────────────────────────────────────────────────────────────────────
# Singleton LLM Client
# ──────────────────────────────────────────────────────────────────────
_llm_client: Optional[LLMClient] = None


def get_llm_client(provider: Optional[str] = None) -> LLMClient:
    """Get or create the global LLM client instance."""
    global _llm_client
    if _llm_client is None or (provider and provider != _llm_client.provider):
        _llm_client = LLMClient(provider=provider)
    return _llm_client


# ──────────────────────────────────────────────────────────────────────
# Industrial Ontology Constants
# ──────────────────────────────────────────────────────────────────────
ENTITY_TYPES = [
    "Equipment",
    "Component", 
    "FailureMode",
    "MaintenanceAction",
    "Procedure",
    "Inspection",
    "Regulation",
    "Personnel",
    "Location",
    "Incident",
    "ProcessParameter",
    "Material",
    "SafetyDevice",
]

RELATIONSHIP_TYPES = [
    "has_component",
    "experienced_failure",
    "maintained_by",
    "governed_by",
    "located_at",
    "related_to",
    "caused_by",
    "resolved_by",
    "inspected_on",
    "operates_at",
    "connected_to",
    "part_of",
    "requires_action",
    "complies_with",
    "violated_by",
]

DOCUMENT_TYPES = [
    "maintenance_record",
    "inspection_report",
    "operating_procedure",
    "equipment_manual",
    "incident_report",
    "regulatory_document",
    "engineering_drawing",
    "work_order",
]
