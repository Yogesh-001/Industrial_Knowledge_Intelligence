"""
Utility helper functions for Industrial Knowledge Intelligence.
"""

import re
import json
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional


def generate_doc_id(content: str, source: str = "") -> str:
    """Generate a unique document ID from content hash."""
    raw = f"{source}:{content[:500]}"
    return hashlib.md5(raw.encode()).hexdigest()[:12]


def clean_text(text: str) -> str:
    """Clean and normalize text from documents, preserving paragraph structure."""
    # Remove special control characters
    text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    # Normalize line endings
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    # Collapse 3+ newlines to 2 (preserve paragraph boundaries)
    text = re.sub(r'\n{3,}', '\n\n', text)
    # Collapse runs of spaces/tabs on a single line (but keep newlines)
    text = re.sub(r'[^\S\n]+', ' ', text)
    return text.strip()


def chunk_text(
    text: str, 
    chunk_size: int = 512, 
    overlap: int = 64,
    separator: str = "\n"
) -> List[Dict[str, Any]]:
    """
    Split text into overlapping chunks with metadata.
    
    Uses semantic-aware splitting: tries to break at paragraph/sentence 
    boundaries rather than mid-word.
    """
    chunks = []
    
    # First try splitting by paragraphs
    paragraphs = text.split("\n\n")
    
    current_chunk = ""
    chunk_idx = 0
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
            
        # If adding this paragraph exceeds chunk_size, save current and start new
        if len(current_chunk) + len(para) > chunk_size and current_chunk:
            chunks.append({
                "text": current_chunk.strip(),
                "chunk_index": chunk_idx,
                "char_start": max(0, text.find(current_chunk.strip()[:50])),
            })
            chunk_idx += 1
            
            # Keep overlap from end of current chunk
            overlap_text = current_chunk[-overlap:] if overlap > 0 else ""
            current_chunk = overlap_text + " " + para
        else:
            current_chunk += "\n\n" + para if current_chunk else para
    
    # Don't forget the last chunk
    if current_chunk.strip():
        chunks.append({
            "text": current_chunk.strip(),
            "chunk_index": chunk_idx,
            "char_start": max(0, text.find(current_chunk.strip()[:50])),
        })
    
    return chunks


def extract_json_from_response(text: str) -> Optional[Dict]:
    """
    Extract JSON from an LLM response that may contain markdown code blocks.
    Handles partial JSON, missing braces, and truncated responses.
    """
    if not text or not text.strip():
        return None
    
    # Try to find JSON in code blocks
    json_match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1).strip())
        except json.JSONDecodeError:
            pass
    
    # Try parsing the entire response as JSON
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    
    # Try finding JSON object/array patterns
    json_match = re.search(r'(\{.*\}|\[.*\])', text, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            # Try fixing truncated JSON by adding missing closing brackets
            raw = json_match.group(1)
            # Count open/close braces and brackets
            open_braces = raw.count('{') - raw.count('}')
            open_brackets = raw.count('[') - raw.count(']')
            fixed = raw + ']' * open_brackets + '}' * open_braces
            try:
                return json.loads(fixed)
            except json.JSONDecodeError:
                pass
    
    # Handle case where LLM returns JSON body without opening brace
    # e.g., '\n  "entities": [...]'
    stripped = text.strip()
    if stripped.startswith('"') and ':' in stripped:
        try:
            return json.loads('{' + stripped + '}')
        except json.JSONDecodeError:
            # Try fixing truncated version
            raw = '{' + stripped + '}'
            open_braces = raw.count('{') - raw.count('}')
            open_brackets = raw.count('[') - raw.count(']')
            fixed = raw.rstrip(',\n ') + ']' * open_brackets + '}' * open_braces
            try:
                return json.loads(fixed)
            except json.JSONDecodeError:
                pass
    
    return None


def format_timestamp(dt: Optional[datetime] = None) -> str:
    """Format a datetime for display."""
    dt = dt or datetime.now()
    return dt.strftime("%d-%b-%Y %H:%M")


def safe_read_file(filepath: Path) -> str:
    """Safely read a file with encoding fallback."""
    encodings = ['utf-8', 'latin-1', 'cp1252']
    for enc in encodings:
        try:
            return filepath.read_text(encoding=enc)
        except (UnicodeDecodeError, Exception):
            continue
    return ""
