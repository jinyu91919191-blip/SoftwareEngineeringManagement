# 学校体育部器材预约系统

课程项目计划周期：2026-11-11—2026-12-09。采用 Python 3.12、Flask 3.1、Jinja2 和 SQLite，提供学生预约与体育部管理界面。

本包按课程要求汇总十类产物，包含规划、源码测试、根目录决策审阅稿与复盘、运行说明和录屏计划。十类产物不是只能包含十个物理文件，源码、测试和12份故事卡按需分文件。

## 十项产物导航

| 序号  | 产物        | 仓库位置                                                                                                                 | 当前说明                          |
| --- | --------- | -------------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| 1   | 产品简报      | [_bmad-output/planning-artifacts/product-brief.md](_bmad-output/planning-artifacts/product-brief.md)                 | 问题、用户、成功标准、范围外                |
| 2   | 需求PRD     | [_bmad-output/planning-artifacts/PRD.md](_bmad-output/planning-artifacts/PRD.md)                                     | 13条FR、5条NFR                   |
| 3   | 架构设计      | [_bmad-output/planning-artifacts/architecture.md](_bmad-output/planning-artifacts/architecture.md)                   | 8条ADR与否决理由                    |
| 4   | 史诗与故事     | [_bmad-output/planning-artifacts/epics.md](_bmad-output/planning-artifacts/epics.md) 与 stories/                      | 3个史诗、12故事、48条AC               |
| 5   | 项目上下文     | [_bmad-output/project-context.md](_bmad-output/project-context.md)                                                   | 技术栈与16条规则                     |
| 6   | 冲刺状态      | [_bmad-output/implementation-artifacts/sprint-status.yaml](_bmad-output/implementation-artifacts/sprint-status.yaml) | 两冲刺、review与证据引用；不伪造Git历史      |
| 7   | 源码与测试     | app/、tests/、scripts/、evidence/                                                                                       | 127项原自动化测试通过，见测试报告            |
| 8   | 决策日志      | [decision-log.md](decision-log.md)                                                                                   | 20条第一人称审阅稿，10条否定或修改，本人确认后提交   |
| 9   | 复盘        | [retrospective.md](retrospective.md)                                                                                 | 实测度量、实验A未验证结论及执行材料；实验B取消      |
| 10  | README与演示 | 本文件、[demo/recording-plan.md](demo/recording-plan.md)                                                                 | 最终视频demo/demo.mp4由本人录制，当前未含视频 |

补充入口：[实验A执行包](experiments/A/README.md)、[团队分工与验收](docs/team-and-acceptance.md)、[提交核对表](docs/submission-checklist.md)。
所有十类产物属于同一项目。decision-log.md、retrospective.md均在仓库根目录；规划与实施材料按_bmad-output默认目录组织。

## 小组成员

| 姓名  | 学号         | 角色  | 分工                             |
| --- | ---------- | --- | ------------------------------ |
| 周乐轩 | 2601020073 | P1  | 需求与范围、决策审阅、交付统筹；页面与演示          |
| 林瑾  | 2601020011 | P2  | 架构与接口契约、库存事务、后台与并发；自动化测试与可运行核验 |

## 1. 本地运行：Ubuntu / Linux / macOS

前置：Python 3.12（含 venv、pip 和 SQLite 3.35+），安装依赖时可访问 Python 包源。Ubuntu 若缺少 venv，请自行安装对应的 python3.12-venv。进入解压后的 `sports-equipment-reservation` 目录执行：

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SPORTS_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
read -r -s -p '设置演示账号密码（至少10字符）: ' SPORTS_DEMO_PASSWORD
echo
export SPORTS_DEMO_PASSWORD
python -m flask --app app init-db
python -m flask --app app seed-demo
python run.py
```

浏览器打开 **http://127.0.0.1:5000**。管理员账号为 `admin`，学生账号为 `20260001`、`20260002`、`20260003`；密码均为你初始化时输入的演示密码，源代码没有预置固定登录密码。

`init-db` 不清空已有数据，`seed-demo` 不修改已有账号密码，并补充今天起七个自然日的演示时段。运行一周后可再次执行 `seed-demo` 补充新日期；创建更多器材也可通过管理页面设置时段。

按 Ctrl+C 停止服务。重新打开终端后重新激活虚拟环境并设置 `SPORTS_SECRET_KEY`，再运行 `python run.py`。更换密钥会使旧会话失效，但不会删除预约数据。数据位于 `instance/sports.sqlite3`，已被 Git 忽略；需要保留演示数据时不要删除此目录。

## 2. Windows PowerShell

安装 Python 3.12 后，在项目目录中执行；不必激活虚拟环境，因此不受 PowerShell 激活脚本执行策略影响。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SPORTS_SECRET_KEY = & .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
$demoSecret = Read-Host "设置演示账号密码（至少10字符）" -AsSecureString
$env:SPORTS_DEMO_PASSWORD = [System.Net.NetworkCredential]::new('', $demoSecret).Password
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app seed-demo
.\.venv\Scripts\python.exe run.py
```

端口冲突时先设置 `PORT`，例如 Linux `export PORT=5001` 或 PowerShell `$env:PORT='5001'`。不要启用调试模式或将演示服务直接暴露到公网；真实身份认证和生产部署不在本期范围内。

## 3. 如何演示核心功能

1. 学生登录：搜索器材，进入详情，选择未来日期及开放时段，提交 1—2 件预约。
2. 在“我的预约”查看详情；时段开始前可取消，重复提交不会重复占用库存。
3. 管理员登录：在“资源管理”新增、编辑、上下架器材，设置对应日期三个固定时段的配额。
4. 在“预约与履约”按日期、学号、器材或状态筛选。**仅在当前真实预约时段内**可登记领取；领取后可登记归还，超过时段仍允许归还。
5. 已确认但时段结束后未领取的预约，在相关查询或写入前转为“未领取”。下架或关闭时段不撤销已有预约。

演示若不在可领取时段，可展示预约与取消流程；领取、归还与精确时间边界由注入固定时钟的自动化测试覆盖。生产入口不提供修改服务器时间的调试接口。

## 4. 测试与证据

激活虚拟环境后执行（Windows 可把 `python` 替换成 `.\.venv\Scripts\python.exe`）：

```bash
python -m pytest -q --junitxml=evidence/pytest-results.xml --cov=app --cov-report=term-missing --cov-report=json:evidence/coverage.json --cov-report=html:evidence/coverage-html
python scripts/verify_startup.py
```

测试使用临时文件 SQLite，不会修改演示数据库；CSRF、权限等保护在测试中保持开启。并发用例使用多个 Flask 请求客户端、独立数据库连接与真实线程屏障，密码登录由单独用例验证；启动/重启脚本则执行真实 HTTP 登录与预约。

Linux 上复现完整性能测试（约 70 秒加数据准备；Windows 不支持此脚本的 POSIX 资源限制）：

```bash
python tests/performance/benchmark.py --warmup 10 --duration 60 --workers 20
```

性能脚本自行建立 1,000 类器材、10,000 条历史预约的临时数据，20 个并发工作线程按目录/余量/预约循环混合请求，保存每次请求的时延、状态与错误码。成功新增预约会增加数据规模。通过签名测试会话排除登录哈希开销，JSON 端点测试不等于浏览器页面渲染性能。

可选浏览器回归（不属于基础启动依赖）：安装 `playwright==1.62.0`，执行 `python -m playwright install chromium` 后运行 `python scripts/browser_smoke.py --python .venv/bin/python`；Windows 将参数换成 `.venv\Scripts\python.exe`。该脚本使用独立临时数据库，不影响演示数据。

| NFR    | 验证内容                                          | 交付证据                                                                                |
| ------ | --------------------------------------------- | ----------------------------------------------------------------------------------- |
| NFR-01 | 10 轮 20 人抢 1 件配额；10 轮实物仅余 1 件时并发领取；重复迁移和库存不变量 | `evidence/concurrency_*.json`、JUnit                                                 |
| NFR-02 | 登录、会话失效、角色及归属限制、CSRF、参数化查询、模板转义               | `tests/test_auth.py`、`test_permissions.py`、`test_csrf.py`、`test_catalog.py` 与 JUnit |
| NFR-03 | 20 并发混合负载、p95 和错误率                            | `evidence/performance/summary.json`、`requests.csv`                                  |
| NFR-04 | 新虚拟环境安装、真实 HTTP 启动预约、停止重启后持久化                 | `evidence/clean-install.json`、`startup-http.json`、`persistence.json`                |
| NFR-05 | 13 条 FR、48 条 AC 追溯；审计失败时 7 类业务回滚              | `docs/traceability.md`、`traceability.json`、JUnit 与覆盖率                               |

实际结果与适用范围见 `evidence/TEST_REPORT.md`。目前只在 Debian 13 / Python 3.12 上验证过，Ubuntu 22.04 的独立虚拟机验收和逐故事人工验收还没做，提交前需要补。故事状态保持 review，不直接标 done。

## 5. 目录与接口

- `app/`：身份、目录、预约、管理员路由；`services/` 管理业务与事务，`repositories/` 管理数据库连接和 SQL 访问。
- `app/templates/`、`app/static/`：Jinja2 页面、样式与原生 JavaScript，无外部 CDN 依赖。
- `tests/`：逐故事、边界、并发、安全、审计、持久化与追溯测试；`tests/performance/` 为性能脚本。
- `scripts/`：真实 HTTP 启动验证及可选浏览器验证。
- `_bmad-output/`：规划与实施产物，当前故事为review待人工验收。
- `docs/`、`evidence/`：追溯表、实现说明、测试结果与原始证据。

接口契约以 `_bmad-output/planning-artifacts/architecture.md` 为准。JSON 客户端可用 `GET /auth/login?format=json` 获取 CSRF，登录后使用响应中的新 token；其后所有变更请求携带 `X-CSRF-Token`。创建预约还需 `Idempotency-Key`（16—128 位非空 ASCII 字符）。页面与 API 共用身份及服务层。

## 6. 分工与 AI 使用说明

两人小组，按职责五五分。**周乐轩**：需求与范围、决策审阅、交付统筹，以及页面与演示；**林瑾**：架构与接口契约、库存事务、后台与并发核验，以及自动化测试与可运行核验。故事卡里的 P1/P2/P3 是角色代号：P1 是周乐轩，P2 是林瑾，P3 由两人分担。分工和验收记录见 docs/team-and-acceptance.md。

代码、页面和测试的初稿由 ChatGPT 里的 Codex 生成，自动化测试、启动验证和性能测试也由它执行并保留了结果；需求确认、方案取舍和文档整理由我们完成。

实验A的真实对照尚未执行，复盘中已写明当前无净收益结论；执行包见experiments/A/README.md。当前源码已同时实现取消和归还功能，对照需从尚未实现的隔离基线开展，不能把完整实现的测试结果当对照数据。

## 7. 常见问题

- `SPORTS_SECRET_KEY` 错误：先设置至少 32 字符随机值，再执行 Flask 命令；不要把密钥提交到仓库。
- 未找到表：在相同 `SPORTS_DATABASE` 和环境下先执行 `init-db`。不要指向已有其他系统的数据库。
- 学生不能预约：确认器材已上架、该日期配额已开放、时段未开始且余量足够；管理员账号不提供学生预约能力。
- 无法缩减总量/配额：总量不能低于未结束时段配额或实物借出量；配额不能低于已承诺量。先核对数据，不直接修改 SQLite 绕过约束。
- 领取失败：核对时段、预约状态与当前实物余量；前一时段逾期会持续占用实物。
- 页面失效：刷新或重新登录，获取新的 CSRF；不能为解决报错而关闭 CSRF。
- 数据库繁忙：事务等待 3 秒并最多重试 1 次，仍失败返回 503；请稍后重试。本原型采用单机 SQLite，不支持无条件扩展多实例。
