-- 판정 규칙의 공식 출처와 버전을 추적하기 위한 최소 provenance 스키마입니다.
-- 공유용 Item Master에는 위치 문자열을 노출하지 않지만 DB 판정 근거에는 보존합니다.

CREATE TABLE IF NOT EXISTS source_registry (
    id                      BIGSERIAL PRIMARY KEY,
    source_code             VARCHAR(60) NOT NULL UNIQUE,
    source_name             VARCHAR(200) NOT NULL,
    provider_name           VARCHAR(200) NOT NULL,
    source_kind             VARCHAR(30) NOT NULL,
    base_url                TEXT,
    ingestion_target        VARCHAR(30) NOT NULL DEFAULT 'RELATIONAL',
    license_status          VARCHAR(30) NOT NULL DEFAULT 'PENDING',
    is_active               BOOLEAN NOT NULL DEFAULT FALSE,
    notes                   TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS source_document (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id               BIGINT NOT NULL
                                REFERENCES source_registry(id)
                                ON DELETE RESTRICT,
    external_document_id    VARCHAR(300),
    title                   TEXT NOT NULL,
    document_type           VARCHAR(60) NOT NULL,
    source_url              TEXT,
    storage_path            TEXT,
    content_format          VARCHAR(30) NOT NULL,
    language_code           VARCHAR(10) NOT NULL DEFAULT 'ko',
    version_label           VARCHAR(100) NOT NULL DEFAULT '1',
    checksum_sha256         CHAR(64),
    ingestion_target        VARCHAR(30) NOT NULL DEFAULT 'RELATIONAL',
    processing_status       VARCHAR(30) NOT NULL DEFAULT 'COLLECTED',
    published_at            TIMESTAMPTZ,
    effective_from          DATE,
    effective_to            DATE,
    review_status           VARCHAR(30) NOT NULL DEFAULT 'DRAFT',
    clinical_review_status  VARCHAR(30) NOT NULL DEFAULT 'NOT_REQUIRED',
    citation_label          TEXT,
    is_retrievable          BOOLEAN NOT NULL DEFAULT FALSE,
    metadata                JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (
        effective_to IS NULL
        OR effective_from IS NULL
        OR effective_to >= effective_from
    )
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_source_document_version
    ON source_document (
        source_id,
        COALESCE(external_document_id, ''),
        version_label
    );

COMMENT ON TABLE source_registry IS
    '건강검진 판정 규칙의 공식 출처 기관';
COMMENT ON TABLE source_document IS
    '판정 규칙의 문서 버전·시행일·원문 위치를 추적하는 내부 provenance';

