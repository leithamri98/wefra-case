# db.py
# Alles, was mit der Datenbank zu tun hat.

import sqlite3

DB_DATEI = "wefra.db"


def verbinden():
    """Öffnet die Datenbank. Gibt es die Datei noch nicht, wird sie angelegt."""
    con = sqlite3.connect(DB_DATEI)
    con.execute("PRAGMA foreign_keys = ON")  # Verbindungen zwischen Tabellen prüfen
    return con


def tabellen_anlegen(con):
    """Liest schema.sql und legt die Tabellen an (nur wenn sie noch fehlen)."""
    with open("schema.sql", encoding="utf-8") as f:
        con.executescript(f.read())


if __name__ == "__main__":
    con = verbinden()
    tabellen_anlegen(con)
    namen = con.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    print("Tabellen in der Datenbank:", [n[0] for n in namen])
    con.close()