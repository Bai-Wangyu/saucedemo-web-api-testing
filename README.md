# 公开电商系统 Web 与接口测试实践

[![23 Unit Tests](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml/badge.svg)](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml)

这是一个用于学习和复现软件测试流程的学习复现项目，包含测试计划、用例设计、基础接口执行脚本、证据脱敏、Pydantic 数据校验和报告生成。测试对象均为公开练习系统，不涉及真实交易或真实用户数据。

## 当前结果

- 共整理 37 条用例材料：25 条 Web 功能用例和 12 条 API 用例。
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
