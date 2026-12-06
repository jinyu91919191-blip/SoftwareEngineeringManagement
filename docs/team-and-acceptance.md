# 团队分工与验收记录

两人小组：周乐轩、林瑾。故事卡里的 P1/P2/P3 是角色代号，对应关系见下表。

| 角色 | 姓名 | 负责内容 | 对应产物 | 交叉复核 |
|---|---|---|---|---|
| P1 | 周乐轩 | 需求与范围、决策审阅、交付统筹；页面与演示 | README 十项导航、docs/submission-checklist.md、decision-log.md、demo/recording-plan.md、app/templates/、app/static/ | 林瑾 |
| P2 | 林瑾 | 架构与接口契约、库存事务、后台与并发核验；自动化测试与可运行核验 | architecture.md（8 条 ADR）、app/services/、app/repositories/、tests/、docs/traceability.md、evidence/concurrency_*.json、evidence/performance/ | 周乐轩 |
| P3（共担） | 周乐轩、林瑾 | 页面/演示归周乐轩，测试/核验归林瑾 | app/templates/、app/static/、tests/、docs/traceability.json、demo/recording-plan.md | 互为复核 |

## 独立运行
- 方式与环境：pytest 自动化执行，2026-12-06，Windows 11（10.0.26300），Python 3.12.4。
- 首次预约耗时：没测。requirements.txt 锁定的 PyYAML 6.0.4 在 PyPI 上不存在，本机装不出同一套版本；启动验证 evidence/startup-http.json 里有登录和预约成功的记录，但没有计时。
- 浏览器流程：没装 Playwright/Chromium，预约、取消、领取、归还这些流程由 tests/ 里的用例覆盖，页面还没人工点过。
- 踩过的问题：① 中文 Windows 下 test_traceability.py 默认按 GBK 读 UTF-8，3 条用例报错，已加 encoding='utf-8'；② project-context.md 和 sprint-status.yaml 一开始放错了目录，已挪回 _bmad-output/ 和 implementation-artifacts/。

## 逐个故事的测试结果

2026-12-06 在本机跑 `python -m pytest`，127 项全过，12 个故事各 4 条 AC 的对应测试都通过。故事状态还是 review，人工验收没做，不改成 done。

| 故事 | 结果 | 对应测试 | 证据 |
|---|---|---|---|
| ST-1.1 | 通过 4/4 | tests/test_auth.py、tests/test_csrf.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-1.2 | 通过 4/4 | tests/test_catalog.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-1.3 | 通过 4/4 | tests/test_slots.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-1.4 | 通过 4/4 | tests/test_reservation_constraints.py、tests/test_concurrency.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-2.1 | 通过 4/4 | tests/test_reservation_api.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-2.2 | 通过 4/4 | tests/test_my_reservations.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-2.3 | 通过 4/4 | tests/test_cancel.py、tests/test_permissions.py、tests/test_audit.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-2.4 | 通过 4/4 | tests/test_expiration.py、tests/test_concurrency.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-3.1 | 通过 4/4 | tests/test_admin_inventory.py、tests/test_permissions.py、tests/test_audit.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-3.2 | 通过 4/4 | tests/test_admin_queries.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-3.3 | 通过 4/4 | tests/test_checkout.py、tests/test_concurrency.py | evidence/pytest-results.xml；docs/traceability.json |
| ST-3.4 | 通过 4/4 | tests/test_return.py、tests/test_concurrency.py、tests/test_persistence.py、tests/test_audit.py | evidence/pytest-results.xml；docs/traceability.json |

实现、测试和评审都齐了，但人工验收还没做，所以故事停在 review，不改成 done。