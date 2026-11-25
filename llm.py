# llm.py
# Lässt die KI (Gemini) jeden Kommentar einordnen: Thema, Stimmung, Nebenwirkung ja/nein.
# Es werden nur Kommentare geschickt, die neu sind oder deren Text sich geändert hat.

import hashlib
import json
import os
import time
from datetime import datetime

from dotenv import load_dotenv
from google import genai

load_dotenv()

PAKET_GROESSE = 20     # so viele Kommentare pro Anfrage an die KI
PAUSE_SEKUNDEN = 4     # Pause zwischen den Anfragen (kostenloses Limit)
VERSUCHE = 3           # bei Fehlern (z. B. 503 Überlastung) so oft wiederholen

TOPICS = {"effect", "side_effect", "price_availability", "usage_question", "other", "spam"}
SENTIMENTS = {"positive", "neutral", "negative"}

# Sicherheitsnetz: Wörter, die auf eine Nebenwirkung hindeuten können.
# Findet sich so ein Wort, markieren wir den Kommentar immer, auch wenn die KI "nein" sagt.
STICHWOERTER = [
    "nebenwirkung", "side effect", "schwindel", "dizz", "übel", "nause", "kopfschmerz", "headache",
    "trockener mund", "trockenen mund", "mund trocken", "dry mouth", "ausschlag", "rash", "rötung",
    "redness", "allerg", "gebrannt", "brennt auf der haut", "sting",
    "durchfall", "diarrh", "verstopf", "constipat", "erbrech", "vomit",
    "herzrasen", "palpitat", "benommen", "groggy", "drowsy", "hangover", "kater", "dünner",
    "thinner", "albtr", "nightmare", "ist das normal", "is this normal", "is that normal",
]


def fingerabdruck(text):
    """Kurzer Fingerabdruck (Hash) des Textes. Ändert sich der Text, ändert sich der Hash."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stichwort_finden(text):
    text = text.lower()
    for wort in STICHWOERTER:
        if wort in text:
            return wort
    return None


def zu_bearbeiten(con):
    """Kommentare ohne Auswertung oder mit geändertem Text (z. B. bearbeitet in delivery_2)."""
    alte = dict(con.execute("SELECT comment_id, text_hash FROM classifications"))
    offen = []
    for comment_id, text in con.execute("SELECT comment_id, comment_text FROM comments"):
        if alte.get(comment_id) != fingerabdruck(text or ""):
            offen.append((comment_id, text or ""))
    return offen


def ki_fragen(client, model, prompt_vorlage, paket):
    """Schickt ein Paket Kommentare an die KI und gibt die Antwort als Liste zurück."""
    kommentare = json.dumps([{"id": i, "text": t} for i, t in paket], ensure_ascii=False)
    prompt = prompt_vorlage.replace("{comments}", kommentare)
    for versuch in range(1, VERSUCHE + 1):
        try:
            antwort = client.models.generate_content(
                model=model,
                contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0},
            )
            return json.loads(antwort.text)
        except Exception as fehler:
            print(f"    Versuch {versuch} fehlgeschlagen: {str(fehler)[:120]}")
            time.sleep(10 * versuch)  # immer länger warten
    return []


def speichern(con, comment_id, text, topic, sentiment, flag, reason, source, model):
    con.execute(
        """INSERT OR REPLACE INTO classifications
           (comment_id, topic, sentiment, side_effect_flag, reason, source, text_hash, model, classified_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (comment_id, topic, sentiment, int(flag), reason, source, fingerabdruck(text), model,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )


def ergebnis_pruefen(con, ergebnis, texte, model):
    """Prüft die Antwort der KI und wendet die Regel 'keine Nebenwirkung übersehen' an."""
    comment_id = ergebnis.get("id")
    if comment_id not in texte:
        return  # die KI hat eine ID erfunden -> ignorieren
    text = texte[comment_id]

    topic = ergebnis.get("topic") if ergebnis.get("topic") in TOPICS else "other"
    sentiment = ergebnis.get("sentiment") if ergebnis.get("sentiment") in SENTIMENTS else "neutral"
    flag = ergebnis.get("side_effect_flag") in (True, "true", "True", 1)
    reason = str(ergebnis.get("reason", ""))[:300]
    source = "llm"

    # Regel aus der Aufgabe: Nebenwirkung erwähnt -> Thema ist side_effect
    if topic == "side_effect":
        flag = True
    if flag:
        topic = "side_effect"

    # Sicherheitsnetz: Stichwort gefunden, aber KI sagt "keine Nebenwirkung" -> trotzdem markieren
    wort = stichwort_finden(text)
    if wort and not flag:
        flag = True
        topic = "side_effect"
        reason = f"Safety net: keyword '{wort}' found (LLM said: {reason})"
        source = "llm+keyword"

    speichern(con, comment_id, text, topic, sentiment, flag, reason, source, model)


def kommentare_auswerten(con):
    offen = zu_bearbeiten(con)
    limit = os.environ.get("LLM_LIMIT")  # zum Testen: nur die ersten X Kommentare
    if limit:
        offen = offen[: int(limit)]
    print(f"  KI: {len(offen)} Kommentare sind neu oder geändert")
    if not offen:
        return

    # Leere Kommentare brauchen keine KI
    model = os.environ["GEMINI_MODEL"]
    leer = [(i, t) for i, t in offen if t.strip() == ""]
    for comment_id, text in leer:
        speichern(con, comment_id, text, "other", "neutral", False, "Empty comment", "empty", "-")
    offen = [(i, t) for i, t in offen if t.strip() != ""]

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    with open("prompt.txt", encoding="utf-8") as f:
        prompt_vorlage = f.read()

    for start in range(0, len(offen), PAKET_GROESSE):
        paket = offen[start : start + PAKET_GROESSE]
        texte = dict(paket)
        for ergebnis in ki_fragen(client, model, prompt_vorlage, paket):
            ergebnis_pruefen(con, ergebnis, texte, model)
        con.commit()  # nach jedem Paket speichern: bei einem Abbruch ist nichts verloren
        print(f"    {min(start + PAKET_GROESSE, len(offen))} / {len(offen)} fertig")
        time.sleep(PAUSE_SEKUNDEN) 