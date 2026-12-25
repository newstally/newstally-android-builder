-- NewsTally India-wide AI newsroom.
-- Metadata-first, permission-gated ingestion; never stores publisher full-text or images.
ALTER TABLE nt_knowledge_sources ADD COLUMN region TEXT;
ALTER TABLE nt_knowledge_sources ADD COLUMN jurisdiction_slug TEXT;
ALTER TABLE nt_knowledge_sources ADD COLUMN source_role TEXT NOT NULL DEFAULT 'publisher';
ALTER TABLE nt_knowledge_sources ADD COLUMN permission_status TEXT NOT NULL DEFAULT 'review_required';
ALTER TABLE nt_knowledge_sources ADD COLUMN permission_code TEXT;
ALTER TABLE nt_knowledge_sources ADD COLUMN permission_note TEXT;
ALTER TABLE nt_knowledge_sources ADD COLUMN discovery_status TEXT NOT NULL DEFAULT 'not_checked';
ALTER TABLE nt_knowledge_items ADD COLUMN jurisdiction_slug TEXT;
ALTER TABLE nt_knowledge_items ADD COLUMN region TEXT;

CREATE TABLE IF NOT EXISTS nt_newsroom_jurisdictions (
  slug TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  region TEXT NOT NULL,
  jurisdiction_type TEXT NOT NULL,
  official_portal_url TEXT,
  language_codes TEXT NOT NULL DEFAULT '["en"]',
  enabled INTEGER NOT NULL DEFAULT 1,
  created_at_ms INTEGER NOT NULL
);

INSERT OR IGNORE INTO nt_newsroom_jurisdictions
(slug,name,region,jurisdiction_type,official_portal_url,language_codes,enabled,created_at_ms) VALUES
('andhra-pradesh','Andhra Pradesh','South','state','https://ap.gov.in','["en","te"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('arunachal-pradesh','Arunachal Pradesh','Northeast','state','https://arunachalpradesh.gov.in','["en"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('assam','Assam','Northeast','state','https://assam.gov.in','["en","as"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('bihar','Bihar','East','state','https://state.bihar.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('chhattisgarh','Chhattisgarh','Central','state','https://www.cgstate.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('goa','Goa','West','state','https://www.goa.gov.in','["en","kok"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('gujarat','Gujarat','West','state','https://gujaratindia.gov.in','["en","gu"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('haryana','Haryana','North','state','https://haryana.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('himachal-pradesh','Himachal Pradesh','North','state','https://himachal.nic.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('jharkhand','Jharkhand','East','state','https://jharkhand.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('karnataka','Karnataka','South','state','https://www.karnataka.gov.in','["en","kn"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('kerala','Kerala','South','state','https://www.kerala.gov.in','["en","ml"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('madhya-pradesh','Madhya Pradesh','Central','state','https://www.mp.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('maharashtra','Maharashtra','West','state','https://www.maharashtra.gov.in','["en","mr"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('manipur','Manipur','Northeast','state','https://manipur.gov.in','["en","mni"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('meghalaya','Meghalaya','Northeast','state','https://meghalaya.gov.in','["en"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('mizoram','Mizoram','Northeast','state','https://mizoram.nic.in','["en","lus"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('nagaland','Nagaland','Northeast','state','https://nagaland.gov.in','["en"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('odisha','Odisha','East','state','https://odisha.gov.in','["en","or"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('punjab','Punjab','North','state','https://punjab.gov.in','["en","pa"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('rajasthan','Rajasthan','North','state','https://rajasthan.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('sikkim','Sikkim','Northeast','state','https://sikkim.gov.in','["en"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('tamil-nadu','Tamil Nadu','South','state','https://tn.gov.in','["en","ta"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('telangana','Telangana','South','state','https://telangana.gov.in','["en","te"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('tripura','Tripura','Northeast','state','https://tripura.gov.in','["en","bn"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('uttar-pradesh','Uttar Pradesh','North','state','https://up.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('uttarakhand','Uttarakhand','North','state','https://uk.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('west-bengal','West Bengal','East','state','https://wb.gov.in','["en","bn"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('andaman-and-nicobar','Andaman & Nicobar Islands','East','union_territory','https://www.andaman.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('chandigarh','Chandigarh','North','union_territory','https://chandigarh.gov.in','["en","hi","pa"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('dnh-and-dd','Dadra & Nagar Haveli and Daman & Diu','West','union_territory','https://dnh.gov.in','["en","gu","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('delhi','Delhi','North','union_territory','https://delhi.gov.in','["en","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('jammu-and-kashmir','Jammu & Kashmir','North','union_territory','https://www.jk.gov.in','["en","ur","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('ladakh','Ladakh','North','union_territory','https://ladakh.nic.in','["en","ur","hi"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('lakshadweep','Lakshadweep','South','union_territory','https://lakshadweep.nic.in','["en","ml"]',1,CAST(strftime('%s','now') AS INTEGER)*1000),
('puducherry','Puducherry','South','union_territory','https://py.gov.in','["en","ta"]',1,CAST(strftime('%s','now') AS INTEGER)*1000);

-- One official portal candidate per jurisdiction, all disabled until a feed/permission review is completed.
INSERT OR IGNORE INTO nt_knowledge_sources
(id,name,category,source_type,feed_url,site_url,language,country,license_status,enabled,priority,trust_score,interval_minutes,next_check_at_ms,failure_count,created_at_ms,updated_at_ms,crawl_enabled,next_site_crawl_at_ms,max_pages_per_day,region,jurisdiction_slug,source_role,permission_status,permission_code,permission_note,discovery_status)
SELECT 'nr-gov-'||slug, name||' Government Portal','State Government','newsroom_candidate',NULL,official_portal_url,'en','IN','official_directory_candidate',0,5,95,720,0,0,CAST(strftime('%s','now') AS INTEGER)*1000,CAST(strftime('%s','now') AS INTEGER)*1000,0,0,0,region,slug,'government','review_required',NULL,NULL,'not_checked'
FROM nt_newsroom_jurisdictions;

-- Daman portal is a second official entry for the combined DNH & DD UT.
INSERT OR IGNORE INTO nt_knowledge_sources
(id,name,category,source_type,feed_url,site_url,language,country,license_status,enabled,priority,trust_score,interval_minutes,next_check_at_ms,failure_count,created_at_ms,updated_at_ms,crawl_enabled,next_site_crawl_at_ms,max_pages_per_day,region,jurisdiction_slug,source_role,permission_status,permission_code,permission_note,discovery_status)
VALUES('nr-gov-daman','Daman Government Portal','State Government','newsroom_candidate',NULL,'https://daman.nic.in','en','IN','official_directory_candidate',0,5,95,720,0,0,CAST(strftime('%s','now') AS INTEGER)*1000,CAST(strftime('%s','now') AS INTEGER)*1000,0,0,0,'West','dnh-and-dd','government','review_required',NULL,NULL,'not_checked');

-- Central government press releases remain national evidence rather than being assigned to a state.
UPDATE nt_knowledge_sources
SET source_role='government',region='India',permission_status='review_required',discovery_status='not_checked'
WHERE id IN ('pib-en','pib-hi');

UPDATE nt_knowledge_sources SET source_role='government',region='Central',jurisdiction_slug='madhya-pradesh',permission_status='review_required'
WHERE id='mp-gov';
UPDATE nt_knowledge_sources SET source_role='government',region='North',jurisdiction_slug='uttar-pradesh',permission_status='review_required'
WHERE id='up-gov';
UPDATE nt_knowledge_sources SET source_role='government',region='West',jurisdiction_slug='maharashtra',permission_status='review_required'
WHERE id='maha-gov';

CREATE INDEX IF NOT EXISTS idx_nt_knowledge_sources_newsroom_due
ON nt_knowledge_sources(source_type,enabled,permission_status,next_check_at_ms,priority);
CREATE INDEX IF NOT EXISTS idx_nt_knowledge_sources_newsroom_jurisdiction
ON nt_knowledge_sources(jurisdiction_slug,source_role,permission_status);
CREATE INDEX IF NOT EXISTS idx_nt_knowledge_items_newsroom_state_date
ON nt_knowledge_items(jurisdiction_slug,published_at_ms DESC);

CREATE TABLE IF NOT EXISTS nt_newsroom_story_groups (
  id TEXT PRIMARY KEY,
  jurisdiction_slug TEXT NOT NULL,
  region TEXT NOT NULL,
  title TEXT NOT NULL,
  normalized_title TEXT NOT NULL,
  category TEXT NOT NULL,
  first_seen_at_ms INTEGER NOT NULL,
  last_seen_at_ms INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'new',
  UNIQUE(jurisdiction_slug,normalized_title)
);
CREATE INDEX IF NOT EXISTS idx_nt_newsroom_stories_state_time
ON nt_newsroom_story_groups(jurisdiction_slug,last_seen_at_ms DESC);
CREATE INDEX IF NOT EXISTS idx_nt_newsroom_stories_region_time
ON nt_newsroom_story_groups(region,last_seen_at_ms DESC);

CREATE TABLE IF NOT EXISTS nt_newsroom_story_evidence (
  story_id TEXT NOT NULL,
  item_id TEXT NOT NULL,
  source_id TEXT NOT NULL,
  source_role TEXT NOT NULL,
  source_domain TEXT NOT NULL,
  added_at_ms INTEGER NOT NULL,
  PRIMARY KEY(story_id,item_id),
  UNIQUE(item_id)
);
CREATE INDEX IF NOT EXISTS idx_nt_newsroom_evidence_story
ON nt_newsroom_story_evidence(story_id,source_domain);

CREATE TABLE IF NOT EXISTS nt_newsroom_drafts (
  id TEXT PRIMARY KEY,
  story_id TEXT NOT NULL,
  jurisdiction_slug TEXT NOT NULL,
  region TEXT NOT NULL,
  title TEXT NOT NULL,
  summary TEXT NOT NULL DEFAULT '',
  body TEXT NOT NULL,
  category TEXT NOT NULL,
  language TEXT NOT NULL DEFAULT 'en',
  seo_title TEXT NOT NULL DEFAULT '',
  meta_description TEXT NOT NULL DEFAULT '',
  keywords_json TEXT NOT NULL DEFAULT '[]',
  source_refs_json TEXT NOT NULL DEFAULT '[]',
  evidence_level TEXT NOT NULL DEFAULT 'single-source',
  status TEXT NOT NULL DEFAULT 'review',
  created_by TEXT NOT NULL,
  created_at_ms INTEGER NOT NULL,
  updated_at_ms INTEGER NOT NULL,
  reviewed_by TEXT,
  reviewed_at_ms INTEGER,
  published_author_post_id TEXT
);
CREATE INDEX IF NOT EXISTS idx_nt_newsroom_drafts_status_time
ON nt_newsroom_drafts(status,created_at_ms DESC);
CREATE INDEX IF NOT EXISTS idx_nt_newsroom_drafts_state_time
ON nt_newsroom_drafts(jurisdiction_slug,created_at_ms DESC);

CREATE TABLE IF NOT EXISTS nt_newsroom_daily_usage (
  day TEXT PRIMARY KEY,
  source_fetches INTEGER NOT NULL DEFAULT 0,
  items_inserted INTEGER NOT NULL DEFAULT 0,
  rows_written_estimate INTEGER NOT NULL DEFAULT 0,
  updated_at_ms INTEGER NOT NULL
);
