# ST-3.4：管理员归还登记与持久化核验
版本：1.0｜状态：review（源码与自动化验证已具备，待人工验收）｜史诗：EP-3｜计划冲刺：sprint-2
计划负责人：P3（周乐轩、林瑾共担）｜估算：3 故事点（相对复杂度，不代表实际工时）

## 用户故事
作为体育部管理员，我希望登记已领器材归还，以便恢复可出借实物并保留完整履约记录。

## 追溯与依赖
- 需求：FR-12, FR-13；质量要求：NFR-05，以及下方测试所覆盖的相关 NFR。
- 架构：ADR-002, ADR-005, ADR-007, ADR-008。
- 实现规则：PC-03, PC-07, PC-13；完整规则以 ../../project-context.md 为准。
- 前置故事：ST-3.3
- 接口、数据结构与状态机不得另行发明，以 ../architecture.md 第 2—5 节为准。

## 验收标准
### AC-1
Given：checked_out 数量 2，包含逾期情形。

When：管理员归还。

Then：转 returned，实物借出量减少 2，记录归还时间；时段配额不变。

### AC-2
Given：已 returned。

When：连续或并发重复归还。

Then：返回现状，实物量只减少一次，不为负。

### AC-3
Given：confirmed/cancelled/no_show 或学生调用。

When：请求归还。

Then：非法状态 409、学生 403，均不改变库存；审计失败时状态和计数回滚。

### AC-4
Given：已提交预约及归还记录。

When：正常停止并重启服务后查询。

Then：编号、returned 状态、审计与库存保持；保留独立成员启动计时证据。

## 实施任务
1. 阅读关联 FR、BR、ADR 和项目规则，列出该故事影响的表、事务及权限入口。
2. 实现 归还路由、履约服务、管理界面及持久化测试，复用既有服务与仓储；不新增范围外能力。
3. 编写 tests/test_return.py；tests/test_persistence.py；tests/test_audit.py，按 AC 编号保留测试映射；数据库状态、计数和审计都须断言。
4. 在新会话中评审，记录问题与修复；人类逐条核验 AC 后更新状态。

## 测试与完成证据
AC 用例需覆盖成功、失败、边界、重复请求及权限（与本故事相关者）；并发测试使用真实文件与独立连接。
计划测试入口：tests/test_return.py；tests/test_persistence.py；tests/test_audit.py。其他全局 NFR 入口见 project-context.md 的验证表。
完成前填写实际提交、测试结果、评审结论和验收人；当前自动化证据见 evidence/pytest-results.xml 与 docs/traceability.md；独立人类评审、提交 ID 和人工验收仍待填写。禁止以本故事文档代替运行证据。
