# ChromaDB Import Scripts for Doudian Knowledge Base

## doudian_rebuild_v3.py (v3全量重建，推荐)

Full rebuild using text2vec-base-chinese embedding model. Creates `doudian_v3` collection.

Key design decisions:
- **Embedding model**: shibing624/text2vec-base-chinese (768-dim, Chinese-specific)
- **Custom embedding class**: `Text2VecEmbedding` wrapping sentence-transformers
  - Must implement `name()` method (returns "text2vec_base_chinese") or ChromaDB crashes
  - Must implement `__call__(self, input)` returning list of float lists
  - Uses `normalize_embeddings=True` for cosine similarity
- Collection: `doudian_v3` (separate from old `doudian_knowledge` for A/B comparison)
- Batch size: 50 (larger than v1 because sentence-transformers is faster than Ollama)
- Tips: split by ## chapter headings into 8 independent sections (not 44 chunks)
- Other dirs: chunk_size=800, overlap=200 (same as v1)

Location: `/mnt/hdd/knowledge/scripts/doudian_rebuild_v3.py`

### Running
```bash
cd /mnt/hdd/knowledge/scripts && python3 -u doudian_rebuild_v3.py
```
- Uses system Python (sentence-transformers installed there)
- Model downloads from HuggingFace on first run (~400MB), cached after
- Expected runtime: ~28 minutes for ~14000 chunks (8.5 chunks/s on CPU)

### Verification
```python
import chromadb
from sentence_transformers import SentenceTransformer

client = chromadb.PersistentClient(path='/mnt/hdd/knowledge/chromadb')
col = client.get_collection('doudian_v3')
print(f"Total: {col.count()} records")

# Test search
model = SentenceTransformer('shibing624/text2vec-base-chinese')
query_emb = model.encode(["诱导第三方违规"], normalize_embeddings=True).tolist()
results = col.query(query_embeddings=query_emb, n_results=3)
for meta, dist in zip(results['metadatas'][0], results['distances'][0]):
    print(f"  [{meta['source_label']}] {meta['title'][:50]} (dist={dist:.3f})")
```

## doudian_import_all.py (全量入库，MiniLM)

Full import using DefaultEmbeddingFunction (all-MiniLM-L6-v2). Creates `doudian_knowledge` collection.

**WARNING**: MiniLM produces terrible Chinese search results. Use doudian_rebuild_v3.py instead.

Location: `/mnt/hdd/knowledge/scripts/doudian_import_all.py`

## doudian_import_incremental.py (增量入库)

Incremental import for courses + tips only. Same chunking strategy as full import.

Location: `/mnt/hdd/knowledge/scripts/doudian_import_incremental.py`

## doudian_fix_tips.py (修复tips碎片化)

Deletes old tips records and re-imports by splitting the "全网偏方技巧汇总" document
into 8 chapters (by ## headings) instead of 44 random chunks.

Location: `/mnt/hdd/knowledge/scripts/doudian_fix_tips.py`

## doudian_import_db.py (旧脚本，仅rules)

Legacy import script, only handles rules/ directory. Uses separate collection `doudian_rules_zh`.

Location: `/mnt/hdd/knowledge/scripts/doudian_import_db.py`

## Embedding Model Comparison

| Model | Dim | Chinese Quality | Speed | Status |
|-------|-----|-----------------|-------|--------|
| all-MiniLM-L6-v2 (ChromaDB default) | 384 | Terrible | Fast | Do NOT use for Chinese |
| text2vec-base-chinese | 768 | Good | Medium | Recommended |
| snowflake-arctic-embed:335m (Ollama) | 1024 | Unknown | N/A | Ollama embed API hangs indefinitely |
| nomic-embed-text (Ollama) | 768 | Unknown | N/A | Ollama embed API hangs indefinitely |

## Known Issues

1. **Ollama embed API completely broken**: Both /api/embed endpoint and Python ollama.Client.embeddings() hang indefinitely (tested 120s timeout). Ollama serve is running, models are downloaded, but embed requests never return. Do NOT use Ollama for embeddings.

2. **Custom ChromaDB embedding functions need name() AND embed_query()**: ChromaDB 1.5.5 requires both methods. Without `name()`, `get_or_create_collection()` raises `AttributeError`. Without `embed_query()`, `collection.query()` raises `AttributeError`. Simple fix: `def embed_query(self, input): return self(input)`.

3. **Large mixed-topic documents dominate results**: A 10KB "tips汇总" document chunked into 44 pieces matched almost every query because each chunk contained diverse keywords. Fix: split by chapter headings into focused sections.

4. **Collection migration complete**: `doudian_v3` (text2vec-chinese, 13909 records) is the production collection. Old `doudian_knowledge` and `doudian_rules_zh` have been deleted (2026-05-05).

5. **v3 rebuild actual stats**: 13909 total chunks (rules 2903 / funcs 8401 / courses 2597 / tips 8). funcs has 8401 chunks from 311 source files (~27 chunks/file average), which is high — consider increasing chunk_size for funcs in future rebuilds.
