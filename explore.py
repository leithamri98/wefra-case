# explore.py
# Kleines Skript, um die Daten von delivery_1 kennenzulernen und Probleme zu finden.

import pandas as pd

ordner = "data/delivery_1/"

# Alle 4 Tabellen einlesen. dtype=str heißt: alles erst mal als Text lesen,
# damit pandas nichts automatisch "umbaut".
products = pd.read_csv(ordner + "products.csv", dtype=str)
campaigns = pd.read_csv(ordner + "campaigns.csv", dtype=str)
posts = pd.read_csv(ordner + "posts.csv", dtype=str)
comments = pd.read_csv(ordner + "comments.csv", dtype=str)

print("=== Wie viele Zeilen hat jede Tabelle? ===")
print("products: ", len(products))
print("campaigns:", len(campaigns))
print("posts:    ", len(posts))
print("comments: ", len(comments))

print("\n=== 1. Doppelte IDs ===")
print("campaigns:", campaigns["campaign_id"].duplicated().sum())
print("posts:    ", posts["post_id"].duplicated().sum())
print("comments: ", comments["comment_id"].duplicated().sum())

print("\n=== 2. Verschiedene Schreibweisen der Plattform ===")
print(posts["platform"].value_counts())

print("\n=== 3. Product-IDs in den Kampagnen ===")
print(campaigns["product_id"].value_counts())

print("\n=== 4. Budget-Werte ===")
print(campaigns["budget_eur"].tolist())

print("\n=== 5. Beispiele für Datumsformate in den Kommentaren ===")
print(comments["created_at"].sample(15, random_state=1).tolist())

print("\n=== 6. Kommentare zu Posts, die es nicht gibt ===")
fehlende = ~comments["post_id"].isin(posts["post_id"])
print("Anzahl:", fehlende.sum())
print(comments[fehlende]["post_id"].head(10).tolist())

print("\n=== 7. Leere Kommentare ===")
leer = comments["comment_text"].isna() | (comments["comment_text"].str.strip() == "")
print("Anzahl:", leer.sum())

print("\n=== 8. Komische HTML-Zeichen wie &lt; ===")
print(comments[comments["comment_text"].str.contains("&lt;|&gt;|&amp;", na=False)]["comment_text"].head(3).tolist())

print("\n=== 9. Posts ohne Impressions ===")
print(posts[posts["impressions"].isna()]) 