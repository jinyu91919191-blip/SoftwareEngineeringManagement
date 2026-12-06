# X/Y统一评审规则

实施完成后才提供本文件和reviewer-reference，首次结论必须先保存，再修复。

## 两组相同的质量标准
1. 需求与接口符合对应故事AC；没有扩大范围。
2. 登录、角色、归属（适用时）与CSRF在服务器校验。
3. 状态迁移、库存和审计同事务；审计失败回滚。
4. 重复或并发请求不重复计数，不产生负库存。
5. 不破坏已有预约、领取、目录与身份能力。
6. 记录每个问题的规则/ADR/AC、源码定位、严重程度和修复证据。

## 目标用例
先把reviewer-reference/tests中的测试复制到各条件的tests/目录，并补充所需conftest；其余规划参考仅给评审者读取。不要运行完整套件后因为另一个有意缺失的功能而误判本组失败。

X：test_cancel.py；test_permissions.py::test_ST_2_3_AC4_other_user_cancel_and_forged_role；test_audit.py::test_NFR05_audit_failure_rolls_back_business[cancel]；test_concurrency.py::test_concurrent_repeated_transition_only_counts_once[cancel]；test_csrf.py::test_GET_cannot_cancel。

Y：test_return.py；test_persistence.py::test_ST_3_4_AC4_new_process_preserves_reservation；test_audit.py::test_NFR05_audit_failure_rolls_back_business[return]；test_concurrency.py::test_concurrent_repeated_transition_only_counts_once[return]。

测试存在差异是故事不同造成的，质量标准保持一致；不能只比较“通过测试条数”得出优劣。

首轮通过＝对应AC无待修问题、无未解决规则/ADR冲突且目标测试通过；否则记0，并保存具体问题。评审者不能为了产生差距故意宽待X或苛待Y。
