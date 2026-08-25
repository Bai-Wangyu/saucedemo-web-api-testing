import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts.models import ExecutionStatus
from scripts.render_reports import render_all
from scripts.validate_project_data import validate_file


ROOT = Path(__file__).parents[1]


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.data = validate_file(ROOT / "data" / "project_data.json")
        self.temp_dir = TemporaryDirectory()
        self.output_root = Path(self.temp_dir.name)
        render_all(self.data, self.output_root)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_case_csv_counts_match_project_catalog(self):
        rows = []
        for name in ("web-test-cases.csv", "api-test-cases.csv"):
            csv_path = self.output_root / "docs" / name
            self.assertNotIn(b"\r\n", csv_path.read_bytes())
            with csv_path.open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                rows.extend(csv.DictReader(handle))

        self.assertEqual(len(rows), self.data.summary()["total"])
        self.assertEqual(
            sum(row["执行状态"] == "passed" for row in rows),
            self.data.summary()["passed"],
        )

    def test_every_latest_failed_case_links_to_a_defect(self):
        failed = [
            item
            for item in self.data.latest_executions().values()
            if item.status == ExecutionStatus.FAILED
        ]

        self.assertTrue(failed)
        self.assertTrue(all(item.related_defect_ids for item in failed))

    def test_summary_and_defect_report_use_validated_counts(self):
        summary = (self.output_root / "docs" / "test-summary.md").read_text(
            encoding="utf-8"
        )
        defect_report = (
            self.output_root / "docs" / "defect-report.md"
        ).read_text(encoding="utf-8")

        self.assertIn("总用例：37", summary)
        self.assertIn("通过：11", summary)
        self.assertIn("失败：1", summary)
        self.assertIn("未执行：25", summary)
        self.assertIn("BUG-API-001", defect_report)

    def test_readme_labels_personal_project_and_web_execution_limit(self):
        readme = (self.output_root / "README.md").read_text(encoding="utf-8")

        self.assertIn("个人项目", readme)
        self.assertIn("Web 用例尚未执行", readme)
        self.assertIn("接口测试已实际执行", readme)
        self.assertIn(
            "https://github.com/Bai-Wangyu/saucedemo-web-api-testing/"
            "actions/workflows/unit-tests.yml",
            readme,
        )
        for expected in (
            "23 Unit Tests",
            "Python 3.12",
            "python -m pip install -r requirements.txt",
            "公开练习系统提供的测试数据",
            "secret-token",
            "<redacted>",
        ):
            self.assertIn(expected, readme)

    def test_public_reports_do_not_claim_employment_or_core_ownership(self):
        public_text = "\n".join(
            path.read_text(encoding="utf-8-sig")
            for path in [
                self.output_root / "README.md",
                *(self.output_root / "docs").glob("*")
            ]
        )
        for forbidden in (
            "实习经历",
            "核心业务",
            "生产环境",
            "主导测试",
            "公司项目",
        ):
            self.assertNotIn(forbidden, public_text)


if __name__ == "__main__":
    unittest.main()
