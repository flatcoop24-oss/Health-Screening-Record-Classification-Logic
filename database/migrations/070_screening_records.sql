-- 사용자 검진 원자료는 판정 규칙과 분리해 저장합니다.
-- 이 저장소는 개인 데이터를 임베딩하거나 외부로 전송하지 않습니다.

CREATE TABLE IF NOT EXISTS screening_report (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id                   UUID NOT NULL,
    screened_on               DATE NOT NULL,
    provider_name             VARCHAR(200),
    source_method             VARCHAR(30) NOT NULL
                                  CHECK (source_method IN (
                                      'FHIR_API', 'PROVIDER_API',
                                      'STRUCTURED_FILE', 'PDF_TEXT',
                                      'OCR', 'MANUAL'
                                  )),
    source_checksum_sha256    CHAR(64),
    parser_version            VARCHAR(100),
    sex_for_clinical_use      VARCHAR(10) NOT NULL DEFAULT 'UNKNOWN'
                                  CHECK (
                                      sex_for_clinical_use IN (
                                          'MALE', 'FEMALE', 'UNKNOWN'
                                      )
                                  ),
    verification_status       VARCHAR(30) NOT NULL DEFAULT 'UNVERIFIED'
                                  CHECK (verification_status IN (
                                      'UNVERIFIED', 'AUTO_VALIDATED',
                                      'USER_CONFIRMED', 'REVIEW_REQUIRED'
                                  )),
    verified_by_user_at       TIMESTAMPTZ,
    metadata                  JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_screening_report_user_date
    ON screening_report (user_id, screened_on DESC);

CREATE TABLE IF NOT EXISTS screening_observation (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id                 UUID NOT NULL
                                  REFERENCES screening_report(id)
                                  ON DELETE CASCADE,
    item_code                 VARCHAR(80)
                                  REFERENCES screening_item(item_code)
                                  ON DELETE RESTRICT,
    raw_item_name             VARCHAR(300) NOT NULL,
    value_numeric             NUMERIC,
    value_text                TEXT,
    raw_unit                  VARCHAR(80),
    normalized_unit           VARCHAR(40),
    reference_low             NUMERIC,
    reference_high            NUMERIC,
    reference_text            TEXT,
    extraction_confidence     NUMERIC(5,4)
                                  CHECK (
                                      extraction_confidence IS NULL
                                      OR extraction_confidence BETWEEN 0 AND 1
                                  ),
    verification_status       VARCHAR(30) NOT NULL DEFAULT 'UNVERIFIED'
                                  CHECK (verification_status IN (
                                      'UNVERIFIED', 'AUTO_VALIDATED',
                                      'USER_CONFIRMED', 'REVIEW_REQUIRED'
                                  )),
    observed_at               TIMESTAMPTZ,
    raw_payload               JSONB NOT NULL DEFAULT '{}'::JSONB,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT screening_observation_value_present_check
        CHECK (value_numeric IS NOT NULL OR value_text IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_screening_observation_report
    ON screening_observation (report_id, item_code);

CREATE INDEX IF NOT EXISTS idx_screening_observation_item
    ON screening_observation (item_code, observed_at DESC);

COMMENT ON COLUMN screening_report.sex_for_clinical_use IS
    '해당 검진의 판정·계산에 사용할 임상 성별. 성정체성이나 행정상 gender를 추정해 대입하지 않음';

