# ST-2.3：开始前取消预约
版本：1.0｜状态：review（源码与自动化验证已具备，待人工验收）｜史诗：EP-2｜计划冲刺：sprint-2
计划负责人：P2（林瑾）｜估算：3 故事点（相对复杂度，不代表实际工时）

## 用户故事
作为学生，我希望在开始前取消自己的预约，以便释放不再需要的预约名额。

## 追溯与依赖
- 需求：FR-07, FR-13；质量要求：NFR-05，以及下方测试所覆盖的相关 NFR。
- 架构：ADR-002, ADR-005, ADR-008。
- 实现规则：PC-03, PC-07, PC-08, PC-11；完整规则以 ../../project-context.md 为准。
- 前置故事：ST-2.2
- 接口、数据结构与状态机不得另行发明，以 ../architecture.md 第 2—5 节为准。

## 验收标准
### AC-1
Given：本人 confirmed 数量 2，距开始 1 秒。

When：取消。

Then：状态变 cancelled、配额减少 2、审计同事务生成。

### AC-2
Given：该单已 cancelled。

When：连续或并发重复取消。

Then：返回取消现状，配额只减少一次且不为负。

### AC-3
Given：now 等于开始时刻或状态为 checked_out/returned/no_show。

When：取消。

Then：返回 409，状态与计数不变。

### AC-4
Given：他人预约或缺失 CSRF。

When：请求取消。

Then：分别 404 或 403；模拟审计写入失败时业务状态与配额一并回滚。

## 实施任务
1. 阅读关联 FR、BR、ADR 和项目规则，列出该故事影响的表、事务及权限入口。
2. 实现 取消路由、预约服务、本人详情取消按钮，复用既有服务与仓储；不新增范围外能力。
3. 编写 tests/test_cancel.py；tests/test_audit.py，按 AC 编号保留测试映射；数据库状态、计数和审计都须断言。
4. 在新会话中评审，记录问题与修复；人类逐条核验 AC 后更新状态。

## 测试与完成证据
AC 用例需覆盖成功、失败、边界、重复请求及权限（与本故事相关者）；并发测试使用真实文件与独立连接。
计划测试入口：tests/test_cancel.py；tests/test_audit.py。其他全局 NFR 入口见 project-context.md 的验证表。
完成前填写实际提交、测试结果、评审结论和验收人；当前自动化证据见 evidence/pytest-results.xml 与 docs/traceability.md；独立人类评审、提交 ID 和人工验收仍待填写。禁止以本故事文档代替运行证据。
