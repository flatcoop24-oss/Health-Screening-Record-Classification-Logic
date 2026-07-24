import unittest

from fastapi.testclient import TestClient

from app.main import app
from app.schemas.health_screening import HealthScreeningRecordRequest
from app.services.health_screening_service import HealthScreeningService


class HealthScreeningServiceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = HealthScreeningService.from_dataset()

    def test_service_returns_typed_classification_contract(self):
        request = HealthScreeningRecordRequest(
            record_id="SERVICE_GLUCOSE_NORMAL",
            item_code="fasting_glucose",
            screened_on="2026-07-24",
            sex_for_clinical_use="MALE",
            report_verification_status="USER_CONFIRMED",
            observation_verification_status="USER_CONFIRMED",
            value_numeric=90,
            unit="mg/dL",
        )

        result = self.service.classify(request)

        self.assertEqual("FASTING_GLUCOSE", result.item_code)
        self.assertEqual("NORMAL_A", result.classification_status)
        self.assertFalse(result.requires_review)

    def test_service_classifies_multiple_records(self):
        records = [
            {
                "record_id": "BATCH_NORMAL",
                "item_code": "FASTING_GLUCOSE",
                "screened_on": "2026-07-24",
                "sex_for_clinical_use": "MALE",
                "report_verification_status": "USER_CONFIRMED",
                "observation_verification_status": "USER_CONFIRMED",
                "value_numeric": 99,
                "unit": "mg/dL",
            },
            {
                "record_id": "BATCH_BORDERLINE",
                "item_code": "FASTING_GLUCOSE",
                "screened_on": "2026-07-24",
                "sex_for_clinical_use": "MALE",
                "report_verification_status": "USER_CONFIRMED",
                "observation_verification_status": "USER_CONFIRMED",
                "value_numeric": 100,
                "unit": "mg/dL",
            },
        ]

        results = self.service.classify_many(records)

        self.assertEqual(
            ["NORMAL_A", "NORMAL_B"],
            [result.classification_status for result in results],
        )


class HealthScreeningApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_endpoint(self):
        response = self.client.get("/health")

        self.assertEqual(200, response.status_code)
        self.assertEqual({"status": "ok"}, response.json())

    def test_classification_endpoint(self):
        response = self.client.post(
            "/v1/health-screening/classifications",
            json={
                "record_id": "API_GLUCOSE_NORMAL",
                "item_code": "FASTING_GLUCOSE",
                "screened_on": "2026-07-24",
                "sex_for_clinical_use": "MALE",
                "report_verification_status": "USER_CONFIRMED",
                "observation_verification_status": "USER_CONFIRMED",
                "value_numeric": 90,
                "unit": "mg/dL",
            },
        )

        self.assertEqual(200, response.status_code)
        payload = response.json()
        self.assertEqual("NORMAL_A", payload["classification_status"])
        self.assertEqual("OFFICIAL_RULE_MATCH", payload["reason_code"])

    def test_api_rejects_unknown_input_fields(self):
        response = self.client.post(
            "/v1/health-screening/classifications",
            json={
                "record_id": "API_UNKNOWN_FIELD",
                "item_code": "FASTING_GLUCOSE",
                "screened_on": "2026-07-24",
                "unknown_field": "must not pass",
            },
        )

        self.assertEqual(422, response.status_code)


if __name__ == "__main__":
    unittest.main()
