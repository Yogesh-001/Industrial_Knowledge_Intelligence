# ⚙️ Industrial Knowledge Intelligence
## Unified Asset & Operations Brain

AI-powered platform that ingests heterogeneous industrial documents — maintenance records, inspection reports, operating procedures, equipment manuals, incident reports — and makes their collective intelligence queryable, actionable, and continuously updated.

> **Problem**: Professionals in asset-intensive industries spend **35% of working hours** searching for information across 7–12 disconnected document systems. This fragmentation contributes to **18–22% of unplanned downtime** in Indian heavy industry.
>
> **Solution**: A unified Agentic RAG + Knowledge Graph system that connects industrial knowledge across document silos, enabling instant cross-functional discovery, automated compliance checking, and predictive maintenance intelligence.

---

## 🎯 Key Features

| Feature | Description |
|---------|-------------|
| **📥 Universal Document Ingestion** | Multi-format processing (PDF, TXT, CSV, DOCX, images with OCR) with automatic document classification |
| **🏷️ Entity Extraction** | Hybrid AI + rule-based extraction of equipment tags, failure modes, personnel, regulations (13 entity types) |
| **🕸️ Knowledge Graph** | Interactive NetworkX graph with industrial ontology (13 entity types, 15 relationship types) with PyVis visualization |
| **🤖 Expert Copilot** | RAG-powered conversational AI with source citations, confidence scoring, and follow-up suggestions |
| **🔧 Maintenance Intelligence** | Root Cause Analysis generation, equipment health scoring, failure pattern analysis |
| **📋 Compliance Engine** | Gap analysis against Factory Act 1948, OISD Standards, PESO regulations with severity-scored findings |
| **📊 Evaluation Benchmarks** | Built-in evaluation framework with precision/recall/F1, keyword coverage, and time-to-answer metrics |

---

## 📸 Screenshots

### Document Ingestion
Upload and process industrial documents with automatic entity extraction and knowledge graph building.

![Document Ingestion — Sample data loaded with entity extraction results](screenshots/document_ingestion.png)

### Expert Copilot (RAG Chat)
Ask questions about your industrial documents and get cited, structured answers powered by RAG.

![Expert Copilot — RAG-powered Q&A with source citations](screenshots/rag_copilot_query.png)

![Expert Copilot — Confidence scores, source attribution, and follow-up suggestions](screenshots/rag_copilot_sources.png)

### Knowledge Graph Explorer
Interactive visualization of extracted entities and relationships across all ingested documents.

![Knowledge Graph — Interactive PyVis visualization with entity statistics](screenshots/knowledge_graph.png)

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**
- **API Key**: HuggingFace token (free) OR OpenAI API key

### Installation

```bash
# 1. Clone the repository
git clone <repo-url>
cd Industrial_Knowledge_Intelligence

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure API key
cp .env.example .env
# Edit .env and add your API token (see Configuration section below)

# 4. Launch the application
python app.py
```

The app will start at **http://localhost:7860**

---

## ⚙️ Configuration

Edit the `.env` file with your preferred LLM provider:

### Option A: HuggingFace (Free tier)
```env
LLM_PROVIDER=huggingface
HF_API_TOKEN=hf_your_token_here
HF_PROVIDER=novita
HF_MODEL_ID=deepseek-ai/DeepSeek-V3-0324
```

### Option B: OpenAI (Recommended for best quality)
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your_key_here
OPENAI_MODEL=gpt-4o-mini
```

---

## 📋 How to Run Each Component

### 1. Main Application (UI)
```bash
python app.py
```
Opens the 7-tab Gradio interface at `http://localhost:7860`:
- **Dashboard** — System overview and metrics
- **Document Ingestion** — Upload files or load sample data
- **Expert Copilot** — Ask questions about ingested documents
- **Maintenance Intelligence** — Root cause analysis and equipment health
- **Knowledge Graph** — Interactive graph visualization
- **Compliance Dashboard** — Regulatory gap analysis
- **Evaluation** — View benchmark results

### 2. Evaluation Benchmarks
```bash
python evaluate.py
```
Runs the full evaluation suite:
- **Entity Extraction Accuracy** — Precision, Recall, F1 against ground truth
- **RAG Query Quality** — 10 benchmark questions with keyword coverage scoring
- **Knowledge Graph Completeness** — Node/edge coverage and relationship verification
- **Time-to-Answer** — Speedup vs traditional search (industry avg: 35 min → system avg: <5s)

Results are saved to `data/evaluation_results.json` and viewable in the Evaluation tab of the UI.

### 3. Environment Check
```bash
python check_env.py
```
Verifies all dependencies, API keys, model connectivity, and compatibility.

### 4. Demo Workflow (Recommended for Judges)

```bash
# Step 1: Verify setup
python check_env.py

# Step 2: Run evaluation benchmarks
python evaluate.py

# Step 3: Launch the app
python app.py

# Step 4: In the UI:
#   → Go to "Document Ingestion" tab → Click "Load Sample Data"
#   → Go to "Expert Copilot" tab → Ask: "What failures has pump PV-101 experienced?"
#   → Go to "Knowledge Graph" tab → Click "Visualize"
#   → Go to "Compliance" tab → Select "Factory Act 1948" → Run analysis
#   → Go to "Evaluation" tab → Click "Load Evaluation Results"
```

---

## 🏗️ Architecture

```
                    ┌─────────────────────────────────┐
                    │   Gradio UI (7-tab Interface)    │
                    └──────────────┬──────────────────┘
                                   │
            ┌──────────────────────┼──────────────────────┐
            │                      │                      │
    ┌───────▼───────┐    ┌────────▼────────┐    ┌────────▼────────┐
    │  Expert        │    │  Maintenance    │    │  Compliance     │
    │  Copilot (RAG) │    │  Agent (RCA)    │    │  Engine         │
    └───────┬───────┘    └────────┬────────┘    └────────┬────────┘
            │                      │                      │
    ┌───────▼──────────────────────▼──────────────────────▼───────┐
    │                    LLM Client Abstraction                    │
    │           (HuggingFace InferenceClient / OpenAI)             │
    └───────┬──────────────────────┬──────────────────────────────┘
            │                      │
    ┌───────▼───────┐    ┌────────▼────────┐
    │  ChromaDB     │    │  Knowledge      │
    │  Vector Store │    │  Graph (NetworkX)│
    │  (Embeddings) │    │  (Entities+Rels) │
    └───────┬───────┘    └────────┬────────┘
            │                      │
    ┌───────▼──────────────────────▼──────────────────────────────┐
    │                   Document Processor                         │
    │    PDF │ TXT │ CSV │ DOCX │ Image (OCR)                      │
    │    + Entity Extractor (Regex + LLM Hybrid)                   │
    └──────────────────────────────────────────────────────────────┘
```

### Data Flow
1. **Ingest** → Documents are parsed, chunked, and classified
2. **Extract** → Entities and relationships extracted (regex + LLM)
3. **Index** → Chunks embedded in ChromaDB; entities added to Knowledge Graph
4. **Query** → User question → classify → retrieve from vector store → enrich with graph context → LLM generates answer with citations
5. **Analyze** → Specialized agents for RCA, compliance gaps, and health scoring

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **LLM** | DeepSeek-V3 via HuggingFace / OpenAI GPT-4o-mini | Text generation, entity extraction, analysis |
| **Embeddings** | sentence-transformers (all-MiniLM-L6-v2) | Document chunk embeddings |
| **Vector DB** | ChromaDB | Semantic search and retrieval |
| **Knowledge Graph** | NetworkX + PyVis | Entity-relationship storage and visualization |
| **UI** | Gradio 6.x | 7-tab premium dark interface |
| **Document Processing** | PyMuPDF, pdfplumber, python-docx, pytesseract | Multi-format parsing |
| **Visualization** | Plotly | Interactive charts and metrics |

---

## 📂 Project Structure

```
Industrial_Knowledge_Intelligence/
├── app.py                     # Main Gradio application (7-tab UI)
├── config.py                  # Settings, LLM abstraction, constants
├── evaluate.py                # Evaluation benchmark suite
├── check_env.py               # Environment & dependency checker
├── requirements.txt           # Python dependencies
├── .env.example               # Environment variable template
│
├── core/                      # Core AI modules
│   ├── document_processor.py  # Multi-format document ingestion & classification
│   ├── entity_extractor.py    # Hybrid entity extraction (regex + LLM)
│   ├── knowledge_graph.py     # NetworkX knowledge graph management
│   ├── vector_store.py        # ChromaDB vector storage & search
│   ├── rag_engine.py          # Multi-stage RAG query pipeline
│   ├── maintenance_agent.py   # Root Cause Analysis & health scoring
│   └── compliance_engine.py   # Regulatory gap analysis engine
│
├── data/
│   ├── sample_documents/      # 5 realistic industrial documents
│   │   ├── maintenance_records/   # Work orders (MWO-2024-xxxx)
│   │   ├── incident_reports/      # Incident investigations
│   │   ├── inspection_reports/    # Statutory inspections
│   │   ├── operating_procedures/  # SOPs & emergency procedures
│   │   └── equipment_manuals/     # Equipment technical manuals
│   ├── regulations/           # Indian regulatory requirements (JSON)
│   │   └── factory_act.json   # Factories Act 1948 provisions
│   └── evaluation_benchmark.json  # Ground truth for benchmarks
│
├── ui/
│   └── styles.py              # Premium CSS & Gradio theme
│
└── utils/
    ├── helpers.py             # Text processing, JSON parsing utilities
    └── logger.py              # Logging configuration

screenshots/                   # UI screenshots for documentation
    ├── document_ingestion.png
    ├── knowledge_graph.png
    ├── rag_copilot_query.png
    └── rag_copilot_sources.png
```

---

## 📊 Evaluation Metrics

The platform includes a built-in evaluation framework measuring 5 dimensions:

| Metric | Description | Measurement |
|--------|-------------|-------------|
| **Entity Extraction F1** | Precision/Recall against annotated ground truth | Per entity type across 4 document types |
| **RAG Keyword Coverage** | Expected answer keywords found in generated response | 10 domain-expert benchmark questions |
| **Source Attribution** | Correct source documents cited in answers | Per-query verification |
| **Knowledge Graph Completeness** | Expected nodes and relationships present | 12 expected relationships, 40+ expected nodes |
| **Time-to-Answer Speedup** | Response time vs traditional manual search | System avg vs industry 35-min average |

Run `python evaluate.py` to generate scores, then view them in the **Evaluation** tab of the UI.

---

## 🏭 Sample Data

The system ships with 5 realistic Indian industrial documents:

| Document | Type | Content |
|----------|------|---------|
| `work_orders_2024.txt` | Maintenance Records | 3 work orders: pump bearing failure, heat exchanger gasket leak, compressor PM |
| `incident_reports_2024.txt` | Incident Reports | Emergency trip investigation (5-Why RCA), chemical burn near-miss |
| `inspection_reports_2024.txt` | Inspection Reports | Boiler statutory inspection, pressure vessel 5-yearly inspection |
| `sop_unit3_startup.txt` | Operating Procedures | CDU startup procedure, emergency shutdown procedure |
| `pump_manual_db80.txt` | Equipment Manuals | Centrifugal pump technical specifications |

All documents use authentic Indian industrial context (Kirloskar, Thermax, L&T, OISD, PESO, BIS).

---

## 👥 Team

Built for the Industrial Knowledge Intelligence Hackathon.
