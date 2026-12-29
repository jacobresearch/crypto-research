CREATE SCHEMA IF NOT EXISTS intelligence;
SET LOCAL search_path = intelligence, pg_catalog;

CREATE TABLE IF NOT EXISTS companies (
  id text PRIMARY KEY,
  display_name text NOT NULL,
  entity_type text CHECK (entity_type IN ('company','subsidiary','protocol','network','brand')),
  infrastructure_provider boolean,
  listing text CHECK (listing IN ('public','private','delisted','not_applicable')),
  ticker text, exchange text, legal_identity text, ownership text,
  reporting_calendar text, availability text, verification_url text,
  verified_at timestamptz,
  ingestion_enabled boolean NOT NULL DEFAULT false,
  CHECK (NOT ingestion_enabled OR (
    num_nonnulls(entity_type,listing,legal_identity,ownership,reporting_calendar,
                 availability,verification_url,verified_at) = 8 AND
    (listing <> 'public' OR (ticker IS NOT NULL AND exchange IS NOT NULL))))
);

CREATE TABLE IF NOT EXISTS company_aliases (
  alias text PRIMARY KEY, company_id text NOT NULL REFERENCES companies
);
CREATE TABLE IF NOT EXISTS company_categories (
  company_id text REFERENCES companies, sector text, category text,
  launch boolean NOT NULL DEFAULT false,
  PRIMARY KEY(company_id,sector,category)
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  adapter text NOT NULL, version text NOT NULL,
  started_at timestamptz NOT NULL DEFAULT now(), finished_at timestamptz,
  status text NOT NULL DEFAULT 'running' CHECK(status IN ('running','failed','complete'))
);
CREATE TABLE IF NOT EXISTS source_documents (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  company_id text NOT NULL REFERENCES companies,
  run_id bigint NOT NULL REFERENCES ingestion_runs,
  source_url text NOT NULL CHECK (source_url LIKE 'https://%'),
  sha256 text NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
  published date NOT NULL, document_type text NOT NULL,
  publication_cleared boolean NOT NULL DEFAULT false,
  UNIQUE(company_id,sha256), UNIQUE(company_id,id)
);
CREATE TABLE IF NOT EXISTS metric_definitions (
  id text PRIMARY KEY, unit text NOT NULL, kind text NOT NULL
    CHECK (kind IN ('flow','stock','ratio'))
);
CREATE TABLE IF NOT EXISTS company_metrics (
  company_id text REFERENCES companies, metric_id text REFERENCES metric_definitions,
  scope text, definition_version integer CHECK(definition_version > 0),
  basis text CHECK(basis IN ('GAAP','IFRS','adjusted','operational','other')),
  definition text NOT NULL CHECK(length(trim(definition)) > 0),
  PRIMARY KEY(company_id,metric_id,scope,definition_version,basis)
);
CREATE TABLE IF NOT EXISTS financial_observations (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  company_id text NOT NULL, document_id bigint NOT NULL,
  run_id bigint NOT NULL REFERENCES ingestion_runs,
  metric_id text NOT NULL, scope text NOT NULL, definition_version integer NOT NULL,
  basis text NOT NULL,
  period_start date NOT NULL, period_end date NOT NULL CHECK(period_end >= period_start),
  frequency text NOT NULL CHECK(frequency IN ('quarter','half','annual','ytd','event','instant')),
  fiscal_year integer NOT NULL, fiscal_quarter smallint CHECK(fiscal_quarter BETWEEN 1 AND 4),
  CHECK (frequency <> 'quarter' OR fiscal_quarter IS NOT NULL),
  original_value text NOT NULL, original_unit text NOT NULL,
  currency text CHECK(currency ~ '^[A-Z]{3}$'),
  normalized_value numeric, normalization text,
  CHECK(normalized_value IS NULL OR normalization IS NOT NULL),
  locator text NOT NULL CHECK(length(trim(locator)) > 0),
  extraction_method text NOT NULL,
  revision integer NOT NULL DEFAULT 1 CHECK(revision > 0),
  validation_status text NOT NULL DEFAULT 'pending'
    CHECK(validation_status IN ('pending','flagged','approved','rejected','superseded')),
  review_notes text, reviewer text, reviewed_at timestamptz,
  CHECK(validation_status <> 'approved' OR
        num_nonnulls(reviewer,reviewed_at,normalized_value) = 3),
  FOREIGN KEY(company_id,document_id) REFERENCES source_documents(company_id,id),
  FOREIGN KEY(company_id,metric_id,scope,definition_version,basis)
    REFERENCES company_metrics,
  UNIQUE(document_id,metric_id,scope,definition_version,basis,period_start,period_end,frequency,revision)
);
CREATE UNIQUE INDEX IF NOT EXISTS one_approved_fact ON financial_observations
  (company_id,metric_id,scope,basis,period_start,period_end,frequency)
  WHERE validation_status='approved';

CREATE TABLE IF NOT EXISTS derived_metrics (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  company_id text REFERENCES companies, metric_id text NOT NULL REFERENCES metric_definitions,
  period_start date NOT NULL, period_end date NOT NULL CHECK(period_end >= period_start),
  formula text NOT NULL, formula_version text NOT NULL, parameters jsonb NOT NULL,
  value numeric NOT NULL, currency text,
  fingerprint text NOT NULL UNIQUE, run_id bigint NOT NULL REFERENCES ingestion_runs
);
CREATE TABLE IF NOT EXISTS derived_inputs (
  derived_id bigint REFERENCES derived_metrics, role text,
  observation_id bigint NOT NULL REFERENCES financial_observations,
  PRIMARY KEY(derived_id,role)
);

CREATE OR REPLACE VIEW publishable_observations AS
SELECT o.id,o.company_id,o.metric_id,o.scope,o.basis,o.definition_version,m.definition,
       o.period_start,o.period_end,o.frequency,o.fiscal_year,o.fiscal_quarter,
       o.normalized_value,u.unit,o.currency,o.locator,o.revision,d.source_url,d.published
FROM financial_observations o
JOIN companies c ON c.id=o.company_id
JOIN company_metrics m USING (company_id,metric_id,scope,basis,definition_version)
JOIN metric_definitions u ON u.id=o.metric_id
JOIN source_documents d ON d.id=o.document_id
WHERE c.ingestion_enabled AND d.publication_cleared AND o.validation_status='approved'
  AND (u.unit NOT LIKE 'money%' OR o.currency IS NOT NULL);
