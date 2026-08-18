from __future__ import annotations

from datetime import date, datetime
from enum import StrEnum
from typing import Any, Literal

from pydantic import AnyHttpUrl, BaseModel, Field, model_validator


class CaseKind(StrEnum):
    WEB = "web"
    API = "api"


class Priority(StrEnum):
    P0 = "P0"
    P1 = "P1"
    P2 = "P2"


class ExecutionStatus(StrEnum):
    PASSED = "passed"
    FAILED = "failed"
    BLOCKED = "blocked"
    NOT_RUN = "not_run"


class DefectSeverity(StrEnum):
    CRITICAL = "critical"
    MAJOR = "major"
    MINOR = "minor"
    TRIVIAL = "trivial"


class DefectStatus(StrEnum):
    OPEN = "open"
    CONFIRMED = "confirmed"
    CLOSED = "closed"


class Project(BaseModel):
    name: str = Field(min_length=1)
    project_type: Literal["个人项目"]
    web_target: AnyHttpUrl
    api_target: AnyHttpUrl
    executed_on: date


class TestStep(BaseModel):
    index: int = Field(ge=1)
    action: str = Field(min_length=1)
    expected: str = Field(min_length=1)


class ApiRequestSpec(BaseModel):
    method: Literal["GET", "POST", "PUT", "PATCH", "DELETE"]
    path: str = Field(min_length=1)
    headers: dict[str, str] = Field(default_factory=dict)
    json_body: dict[str, Any] | None = None
    expected_status: list[int] = Field(min_length=1)


class TestCase(BaseModel):
    id: str = Field(min_length=1)
    kind: CaseKind
    module: str = Field(min_length=1)
    title: str = Field(min_length=1)
    priority: Priority
    preconditions: list[str]
    steps: list[TestStep] = Field(min_length=1)
    expected_result: str = Field(min_length=1)
    api_request: ApiRequestSpec | None = None


class ResponseSummary(BaseModel):
    status_code: int
    elapsed_ms: int = Field(ge=0)
    body_excerpt: str


class ExecutionRecord(BaseModel):
    case_id: str = Field(min_length=1)
    executed_at: datetime
    status: ExecutionStatus
    actual_result: str
    evidence: list[str]
    response: ResponseSummary | None = None
    related_defect_ids: list[str] = Field(default_factory=list)


class Defect(BaseModel):
    id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    source: Literal["observed", "preset_fault_scenario"]
    severity: DefectSeverity
    priority: Priority
    status: DefectStatus
    environment: str = Field(min_length=1)
    precondition: str = Field(min_length=1)
    steps: list[str] = Field(min_length=1)
    expected_result: str = Field(min_length=1)
    actual_result: str = Field(min_length=1)
    evidence: list[str]


class ProjectData(BaseModel):
    schema_version: Literal["1.0"]
    project: Project
    test_cases: list[TestCase]
    executions: list[ExecutionRecord]
    defects: list[Defect]

    @model_validator(mode="after")
    def validate_links_and_uniqueness(self) -> ProjectData:
        case_ids = [case.id for case in self.test_cases]
        defect_ids = [defect.id for defect in self.defects]
        if len(case_ids) != len(set(case_ids)):
            raise ValueError("用例编号重复")
        if len(defect_ids) != len(set(defect_ids)):
            raise ValueError("缺陷编号重复")

        known_cases = set(case_ids)
        known_defects = set(defect_ids)
        for case in self.test_cases:
            if case.kind == CaseKind.API and case.api_request is None:
                raise ValueError("API 用例必须包含 api_request")

        for execution in self.executions:
            if execution.case_id not in known_cases:
                raise ValueError("执行记录引用了不存在的用例")
            if (
                execution.status == ExecutionStatus.FAILED
                and not execution.actual_result.strip()
            ):
                raise ValueError("失败执行必须填写实际结果")
            if not set(execution.related_defect_ids).issubset(known_defects):
                raise ValueError("执行记录引用了不存在的缺陷")
        return self

    def latest_executions(self) -> dict[str, ExecutionRecord]:
        latest: dict[str, ExecutionRecord] = {}
        for execution in sorted(self.executions, key=lambda item: item.executed_at):
            latest[execution.case_id] = execution
        return latest

    def summary(self) -> dict[str, int]:
        latest = self.latest_executions()
        counts = {"passed": 0, "failed": 0, "blocked": 0, "not_run": 0}
        for case in self.test_cases:
            execution = latest.get(case.id)
            key = execution.status.value if execution else ExecutionStatus.NOT_RUN.value
            counts[key] += 1
        return {
            "total": len(self.test_cases),
            **counts,
            "defects": len(self.defects),
        }
