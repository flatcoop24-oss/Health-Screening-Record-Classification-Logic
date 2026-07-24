# Health Screening Record Classification Logic

국가건강검진 Labs 15개 항목의 Item Master, PostgreSQL 규칙 DB, 사용자 검진 기록
판정 로직을 독립적으로 검토하고 실행하기 위한 저장소입니다.

이 로직은 검증된 건강검진 기록을 `NORMAL_A`, `NORMAL_B`,
`DISEASE_SUSPECTED`, `SOURCE_REPORTED`, `UNCLASSIFIED`로 분류합니다.
질병 진단이나 처방을 수행하지 않습니다.

## 포함 범위

- LABS Item Master 15종
- 보건복지부고시 제2026-6호 기반 판정 규칙
- PostgreSQL 스키마, Seed, 읽기 전용 판정 View
- JSONL 기반 Python 참조 구현
- 단위·성별·검증 상태·OCR 신뢰도 안전장치
- 합성 입력 예제와 자동 테스트

RAG 청크, embedding, VDB, API 서버와 실제 사용자 개인정보는 포함하지 않습니다.

## 구조

```text
database/
  migrations/   PostgreSQL 스키마와 판정 함수
  seeds/        공식 검진 항목·규칙·Item Master
docs/           데이터 모델과 판정 정책
examples/       합성 JSONL 입력
knowledge/
  schemas/      판정 결과 JSON Schema
scripts/        Python 판정기
storage/        정규화된 공식 규칙 데이터
tests/          Python·PostgreSQL 검증
```

## Python으로 바로 실행

Python 3.10 이상이면 별도 패키지 설치 없이 실행할 수 있습니다.

```bash
python3 scripts/classify_user_screening.py \
  --input examples/user-screening-records-v1.jsonl \
  --output output/user-screening-classification-v1.jsonl

jq . output/user-screening-classification-v1.jsonl
```

15개 항목 전체 합성 입력:

```bash
python3 scripts/classify_user_screening.py \
  --input examples/user-screening-records-all-15-v1.jsonl \
  --output output/user-screening-all-15-v1.jsonl
```

## Python 테스트

```bash
python3 -m unittest tests.test_user_screening_classification -v
```

## PostgreSQL로 실행

PostgreSQL 14 이상을 권장합니다. pgvector는 필요하지 않습니다.

```bash
createdb health_screening_logic

for file in database/migrations/*.sql; do
  psql -d health_screening_logic -v ON_ERROR_STOP=1 -f "$file"
done

for file in database/seeds/*.sql; do
  psql -d health_screening_logic -v ON_ERROR_STOP=1 -f "$file"
done

psql -d health_screening_logic \
  -v ON_ERROR_STOP=1 \
  -f tests/sql/user_screening_classification_integration.sql
```

통합 테스트는 트랜잭션 마지막에 `ROLLBACK`하므로 합성 사용자 기록을 남기지
않습니다.

## 안전 경계

- 검증 전 결과와 OCR 신뢰도 0.95 미만 자동추출 결과는 확정하지 않습니다.
- 혈색소·감마지티피처럼 성별 의존 규칙은 `sex_for_clinical_use`가 필요합니다.
- 단위가 다르면 환산을 추측하지 않고 `UNIT_MISMATCH`로 반환합니다.
- 공식 표에 없는 범위는 `OUTSIDE_DEFINED_OFFICIAL_RANGE`로 반환합니다.
- B형간염 항원·항체는 개별 값을 정상으로 환산하지 않고 결과지 복합판정을 보존합니다.
- 결과지 판정과 계산 판정이 다르면 검수 대상으로 보냅니다.

자세한 내용은 [정상판정 로직](docs/user-screening-normal-classification.md)과
[Labs Item Master](docs/labs-item-master.md)를 참고합니다.

