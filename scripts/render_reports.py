from __future__ import annotations

import csv
from pathlib import Path

from scripts.models import CaseKind, ExecutionStatus, ProjectData


CSV_FIELDS = [
    "用例编号",
    "类型",
    "模块",
    "标题",
    "优先级",
    "前置条件",
    "测试步骤",
    "预期结果",
    "执行状态",
    "实际结果",
    "关联缺陷",
    "证据",
]


def _case_row(case, latest) -> dict[str, str]:
    execution = latest.get(case.id)
    steps = " | ".join(
        f"{step.index}. {step.action}；预期：{step.expected}"
        for step in case.steps
    )
    return {
        "用例编号": case.id,
        "类型": case.kind.value,
        "模块": case.module,
        "标题": case.title,
        "优先级": case.priority.value,
        "前置条件": " | ".join(case.preconditions),
        "测试步骤": steps,
        "预期结果": case.expected_result,
        "执行状态": execution.status.value if execution else "not_run",
        "实际结果": execution.actual_result if execution else "",
        "关联缺陷": ",".join(execution.related_defect_ids) if execution else "",
        "证据": " | ".join(execution.evidence) if execution else "",
    }


def _write_case_csv(
    path: Path,
    data: ProjectData,
    kind: CaseKind,
) -> None:
    latest = data.latest_executions()
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=CSV_FIELDS,
            lineterminator="\n",
        )
        writer.writeheader()
        for case in data.test_cases:
            if case.kind == kind:
                writer.writerow(_case_row(case, latest))


def _render_test_plan(data: ProjectData) -> str:
    return f"""# 测试计划

## 项目说明

- 项目性质：{data.project.project_type}（学习复现）
- 仓库记录日期：{data.project.executed_on.isoformat()}
- Web 对象：{data.project.web_target}
- API 对象：{data.project.api_target}

## 测试范围

- Web：登录、商品、购物车、结算和练习站点预置故障场景，共 25 条用例材料，尚未亲自执行。
- API：健康检查、查询、新建、鉴权、完整更新、部分更新、删除及异常参数，共 12 条用例材料；仓库保留历史执行记录，仍需本人复现。

## 测试方法

- Web 用例使用等价类、场景法和错误推测法设计。
- API 脚本使用 Python 标准库发送 HTTP 请求，当前主要校验状态码，并记录脱敏后的响应摘要。
- 失败用例至少复测一次；只有稳定复现且与预期不符的问题才登记为缺陷。

## 当前限制

Web 用例尚未亲自执行，当前不能形成 Web 功能测试结论。API 目录中的执行记录和证据属于仓库已有材料，需要在本人重跑、理解并保留证据后，才能作为个人实测成果。
"""


def _render_defect_report(data: ProjectData) -> str:
    lines = ["# 缺陷报告", ""]
    if not data.defects:
        lines.extend(["本轮未登记可稳定复现的缺陷。", ""])
        return "\n".join(lines)

    for defect in data.defects:
        lines.extend(
            [
                f"## {defect.id} {defect.title}",
                "",
                f"- 来源：{defect.source}",
                f"- 严重级别：{defect.severity.value}",
                f"- 优先级：{defect.priority.value}",
                f"- 状态：{defect.status.value}",
                "- 说明：该异常为仓库已有记录，待本人复现和产品确认，不能称为本人发现或产品方已确认缺陷。",
                f"- 环境：{defect.environment}",
                f"- 前置条件：{defect.precondition}",
                "- 复现步骤：",
            ]
        )
        lines.extend(f"  {index}. {step}" for index, step in enumerate(defect.steps, 1))
        lines.extend(
            [
                f"- 预期结果：{defect.expected_result}",
                f"- 实际结果：{defect.actual_result}",
                f"- 证据：{' | '.join(defect.evidence)}",
                "",
            ]
        )
    return "\n".join(lines)


def _render_summary(data: ProjectData) -> str:
    summary = data.summary()
    latest = data.latest_executions()
    api_cases = [case for case in data.test_cases if case.kind == CaseKind.API]
    web_cases = [case for case in data.test_cases if case.kind == CaseKind.WEB]
    api_executed = sum(case.id in latest for case in api_cases)
    web_executed = sum(case.id in latest for case in web_cases)
    return f"""# 测试总结

## 执行统计

- 总用例：{summary['total']}
- 通过：{summary['passed']}
- 失败：{summary['failed']}
- 阻塞：{summary['blocked']}
- 未执行：{summary['not_run']}
- 待确认异常：{summary['defects']}

## 分项结果

- API：设计 12 条，仓库已有两轮执行记录；按每条用例最新记录统计为 11 条通过、1 条失败。这些历史记录不能作为个人实测成果。
- Web：设计 25 条，个人实际执行 0 条；Web 用例尚未亲自执行。

## 主要发现

仓库记录显示，Restful Booker 的正常 CRUD、鉴权和删除后查询流程符合预期；缺失必要字段的创建请求两次均返回 500，而预期为可识别的客户端错误。该现象登记为 `BUG-API-001`，状态为 open，待本人复现和产品确认。

## 结论与限制

当前数据描述的是仓库已有材料，不等同于候选人的个人执行成果。API 证据可供复现时参考；Web 部分仅有用例设计，不能据此声称已完成浏览器功能测试。
"""


def _render_readme(data: ProjectData) -> str:
    summary = data.summary()
    return f"""# 公开电商系统 Web 与接口测试实践

[![23 Unit Tests](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml/badge.svg)](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml)

这是一个用于学习和复现软件测试流程的学习复现项目，包含测试计划、用例设计、基础接口执行脚本、证据脱敏、Pydantic 数据校验和报告生成。测试对象均为公开练习系统，不涉及真实交易或真实用户数据。

## 当前结果

- 共整理 {summary['total']} 条用例材料：25 条 Web 功能用例和 12 条 API 用例。
- API 目录保留 12 条用例的两轮历史执行记录，按最新记录统计为 11 条通过、1 条失败；这些是仓库已有的历史记录，不能作为个人实测成果。
- 记录 1 条可复现异常记录，状态为待确认。
- Web 用例尚未亲自执行，因此不写通过数、浏览器环境、截图或个人缺陷结论。
- CI 配置可运行 23 项内部单元测试；在本机安装依赖并亲自跑通前，不把它作为个人能力成果。

## 技术栈

- Python 3.12、unittest、Pydantic 2
- Python 标准库 HTTP 客户端、JSON、CSV
- GitHub Actions 持续集成

## 快速运行

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m scripts.validate_project_data data/project_data.json
```

## 目录

- `data/project_data.json`：唯一结构化事实源。
- `docs/test-plan.md`：测试范围、方法和限制。
- `docs/web-test-cases.csv`：Web 功能测试用例。
- `docs/api-test-cases.csv`：API 测试用例及仓库历史结果。
- `docs/defect-report.md`：待本人复现的异常记录。
- `docs/test-summary.md`：由校验数据生成的测试总结。
- `evidence/api/`：脱敏后的 API 请求响应证据。
- `scripts/`：Pydantic 校验、API 执行和报告生成脚本。

## 重新生成报告

```powershell
python -m scripts.render_reports
```

## 测试对象

- Web：[SauceDemo](https://www.saucedemo.com/)
- API：[Restful Booker](https://restful-booker.herokuapp.com/apidoc/index.html)

## 测试数据与隐私

- `standard_user`、`locked_out_user` 和 `secret_sauce` 是 SauceDemo 页面公开提供的测试数据。
- `admin` 和 `password123` 是 Restful Booker 官方文档公开练习系统提供的测试数据。
- `secret-token`、`abc` 和 `wrong_password` 只用于单元测试模拟或异常场景，不是真实凭据。
- 执行脚本会把密码、临时 token、Cookie 和 Authorization 等敏感字段替换为 `<redacted>` 后再保存证据。
- 仓库不保存真实个人账号、访问令牌、手机号、邮箱或用户业务数据。

## 真实性说明

仓库用于学习复现，不包含任职或组织经历。报告中的统计由 `project_data.json` 生成；只有本人重新执行、理解并保留证据后，才能在面试中作为个人实践说明。25 条 Web 用例保持 `not_run`，没有被写成已通过。
"""


def render_all(data: ProjectData, root: Path) -> None:
    docs_dir = root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    _write_case_csv(docs_dir / "web-test-cases.csv", data, CaseKind.WEB)
    _write_case_csv(docs_dir / "api-test-cases.csv", data, CaseKind.API)
    (docs_dir / "test-plan.md").write_text(
        _render_test_plan(data), encoding="utf-8"
    )
    (docs_dir / "defect-report.md").write_text(
        _render_defect_report(data), encoding="utf-8"
    )
    (docs_dir / "test-summary.md").write_text(
        _render_summary(data), encoding="utf-8"
    )
    (root / "README.md").write_text(_render_readme(data), encoding="utf-8")


def main() -> None:
    from scripts.validate_project_data import validate_file

    root = Path(__file__).parents[1]
    data = validate_file(root / "data" / "project_data.json")
    render_all(data, root)
    print(f"reports_rendered=true total={data.summary()['total']}")


if __name__ == "__main__":
    main()
