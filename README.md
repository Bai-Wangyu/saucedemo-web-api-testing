# 公开电商系统 Web 与接口测试实践

这是一个用于应届生软件测试作品展示的个人项目。测试对象均为公开练习系统，不涉及真实交易或真实用户数据。

## 当前结果

- 共设计 37 条用例：25 条 Web 功能用例和 12 条 API 用例。
- 接口测试已实际执行：最新结果 11 条通过、1 条失败。
- 已确认 1 条可稳定复现的 API 异常处理缺陷。
- Web 用例尚未执行：浏览器控制插件在启动阶段出现可信路径配置错误，因此没有伪造通过结果或截图。

## 目录

- `data/project_data.json`：唯一结构化事实源。
- `docs/test-plan.md`：测试范围、方法和限制。
- `docs/web-test-cases.csv`：Web 功能测试用例。
- `docs/api-test-cases.csv`：API 测试用例及实际结果。
- `docs/defect-report.md`：可复现缺陷记录。
- `docs/test-summary.md`：由校验数据生成的测试总结。
- `evidence/api/`：脱敏后的 API 请求响应证据。
- `scripts/`：Pydantic 校验、API 执行和报告生成脚本。

## 本地校验

```powershell
python -m unittest discover -s tests -v
python -m scripts.validate_project_data data/project_data.json
python -m scripts.render_reports
```

## 测试对象

- Web：[SauceDemo](https://www.saucedemo.com/)
- API：[Restful Booker](https://restful-booker.herokuapp.com/apidoc/index.html)

## 真实性说明

项目不包含虚构的任职或组织经历。报告中的统计由 `project_data.json` 生成；接口失败项经过两次复测，临时令牌和公开测试密码在证据文件中均已脱敏。
