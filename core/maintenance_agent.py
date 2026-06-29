"""
Maintenance Intelligence Agent — Equipment Health & RCA Generator

Lightweight agentic AI that analyzes maintenance history, failure patterns,
and equipment data to provide predictive maintenance recommendations 
and Root Cause Analysis support.
"""

import logging
import json
from typing import List, Dict, Any, Optional
from datetime import datetime

from config import get_llm_client
from core.knowledge_graph import KnowledgeGraph
from core.vector_store import VectorStore

logger = logging.getLogger(__name__)


RCA_SYSTEM_PROMPT = """You are a Maintenance Intelligence Agent — an expert AI specializing in industrial equipment Root Cause Analysis (RCA), predictive maintenance, and failure pattern recognition.

You have access to:
- Equipment maintenance history from work orders
- Inspection reports and NDT findings
- Equipment manuals and manufacturer specifications
- Incident reports and near-miss records
- Knowledge graph of equipment relationships

Your job is to:
1. Analyze equipment failure patterns
2. Generate structured RCA reports
3. Recommend preventive actions
4. Identify systemic issues across equipment fleets
5. Prioritize maintenance activities by risk

Always use data-driven analysis. Reference specific work orders, dates, and measurements."""

RCA_GENERATION_PROMPT = """Generate a structured Root Cause Analysis (RCA) report for the following equipment issue.

EQUIPMENT INFORMATION:
{equipment_info}

MAINTENANCE HISTORY (from Knowledge Graph):
{maintenance_history}

RELEVANT DOCUMENT CONTEXT:
{document_context}

Generate a comprehensive RCA report with:
1. **Problem Statement**: Clear description of the issue
2. **Timeline of Events**: Chronological sequence
3. **Root Cause Analysis**: Using 5-Why or Fishbone methodology
4. **Contributing Factors**: Secondary causes
5. **Corrective Actions**: Immediate and long-term
6. **Preventive Recommendations**: To avoid recurrence
7. **Risk Assessment**: Severity and likelihood if unaddressed

Use specific data points and cite source documents."""

HEALTH_ASSESSMENT_PROMPT = """Based on the following equipment data, provide a health assessment.

EQUIPMENT: {equipment_tag}
MAINTENANCE HISTORY:
{history}

RELEVANT CONTEXT:
{context}

Provide:
1. Overall Health Score (0-100)
2. Key Risk Factors
3. Recommended Actions (prioritized)
4. Estimated Time to Next Failure (if applicable)
5. Comparison with similar equipment

Return your response in a structured format."""

MAINTENANCE_PRIORITY_PROMPT = """Based on the following equipment fleet data, prioritize maintenance activities.

EQUIPMENT STATUS:
{equipment_data}

Rank each equipment by maintenance priority considering:
- Safety criticality
- Current health status
- Time since last maintenance
- Failure probability
- Production impact

Return a prioritized list with justifications."""


class MaintenanceAgent:
    """
    Maintenance Intelligence Agent for equipment health monitoring,
    Root Cause Analysis, and predictive maintenance recommendations.
    """
    
    def __init__(
        self,
        knowledge_graph: KnowledgeGraph = None,
        vector_store: VectorStore = None,
        provider: Optional[str] = None,
    ):
        self.kg = knowledge_graph or KnowledgeGraph()
        self.vs = vector_store or VectorStore()
        self.llm = get_llm_client(provider)
    
    def generate_rca(self, equipment_tag: str, issue_description: str = "") -> Dict[str, Any]:
        """
        Generate a Root Cause Analysis report for an equipment issue.
        
        Args:
            equipment_tag: Equipment tag (e.g., PV-101)
            issue_description: Optional description of the current issue
            
        Returns:
            Dict with RCA report, recommendations, and metadata
        """
        # Gather equipment info from knowledge graph
        equipment_info = self.kg.query_entity(equipment_tag)
        equipment_info_str = json.dumps(equipment_info, indent=2, default=str) if equipment_info else f"Equipment: {equipment_tag}"
        
        # Get maintenance history
        history = self.kg.get_equipment_maintenance_history(equipment_tag)
        history_str = json.dumps(history, indent=2, default=str) if history else "No maintenance history available"
        
        # Get failure modes
        failures = self.kg.get_equipment_failures(equipment_tag)
        if failures:
            history_str += f"\n\nKnown Failure Modes:\n{json.dumps(failures, indent=2, default=str)}"
        
        # Search vector store for relevant documents
        search_query = f"{equipment_tag} failure maintenance root cause {issue_description}"
        relevant_docs = self.vs.search(search_query, top_k=5)
        doc_context = "\n\n".join([
            f"[{r['source_file']}]: {r['text']}" for r in relevant_docs
        ]) if relevant_docs else "No additional document context available."
        
        # Generate RCA
        prompt = RCA_GENERATION_PROMPT.format(
            equipment_info=equipment_info_str,
            maintenance_history=history_str,
            document_context=doc_context,
        )
        
        if issue_description:
            prompt += f"\n\nCurrent Issue: {issue_description}"
        
        try:
            rca_report = self.llm.generate(
                prompt=prompt,
                system_prompt=RCA_SYSTEM_PROMPT,
                max_tokens=2000,
                temperature=0.2,
            )
        except Exception as e:
            logger.error(f"RCA generation error: {e}")
            rca_report = f"Error generating RCA: {str(e)}"
        
        return {
            "equipment_tag": equipment_tag,
            "rca_report": rca_report,
            "sources_used": [r["source_file"] for r in relevant_docs],
            "failure_modes": failures,
            "maintenance_history": history,
            "generated_at": datetime.now().isoformat(),
        }
    
    def assess_equipment_health(self, equipment_tag: str) -> Dict[str, Any]:
        """
        Generate a health assessment for an equipment.
        
        Args:
            equipment_tag: Equipment tag to assess
            
        Returns:
            Dict with health score, risks, and recommendations
        """
        # Gather data
        entity_info = self.kg.query_entity(equipment_tag)
        history = self.kg.get_equipment_maintenance_history(equipment_tag)
        failures = self.kg.get_equipment_failures(equipment_tag)
        
        history_str = ""
        if entity_info:
            history_str += f"Entity Info: {json.dumps(entity_info, indent=2, default=str)}\n"
        if history:
            history_str += f"Maintenance History: {json.dumps(history, indent=2, default=str)}\n"
        if failures:
            history_str += f"Failure Modes: {json.dumps(failures, indent=2, default=str)}\n"
        
        if not history_str:
            history_str = "Limited data available for this equipment."
        
        # Search for relevant context
        relevant_docs = self.vs.search(f"{equipment_tag} condition health status", top_k=3)
        context = "\n".join([f"[{r['source_file']}]: {r['text']}" for r in relevant_docs])
        
        prompt = HEALTH_ASSESSMENT_PROMPT.format(
            equipment_tag=equipment_tag,
            history=history_str,
            context=context or "No additional context.",
        )
        
        try:
            assessment = self.llm.generate(
                prompt=prompt,
                system_prompt=RCA_SYSTEM_PROMPT,
                max_tokens=1000,
                temperature=0.2,
            )
        except Exception as e:
            assessment = f"Error generating assessment: {str(e)}"
        
        return {
            "equipment_tag": equipment_tag,
            "assessment": assessment,
            "failure_count": len(failures),
            "maintenance_actions": len(history),
            "data_sources": [r["source_file"] for r in relevant_docs],
            "assessed_at": datetime.now().isoformat(),
        }
    
    def get_maintenance_priorities(self) -> Dict[str, Any]:
        """
        Analyze all equipment and return prioritized maintenance list.
        
        Returns:
            Dict with priority-ranked equipment and recommendations
        """
        # Get all equipment from knowledge graph
        equipment_list = self.kg.get_entities_by_type("Equipment")
        
        if not equipment_list:
            return {
                "priorities": [],
                "message": "No equipment data found in knowledge graph. Please ingest documents first."
            }
        
        # Build equipment summary
        equipment_data = []
        for eq in equipment_list[:15]:  # Limit to prevent context overflow
            failures = self.kg.get_equipment_failures(eq["name"])
            history = self.kg.get_equipment_maintenance_history(eq["name"])
            
            equipment_data.append({
                "tag": eq["name"],
                "type": eq.get("properties", {}).get("equipment_type", "Unknown"),
                "failure_count": len(failures),
                "maintenance_count": len(history),
                "connections": eq.get("connections", 0),
            })
        
        equipment_str = json.dumps(equipment_data, indent=2)
        
        prompt = MAINTENANCE_PRIORITY_PROMPT.format(equipment_data=equipment_str)
        
        try:
            priorities = self.llm.generate(
                prompt=prompt,
                system_prompt=RCA_SYSTEM_PROMPT,
                max_tokens=1500,
                temperature=0.2,
            )
        except Exception as e:
            priorities = f"Error generating priorities: {str(e)}"
        
        return {
            "priorities_report": priorities,
            "equipment_analyzed": len(equipment_data),
            "generated_at": datetime.now().isoformat(),
        }
