"""
similarity.py
-------------
Wraps Sentence-Transformers (all-MiniLM-L6-v2) to embed text and compute
cosine similarity between a job description and resumes. The model is
loaded once (module-level singleton) and reused across requests since
loading it is relatively expensive.
"""

from typing import List

import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

from config import EMBEDDING_MODEL_NAME

_model = None  # lazy-loaded singleton


def get_model() -> SentenceTransformer:
    """
    Lazily load and cache the Sentence-Transformers model.

    Loading is deferred until first use so that importing this module
    (e.g. during tests) doesn't force a model download / load.
    """
    global _model
    if _model is None:
        _model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _model


def embed_text(text: str) -> np.ndarray:
    """
    Generate a sentence embedding for a single piece of text.

    Args:
        text: Input text (JD or resume content).

    Returns:
        A 1D numpy array embedding vector.
    """
    model = get_model()
    embedding = model.encode(text, convert_to_numpy=True, show_progress_bar=False)
    return embedding


def embed_texts(texts: List[str]) -> np.ndarray:
    """
    Generate sentence embeddings for a batch of texts (more efficient
    than calling embed_text() in a loop, since SentenceTransformer batches
    internally).

    Args:
        texts: List of input strings.

    Returns:
        A 2D numpy array of shape (len(texts), embedding_dim).
    """
    model = get_model()
    embeddings = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    return embeddings


def compute_similarity(embedding_a: np.ndarray, embedding_b: np.ndarray) -> float:
    """
    Compute cosine similarity between two embedding vectors, scaled to a
    0-100 percentage for easier interpretation in the UI.

    Args:
        embedding_a: First embedding vector.
        embedding_b: Second embedding vector.

    Returns:
        Similarity score in the range [0, 100].
    """
    a = embedding_a.reshape(1, -1)
    b = embedding_b.reshape(1, -1)
    score = cosine_similarity(a, b)[0][0]
    # Clip in case of tiny floating point overshoot beyond [-1, 1].
    score = max(-1.0, min(1.0, float(score)))
    # Cosine similarity of sentence-transformer embeddings is typically
    # already >= 0 for real text, but we clip negatives to 0 for a clean
    # 0-100 scale.
    score = max(0.0, score)
    return round(score * 100, 2)


def compute_jd_resume_similarity(jd_text: str, resume_text: str) -> float:
    """
    Convenience wrapper: embed both texts and return their similarity score.

    Args:
        jd_text: Job description plain text.
        resume_text: Resume plain text.

    Returns:
        Similarity score in the range [0, 100].
    """
    jd_embedding = embed_text(jd_text)
    resume_embedding = embed_text(resume_text)
    return compute_similarity(jd_embedding, resume_embedding)


def batch_similarity(jd_text: str, resume_texts: List[str]) -> List[float]:
    """
    Efficiently compute similarity scores for many resumes against one JD
    by batching the resume embeddings in a single model call.

    Args:
        jd_text: Job description plain text.
        resume_texts: List of resume plain texts.

    Returns:
        List of similarity scores (0-100), aligned by index with resume_texts.
    """
    jd_embedding = embed_text(jd_text).reshape(1, -1)
    resume_embeddings = embed_texts(resume_texts)

    scores = cosine_similarity(jd_embedding, resume_embeddings)[0]
    scores = np.clip(scores, 0.0, 1.0)
    return [round(float(s) * 100, 2) for s in scores]
