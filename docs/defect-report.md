# 缺陷报告

## BUG-API-001 创建预订缺失必要字段时返回 500 而非客户端错误

- 来源：observed
- 严重级别：minor
- 优先级：P2
- 状态：open
- 说明：该异常为仓库已有记录，待本人复现和产品确认，不能称为本人发现或产品方已确认缺陷。
- 环境：Restful Booker 公开测试 API，2026-08-18
- 前置条件：服务可访问，请求 Content-Type 为 application/json
- 复现步骤：
  1. 向 POST /booking 发送仅包含 firstname 字段的 JSON 请求体
  2. 检查 HTTP 状态码和响应正文
  3. 间隔后重新执行相同请求确认结果
- 预期结果：接口返回 400 等客户端错误并拒绝创建不完整预订
- 实际结果：两次执行均返回 500 Internal Server Error，耗时分别约 1.3 秒和 5.9 秒
- 证据：evidence/api/API-BOOK-009.json
