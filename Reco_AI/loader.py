import csv

# ─────────────────────────────────────────────
# LOAD PRODUCTS
# ─────────────────────────────────────────────

def load_products(path='data/products.csv'):
    products = []

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            row['price'] = float(row['price'])
            row['rating'] = float(row['rating'])

            products.append(row)

    return products


# ─────────────────────────────────────────────
# LOAD INTERACTIONS
# ─────────────────────────────────────────────

def load_interactions(path='data/interactions.csv'):
    interactions = {}

    with open(path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)

        for row in reader:
            uid = row['user_id']
            pid = row['product_id']
            rating = int(row['rating'])

            if uid not in interactions:
                interactions[uid] = {}

            interactions[uid][pid] = rating

    return interactions