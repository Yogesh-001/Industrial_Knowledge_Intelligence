"""
Compliance Intelligence Engine — Regulatory Gap Analysis & Monitoring

Maps regulatory requirements (Factory Act, OISD, PESO) against 
current procedures, inspection records, and equipment states.
Identifies compliance gaps and generates evidence packages.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from config import get_llm_client, REGULATIONS_DIR
from core.knowledge_graph import KnowledgeGraph
from core.vector_store import VectorStore

logger = logging.getLogger(__name__)


COMPLIANCE_SYSTEM_PROMPT = """You are a Regulatory Compliance Intelligence Agent specializing in Indian industrial safety regulations.

You have expertise in:
- The Factories Act, 1948 (and OSH Code 2020)
- OISD Standards (Oil Industry Safety Directorate)  
- PESO Regulations (Petroleum and Explosives Safety Organization)
- Environmental norms and quality standards
- Indian Boiler Regulations, 1950
- ASME, API, and ISO standards

Your job is to:
1. Analyze compliance gaps against specific regulatory requirements
2. Generate compliance evidence packages
3. Identify upcoming deadlines and expiring certifications
4. Recommend corrective actions for non-compliance
5. Provide regulatory interpretation in practical context

Always cite specific sections/clauses of regulations."""

GAP_ANALYSIS_PROMPT = """Perform a compliance gap analysis based on the following:

REGULATION:
{regulation}

PLANT EVIDENCE (from documents):
{evidence}

KNOWLEDGE GRAPH CONTEXT:
{graph_context}

For each regulatory requirement, assess:
1. **Status**: COMPLIANT / PARTIAL / NON-COMPLIANT / INSUFFICIENT DATA
2. **Evidence Found**: What documentation supports compliance
3. **Gaps Identified**: What's missing or inadequate
4. **Risk Level**: CRITICAL / HIGH / MEDIUM / LOW
5. **Recommended Action**: What needs to be done

Be thorough and specific. Reference document sources."""


class ComplianceEngine:
    """
    Regulatory compliance intelligence engine for Indian industrial regulations.
    
    Loads regulatory requirements from structured JSON files and analyzes
    plant documentation for compliance gaps.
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
        self.regulations: Dict[str, Any] = {}
        self._load_regulations()
    
    def _load_regulations(self):
        """Load regulatory requirements from JSON files."""
        reg_dir = Path(REGULATIONS_DIR)
        
        if not reg_dir.exists():
            logger.warning(f"Regulations directory not found: {reg_dir}")
            return
        
        for json_file in reg_dir.glob("*.json"):
            try:
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                reg_id = data.get("regulation_id") or json_file.stem
                self.regulations[reg_id] = data
                logger.info(f"Loaded regulation: {reg_id}")
                
            except Exception as e:
                logger.error(f"Error loading {json_file}: {e}")
        
        # Handle OISD which has nested standards
        for reg_id, reg_data in list(self.regulations.items()):
            if "standards" in reg_data:
                for std in reg_data["standards"]:
                    std_id = std.get("standard_id", "")
                    self.regulations[std_id] = std
        
        logger.info(f"Loaded {len(self.regulations)} regulations/standards")
    
    def run_gap_analysis(self, regulation_id: str = None) -> Dict[str, Any]:
        """
        Run compliance gap analysis against a specific regulation or all regulations.
        
        Args:
            regulation_id: Specific regulation to check, or None for all
            
        Returns:
            Dict with gap analysis results, scores, and recommendations
        """
        if regulation_id and regulation_id in self.regulations:
            regs_to_check = {regulation_id: self.regulations[regulation_id]}
        else:
            regs_to_check = self.regulations
        
        results = {}
        overall_score = 0
        total_requirements = 0
        
        for reg_id, reg_data in regs_to_check.items():
            # Get requirements
            requirements = reg_data.get("requirements", reg_data.get("key_provisions", []))
            
            if not requirements:
                continue
            
            # Search for evidence in vector store
            reg_title = reg_data.get("title", reg_id)
            evidence_results = self.vs.search(
                f"{reg_title} compliance inspection safety {reg_id}",
                top_k=5,
            )
            
            evidence_text = "\n\n".join([
                f"[{r['source_file']}]: {r['text']}" for r in evidence_results
            ]) if evidence_results else "No documentary evidence found."
            
            # Get graph context
            graph_context = self.kg.get_context_for_query(f"{reg_id} compliance")
            
            # Build regulation text
            reg_text = f"Regulation: {reg_title} ({reg_id})\n\nRequirements:\n"
            for req in requirements:
                section = req.get("section", req.get("clause", req.get("rule", "")))
                title = req.get("title", "")
                requirement = req.get("requirement", "")
                check = req.get("compliance_check", "")
                freq = req.get("frequency", "")
                severity = req.get("severity", "MEDIUM")
                
                reg_text += f"\n- [{section}] {title}\n"
                reg_text += f"  Requirement: {requirement}\n"
                reg_text += f"  Compliance Check: {check}\n"
                reg_text += f"  Frequency: {freq}\n"
                reg_text += f"  Severity: {severity}\n"
            
            # Run LLM gap analysis
            prompt = GAP_ANALYSIS_PROMPT.format(
                regulation=reg_text,
                evidence=evidence_text,
                graph_context=graph_context or "No knowledge graph context available.",
            )
            
            try:
                analysis = self.llm.generate(
                    prompt=prompt,
                    system_prompt=COMPLIANCE_SYSTEM_PROMPT,
                    max_tokens=2000,
                    temperature=0.1,
                )
            except Exception as e:
                analysis = f"Error performing gap analysis: {str(e)}"
            
            # Calculate simple compliance score
            compliant_count = analysis.lower().count("compliant") - analysis.lower().count("non-compliant")
            non_compliant_count = analysis.lower().count("non-compliant")
            partial_count = analysis.lower().count("partial")
            
            req_count = len(requirements)
            score = max(0, min(100, int(
                ((compliant_count * 1.0 + partial_count * 0.5) / max(req_count, 1)) * 100
            )))
            
            results[reg_id] = {
                "regulation": reg_title,
                "analysis": analysis,
                "compliance_score": score,
                "total_requirements": req_count,
                "evidence_sources": [r["source_file"] for r in evidence_results],
                "severity_summary": self._extract_severity_summary(requirements),
            }
            
            overall_score += score
            total_requirements += req_count
        
        avg_score = int(overall_score / max(len(results), 1))
        
        return {
            "overall_compliance_score": avg_score,
            "regulations_checked": len(results),
            "total_requirements_checked": total_requirements,
            "results": results,
            "analyzed_at": datetime.now().isoformat(),
        }
    
    def get_compliance_summary(self) -> Dict[str, Any]:
        """Get a quick compliance summary without running full analysis."""
        summary = {
            "regulations_loaded": len(self.regulations),
            "regulation_list": [],
        }
        
        for reg_id, reg_data in self.regulations.items():
            requirements = reg_data.get("requirements", reg_data.get("key_provisions", []))
            
            critical = sum(1 for r in requirements if r.get("severity") == "CRITICAL")
            high = sum(1 for r in requirements if r.get("severity") == "HIGH")
            medium = sum(1 for r in requirements if r.get("severity") == "MEDIUM")
            
            summary["regulation_list"].append({
                "id": reg_id,
                "title": reg_data.get("title", reg_id),
                "total_requirements": len(requirements),
                "critical_requirements": critical,
                "high_requirements": high,
                "medium_requirements": medium,
            })
        
        return summary
    
    def check_single_requirement(
        self, regulation_id: str, requirement_section: str
    ) -> Dict[str, Any]:
        """Check compliance for a single specific requirement."""
        reg = self.regulations.get(regulation_id)
        if not reg:
            return {"error": f"Regulation {regulation_id} not found"}
        
        requirements = reg.get("requirements", reg.get("key_provisions", []))
        target_req = None
        
        for req in requirements:
            section = req.get("section", req.get("clause", req.get("rule", "")))
            if section == requirement_section:
                target_req = req
                break
        
        if not target_req:
            return {"error": f"Requirement {requirement_section} not found in {regulation_id}"}
        
        # Search for specific evidence
        evidence = self.vs.search(
            f"{target_req['title']} {target_req['requirement']}",
            top_k=3,
        )
        
        return {
            "regulation": regulation_id,
            "section": requirement_section,
            "requirement": target_req,
            "evidence_found": [r["source_file"] for r in evidence],
            "evidence_text": [r["text"][:200] for r in evidence],
        }
    
    def _extract_severity_summary(self, requirements: List[Dict]) -> Dict[str, int]:
        """Count requirements by severity level."""
        summary = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for req in requirements:
            sev = req.get("severity", "MEDIUM").upper()
            if sev in summary:
                summary[sev] += 1
        return summary
