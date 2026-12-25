-- Personalized recommendation profiles for For You and NTquick.
-- This migration adds isolated, additive tables; existing article and analytics
-- data remains untouched.
CREATE TABLE IF NOT EXISTS nt_recommendation_state (
  user_id TEXT NOT NULL,
  surface TEXT NOT NULL CHECK (surface IN ('FOR_YOU', 'NTQUICK')),
  paused INTEGER NOT NULL DEFAULT 0,
  profile_version INTEGER NOT NULL DEFAULT 1,
  interest_profile_json TEXT NOT NULL DEFAULT '[]',
  blocked_content_ids_json TEXT NOT NULL DEFAULT '[]',
  updated_at_ms INTEGER NOT NULL,
  PRIMARY KEY (user_id, surface)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS nt_recommendation_interests (
  user_id TEXT NOT NULL,
  surface TEXT NOT NULL CHECK (surface IN ('FOR_YOU', 'NTQUICK')),
  interest_type TEXT NOT NULL CHECK (interest_type IN ('category', 'topic', 'entity')),
  interest_key TEXT NOT NULL,
  score REAL NOT NULL DEFAULT 50,
  positive_events INTEGER NOT NULL DEFAULT 0,
  negative_events INTEGER NOT NULL DEFAULT 0,
  last_event_ms INTEGER NOT NULL DEFAULT 0,
  updated_at_ms INTEGER NOT NULL,
  is_explicit INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, surface, interest_type, interest_key)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS nt_recommendation_events (
  event_id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL,
  surface TEXT NOT NULL CHECK (surface IN ('FOR_YOU', 'NTQUICK')),
  content_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  duration_ms INTEGER NOT NULL DEFAULT 0,
  category TEXT NOT NULL DEFAULT '',
  topic_keys TEXT NOT NULL DEFAULT '[]',
  entity_keys TEXT NOT NULL DEFAULT '[]',
  weight REAL NOT NULL DEFAULT 0,
  occurred_at_ms INTEGER NOT NULL,
  created_at_ms INTEGER NOT NULL,
  applied INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS nt_recommendation_feedback (
  user_id TEXT NOT NULL,
  surface TEXT NOT NULL CHECK (surface IN ('FOR_YOU', 'NTQUICK')),
  content_id TEXT NOT NULL,
  feedback TEXT NOT NULL CHECK (feedback IN ('NOT_INTERESTED')),
  created_at_ms INTEGER NOT NULL,
  PRIMARY KEY (user_id, surface, content_id)
) WITHOUT ROWID;

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_interests_user_surface
  ON nt_recommendation_interests(user_id, surface, score DESC);

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_events_pending
  ON nt_recommendation_events(user_id, surface, applied, created_at_ms);

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_events_expiry
  ON nt_recommendation_events(created_at_ms);

CREATE INDEX IF NOT EXISTS idx_nt_recommendation_feedback_user_surface
  ON nt_recommendation_feedback(user_id, surface, feedback);
