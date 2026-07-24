import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class RepositoryScopeTest(unittest.TestCase):
    def test_required_standalone_files_exist(self):
        required = (
            "database/migrations/000_extensions.sql",
            "database/migrations/010_source_provenance.sql",
            "database/migrations/050_screening_dictionary.sql",
            "database/migrations/055_labs_item_master.sql",
            "database/migrations/070_screening_records.sql",
            "database/migrations/075_user_screening_classification.sql",
            "database/migrations/076_normalize_urine_protein_rules.sql",
            "database/seeds/010_source_registry.sql",
            "database/seeds/020_screening_dictionary.sql",
            "database/seeds/025_labs_item_master.sql",
            "scripts/classify_user_screening.py",
            "knowledge/schemas/user-screening-classification.schema.json",
        )
        for relative_path in required:
            with self.subTest(path=relative_path):
                self.assertTrue((ROOT / relative_path).is_file())

    def test_database_has_no_rag_or_vector_dependency(self):
        sql = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted((ROOT / "database").rglob("*.sql"))
        ).lower()
        for forbidden in (
            "knowledge_chunk",
            "embedding",
            "create extension if not exists vector",
            "vector(",
        ):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, sql)

    def test_unrelated_product_directories_are_absent(self):
        for directory in (
            "guidance_api",
            "health_api",
            "ocr_api",
            "vdb",
            "knowledge/chunks",
            "knowledge/provenance",
        ):
            with self.subTest(directory=directory):
                self.assertFalse((ROOT / directory).exists())


if __name__ == "__main__":
    unittest.main()

