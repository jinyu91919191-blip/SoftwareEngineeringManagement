# ST-2.2：本人预约列表与详情
版本：1.0｜状态：review（源码与自动化验证已具备，待人工验收）｜史诗：EP-2｜计划冲刺：sprint-1
计划负责人：P3（周乐轩、林瑾共担）｜估算：2 故事点（相对复杂度，不代表实际工时）

## 用户故事
作为学生，我希望查看自己的预约记录和当前状态，以便掌握领取安排与历史记录。

## 追溯与依赖
- 需求：FR-06, FR-13；质量要求：NFR-05，以及下方测试所覆盖的相关 NFR。
- 架构：ADR-006, ADR-008。
- 实现规则：PC-08, PC-11, PC-14；完整规则以 ../../project-context.md 为准。
- 前置故事：ST-2.1, ST-2.4
- 接口、数据结构与状态机不得另行发明，以 ../architecture.md 第 2—5 节为准。

## 验收标准
### AC-1
Given：学生 A/B 分别有预约。

When：A 查询列表。

Then：只返回 A 的记录，含器材、数量、日期、时段、状态及编号。

### AC-2
Given：学生 A 知道 B 的预约 ID。

When：A 请求该详情。

Then：返回 404；管理员有独立查询入口，不能由请求参数绕过。

### AC-3
Given：本人有 21 条记录。

When：查询默认第一页和第二页。

Then：分别 20、1 条，创建时间倒序并以 ID 稳定次排序。

### AC-4
Given：已到期但未访问过的 confirmed 记录。

When：查询列表或详情。

Then：先转 no_show 并写审计再返回；已 checked_out 的到期记录提示逾期但不自动归还。

## 实施任务
1. 阅读关联 FR、BR、ADR 和项目规则，列出该故事影响的表、事务及权限入口。
2. 实现 app/reservations.py；本人列表和详情模板，复用既有服务与仓储；不新增范围外能力。
3. 编写 tests/test_my_reservations.py；tests/test_permissions.py，按 AC 编号保留测试映射；数据库状态、计数和审计都须断言。
4. 在新会话中评审，记录问题与修复；人类逐条核验 AC 后更新状态。

## 测试与完成证据
AC 用例需覆盖成功、失败、边界、重复请求及权限（与本故事相关者）；并发测试使用真实文件与独立连接。
计划测试入口：tests/test_my_reservations.py；tests/test_permissions.py。其他全局 NFR 入口见 project-context.md 的验证表。
完成前填写实际提交、测试结果、评审结论和验收人；当前自动化证据见 evidence/pytest-results.xml 与 docs/traceability.md；独立人类评审、提交 ID 和人工验收仍待填写。禁止以本故事文档代替运行证据。
