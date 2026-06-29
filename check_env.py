"""Quick environment & dependency check script."""
from dotenv import load_dotenv
load_dotenv()
import os, sys

print("=" * 50)
print("ENVIRONMENT CHECK")
print("=" * 50)

# 1. API Key
token = os.getenv("HF_API_TOKEN", "")
if token and "your_token" not in token:
    print(f"[OK] HF_API_TOKEN: set ({len(token)} chars)")
else:
    print("[FAIL] HF_API_TOKEN: NOT SET or placeholder")

print(f"[INFO] LLM_PROVIDER: {os.getenv('LLM_PROVIDER', 'not set')}")
print(f"[INFO] HF_MODEL_ID: {os.getenv('HF_MODEL_ID', 'not set')}")

# 2. Key imports
print("\n" + "=" * 50)
print("DEPENDENCY CHECK")
print("=" * 50)
deps = [
    ("gradio", "gradio"),
    ("chromadb", "chromadb"),
    ("networkx", "networkx"),
    ("sentence_transformers", "sentence-transformers"),
    ("huggingface_hub", "huggingface-hub"),
    ("fitz", "PyMuPDF"),
    ("pdfplumber", "pdfplumber"),
    ("pyvis", "pyvis"),
    ("plotly", "plotly"),
    ("docx", "python-docx"),
    ("PIL", "Pillow"),
    ("pandas", "pandas"),
]

for module, name in deps:
    try:
        m = __import__(module)
        ver = getattr(m, "__version__", "ok")
        print(f"[OK] {name}: {ver}")
    except ImportError:
        print(f"[FAIL] {name}: NOT INSTALLED")

# 3. Test Gradio ChatInterface signature
print("\n" + "=" * 50)
print("GRADIO CHATINTERFACE CHECK")
print("=" * 50)
try:
    import gradio as gr
    import inspect
    sig = inspect.signature(gr.ChatInterface.__init__)
    params = list(sig.parameters.keys())
    print(f"[INFO] Gradio version: {gr.__version__}")
    print(f"[INFO] ChatInterface params: {params[:10]}")
    if "type" in params:
        print("[WARN] Gradio 5.x detected - ChatInterface API has changed!")
    else:
        print("[OK] ChatInterface API looks compatible")
except Exception as e:
    print(f"[FAIL] ChatInterface check error: {e}")

# 4. Test NetworkX node_link_graph
print("\n" + "=" * 50)
print("NETWORKX COMPATIBILITY CHECK")
print("=" * 50)
try:
    import networkx as nx
    print(f"[INFO] NetworkX version: {nx.__version__}")
    G = nx.DiGraph()
    G.add_node("test", entity_type="Equipment")
    G.add_edge("test", "test2", relationship="has_component")
    data = nx.node_link_data(G)
    G2 = nx.node_link_graph(data, directed=True)
    print(f"[OK] node_link_data/graph roundtrip works (nodes={G2.number_of_nodes()})")
except TypeError as e:
    print(f"[WARN] node_link_graph API changed: {e}")
    print("[FIX] May need: nx.node_link_graph(data, directed=True, multigraph=False)")
except Exception as e:
    print(f"[FAIL] NetworkX error: {e}")

# 5. Test HuggingFace API connectivity
print("\n" + "=" * 50)
print("LLM API CONNECTIVITY CHECK")
print("=" * 50)
try:
    from huggingface_hub import InferenceClient
    client = InferenceClient(
        model=os.getenv("HF_MODEL_ID", "mistralai/Mistral-7B-Instruct-v0.3"),
        token=token if token else None,
    )
    response = client.chat_completion(
        messages=[{"role": "user", "content": "Say 'hello' in one word."}],
        max_tokens=10,
        temperature=0.1,
    )
    answer = response.choices[0].message.content.strip()
    print(f"[OK] HuggingFace API works! Response: '{answer}'")
except Exception as e:
    print(f"[FAIL] HuggingFace API error: {e}")

print("\n" + "=" * 50)
print("CHECK COMPLETE")
print("=" * 50)
