# main.py
# Startet die Pipeline für einen Lieferungs-Ordner.
# Beispiel:  python main.py data/delivery_1

import sys

import db
import load
import llm
import fda
import report

if len(sys.argv) != 2:
    print("Bitte so starten: python main.py data/delivery_1")
    sys.exit(1)

ordner = sys.argv[1]

con = db.verbinden()
db.tabellen_anlegen(con)
load.lieferung_laden(con, ordner)
fda.fda_laden(con)
llm.kommentare_auswerten(con)
report.bericht_erstellen(con)
con.close()
print("Fertig.") 