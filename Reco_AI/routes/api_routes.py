from flask import Blueprint, request, jsonify, session, render_template
import joblib
import uuid


api = Blueprint("api", __name__)


#─────────────────────────────────────────────────────────────
# Load trained model
#─────────────────────────────────────────────────────────────
engine = joblib.load("model/reco_engine.pkl")

#─────────────────────────────────────────────────────────────
# load data
#─────────────────────────────────────────────────────────────
PRODUCTS = engine.product_list



# ---------------- SESSION ----------------
def get_session_data():
    if "user_id" not in session:
        session["user_id"] = "GUEST_" + str(uuid.uuid4())[:8].upper()
        session["history"] = []
        session["preferences"] = []
        session["liked"] = []
        session["cart"] = []
    return session


# ---------------- ROUTES ----------------

@api.route("/")
def index():
    get_session_data()
    return render_template("index.html")


@api.route("/api/recommend", methods=["POST"])
def recommend():

    data = request.json or {}
    s = get_session_data()

    uid = data.get("user_id", s["user_id"])

    liked = data.get("liked", s["liked"])
    cart = s.get("cart", [])

    hist = data.get("history", s["history"])
    prefs = data.get("preferences", s["preferences"])

    recs = engine.recommend(
        uid,
        liked_ids=list(set(liked + cart)),
        search_history=hist,
        preferences=prefs,
        top_n=8
    )

    return jsonify({
        "recommendations": recs,
        "user_id": uid
    })


@api.route("/api/search")
def search():
    q = request.args.get("q", "")
    cat = request.args.get("category", None)
    sort = request.args.get("sort", "relevance")

    s = get_session_data()

    if q and q not in s["history"]:
        s["history"] = ([q] + s["history"])[:20]
        session.modified = True

    results = engine.search(q, category=cat, sort=sort) if q else engine.get_all_products(category=cat, sort=sort)

    return jsonify({"products": results, "query": q})


@api.route("/api/products")
def products():
    cat = request.args.get("category")
    sort = request.args.get("sort", "rating")

    return jsonify({"products": engine.get_all_products(category=cat, sort=sort)})



@api.route("/api/session", methods=["GET", "POST"])
def api_session():

    s = get_session_data()

    if request.method == "POST":
        data = request.json or {}

        if "history" in data:
            s["history"] = data["history"]

        if "preferences" in data:
            s["preferences"] = data["preferences"]

        if "liked" in data:
            s["liked"] = data["liked"]

        if "cart" in data:
            s["cart"] = data["cart"]

        session.modified = True

    return jsonify({
        "user_id": s["user_id"],
        "history": s.get("history", []),
        "preferences": s.get("preferences", []),
        "liked": s.get("liked", []),
        "cart": s.get("cart", [])
    })

@api.route("/api/log_search", methods=["POST"])
def log_search():

    data = request.json or {}
    q = data.get("query", "").strip()

    s = get_session_data()

    if q and q not in s["history"]:
        s["history"] = ([q] + s["history"])[:20]
        session.modified = True

    return jsonify({
        "ok": True,
        "history": s["history"]
    })


@api.route("/api/categories")
def categories():
    cats = sorted(set(p["category"] for p in PRODUCTS))
    return jsonify({"categories": cats})



@api.route("/api/like", methods=["POST"])
def like_product():
    data = request.json or {}
    s = get_session_data()

    pid = data.get("product_id")

    if pid:
        if "liked" not in s:
            s["liked"] = []

        if pid not in s["liked"]:
            s["liked"].append(pid)

        session.modified = True

    return jsonify({"ok": True, "liked": s["liked"]})