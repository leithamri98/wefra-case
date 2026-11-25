# load.py
# Liest einen Lieferungs-Ordner, bereinigt die Daten und speichert sie in der Datenbank.

import os

import pandas as pd

import clean


def einfuegen(con, tabelle, df, schluessel):
    """Fügt Zeilen ein. Gibt es die ID schon, wird die Zeile aktualisiert (kein Duplikat)."""
    spalten = list(df.columns)
    platzhalter = ", ".join("?" for _ in spalten)
    update = ", ".join(f"{s} = excluded.{s}" for s in spalten if s != schluessel)
    sql = (f"INSERT INTO {tabelle} ({', '.join(spalten)}) VALUES ({platzhalter}) "
           f"ON CONFLICT({schluessel}) DO UPDATE SET {update}")
    zeilen = df.astype(object).where(df.notna(), None).values.tolist()
    con.executemany(sql, zeilen)
    print(f"  {tabelle}: {len(zeilen)} Zeilen gespeichert")


def lesen(ordner, name):
    """Liest eine CSV-Datei, wenn sie in diesem Ordner existiert."""
    pfad = os.path.join(ordner, name + ".csv")
    if not os.path.exists(pfad):
        return None
    return pd.read_csv(pfad, dtype=str)


def lieferung_laden(con, ordner):
    print("Lade", ordner)

    df = lesen(ordner, "products")
    if df is not None:
        einfuegen(con, "products", clean.products_bereinigen(df), "product_id")

    df = lesen(ordner, "campaigns")
    if df is not None:
        einfuegen(con, "campaigns", clean.campaigns_bereinigen(df), "campaign_id")

    df = lesen(ordner, "posts")
    if df is not None:
        einfuegen(con, "posts", clean.posts_bereinigen(df), "post_id")

    df = lesen(ordner, "comments")
    if df is not None:
        df = clean.comments_bereinigen(df)
        # Kommentare zu Posts, die es nicht gibt: behalten, aber post_id leer lassen
        bekannte_posts = {r[0] for r in con.execute("SELECT post_id FROM posts")}
        fehlt = ~df["post_id"].isin(bekannte_posts)
        df["missing_post_id"] = df["post_id"].where(fehlt)
        df["post_id"] = df["post_id"].where(~fehlt)
        print(f"  {fehlt.sum()} Kommentare zeigen auf einen Post, den es nicht gibt")
        einfuegen(con, "comments", df, "comment_id")

    con.commit()