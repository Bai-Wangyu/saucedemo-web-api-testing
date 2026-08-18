from types import SimpleNamespace
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from urllib.error import HTTPError

from scripts.models import ExecutionStatus, ProjectData, TestCase
from scripts.run_api_checks import (
    StdlibSession,
    execute_api_suite,
    execute_case,
    run_and_persist,
    substitute,
)


def api_case(expected_status: list[int]) -> TestCase:
    return TestCase.model_validate(
        {
            "id": "API-BOOK-001",
            "kind": "api",
            "module": "预订",
            "title": "查询预订",
            "priority": "P1",
            "preconditions": [],
            "steps": [
                {
                    "index": 1,
                    "action": "发送请求",
                    "expected": "返回预期状态码",
                }
            ],
            "expected_result": "返回预期状态码",
            "api_request": {
                "method": "GET",
                "path": "/booking/${booking_id}",
                "headers": {"Cookie": "token=${token}"},
                "expected_status": expected_status,
            },
        }
    )


class FakeResponse:
    def __init__(self, status_code: int, payload: dict):
        self.status_code = status_code
        self._payload = payload
        self.text = '{"bookingid": 321, "token": "secret-token"}'
        self.elapsed = SimpleNamespace(total_seconds=lambda: 0.012)

    def json(self) -> dict:
        return self._payload


class FakeSession:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.last_request = None

    def request(self, **kwargs):
        self.last_request = kwargs
        return self.response


class SequenceSession:
    def __init__(self, responses: list[FakeResponse]):
        self.responses = list(responses)

    def request(self, **kwargs):
        return self.responses.pop(0)


class FakeRawResponse:
    def __init__(self, status: int, body: bytes):
        self.status = status
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False


class FakeOpener:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.request_object = None
        self.timeout = None

    def open(self, request_object, timeout):
        self.request_object = request_object
        self.timeout = timeout
        if self.error is not None:
            raise self.error
        return self.response


class ApiRunnerTests(unittest.TestCase):
    def test_stdlib_session_serializes_json_request(self):
        opener = FakeOpener(FakeRawResponse(200, b'{"ok": true}'))
        session = StdlibSession(opener=opener)

        response = session.request(
            method="POST",
            url="https://example.test/booking",
            headers={"Content-Type": "application/json"},
            json={"firstname": "Jiaxin"},
            timeout=3,
        )

        self.assertEqual(opener.request_object.method, "POST")
        self.assertEqual(opener.request_object.data, b'{"firstname": "Jiaxin"}')
        self.assertEqual(opener.timeout, 3)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"ok": True})

    def test_stdlib_session_returns_http_error_as_response(self):
        error = HTTPError(
            "https://example.test/booking/404",
            404,
            "Not Found",
            {},
            BytesIO(b"Not Found"),
        )
        session = StdlibSession(opener=FakeOpener(error=error))

        response = session.request(
            method="GET",
            url="https://example.test/booking/404",
            headers={},
            json=None,
            timeout=3,
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.text, "Not Found")

    def test_substitute_replaces_nested_context_values(self):
        value = {
            "path": "/booking/${booking_id}",
            "headers": ["${token}"],
        }

        result = substitute(value, {"booking_id": "321", "token": "abc"})

        self.assertEqual(
            result,
            {"path": "/booking/321", "headers": ["abc"]},
        )

    def test_execute_case_marks_expected_status_passed(self):
        record, _ = execute_case(
            api_case([200]),
            FakeSession(FakeResponse(200, {})),
            "https://example.test",
            {"booking_id": "321", "token": "abc"},
        )

        self.assertEqual(record.status, ExecutionStatus.PASSED)

    def test_execute_case_marks_unexpected_status_failed(self):
        record, _ = execute_case(
            api_case([200]),
            FakeSession(FakeResponse(500, {})),
            "https://example.test",
            {"booking_id": "321", "token": "abc"},
        )

        self.assertEqual(record.status, ExecutionStatus.FAILED)
        self.assertIn("500", record.actual_result)

    def test_token_and_booking_id_are_captured_but_token_is_redacted(self):
        record, captured = execute_case(
            api_case([200]),
            FakeSession(
                FakeResponse(
                    200,
                    {"bookingid": 321, "token": "secret-token"},
                )
            ),
            "https://example.test",
            {"booking_id": "321", "token": "abc"},
        )

        self.assertEqual(
            captured,
            {"booking_id": "321", "token": "secret-token"},
        )
        self.assertNotIn("secret-token", record.response.body_excerpt)
        self.assertNotIn("abc", record.response.body_excerpt)

    def test_execute_api_suite_writes_redacted_evidence_and_records(self):
        token_case = api_case([200]).model_copy(
            update={
                "id": "API-AUTH-001",
                "api_request": api_case([200]).api_request.model_copy(
                    update={
                        "method": "POST",
                        "path": "/auth",
                        "headers": {"Content-Type": "application/json"},
                        "json_body": {
                            "username": "admin",
                            "password": "password123",
                        },
                    }
                ),
            }
        )
        data = ProjectData.model_validate(
            {
                "schema_version": "1.0",
                "project": {
                    "name": "公开系统测试实践",
                    "project_type": "个人项目",
                    "web_target": "https://www.saucedemo.com/",
                    "api_target": "https://example.test/",
                    "executed_on": "2026-08-18",
                },
                "test_cases": [token_case],
                "executions": [],
                "defects": [],
            }
        )
        session = SequenceSession(
            [FakeResponse(200, {"token": "secret-token"})]
        )

        with TemporaryDirectory() as temp_dir:
            result = execute_api_suite(data, session, Path(temp_dir))
            evidence_file = Path(temp_dir) / "API-AUTH-001.json"
            evidence_text = evidence_file.read_text(encoding="utf-8")

        self.assertEqual(len(result.executions), 1)
        self.assertEqual(result.executions[0].evidence, ["evidence/api/API-AUTH-001.json"])
        self.assertNotIn("secret-token", evidence_text)
        self.assertNotIn("password123", evidence_text)
        self.assertIn("<redacted>", evidence_text)

    def test_run_and_persist_updates_project_json(self):
        token_case = api_case([200]).model_copy(
            update={"id": "API-AUTH-001"}
        )
        data = ProjectData.model_validate(
            {
                "schema_version": "1.0",
                "project": {
                    "name": "公开系统测试实践",
                    "project_type": "个人项目",
                    "web_target": "https://www.saucedemo.com/",
                    "api_target": "https://example.test/",
                    "executed_on": "2026-08-18",
                },
                "test_cases": [token_case],
                "executions": [],
                "defects": [],
            }
        )

        with TemporaryDirectory() as temp_dir:
            data_path = Path(temp_dir) / "project_data.json"
            evidence_dir = Path(temp_dir) / "evidence"
            data_path.write_text(data.model_dump_json(indent=2), encoding="utf-8")
            result = run_and_persist(
                data_path,
                evidence_dir,
                SequenceSession([FakeResponse(200, {})]),
            )
            persisted = ProjectData.model_validate_json(
                data_path.read_text(encoding="utf-8")
            )

        self.assertEqual(len(result.executions), 1)
        self.assertEqual(len(persisted.executions), 1)


if __name__ == "__main__":
    unittest.main()
