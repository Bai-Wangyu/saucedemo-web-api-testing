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

    def test_readme_labels_learning_reproduction_and_personal_limits(self):
        readme = (self.output_root / "README.md").read_text(encoding="utf-8")
        plan = (self.output_root / "docs" / "test-plan.md").read_text(
            encoding="utf-8"
        )
        summary = (self.output_root / "docs" / "test-summary.md").read_text(
            encoding="utf-8"
        )
        defect_report = (
            self.output_root / "docs" / "defect-report.md"
        ).read_text(encoding="utf-8")

        self.assertIn("学习复现项目", readme)
        self.assertIn("Web 用例尚未亲自执行", readme)
        self.assertIn("仓库已有的历史记录", readme)
        self.assertIn("不能作为个人实测成果", readme)
        self.assertIn("可复现异常记录", readme)
        self.assertNotIn("自动化回归", readme)
        self.assertNotIn("已确认 1 条", readme)
        self.assertNotIn("浏览器控制插件", readme)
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

        self.assertIn("等价类、场景法和错误推测法", plan)
        self.assertIn("Web 用例尚未亲自执行", plan)
        self.assertNotIn("边界值", plan)
        self.assertNotIn("浏览器控制插件", plan)
        self.assertIn("待确认异常：1", summary)
        self.assertIn("仓库已有两轮执行记录", summary)
        self.assertIn("不能作为个人实测成果", summary)
        self.assertNotIn("已确认缺陷", summary)
        self.assertNotIn("浏览器插件启动错误", summary)

        self.assertIn("优先级：P2", defect_report)
        self.assertIn("状态：open", defect_report)
        self.assertIn("待本人复现和产品确认", defect_report)
        self.assertNotIn("状态：confirmed", defect_report)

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
