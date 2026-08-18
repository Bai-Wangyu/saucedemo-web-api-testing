from copy import deepcopy
from datetime import datetime, timezone
import unittest

from pydantic import ValidationError

from scripts.models import ProjectData


def valid_payload() -> dict:
    return {
        "schema_version": "1.0",
        "project": {
            "name": "公开系统测试实践",
            "project_type": "个人项目",
            "web_target": "https://www.saucedemo.com/",
            "api_target": "https://restful-booker.herokuapp.com/",
            "executed_on": "2026-08-18",
        },
        "test_cases": [
            {
                "id": "WEB-LGN-001",
                "kind": "web",
                "module": "登录",
                "title": "正确登录",
                "priority": "P0",
                "preconditions": [],
                "steps": [
                    {"index": 1, "action": "登录", "expected": "进入商品页"}
                ],
                "expected_result": "进入商品页",
            },
            {
                "id": "API-BOOK-001",
                "kind": "api",
                "module": "预订",
                "title": "查询列表",
                "priority": "P1",
                "preconditions": [],
                "steps": [
                    {"index": 1, "action": "发送 GET", "expected": "返回 200"}
                ],
                "expected_result": "返回 200",
                "api_request": {
                    "method": "GET",
                    "path": "/booking",
                    "expected_status": [200],
                },
            },
        ],
        "executions": [
            {
                "case_id": "WEB-LGN-001",
                "executed_at": datetime(
                    2026, 8, 18, tzinfo=timezone.utc
                ).isoformat(),
                "status": "passed",
                "actual_result": "进入商品页",
                "evidence": [],
            }
        ],
        "defects": [],
    }


class ProjectDataContractTests(unittest.TestCase):
    def test_duplicate_case_ids_are_rejected(self):
        payload = valid_payload()
        payload["test_cases"].append(deepcopy(payload["test_cases"][0]))

        with self.assertRaisesRegex(ValidationError, "用例编号重复"):
            ProjectData.model_validate(payload)

    def test_failed_execution_requires_actual_result(self):
        payload = valid_payload()
        payload["executions"][0].update(status="failed", actual_result="")

        with self.assertRaisesRegex(ValidationError, "失败执行必须填写实际结果"):
            ProjectData.model_validate(payload)

    def test_related_defect_id_must_exist(self):
        payload = valid_payload()
        payload["executions"][0]["related_defect_ids"] = ["BUG-404"]

        with self.assertRaisesRegex(ValidationError, "引用了不存在的缺陷"):
            ProjectData.model_validate(payload)

    def test_api_case_requires_api_request(self):
        payload = valid_payload()
        payload["test_cases"][1].pop("api_request")

        with self.assertRaisesRegex(ValidationError, "API 用例必须包含 api_request"):
            ProjectData.model_validate(payload)

    def test_summary_uses_latest_execution_per_case(self):
        payload = valid_payload()
        payload["executions"].append(
            {
                "case_id": "WEB-LGN-001",
                "executed_at": "2026-08-18T01:00:00+00:00",
                "status": "failed",
                "actual_result": "复测仍停留在登录页",
                "evidence": [],
            }
        )

        data = ProjectData.model_validate(payload)

        self.assertEqual(
            data.summary(),
            {
                "total": 2,
                "passed": 0,
                "failed": 1,
                "blocked": 0,
                "not_run": 1,
                "defects": 0,
            },
        )


if __name__ == "__main__":
    unittest.main()
