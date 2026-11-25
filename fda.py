# fda.py
# Holt von openFDA die am häufigsten gemeldeten Nebenwirkungen pro Wirkstoff.

import re

import requests

FDA_URL = "https://api.fda.gov/drug/event.json"
ANZAHL = 10  # die Top 10 Nebenwirkungen


def wirkstoff_name(active_ingredient):
    """'Diphenhydramine HCl 50 mg' -> 'diphenhydramine'
       'Calcium Carbonate 680mg'   -> 'calcium carbonate'
       'hydrocortisone 1%'         -> 'hydrocortisone'"""
    name = active_ingredient.lower()
    name = re.sub(r"\d.*$", "", name)      # ab der ersten Ziffer alles weg (Dosis)
    name = re.sub(r"\bhcl\b", "", name)    # Salz-Angabe weg
    return name.strip()


def nebenwirkungen_holen(wirkstoff):
    """Fragt openFDA: Welche Reaktionen werden für diesen Wirkstoff am häufigsten gemeldet?
    openFDA zählt selbst (count=...), wir laden also keine einzelnen Berichte herunter."""
    params = {
        "search": f'patient.drug.openfda.generic_name:"{wirkstoff}"',
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": ANZAHL,
    }
    antwort = requests.get(FDA_URL, params=params, timeout=30)
    antwort.raise_for_status()
    return antwort.json()["results"]  # Liste wie [{"term": "DROWSINESS", "count": 1234}, ...]


def fda_laden(con):
    """Holt die Daten nur für Produkte, für die wir noch nichts gespeichert haben."""
    produkte = con.execute("""
        SELECT product_id, active_ingredient FROM products
        WHERE product_id NOT IN (SELECT DISTINCT product_id FROM fda_reactions)
    """).fetchall()

    for product_id, active_ingredient in produkte:
        wirkstoff = wirkstoff_name(active_ingredient)
        try:
            ergebnisse = nebenwirkungen_holen(wirkstoff)
        except Exception as fehler:
            # Kein Abbruch der ganzen Pipeline, wenn openFDA nicht erreichbar ist
            print(f"  openFDA-Fehler für {wirkstoff}: {fehler}")
            continue
        for e in ergebnisse:
            con.execute(
                "INSERT OR REPLACE INTO fda_reactions VALUES (?, ?, ?, ?)",
                (product_id, wirkstoff, e["term"], e["count"]),
            )
        print(f"  openFDA: {len(ergebnisse)} Nebenwirkungen für {wirkstoff} gespeichert")
    con.commit()