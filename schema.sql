-- Die Tabellen unserer Datenbank.
-- Die Kette: comments -> posts -> campaigns -> products

CREATE TABLE IF NOT EXISTS products (
    product_id        TEXT PRIMARY KEY,
    product_name      TEXT NOT NULL,
    category          TEXT,
    form              TEXT,
    active_ingredient TEXT,
    launch_date       TEXT
);

CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id   TEXT PRIMARY KEY,
    product_id    TEXT NOT NULL REFERENCES products(product_id),
    campaign_name TEXT NOT NULL,
    start_date    TEXT,
    end_date      TEXT,
    budget_eur    INTEGER,
    target_age    TEXT
);

CREATE TABLE IF NOT EXISTS posts (
    post_id      TEXT PRIMARY KEY,
    campaign_id  TEXT NOT NULL REFERENCES campaigns(campaign_id),
    platform     TEXT,
    published_at TEXT,
    impressions  INTEGER,          
    likes        INTEGER
);

CREATE TABLE IF NOT EXISTS comments (
    comment_id      TEXT PRIMARY KEY,
    post_id         TEXT REFERENCES posts(post_id),  -- NULL, wenn der Post nicht existiert
    missing_post_id TEXT,                            
    author_handle   TEXT,
    created_at      TEXT,
    edited_at       TEXT,
    comment_text    TEXT,
    likes           INTEGER
);

-- Häufigste Nebenwirkungen laut openFDA, pro Produkt
CREATE TABLE IF NOT EXISTS fda_reactions (
    product_id   TEXT NOT NULL REFERENCES products(product_id),
    ingredient   TEXT NOT NULL,     -- wonach wir bei openFDA gesucht haben
    reaction     TEXT NOT NULL,     -- z. B. DROWSINESS
    report_count INTEGER,           -- in wie vielen Meldungen sie vorkommt
    PRIMARY KEY (product_id, reaction)
);

-- Ergebnis der KI-Auswertung, ein Eintrag pro Kommentar
CREATE TABLE IF NOT EXISTS classifications (
    comment_id       TEXT PRIMARY KEY REFERENCES comments(comment_id),
    topic            TEXT,     -- effect, side_effect, price_availability, usage_question, other, spam
    sentiment        TEXT,     -- positive, neutral, negative
    side_effect_flag INTEGER,  -- 1 = muss ein Mensch prüfen, 0 = nein
    reason           TEXT,
    source           TEXT,     -- llm, llm+keyword (Sicherheitsnetz), empty
    text_hash        TEXT,     -- Fingerabdruck des Textes: ändert sich der Text, werten wir neu aus
    model            TEXT,
    classified_at    TEXT
);