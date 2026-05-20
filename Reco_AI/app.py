from flask import Flask
from flask_cors import CORS
from routes.api_routes import api

app = Flask(__name__)
app.secret_key = "secret-key"
CORS(app)

#─────────────────────────────────────────────────────────────
# register routes
#─────────────────────────────────────────────────────────────
app.register_blueprint(api)


#─────────────────────────────────────────────────────────────
# run server
#─────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("Running RecoAI...")
    app.run(host="0.0.0.0", port=10000)