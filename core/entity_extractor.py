"""
Entity Extractor — LLM-powered Industrial Entity & Relationship Extraction

Extracts structured entities (equipment, personnel, failure modes, etc.)
and relationships from industrial documents using LLM inference.
"""

import json
import logging
import re
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field

from config import get_llm_client, ENTITY_TYPES, RELATIONSHIP_TYPES
from utils.helpers import extract_json_from_response

logger = logging.getLogger(__name__)


@dataclass
class ExtractedEntity:
    """A single extracted entity."""
    name: str
    entity_type: str
    confidence: float = 0.0
    properties: Dict[str, Any] = field(default_factory=dict)
    source_doc: str = ""
    source_chunk: str = ""


@dataclass 
class ExtractedRelationship:
    """A relationship between two entities (SPO triple)."""
    subject: str
    predicate: str
    object: str
    confidence: float = 0.0
    source_doc: str = ""


@dataclass
class ExtractionResult:
    """Complete extraction result from a document."""
    entities: List[ExtractedEntity] = field(default_factory=list)
    relationships: List[ExtractedRelationship] = field(default_factory=list)
    doc_id: str = ""
    source_file: str = ""


# ──────────────────────────────────────────────────────────────────────
# Extraction Prompts
# ──────────────────────────────────────────────────────────────────────
ENTITY_EXTRACTION_PROMPT = """You are an industrial engineering AI specialist. Extract all entities and relationships from the following industrial document text.

ENTITY TYPES TO EXTRACT:
- Equipment: Tagged equipment (e.g., PV-101, HX-205, BLR-401, C-301A). Include tag, type, manufacturer, model, location.
- Component: Sub-parts of equipment (bearings, seals, gaskets, valves, impellers)
- FailureMode: Types of failures (vibration, leakage, corrosion, overheating, misalignment)
- MaintenanceAction: Actions taken (replaced, repaired, aligned, tested, calibrated, inspected)
- Procedure: Referenced SOPs, work instructions (SOP-OP-015, SOP-EM-012)
- Inspection: Inspection activities with results (UT testing, hydrostatic test, NDT)
- Regulation: Referenced standards/regulations (OISD-105, PESO, Factory Act, ISO 10816)
- Personnel: Named individuals with roles (Rajesh Kumar — Technician)
- Location: Physical locations (Unit-3, Boiler House, Crude Distillation Area)
- Incident: Incident references (INC-2024-011, near miss, emergency)
- ProcessParameter: Measured values (temperature 85°C, pressure 68 bar, vibration 12.4 mm/s)
- Material: Materials mentioned (SS316, SA-387 Gr 22, graphite, Mobilgrease XHP 222)

RELATIONSHIP TYPES:
- has_component: Equipment → Component
- experienced_failure: Equipment → FailureMode
- maintained_by: Equipment → Personnel
- governed_by: Equipment/Procedure → Regulation
- located_at: Equipment → Location
- caused_by: FailureMode → root cause
- resolved_by: FailureMode → MaintenanceAction
- inspected_on: Equipment → Inspection (include date)
- operates_at: Equipment → ProcessParameter
- part_of: Component → Equipment
- related_to: any related entities
- requires_action: Inspection finding → MaintenanceAction
- complies_with: Equipment → Regulation

OUTPUT FORMAT (JSON):
{{
  "entities": [
    {{"name": "PV-101", "type": "Equipment", "confidence": 0.95, "properties": {{"equipment_type": "Centrifugal Pump", "manufacturer": "Kirloskar", "location": "Unit-3"}}}}
  ],
  "relationships": [
    {{"subject": "PV-101", "predicate": "experienced_failure", "object": "Bearing Wear", "confidence": 0.9}}
  ]
}}

DOCUMENT TEXT:
{text}

Extract ALL entities and relationships. Be thorough. Return ONLY valid JSON."""


BATCH_EXTRACTION_PROMPT = """You are an industrial engineering AI. Extract the key entities from this document chunk.

Focus on: Equipment tags, failure modes, maintenance actions, personnel names, dates, and regulatory references.

TEXT:
{text}

Return JSON with "entities" (list of {{"name": str, "type": str, "confidence": float}}) and "relationships" (list of {{"subject": str, "predicate": str, "object": str}}).
Return ONLY valid JSON, no other text."""


class EntityExtractor:
    """
    LLM-powered entity and relationship extractor for industrial documents.
    
    Uses structured prompting to extract industrial ontology entities
    and SPO relationship triples from document text.
    """
    
    def __init__(self, provider: Optional[str] = None):
        self.llm = get_llm_client(provider)
        
        # Regex patterns for rule-based extraction (fast, no LLM needed)
        self._equipment_pattern = re.compile(
            r'\b([A-Z]{1,4}[-/]?\d{2,5}[A-Z]?)\b'  # Matches PV-101, HX-205, BLR-401, C-301A
        )
        self._date_pattern = re.compile(
            r'\b(\d{1,2}[-/]\w{3}[-/]\d{4}|\d{1,2}[-/]\d{1,2}[-/]\d{4})\b'
        )
        self._work_order_pattern = re.compile(
            r'\b(MWO[-/]\d{4}[-/]\d{3,5})\b'
        )
        self._incident_pattern = re.compile(
            r'\b(INC[-/]\d{4}[-/]\d{3,5})\b'
        )
        self._sop_pattern = re.compile(
            r'\b(SOP[-/]\w{2,5}[-/]\d{2,5})\b'
        )
        self._regulation_pattern = re.compile(
            r'\b(OISD[-/]\d{2,4}|PESO|Factory\s*Act|IS[:\s]*\d{3,5}|ASME|ISO\s*\d{3,6}|API[-/]?\d{3})\b',
            re.IGNORECASE
        )
    
    def extract_from_text(self, text: str, source_file: str = "", use_llm: bool = True) -> ExtractionResult:
        """
        Extract entities and relationships from text.
        
        Combines rule-based extraction (fast, reliable) with 
        LLM-based extraction (contextual, relationship-aware).
        
        Args:
            text: Document text to extract from
            source_file: Source filename for tracking
            use_llm: Whether to use LLM for deep extraction
            
        Returns:
            ExtractionResult with entities and relationships
        """
        result = ExtractionResult(source_file=source_file)
        
        # Phase 1: Rule-based extraction (always runs, very fast)
        rule_entities = self._rule_based_extraction(text, source_file)
        result.entities.extend(rule_entities)
        
        # Phase 2: LLM-based extraction (deeper, contextual)
        if use_llm:
            try:
                llm_result = self._llm_extraction(text, source_file)
                
                # Merge LLM entities (avoid duplicates)
                existing_names = {e.name.upper() for e in result.entities}
                for entity in llm_result.entities:
                    if entity.name.upper() not in existing_names:
                        result.entities.append(entity)
                        existing_names.add(entity.name.upper())
                
                result.relationships.extend(llm_result.relationships)
                
            except Exception as e:
                logger.warning(f"LLM extraction failed, using rule-based only: {e}")
        
        logger.info(
            f"Extracted {len(result.entities)} entities, "
            f"{len(result.relationships)} relationships from {source_file}"
        )
        return result
    
    def extract_from_chunks(
        self, chunks: List[Dict], source_file: str = "", use_llm: bool = True
    ) -> ExtractionResult:
        """
        Extract entities from multiple document chunks.
        
        Processes each chunk and merges results, deduplicating entities.
        """
        combined = ExtractionResult(source_file=source_file)
        seen_entities = set()
        
        for chunk in chunks:
            text = chunk.get("text", "")
            if not text:
                continue
            
            chunk_result = self.extract_from_text(text, source_file, use_llm)
            
            for entity in chunk_result.entities:
                key = (entity.name.upper(), entity.entity_type)
                if key not in seen_entities:
                    entity.source_chunk = chunk.get("chunk_id", "")
                    combined.entities.append(entity)
                    seen_entities.add(key)
            
            combined.relationships.extend(chunk_result.relationships)
        
        return combined
    
    def _rule_based_extraction(self, text: str, source_file: str) -> List[ExtractedEntity]:
        """Fast regex-based entity extraction."""
        entities = []
        
        # Equipment tags
        for match in self._equipment_pattern.finditer(text):
            tag = match.group(1)
            # Filter out false positives (very short or numeric-only matches)
            if len(tag) >= 3 and any(c.isalpha() for c in tag):
                entities.append(ExtractedEntity(
                    name=tag,
                    entity_type="Equipment",
                    confidence=0.8,
                    source_doc=source_file,
                ))
        
        # Work orders
        for match in self._work_order_pattern.finditer(text):
            entities.append(ExtractedEntity(
                name=match.group(1),
                entity_type="MaintenanceAction",
                confidence=0.95,
                source_doc=source_file,
                properties={"reference_type": "work_order"}
            ))
        
        # Incidents
        for match in self._incident_pattern.finditer(text):
            entities.append(ExtractedEntity(
                name=match.group(1),
                entity_type="Incident",
                confidence=0.95,
                source_doc=source_file,
            ))
        
        # SOPs
        for match in self._sop_pattern.finditer(text):
            entities.append(ExtractedEntity(
                name=match.group(1),
                entity_type="Procedure",
                confidence=0.95,
                source_doc=source_file,
            ))
        
        # Regulations
        for match in self._regulation_pattern.finditer(text):
            entities.append(ExtractedEntity(
                name=match.group(1),
                entity_type="Regulation",
                confidence=0.9,
                source_doc=source_file,
            ))
        
        return entities
    
    def _llm_extraction(self, text: str, source_file: str) -> ExtractionResult:
        """LLM-powered deep entity and relationship extraction."""
        result = ExtractionResult(source_file=source_file)
        
        # Truncate text if too long (LLM context limit)
        max_chars = 3000
        if len(text) > max_chars:
            text = text[:max_chars] + "..."
        
        prompt = ENTITY_EXTRACTION_PROMPT.format(text=text)
        
        try:
            response = self.llm.generate(
                prompt=prompt,
                system_prompt="You are an industrial engineering AI that extracts structured data from technical documents. Always return valid JSON.",
                max_tokens=2048,
                temperature=0.1,
            )
            
            # Parse the JSON response
            data = extract_json_from_response(response)
            
            if not data:
                logger.warning("Could not parse JSON from LLM response")
                return result
            
            # Process entities
            for ent in data.get("entities", []):
                entity = ExtractedEntity(
                    name=ent.get("name", ""),
                    entity_type=ent.get("type", "Unknown"),
                    confidence=float(ent.get("confidence", 0.7)),
                    properties=ent.get("properties", {}),
                    source_doc=source_file,
                )
                if entity.name:
                    result.entities.append(entity)
            
            # Process relationships
            for rel in data.get("relationships", []):
                relationship = ExtractedRelationship(
                    subject=rel.get("subject", ""),
                    predicate=rel.get("predicate", "related_to"),
                    object=rel.get("object", ""),
                    confidence=float(rel.get("confidence", 0.7)),
                    source_doc=source_file,
                )
                if relationship.subject and relationship.object:
                    result.relationships.append(relationship)
            
            logger.info(
                f"LLM extracted {len(result.entities)} entities, "
                f"{len(result.relationships)} relationships"
            )
            
        except Exception as e:
            logger.error(f"LLM extraction error: {e}")
        
        return result
