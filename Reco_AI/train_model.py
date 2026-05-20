from loader import load_products, load_interactions
from model.recommender import RecommendationEngine
import joblib

# load csv data
PRODUCTS = load_products()
INTERACTIONS = load_interactions()

# train engine
engine = RecommendationEngine(PRODUCTS, INTERACTIONS)

# save model
joblib.dump(engine, "model/reco_engine.pkl")

print("Model trained and saved successfully!")