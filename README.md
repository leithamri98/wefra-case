# Campaign Comment Insights – Testaufgabe WEFRA LIFE

Wir bekommen CSV-Dateien von einer Firma: Produkte, Kampagnen, Posts auf Instagram, Facebook, TikTok und YouTube und die Kommentare dazu. Die Kommentare werden aufgeräumt, in einer Datenbank gespeichert und mit Hilfe von KI gelesen und analysiert. Am Ende kommen eine CSV-Datei und eine Webseite raus. Die Webseite zeigt die Stimmung pro Kampagne und eine Liste von Kommentaren mit möglichen Nebenwirkungen, die ein Mensch prüfen muss. Das Programm kann man mit jeder neuen Lieferung wieder starten, ohne Duplikate.

## Einrichten und starten

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install pandas requests openai google-genai python-dotenv
```

Datei `.env` anlegen:

```
LLM_PROVIDER=groq
GROQ_API_KEY=...
GROQ_MODEL=openai/gpt-oss-120b,qwen/qwen3.8-27b,openai/gpt-oss-20b
GEMINI_API_KEY=...
GEMINI_MODEL=gemini-3.5-flash
```

Pipeline starten (eine Lieferung pro Aufruf):

```bash
python main.py data/delivery_1
python main.py data/delivery_2
```

Ergebnis: `output/classified_comments.csv` und `output/report.html` (im Browser öffnen).

## Aufbau

- `main.py`: der Startpunkt. Man gibt den Ordner einer Lieferung mit (`python main.py data/delivery_1`). Dann ruft main.py alle Schritte nacheinander auf: laden, openFDA, KI, Bericht.
- `clean.py`: räumt die Daten aus den CSV-Dateien auf (Datum, Plattform, Zahlen, Text)
- `load.py`: liest die CSV-Dateien, räumt sie mit clean.py auf und speichert sie in der Datenbank, ohne Duplikate
- `fda.py`: holt von openFDA die am häufigsten gemeldeten Nebenwirkungen pro Wirkstoff
- `llm.py`: schickt die Kommentare in Paketen an die KI. Die KI entscheidet Thema, Stimmung und ob eine Nebenwirkung erwähnt wird. Es werden nur neue oder geänderte Kommentare geschickt.
- `prompt.txt`: der Text mit den Anweisungen für die KI (die Themen, die Regeln für Nebenwirkungen, das Antwortformat)
- `report.py`: erstellt die Ergebnisse: die CSV-Datei und die Webseite `report.html`
- `schema.sql`: der Bauplan der Datenbank: welche Tabellen es gibt und wie sie verbunden sind
- `db.py`: öffnet die Datenbank `wefra.db` und legt die Tabellen nach dem Bauplan an
- `explore.py`: ein kleines Skript, mit dem ich am Anfang die Daten untersucht und die Fehler gefunden habe

## Datenbank

```mermaid
erDiagram
    products ||--o{ campaigns : "hat"
    campaigns ||--o{ posts : "hat"
    posts ||--o{ comments : "hat"
    products ||--o{ fda_reactions : "hat"
    comments ||--o| classifications : "wird ausgewertet"

    products { TEXT product_id PK }
    campaigns { TEXT campaign_id PK
                TEXT product_id FK }
    posts { TEXT post_id PK
            TEXT campaign_id FK }
    comments { TEXT comment_id PK
               TEXT post_id FK
               TEXT missing_post_id }
    fda_reactions { TEXT product_id FK
                    TEXT reaction }
    classifications { TEXT comment_id PK
                      TEXT text_hash }
```

## Datenbereinigung: Was ich gefunden habe und was ich gemacht habe

| Problem | Was ich gemacht habe | Warum |
|---|---|---|
| Doppelte Zeilen (1 Kampagne, 1 Post, 75 Kommentare) | nur eine Kopie behalten | exakt gleiche Zeilen, also ein Fehler beim Export |
| Plattform in 10 Schreibweisen (FB, Insta, tiktok …) | auf Facebook, Instagram, TikTok, YouTube vereinheitlicht | sonst wird z. B. „FB“ und „Facebook“ getrennt gezählt |
| `P1` statt `P01` bei einer Kampagne | zu `P01` korrigiert | sonst findet die Kampagne ihr Produkt nicht |
| Budget `25.000` mit Punkt | in die Zahl 25000 umgewandelt | der Punkt ist ein deutscher Tausenderpunkt |
| Datum in 5 Formaten (deutsch, amerikanisch mit AM/PM, ISO mit Z, Unix-Zeit) | alles in `JJJJ-MM-TT HH:MM:SS` umgewandelt | nur so kann man sortieren und filtern |
| Kommentare zu Posts, die es nicht gibt | behalten und ausgewertet (siehe nächster Abschnitt) | keine Nebenwirkung darf verloren gehen |
| Leere Kommentare | behalten, aber nicht an die KI geschickt, Thema „other“ | ohne Text gibt es nichts zu analysieren |
| HTML-Zeichen wie `&lt;3` und Leerzeichen am Rand | zurück in `<3` umgewandelt, Leerzeichen entfernt | der Text soll so aussehen, wie der Mensch ihn geschrieben hat |
| Posts ohne Impressions | leer gelassen (NULL), nicht 0 | die Information fehlt, 0 wäre falsch |

Beim amerikanischen Datum (`12/31/2025`) habe ich geprüft, dass der Monat zuerst steht: Die erste Zahl ist nie größer als 12.

## Kommentare zu Posts, die es nicht gibt

25 Kommentare in delivery_1 zeigen auf Posts, die es im Export nicht gibt (z. B. `PO9682`).
Die echten Posts heißen `PO0001` bis `PO0114`, deshalb sieht das nach einem Fehler im Export aus.
Ich weiß aber nicht sicher, ob der Post gelöscht wurde, fehlt oder die ID falsch ist.

Ich habe die Kommentare **nicht gelöscht**. Der Kommentar selbst ist echt und kann eine
Nebenwirkung beschreiben. Wenn ich ihn lösche, übersehe ich sie vielleicht, und das ist
in dieser Aufgabe das Schlimmste, was passieren kann.

In der Datenbank steht bei diesen Kommentaren `post_id` leer (NULL), weil der Foreign Key
keinen Post erlaubt, den es nicht gibt. Die originale ID speichere ich in `missing_post_id`,
damit sie nicht verloren geht. Die KI wertet die Kommentare ganz normal aus. Auf der Webseite
steht beim Post „unbekannt: PO9682“, und wenn eine Nebenwirkung drinsteht, kommt der Kommentar
trotzdem in die Prüfliste.

## Die KI-Auswertung

- Die Kommentare gehen in Paketen von 10 an die KI. So bleibe ich im kostenlosen Limit.
- Der Prompt steht in `prompt.txt`. Die wichtigste Regel darin: lieber einmal zu viel
  als eine Nebenwirkung übersehen. Wenn eine Nebenwirkung erwähnt wird, ist das Thema
  immer `side_effect`.
- **Sicherheitsnetz:** Nach der KI prüft eine Stichwortliste (z. B. „übel“, „headache“,
  „Herzrasen“). Steht so ein Wort im Kommentar und die KI sagt „keine Nebenwirkung“,
  wird der Kommentar trotzdem markiert. In delivery_1 ist das 7-mal passiert.
- **Nur neue oder geänderte Kommentare:** Für jeden Text speichere ich einen Hash
  (Fingerabdruck). Beim nächsten Start bekommt die KI nur Kommentare ohne Auswertung
  oder mit geändertem Hash. Bei delivery_2 waren das 464 von 503.
- **Ausfälle:** Zuerst habe ich Gemini benutzt. Gemini war am Tag der Auswertung bei
  allen Modellen überlastet (Fehler 503). Deshalb kann das Programm jetzt auch Groq
  benutzen (`LLM_PROVIDER` in der `.env`). Bei Fehlern versucht es das nächste Modell
  aus der Liste. Welches Modell welchen Kommentar bewertet hat, steht in der Spalte `model`.
- Leere Kommentare gehen nicht an die KI, sie bekommen automatisch `other`.

**Vergleich mit den Team-Labels (Bonus A, `compare.py`):**
Thema 95 %, Stimmung 90 %, Nebenwirkung 100 % gleich, **0 übersehene Nebenwirkungen**.
Die 2 Unterschiede: „Wer hat die Werbung gemacht? Musik ist super“ hat die KI als Spam
eingeordnet, weil das Wort „Werbung“ vorkommt. „Felt a bit sick … probably the pizza“
hat sie als neutral statt negativ bewertet, weil der Kommentar gemischt ist.
Die Stichprobe hat nur 20 Kommentare, das ist also nur ein grober Hinweis.

## openFDA

Pro Produkt frage ich openFDA mit dem Wirkstoff (z. B. `diphenhydramine`). Ich lade keine
einzelnen Berichte herunter, sondern lasse openFDA mit `count` zählen und speichere die
Top 10 in der Tabelle `fda_reactions`. Für Produkte, die schon Daten haben, frage ich
nicht nochmal.

Einschränkung: openFDA zählt jeden Bericht, in dem der Wirkstoff vorkommt, auch wenn der
Patient viele andere Medikamente genommen hat. Deshalb stehen oben Einträge wie
„off label use“ oder „drug ineffective“, die keine echten Nebenwirkungen sind. Die Zahlen
zeigen Meldungen, keine bewiesenen Ursachen.

## Was ich mit mehr Zeit machen würde

- Verneinungen besser erkennen („keine Nebenwirkungen“, „nichts davon“). Im Moment
  landen solche Kommentare als Fehlalarm in der Prüfliste.
- Bei openFDA Einträge wie „off label use“ herausfiltern und nur Berichte nehmen,
  in denen der Wirkstoff als Verdacht gemeldet ist.
- Kommentare ohne Post neu zuordnen, wenn der Post in einer späteren Lieferung kommt.
- Automatische Tests für `clean.py` (z. B. für jedes Datumsformat).
- Eine Webseite mit Filtern (z. B. nach Produkt oder Plattform) mit Flask oder Streamlit.
- Mehr Kommentare vom Team labeln lassen, um die KI besser zu prüfen.