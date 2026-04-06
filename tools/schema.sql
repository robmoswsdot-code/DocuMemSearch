-- schema.sql
-- Canonical DDL for archive_inventory.db
-- Conforms to: .github/Indexing_Schema.md
-- Schema version: 1
--
-- Design rules:
--   Foreign keys enforced via reference tables
--   Timestamps in ISO-8601 text (YYYY-MM-DD)
--   Booleans stored as INTEGER (0 = false, 1 = true)
--   One authoritative record per indexed file
--   Stable unique ID per document (INTEGER PRIMARY KEY)
--   source_location + file_hash for integrity
--   lifecycle_state constrained by reference table
--   relationship_type constrained by reference table
--   document_type constrained by reference table
--   route_id constrained by reference table

-- ============================================================
-- Schema version tracking
-- ============================================================

CREATE TABLE IF NOT EXISTS schema_version (
    version     INTEGER NOT NULL,
    applied_at  TEXT    NOT NULL,  -- ISO-8601
    description TEXT    NOT NULL
);

-- ============================================================
-- Controlled vocabulary: lifecycle states
-- Values from Indexing_Schema.md "Lifecycle States"
-- ============================================================

CREATE TABLE IF NOT EXISTS lifecycle_states (
    state       TEXT PRIMARY KEY NOT NULL
);

INSERT OR IGNORE INTO lifecycle_states (state) VALUES ('active');
INSERT OR IGNORE INTO lifecycle_states (state) VALUES ('shelved');
INSERT OR IGNORE INTO lifecycle_states (state) VALUES ('archived');
INSERT OR IGNORE INTO lifecycle_states (state) VALUES ('superseded');

-- ============================================================
-- Controlled vocabulary: document types
-- Values from Indexing_Schema.md "Required Fields per Record"
-- ============================================================

CREATE TABLE IF NOT EXISTS document_types (
    doc_type    TEXT PRIMARY KEY NOT NULL
);

INSERT OR IGNORE INTO document_types (doc_type) VALUES ('report');
INSERT OR IGNORE INTO document_types (doc_type) VALUES ('plan');
INSERT OR IGNORE INTO document_types (doc_type) VALUES ('easement');
INSERT OR IGNORE INTO document_types (doc_type) VALUES ('schedule');
INSERT OR IGNORE INTO document_types (doc_type) VALUES ('tracker');
INSERT OR IGNORE INTO document_types (doc_type) VALUES ('log');

-- ============================================================
-- Controlled vocabulary: relationship types
-- Values from Indexing_Schema.md "Relationship Types"
-- ============================================================

CREATE TABLE IF NOT EXISTS relationship_types (
    rel_type    TEXT PRIMARY KEY NOT NULL
);

INSERT OR IGNORE INTO relationship_types (rel_type) VALUES ('parent-child');
INSERT OR IGNORE INTO relationship_types (rel_type) VALUES ('supersedes');
INSERT OR IGNORE INTO relationship_types (rel_type) VALUES ('references');

-- ============================================================
-- Controlled vocabulary: route identifiers
-- Values from Indexing_Schema.md "Record Identifiers"
-- ============================================================

CREATE TABLE IF NOT EXISTS route_ids (
    route_id    TEXT PRIMARY KEY NOT NULL
);

INSERT OR IGNORE INTO route_ids (route_id) VALUES ('SR 92');
INSERT OR IGNORE INTO route_ids (route_id) VALUES ('SR 164');
INSERT OR IGNORE INTO route_ids (route_id) VALUES ('SR 204');
INSERT OR IGNORE INTO route_ids (route_id) VALUES ('SR 410');
INSERT OR IGNORE INTO route_ids (route_id) VALUES ('SR 528');

-- ============================================================
-- Core table: documents
-- One authoritative record per indexed file.
-- All 8 required fields from Indexing_Schema.md present.
-- file_hash provides integrity verification.
-- ============================================================

CREATE TABLE IF NOT EXISTS documents (
    id              INTEGER PRIMARY KEY,
    route_id        TEXT    NOT NULL,
    site_name       TEXT    NOT NULL,
    wdfw_report_id  TEXT,               -- conditional: required when applicable
    document_type   TEXT    NOT NULL,
    lifecycle_state TEXT    NOT NULL,
    source_location TEXT    NOT NULL UNIQUE,
    file_hash       TEXT,               -- SHA-256 hex digest for integrity
    date_created    TEXT    NOT NULL,    -- ISO-8601 YYYY-MM-DD
    last_updated    TEXT    NOT NULL,    -- ISO-8601 YYYY-MM-DD

    FOREIGN KEY (route_id)        REFERENCES route_ids (route_id),
    FOREIGN KEY (document_type)   REFERENCES document_types (doc_type),
    FOREIGN KEY (lifecycle_state) REFERENCES lifecycle_states (state)
);

-- ============================================================
-- Junction table: document_relationships
-- Pointer rules: cross-references between documents.
-- relationship_type constrained by reference table.
-- ============================================================

CREATE TABLE IF NOT EXISTS document_relationships (
    id              INTEGER PRIMARY KEY,
    source_doc_id   INTEGER NOT NULL,
    target_doc_id   INTEGER NOT NULL,
    relationship_type TEXT  NOT NULL,

    FOREIGN KEY (source_doc_id)     REFERENCES documents (id),
    FOREIGN KEY (target_doc_id)     REFERENCES documents (id),
    FOREIGN KEY (relationship_type) REFERENCES relationship_types (rel_type)
);

-- ============================================================
-- Audit table: validation_results
-- Records each schema validation run.
-- ============================================================

CREATE TABLE IF NOT EXISTS validation_results (
    id          INTEGER PRIMARY KEY,
    run_at      TEXT    NOT NULL,    -- ISO-8601 timestamp
    passed      INTEGER NOT NULL,   -- 0 = fail, 1 = pass
    details     TEXT    NOT NULL     -- JSON or plain text summary
);

-- ============================================================
-- Indexes for lookup fields
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_documents_route_id        ON documents (route_id);
CREATE INDEX IF NOT EXISTS idx_documents_lifecycle_state  ON documents (lifecycle_state);
CREATE INDEX IF NOT EXISTS idx_documents_document_type    ON documents (document_type);
CREATE INDEX IF NOT EXISTS idx_documents_source_location  ON documents (source_location);
CREATE INDEX IF NOT EXISTS idx_documents_wdfw_report_id   ON documents (wdfw_report_id);
CREATE INDEX IF NOT EXISTS idx_relationships_source       ON document_relationships (source_doc_id);
CREATE INDEX IF NOT EXISTS idx_relationships_target       ON document_relationships (target_doc_id);
CREATE INDEX IF NOT EXISTS idx_relationships_type         ON document_relationships (relationship_type);
