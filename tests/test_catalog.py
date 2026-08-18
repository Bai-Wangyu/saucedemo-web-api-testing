from pathlib import Path
import unittest

from scripts.models import CaseKind
from scripts.validate_project_data import validate_file


DATA_FILE = Path(__file__).parents[1] / "data" / "project_data.json"


class TestCatalogTests(unittest.TestCase):
    def setUp(self):
        self.data = validate_file(DATA_FILE)

    def test_catalog_contains_25_web_and_12_api_cases(self):
        web_count = sum(
            case.kind == CaseKind.WEB for case in self.data.test_cases
        )
        api_count = sum(
            case.kind == CaseKind.API for case in self.data.test_cases
        )
        self.assertEqual(web_count, 25)
        self.assertEqual(api_count, 12)

    def test_case_ids_are_unique_and_prefixed(self):
        ids = [case.id for case in self.data.test_cases]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(
            all(case_id.startswith(("WEB-", "API-")) for case_id in ids)
        )

    def test_web_scope_contains_required_modules(self):
        modules = {
            case.module
            for case in self.data.test_cases
            if case.kind == CaseKind.WEB
        }
        self.assertTrue(
            {"登录", "商品", "购物车", "结算", "故障场景"}.issubset(modules)
        )

    def test_api_scope_contains_crud_auth_and_negative_cases(self):
        api_cases = [
            case for case in self.data.test_cases if case.kind == CaseKind.API
        ]
        methods = {case.api_request.method for case in api_cases}
        titles = " ".join(case.title for case in api_cases)
        self.assertTrue({"GET", "POST", "PUT", "PATCH", "DELETE"}.issubset(methods))
        self.assertIn("鉴权", titles)
        self.assertIn("不存在", titles)
        self.assertIn("缺失", titles)

    def test_catalog_starts_without_execution_or_defects(self):
        self.assertEqual(self.data.executions, [])
        self.assertEqual(self.data.defects, [])
        self.assertEqual(
            self.data.summary(),
            {
                "total": 37,
                "passed": 0,
                "failed": 0,
                "blocked": 0,
                "not_run": 37,
                "defects": 0,
            },
        )


if __name__ == "__main__":
    unittest.main()
