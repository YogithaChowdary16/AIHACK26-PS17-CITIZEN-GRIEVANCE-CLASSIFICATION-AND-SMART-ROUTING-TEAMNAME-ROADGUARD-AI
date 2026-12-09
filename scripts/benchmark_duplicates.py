"""
Benchmark Duplicate Detection on synthetic_grievances.csv using FAISS + TF-IDF baseline
and Sentence Transformers (if available), reporting Precision, Recall, F1, and Precision@Recall=0.8.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import faiss
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import precision_recall_curve, precision_score, recall_score, f1_score

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "processed" / "grievances_clean.csv"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


def evaluate_pairs(embs: np.ndarray, df: pd.DataFrame, threshold: float = 0.78):
    index = faiss.IndexFlatIP(embs.shape[1])
    index.add(embs)
    scores, indices = index.search(embs, 2)  # top-1 is self, top-2 is nearest neighbor

    y_true = []
    y_scores = []
    for i in range(len(df)):
        nn_idx = int(indices[i][1])
        sim = float(scores[i][1])
        c1 = str(df.iloc[i]["duplicate_cluster_id"])
        c2 = str(df.iloc[nn_idx]["duplicate_cluster_id"])
        is_dup = 1 if (c1 and c1 != "nan" and c1 == c2 and df.iloc[i]["department"] == df.iloc[nn_idx]["department"]) else 0
        y_true.append(is_dup)
        y_scores.append(sim)

    y_pred = [1 if s >= threshold else 0 for s in y_scores]
    prec = precision_score(y_true, y_pred, zero_division=0)
    rec = recall_score(y_true, y_pred, zero_division=0)
    f1 = f1_score(y_true, y_pred, zero_division=0)

    pr_p, pr_r, _ = precision_recall_curve(y_true, y_scores)
    p_at_r80 = 0.0
    for p, r in zip(pr_p, pr_r):
        if r >= 0.80:
            p_at_r80 = max(p_at_r80, float(p))

    return {
        "precision": round(float(prec), 4),
        "recall": round(float(rec), 4),
        "f1": round(float(f1), 4),
        "precision_at_recall_0_8": round(float(p_at_r80), 4),
    }


def main():
    df = pd.read_csv(DATA_PATH).head(600).copy()
    df["text"] = df["title"].fillna("") + " " + df["description"].fillna("")

    # 1. TF-IDF + FAISS baseline
    vec = TfidfVectorizer(ngram_range=(1, 2), max_features=8000)
    mat = vec.fit_transform(df["text"]).toarray().astype(np.float32)
    mat = mat / (np.linalg.norm(mat, axis=1, keepdims=True) + 1e-10)
    tfidf_metrics = evaluate_pairs(mat, df, threshold=0.65)

    results = {
        "data_source": "synthetic_grievances.csv (600-sample subset)",
        "is_synthetic": True,
        "tfidf_faiss_baseline": tfidf_metrics,
    }

    # 2. Multilingual MiniLM + FAISS
    try:
        from sentence_transformers import SentenceTransformer
        st = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", device="cpu")
        emb = st.encode(df["text"].tolist(), normalize_embeddings=True, show_progress_bar=False)
        emb = np.asarray(emb, dtype=np.float32)
        results["multilingual_minilm_faiss"] = evaluate_pairs(emb, df, threshold=0.78)
    except Exception as e:
        results["multilingual_minilm_faiss"] = {"status": "skipped_or_failed", "reason": str(e)}

    with open(REPORTS_DIR / "duplicate_evaluation.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("Duplicate evaluation saved:", json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
