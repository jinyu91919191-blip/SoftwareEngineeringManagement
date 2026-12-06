# ST-2.4：到期未领取与状态一致性
版本：1.0｜状态：review（源码与自动化验证已具备，待人工验收）｜史诗：EP-2｜计划冲刺：sprint-1
计划负责人：P2（林瑾）｜估算：3 故事点（相对复杂度，不代表实际工时）

## 用户故事
作为体育部管理员，我希望系统区分未领取和已借出逾期，以便获得准确履约状态与实物数量。

## 追溯与依赖
- 需求：FR-12, FR-13；质量要求：NFR-05，以及下方测试所覆盖的相关 NFR。
- 架构：ADR-005, ADR-007, ADR-008。
- 实现规则：PC-03, PC-07, PC-11, PC-13；完整规则以 ../../project-context.md 为准。
- 前置故事：ST-1.4
- 接口、数据结构与状态机不得另行发明，以 ../architecture.md 第 2—5 节为准。

## 验收标准
### AC-1
Given：confirmed 预约且 now=end_at。

When：触发相关列表读取或写入。

Then：转 no_show，承诺量减少 q，写系统审计，读取返回更新后的状态。

### AC-2
Given：同一预约被多次或并发处理。

When：再次执行到期处理。

Then：只发生一次迁移和一次库存释放，无重复审计状态事件。

### AC-3
Given：checked_out 已超过结束时间。

When：处理到期。

Then：保持 checked_out 和借出量，界面提示逾期未归还。

### AC-4
Given：returned/cancelled/no_show 终态记录。

When：处理到期。

Then：状态与计数不变；无访问时不要求定时任务即时刷新。

## 实施任务
1. 阅读关联 FR、BR、ADR 和项目规则，列出该故事影响的表、事务及权限入口。
2. 实现 app/services/expiration_service.py；读取入口集成，复用既有服务与仓储；不新增范围外能力。
3. 编写 tests/test_expiration.py；tests/test_inventory_invariants.py，按 AC 编号保留测试映射；数据库状态、计数和审计都须断言。
4. 在新会话中评审，记录问题与修复；人类逐条核验 AC 后更新状态。

## 测试与完成证据
AC 用例需覆盖成功、失败、边界、重复请求及权限（与本故事相关者）；并发测试使用真实文件与独立连接。
计划测试入口：tests/test_expiration.py；tests/test_inventory_invariants.py。其他全局 NFR 入口见 project-context.md 的验证表。
完成前填写实际提交、测试结果、评审结论和验收人；当前自动化证据见 evidence/pytest-results.xml 与 docs/traceability.md；独立人类评审、提交 ID 和人工验收仍待填写。禁止以本故事文档代替运行证据。
