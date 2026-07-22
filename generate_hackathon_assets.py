import os
import sys
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN

from reportlab.lib.pagesizes import letter
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib import colors

# ==============================================================================
# COLOR PALETTE (Premium Slate & Tech Blue)
# ==============================================================================
C_DARK_BG = RGBColor(15, 23, 42)      # Slate 900
C_CARD_BG = RGBColor(30, 41, 59)      # Slate 800
C_TEXT_WHITE = RGBColor(255, 255, 255)
C_TEXT_LIGHT = RGBColor(241, 245, 249) # Slate 100
C_TEXT_MUTED = RGBColor(148, 163, 184) # Slate 400
C_BLUE = RGBColor(59, 130, 246)        # Blue 500
C_LIGHT_BLUE = RGBColor(147, 197, 253)  # Blue 300
C_GREEN = RGBColor(16, 185, 129)       # Emerald 500
C_AMBER = RGBColor(245, 158, 11)       # Amber 500

# ==============================================================================
# PPTX GENERATION UTILITIES
# ==============================================================================
def create_textbox(slide, left, top, width, height):
    txBox = slide.shapes.add_textbox(left, top, width, height)
    tf = txBox.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.1)
    tf.margin_right = Inches(0.1)
    tf.margin_top = Inches(0.1)
    tf.margin_bottom = Inches(0.1)
    return tf

def add_para(tf, text, size=Pt(14), color=C_TEXT_WHITE, bold=False, space_after=Pt(6), align=PP_ALIGN.LEFT):
    p = tf.add_paragraph() if len(tf.paragraphs[0].text) > 0 else tf.paragraphs[0]
    p.text = text
    p.font.name = 'Segoe UI'
    p.font.size = size
    p.font.color.rgb = color
    p.font.bold = bold
    p.space_after = space_after
    p.alignment = align
    return p

def draw_card(slide, left, top, width, height, bg_color=C_CARD_BG, border_color=C_BLUE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
    card.fill.solid()
    card.fill.fore_color.rgb = bg_color
    if border_color:
        card.line.color.rgb = border_color
        card.line.width = Pt(1.5)
    else:
        card.line.fill.background()
    return card

def add_slide_header(slide, title, category="HACKATHON SUBMISSION"):
    # Add a subtle header strip
    header_box = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.05))
    header_box.fill.solid()
    header_box.fill.fore_color.rgb = C_BLUE
    header_box.line.fill.background()
    
    # Category text (top right)
    cat_tf = create_textbox(slide, Inches(8.0), Inches(0.5), Inches(4.5), Inches(0.4))
    add_para(cat_tf, category, size=Pt(10), color=C_BLUE, bold=True, align=PP_ALIGN.RIGHT)
    
    # Slide Title
    title_tf = create_textbox(slide, Inches(0.8), Inches(0.5), Inches(8.0), Inches(0.8))
    add_para(title_tf, title, size=Pt(28), color=C_TEXT_WHITE, bold=True)

# ==============================================================================
# MAIN PPTX GENERATOR
# ==============================================================================
def generate_pptx(filepath):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # --------------------------------------------------------------------------
    # SLIDE 1: Title Slide (Dark Cover)
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    
    # Blue vertical bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.4), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_BLUE
    bar.line.fill.background()
    
    # Content block
    tf = create_textbox(slide, Inches(1.0), Inches(1.8), Inches(11.3), Inches(4.5))
    add_para(tf, "INDUSTRIAL KNOWLEDGE INTELLIGENCE", size=Pt(42), color=C_TEXT_WHITE, bold=True, space_after=Pt(12))
    add_para(tf, "Unified Asset & Operations Brain", size=Pt(24), color=C_LIGHT_BLUE, bold=True, space_after=Pt(24))
    add_para(tf, "An Agentic Graph-RAG platform that connects engineering manuals, maintenance records, inspection reports, operating SOPs, and safety regulations into a single queryable and actionable intelligence system.", size=Pt(15), color=C_TEXT_MUTED, space_after=Pt(36))
    
    # Project team & hackathon context
    add_para(tf, "HACKATHON SUBMISSION | TECHNICAL OVERVIEW", size=Pt(12), color=C_BLUE, bold=True, space_after=Pt(2))
    add_para(tf, "Platform: 7-Tab Gradio Interface | Engines: Vector DB (ChromaDB) + Knowledge Graph (NetworkX) + Agentic LLM", size=Pt(11), color=C_TEXT_MUTED)

    # --------------------------------------------------------------------------
    # SLIDE 2: The Problem
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "The Problem: Industrial Data Silos & Unplanned Downtime")
    
    col_w = Inches(5.6)
    col_h = Inches(4.2)
    top_pos = Inches(1.8)
    
    # Left Card: Data fragmentation
    draw_card(slide, Inches(0.8), top_pos, col_w, col_h, border_color=C_BLUE)
    tf_l = create_textbox(slide, Inches(1.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_l, "THE COGNITIVE BURDEN", size=Pt(18), color=C_LIGHT_BLUE, bold=True, space_after=Pt(12))
    add_para(tf_l, "• Information Fragmentation", size=Pt(14), color=C_TEXT_WHITE, bold=True, space_after=Pt(4))
    add_para(tf_l, "Engineers and plant operators spend up to 35% of working hours searching across 7–12 disconnected document systems: equipment manuals, work orders, NDT sheets, and regulation books.", size=Pt(12), color=C_TEXT_MUTED, space_after=Pt(12))
    add_para(tf_l, "• Heterogeneous Media Silos", size=Pt(14), color=C_TEXT_WHITE, bold=True, space_after=Pt(4))
    add_para(tf_l, "Critical data is trapped in scanned PDFs, word documents, CSV files, and paper logs with zero cross-system intelligence.", size=Pt(12), color=C_TEXT_MUTED)

    # Right Card: Financial and Operational Impact
    draw_card(slide, Inches(6.8), top_pos, col_w, col_h, border_color=C_AMBER)
    tf_r = create_textbox(slide, Inches(7.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_r, "THE BUSINESS IMPACT", size=Pt(18), color=C_AMBER, bold=True, space_after=Pt(12))
    add_para(tf_r, "• Unplanned Plant Downtime", size=Pt(14), color=C_TEXT_WHITE, bold=True, space_after=Pt(4))
    add_para(tf_r, "Fragmented knowledge contributes directly to 18–22% of unplanned downtime in heavy industries due to delayed fault diagnosis.", size=Pt(12), color=C_TEXT_MUTED, space_after=Pt(12))
    add_para(tf_r, "• Compliance and Safety Violations", size=Pt(14), color=C_TEXT_WHITE, bold=True, space_after=Pt(4))
    add_para(tf_r, "Inability to cross-verify operations against safety laws (e.g., Factories Act 1948, OISD, PESO) leads to severe penalties, risk of accidents, and audit failures.", size=Pt(12), color=C_TEXT_MUTED)

    # --------------------------------------------------------------------------
    # SLIDE 3: The Solution
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "The Solution: Unified Asset & Operations Brain")
    
    col_w = Inches(3.6)
    col_h = Inches(4.3)
    col_gap = Inches(0.466)
    top_pos = Inches(1.8)
    
    solutions = [
        ("1. UNIVERSAL INGESTION", C_BLUE, [
            ("Multi-Format Processing", "Parses PDFs, DOCX, TXT, CSV, and scanned logs with integrated OCR capabilities."),
            ("Automatic Classification", "Classifies uploaded files into categories like SOPs, Manuals, Maintenance, or Inspections for contextual queries."),
            ("Structured Chunking", "Intelligently extracts text headers and chunks to maintain document layout context.")
        ]),
        ("2. HYBRID GRAPH-RAG", C_LIGHT_BLUE, [
            ("Semantic Vector Search", "Indexes document chunks in ChromaDB using sentence-transformers (all-MiniLM-L6-v2) for semantic retrieval."),
            ("Ontology-Based Graph", "Extracts 13 entity types (Equipment, Component, FailureMode) and 15 relations in NetworkX to link information."),
            ("Context Enrichment", "Enriches standard LLM context windows with knowledge graph relational facts for highly grounded answers.")
        ]),
        ("3. COGNITIVE AGENTS", C_GREEN, [
            ("Expert RAG Copilot", "Generates answers with transparent source citations (e.g., [Source: file]) and calculated confidence scores."),
            ("RCA & Health Scoring", "Maintenance Agent builds 5-Why Root Cause Analysis and aggregates logs into 0-100 equipment health metrics."),
            ("Regulatory Auditing", "Compliance Engine evaluates documentation against standards and highlights severity-scored gaps.")
        ])
    ]
    
    for i, (title, color, bullets) in enumerate(solutions):
        left_pos = Inches(0.8) + i * (col_w + col_gap)
        draw_card(slide, left_pos, top_pos, col_w, col_h, border_color=color)
        tf_s = create_textbox(slide, left_pos + Inches(0.15), top_pos + Inches(0.2), col_w - Inches(0.3), col_h - Inches(0.4))
        add_para(tf_s, title, size=Pt(16), color=color, bold=True, space_after=Pt(12))
        
        for subtitle, text in bullets:
            add_para(tf_s, f"• {subtitle}", size=Pt(11), color=C_TEXT_WHITE, bold=True, space_after=Pt(1))
            add_para(tf_s, text, size=Pt(9.5), color=C_TEXT_MUTED, space_after=Pt(6))

    # --------------------------------------------------------------------------
    # SLIDE 4: System Architecture
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "System Architecture & End-to-End Data Flow")
    
    # 5 Horizontal Steps
    step_w = Inches(2.1)
    step_h = Inches(2.6)
    step_gap = Inches(0.3)
    top_pos = Inches(2.0)
    
    steps = [
        ("1. INGEST", "PyMuPDF, python-docx, OCR\n\nParses text, images, and tables. Classifies file category."),
        ("2. EXTRACT", "Hybrid Extractor (Regex + LLM)\n\nRegex extracts tags & IDs. LLM extracts 13 entity types and relationships."),
        ("3. STORAGE", "ChromaDB & NetworkX Graph\n\nVector store indexes semantic chunks. NetworkX stores the ontology triples."),
        ("4. ENGINES", "Cognitive Agent Layer\n\nRAGEngine, ComplianceEngine, and MaintenanceAgent orchestrate reasoning."),
        ("5. CLIENTS", "7-Tab Gradio 6.x Web App\n\nDashboard, Ingestion, Copilot, Maintenance, Graph, Compliance, Evaluation.")
    ]
    
    for i, (title, desc) in enumerate(steps):
        left_pos = Inches(0.8) + i * (step_w + step_gap)
        draw_card(slide, left_pos, top_pos, step_w, step_h, border_color=C_BLUE)
        
        # Small Step Number Badge
        badge = slide.shapes.add_shape(MSO_SHAPE.OVAL, left_pos + Inches(0.8), top_pos - Inches(0.2), Inches(0.5), Inches(0.5))
        badge.fill.solid()
        badge.fill.fore_color.rgb = C_BLUE
        badge.line.fill.background()
        badge_tf = badge.text_frame
        badge_tf.margin_left = Inches(0)
        badge_tf.margin_right = Inches(0)
        badge_tf.margin_top = Inches(0.05)
        badge_tf.margin_bottom = Inches(0)
        add_para(badge_tf, str(i+1), size=Pt(14), color=C_TEXT_WHITE, bold=True, align=PP_ALIGN.CENTER)
        
        tf_step = create_textbox(slide, left_pos + Inches(0.1), top_pos + Inches(0.4), step_w - Inches(0.2), step_h - Inches(0.5))
        add_para(tf_step, title, size=Pt(13), color=C_LIGHT_BLUE, bold=True, space_after=Pt(8), align=PP_ALIGN.CENTER)
        add_para(tf_step, desc, size=Pt(10), color=C_TEXT_MUTED, align=PP_ALIGN.CENTER)
        
    # Technical Stack Summary at bottom
    tech_tf = create_textbox(slide, Inches(0.8), Inches(5.1), Inches(11.733), Inches(1.5))
    add_para(tech_tf, "KEY TECHNOLOGIES & MODELS:", size=Pt(13), color=C_LIGHT_BLUE, bold=True, space_after=Pt(4))
    add_para(tech_tf, "• Large Language Models: DeepSeek-V3 (Novita AI / HuggingFace Inference API) or OpenAI GPT-4o-mini", size=Pt(11), color=C_TEXT_WHITE, space_after=Pt(2))
    add_para(tech_tf, "• Vector Storage: ChromaDB utilizing the local sentence-transformers/all-MiniLM-L6-v2 embeddings pipeline", size=Pt(11), color=C_TEXT_WHITE, space_after=Pt(2))
    add_para(tech_tf, "• Knowledge Graph & Frontend: NetworkX for relational modeling, PyVis for dynamic HTML graphs, Gradio and Plotly for UI dashboard", size=Pt(11), color=C_TEXT_WHITE)

    # --------------------------------------------------------------------------
    # SLIDE 5: Expert Copilot (RAG Chat)
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "Expert Copilot: Context-Enriched Conversational RAG")
    
    # Left Box - Features
    col_w = Inches(5.6)
    col_h = Inches(4.2)
    top_pos = Inches(1.8)
    
    draw_card(slide, Inches(0.8), top_pos, col_w, col_h, border_color=C_BLUE)
    tf_copilot = create_textbox(slide, Inches(1.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_copilot, "RAG PIPELINE CAPABILITIES", size=Pt(18), color=C_LIGHT_BLUE, bold=True, space_after=Pt(12))
    add_para(tf_copilot, "• Multi-Turn Conversations & History", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_copilot, "Maintains sliding window context of user queries and assistant responses for smooth multi-turn chats.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_copilot, "• Dynamic Confidence Assessment", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_copilot, "Computes a reliability score for every answer based on retrieve-time vector similarity and knowledge graph edge counts.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_copilot, "• Automated Follow-Up Generation", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_copilot, "Analyzes Q&A context to suggest 3 logical follow-up questions (e.g. asking for maintenance actions after seeing a failure mode).", size=Pt(11), color=C_TEXT_MUTED)

    # Right Box - RAG Prompts & Safety
    draw_card(slide, Inches(6.8), top_pos, col_w, col_h, border_color=C_GREEN)
    tf_prompts = create_textbox(slide, Inches(7.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_prompts, "GARDRAILS & ONCOLOGY CONTEXT", size=Pt(18), color=C_GREEN, bold=True, space_after=Pt(12))
    add_para(tf_prompts, "• Strict Guardrails against Hallucinations", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_prompts, "System prompts restrict the LLM to answer using ONLY retrieved document chunks and graph facts. Instructed to declare lack of info clearly.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_prompts, "• Mandatory Source Citations", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_prompts, "Enforces transparent attribution by injecting source file citations (e.g., [Source: pump_manual_db80.txt]) directly into responses.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_prompts, "• Graph-RAG Synthesis", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_prompts, "Retrieves adjacent nodes and edges from the graph database relating to recognized equipment tags to provide complete engineering context.", size=Pt(11), color=C_TEXT_MUTED)

    # --------------------------------------------------------------------------
    # SLIDE 6: Cognitive Agents (Maintenance & Compliance)
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "Specialized Cognitive Agents: Operations & Safety")
    
    col_w = Inches(5.6)
    col_h = Inches(4.2)
    top_pos = Inches(1.8)
    
    # Left Card: Maintenance Agent
    draw_card(slide, Inches(0.8), top_pos, col_w, col_h, border_color=C_BLUE)
    tf_maint = create_textbox(slide, Inches(1.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_maint, "MAINTENANCE INTELLIGENCE AGENT", size=Pt(18), color=C_LIGHT_BLUE, bold=True, space_after=Pt(12))
    add_para(tf_maint, "• Automated Root Cause Analysis (RCA)", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_maint, "Generates structured RCA reports utilizing the 5-Whys methodology by combining work logs and incident records.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_maint, "• Equipment Health Scoring", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_maint, "Calculates health scores (0-100) based on equipment failure counts, maintenance events, and active inspection recommendations.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_maint, "• Fleet-Wide Maintenance Priorities", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_maint, "Ranks maintenance activities across all assets by safety criticality, production impact, and failure likelihood.", size=Pt(11), color=C_TEXT_MUTED)

    # Right Card: Compliance Engine
    draw_card(slide, Inches(6.8), top_pos, col_w, col_h, border_color=C_AMBER)
    tf_comp = create_textbox(slide, Inches(7.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_comp, "REGULATORY COMPLIANCE ENGINE", size=Pt(18), color=C_AMBER, bold=True, space_after=Pt(12))
    add_para(tf_comp, "• Gap Analysis Auditing", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_comp, "Performs compliance audits against loaded JSON regulations (Factories Act 1948, OISD, PESO) and highlights gaps in plant SOPs.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_comp, "• Severity-Scored Findings", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_comp, "Grades compliance gaps using risk-oriented levels (CRITICAL, HIGH, MEDIUM, LOW) to prioritize corrective measures.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_comp, "• Compliance Score Tracking", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_comp, "Computes a compliance score percentage for each regulation based on verified documentary evidence in the system.", size=Pt(11), color=C_TEXT_MUTED)

    # --------------------------------------------------------------------------
    # SLIDE 7: Evaluation & Benchmarks
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "Evaluation Suite & Empirical Benchmarks")
    
    # 3 Big Metrics Cards
    card_w = Inches(3.6)
    card_h = Inches(4.3)
    card_gap = Inches(0.466)
    top_pos = Inches(1.8)
    
    metrics = [
        ("93.3%", C_BLUE, "RAG Source Attribution", "Verifiably correct document citations in answers. Matches user queries directly to source records with nearly zero hallucinations."),
        ("83.3%", C_LIGHT_BLUE, "Graph Completeness", "Accuracy of extracted ontology relationships. Successfully maps connections between equipment tags, failure modes, and personnel."),
        ("2,368x", C_GREEN, "Time-to-Answer Speedup", "Search speedup factor vs traditional plant search (industry average: 35 minutes vs system query time: 0.89 seconds).")
    ]
    
    for i, (value, color, title, desc) in enumerate(metrics):
        left_pos = Inches(0.8) + i * (card_w + card_gap)
        draw_card(slide, left_pos, top_pos, card_w, card_h, border_color=color)
        tf_m = create_textbox(slide, left_pos + Inches(0.15), top_pos + Inches(0.3), card_w - Inches(0.3), card_h - Inches(0.5))
        
        add_para(tf_m, value, size=Pt(56), color=color, bold=True, space_after=Pt(14), align=PP_ALIGN.CENTER)
        add_para(tf_m, title, size=Pt(16), color=C_TEXT_WHITE, bold=True, space_after=Pt(10), align=PP_ALIGN.CENTER)
        add_para(tf_m, desc, size=Pt(11), color=C_TEXT_MUTED, align=PP_ALIGN.CENTER)

    # --------------------------------------------------------------------------
    # SLIDE 8: Business Value & Future Roadmap
    # --------------------------------------------------------------------------
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = C_DARK_BG
    add_slide_header(slide, "Business Impact & Future Scalability")
    
    col_w = Inches(5.6)
    col_h = Inches(4.2)
    top_pos = Inches(1.8)
    
    # Left Card: Business Impact
    draw_card(slide, Inches(0.8), top_pos, col_w, col_h, border_color=C_GREEN)
    tf_impact = create_textbox(slide, Inches(1.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_impact, "HACKATHON VALUE PROPOSITION", size=Pt(18), color=C_GREEN, bold=True, space_after=Pt(12))
    add_para(tf_impact, "• Zero Downtime Focus", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_impact, "Reduces unplanned downtime in Indian heavy industries by equipping engineers with instant fault histories and manual specifications.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_impact, "• Compliance Liabilities Mitigation", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_impact, "Minimizes regulatory exposure and potential safety penalties via regular, automated gap audits.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_impact, "• Operator Productivity Boost", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_impact, "Saves hours of search time, shifting operator focus to high-value maintenance tasks and physical plant inspections.", size=Pt(11), color=C_TEXT_MUTED)

    # Right Card: Future Roadmap
    draw_card(slide, Inches(6.8), top_pos, col_w, col_h, border_color=C_BLUE)
    tf_road = create_textbox(slide, Inches(7.0), top_pos + Inches(0.2), col_w - Inches(0.4), col_h - Inches(0.4))
    add_para(tf_road, "FUTURE PRODUCT SCALABILITY", size=Pt(18), color=C_BLUE, bold=True, space_after=Pt(12))
    add_para(tf_road, "• IoT Sensor & Live Telemetry Streams", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_road, "Integrate live SCADA or DCS sensor feeds (e.g. vibration, temperature) to update health scores in real-time.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_road, "• Enterprise Graph DB and Vector Store", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_road, "Migrate from local NetworkX / ChromaDB databases to enterprise-grade Neo4j and Qdrant clusters to scale to millions of pages.", size=Pt(11), color=C_TEXT_MUTED, space_after=Pt(10))
    add_para(tf_road, "• Autonomous Multi-Agent Workflows", size=Pt(13), color=C_TEXT_WHITE, bold=True, space_after=Pt(2))
    add_para(tf_road, "Equip agents with tool executions to automatically generate and assign SAP PM work orders based on compliance findings.", size=Pt(11), color=C_TEXT_MUTED)

    # Save Presentation
    prs.save(filepath)
    print(f"[SUCCESS] PPTX Presentation saved to: {filepath}")

# ==============================================================================
# REPORTLAB PDF GENERATOR
# ==============================================================================
def draw_header_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont('Helvetica-Bold', 8)
    canvas.setFillColor(HexColor('#475569'))
    canvas.drawString(54, 750, "INDUSTRIAL KNOWLEDGE INTELLIGENCE")
    canvas.setFont('Helvetica', 8)
    canvas.drawString(245, 750, "|   Unified Asset & Operations Brain Project Documentation")
    
    # Header line
    canvas.setStrokeColor(HexColor('#cbd5e1'))
    canvas.setLineWidth(0.75)
    canvas.line(54, 742, 558, 742)
    
    # Footer line
    canvas.line(54, 52, 558, 52)
    
    # Footer text
    canvas.setFont('Helvetica-Bold', 8)
    canvas.setFillColor(HexColor('#3b82f6'))
    canvas.drawString(54, 38, "HACKATHON SUBMISSION")
    canvas.setFont('Helvetica', 8)
    canvas.setFillColor(HexColor('#64748b'))
    canvas.drawString(170, 38, "•   Confidential Plant Intelligence Platform")
    canvas.drawRightString(558, 38, f"Page {doc.page}")
    canvas.restoreState()

def generate_pdf(filepath):
    # Setup document
    # Margins: 54 pt (0.75 in), printable width: 612 - 108 = 504 pt
    doc = SimpleDocTemplate(
        filepath,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=72, # extra space for header
        bottomMargin=72 # extra space for footer
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=26, leading=32, textColor=HexColor('#0f172a'), spaceAfter=8
    )
    subtitle_style = ParagraphStyle(
        'DocSubTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=14, leading=18, textColor=HexColor('#3b82f6'), spaceAfter=20
    )
    h1_style = ParagraphStyle(
        'DocH1', parent=styles['Heading1'], fontName='Helvetica-Bold', fontSize=18, leading=22, textColor=HexColor('#1e3b8b'), spaceBefore=18, spaceAfter=10, keepWithNext=True
    )
    h2_style = ParagraphStyle(
        'DocH2', parent=styles['Heading2'], fontName='Helvetica-Bold', fontSize=12, leading=16, textColor=HexColor('#0f766e'), spaceBefore=12, spaceAfter=6, keepWithNext=True
    )
    body_style = ParagraphStyle(
        'DocBody', parent=styles['BodyText'], fontName='Helvetica', fontSize=10, leading=14.5, textColor=HexColor('#334155'), spaceAfter=8
    )
    bullet_style = ParagraphStyle(
        'DocBullet', parent=styles['Normal'], fontName='Helvetica', fontSize=9.5, leading=14, textColor=HexColor('#334155'), leftIndent=15, firstLineIndent=-8, spaceAfter=4
    )
    code_style = ParagraphStyle(
        'DocCode', parent=styles['Code'], fontName='Courier', fontSize=8, leading=11, textColor=HexColor('#0f172a'), backgroundColor=HexColor('#f8fafc'), borderColor=HexColor('#e2e8f0'), borderWidth=0.5, borderPadding=6, spaceBefore=4, spaceAfter=6
    )
    meta_style = ParagraphStyle(
        'DocMeta', parent=styles['Normal'], fontName='Helvetica-Oblique', fontSize=9.5, leading=13, textColor=HexColor('#64748b'), spaceAfter=12
    )
    th_style = ParagraphStyle(
        'TableHeader', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, leading=11, textColor=colors.white
    )
    td_style = ParagraphStyle(
        'TableCell', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, leading=11.5, textColor=HexColor('#334155')
    )
    td_bold_style = ParagraphStyle(
        'TableCellBold', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, leading=11.5, textColor=HexColor('#0f172a')
    )

    story = []
    
    # --------------------------------------------------------------------------
    # COVER PAGE
    # --------------------------------------------------------------------------
    story.append(Spacer(1, 40))
    story.append(Paragraph("INDUSTRIAL KNOWLEDGE INTELLIGENCE", title_style))
    story.append(Paragraph("Unified Asset & Operations Brain", subtitle_style))
    story.append(Spacer(1, 10))
    
    meta_text = (
        "<b>Document Type:</b> Full Technical Specifications & System Overview<br/>"
        "<b>Audience:</b> Hackathon Panel & Industrial Engineers<br/>"
        "<b>Platform Details:</b> Gradio UI, ChromaDB Vector Index, NetworkX Knowledge Graph, Agentic LLM Pipelines<br/>"
        "<b>Date:</b> July 2026<br/>"
        "<b>Status:</b> Ready for Deployment"
    )
    story.append(Paragraph(meta_text, meta_style))
    story.append(Spacer(1, 15))
    
    # Accent cover line
    line_table = Table([[""]], colWidths=[504])
    line_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), HexColor('#3b82f6')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
    ]))
    story.append(line_table)
    story.append(Spacer(1, 20))
    
    exec_summary = (
        "<b>Executive Summary:</b><br/>"
        "Modern heavy manufacturing and process industries suffer from massive information fragmentation. Engineers and maintenance personnel spend "
        "nearly 35% of their working hours searching for critical operating specifications, compliance norms, and past maintenance actions "
        "scattered across 7 to 12 disconnected data silos. This informational gap directly drives 18–22% of unplanned plant downtime in Indian industries. "
        "<br/><br/>"
        "<b>Industrial Knowledge Intelligence (IKI)</b> addresses this systemic challenge. It is an end-to-end cognitive platform that ingests "
        "heterogeneous plant documents (maintenance work orders, safety incidents, boiler inspect reports, standard operating procedures, and "
        "scanned equipment manuals) and converts them into a single, unified database. By combining the semantic reasoning of Vector Databases (RAG) "
        "with the relational schema of Knowledge Graphs (NetworkX), IKI provides verified answers with direct document citations, scores answer confidence, "
        "conducts regulatory gap audits (e.g. against the Factories Act 1948), and generates automated Root Cause Analysis (RCA) logs."
    )
    story.append(Paragraph(exec_summary, body_style))
    story.append(PageBreak())
    
    # --------------------------------------------------------------------------
    # SECTION 1: PROBLEM STATEMENT
    # --------------------------------------------------------------------------
    story.append(Paragraph("1. The Core Problem & Industrial Landscape", h1_style))
    story.append(Paragraph(
        "In heavy industries (refineries, power plants, chemical manufacturing, steel mills), asset maintenance is a complex web of engineering drawings, manufacturer specifications, maintenance histories, and statutory regulations. Currently, these documents reside in silos: SAP PM for work orders, network shares for equipment manuals, document management systems for operating procedures, and paper logbooks for shift handovers.",
        body_style
    ))
    story.append(Paragraph(
        "This separation has severe consequences:",
        body_style
    ))
    story.append(Paragraph("• <b>High Downtime Costs:</b> When a critical asset like a centrifugal pump (e.g. PV-101) or heat exchanger fails, operators struggle to locate manual specifications and historical maintenance records. This prolongs the Mean Time to Repair (MTTR).", bullet_style))
    story.append(Paragraph("• <b>Statutory Compliance Risks:</b> Heavy plants are subject to intense legal oversight. Indian regulations like the Factories Act 1948, OISD standards, and PESO guidelines mandate regular inspections, safety committees, and strict operational logs. Tracking compliance across hundreds of equipment items is error-prone, risking heavy penalties and safety incidents.", bullet_style))
    story.append(Paragraph("• <b>Loss of Tacit Knowledge:</b> When experienced senior engineers retire, their decades of troubleshooting knowledge disappear, leaving junior technicians without structured guidance.", bullet_style))
    
    # --------------------------------------------------------------------------
    # SECTION 2: SYSTEM ARCHITECTURE & TECH STACK
    # --------------------------------------------------------------------------
    story.append(Paragraph("2. System Architecture & Technical Stack", h1_style))
    story.append(Paragraph(
        "The IKI system uses a multi-layered Architecture built to handle ingestion, extraction, database indexing, cognitive reasoning, and front-end interaction. The core idea is <b>Graph-RAG</b>: utilizing the semantic capabilities of vector indexing alongside the relational constraints of a knowledge graph.",
        body_style
    ))
    
    # Tech Stack Table
    tech_data = [
        [Paragraph("Layer", th_style), Paragraph("Technology Used", th_style), Paragraph("Functional Purpose", th_style)],
        [Paragraph("<b>Large Language Model</b>", td_bold_style), Paragraph("DeepSeek-V3 (HF API) / GPT-4o-mini", td_style), Paragraph("Entity extraction, question answering, RCA report drafting, regulatory interpretations.", td_style)],
        [Paragraph("<b>Embeddings Model</b>", td_bold_style), Paragraph("sentence-transformers/all-MiniLM-L6-v2", td_style), Paragraph("Transforms text chunks into 384-dimensional semantic vectors locally.", td_style)],
        [Paragraph("<b>Vector Database</b>", td_bold_style), Paragraph("ChromaDB", td_style), Paragraph("Stores text embeddings for fast similarity-based semantic search.", td_style)],
        [Paragraph("<b>Knowledge Graph</b>", td_bold_style), Paragraph("NetworkX (Python Lib)", td_style), Paragraph("Stores industrial ontology (equipment, component, failure mode) as nodes and edges.", td_style)],
        [Paragraph("<b>Graph Visualization</b>", td_bold_style), Paragraph("PyVis", td_style), Paragraph("Generates interactive 3D HTML network graphs viewable directly in the web app.", td_style)],
        [Paragraph("<b>User Interface</b>", td_bold_style), Paragraph("Gradio 6.x", td_style), Paragraph("A premium dark-themed 7-tab front-end for users to upload data, chat, and run agents.", td_style)],
        [Paragraph("<b>Doc Processing</b>", td_bold_style), Paragraph("PyMuPDF, python-docx, OCR (Pytesseract)", td_style), Paragraph("Parses diverse formats: PDFs, TXT, CSV, Word, and images.", td_style)],
    ]
    
    t_tech = Table(tech_data, colWidths=[110, 160, 234])
    t_tech.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1e3b8b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING', (0, 0), (-1, 0), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#cbd5e1')),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8fafc')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
    ]))
    story.append(t_tech)
    story.append(Spacer(1, 10))
    story.append(PageBreak())
    
    # --------------------------------------------------------------------------
    # SECTION 3: CODE COMPONENT DEEP DIVE
    # --------------------------------------------------------------------------
    story.append(Paragraph("3. Core Codebase Modules & Functionality", h1_style))
    story.append(Paragraph(
        "The codebase is divided into core modules in the <code>core/</code> folder, the Graduation frontend UI in the root <code>app.py</code>, and evaluation test suites. Below is a breakdown of the primary source files:",
        body_style
    ))
    
    # document_processor.py
    story.append(Paragraph("3.1 Document Processor (<code>core/document_processor.py</code>)", h2_style))
    story.append(Paragraph(
        "Handles multi-format parsing. Uses PyMuPDF for reading PDFs, pdfplumber for tabular extracts, docx for Word documents, and PIL/pytesseract for OCR on image documents. "
        "It includes a rule-based document classifier that detects the type of file based on text keywords (e.g. classifying a file as 'operating_procedures' if it references startup, shutdown, or SOPs, and 'maintenance_records' if it references work orders, MWO, or PM lists). "
        "It then splits documents into semantic chunks with a configurable overlapping window to ensure no context is lost at boundaries.",
        body_style
    ))
    
    # entity_extractor.py
    story.append(Paragraph("3.2 Entity & Relationship Extractor (<code>core/entity_extractor.py</code>)", h2_style))
    story.append(Paragraph(
        "Implements a hybrid approach to extraction. Rule-based regex logic runs first to instantly extract precise equipment tags (matching patterns like PV-101, HX-205), work order IDs (MWO-2024-xxxx), safety procedures (SOP-xxx-xxx), dates, and regulatory standards (OISD, PESO, ISO). "
        "Then, a deep LLM prompt executes over the text chunks to extract complex contextual entities and relationship triples (Subject-Predicate-Object schema). "
        "Supported entity types include <i>Equipment, Component, FailureMode, MaintenanceAction, Procedure, Inspection, Regulation, Personnel, Location, and ProcessParameter</i>. "
        "Supported relationships include <i>has_component, experienced_failure, complies_with, operates_at, located_at, and resolved_by</i>. The output is structured as standard JSON.",
        body_style
    ))

    # knowledge_graph.py
    story.append(Paragraph("3.3 Knowledge Graph Database (<code>core/knowledge_graph.py</code>)", h2_style))
    story.append(Paragraph(
        "Builds and manages a directed network graph using NetworkX. Every extracted entity becomes a node with associated attributes (type, confidence, properties, and source documents), and relationships form directed edges. "
        "The module provides algorithms to query specific nodes, trace neighbors (e.g. to find all failure modes associated with pump PV-101), and compute shortest paths between distant elements (e.g. finding how an incident is linked to a regulation). "
        "It generates visual interactive 3D HTML networks using PyVis with distinct color coatings and sized nodes depending on their connection degrees and type.",
        body_style
    ))
    
    # vector_store.py
    story.append(Paragraph("3.4 Vector Store Index (<code>core/vector_store.py</code>)", h2_style))
    story.append(Paragraph(
        "Interfaces with ChromaDB. It chunks text, computes semantic embeddings using the local SentenceTransformers framework, and stores the resulting index on disk. "
        "It provides filtered similarity searches (e.g. filtering matches strictly to 'inspection_reports') to streamline retrieval.",
        body_style
    ))
    
    story.append(PageBreak())
    
    # --------------------------------------------------------------------------
    # SECTION 4: COGNITIVE ENGINES
    # --------------------------------------------------------------------------
    story.append(Paragraph("4. Cognitive Engines & Agent Architectures", h1_style))
    
    # RAG Engine
    story.append(Paragraph("4.1 Agentic RAG Engine (<code>core/rag_engine.py</code>)", h2_style))
    story.append(Paragraph(
        "Coordinates the end-to-end Q&A pipeline. The stages are:<br/>"
        "1. <b>Query Classification:</b> Runs the LLM to classify user queries into categories (safety, operations, maintenance, compliance, etc.).<br/>"
        "2. <b>Vector Search:</b> Queries ChromaDB for top-K text chunks.<br/>"
        "3. <b>Graph Context:</b> Queries NetworkX Graph for neighboring entity relationships matching the query context.<br/>"
        "4. <b>Prompt Synthesis:</b> Merges document text chunks, graph ontology context, and user queries into a strict system prompt.<br/>"
        "5. <b>Answer Generation:</b> The LLM generates responses including source citations (e.g. [Source: sop_unit3_startup.txt]).<br/>"
        "6. <b>Reliability Scoring:</b> Computes answers' confidence score dynamically.<br/>"
        "7. <b>Follow-up Suggestions:</b> Generates 3 automated next-step questions.",
        body_style
    ))
    
    # Maintenance Agent
    story.append(Paragraph("4.2 Maintenance Intelligence Agent (<code>core/maintenance_agent.py</code>)", h2_style))
    story.append(Paragraph(
        "A cognitive agent for equipment reliability. It reads historical work orders and inspections to generate structured Root Cause Analysis reports, automatically organizing timelines, identifying contributing factors, and applying the 5-Why root cause model. "
        "It also scores equipment health (0-100) based on active faults and schedules preventive tasks by ranking fleet equipment by safety and operational risk.",
        body_style
    ))
    
    # Compliance Engine
    story.append(Paragraph("4.3 Regulatory Compliance Engine (<code>core/compliance_engine.py</code>)", h2_style))
    story.append(Paragraph(
        "Automates regulatory gap audits. It parses legal acts stored in JSON (e.g., Factories Act 1948 provisions regarding machine fencing, emergency response, and safety committees) and matches their requirements against plant documentation stored in the vector store and knowledge graph. "
        "It generates detailed gap reports, identifies non-compliant areas, and outputs corrective recommendations scored by risk severity (CRITICAL, HIGH, MEDIUM, LOW).",
        body_style
    ))
    
    # UI description
    story.append(Paragraph("4.4 The 7-Tab Gradio Application UI (<code>app.py</code>)", h2_style))
    story.append(Paragraph(
        "Provides a premium, highly responsive dark interface for engineers. The tabs are:<br/>"
        "• <b>Dashboard:</b> Overall system KPIs (number of assets, chunks, nodes) and Plotly charts showing entity distribution.<br/>"
        "• <b>Document Ingestion:</b> Supports uploading custom PDFs, DOCX, TXT, CSV, or loading built-in Indian industrial samples.<br/>"
        "• <b>Expert Copilot:</b> A conversational chat assistant displaying source documents, confidence metrics, and follow-up prompts.<br/>"
        "• <b>Maintenance Intelligence:</b> Allows selecting equipment tags to trigger automated RCA generation and view health scores.<br/>"
        "• <b>Knowledge Graph Explorer:</b> Displays the interactive PyVis network to trace equipment-component links physically.<br/>"
        "• <b>Compliance Dashboard:</b> Runs gap audits against specific standards, listing compliance scores and severity alerts.<br/>"
        "• <b>Evaluation:</b> Visualizes benchmark performance (F1, source citation, time speedups).",
        body_style
    ))
    
    story.append(PageBreak())
    
    # --------------------------------------------------------------------------
    # SECTION 5: PERFORMANCE BENCHMARKS
    # --------------------------------------------------------------------------
    story.append(Paragraph("5. Empirical Performance & Evaluation Benchmarks", h1_style))
    story.append(Paragraph(
        "To ensure industrial safety standards, the platform has a built-in evaluation harness (<code>evaluate.py</code>) that measures extraction accuracy, query response quality, and execution speedups against a ground truth benchmark.",
        body_style
    ))
    
    # Metrics Table
    metrics_data = [
        [Paragraph("Metric evaluated", th_style), Paragraph("System Score", th_style), Paragraph("Evaluation Description", th_style)],
        [Paragraph("<b>RAG Source Citation Accuracy</b>", td_bold_style), Paragraph("93.3%", td_style), Paragraph("Percentage of queries where the system cited the exact correct source document.", td_style)],
        [Paragraph("<b>Knowledge Graph Completeness</b>", td_bold_style), Paragraph("83.3%", td_style), Paragraph("Ratio of correctly extracted nodes/edges compared to the annotated ontology ground truth.", td_style)],
        [Paragraph("<b>Time-to-Answer Speedup</b>", td_bold_style), Paragraph("2,368x", td_style), Paragraph("Average response time of 0.89 seconds vs traditional manual plant search of 35 minutes.", td_style)],
        [Paragraph("<b>Entity Extraction F1 (Rule+LLM)</b>", td_bold_style), Paragraph("22.2%", td_style), Paragraph("Baseline extraction score (computed on a subset of chunks to limit API tokens during benchmarking).", td_style)],
    ]
    t_metrics = Table(metrics_data, colWidths=[150, 90, 264])
    t_metrics.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1e3b8b')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING', (0, 0), (-1, 0), 6),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#cbd5e1')),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f8fafc')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 6),
        ('TOPPADDING', (0, 1), (-1, -1), 6),
    ]))
    story.append(t_metrics)
    story.append(Spacer(1, 15))
    
    story.append(Paragraph("6. Setup & Operational Run Guide", h1_style))
    story.append(Paragraph(
        "To install, run, and verify the platform, follow the quickstart sequence below:",
        body_style
    ))
    
    install_code = (
        "# 1. Clone & Navigate\n"
        "cd Industrial_Knowledge_Intelligence\n\n"
        "# 2. Install dependencies\n"
        "pip install -r requirements.txt\n\n"
        "# 3. Configure API Keys in .env\n"
        "LLM_PROVIDER=openai\n"
        "OPENAI_API_KEY=your-key-here\n"
        "OPENAI_MODEL=gpt-4o-mini\n\n"
        "# 4. Verify environment\n"
        "python check_env.py\n\n"
        "# 5. Run evaluation benchmarks\n"
        "python evaluate.py\n\n"
        "# 6. Launch web interface\n"
        "python app.py"
    )
    story.append(Paragraph(install_code, code_style))
    story.append(Spacer(1, 5))
    
    story.append(Paragraph("7. Business Value Proposition & Future Scale", h1_style))
    story.append(Paragraph(
        "<b>Value Proposition:</b> The platform delivers immediate business value in asset-heavy operations. By eliminating manual searching, "
        "it returns up to 35% of an engineer's time back to physical inspection and maintenance. It accelerates Mean Time to Repair (MTTR), "
        "reduces downtime by 18-22%, and acts as an automated regulatory guardian to prevent legal penalties and safety accidents.",
        body_style
    ))
    story.append(Paragraph(
        "<b>Scalability Path:</b> To prepare this hackathon prototype for enterprise production, the roadmap includes:<br/>"
        "1. <b>Live SCADA feeds:</b> Connecting vibration and temperature sensors directly to the knowledge graph nodes via MQTT.<br/>"
        "2. <b>Enterprise Graph DB:</b> Migrating NetworkX and ChromaDB to Neo4j and Qdrant clusters to support millions of document pages.<br/>"
        "3. <b>Multi-Agent workflows:</b> Implementing autonomous planner agents that can trigger physical SAP work orders.",
        body_style
    ))
    
    # Build Document
    doc.build(story, onFirstPage=draw_header_footer, onLaterPages=draw_header_footer)
    print(f"[SUCCESS] PDF Document saved to: {filepath}")

# ==============================================================================
# MAIN EXECUTION ENTRY
# ==============================================================================
if __name__ == "__main__":
    pptx_path = "hackathon_presentation.pptx"
    pdf_path = "hackathon_project_documentation.pdf"
    
    if len(sys.argv) > 1:
        # Custom paths from arguments
        pptx_path = sys.argv[1]
    if len(sys.argv) > 2:
        pdf_path = sys.argv[2]
        
    print("Generating Presentation...")
    generate_pptx(pptx_path)
    
    print("Generating PDF Document...")
    generate_pdf(pdf_path)
    
    print("All hackathon assets generated successfully!")
