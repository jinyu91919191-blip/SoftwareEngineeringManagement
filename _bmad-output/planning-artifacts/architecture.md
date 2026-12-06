# 学校体育部器材预约系统：架构设计
版本：1.0｜编制日期：2026-12-06｜上游：[PRD](PRD.md)
本文记录设计取舍；当前已实现并有本环境自动化验证，结果见 ../../evidence/TEST_REPORT.md，目标环境及人工验收待补。ADR 的“否决备选”是方案比较，不冒充已发生的人机对话；后续 decision-log 应依据实际讨论编写。

## 1. 系统结构与实施范围
浏览器访问 Flask 单体；页面使用 Jinja2，JSON 端点完成关键变更；路由层处理解析与权限入口，服务层执行业务规则与事务，仓储层执行参数化 SQL。SQLite 文件位于 instance/，不能放入可公开访问的静态目录。
建议代码目录：app/auth.py、app/catalog.py、app/reservations.py、app/admin.py、app/services/、app/repositories/、app/templates/、app/static/、tests/；初始化与模式版本由 init-db CLI 管理。上述目录已在本项目实现，源码位于 app/，自动化验证位于 tests/ 和 evidence/。
选定运行基线：Python 3.12、Flask 3.1 系列、SQLite 3.35+、pytest 8 系列。精确补丁版本在实现时锁定并提交依赖文件；当前未声称已安装。

## 2. 数据模型
| 表 | 关键字段与约束 |
|---|---|
| users | id PK，student_no UNIQUE（演示管理员也有唯一账号标识），password_hash，role CHECK(student/admin)，session_version 默认 0 |
| equipment | id PK，name，unit，description，total_quantity INTEGER CHECK≥0，checked_out_quantity INTEGER DEFAULT 0，is_active；CHECK 0≤checked_out_quantity≤total_quantity |
| slot_inventory | id PK，equipment_id FK，business_date，slot_code CHECK(S1/S2/S3)，start_at/end_at UTC，capacity INTEGER，reserved_quantity INTEGER DEFAULT 0，is_open；UNIQUE(equipment_id,business_date,slot_code)，CHECK 0≤reserved_quantity≤capacity |
| reservations | id PK，reservation_no UNIQUE，user_id FK，slot_id FK，quantity INTEGER CHECK IN(1,2)，status CHECK(confirmed/cancelled/checked_out/returned/no_show)，created_at，checked_out_at，returned_at，cancelled_at |
| idempotency_requests | user_id FK，key，request_hash，reservation_id FK，created_at；UNIQUE(user_id,key) |
| audit_events | id PK，actor_user_id FK 可空（系统到期处理），action，entity_type，entity_id，before_json，after_json，occurred_at，request_id |
| schema_version | 当前结构版本；初始化命令验证版本，已有数据不得被静默清空 |

数据库使用 INTEGER 容量和数量；外键删除默认 RESTRICT；保留历史器材/预约，以停用代替硬删除。实物总量与时段配额的跨表约束由持有写锁的服务事务校验。

```sql
CREATE UNIQUE INDEX uq_active_reservation
ON reservations(user_id, slot_id)
WHERE status IN ('confirmed', 'checked_out');
```

一致性不变量：
1. 每个时段 reserved_quantity = 该时段 confirmed + checked_out + returned 的 quantity 之和。
2. 每类器材 checked_out_quantity = 其全部 checked_out 预约的 quantity 之和。
3. 所有时段的 0≤reserved_quantity≤capacity≤equipment.total_quantity；总量调整只约束未结束时段，历史配额保留历史值。
4. 每个用户同一时段最多一条有效预约；预约成功记录与幂等映射同时存在。

## 3. 关键事务
### 3.1 创建预约
BEGIN IMMEDIATE → 读取当前用户幂等记录（已有则比较摘要并返回原预约当前状态）→ 校验器材上架、时段开放、窗口及数量 → 条件扣占配额 → 插入预约、幂等映射与审计 → COMMIT。

```sql
UPDATE slot_inventory
SET reserved_quantity = reserved_quantity + :quantity
WHERE id = :slot_id AND is_open = 1
  AND reserved_quantity + :quantity <= capacity;
```
受影响行数不是 1 时回滚并返回 409。唯一索引冲突也回滚，不能留下已增加的计数。验证用户输入先于写入；时间、上下架和当前配额在事务内重新核验。
幂等摘要对 slot_id 和 quantity 的规范 JSON 做 SHA-256，键长度 16—128 ASCII 字符；客户端为每次新的预约意图生成新键。

### 3.2 取消、领取、归还与到期
- 取消：校验归属和 start_at>now；confirmed→cancelled，配额减少 quantity；已 cancelled 返回原结果，其余不合法状态返回 409。
- 领取：管理员校验 start_at≤now<end_at；对 equipment 执行 checked_out_quantity+q≤total_quantity 的条件增加，再 confirmed→checked_out；失败全部回滚。
- 归还：checked_out→returned，同时实物借出量减少；时段配额不变。重复归还返回现状。
- 到期：以固定 now 批量将 end_at≤now 的 confirmed 转 no_show，并逐时段减少对应配额；写系统审计。读取返回前完成；失败返回错误，不返回已知过期状态。
- 配额/实物总量编辑：持有写锁，检查 PRD FR-08/09 后更新并审计；关闭时段和下架不撤销已有预约。
每个服务入口拥有事务边界；仓储层不自行提交；批量到期与当前业务可共用一次事务。锁等待超过 3 秒可重试 1 次，仍失败返回 503 和可重试提示，不能转成业务成功。

## 4. 状态与库存影响
| 操作 | 前状态 | 后状态 | 时段承诺量变化 | 实物借出量变化 |
|---|---|---|---|---|
| 创建 | 无 | confirmed | +q | 0 |
| 取消 | confirmed | cancelled | −q | 0 |
| 领取 | confirmed | checked_out | 0 | +q |
| 归还 | checked_out | returned | 0 | −q |
| 到期未领取 | confirmed | no_show | −q | 0 |
重复目标状态操作不改变计数。结束后 checked_out 保持借出，界面计算“逾期未归还”提示但不新增状态。

## 5. 接口契约与安全
| 方法与路径 | 调用者 | 契约 |
|---|---|---|
| POST /auth/login；POST /auth/logout | 登录者/已登录者 | 账号验证、会话签发或失效；登录也验证 CSRF |
| GET /equipment；GET /equipment/{id} | 已登录 | 目录、详情，停用器材不出现在新预约目录 |
| GET /equipment/{id}/slots?date=YYYY-MM-DD | 已登录 | 返回 slot_id、起止时间、配额、承诺量、余量、可预约标记 |
| POST /reservations | 学生 | JSON {slot_id,quantity}，头 Idempotency-Key；201 或 200 重放 |
| GET /reservations；GET /reservations/{id} | 学生 | 仅本人，先执行到期处理，含分页 |
| POST /reservations/{id}/cancel | 本人学生 | 开始前取消，按状态幂等 |
| POST /admin/equipment；PATCH /admin/equipment/{id} | 管理员 | 新增、更新或 is_active 上下架，禁止硬删除 |
| PUT /admin/equipment/{id}/slots/{date}/{slot_code} | 管理员 | {capacity,is_open}；创建/编辑固定时段配额 |
| GET /admin/reservations | 管理员 | 按日期、状态、器材、学号筛选及分页 |
| POST /admin/reservations/{id}/checkout；POST /admin/reservations/{id}/return | 管理员 | 领取、归还，状态幂等 |

JSON 错误结构统一为 {"error":{"code":"INSUFFICIENT_CAPACITY","message":"该时段可预约数量不足"},"request_id":"..."}。语义依 PRD 第 6 节。用户字段与模板默认转义；SQL 参数化；严禁将密码、完整会话、CSRF token 写入日志。
会话密钥从环境读取，缺失时启动失败；HttpOnly、SameSite=Lax，生产 HTTPS 配置 Secure，本机 HTTP 演示可关闭 Secure。退出递增 session_version，所有旧登录会话失效。页面不提供任意 return_url 外跳。

## 6. 架构决策记录
### ADR-001：采用 Flask 服务端渲染单体
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：Python 3.12、Flask 3.1 系列、Jinja2 模板，少量原生 JavaScript 调用 JSON 变更接口。
- 被否决的备选方案：React/Vue 前端加独立 REST 服务。
- 否决理由：两人小组四周工期，界面简单，分离部署与重复契约增加成本；本期优先保证业务与过程闭环。
- 需求依据：FR-01—FR-13；NFR-04。
- 代价与复核条件：不支持独立前端发布；出现复杂交互需求再评估。

### ADR-002：采用 SQLite 文件数据库与显式事务
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：使用 Python sqlite3、文件数据库、WAL、foreign_keys=ON、busy_timeout=3000；每次写操作使用 BEGIN IMMEDIATE。
- 被否决的备选方案：PostgreSQL/MySQL，以及仅用 Python 内存锁。
- 否决理由：单机原型无需额外数据库服务；内存锁无法覆盖多进程及重启后的约束。SQLite 仍需数据库事务防竞争。
- 需求依据：NFR-01、NFR-03、NFR-04。
- 代价与复核条件：单写者限制吞吐量；若目标扩展多实例或性能门槛不达标，应迁移数据库而非放松正确性。

### ADR-003：以种类和固定时段管理预约配额
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：器材种类、日期、时段确定唯一配额行；每单一个器材时段；不追踪单件序列号。
- 被否决的备选方案：任意起止时间的预约、逐件资产编号。
- 否决理由：固定区间简化重叠检测、库存口径和验收；单件资产追踪超出本期需求。
- 需求依据：FR-03、FR-04、FR-09；BR-01—BR-05。
- 代价与复核条件：不能连续跨时段预约；后续改变区间模型须重新设计冲突检查。

### ADR-004：库存通过带条件更新与约束保护
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：预约配额扣占、实物领取均使用带条件 UPDATE，检查受影响行数；重复有效预约由部分唯一索引限制。
- 被否决的备选方案：先 SELECT 余量、然后无条件 INSERT/UPDATE。
- 否决理由：查询后写入有竞争窗口；应用自检不足以保证并发正确性。
- 需求依据：FR-04、FR-05、FR-11；NFR-01。
- 代价与复核条件：计数器需要一致性校验；任何写入必须同事务维护，禁止绕过服务层。

### ADR-005：预约写入使用幂等键与显式状态机
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：Idempotency-Key 按用户唯一，保存请求摘要与预约 ID；状态迁移以当前状态为条件更新。
- 被否决的备选方案：仅禁用按钮、任意修改状态字段。
- 否决理由：网络重试和重复点击不能靠 UI 防止；状态机可明确库存增减与非法操作边界。
- 需求依据：FR-05、FR-07、FR-11、FR-12；BR-06、BR-10。
- 代价与复核条件：幂等键不是访问凭证；仍须校验身份，长期保留记录增加少量存储。

### ADR-006：本地预置身份与服务器端授权
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：Werkzeug 密码哈希，签名会话仅保存 user_id 与 session_version，每次请求读取用户角色和会话版本；变更接口验证 CSRF。
- 被否决的备选方案：学号免密码登录、前端自行传角色、接入真实学校 SSO。
- 否决理由：前两项无法保障权限，真实 SSO 需要外部接入条件；演示账号足以验证业务边界。
- 需求依据：FR-01、FR-06、FR-13；NFR-02。
- 代价与复核条件：演示版不等于生产身份系统；退出递增会话版本，使该用户旧会话失效。

### ADR-007：分离时段配额与实物借出量
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：slot_inventory 跟踪时段承诺量；equipment 跟踪当前借出量；领取时再次原子核验实物，提前归还不释放原时段配额。
- 被否决的备选方案：仅凭预约成功直接发放、归还即重开同一时段配额。
- 否决理由：逾期归还可能使后一时段无实物；预约确认不应绕过现场发放安全检查。保守配额避免同一时段反复周转歧义。
- 需求依据：FR-08、FR-11、FR-12；BR-05、BR-07。
- 代价与复核条件：预约不保证逾期情况下按时领取；需向用户显示“实物不足，请联系管理员”，不得静默超发。

### ADR-008：采用惰性到期处理与同事务审计
- 状态：已采纳并实现，有本环境自动化证据；目标环境和人工验收待补。
- 决策：读取预约列表/详情及相关写入前，处理已结束 confirmed；状态变更和审计事件同事务；不启动定时任务服务。
- 被否决的备选方案：Redis/Celery 或独立 cron 调度器、异步补写审计。
- 否决理由：本期不要求无人访问时实时刷新，增加后台服务会提高部署与失败排查成本；异步审计可能与业务脱节。
- 需求依据：FR-12、FR-13；BR-08；NFR-04、NFR-05。
- 代价与复核条件：无人访问时数据库可暂存过期 confirmed，但所有业务返回前必须完成到期处理；未来通知需求可能要求调度器。

## 7. 测试与实施就绪检查
每个故事详见 [史诗与追溯表](epics.md)，验证使用文件数据库及独立连接，不能用单个内存连接冒充并发。测试时钟可注入，覆盖区间边界与时区。NFR-01—05 的入口详见项目规则。
开始实现前，人类核验：FR/NFR 与故事覆盖一致、ADR 无冲突、状态机与计数口径一致、权限矩阵完整、依赖排序可执行；发现 FAIL 先修正文档。目前只做了静态文档检查，BMAD 的就绪检查工作流没有实际跑过。
