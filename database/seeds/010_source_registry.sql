BEGIN;

INSERT INTO source_registry (
    source_code,
    source_name,
    provider_name,
    source_kind,
    base_url,
    ingestion_target,
    license_status,
    is_active,
    notes
) VALUES (
    'MOHW_SCREENING_RULE',
    '건강검진 실시기준',
    '보건복지부',
    'PDF',
    'https://www.law.go.kr',
    'RELATIONAL',
    'APPROVED',
    TRUE,
    '보건복지부고시 제2026-6호 국가건강검진 판정 규칙'
)
ON CONFLICT (source_code) DO UPDATE SET
    source_name = EXCLUDED.source_name,
    provider_name = EXCLUDED.provider_name,
    base_url = EXCLUDED.base_url,
    license_status = EXCLUDED.license_status,
    is_active = EXCLUDED.is_active,
    notes = EXCLUDED.notes,
    updated_at = NOW();

COMMIT;
