"""
Industrial Knowledge Intelligence — Main Application

Premium Gradio interface with 7 tabs:
1. Dashboard (Overview & Metrics)
2. Document Ingestion
3. Expert Copilot (RAG Chat)
4. Maintenance Intelligence
5. Knowledge Graph Explorer
6. Compliance Dashboard
7. Evaluation Benchmarks
"""

import os
import sys
import json
import logging
import tempfile
import time
from pathlib import Path
from datetime import datetime

import gradio as gr

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings, SAMPLE_DOCS_DIR, GRAPH_DB_DIR, DATA_DIR
from utils.logger import setup_logger
from ui.styles import PREMIUM_CSS, get_theme
from core.document_processor import DocumentProcessor
from core.entity_extractor import EntityExtractor
from core.knowledge_graph import KnowledgeGraph
from core.vector_store import VectorStore
from core.rag_engine import RAGEngine
from core.maintenance_agent import MaintenanceAgent
from core.compliance_engine import ComplianceEngine

# Setup logging
setup_logger(level=logging.INFO)
logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────
# Global State
# ──────────────────────────────────────────────────────────────────────
doc_processor = DocumentProcessor()
knowledge_graph = KnowledgeGraph()
vector_store = VectorStore()
entity_extractor = None  # Lazy init (needs API key)
rag_engine = None
maintenance_agent = None
compliance_engine = None

# Track ingestion state
ingestion_state = {
    "documents_ingested": 0,
    "entities_extracted": 0,
    "chunks_indexed": 0,
    "last_ingestion": None,
}


def _ensure_agents():
    """Lazy-initialize agents that require API keys."""
    global entity_extractor, rag_engine, maintenance_agent, compliance_engine
    
    if entity_extractor is None:
        entity_extractor = EntityExtractor()
    if rag_engine is None:
        rag_engine = RAGEngine(vector_store=vector_store, knowledge_graph=knowledge_graph)
    if maintenance_agent is None:
        maintenance_agent = MaintenanceAgent(
            knowledge_graph=knowledge_graph, vector_store=vector_store
        )
    if compliance_engine is None:
        compliance_engine = ComplianceEngine(
            knowledge_graph=knowledge_graph, vector_store=vector_store
        )


# ──────────────────────────────────────────────────────────────────────
# Tab 1: Dashboard
# ──────────────────────────────────────────────────────────────────────
def get_dashboard_metrics():
    """Get current system metrics for dashboard."""
    graph_stats = knowledge_graph.get_stats()
    
    try:
        vs_stats = vector_store.get_stats()
        chunks = vs_stats.get("total_chunks", 0)
    except Exception:
        chunks = ingestion_state["chunks_indexed"]
    
    return (
        str(ingestion_state["documents_ingested"]),
        str(ingestion_state["entities_extracted"]),
        str(graph_stats["total_nodes"]),
        str(graph_stats["total_edges"]),
        str(chunks),
        str(graph_stats.get("connected_components", 0)),
    )


def get_entity_distribution():
    """Get entity type distribution for dashboard chart."""
    stats = knowledge_graph.get_stats()
    dist = stats.get("entity_type_distribution", {})
    
    if not dist:
        return None
    
    import plotly.graph_objects as go
    
    types = list(dist.keys())
    counts = list(dist.values())
    
    colors = [
        '#3b82f6', '#10b981', '#ef4444', '#f59e0b', '#8b5cf6',
        '#06b6d4', '#ec4899', '#84cc16', '#f97316', '#a855f7',
        '#14b8a6', '#eab308', '#6b7280'
    ]
    
    fig = go.Figure(data=[
        go.Bar(
            x=types,
            y=counts,
            marker_color=colors[:len(types)],
            marker=dict(
                line=dict(width=0),
                cornerradius=6,
            ),
            text=counts,
            textposition='outside',
            textfont=dict(color='#94a3b8', size=12),
        )
    ])
    
    fig.update_layout(
        plot_bgcolor='rgba(0,0,0,0)',
        paper_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Inter', color='#94a3b8'),
        xaxis=dict(
            tickangle=-45,
            gridcolor='rgba(59, 130, 246, 0.1)',
            tickfont=dict(size=10, color='#94a3b8'),
        ),
        yaxis=dict(
            gridcolor='rgba(59, 130, 246, 0.1)',
            title='Count',
            titlefont=dict(color='#94a3b8'),
            tickfont=dict(color='#94a3b8'),
        ),
        margin=dict(l=40, r=20, t=30, b=80),
        height=350,
    )
    
    return fig


def get_top_entities_table():
    """Get top connected entities as a table."""
    stats = knowledge_graph.get_stats()
    top = stats.get("most_connected_entities", [])
    
    if not top:
        return "No entities in knowledge graph yet. Ingest documents first."
    
    table = "| Entity | Connections |\n|--------|------------|\n"
    for item in top[:10]:
        table += f"| {item['name']} | {item['connections']} |\n"
    
    return table


# ──────────────────────────────────────────────────────────────────────
# Tab 2: Document Ingestion
# ──────────────────────────────────────────────────────────────────────
def ingest_files(files, progress=gr.Progress()):
    """Process uploaded files through the full ingestion pipeline."""
    if not files:
        return "⚠️ No files uploaded.", "", ""
    
    _ensure_agents()
    
    results = []
    all_entities = []
    total_chunks = 0
    
    progress(0, desc="Starting ingestion...")
    
    for i, file in enumerate(files):
        progress((i + 0.1) / len(files), desc=f"Processing {Path(file.name).name}...")
        
        # Step 1: Process document
        doc = doc_processor.process_file(file.name)
        if not doc:
            results.append(f"❌ Failed: {Path(file.name).name}")
            continue
        
        # Step 2: Index in vector store
        progress((i + 0.4) / len(files), desc=f"Indexing {doc.filename}...")
        vector_store.add_documents(doc.chunks, doc.filename, doc.doc_type)
        total_chunks += len(doc.chunks)
        
        # Step 3: Extract entities
        progress((i + 0.6) / len(files), desc=f"Extracting entities from {doc.filename}...")
        try:
            extraction = entity_extractor.extract_from_chunks(
                doc.chunks[:5],  # Limit chunks for speed
                source_file=doc.filename,
                use_llm=True,
            )
            
            # Step 4: Add to knowledge graph
            knowledge_graph.add_extraction_result(extraction)
            
            entity_count = len(extraction.entities)
            rel_count = len(extraction.relationships)
            all_entities.extend(extraction.entities)
            
            results.append(
                f"✅ **{doc.filename}**\n"
                f"   Type: `{doc.doc_type}` | Chunks: {len(doc.chunks)} | "
                f"Entities: {entity_count} | Relationships: {rel_count}"
            )
        except Exception as e:
            # If LLM fails, still use rule-based extraction
            extraction = entity_extractor.extract_from_chunks(
                doc.chunks[:5], source_file=doc.filename, use_llm=False
            )
            knowledge_graph.add_extraction_result(extraction)
            
            results.append(
                f"⚡ **{doc.filename}** (rule-based extraction)\n"
                f"   Type: `{doc.doc_type}` | Chunks: {len(doc.chunks)} | "
                f"Entities: {len(extraction.entities)}"
            )
            all_entities.extend(extraction.entities)
        
        ingestion_state["documents_ingested"] += 1
    
    ingestion_state["entities_extracted"] += len(all_entities)
    ingestion_state["chunks_indexed"] += total_chunks
    ingestion_state["last_ingestion"] = datetime.now().isoformat()
    
    # Save graph
    knowledge_graph.save()
    
    progress(1.0, desc="Complete!")
    
    # Build summary
    summary = "\n\n".join(results)
    
    # Entity summary
    entity_summary = "### Extracted Entities\n\n"
    if all_entities:
        entity_types = {}
        for e in all_entities:
            t = e.entity_type
            if t not in entity_types:
                entity_types[t] = []
            entity_types[t].append(e.name)
        
        for etype, names in sorted(entity_types.items()):
            unique_names = list(set(names))[:10]
            entity_summary += f"**{etype}**: {', '.join(unique_names)}\n\n"
    else:
        entity_summary += "No entities extracted."
    
    # Graph stats
    stats = knowledge_graph.get_stats()
    graph_summary = (
        f"### Knowledge Graph Updated\n\n"
        f"- **Nodes**: {stats['total_nodes']}\n"
        f"- **Edges**: {stats['total_edges']}\n"
        f"- **Connected Components**: {stats.get('connected_components', 0)}\n"
    )
    
    return summary, entity_summary, graph_summary


def ingest_sample_data(progress=gr.Progress()):
    """Ingest the built-in sample industrial documents."""
    _ensure_agents()
    
    sample_dir = SAMPLE_DOCS_DIR
    if not sample_dir.exists() or not list(sample_dir.rglob("*.*")):
        return "⚠️ No sample documents found.", "", ""
    
    # Get all files
    files = list(sample_dir.rglob("*.*"))
    
    results = []
    all_entities = []
    total_chunks = 0
    
    progress(0, desc="Ingesting sample industrial documents...")
    
    for i, filepath in enumerate(files):
        if filepath.suffix.lower() not in doc_processor.SUPPORTED_EXTENSIONS:
            continue
        
        progress((i + 0.1) / len(files), desc=f"Processing {filepath.name}...")
        
        doc = doc_processor.process_file(str(filepath))
        if not doc:
            continue
        
        # Index
        vector_store.add_documents(doc.chunks, doc.filename, doc.doc_type)
        total_chunks += len(doc.chunks)
        
        # Extract entities
        progress((i + 0.5) / len(files), desc=f"Extracting from {filepath.name}...")
        try:
            extraction = entity_extractor.extract_from_chunks(
                doc.chunks[:5], source_file=doc.filename, use_llm=True
            )
        except Exception:
            extraction = entity_extractor.extract_from_chunks(
                doc.chunks[:5], source_file=doc.filename, use_llm=False
            )
        
        knowledge_graph.add_extraction_result(extraction)
        all_entities.extend(extraction.entities)
        
        results.append(f"✅ {doc.filename} — {len(doc.chunks)} chunks, {len(extraction.entities)} entities")
        ingestion_state["documents_ingested"] += 1
    
    ingestion_state["entities_extracted"] += len(all_entities)
    ingestion_state["chunks_indexed"] += total_chunks
    ingestion_state["last_ingestion"] = datetime.now().isoformat()
    
    knowledge_graph.save()
    progress(1.0, desc="Sample data ingested!")
    
    summary = "### Sample Documents Ingested\n\n" + "\n\n".join(results)
    
    # Entity summary
    entity_types = {}
    for e in all_entities:
        t = e.entity_type
        if t not in entity_types:
            entity_types[t] = []
        entity_types[t].append(e.name)
    
    entity_summary = "### Extracted Entities\n\n"
    for etype, names in sorted(entity_types.items()):
        unique = list(set(names))[:10]
        entity_summary += f"**{etype}**: {', '.join(unique)}\n\n"
    
    stats = knowledge_graph.get_stats()
    graph_summary = (
        f"### Knowledge Graph\n\n"
        f"- **Nodes**: {stats['total_nodes']}\n"
        f"- **Edges**: {stats['total_edges']}\n"
        f"- **Components**: {stats.get('connected_components', 0)}\n"
    )
    
    return summary, entity_summary, graph_summary


# ──────────────────────────────────────────────────────────────────────
# Tab 3: Expert Copilot (RAG Chat)
# ──────────────────────────────────────────────────────────────────────
def chat_with_copilot(message, history):
    """RAG-powered chat with the Expert Knowledge Copilot."""
    _ensure_agents()
    
    if not message.strip():
        return ""
    
    try:
        response = rag_engine.query(message)
        
        # Build formatted response
        answer = response.answer
        
        # Add confidence and sources
        answer += f"\n\n---\n"
        answer += f"**Confidence**: {response.confidence:.0%} | "
        answer += f"**Sources**: {len(response.sources)} documents | "
        answer += f"**Time**: {response.processing_time}s"
        
        if response.sources:
            answer += "\n\n**📄 Sources:**\n"
            for src in response.sources[:3]:
                answer += f"- `{src['source_file']}` (relevance: {src['similarity']:.0%})\n"
        
        if response.suggested_followups:
            answer += "\n\n**💡 Follow-up questions:**\n"
            for q in response.suggested_followups:
                answer += f"- {q}\n"
        
        return answer
        
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return f"❌ Error: {str(e)}\n\nPlease check your API key configuration and try again."


# ──────────────────────────────────────────────────────────────────────
# Tab 4: Maintenance Intelligence
# ──────────────────────────────────────────────────────────────────────
def generate_rca(equipment_tag, issue_description):
    """Generate Root Cause Analysis for an equipment."""
    _ensure_agents()
    
    if not equipment_tag.strip():
        return "⚠️ Please enter an equipment tag (e.g., PV-101, HX-205)"
    
    try:
        result = maintenance_agent.generate_rca(equipment_tag.strip(), issue_description)
        
        output = f"# 🔧 Root Cause Analysis: {result['equipment_tag']}\n\n"
        output += result['rca_report']
        output += f"\n\n---\n**Sources Used**: {', '.join(result['sources_used'])}\n"
        output += f"**Generated**: {result['generated_at']}\n"
        
        return output
        
    except Exception as e:
        return f"❌ Error generating RCA: {str(e)}"


def assess_health(equipment_tag):
    """Assess equipment health."""
    _ensure_agents()
    
    if not equipment_tag.strip():
        return "⚠️ Please enter an equipment tag."
    
    try:
        result = maintenance_agent.assess_equipment_health(equipment_tag.strip())
        
        output = f"# 📊 Health Assessment: {result['equipment_tag']}\n\n"
        output += result['assessment']
        output += f"\n\n---\n"
        output += f"**Failure Records**: {result['failure_count']} | "
        output += f"**Maintenance Actions**: {result['maintenance_actions']}\n"
        
        return output
        
    except Exception as e:
        return f"❌ Error: {str(e)}"


def get_maintenance_priorities():
    """Get prioritized maintenance list."""
    _ensure_agents()
    
    try:
        result = maintenance_agent.get_maintenance_priorities()
        
        output = "# 🎯 Maintenance Priority Report\n\n"
        output += result.get('priorities_report', 'No data available.')
        output += f"\n\n---\n**Equipment Analyzed**: {result.get('equipment_analyzed', 0)}\n"
        
        return output
        
    except Exception as e:
        return f"❌ Error: {str(e)}"


# ──────────────────────────────────────────────────────────────────────
# Tab 5: Knowledge Graph
# ──────────────────────────────────────────────────────────────────────
def get_graph_visualization():
    """Generate and return knowledge graph HTML embedded in an iframe."""
    if knowledge_graph.graph.number_of_nodes() == 0:
        return "<div style='text-align:center;color:#94a3b8;padding:3rem;'>No knowledge graph data. Please ingest documents first.</div>"
    
    try:
        output_path = str(GRAPH_DB_DIR / "knowledge_graph.html")
        knowledge_graph.generate_pyvis_html(output_path)
        
        with open(output_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # Gradio's gr.HTML sanitizes raw HTML and strips <script> tags,
        # which breaks the PyVis interactive graph (vis.js).  Embedding
        # the full page inside an <iframe srcdoc="..."> lets the JS run
        # in a sandboxed context that Gradio does not sanitize.
        import html as html_mod
        escaped = html_mod.escape(html_content)
        iframe_html = (
            f'<iframe srcdoc="{escaped}" '
            f'width="100%" height="720px" '
            f'style="border:none; border-radius:12px;" '
            f'sandbox="allow-scripts allow-same-origin">'
            f'</iframe>'
        )
        
        return iframe_html
        
    except Exception as e:
        return f"<div style='color:#ef4444;padding:1rem;'>Error generating graph: {str(e)}</div>"


def query_entity(entity_name):
    """Query an entity in the knowledge graph."""
    if not entity_name.strip():
        return "⚠️ Enter an entity name to query."
    
    result = knowledge_graph.query_entity(entity_name.strip())
    
    if not result:
        return f"❌ Entity '{entity_name}' not found in knowledge graph."
    
    output = f"# 🔍 Entity: {result['name']}\n\n"
    output += f"**Type**: {result['data'].get('entity_type', 'Unknown')}\n"
    output += f"**Confidence**: {result['data'].get('confidence', 0):.0%}\n"
    output += f"**Total Connections**: {result['total_connections']}\n\n"
    
    if result['data'].get('properties'):
        output += "### Properties\n"
        for k, v in result['data']['properties'].items():
            output += f"- **{k}**: {v}\n"
        output += "\n"
    
    if result['data'].get('source_docs'):
        output += f"### Source Documents\n"
        for doc in result['data']['source_docs']:
            output += f"- 📄 `{doc}`\n"
        output += "\n"
    
    if result['outgoing']:
        output += "### Outgoing Relationships →\n"
        for rel in result['outgoing']:
            output += f"- **{rel['relationship']}** → {rel['entity']} ({rel['type']})\n"
        output += "\n"
    
    if result['incoming']:
        output += "### Incoming Relationships ←\n"
        for rel in result['incoming']:
            output += f"- {rel['entity']} ({rel['type']}) **{rel['relationship']}** →\n"
    
    return output


def get_graph_stats():
    """Get formatted graph statistics."""
    stats = knowledge_graph.get_stats()
    
    output = "### 📊 Knowledge Graph Statistics\n\n"
    output += f"- **Total Nodes**: {stats['total_nodes']}\n"
    output += f"- **Total Edges**: {stats['total_edges']}\n"
    output += f"- **Graph Density**: {stats['graph_density']:.4f}\n"
    output += f"- **Connected Components**: {stats.get('connected_components', 0)}\n"
    output += f"- **Source Documents**: {len(stats['source_documents'])}\n\n"
    
    if stats['entity_type_distribution']:
        output += "### Entity Distribution\n"
        for etype, count in sorted(
            stats['entity_type_distribution'].items(), key=lambda x: x[1], reverse=True
        ):
            bar = "█" * min(count, 30)
            output += f"- **{etype}**: {count} {bar}\n"
    
    return output


# ──────────────────────────────────────────────────────────────────────
# Tab 6: Compliance Dashboard
# ──────────────────────────────────────────────────────────────────────
def run_compliance_analysis(regulation_id):
    """Run compliance gap analysis."""
    _ensure_agents()
    
    reg_id = regulation_id.strip() if regulation_id else None
    
    try:
        result = compliance_engine.run_gap_analysis(reg_id if reg_id else None)
        
        output = f"# 📋 Compliance Analysis Report\n\n"
        output += f"**Overall Compliance Score**: {result['overall_compliance_score']}%\n"
        output += f"**Regulations Checked**: {result['regulations_checked']}\n"
        output += f"**Requirements Assessed**: {result['total_requirements_checked']}\n\n"
        
        for reg_id, reg_result in result['results'].items():
            score = reg_result['compliance_score']
            emoji = "✅" if score >= 75 else ("⚠️" if score >= 50 else "❌")
            
            output += f"## {emoji} {reg_result['regulation']} — {score}%\n\n"
            output += reg_result['analysis']
            output += "\n\n---\n\n"
        
        return output
        
    except Exception as e:
        return f"❌ Error running compliance analysis: {str(e)}"


def get_compliance_overview():
    """Get compliance overview."""
    _ensure_agents()
    
    summary = compliance_engine.get_compliance_summary()
    
    output = "### 📋 Regulatory Framework Loaded\n\n"
    output += f"**Total Regulations**: {summary['regulations_loaded']}\n\n"
    
    for reg in summary['regulation_list']:
        output += f"#### {reg['id']}: {reg['title']}\n"
        output += f"- Requirements: {reg['total_requirements']}\n"
        output += f"- 🔴 Critical: {reg['critical_requirements']}\n"
        output += f"- 🟡 High: {reg['high_requirements']}\n"
        output += f"- 🟢 Medium: {reg['medium_requirements']}\n\n"
    
    return output


# ──────────────────────────────────────────────────────────────────────
# Build UI
# ──────────────────────────────────────────────────────────────────────
def create_app():
    """Build the complete Gradio application."""
    
    theme = get_theme()
    
    with gr.Blocks(
        title="Industrial Knowledge Intelligence",
        theme=theme,
        css=PREMIUM_CSS,
    ) as app:
        
        # ─── Header ───
        gr.HTML("""
        <div class="app-header">
            <h1>⚙️ Industrial Knowledge Intelligence</h1>
            <p>Unified Asset & Operations Brain — AI-Powered Document Intelligence for Industrial Operations</p>
        </div>
        """)
        
        # ─── Tabs ───
        with gr.Tabs() as tabs:
            
            # ═══ TAB 1: Dashboard ═══
            with gr.TabItem("📊 Dashboard", id="dashboard"):
                gr.Markdown("### System Overview")
                
                with gr.Row():
                    docs_metric = gr.Textbox(label="📄 Documents", value="0", interactive=False, scale=1)
                    entities_metric = gr.Textbox(label="🏷️ Entities", value="0", interactive=False, scale=1)
                    nodes_metric = gr.Textbox(label="🔗 Graph Nodes", value="0", interactive=False, scale=1)
                    edges_metric = gr.Textbox(label="↔️ Graph Edges", value="0", interactive=False, scale=1)
                    chunks_metric = gr.Textbox(label="📦 Indexed Chunks", value="0", interactive=False, scale=1)
                    components_metric = gr.Textbox(label="🧩 Components", value="0", interactive=False, scale=1)
                
                refresh_btn = gr.Button("🔄 Refresh Metrics", variant="primary", size="sm")
                
                with gr.Row():
                    with gr.Column(scale=1):
                        entity_chart = gr.Plot(label="Entity Type Distribution")
                    with gr.Column(scale=1):
                        top_entities = gr.Markdown("### Top Connected Entities\nNo data yet.")
                
                refresh_btn.click(
                    fn=get_dashboard_metrics,
                    outputs=[docs_metric, entities_metric, nodes_metric, edges_metric, chunks_metric, components_metric],
                ).then(
                    fn=get_entity_distribution,
                    outputs=[entity_chart],
                ).then(
                    fn=get_top_entities_table,
                    outputs=[top_entities],
                )
            
            # ═══ TAB 2: Document Ingestion ═══
            with gr.TabItem("📥 Document Ingestion", id="ingestion"):
                gr.Markdown(
                    "### Upload Industrial Documents\n"
                    "Upload maintenance records, inspection reports, operating procedures, "
                    "equipment manuals, or incident reports. Supported formats: PDF, TXT, MD, CSV, DOCX."
                )
                
                with gr.Row():
                    with gr.Column(scale=2):
                        file_upload = gr.File(
                            label="Drop files here or click to upload",
                            file_count="multiple",
                            file_types=[".pdf", ".txt", ".md", ".csv", ".docx"],
                            type="filepath",
                        )
                        
                        with gr.Row():
                            ingest_btn = gr.Button("🚀 Ingest Documents", variant="primary")
                            sample_btn = gr.Button("📦 Load Sample Data", variant="secondary")
                    
                    with gr.Column(scale=3):
                        ingestion_results = gr.Markdown("### Results\nUpload documents to begin.")
                
                with gr.Row():
                    entity_results = gr.Markdown("### Entities\nWaiting for ingestion...")
                    graph_results = gr.Markdown("### Graph\nWaiting for ingestion...")
                
                ingest_btn.click(
                    fn=ingest_files,
                    inputs=[file_upload],
                    outputs=[ingestion_results, entity_results, graph_results],
                )
                
                sample_btn.click(
                    fn=ingest_sample_data,
                    outputs=[ingestion_results, entity_results, graph_results],
                )
            
            # ═══ TAB 3: Expert Copilot ═══
            with gr.TabItem("🤖 Expert Copilot", id="copilot"):
                gr.Markdown(
                    "### Expert Knowledge Copilot\n"
                    "Ask questions about your industrial documents. "
                    "The AI retrieves relevant information and provides cited answers."
                )
                
                chatbot = gr.ChatInterface(
                    fn=chat_with_copilot,
                    chatbot=gr.Chatbot(
                        height=480,
                        show_label=False,
                        placeholder="<div style='text-align:center;color:#64748b;padding:2rem;'>"
                                    "<h3>🤖 Expert Knowledge Copilot</h3>"
                                    "<p>Ask me about equipment maintenance, inspections, procedures, or compliance.</p>"
                                    "<p style='font-size:0.85rem;'>Example: 'What failures has Pump PV-101 experienced?'</p>"
                                    "</div>",
                    ),
                    textbox=gr.Textbox(
                        placeholder="Ask about maintenance, inspections, compliance, or equipment...",
                        container=False,
                        scale=7,
                    ),
                    examples=[
                        "What failures has Pump PV-101 experienced and what actions were taken?",
                        "What is the maintenance history of heat exchanger HX-205?",
                        "What are the key safety precautions for CDU startup?",
                        "Which equipment needs inspection under PESO regulations?",
                        "Generate an RCA summary for the cooling system issues in Unit-5",
                        "What are the emergency shutdown triggers for our plant?",
                    ],
                )
            
            # ═══ TAB 4: Maintenance Intelligence ═══
            with gr.TabItem("🔧 Maintenance Intelligence", id="maintenance"):
                gr.Markdown(
                    "### Maintenance Intelligence Agent\n"
                    "AI-powered Root Cause Analysis, equipment health assessment, "
                    "and maintenance prioritization."
                )
                
                with gr.Tabs():
                    with gr.TabItem("🔍 Root Cause Analysis"):
                        with gr.Row():
                            rca_equipment = gr.Textbox(
                                label="Equipment Tag",
                                placeholder="e.g., PV-101, HX-205, BLR-401",
                                scale=1,
                            )
                            rca_issue = gr.Textbox(
                                label="Issue Description (optional)",
                                placeholder="Describe the current issue...",
                                scale=2,
                            )
                        
                        rca_btn = gr.Button("🔍 Generate RCA Report", variant="primary")
                        rca_output = gr.Markdown("Enter an equipment tag and click Generate.")
                        
                        rca_btn.click(
                            fn=generate_rca,
                            inputs=[rca_equipment, rca_issue],
                            outputs=[rca_output],
                        )
                    
                    with gr.TabItem("📊 Health Assessment"):
                        health_equipment = gr.Textbox(
                            label="Equipment Tag",
                            placeholder="e.g., PV-101",
                        )
                        health_btn = gr.Button("📊 Assess Health", variant="primary")
                        health_output = gr.Markdown("Enter an equipment tag to assess.")
                        
                        health_btn.click(
                            fn=assess_health,
                            inputs=[health_equipment],
                            outputs=[health_output],
                        )
                    
                    with gr.TabItem("🎯 Priority Report"):
                        priority_btn = gr.Button("🎯 Generate Priority Report", variant="primary")
                        priority_output = gr.Markdown("Click to generate maintenance priorities.")
                        
                        priority_btn.click(
                            fn=get_maintenance_priorities,
                            outputs=[priority_output],
                        )
            
            # ═══ TAB 5: Knowledge Graph ═══
            with gr.TabItem("🕸️ Knowledge Graph", id="graph"):
                gr.Markdown("### Interactive Knowledge Graph Explorer")
                
                with gr.Row():
                    with gr.Column(scale=3):
                        graph_html = gr.HTML(
                            value="<div style='text-align:center;color:#64748b;padding:3rem;'>"
                                  "Click 'Visualize' to render the knowledge graph.</div>",
                        )
                        viz_btn = gr.Button("🕸️ Visualize Knowledge Graph", variant="primary")
                        
                        viz_btn.click(fn=get_graph_visualization, outputs=[graph_html])
                    
                    with gr.Column(scale=2):
                        graph_stats_md = gr.Markdown("### Statistics\nNo graph data.")
                        stats_btn = gr.Button("📊 Refresh Stats", size="sm")
                        stats_btn.click(fn=get_graph_stats, outputs=[graph_stats_md])
                        
                        gr.Markdown("---")
                        
                        entity_search = gr.Textbox(
                            label="🔍 Query Entity",
                            placeholder="Enter entity name (e.g., PV-101)...",
                        )
                        search_btn = gr.Button("Search", size="sm")
                        entity_result = gr.Markdown("")
                        
                        search_btn.click(
                            fn=query_entity,
                            inputs=[entity_search],
                            outputs=[entity_result],
                        )
            
            # ═══ TAB 6: Compliance ═══
            with gr.TabItem("📋 Compliance", id="compliance"):
                gr.Markdown(
                    "### Regulatory Compliance Intelligence\n"
                    "Map regulatory requirements against plant documentation to identify compliance gaps."
                )
                
                with gr.Row():
                    with gr.Column(scale=1):
                        compliance_overview = gr.Markdown("Loading regulations...")
                        overview_btn = gr.Button("📋 Load Regulations", size="sm")
                        overview_btn.click(fn=get_compliance_overview, outputs=[compliance_overview])
                    
                    with gr.Column(scale=2):
                        regulation_input = gr.Textbox(
                            label="Regulation ID (optional, leave blank for all)",
                            placeholder="e.g., FACTORY_ACT_1948, OISD-105, PESO",
                        )
                        compliance_btn = gr.Button("🔍 Run Gap Analysis", variant="primary")
                        compliance_output = gr.Markdown("Select a regulation and run analysis.")
                        
                        compliance_btn.click(
                            fn=run_compliance_analysis,
                            inputs=[regulation_input],
                            outputs=[compliance_output],
                        )
            
            # ═══ TAB 7: Evaluation Benchmarks ═══
            with gr.TabItem("📈 Evaluation", id="evaluation"):
                gr.Markdown(
                    "### Evaluation Benchmarks & Metrics\n"
                    "Quantitative evaluation of the platform against ground-truth benchmarks. "
                    "Measures entity extraction accuracy, RAG query quality, knowledge graph completeness, "
                    "and time-to-answer improvement."
                )
                
                eval_load_btn = gr.Button("📊 Load Evaluation Results", variant="primary")
                
                with gr.Row():
                    eval_composite = gr.Textbox(label="★ Composite Score", value="--", interactive=False, scale=1)
                    eval_entity = gr.Textbox(label="Entity F1", value="--", interactive=False, scale=1)
                    eval_rag = gr.Textbox(label="RAG Coverage", value="--", interactive=False, scale=1)
                    eval_source = gr.Textbox(label="Source Accuracy", value="--", interactive=False, scale=1)
                    eval_kg = gr.Textbox(label="KG Completeness", value="--", interactive=False, scale=1)
                    eval_speedup = gr.Textbox(label="Speedup", value="--", interactive=False, scale=1)
                
                with gr.Row():
                    with gr.Column(scale=1):
                        eval_chart = gr.Plot(label="Score Breakdown")
                    with gr.Column(scale=1):
                        eval_details = gr.Markdown("Click 'Load Evaluation Results' to display benchmark metrics.")
                
                eval_rag_table = gr.Markdown("")
                
                def load_eval_results():
                    """Load and display evaluation results."""
                    results_path = DATA_DIR / "evaluation_results.json"
                    if not results_path.exists():
                        return ("--", "--", "--", "--", "--", "--", None,
                                "⚠️ No evaluation results found. Run `python evaluate.py` first.", "")
                    
                    with open(results_path, "r") as f:
                        data = json.load(f)
                    
                    scores = data.get("scores", {})
                    
                    # Build radar chart
                    import plotly.graph_objects as go
                    
                    categories = ["Entity\nExtraction", "RAG\nCoverage", "Source\nAccuracy",
                                  "Knowledge\nGraph", "Speed"]
                    values = [
                        scores.get("entity_extraction_f1", 0),
                        scores.get("rag_keyword_coverage", 0),
                        scores.get("rag_source_accuracy", 0),
                        scores.get("knowledge_graph_completeness", 0),
                        min(scores.get("time_speedup_factor", 0) / 5, 100),
                    ]
                    values.append(values[0])  # close the polygon
                    categories.append(categories[0])
                    
                    fig = go.Figure(data=go.Scatterpolar(
                        r=values,
                        theta=categories,
                        fill='toself',
                        fillcolor='rgba(59, 130, 246, 0.2)',
                        line=dict(color='#3b82f6', width=2),
                        marker=dict(size=8, color='#3b82f6'),
                    ))
                    fig.update_layout(
                        polar=dict(
                            radialaxis=dict(visible=True, range=[0, 100],
                                           gridcolor='rgba(59,130,246,0.2)',
                                           tickfont=dict(size=10, color='#94a3b8')),
                            angularaxis=dict(gridcolor='rgba(59,130,246,0.15)',
                                            tickfont=dict(size=11, color='#e2e8f0')),
                            bgcolor='rgba(0,0,0,0)',
                        ),
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font=dict(family='Inter', color='#94a3b8'),
                        margin=dict(l=60, r=60, t=40, b=40),
                        height=380,
                        showlegend=False,
                    )
                    
                    # Details markdown
                    details = f"### Evaluation Summary\n\n"
                    details += f"- **Evaluation Time**: {data.get('total_evaluation_time_seconds', 0)}s\n"
                    details += f"- **Documents Evaluated**: {data.get('documents_evaluated', 0)}\n"
                    details += f"- **Ingestion Time**: {data.get('ingestion_time_seconds', 0)}s\n\n"
                    
                    rag_details = data.get("details", {}).get("rag_quality", {})
                    details += f"### RAG Pipeline Performance\n\n"
                    details += f"- **Avg Response Time**: {rag_details.get('avg_response_time_seconds', 0)}s\n"
                    details += f"- **Traditional Avg**: {rag_details.get('traditional_avg_minutes', 0):.0f} min\n"
                    details += f"- **Speedup**: {scores.get('time_speedup_factor', 0)}x faster\n"
                    details += f"- **Pass Rate**: {rag_details.get('pass_rate', 0):.0%}\n\n"
                    
                    entity_details = data.get("details", {}).get("entity_extraction", {})
                    details += f"### Entity Extraction\n\n"
                    details += f"- **Macro Precision**: {entity_details.get('macro_precision', 0):.2%}\n"
                    details += f"- **Macro Recall**: {entity_details.get('macro_recall', 0):.2%}\n"
                    details += f"- **Macro F1**: {entity_details.get('macro_f1', 0):.2%}\n"
                    
                    # RAG Questions table
                    rag_table = "### Benchmark Questions Results\n\n"
                    rag_table += "| # | Question | Keywords | Sources | Time |\n"
                    rag_table += "|---|----------|----------|---------|------|\n"
                    for q in rag_details.get("per_question", []):
                        status = "✅" if q.get("passed") else "❌"
                        rag_table += (f"| {status} {q.get('id', '')} | {q.get('question', '')[:50]}... | "
                                     f"{q.get('keyword_coverage', 0):.0%} | "
                                     f"{q.get('source_attribution', 0):.0%} | "
                                     f"{q.get('response_time_seconds', 0)}s |\n")
                    
                    return (
                        f"{scores.get('composite_score', 0)}%",
                        f"{scores.get('entity_extraction_f1', 0)}%",
                        f"{scores.get('rag_keyword_coverage', 0)}%",
                        f"{scores.get('rag_source_accuracy', 0)}%",
                        f"{scores.get('knowledge_graph_completeness', 0)}%",
                        f"{scores.get('time_speedup_factor', 0)}x",
                        fig,
                        details,
                        rag_table,
                    )
                
                eval_load_btn.click(
                    fn=load_eval_results,
                    outputs=[eval_composite, eval_entity, eval_rag, eval_source,
                             eval_kg, eval_speedup, eval_chart, eval_details, eval_rag_table],
                )
        
        # ─── Footer ───
        gr.HTML("""
        <div style="text-align:center; padding:1rem; color:#475569; font-size:0.8rem; margin-top:1rem;">
            Industrial Knowledge Intelligence v1.0 — Powered by RAG + Knowledge Graphs + Agentic AI
        </div>
        """)
    
    return app


# ──────────────────────────────────────────────────────────────────────
# Main Entry Point
# ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Try to load existing graph
    try:
        knowledge_graph.load()
    except Exception:
        pass
    
    app = create_app()
    app.launch(
        server_name="0.0.0.0",
        server_port=settings.server_port,
        share=False,
        allowed_paths=[str(GRAPH_DB_DIR)],
    )
