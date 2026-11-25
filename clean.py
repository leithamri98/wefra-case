# clean.py
# Funktionen zum Aufräumen der Rohdaten.

import html
from datetime import datetime, timezone

import pandas as pd

# Alle Datumsformate, die wir in den Exporten gefunden haben
DATUMSFORMATE = [
    "%Y-%m-%d %H:%M:%S",     # 2026-04-21 02:52:00
    "%Y-%m-%d %H:%M",        # 2026-04-21 02:52
    "%Y-%m-%d",              # 2026-04-21
    "%Y-%m-%dT%H:%M:%SZ",    # 2026-01-04T18:49:00Z
    "%d.%m.%Y %H:%M",        # 02.09.2026 16:56  (deutsch)
    "%d.%m.%Y",              # 01.12.2025        (deutsch)
    "%m/%d/%Y %I:%M %p",     # 12/31/2025 02:16 PM (amerikanisch: Monat zuerst)
]

PLATTFORMEN = {
    "facebook": "Facebook", "fb": "Facebook",
    "instagram": "Instagram", "insta": "Instagram", "ig": "Instagram",
    "tiktok": "TikTok",
    "youtube": "YouTube", "yt": "YouTube",
}


def datum(wert, nur_tag=False):
    """Macht aus jedem bekannten Datumsformat das Format 2026-04-21 02:52:00."""
    if pd.isna(wert) or str(wert).strip() == "":
        return None
    wert = str(wert).strip()

    if wert.isdigit():  # Unix-Zeit: Sekunden seit 1970
        d = datetime.fromtimestamp(int(wert), tz=timezone.utc)
    else:
        d = None
        for fmt in DATUMSFORMATE:
            try:
                d = datetime.strptime(wert, fmt)
                break
            except ValueError:
                pass
        if d is None:
            print("  WARNUNG: unbekanntes Datum:", wert)
            return None

    return d.strftime("%Y-%m-%d") if nur_tag else d.strftime("%Y-%m-%d %H:%M:%S")


def zahl(wert):
    """'25.000' -> 25000, leer -> None (nicht 0!)."""
    if pd.isna(wert) or str(wert).strip() == "":
        return None
    return int(str(wert).strip().replace(".", ""))


def produkt_id(wert):
    """'P1' -> 'P01'."""
    wert = str(wert).strip().upper()
    return "P" + wert[1:].zfill(2)


def plattform(wert):
    """'FB', 'facebook', 'Facebook' -> 'Facebook'."""
    return PLATTFORMEN.get(str(wert).strip().lower(), str(wert).strip())


def text(wert):
    """'&lt;3' -> '<3' und Leerzeichen am Rand entfernen."""
    if pd.isna(wert):
        return ""
    return html.unescape(str(wert)).strip()


def campaigns_bereinigen(df):
    df = df.drop_duplicates()
    df["product_id"] = df["product_id"].apply(produkt_id)
    df["start_date"] = df["start_date"].apply(datum, nur_tag=True)
    df["end_date"] = df["end_date"].apply(datum, nur_tag=True)
    df["budget_eur"] = df["budget_eur"].apply(zahl)
    return df


def products_bereinigen(df):
    df = df.drop_duplicates()
    df["product_id"] = df["product_id"].apply(produkt_id)
    df["launch_date"] = df["launch_date"].apply(datum, nur_tag=True)
    return df


def posts_bereinigen(df):
    df = df.drop_duplicates()
    df["platform"] = df["platform"].apply(plattform)
    df["published_at"] = df["published_at"].apply(datum)
    df["impressions"] = df["impressions"].apply(zahl)
    df["likes"] = df["likes"].apply(zahl)
    return df


def comments_bereinigen(df):
    df["comment_text"] = df["comment_text"].apply(text)
    df["created_at"] = df["created_at"].apply(datum)
    df["edited_at"] = df["edited_at"].apply(datum)
    df["likes"] = df["likes"].apply(zahl)
    # Gibt es dieselbe ID mehrmals, behalten wir die neueste Version
    # (die mit dem spätesten edited_at; nicht bearbeitete kommen zuerst).
    df = df.sort_values("edited_at", na_position="first")
    df = df.drop_duplicates(subset="comment_id", keep="last")
    return df