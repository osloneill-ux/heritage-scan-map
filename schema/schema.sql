-- Heritage Scan Map database. build.py creates heritage.db from the CSV files in data/.
-- The CSV files are the master copy (easy to edit and review on GitHub); this database is
-- rebuilt from them and is never committed.

CREATE TABLE licences (
  licence_id TEXT PRIMARY KEY,          -- SPDX id where one exists, e.g. CC-BY-NC-4.0
  name TEXT NOT NULL,
  url TEXT,
  allows_commercial TEXT,               -- yes / no / check
  allows_derivatives TEXT,              -- yes / no / check
  share_alike TEXT,
  attribution_required TEXT,
  notes TEXT
);

CREATE TABLE providers (
  provider_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  homepage TEXT,
  type TEXT,                            -- archive / platform / museum / person
  how_collected TEXT,
  attribution_note TEXT
);

CREATE TABLE sites (
  site_id TEXT PRIMARY KEY,             -- permanent; never reuse or change
  name_en TEXT NOT NULL,
  name_local TEXT,                      -- name in the local language, e.g. Welsh
  lat REAL, lon REAL,                   -- WGS84
  location_precision TEXT DEFAULT 'exact',  -- exact / generalised / hidden
  site_type TEXT, period TEXT, country TEXT, region TEXT,
  designation TEXT, designation_ref TEXT,   -- e.g. Grade II* listed, Cadw 12345
  wikidata TEXT,                        -- Q-number, links to names in every language
  notes TEXT
);

CREATE TABLE scans (
  scan_id TEXT PRIMARY KEY,             -- permanent; dc-<doi>, sf-<uid>, or hand-made
  site_id TEXT REFERENCES sites(site_id),   -- optional; groups scans of one place
  title TEXT NOT NULL,
  lat REAL, lon REAL,                   -- used when there is no site
  place TEXT,
  data_type TEXT NOT NULL,              -- see DATA_TYPES in build.py
  formats TEXT,                         -- pipe-separated, e.g. LAZ|E57
  capture_date TEXT, published_date TEXT,   -- YYYY-MM-DD (or YYYY)
  provider_id TEXT REFERENCES providers(provider_id),
  creators TEXT,
  credit_line TEXT NOT NULL,
  licence_id TEXT NOT NULL REFERENCES licences(licence_id),
  licence_text TEXT,                    -- the licence wording exactly as the source gives it
  use_type TEXT NOT NULL,               -- link / embed / hosted
  source_url TEXT NOT NULL,
  doi TEXT, viewer_url TEXT, download_url TEXT,
  description TEXT,                     -- our own words, never the source's text
  date_added TEXT, last_checked TEXT, link_status TEXT, licence_accessed_date TEXT,
  review_status TEXT,                   -- imported / approved / candidate / candidate_needs_location
  notes TEXT
);

CREATE INDEX scans_site ON scans(site_id);
CREATE INDEX scans_licence ON scans(licence_id);
