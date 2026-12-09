"""
Duplicate Complaint Detection using Multilingual Sentence Transformers + FAISS,
with TF-IDF cosine similarity fallback.
Checks department, location, similarity threshold, and time window.
"""
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
import numpy as np
import faiss
from sklearn.feature_extraction.text import TfidfVectorizer
from app.core.config import settings

try:
    from sentence_transformers import SentenceTransformer
    HAS_ST = True
except Exception:
    HAS_ST = False


class DuplicateDetector:
    def __init__(self, model_name: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        self.model_name = model_name
        self._st_model = None
        self._tfidf = TfidfVectorizer(ngram_range=(1, 2), max_features=5000)

    def _get_model(self):
        if self._st_model is None and HAS_ST:
            try:
                self._st_model = SentenceTransformer(self.model_name, device="cpu")
            except Exception:
                self._st_model = None
        return self._st_model

    def encode(self, texts: List[str]) -> np.ndarray:
        model = self._get_model()
        if model is not None:
            emb = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
            return np.asarray(emb, dtype=np.float32)
        # Fallback: TF-IDF L2-normalized
        mat = self._tfidf.fit_transform(texts).toarray().astype(np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True) + 1e-10
        return mat / norms

    def find_duplicate(
        self,
        new_text: str,
        department: str,
        district: str,
        area: str,
        existing_complaints: List[Dict[str, Any]],
        threshold: Optional[float] = None,
        window_days: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        existing_complaints: list of dicts with keys:
          id, complaint_code, text, department, district, area, duplicate_group_id, created_at
        """
        thresh = threshold if threshold is not None else settings.DUPLICATE_SIMILARITY_THRESHOLD
        win_days = window_days if window_days is not None else settings.DUPLICATE_TIME_WINDOW_DAYS
        cutoff = datetime.now(timezone.utc) - timedelta(days=win_days)

        candidates = []
        for c in existing_complaints:
            if c.get("department") != department:
                continue
            if c.get("district", "").lower() != district.lower():
                continue
            c_time = c.get("created_at")
            if isinstance(c_time, datetime):
                if c_time.tzinfo is None:
                    c_time = c_time.replace(tzinfo=timezone.utc)
                if c_time < cutoff:
                    continue
            candidates.append(c)

        if not candidates:
            return {"is_duplicate": False, "similarity": 0.0, "matched_complaint_code": None, "duplicate_group_id": None}

        texts = [c["text"] for c in candidates] + [new_text]
        embs = self.encode(texts)
        cand_embs = embs[:-1]
        query_emb = embs[-1:]

        index = faiss.IndexFlatIP(cand_embs.shape[1])
        index.add(cand_embs)
        scores, indices = index.search(query_emb, 1)

        best_score = float(scores[0][0])
        best_idx = int(indices[0][0])
        matched = candidates[best_idx]

        # Same area gets a slight tolerance, different area requires higher similarity
        effective_thresh = thresh if matched.get("area", "").lower() == area.lower() else min(0.92, thresh + 0.08)

        if best_score >= effective_thresh:
            return {
                "is_duplicate": True,
                "similarity": round(best_score, 4),
                "matched_complaint_code": matched.get("complaint_code"),
                "duplicate_group_id": matched.get("duplicate_group_id"),
            }

        return {
            "is_duplicate": False,
            "similarity": round(best_score, 4),
            "matched_complaint_code": None,
            "duplicate_group_id": None,
        }


duplicate_detector = DuplicateDetector()
