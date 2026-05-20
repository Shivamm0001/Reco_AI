import numpy as np

from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import MinMaxScaler

class RecommendationEngine:
    def __init__(self, products, interactions):
        self.products = {p["id"]: p for p in products}
        self.product_list = products
        self.interactions = interactions   
        self.product_ids = [p["id"] for p in self.product_list]

        self._build_content_model()
        self._build_cf_model()

    def _build_content_model(self):
        corpus = [f"{p['name']} {p['category']} {p['tags']}" for p in self.product_list]
        self.tfidf = TfidfVectorizer(ngram_range=(1,2), max_features=500)
        self.tfidf_mat = self.tfidf.fit_transform(corpus)
        self.sim_mat = cosine_similarity(self.tfidf_mat)

    def _build_cf_model(self):
        uids = list(self.interactions.keys())
        R = np.zeros((len(uids), len(self.product_ids)))
        for ui, uid in enumerate(uids):
            for pi, pid in enumerate(self.product_ids):
                R[ui, pi] = self.interactions[uid].get(pid, 0)
        scaler = MinMaxScaler()
        R_s = scaler.fit_transform(R)
        n = min(10, len(uids)-1, len(self.product_ids)-1)
        svd = TruncatedSVD(n_components=n, random_state=42)
        U = svd.fit_transform(R_s)
        Vt = svd.components_
        self.R_pred   = np.dot(U, Vt)
        self.cf_uids  = uids

    # ── content similarity ─────────────────────────────────────
    def content_recs(self, liked_ids, exclude=None, top_n=20):
        exclude = set(exclude or [])
        scores = np.zeros(len(self.product_ids))
        for pid in liked_ids:
            if pid in self.product_ids:
                idx = self.product_ids.index(pid)
                scores += self.sim_mat[idx]
        results = []
        for i, s in enumerate(scores):
            pid = self.product_ids[i]
            if pid not in liked_ids and pid not in exclude:
                results.append((pid, float(s)))
        return sorted(results, key=lambda x: x[1], reverse=True)[:top_n]

    def query_recs(self, query, top_n=10):
        q_vec = self.tfidf.transform([query])
        sims  = cosine_similarity(q_vec, self.tfidf_mat)[0]
        ranked = sorted(enumerate(sims), key=lambda x: x[1], reverse=True)
        return [(self.product_ids[i], float(s)) for i, s in ranked[:top_n] if s > 0]

    # ── collaborative ──────────────────────────────────────────
    def cf_recs(self, user_id, exclude=None, top_n=20):
        exclude = set(exclude or [])
        if user_id not in self.cf_uids:
            return []
        u_idx = self.cf_uids.index(user_id)
        pred  = self.R_pred[u_idx]
        rated = set(self.interactions.get(user_id, {}).keys())
        results = []
        for i, s in enumerate(pred):
            pid = self.product_ids[i]
            if pid not in rated and pid not in exclude:
                results.append((pid, float(s)))
        return sorted(results, key=lambda x: x[1], reverse=True)[:top_n]

    # ── hybrid ─────────────────────────────────────────────────
    def recommend(self, user_id, liked_ids=None, search_history=None,
                  preferences=None, top_n=8):
        liked_ids      = liked_ids or []
        search_history = search_history or []
        preferences    = preferences or []
        scores = defaultdict(float)

        # 1. Collaborative (40%)
        cf = self.cf_recs(user_id, top_n=len(self.product_ids))
        if cf:
            mx = max(s for _, s in cf) or 1
            for pid, s in cf:
                scores[pid] += 0.40 * (s / mx)

        # 2. Content-based (35%)
        liked = liked_ids or list(self.interactions.get(user_id, {}).keys())
        if liked:
            cb = self.content_recs(liked, top_n=len(self.product_ids))
            if cb:
                mx = max(s for _, s in cb) or 1
                for pid, s in cb:
                    scores[pid] += 0.35 * (s / mx)

        # 3. Search history (25%)
        for i, query in enumerate(search_history):
            weight = 0.85 ** i
            qr = self.query_recs(query, top_n=5)
            if qr:
                mx = max(s for _, s in qr) or 1
                for pid, s in qr:
                    scores[pid] += 0.25 * weight * (s / mx)

        # 4. Category preference boost
        for pid, p in self.products.items():
            if p["category"] in preferences:
                scores[pid] += 0.15

        # 5. Exclude already interacted
        seen = set(self.interactions.get(user_id, {}).keys()) | set(liked_ids)
        for pid in seen:
            scores.pop(pid, None)

        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:top_n]
        out = []
        for pid, score in ranked:
            p = self.products[pid].copy()
            p["score"]     = round(score, 4)
            p["match_pct"] = round(min(score * 110, 99), 1)
            p["reason"]    = self._explain(user_id, pid, liked_ids, search_history,cb,cf)
            out.append(p)
        return out

    def _explain(self, user_id, pid, liked_ids, history, cb=None, cf=None):

        p = self.products[pid]

        # Search-history explanation
        for q in history:
            if any(w in p["tags"] for w in q.lower().split()):
             return f'Matches your search: "{q}"'

        # Content-based explanation
        if cb:
            if pid in [r[0] for r in cb]:
                return "Similar to products you liked"

        # Collaborative filtering explanation
        if cf:
            if pid in [r[0] for r in cf]:
                return "Popular with similar users"

        return "Trending in your categories"

    def search(self, query, category=None, sort="relevance"):
        results = []
        q_lower = query.lower()
        for p in self.product_list:
            if category and p["category"] != category:
                continue
            text = f"{p['name']} {p['tags']}".lower()
            if q_lower in text:
                results.append(p)
        if sort == "price_asc":
            results.sort(key=lambda x: x["price"])
        elif sort == "price_desc":
            results.sort(key=lambda x: x["price"], reverse=True)
        elif sort == "rating":
            results.sort(key=lambda x: x["rating"], reverse=True)
        return results

    def get_all_products(self, category=None, sort="rating"):
        prods = [p for p in self.product_list if not category or p["category"] == category]
        if sort == "price_asc":
            prods.sort(key=lambda x: x["price"])
        elif sort == "price_desc":
            prods.sort(key=lambda x: x["price"], reverse=True)
        else:
            prods.sort(key=lambda x: x["rating"], reverse=True)
        return prods