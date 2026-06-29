"""
Document Processor — Multi-format Industrial Document Ingestion Engine

Handles: PDF, TXT, MD, CSV, DOCX, and images (via OCR fallback)
Extracts text, tables, and metadata from industrial documents.
"""

import os
import re
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime

from utils.helpers import clean_text, chunk_text, generate_doc_id, safe_read_file
from config import settings, DOCUMENT_TYPES

logger = logging.getLogger(__name__)


@dataclass
class ProcessedDocument:
    """Represents a processed document with metadata."""
    doc_id: str
    filename: str
    filepath: str
    doc_type: str
    content: str
    chunks: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    tables: List[str] = field(default_factory=list)
    processed_at: str = ""
    
    def __post_init__(self):
        if not self.processed_at:
            self.processed_at = datetime.now().isoformat()


class DocumentProcessor:
    """
    Multi-format document ingestion engine for industrial documents.
    
    Supports PDF (text + table extraction), TXT, MD, CSV, DOCX,
    with OCR fallback for scanned documents.
    """
    
    SUPPORTED_EXTENSIONS = {'.pdf', '.txt', '.md', '.csv', '.docx', '.doc', '.png', '.jpg', '.jpeg', '.tiff'}
    
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or settings.chunk_size
        self.chunk_overlap = chunk_overlap or settings.chunk_overlap
    
    def process_file(self, filepath: str) -> Optional[ProcessedDocument]:
        """
        Process a single file and return a ProcessedDocument.
        
        Args:
            filepath: Path to the document file
            
        Returns:
            ProcessedDocument or None if processing fails
        """
        filepath = Path(filepath)
        
        if not filepath.exists():
            logger.error(f"File not found: {filepath}")
            return None
        
        ext = filepath.suffix.lower()
        if ext not in self.SUPPORTED_EXTENSIONS:
            logger.warning(f"Unsupported file type: {ext} ({filepath.name})")
            return None
        
        logger.info(f"Processing: {filepath.name} ({ext})")
        
        try:
            # Extract content based on file type
            if ext == '.pdf':
                content, tables = self._process_pdf(filepath)
            elif ext in ('.txt', '.md'):
                content = safe_read_file(filepath)
                tables = []
            elif ext == '.csv':
                content, tables = self._process_csv(filepath)
            elif ext in ('.docx', '.doc'):
                content = self._process_docx(filepath)
                tables = []
            elif ext in ('.png', '.jpg', '.jpeg', '.tiff'):
                content = self._process_image(filepath)
                tables = []
            else:
                content = safe_read_file(filepath)
                tables = []
            
            if not content or len(content.strip()) < 10:
                logger.warning(f"No meaningful content extracted from {filepath.name}")
                return None
            
            # Clean the text
            content = clean_text(content)
            
            # Detect document type
            doc_type = self._classify_document(content, filepath.name)
            
            # Chunk the content
            chunks = chunk_text(content, self.chunk_size, self.chunk_overlap)
            
            # Add metadata to each chunk
            for chunk in chunks:
                chunk["source_file"] = filepath.name
                chunk["doc_type"] = doc_type
                chunk["chunk_id"] = f"{generate_doc_id(content, str(filepath))}_{chunk['chunk_index']}"
            
            # Build processed document
            doc = ProcessedDocument(
                doc_id=generate_doc_id(content, str(filepath)),
                filename=filepath.name,
                filepath=str(filepath),
                doc_type=doc_type,
                content=content,
                chunks=chunks,
                tables=tables,
                metadata={
                    "file_size": filepath.stat().st_size,
                    "extension": ext,
                    "num_chunks": len(chunks),
                    "content_length": len(content),
                    "has_tables": len(tables) > 0,
                }
            )
            
            logger.info(
                f"✓ Processed {filepath.name}: {len(chunks)} chunks, "
                f"type={doc_type}, {len(content)} chars"
            )
            return doc
            
        except Exception as e:
            logger.error(f"Error processing {filepath.name}: {e}")
            return None
    
    def process_directory(self, dir_path: str) -> List[ProcessedDocument]:
        """
        Process all supported documents in a directory (recursive).
        
        Args:
            dir_path: Path to directory containing documents
            
        Returns:
            List of ProcessedDocument objects
        """
        dir_path = Path(dir_path)
        if not dir_path.is_dir():
            logger.error(f"Not a directory: {dir_path}")
            return []
        
        documents = []
        files = list(dir_path.rglob("*"))
        supported_files = [f for f in files if f.suffix.lower() in self.SUPPORTED_EXTENSIONS]
        
        logger.info(f"Found {len(supported_files)} supported files in {dir_path}")
        
        for filepath in supported_files:
            doc = self.process_file(str(filepath))
            if doc:
                documents.append(doc)
        
        logger.info(f"Successfully processed {len(documents)}/{len(supported_files)} files")
        return documents
    
    def _process_pdf(self, filepath: Path) -> Tuple[str, List[str]]:
        """Extract text and tables from PDF using PyMuPDF + pdfplumber."""
        text_parts = []
        tables = []
        
        # Try PyMuPDF first (fast, handles digital PDFs well)
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(str(filepath))
            for page_num, page in enumerate(doc):
                page_text = page.get_text()
                if page_text.strip():
                    text_parts.append(f"[Page {page_num + 1}]\n{page_text}")
            doc.close()
        except ImportError:
            logger.warning("PyMuPDF not available, trying pdfplumber")
        except Exception as e:
            logger.warning(f"PyMuPDF error: {e}")
        
        # Try pdfplumber for tables
        try:
            import pdfplumber
            with pdfplumber.open(str(filepath)) as pdf:
                for page in pdf.pages:
                    # Extract tables
                    page_tables = page.extract_tables()
                    for table in page_tables:
                        table_text = self._format_table(table)
                        if table_text:
                            tables.append(table_text)
                    
                    # If PyMuPDF didn't get text, use pdfplumber
                    if not text_parts:
                        page_text = page.extract_text()
                        if page_text:
                            text_parts.append(page_text)
        except ImportError:
            logger.warning("pdfplumber not available")
        except Exception as e:
            logger.warning(f"pdfplumber error: {e}")
        
        # If still no text, try OCR
        if not text_parts:
            text_parts.append(self._ocr_pdf(filepath))
        
        content = "\n\n".join(text_parts)
        
        # Append table data to content
        if tables:
            content += "\n\n[EXTRACTED TABLES]\n" + "\n\n".join(tables)
        
        return content, tables
    
    def _process_csv(self, filepath: Path) -> Tuple[str, List[str]]:
        """Process CSV files into readable text."""
        try:
            import pandas as pd
            df = pd.read_csv(filepath)
            
            # Create a text summary
            content = f"CSV Data: {filepath.name}\n"
            content += f"Columns: {', '.join(df.columns.tolist())}\n"
            content += f"Rows: {len(df)}\n\n"
            content += df.to_string(index=False)
            
            tables = [df.to_string(index=False)]
            return content, tables
        except Exception as e:
            logger.warning(f"CSV processing error: {e}")
            return safe_read_file(filepath), []
    
    def _process_docx(self, filepath: Path) -> str:
        """Extract text from DOCX files."""
        try:
            from docx import Document
            doc = Document(str(filepath))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n\n".join(paragraphs)
        except ImportError:
            logger.warning("python-docx not available")
            return ""
        except Exception as e:
            logger.warning(f"DOCX processing error: {e}")
            return ""
    
    def _process_image(self, filepath: Path) -> str:
        """Extract text from images using OCR."""
        try:
            import pytesseract
            from PIL import Image
            
            image = Image.open(str(filepath))
            text = pytesseract.image_to_string(image)
            return text
        except ImportError:
            logger.warning("pytesseract/PIL not available for OCR")
            return ""
        except Exception as e:
            logger.warning(f"OCR error: {e}")
            return ""
    
    def _ocr_pdf(self, filepath: Path) -> str:
        """OCR fallback for scanned PDFs."""
        try:
            import fitz
            import pytesseract
            from PIL import Image
            import io
            
            doc = fitz.open(str(filepath))
            text_parts = []
            
            for page in doc:
                # Render page as image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img = Image.open(io.BytesIO(pix.tobytes()))
                
                # OCR the image
                text = pytesseract.image_to_string(img)
                if text.strip():
                    text_parts.append(text)
            
            doc.close()
            return "\n\n".join(text_parts)
        except Exception as e:
            logger.warning(f"OCR PDF fallback error: {e}")
            return ""
    
    def _format_table(self, table: List[List]) -> str:
        """Format an extracted table as readable text."""
        if not table:
            return ""
        
        rows = []
        for row in table:
            clean_row = [str(cell).strip() if cell else "" for cell in row]
            rows.append(" | ".join(clean_row))
        
        return "\n".join(rows)
    
    def _classify_document(self, content: str, filename: str) -> str:
        """
        Classify document type based on content and filename patterns.
        
        Returns one of the DOCUMENT_TYPES.
        """
        content_lower = content.lower()
        filename_lower = filename.lower()
        
        # Pattern matching for document classification
        patterns = {
            "maintenance_record": [
                r"work\s*order", r"maintenance\s*record", r"corrective\s*action",
                r"preventive\s*maintenance", r"parts?\s*consumed", r"labour\s*hours",
                r"mwo-\d+", r"repair\s*report"
            ],
            "inspection_report": [
                r"inspection\s*report", r"statutory\s*inspection", r"ndt\s*report",
                r"thickness\s*measurement", r"fitness\s*for\s*service", r"bir-\d+",
                r"pvi-\d+", r"hydrostatic\s*test"
            ],
            "operating_procedure": [
                r"standard\s*operating\s*procedure", r"sop-", r"startup\s*procedure",
                r"shutdown\s*procedure", r"operating\s*instruction", r"step\s*\d+.*step\s*\d+",
                r"prerequisites", r"safety\s*precautions"
            ],
            "equipment_manual": [
                r"maintenance\s*manual", r"technical\s*manual", r"troubleshooting\s*guide",
                r"spare\s*parts", r"lubrication\s*specification", r"equipment.*datasheet",
                r"manufacturer", r"model.*serial"
            ],
            "incident_report": [
                r"incident\s*report", r"near\s*miss", r"root\s*cause\s*analysis",
                r"investigation\s*report", r"inc-\d+", r"sequence\s*of\s*events",
                r"lessons?\s*learned", r"corrective\s*actions?\s*taken"
            ],
            "regulatory_document": [
                r"regulation", r"compliance", r"statutory", r"factories?\s*act",
                r"oisd", r"peso", r"environmental\s*norm", r"legal\s*requirement"
            ],
        }
        
        scores = {}
        for doc_type, type_patterns in patterns.items():
            score = sum(
                1 for pattern in type_patterns 
                if re.search(pattern, content_lower) or re.search(pattern, filename_lower)
            )
            scores[doc_type] = score
        
        if scores:
            best_type = max(scores, key=scores.get)
            if scores[best_type] > 0:
                return best_type
        
        return "general_document"
