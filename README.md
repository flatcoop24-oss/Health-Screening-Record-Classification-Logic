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

## 구조와 책임

```text
app/
  domain/health_screening/  FastAPI·RAG와 무관한 순수 판정 엔진과 공식 규칙
  schemas/                  Pydantic 요청·응답 계약과 JSON Schema
  services/                 입력 검증과 판정 엔진 호출
  routers/                  메인 앱에서 선택적으로 포함할 FastAPI Router
  main.py                   독립 실행·통합 테스트용 최소 FastAPI 앱
database/
  migrations/   PostgreSQL 스키마와 판정 함수
  seeds/        공식 검진 항목·규칙·Item Master
docs/           데이터 모델과 판정 정책
examples/       합성 JSONL 입력
scripts/        기존 JSONL 실행 방식을 보존한 CLI 어댑터
tests/          Domain·Service·API·PostgreSQL 검증
```

의존 방향은 다음과 같이 한쪽으로만 흐릅니다.

```text
FastAPI Router → Service → Domain Classifier → Official Rule Dataset
```

`app/domain/health_screening`은 FastAPI, RAG, embedding, vector DB에 의존하지
않습니다. 따라서 메인 앱, 배치 처리, 테스트에서 동일한 판정 엔진을 사용합니다.

## 설치

Python 3.10 이상을 사용합니다.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements-dev.txt
```

## JSONL로 바로 실행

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

## FastAPI로 실행

이 저장소의 `app/main.py`는 독립 배포용 서비스라기보다 API 계약과 통합을
검증하는 최소 실행 환경입니다.

```bash
uvicorn app.main:app --reload
```

요청 예시:

```bash
curl -X POST http://127.0.0.1:8000/v1/health-screening/classifications \
  -H 'Content-Type: application/json' \
  -d '{
    "record_id": "EXAMPLE_GLUCOSE",
    "item_code": "FASTING_GLUCOSE",
    "screened_on": "2026-07-24",
    "sex_for_clinical_use": "MALE",
    "report_verification_status": "USER_CONFIRMED",
    "observation_verification_status": "USER_CONFIRMED",
    "value_numeric": 90,
    "unit": "mg/dL"
  }'
```

## 메인 서비스에 통합

메인 FastAPI 저장소에는 다음 디렉터리를 동일 경로로 가져오는 것을
권장합니다.

```text
app/domain/health_screening/
app/schemas/health_screening.py
app/services/health_screening_service.py
app/routers/health_screening.py
```

메인 앱의 `app/main.py`에는 Router만 포함합니다.

```python
from app.routers.health_screening import router as health_screening_router

app.include_router(health_screening_router)
```

메인 앱이 HTTP Router를 사용하지 않는 경우 Service를 직접 호출할 수 있습니다.

```python
from app.services.health_screening_service import get_health_screening_service

result = get_health_screening_service().classify(record)
```

판정 코드를 `rag.py`나 `vector_search.py`로 옮기지 않습니다. RAG는 확정된
판정 결과의 설명 자료를 검색하는 후속 단계에서만 사용합니다.

## Python 테스트

```bash
python3 -m unittest discover -s tests -v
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
