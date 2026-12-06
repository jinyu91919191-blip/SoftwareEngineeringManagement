# ST-3.3：管理员领取登记
版本：1.0｜状态：review（源码与自动化验证已具备，待人工验收）｜史诗：EP-3｜计划冲刺：sprint-2
计划负责人：P2（林瑾）｜估算：3 故事点（相对复杂度，不代表实际工时）

## 用户故事
作为体育部管理员，我希望核对预约后登记领取，以便准确记录实际借出的器材。

## 追溯与依赖
- 需求：FR-11, FR-13；质量要求：NFR-05，以及下方测试所覆盖的相关 NFR。
- 架构：ADR-004, ADR-005, ADR-007。
- 实现规则：PC-03, PC-04, PC-07, PC-11；完整规则以 ../../project-context.md 为准。
- 前置故事：ST-3.2, ST-3.1
- 接口、数据结构与状态机不得另行发明，以 ../architecture.md 第 2—5 节为准。

## 验收标准
### AC-1
Given：confirmed，now=start_at，实物余量足够。

When：管理员领取 q 件。

Then：转 checked_out，借出量增加 q，记录时间和审计，时段配额不变。

### AC-2
Given：已 checked_out。

When：重复领取。

Then：返回现状，借出量不重复增加；无额外状态迁移审计。

### AC-3
Given：同一当前时段两名学生各有 1 件 confirmed，因上一时段逾期借出导致实物仅余 1 件。

When：两名管理员独立连接同时为两单领取。

Then：恰好一单转 checked_out，另一单 409；借出量不超过总量，失败单保持 confirmed。

### AC-4
Given：未到开始、已到结束、非 confirmed 或实物不足。

When：领取。

Then：返回 409，不改任何计数；学生调用返回 403。

## 实施任务
1. 阅读关联 FR、BR、ADR 和项目规则，列出该故事影响的表、事务及权限入口。
2. 实现 领取路由、履约服务、管理界面，复用既有服务与仓储；不新增范围外能力。
3. 编写 tests/test_checkout.py；tests/test_concurrency.py，按 AC 编号保留测试映射；数据库状态、计数和审计都须断言。
4. 在新会话中评审，记录问题与修复；人类逐条核验 AC 后更新状态。

## 测试与完成证据
AC 用例需覆盖成功、失败、边界、重复请求及权限（与本故事相关者）；并发测试使用真实文件与独立连接。
计划测试入口：tests/test_checkout.py；tests/test_concurrency.py。其他全局 NFR 入口见 project-context.md 的验证表。
完成前填写实际提交、测试结果、评审结论和验收人；当前自动化证据见 evidence/pytest-results.xml 与 docs/traceability.md；独立人类评审、提交 ID 和人工验收仍待填写。禁止以本故事文档代替运行证据。
