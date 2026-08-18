from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json as json_module
from pathlib import Path
import re
from time import perf_counter
from typing import Any
from urllib.error import HTTPError
from urllib.request import Request, build_opener

from scripts.models import (
    CaseKind,
    ExecutionRecord,
    ExecutionStatus,
    ProjectData,
    ResponseSummary,
    TestCase,
)
from scripts.validate_project_data import validate_file


class StdlibResponse:
    def __init__(self, status_code: int, body: bytes, elapsed_seconds: float):
        self.status_code = status_code
        self.text = body.decode("utf-8", errors="replace")
        self.elapsed = timedelta(seconds=max(0, elapsed_seconds))

    def json(self) -> Any:
        return json_module.loads(self.text)


class StdlibSession:
    def __init__(self, opener=None):
        self.opener = opener or build_opener()

    def request(
        self,
        *,
        method: str,
        url: str,
        headers: dict[str, str],
        json: dict[str, Any] | None,
        timeout: int,
    ) -> StdlibResponse:
        body = None
        if json is not None:
            body = json_module.dumps(json, ensure_ascii=False).encode("utf-8")
        request_object = Request(
            url=url,
            data=body,
            headers=headers,
            method=method,
        )
        started = perf_counter()
        try:
            with self.opener.open(request_object, timeout=timeout) as raw_response:
                status_code = raw_response.status
                response_body = raw_response.read()
        except HTTPError as error:
            status_code = error.code
            response_body = error.read()
        return StdlibResponse(
            status_code=status_code,
            body=response_body,
            elapsed_seconds=perf_counter() - started,
        )


def substitute(value: Any, context: dict[str, str]) -> Any:
    if isinstance(value, str):
        result = value
        for key, replacement in context.items():
            result = result.replace(f"${{{key}}}", replacement)
        return result
    if isinstance(value, list):
        return [substitute(item, context) for item in value]
    if isinstance(value, dict):
        return {key: substitute(item, context) for key, item in value.items()}
    return value


def _redact_text(text: str, secrets: set[str]) -> str:
    redacted = text
    for secret in sorted((item for item in secrets if item), key=len, reverse=True):
        redacted = redacted.replace(secret, "<redacted>")
    return re.sub(
        r'("token"\s*:\s*")[^"]+("\s*)',
        r"\1<redacted>\2",
        redacted,
        flags=re.IGNORECASE,
    )


def _redact_sensitive(value: Any, secrets: set[str], key: str = "") -> Any:
    if key.lower() in {"password", "token", "cookie", "authorization"}:
        return "<redacted>"
    if isinstance(value, dict):
        return {
            item_key: _redact_sensitive(item, secrets, item_key)
            for item_key, item in value.items()
        }
    if isinstance(value, list):
        return [_redact_sensitive(item, secrets) for item in value]
    if isinstance(value, str):
        return _redact_text(value, secrets)
    return value


def execute_case(
    case: TestCase,
    session: Any,
    base_url: str,
    context: dict[str, str],
) -> tuple[ExecutionRecord, dict[str, str]]:
    if case.api_request is None:
        raise ValueError(f"{case.id} 不是可执行的 API 用例")

    request_spec = case.api_request
    path = substitute(request_spec.path, context)
    headers = substitute(request_spec.headers, context)
    json_body = substitute(request_spec.json_body, context)
    response = session.request(
        method=request_spec.method,
        url=f"{base_url.rstrip('/')}{path}",
        headers=headers,
        json=json_body,
        timeout=15,
    )

    updated_context = dict(context)
    try:
        payload = response.json()
    except (ValueError, TypeError):
        payload = {}
    if isinstance(payload, dict):
        if "bookingid" in payload:
            updated_context["booking_id"] = str(payload["bookingid"])
        if "token" in payload:
            updated_context["token"] = str(payload["token"])

    expected = response.status_code in request_spec.expected_status
    status = ExecutionStatus.PASSED if expected else ExecutionStatus.FAILED
    if expected:
        actual_result = f"返回状态码 {response.status_code}，符合预期"
    else:
        actual_result = (
            f"返回状态码 {response.status_code}，预期为 "
            f"{request_spec.expected_status}"
        )

    secrets = set(context.values()) | set(updated_context.values())
    excerpt = _redact_text(response.text[:500], secrets)
    record = ExecutionRecord(
        case_id=case.id,
        executed_at=datetime.now(timezone.utc),
        status=status,
        actual_result=actual_result,
        evidence=[],
        response=ResponseSummary(
            status_code=response.status_code,
            elapsed_ms=max(0, round(response.elapsed.total_seconds() * 1000)),
            body_excerpt=excerpt,
        ),
    )
    return record, updated_context


def execute_api_suite(
    data: ProjectData,
    session: Any,
    evidence_dir: Path,
) -> ProjectData:
    evidence_dir.mkdir(parents=True, exist_ok=True)
    result = data.model_copy(deep=True)
    context: dict[str, str] = {}
    base_url = str(result.project.api_target).rstrip("/")

    for case in result.test_cases:
        if case.kind != CaseKind.API:
            continue
        if case.api_request is None:
            raise ValueError(f"{case.id} 缺少 API 请求定义")

        request_path = substitute(case.api_request.path, context)
        request_headers = substitute(case.api_request.headers, context)
        request_body = substitute(case.api_request.json_body, context)
        record, updated_context = execute_case(
            case=case,
            session=session,
            base_url=base_url,
            context=context,
        )
        secrets = set(context.values()) | set(updated_context.values())
        evidence_path = evidence_dir / f"{case.id}.json"
        evidence = {
            "case_id": case.id,
            "request": {
                "method": case.api_request.method,
                "url": f"{base_url}{request_path}",
                "headers": _redact_sensitive(request_headers, secrets),
                "json_body": _redact_sensitive(request_body, secrets),
            },
            "response": record.response.model_dump(mode="json"),
            "status": record.status.value,
            "actual_result": record.actual_result,
        }
        evidence_path.write_text(
            json_module.dumps(evidence, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        result.executions.append(
            record.model_copy(
                update={"evidence": [f"evidence/api/{case.id}.json"]}
            )
        )
        context = updated_context

    return ProjectData.model_validate(result.model_dump(mode="json"))


def run_and_persist(
    data_path: Path,
    evidence_dir: Path,
    session: Any | None = None,
) -> ProjectData:
    data = validate_file(data_path)
    result = execute_api_suite(
        data=data,
        session=session or StdlibSession(),
        evidence_dir=evidence_dir,
    )
    data_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="执行公开 Restful Booker API 用例")
    parser.add_argument(
        "--data",
        type=Path,
        default=Path("data/project_data.json"),
    )
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        default=Path("evidence/api"),
    )
    args = parser.parse_args()
    result = run_and_persist(args.data, args.evidence_dir)
    print(
        json_module.dumps(
            {"api_execution_completed": True, **result.summary()},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


if __name__ == "__main__":
    main()
