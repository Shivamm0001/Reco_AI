# RecoAI — Setup Guide

## Folder structure
```
recommender/
├── app.py               ← Flask backend + ML engine
├── requirements.txt     ← Python dependencies
├── README.md
└── templates/
    └── index.html       ← Frontend website
```

## Step-by-step setup (Windows / macOS / Linux)

### 1. Install Python
Download Python 3.10 or newer from https://python.org/downloads
During install on Windows, tick ✅ "Add Python to PATH"

### 2. Open a terminal in the project folder
- Windows: open the `recommender` folder → right-click → "Open in Terminal"
- macOS/Linux: `cd path/to/recommender`

### 3. Create a virtual environment (recommended)
```bash
python -m venv venv
```
Activate it:
- Windows:  `venv\Scripts\activate`
- macOS/Linux: `source venv/bin/activate`

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

### 5. Run the app
```bash
python app.py
```

You should see:
```
🚀  RecoAI running at http://127.0.0.1:5000
```

### 6. Open in browser
Go to: http://127.0.0.1:5000

## API endpoints
| Method | URL              | Description                      |
|--------|-----------------|----------------------------------|
| GET    | /               | Main website                     |
| POST   | /api/recommend  | Get personalised recommendations |
| GET    | /api/search     | Search products                  |
| GET    | /api/products   | All products (with filters)      |
| POST   | /api/log_search | Log a search query               |
| GET/POST | /api/session  | Get/update user session          |

## Customising
- Add your own products in `app.py` → `PRODUCTS` list
- Add user interaction data in `INTERACTIONS` dict
- Tune weights in `RecommendationEngine.recommend()`:  
  `0.40` (collaborative) · `0.35` (content) · `0.25` (history)
