"""
Knowledge Graph — Industrial Ontology Graph Builder & Query Engine

Builds and manages a directed knowledge graph using NetworkX,
with industrial ontology types (Equipment, FailureMode, etc.)
and interactive PyVis visualization.
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Tuple
from collections import Counter

import networkx as nx

from config import ENTITY_TYPES, RELATIONSHIP_TYPES, GRAPH_DB_DIR
from core.entity_extractor import ExtractionResult, ExtractedEntity, ExtractedRelationship

logger = logging.getLogger(__name__)

# Node colors by entity type (for visualization)
ENTITY_COLORS = {
    "Equipment": "#3b82f6",       # Blue
    "Component": "#6366f1",       # Indigo
    "FailureMode": "#ef4444",     # Red
    "MaintenanceAction": "#10b981",# Emerald
    "Procedure": "#8b5cf6",       # Violet
    "Inspection": "#06b6d4",      # Cyan
    "Regulation": "#f59e0b",      # Amber
    "Personnel": "#ec4899",       # Pink
    "Location": "#84cc16",        # Lime
    "Incident": "#f97316",        # Orange
    "ProcessParameter": "#14b8a6",# Teal
    "Material": "#a855f7",        # Purple
    "SafetyDevice": "#eab308",    # Yellow
    "Unknown": "#6b7280",         # Gray
}

ENTITY_SIZES = {
    "Equipment": 35,
    "Component": 20,
    "FailureMode": 28,
    "MaintenanceAction": 22,
    "Procedure": 25,
    "Inspection": 22,
    "Regulation": 30,
    "Personnel": 22,
    "Location": 25,
    "Incident": 30,
    "ProcessParameter": 18,
    "Material": 18,
    "SafetyDevice": 22,
    "Unknown": 15,
}


class KnowledgeGraph:
    """
    Industrial Knowledge Graph built on NetworkX.
    
    Manages entities as nodes and relationships as directed edges,
    with full industrial ontology support and interactive visualization.
    """
    
    def __init__(self):
        self.graph = nx.DiGraph()
        self._entity_index: Dict[str, Dict] = {}  # name -> node data
        self._source_docs: Set[str] = set()
    
    def add_extraction_result(self, result: ExtractionResult):
        """
        Add entities and relationships from an ExtractionResult to the graph.
        
        Args:
            result: ExtractionResult from entity extractor
        """
        if result.source_file:
            self._source_docs.add(result.source_file)
        
        # Add entities as nodes
        for entity in result.entities:
            self._add_entity_node(entity)
        
        # Add relationships as edges
        for rel in result.relationships:
            self._add_relationship_edge(rel)
        
        logger.info(
            f"Graph updated: {self.graph.number_of_nodes()} nodes, "
            f"{self.graph.number_of_edges()} edges"
        )
    
    def _add_entity_node(self, entity: ExtractedEntity):
        """Add or update an entity node in the graph."""
        node_id = entity.name.strip()
        
        if self.graph.has_node(node_id):
            # Update existing node — merge properties
            existing = self.graph.nodes[node_id]
            if entity.confidence > existing.get("confidence", 0):
                existing["confidence"] = entity.confidence
            
            # Add source docs
            sources = existing.get("source_docs", [])
            if entity.source_doc and entity.source_doc not in sources:
                sources.append(entity.source_doc)
                existing["source_docs"] = sources
            
            # Merge properties
            props = existing.get("properties", {})
            props.update(entity.properties)
            existing["properties"] = props
        else:
            # Create new node
            self.graph.add_node(
                node_id,
                entity_type=entity.entity_type,
                confidence=entity.confidence,
                properties=entity.properties,
                source_docs=[entity.source_doc] if entity.source_doc else [],
                color=ENTITY_COLORS.get(entity.entity_type, ENTITY_COLORS["Unknown"]),
                size=ENTITY_SIZES.get(entity.entity_type, 15),
            )
            self._entity_index[node_id.upper()] = {
                "name": node_id,
                "type": entity.entity_type,
            }
    
    def _add_relationship_edge(self, rel: ExtractedRelationship):
        """Add a relationship edge to the graph."""
        subject = rel.subject.strip()
        obj = rel.object.strip()
        
        # Ensure both nodes exist
        if not self.graph.has_node(subject):
            self.graph.add_node(
                subject,
                entity_type="Unknown",
                confidence=0.5,
                properties={},
                source_docs=[rel.source_doc] if rel.source_doc else [],
                color=ENTITY_COLORS["Unknown"],
                size=15,
            )
        
        if not self.graph.has_node(obj):
            self.graph.add_node(
                obj,
                entity_type="Unknown",
                confidence=0.5,
                properties={},
                source_docs=[rel.source_doc] if rel.source_doc else [],
                color=ENTITY_COLORS["Unknown"],
                size=15,
            )
        
        # Add edge
        self.graph.add_edge(
            subject, obj,
            relationship=rel.predicate,
            confidence=rel.confidence,
            source_doc=rel.source_doc,
        )
    
    def query_entity(self, entity_name: str) -> Optional[Dict[str, Any]]:
        """
        Query all information about an entity.
        
        Returns node data, neighbors, and connected subgraph info.
        """
        # Try exact match first
        if not self.graph.has_node(entity_name):
            # Try case-insensitive lookup
            for node in self.graph.nodes():
                if node.upper() == entity_name.upper():
                    entity_name = node
                    break
            else:
                return None
        
        node_data = dict(self.graph.nodes[entity_name])
        
        # Get neighbors (both in and out)
        predecessors = [
            {
                "entity": pred,
                "relationship": self.graph.edges[pred, entity_name].get("relationship", "related_to"),
                "type": self.graph.nodes[pred].get("entity_type", "Unknown"),
            }
            for pred in self.graph.predecessors(entity_name)
        ]
        
        successors = [
            {
                "entity": succ,
                "relationship": self.graph.edges[entity_name, succ].get("relationship", "related_to"),
                "type": self.graph.nodes[succ].get("entity_type", "Unknown"),
            }
            for succ in self.graph.successors(entity_name)
        ]
        
        return {
            "name": entity_name,
            "data": node_data,
            "incoming": predecessors,
            "outgoing": successors,
            "total_connections": len(predecessors) + len(successors),
        }
    
    def find_path(self, source: str, target: str) -> Optional[List[str]]:
        """Find shortest path between two entities."""
        try:
            undirected = self.graph.to_undirected()
            return nx.shortest_path(undirected, source, target)
        except (nx.NetworkXNoPath, nx.NodeNotFound):
            return None
    
    def get_entities_by_type(self, entity_type: str) -> List[Dict[str, Any]]:
        """Get all entities of a specific type."""
        entities = []
        for node, data in self.graph.nodes(data=True):
            if data.get("entity_type", "").lower() == entity_type.lower():
                entities.append({
                    "name": node,
                    "type": data.get("entity_type"),
                    "confidence": data.get("confidence", 0),
                    "properties": data.get("properties", {}),
                    "connections": self.graph.degree(node),
                })
        return sorted(entities, key=lambda x: x["connections"], reverse=True)
    
    def get_equipment_failures(self, equipment_tag: str) -> List[Dict]:
        """Get all failure modes associated with an equipment tag."""
        failures = []
        for _, target, data in self.graph.out_edges(equipment_tag, data=True):
            if data.get("relationship") == "experienced_failure":
                target_data = self.graph.nodes.get(target, {})
                failures.append({
                    "failure_mode": target,
                    "type": target_data.get("entity_type"),
                    "source": data.get("source_doc"),
                    "confidence": data.get("confidence"),
                })
        return failures
    
    def get_equipment_maintenance_history(self, equipment_tag: str) -> List[Dict]:
        """Get maintenance history for an equipment."""
        history = []
        for _, target, data in self.graph.out_edges(equipment_tag, data=True):
            rel = data.get("relationship", "")
            if rel in ("maintained_by", "resolved_by", "inspected_on"):
                history.append({
                    "action": target,
                    "relationship": rel,
                    "source": data.get("source_doc"),
                })
        
        # Also check incoming edges
        for source, _, data in self.graph.in_edges(equipment_tag, data=True):
            rel = data.get("relationship", "")
            if rel in ("maintained_by", "resolved_by", "requires_action"):
                history.append({
                    "action": source,
                    "relationship": rel,
                    "source": data.get("source_doc"),
                })
        
        return history
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive graph statistics."""
        type_counts = Counter()
        for _, data in self.graph.nodes(data=True):
            type_counts[data.get("entity_type", "Unknown")] += 1
        
        rel_counts = Counter()
        for _, _, data in self.graph.edges(data=True):
            rel_counts[data.get("relationship", "unknown")] += 1
        
        # Find most connected nodes
        degree_sorted = sorted(
            self.graph.degree(), key=lambda x: x[1], reverse=True
        )[:10]
        
        return {
            "total_nodes": self.graph.number_of_nodes(),
            "total_edges": self.graph.number_of_edges(),
            "entity_type_distribution": dict(type_counts),
            "relationship_type_distribution": dict(rel_counts),
            "source_documents": list(self._source_docs),
            "most_connected_entities": [
                {"name": name, "connections": deg} for name, deg in degree_sorted
            ],
            "graph_density": nx.density(self.graph) if self.graph.number_of_nodes() > 1 else 0,
            "connected_components": nx.number_weakly_connected_components(self.graph)
                if self.graph.number_of_nodes() > 0 else 0,
        }
    
    def get_context_for_query(self, query: str) -> str:
        """
        Get relevant knowledge graph context for a RAG query.
        
        Searches for mentioned entities and returns their graph neighborhood
        as structured context for the LLM.
        """
        context_parts = []
        
        # Find entities mentioned in query
        query_upper = query.upper()
        mentioned_entities = []
        
        for node in self.graph.nodes():
            if node.upper() in query_upper or query_upper in node.upper():
                mentioned_entities.append(node)
        
        # Also check partial matches
        query_words = set(query_upper.split())
        for node in self.graph.nodes():
            node_words = set(node.upper().replace("-", " ").split())
            if node_words & query_words and node not in mentioned_entities:
                mentioned_entities.append(node)
        
        for entity_name in mentioned_entities[:5]:  # Limit to avoid context overflow
            info = self.query_entity(entity_name)
            if info:
                part = f"\n[Knowledge Graph — {entity_name}]\n"
                part += f"Type: {info['data'].get('entity_type', 'Unknown')}\n"
                
                if info['data'].get('properties'):
                    part += f"Properties: {json.dumps(info['data']['properties'])}\n"
                
                if info['outgoing']:
                    for rel in info['outgoing'][:8]:
                        part += f"  → {rel['relationship']} → {rel['entity']} ({rel['type']})\n"
                
                if info['incoming']:
                    for rel in info['incoming'][:8]:
                        part += f"  ← {rel['relationship']} ← {rel['entity']} ({rel['type']})\n"
                
                context_parts.append(part)
        
        return "\n".join(context_parts) if context_parts else ""
    
    def generate_pyvis_html(self, output_path: str = None, filter_types: List[str] = None) -> str:
        """
        Generate interactive PyVis HTML visualization.
        
        Args:
            output_path: Where to save the HTML file
            filter_types: Optional list of entity types to include
            
        Returns:
            Path to generated HTML file
        """
        from pyvis.network import Network
        
        output_path = output_path or str(GRAPH_DB_DIR / "knowledge_graph.html")
        
        net = Network(
            height="700px",
            width="100%",
            bgcolor="#0f172a",
            font_color="#e2e8f0",
            directed=True,
        )
        
        # Physics configuration for better layout
        net.set_options("""
        {
            "nodes": {
                "font": {"size": 14, "face": "Inter, sans-serif"},
                "borderWidth": 2,
                "borderWidthSelected": 4
            },
            "edges": {
                "color": {"color": "#475569", "highlight": "#3b82f6"},
                "font": {"size": 10, "face": "Inter, sans-serif", "color": "#94a3b8"},
                "arrows": {"to": {"enabled": true, "scaleFactor": 0.8}},
                "smooth": {"type": "curvedCW", "roundness": 0.2}
            },
            "physics": {
                "forceAtlas2Based": {
                    "gravitationalConstant": -50,
                    "centralGravity": 0.008,
                    "springLength": 150,
                    "springConstant": 0.08
                },
                "solver": "forceAtlas2Based",
                "stabilization": {"iterations": 150}
            },
            "interaction": {
                "hover": true,
                "tooltipDelay": 100,
                "navigationButtons": true
            }
        }
        """)
        
        # Add nodes
        for node, data in self.graph.nodes(data=True):
            entity_type = data.get("entity_type", "Unknown")
            
            if filter_types and entity_type not in filter_types:
                continue
            
            color = data.get("color", ENTITY_COLORS.get(entity_type, "#6b7280"))
            size = data.get("size", ENTITY_SIZES.get(entity_type, 15))
            
            # Build tooltip
            tooltip = f"<b>{node}</b><br>"
            tooltip += f"Type: {entity_type}<br>"
            tooltip += f"Confidence: {data.get('confidence', 0):.0%}<br>"
            if data.get("properties"):
                for k, v in data["properties"].items():
                    tooltip += f"{k}: {v}<br>"
            if data.get("source_docs"):
                tooltip += f"Sources: {', '.join(data['source_docs'][:3])}"
            
            net.add_node(
                node,
                label=node,
                color=color,
                size=size,
                title=tooltip,
                shape="dot",
            )
        
        # Add edges
        for source, target, data in self.graph.edges(data=True):
            if filter_types:
                s_type = self.graph.nodes.get(source, {}).get("entity_type")
                t_type = self.graph.nodes.get(target, {}).get("entity_type")
                if s_type not in filter_types or t_type not in filter_types:
                    continue
            
            relationship = data.get("relationship", "related_to")
            net.add_edge(source, target, title=relationship, label=relationship)
        
        net.save_graph(output_path)
        logger.info(f"Knowledge graph visualization saved to {output_path}")
        return output_path
    
    def save(self, filepath: str = None):
        """Save graph to JSON file."""
        filepath = filepath or str(GRAPH_DB_DIR / "graph_data.json")
        data = nx.node_link_data(self.graph)
        data["_source_docs"] = list(self._source_docs)
        
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        logger.info(f"Graph saved to {filepath}")
    
    def load(self, filepath: str = None):
        """Load graph from JSON file."""
        filepath = filepath or str(GRAPH_DB_DIR / "graph_data.json")
        
        if not Path(filepath).exists():
            logger.warning(f"No saved graph found at {filepath}")
            return
        
        with open(filepath, 'r') as f:
            data = json.load(f)
        
        self._source_docs = set(data.pop("_source_docs", []))
        self.graph = nx.node_link_graph(data, directed=True)
        
        # Rebuild entity index
        self._entity_index = {}
        for node, ndata in self.graph.nodes(data=True):
            self._entity_index[node.upper()] = {
                "name": node,
                "type": ndata.get("entity_type", "Unknown"),
            }
        
        logger.info(
            f"Graph loaded: {self.graph.number_of_nodes()} nodes, "
            f"{self.graph.number_of_edges()} edges"
        )
