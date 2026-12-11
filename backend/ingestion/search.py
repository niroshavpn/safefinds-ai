"""Try semantic search from the terminal.

    python -m ingestion.search "my toddler choked on a toy"
"""
import sys

from app.rag.vectorstore import collection

query = " ".join(sys.argv[1:]) or "space heater caught fire"
res = collection("recalls").query(query_texts=[query], n_results=5)

print(f'\nQuery: "{query}"\n')
for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
    print(f"{1 - dist:.2f}  {meta['date']}  {meta['title'][:110]}")
    print(f"      Hazard: {meta['hazards'][:140]}\n")