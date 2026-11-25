# report.py
# Erstellt die Ergebnisse: output/classified_comments.csv und die Webseite output/report.html

import csv
import html
import os
from datetime import datetime

AUSGABE = "output"


def csv_exportieren(con):
    """Die Datei für die Abgabe, mit genau den verlangten Spalten."""
    zeilen = con.execute("""
        SELECT comment_id, topic, sentiment, side_effect_flag, reason
        FROM classifications ORDER BY comment_id
    """).fetchall()
    with open(os.path.join(AUSGABE, "classified_comments.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["comment_id", "topic", "sentiment", "side_effect_flag", "reason"])
        for comment_id, topic, sentiment, flag, reason in zeilen:
            w.writerow([comment_id, topic, sentiment, "true" if flag else "false", reason])
    print(f"  CSV: {len(zeilen)} Zeilen in output/classified_comments.csv")


def e(text):
    """Text sicher für HTML machen (z. B. < und > in Kommentaren)."""
    return html.escape(str(text if text is not None else ""))


def tabelle(kopf, zeilen):
    t = "<table><tr>" + "".join(f"<th>{e(k)}</th>" for k in kopf) + "</tr>"
    for z in zeilen:
        t += "<tr>" + "".join(f"<td>{zelle}</td>" for zelle in z) + "</tr>"
    return t + "</table>"


def balken(pos, neu, neg):
    """Ein kleiner Balken in Grün / Grau / Rot für die Stimmung."""
    summe = (pos + neu + neg) or 1
    teile = [(pos, "#2e7d32"), (neu, "#9e9e9e"), (neg, "#c62828")]
    return '<div class="balken">' + "".join(
        f'<span style="width:{100 * n / summe:.1f}%;background:{farbe}"></span>' for n, farbe in teile
    ) + "</div>"


def stimmung_pro_kampagne(con):
    zeilen = con.execute("""
        SELECT ca.campaign_name, pr.product_name,
               SUM(k.sentiment = 'positive'), SUM(k.sentiment = 'neutral'), SUM(k.sentiment = 'negative'),
               COUNT(*)
        FROM classifications k
        JOIN comments c   ON c.comment_id = k.comment_id
        JOIN posts p      ON p.post_id = c.post_id
        JOIN campaigns ca ON ca.campaign_id = p.campaign_id
        JOIN products pr  ON pr.product_id = ca.product_id
        WHERE k.topic != 'spam' AND k.source != 'empty'
        GROUP BY ca.campaign_id ORDER BY ca.start_date
    """).fetchall()
    return tabelle(
        ["Kampagne", "Produkt", "positiv", "neutral", "negativ", "Kommentare", "Verteilung"],
        [[e(n), e(p), pos, neu, neg, ges, balken(pos, neu, neg)] for n, p, pos, neu, neg, ges in zeilen],
    )


def nebenwirkungen_pro_produkt(con):
    zeilen = []
    for product_id, name, wirkstoff in con.execute(
            "SELECT product_id, product_name, active_ingredient FROM products ORDER BY product_id").fetchall():
        anzahl = con.execute("""
            SELECT COUNT(*) FROM classifications k
            JOIN comments c   ON c.comment_id = k.comment_id
            JOIN posts p      ON p.post_id = c.post_id
            JOIN campaigns ca ON ca.campaign_id = p.campaign_id
            WHERE ca.product_id = ? AND k.side_effect_flag = 1
        """, (product_id,)).fetchone()[0]
        fda = con.execute("""
            SELECT reaction, report_count FROM fda_reactions
            WHERE product_id = ? ORDER BY report_count DESC
        """, (product_id,)).fetchall()
        fda_text = ", ".join(f"{e(r.lower())} ({c:,})" for r, c in fda) or "<i>keine Daten</i>"
        zeilen.append([f"<b>{e(name)}</b><br><small>{e(wirkstoff)}</small>", f"<b>{anzahl}</b>", fda_text])

    ohne_post = con.execute("""
        SELECT COUNT(*) FROM classifications k JOIN comments c ON c.comment_id = k.comment_id
        WHERE c.post_id IS NULL AND k.side_effect_flag = 1
    """).fetchone()[0]
    zeilen.append(["<i>Post unbekannt</i><br><small>Produkt nicht zuzuordnen</small>", f"<b>{ohne_post}</b>", "–"])
    return tabelle(["Produkt", "Kommentare mit möglicher Nebenwirkung",
                    "Häufigste Meldungen bei openFDA (Anzahl Berichte)"], zeilen)


def pruefliste(con):
    """Alle markierten Kommentare + alle, die noch nicht ausgewertet sind (lieber zu viel als zu wenig)."""
    zeilen = con.execute("""
        SELECT c.comment_id, c.comment_text, c.created_at,
               COALESCE(pr.product_name, '–'), COALESCE(ca.campaign_name, '–'),
               COALESCE(p.post_id || ' (' || p.platform || ')', 'unbekannt: ' || c.missing_post_id),
               COALESCE(k.reason, 'Noch nicht von der KI ausgewertet'), COALESCE(k.source, 'offen')
        FROM comments c
        LEFT JOIN classifications k ON k.comment_id = c.comment_id
        LEFT JOIN posts p      ON p.post_id = c.post_id
        LEFT JOIN campaigns ca ON ca.campaign_id = p.campaign_id
        LEFT JOIN products pr  ON pr.product_id = ca.product_id
        WHERE k.side_effect_flag = 1 OR k.comment_id IS NULL
        ORDER BY pr.product_name, c.created_at
    """).fetchall()
    tabelle_html = tabelle(
        ["ID", "Kommentar", "Datum", "Produkt", "Kampagne", "Post", "Grund", "Quelle"],
        [[e(i), e(t), e(d), e(pr), e(ca), e(po), e(r), e(s)] for i, t, d, pr, ca, po, r, s in zeilen],
    )
    return len(zeilen), tabelle_html


def webseite_erstellen(con):
    anzahl, liste = pruefliste(con)
    gesamt = con.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
    seite = f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<title>Halvoria Pharma – Kommentar-Auswertung</title>
<style>
  body {{ font-family: Arial, sans-serif; margin: 30px; color: #222; }}
  h1 {{ margin-bottom: 0; }}
  .info {{ color: #666; margin-top: 4px; }}
  table {{ border-collapse: collapse; width: 100%; margin: 10px 0 30px; font-size: 14px; }}
  th, td {{ border: 1px solid #ddd; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #f2f2f2; }}
  .balken {{ display: flex; width: 200px; height: 14px; }}
  .balken span {{ display: block; height: 100%; }}
</style></head><body>
<h1>Kommentar-Auswertung Halvoria Pharma</h1>
<p class="info">{gesamt} Kommentare · erstellt am {datetime.now().strftime("%d.%m.%Y %H:%M")}</p>

<h2>1. Stimmung pro Kampagne</h2>
<p class="info">Ohne Spam und leere Kommentare. Grün = positiv, grau = neutral, rot = negativ.</p>
{stimmung_pro_kampagne(con)}

<h2>2. Mögliche Nebenwirkungen pro Produkt</h2>
<p class="info">openFDA zeigt gemeldete Ereignisse beim Wirkstoff, keine bewiesenen Ursachen.</p>
{nebenwirkungen_pro_produkt(con)}

<h2>3. Muss ein Mensch prüfen ({anzahl})</h2>
<p class="info">Alle Kommentare mit möglicher Nebenwirkung, dazu alle, die noch nicht ausgewertet sind.</p>
{liste}
</body></html>"""
    with open(os.path.join(AUSGABE, "report.html"), "w", encoding="utf-8") as f:
        f.write(seite)
    print(f"  Webseite: output/report.html ({anzahl} Kommentare zur Prüfung)")


def bericht_erstellen(con):
    os.makedirs(AUSGABE, exist_ok=True)
    csv_exportieren(con)
    webseite_erstellen(con)