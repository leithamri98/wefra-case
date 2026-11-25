# AI_LOG

## Welche KI-Tools ich benutzt habe

- **Claude (Anthropic)** als Hilfe beim Programmieren: Ich habe mir die Aufgabe Schritt für Schritt
  erklären lassen und Code-Vorschläge bekommen. Jeden Schritt habe ich selbst ausgeführt,
  getestet, mir erklären lassen und committet.
- **Gemini** (Google) als LLM in der Pipeline, zuerst `gemini-3.5-flash`.
- **Groq** mit den offenen Modellen `openai/gpt-oss-20b` und `openai/gpt-oss-120b`,
  nachdem Gemini überlastet war.

## Was die KI falsch gemacht hat und wie ich es gemerkt habe

1. **Veralteter Modellname.** Claude hat `gemini-2.5-flash` vorgeschlagen. Das Modell gibt es
   für neue Nutzer nicht mehr. Gemerkt habe ich es am Fehler `404 NOT_FOUND`. Ich habe mir
   mit `client.models.list()` die verfügbaren Modelle anzeigen lassen und ein anderes gewählt.
   Weil der Modellname in der `.env` steht, musste ich den Code nicht ändern.

2. **Zu allgemeine Stichwörter im Sicherheitsnetz.** Die erste Stichwortliste enthielt „brennen“
   und „trocken“. „brennen“ hat aber bei „Sodbrennen“ angeschlagen (das Problem, gegen das
   Gastrelle hilft) und „trocken“ bei „trockene Hände“ (der Grund, warum man Dermolyx nimmt).
   Das waren ca. 150 Fehlalarme. Gemerkt habe ich es, als ich mir die Treffer pro Stichwort
   angeschaut habe. Ich habe genauere Wörter genommen, z. B. „trockener Mund“ und „gebrannt“.

3. **Falsche Fortschrittsanzeige.** Die Anzeige hat auch Pakete als „fertig“ gezählt, bei denen
   alle Versuche fehlgeschlagen waren. Gemerkt habe ich es, weil alle 8 Versuche mit Fehler 503
   endeten und trotzdem `20 / 2948 fertig` stand. Jetzt zählt sie nur Kommentare, die wirklich
   gespeichert wurden, und schreibt „Paket übersprungen“.

4. **Kaputte `.env`-Datei.** Ein Terminal-Befehl hat eine neue Zeile direkt an die letzte Zeile
   angehängt, ohne Zeilenumbruch. Dadurch hieß ein Modell plötzlich `openai/gpt-oss-20bLLM_PROVIDER=groq`.
   Gemerkt habe ich es am Fehler 404 mit diesem komischen Namen.

## Was ich gelernt habe

- Antworten der KI muss man testen. Vorschläge, die logisch klingen, können trotzdem falsch sein.
- Externe APIs fallen aus (503, 429). Deshalb braucht man Wiederholungsversuche und einen
  Ausweichplan. Hier: mehrere Modelle und ein zweiter Anbieter.