"""Semantic similarity backends.

* ``sbert``: Sentence-Transformers (all-MiniLM-L6-v2 by default) - dense neural embeddings.
* ``lsa``  : Latent Semantic Analysis (TF-IDF + truncated SVD) - local, no model download.

``auto`` tries SBERT once and falls back to LSA if the package/model weights are not available
(e.g. offline). The backend actually used is reported in every match result for transparency.
"""
import logging
import threading

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import settings

log = logging.getLogger("skillbridge.ml")
_lock = threading.Lock()
_sbert_model = None
_sbert_failed = False


def _load_sbert():
    global _sbert_model, _sbert_failed
    if _sbert_model is not None or _sbert_failed:
        return _sbert_model
    with _lock:
        if _sbert_model is None and not _sbert_failed:
            try:
                from sentence_transformers import SentenceTransformer

                _sbert_model = SentenceTransformer(settings.sbert_model)
                log.info("Loaded Sentence-Transformers model %s", settings.sbert_model)
            except Exception as e:  # missing package, no network, bad weights...
                _sbert_failed = True
                log.warning("Sentence-Transformers unavailable (%s); using LSA fallback", type(e).__name__)
    return _sbert_model


def sbert_available() -> bool:
    if settings.semantic_backend == "lsa":
        return False
    return _load_sbert() is not None


def semantic_similarities(query: str, docs: list[str], background: list[str] | None = None) -> tuple[list[float], str]:
    """Cosine similarity between ``query`` and each doc. Returns (sims, backend_name)."""
    if not docs:
        return [], "none"
    if settings.semantic_backend in ("auto", "sbert"):
        model = _load_sbert()
        if model is not None:
            emb = model.encode([query] + docs, normalize_embeddings=True, show_progress_bar=False)
            return [float(x) for x in emb[1:] @ emb[0]], "sbert"
        if settings.semantic_backend == "sbert":
            log.warning("SEMANTIC_BACKEND=sbert requested but unavailable; falling back to LSA")
    return _lsa(query, docs, background or []), "lsa"


def _lsa(query: str, docs: list[str], background: list[str]) -> list[float]:
    corpus = docs + background + [query]
    vec = TfidfVectorizer(stop_words="english", sublinear_tf=True, ngram_range=(1, 2), min_df=1, max_features=8000)
    X = vec.fit_transform(corpus)
    if X.shape[0] < 4 or X.shape[1] < 4:  # corpus too small for SVD: plain TF-IDF cosine
        from sklearn.metrics.pairwise import cosine_similarity
        return [float(v) for v in cosine_similarity(X[-1], X[: len(docs)])[0]]
    n_comp = max(2, min(80, X.shape[0] - 1, X.shape[1] - 1))
    svd = TruncatedSVD(n_components=n_comp, random_state=42)
    Z = svd.fit_transform(X)
    norms = np.linalg.norm(Z, axis=1, keepdims=True)
    Z = Z / np.where(norms == 0, 1, norms)
    q = Z[-1]
    return [float(Z[i] @ q) for i in range(len(docs))]
