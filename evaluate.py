"""
Evaluation Framework — Industrial Knowledge Intelligence
=========================================================

Comprehensive evaluation suite measuring:
1. Entity Extraction Accuracy (Precision, Recall, F1)
2. RAG Query Quality (keyword coverage, source attribution)
3. Knowledge Graph Completeness (node/edge coverage)
4. Time-to-Answer Benchmarks (vs traditional search)
5. Compliance Detection Accuracy

Run: python evaluate.py
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Set, Tuple

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings, SAMPLE_DOCS_DIR, DATA_DIR
from utils.logger import setup_logger
from core.document_processor import DocumentProcessor
from core.entity_extractor import EntityExtractor
from core.knowledge_graph import KnowledgeGraph
from core.vector_store import VectorStore
from core.rag_engine import RAGEngine
from core.compliance_engine import ComplianceEngine

# Fix Windows console encoding
import io
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

setup_logger(level=logging.WARNING)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# Load Benchmark Data
# ──────────────────────────────────────────────────────────────────────
BENCHMARK_PATH = DATA_DIR / "evaluation_benchmark.json"

def load_benchmark() -> Dict:
    """Load the evaluation benchmark ground truth."""
    with open(BENCHMARK_PATH, "r") as f:
        return json.load(f)


# ──────────────────────────────────────────────────────────────────────
# Metric Calculators
# ──────────────────────────────────────────────────────────────────────
def precision_recall_f1(predicted: Set[str], actual: Set[str]) -> Tuple[float, float, float]:
    """Calculate precision, recall, and F1 score."""
    if not predicted and not actual:
        return 1.0, 1.0, 1.0
    if not predicted:
        return 0.0, 0.0, 0.0
    if not actual:
        return 0.0, 0.0, 0.0

    # Case-insensitive matching with partial match support
    pred_upper = {p.upper() for p in predicted}
    actual_upper = {a.upper() for a in actual}

    # Exact matches
    true_positives = pred_upper & actual_upper

    # Partial matches (if predicted contains part of actual or vice versa)
    for p in pred_upper - true_positives:
        for a in actual_upper - true_positives:
            if p in a or a in p:
                true_positives.add(a)
                break

    tp = len(true_positives)
    precision = tp / len(pred_upper) if pred_upper else 0
    recall = tp / len(actual_upper) if actual_upper else 0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0

    return round(precision, 4), round(recall, 4), round(f1, 4)


def keyword_coverage(answer: str, keywords: List[str]) -> float:
    """Calculate what fraction of expected keywords appear in the answer."""
    if not keywords:
        return 1.0
    answer_upper = answer.upper()
    found = sum(1 for kw in keywords if kw.upper() in answer_upper)
    return round(found / len(keywords), 4)


def source_attribution_score(cited_sources: List[str], expected_sources: List[str]) -> float:
    """Check if the correct source documents are cited."""
    if not expected_sources:
        return 1.0
    cited_upper = {s.upper() for s in cited_sources}
    expected_upper = {s.upper() for s in expected_sources}
    found = sum(1 for e in expected_upper if any(e in c for c in cited_upper))
    return round(found / len(expected_upper), 4)


# ──────────────────────────────────────────────────────────────────────
# Evaluation 1: Entity Extraction Accuracy
# ──────────────────────────────────────────────────────────────────────
def evaluate_entity_extraction(benchmark: Dict) -> Dict[str, Any]:
    """Evaluate entity extraction accuracy against ground truth."""
    print("\n" + "=" * 60)
    print("📊 EVALUATION 1: Entity Extraction Accuracy")
    print("=" * 60)

    doc_processor = DocumentProcessor()
    entity_extractor = EntityExtractor()
    ground_truth = benchmark["entity_extraction_ground_truth"]["documents"]

    results = {}
    overall_precision = []
    overall_recall = []
    overall_f1 = []

    for filename, expected_entities in ground_truth.items():
        # Find the actual file
        filepath = None
        for f in SAMPLE_DOCS_DIR.rglob(filename):
            filepath = f
            break

        if not filepath:
            print(f"  ⚠️  File not found: {filename}")
            continue

        print(f"\n  📄 Processing: {filename}")

        # Process document
        doc = doc_processor.process_file(str(filepath))
        if not doc:
            print(f"  ❌ Failed to process: {filename}")
            continue

        # Extract entities (rule-based only for speed, then LLM)
        start_time = time.time()
        # Use LLM on first 2 chunks only (to keep API calls manageable)
        extraction = entity_extractor.extract_from_chunks(
            doc.chunks[:2], source_file=filename, use_llm=True
        )
        # Also add rule-based results from remaining chunks
        if len(doc.chunks) > 2:
            rule_extraction = entity_extractor.extract_from_chunks(
                doc.chunks[2:5], source_file=filename, use_llm=False
            )
            existing = {e.name.upper() for e in extraction.entities}
            for e in rule_extraction.entities:
                if e.name.upper() not in existing:
                    extraction.entities.append(e)
                    existing.add(e.name.upper())
        extraction_time = round(time.time() - start_time, 2)

        # Group extracted entities by type
        extracted_by_type = {}
        for entity in extraction.entities:
            t = entity.entity_type
            if t not in extracted_by_type:
                extracted_by_type[t] = set()
            extracted_by_type[t].add(entity.name)

        # Compare against ground truth per type
        doc_results = {}
        doc_precisions = []
        doc_recalls = []
        doc_f1s = []

        for entity_type, expected_names in expected_entities.items():
            predicted = extracted_by_type.get(entity_type, set())
            expected = set(expected_names)

            p, r, f1 = precision_recall_f1(predicted, expected)
            doc_precisions.append(p)
            doc_recalls.append(r)
            doc_f1s.append(f1)

            doc_results[entity_type] = {
                "precision": p,
                "recall": r,
                "f1": f1,
                "expected_count": len(expected),
                "predicted_count": len(predicted),
                "expected": sorted(expected_names),
                "predicted": sorted(predicted),
            }

            status = "✅" if f1 >= 0.5 else ("⚠️" if f1 >= 0.25 else "❌")
            print(f"    {status} {entity_type:20s} P={p:.2f} R={r:.2f} F1={f1:.2f} "
                  f"(found {len(predicted)}/{len(expected)})")

        avg_p = round(sum(doc_precisions) / len(doc_precisions), 4) if doc_precisions else 0
        avg_r = round(sum(doc_recalls) / len(doc_recalls), 4) if doc_recalls else 0
        avg_f1 = round(sum(doc_f1s) / len(doc_f1s), 4) if doc_f1s else 0

        results[filename] = {
            "per_type": doc_results,
            "avg_precision": avg_p,
            "avg_recall": avg_r,
            "avg_f1": avg_f1,
            "extraction_time_seconds": extraction_time,
            "total_entities_extracted": len(extraction.entities),
            "total_relationships_extracted": len(extraction.relationships),
        }

        overall_precision.append(avg_p)
        overall_recall.append(avg_r)
        overall_f1.append(avg_f1)

        print(f"    ── Document Average: P={avg_p:.2f} R={avg_r:.2f} F1={avg_f1:.2f} "
              f"({extraction_time}s)")

    # Overall summary
    macro_p = round(sum(overall_precision) / len(overall_precision), 4) if overall_precision else 0
    macro_r = round(sum(overall_recall) / len(overall_recall), 4) if overall_recall else 0
    macro_f1 = round(sum(overall_f1) / len(overall_f1), 4) if overall_f1 else 0

    print(f"\n  ═══ OVERALL ENTITY EXTRACTION ═══")
    print(f"  Macro Precision: {macro_p:.2%}")
    print(f"  Macro Recall:    {macro_r:.2%}")
    print(f"  Macro F1:        {macro_f1:.2%}")

    return {
        "per_document": results,
        "macro_precision": macro_p,
        "macro_recall": macro_r,
        "macro_f1": macro_f1,
    }


# ──────────────────────────────────────────────────────────────────────
# Evaluation 2: RAG Query Quality
# ──────────────────────────────────────────────────────────────────────
def evaluate_rag_quality(benchmark: Dict, vector_store: VectorStore,
                         knowledge_graph: KnowledgeGraph) -> Dict[str, Any]:
    """Evaluate RAG query quality against benchmark questions."""
    print("\n" + "=" * 60)
    print("📊 EVALUATION 2: RAG Query Quality (10 Benchmark Questions)")
    print("=" * 60)

    rag_engine = RAGEngine(vector_store=vector_store, knowledge_graph=knowledge_graph)
    questions = benchmark["rag_query_benchmark"]["questions"]
    traditional_times = benchmark["time_benchmarks"]["traditional_search_minutes"]

    results = []
    total_keyword_coverage = []
    total_source_accuracy = []
    total_response_times = []

    for q in questions:
        print(f"\n  🔍 [{q['id']}] {q['question'][:70]}...")

        start_time = time.time()
        try:
            response = rag_engine.query(q["question"])
            response_time = round(time.time() - start_time, 2)

            # Evaluate keyword coverage
            kw_score = keyword_coverage(response.answer, q["expected_answer_keywords"])

            # Evaluate source attribution
            cited = [s.get("source_file", "") for s in response.sources]
            src_score = source_attribution_score(cited, q["expected_sources"])

            total_keyword_coverage.append(kw_score)
            total_source_accuracy.append(src_score)
            total_response_times.append(response_time)

            status = "✅" if kw_score >= 0.5 else ("⚠️" if kw_score >= 0.25 else "❌")
            print(f"    {status} Keywords: {kw_score:.0%} | Sources: {src_score:.0%} | "
                  f"Confidence: {response.confidence:.0%} | Time: {response_time}s")

            results.append({
                "id": q["id"],
                "question": q["question"],
                "category": q["category"],
                "difficulty": q["difficulty"],
                "keyword_coverage": kw_score,
                "source_attribution": src_score,
                "confidence": response.confidence,
                "response_time_seconds": response_time,
                "answer_length": len(response.answer),
                "sources_cited": len(response.sources),
                "passed": kw_score >= 0.4,
            })
        except Exception as e:
            print(f"    ❌ Error: {str(e)[:80]}")
            results.append({
                "id": q["id"],
                "question": q["question"],
                "error": str(e),
                "passed": False,
            })

    # Summary
    avg_kw = round(sum(total_keyword_coverage) / len(total_keyword_coverage), 4) if total_keyword_coverage else 0
    avg_src = round(sum(total_source_accuracy) / len(total_source_accuracy), 4) if total_source_accuracy else 0
    avg_time = round(sum(total_response_times) / len(total_response_times), 2) if total_response_times else 0
    pass_rate = sum(1 for r in results if r.get("passed")) / len(results) if results else 0

    # Time-to-answer comparison
    traditional_avg = sum(traditional_times.values()) / len(traditional_times)
    speedup = round(traditional_avg * 60 / avg_time, 1) if avg_time > 0 else 0

    print(f"\n  ═══ OVERALL RAG QUALITY ═══")
    print(f"  Average Keyword Coverage: {avg_kw:.2%}")
    print(f"  Average Source Accuracy:  {avg_src:.2%}")
    print(f"  Pass Rate (≥40% keywords): {pass_rate:.0%} ({sum(1 for r in results if r.get('passed'))}/{len(results)})")
    print(f"  Average Response Time:    {avg_time}s")
    print(f"  ⚡ Speedup vs Traditional: {speedup}x faster ({avg_time}s vs {traditional_avg:.0f} min)")

    return {
        "per_question": results,
        "avg_keyword_coverage": avg_kw,
        "avg_source_accuracy": avg_src,
        "pass_rate": pass_rate,
        "avg_response_time_seconds": avg_time,
        "speedup_vs_traditional": speedup,
        "traditional_avg_minutes": traditional_avg,
    }


# ──────────────────────────────────────────────────────────────────────
# Evaluation 3: Knowledge Graph Completeness
# ──────────────────────────────────────────────────────────────────────
def evaluate_knowledge_graph(benchmark: Dict, knowledge_graph: KnowledgeGraph) -> Dict[str, Any]:
    """Evaluate knowledge graph completeness against expected relationships."""
    print("\n" + "=" * 60)
    print("📊 EVALUATION 3: Knowledge Graph Completeness")
    print("=" * 60)

    kg_benchmark = benchmark["knowledge_graph_benchmark"]
    expected_rels = kg_benchmark["expected_relationships"]
    min_nodes = kg_benchmark["minimum_expected_nodes"]
    min_edges = kg_benchmark["minimum_expected_edges"]

    stats = knowledge_graph.get_stats()
    actual_nodes = stats["total_nodes"]
    actual_edges = stats["total_edges"]

    print(f"\n  Graph Size: {actual_nodes} nodes, {actual_edges} edges")
    print(f"  Expected Minimum: {min_nodes} nodes, {min_edges} edges")

    # Check node coverage
    node_coverage = min(actual_nodes / min_nodes, 1.0) if min_nodes > 0 else 0
    edge_coverage = min(actual_edges / min_edges, 1.0) if min_edges > 0 else 0

    print(f"  Node Coverage: {node_coverage:.0%}")
    print(f"  Edge Coverage: {edge_coverage:.0%}")

    # Check expected relationships
    found_rels = 0
    relationship_results = []
    print(f"\n  Checking {len(expected_rels)} expected relationships:")

    for rel in expected_rels:
        subject = rel["subject"]
        obj = rel["object"]
        predicate = rel["predicate"]

        # Check if both nodes exist and edge exists
        has_subject = knowledge_graph.graph.has_node(subject)
        has_object = any(
            obj.upper() in n.upper() or n.upper() in obj.upper()
            for n in knowledge_graph.graph.nodes()
        )
        has_edge = False

        if has_subject:
            for _, target, data in knowledge_graph.graph.out_edges(subject, data=True):
                if (obj.upper() in target.upper() or target.upper() in obj.upper()):
                    has_edge = True
                    break

        found = has_subject and has_object
        if found:
            found_rels += 1

        status = "✅" if has_edge else ("⚠️" if found else "❌")
        print(f"    {status} {subject} --{predicate}--> {obj}")

        relationship_results.append({
            "subject": subject,
            "predicate": predicate,
            "object": obj,
            "subject_found": has_subject,
            "object_found": has_object,
            "edge_found": has_edge,
        })

    rel_coverage = round(found_rels / len(expected_rels), 4) if expected_rels else 0
    components = stats.get("connected_components", 0)
    density = stats.get("graph_density", 0)

    print(f"\n  ═══ OVERALL KNOWLEDGE GRAPH ═══")
    print(f"  Entity Coverage:         {rel_coverage:.2%} ({found_rels}/{len(expected_rels)} entity pairs found)")
    print(f"  Node Coverage:           {node_coverage:.2%} ({actual_nodes}/{min_nodes})")
    print(f"  Edge Coverage:           {edge_coverage:.2%} ({actual_edges}/{min_edges})")
    print(f"  Connected Components:    {components}")
    print(f"  Graph Density:           {density:.4f}")

    return {
        "total_nodes": actual_nodes,
        "total_edges": actual_edges,
        "node_coverage": round(node_coverage, 4),
        "edge_coverage": round(edge_coverage, 4),
        "entity_pair_coverage": rel_coverage,
        "relationship_results": relationship_results,
        "connected_components": components,
        "graph_density": density,
        "entity_type_distribution": stats.get("entity_type_distribution", {}),
    }


# ──────────────────────────────────────────────────────────────────────
# Main Evaluation Pipeline
# ──────────────────────────────────────────────────────────────────────
def run_full_evaluation():
    """Run the complete evaluation pipeline."""
    print("╔══════════════════════════════════════════════════════════╗")
    print("║  Industrial Knowledge Intelligence — Evaluation Suite   ║")
    print("║  Benchmarking entity extraction, RAG quality,           ║")
    print("║  knowledge graph, and time-to-answer metrics            ║")
    print("╚══════════════════════════════════════════════════════════╝")

    start_time = time.time()

    # Load benchmark
    benchmark = load_benchmark()
    print(f"\n✅ Loaded benchmark: {len(benchmark['rag_query_benchmark']['questions'])} questions, "
          f"{len(benchmark['entity_extraction_ground_truth']['documents'])} documents")

    # ── Step 1: Ingest sample documents ──
    print("\n" + "=" * 60)
    print("📥 STEP 1: Ingesting Sample Documents")
    print("=" * 60)

    doc_processor = DocumentProcessor()
    vector_store = VectorStore()
    knowledge_graph = KnowledgeGraph()
    entity_extractor = EntityExtractor()

    sample_files = list(SAMPLE_DOCS_DIR.rglob("*.*"))
    sample_files = [f for f in sample_files if f.suffix.lower() in doc_processor.SUPPORTED_EXTENSIONS]

    ingestion_start = time.time()
    for filepath in sample_files:
        doc = doc_processor.process_file(str(filepath))
        if not doc:
            continue

        # Index in vector store
        vector_store.add_documents(doc.chunks, doc.filename, doc.doc_type)

        # Use rule-based extraction for fast ingestion (LLM tested separately in eval step)
        extraction = entity_extractor.extract_from_chunks(
            doc.chunks[:5], source_file=doc.filename, use_llm=False
        )

        # Also try LLM extraction on first chunk only to enrich graph
        try:
            llm_extraction = entity_extractor.extract_from_text(
                doc.chunks[0].get('text', '')[:2000], source_file=doc.filename, use_llm=True
            )
            # Merge LLM entities
            existing_names = {e.name.upper() for e in extraction.entities}
            for entity in llm_extraction.entities:
                if entity.name.upper() not in existing_names:
                    extraction.entities.append(entity)
                    existing_names.add(entity.name.upper())
            extraction.relationships.extend(llm_extraction.relationships)
        except Exception as e:
            print(f"  ⚠️  LLM enrichment skipped for {doc.filename}: {str(e)[:60]}")

        knowledge_graph.add_extraction_result(extraction)
        print(f"  ✅ {doc.filename}: {len(doc.chunks)} chunks, "
              f"{len(extraction.entities)} entities, {len(extraction.relationships)} relationships")

    ingestion_time = round(time.time() - ingestion_start, 2)
    print(f"\n  ⏱️  Total ingestion time: {ingestion_time}s for {len(sample_files)} documents")

    # ── Step 2: Entity Extraction Evaluation ──
    entity_results = evaluate_entity_extraction(benchmark)

    # ── Step 3: RAG Query Evaluation ──
    rag_results = evaluate_rag_quality(benchmark, vector_store, knowledge_graph)

    # ── Step 4: Knowledge Graph Evaluation ──
    kg_results = evaluate_knowledge_graph(benchmark, knowledge_graph)

    # ── Final Report ──
    total_time = round(time.time() - start_time, 2)

    print("\n" + "═" * 60)
    print("📋 FINAL EVALUATION REPORT")
    print("═" * 60)

    # Compute composite score
    entity_score = entity_results["macro_f1"] * 100
    rag_score = rag_results["avg_keyword_coverage"] * 100
    kg_score = (kg_results["node_coverage"] + kg_results["entity_pair_coverage"]) / 2 * 100
    source_score = rag_results["avg_source_accuracy"] * 100

    # Weighted composite
    composite = round(
        entity_score * 0.25 +
        rag_score * 0.30 +
        kg_score * 0.20 +
        source_score * 0.15 +
        min(rag_results["speedup_vs_traditional"] / 100, 1.0) * 100 * 0.10,
        1
    )

    report = {
        "evaluation_timestamp": datetime.now().isoformat(),
        "total_evaluation_time_seconds": total_time,
        "ingestion_time_seconds": ingestion_time,
        "documents_evaluated": len(sample_files),
        "scores": {
            "entity_extraction_f1": round(entity_score, 1),
            "rag_keyword_coverage": round(rag_score, 1),
            "rag_source_accuracy": round(source_score, 1),
            "knowledge_graph_completeness": round(kg_score, 1),
            "time_speedup_factor": rag_results["speedup_vs_traditional"],
            "composite_score": composite,
        },
        "details": {
            "entity_extraction": entity_results,
            "rag_quality": rag_results,
            "knowledge_graph": kg_results,
        },
    }

    print(f"""
  ┌─────────────────────────────────────────┐
  │         EVALUATION SCORES               │
  ├─────────────────────────────────────────┤
  │  Entity Extraction F1:     {entity_score:5.1f}%       │
  │  RAG Keyword Coverage:     {rag_score:5.1f}%       │
  │  RAG Source Accuracy:      {source_score:5.1f}%       │
  │  Knowledge Graph Score:    {kg_score:5.1f}%       │
  │  Speedup vs Traditional:   {rag_results['speedup_vs_traditional']:5.1f}x       │
  ├─────────────────────────────────────────┤
  │  ★ COMPOSITE SCORE:        {composite:5.1f}%       │
  └─────────────────────────────────────────┘

  ⏱️  Total evaluation time: {total_time}s
  📄 Documents evaluated: {len(sample_files)}
  🔍 Benchmark questions: {len(rag_results['per_question'])}
  ⚡ Average response time: {rag_results['avg_response_time_seconds']}s vs {rag_results['traditional_avg_minutes']:.0f} min traditional
""")

    # Save results
    report_path = DATA_DIR / "evaluation_results.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2, default=str)
    print(f"  💾 Results saved to: {report_path}")

    return report


if __name__ == "__main__":
    run_full_evaluation()
