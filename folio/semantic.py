"""Optional local neural retrieval; model download is explicit, never automatic."""
import os
from functools import lru_cache
from threading import Lock
lock=Lock()
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(os.environ.get('FOLIO_MODEL','sentence-transformers/all-MiniLM-L6-v2'),local_files_only=True)

def rank(query, passages, encoder=None):
    if not isinstance(query,str) or not query.strip() or len(query)>1000: raise ValueError('Invalid query')
    if not isinstance(passages,list) or not 0<len(passages)<=500: raise ValueError('Provide 1–500 passages')
    if any(not isinstance(p,str) or not p.strip() or len(p)>2000 for p in passages): raise ValueError('Invalid passage')
    with lock:
        enc=encoder or model()
        vectors=enc.encode([query]+passages,normalize_embeddings=True)
    scores=vectors[1:] @ vectors[0]
    return [{'index':i,'score':float(scores[i])} for i in sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:10]]
