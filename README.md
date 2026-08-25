# 公开电商系统 Web 与接口测试实践

[![23 Unit Tests](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml/badge.svg)](https://github.com/Bai-Wangyu/saucedemo-web-api-testing/actions/workflows/unit-tests.yml)

这是一个用于应届生软件测试作品展示的个人项目，覆盖测试计划、用例设计、接口执行、证据脱敏、缺陷记录、Pydantic 数据校验和自动化回归。测试对象均为公开练习系统，不涉及真实交易或真实用户数据。

## 当前结果

- 共设计 37 条用例：25 条 Web 功能用例和 12 条 API 用例。
- 接口测试已实际执行：最新结果 11 条通过、1 条失败。
- 已确认 1 条可稳定复现的 API 异常处理缺陷。
- Web 用例尚未执行：浏览器控制插件在启动阶段出现可信路径配置错误，因此没有伪造通过结果或截图。
- 23 项单元测试当前全部通过，推送后由 GitHub Actions 自动复跑。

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
- `docs/api-test-cases.csv`：API 测试用例及实际结果。
- `docs/defect-report.md`：可复现缺陷记录。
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

项目不包含虚构的任职或组织经历。报告中的统计由 `project_data.json` 生成；接口失败项经过两次复测。25 条 Web 用例保持 `not_run`，没有被写成已通过。
