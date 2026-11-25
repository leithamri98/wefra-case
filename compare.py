# compare.py
# Bonus A: Vergleicht die Ergebnisse der KI mit den 20 Kommentaren,
# die das WEFRA-Team selbst bewertet hat (labelled_sample.csv).

import sqlite3

import pandas as pd

team = pd.read_csv("labelled_sample.csv", dtype=str)
con = sqlite3.connect("wefra.db")
ki = pd.read_sql("SELECT comment_id, topic, sentiment, side_effect_flag, source FROM classifications", con)
ki["side_effect_flag"] = ki["side_effect_flag"].map({1: "true", 0: "false"})

vergleich = team.merge(ki, on="comment_id", suffixes=("_team", "_ki"))
print(f"{len(vergleich)} von {len(team)} Kommentaren gefunden\n")

for spalte in ["topic", "sentiment", "side_effect_flag"]:
    gleich = (vergleich[spalte + "_team"] == vergleich[spalte + "_ki"]).sum()
    print(f"{spalte:17} {gleich} / {len(vergleich)} gleich ({100 * gleich / len(vergleich):.0f} %)")

# Das Wichtigste: Hat die KI eine Nebenwirkung übersehen, die das Team markiert hat?
uebersehen = vergleich[(vergleich["side_effect_flag_team"] == "true") & (vergleich["side_effect_flag_ki"] == "false")]
print(f"\nÜbersehene Nebenwirkungen: {len(uebersehen)}")

print("\nAlle Unterschiede:")
for _, z in vergleich.iterrows():
    unterschiede = [s for s in ["topic", "sentiment", "side_effect_flag"] if z[s + "_team"] != z[s + "_ki"]]
    if unterschiede:
        print(f"- {z['comment_text'][:70]}")
        for s in unterschiede:
            print(f"    {s}: Team = {z[s + '_team']}, KI = {z[s + '_ki']}")