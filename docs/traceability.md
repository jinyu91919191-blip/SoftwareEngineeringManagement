# 验收标准与测试追溯表

12 个故事共 48 条 AC。表中是主要自动化验证入口；各 AC 的多条断言可跨用例覆盖。实际测试结果见 evidence/pytest-results.xml。自动化覆盖不替代人工验收。

| 故事 | 验收标准 | 自动化测试入口 |
|---|---|---|
| ST-1.1 | AC-1 | `tests/test_auth.py::test_ST_1_1_AC1_successful_login` |
| ST-1.1 | AC-2 | `tests/test_auth.py::test_ST_1_1_AC2_bad_credentials` |
| ST-1.1 | AC-3 | `tests/test_auth.py::test_ST_1_1_AC3_logout_invalidates_other_sessions` |
| ST-1.1 | AC-4 | `tests/test_auth.py::test_ST_1_1_AC4_anonymous_json_and_page`<br>`tests/test_csrf.py::test_NFR02_every_mutation_requires_csrf` |
| ST-1.2 | AC-1 | `tests/test_catalog.py::test_ST_1_2_AC1_pagination_and_inactive` |
| ST-1.2 | AC-2 | `tests/test_catalog.py::test_ST_1_2_AC2_search_literal_and_empty` |
| ST-1.2 | AC-3 | `tests/test_catalog.py::test_ST_1_2_AC3_not_found` |
| ST-1.2 | AC-4 | `tests/test_catalog.py::test_ST_1_2_AC4_escape_template` |
| ST-1.3 | AC-1 | `tests/test_slots.py::test_ST_1_3_AC1_date_window_and_missing_slots` |
| ST-1.3 | AC-2 | `tests/test_slots.py::test_ST_1_3_AC2_capacity_and_returned_accounting` |
| ST-1.3 | AC-3 | `tests/test_slots.py::test_ST_1_3_AC3_start_and_closed` |
| ST-1.3 | AC-4 | `tests/test_slots.py::test_ST_1_3_AC4_bad_date_and_timezone` |
| ST-1.4 | AC-1 | `tests/test_reservation_constraints.py::test_ST_1_4_AC1_idempotency_ten_replays` |
| ST-1.4 | AC-2 | `tests/test_reservation_constraints.py::test_ST_1_4_AC2_key_and_active_unique_conflicts` |
| ST-1.4 | AC-3 | `tests/test_concurrency.py::test_ST_1_4_AC3_stock_race_20_students` |
| ST-1.4 | AC-4 | `tests/test_reservation_constraints.py::test_ST_1_4_AC4_invalid_quantity`<br>`tests/test_reservation_constraints.py::test_ST_1_4_AC4_insert_failure_rolls_back` |
| ST-2.1 | AC-1 | `tests/test_reservation_api.py::test_ST_2_1_AC1_create_two` |
| ST-2.1 | AC-2 | `tests/test_reservation_api.py::test_ST_2_1_AC2_stale_page` |
| ST-2.1 | AC-3 | `tests/test_reservation_api.py::test_ST_2_1_AC3_invalid_resource` |
| ST-2.1 | AC-4 | `tests/test_reservation_api.py::test_ST_2_1_AC4_client_key_contract_and_detail` |
| ST-2.2 | AC-1 | `tests/test_my_reservations.py::test_ST_2_2_AC1_only_own_and_fields` |
| ST-2.2 | AC-2 | `tests/test_my_reservations.py::test_ST_2_2_AC2_other_user_detail` |
| ST-2.2 | AC-3 | `tests/test_my_reservations.py::test_ST_2_2_AC3_stable_pagination` |
| ST-2.2 | AC-4 | `tests/test_my_reservations.py::test_ST_2_2_AC4_expired_read_and_overdue` |
| ST-2.3 | AC-1 | `tests/test_cancel.py::test_ST_2_3_AC1_cancel_one_second_before_start` |
| ST-2.3 | AC-2 | `tests/test_cancel.py::test_ST_2_3_AC2_repeated_cancel`<br>`tests/test_concurrency.py::test_concurrent_repeated_transition_only_counts_once` |
| ST-2.3 | AC-3 | `tests/test_cancel.py::test_ST_2_3_AC3_cancel_too_late` |
| ST-2.3 | AC-4 | `tests/test_permissions.py::test_ST_2_3_AC4_other_user_cancel_and_forged_role`<br>`tests/test_audit.py::test_NFR05_audit_failure_rolls_back_business` |
| ST-2.4 | AC-1 | `tests/test_expiration.py::test_ST_2_4_AC1_end_marks_no_show_and_releases` |
| ST-2.4 | AC-2 | `tests/test_expiration.py::test_ST_2_4_AC2_expiration_idempotent`<br>`tests/test_concurrency.py::test_concurrent_repeated_transition_only_counts_once` |
| ST-2.4 | AC-3 | `tests/test_expiration.py::test_ST_2_4_AC3_overdue_never_auto_returns` |
| ST-2.4 | AC-4 | `tests/test_expiration.py::test_ST_2_4_AC4_terminal_states_unchanged` |
| ST-3.1 | AC-1 | `tests/test_admin_inventory.py::test_ST_3_1_AC1_create_equipment_and_unique_slot` |
| ST-3.1 | AC-2 | `tests/test_admin_inventory.py::test_ST_3_1_AC2_capacity_limits` |
| ST-3.1 | AC-3 | `tests/test_admin_inventory.py::test_ST_3_1_AC3_total_and_delisting_existing_booking` |
| ST-3.1 | AC-4 | `tests/test_permissions.py::test_ST_3_1_AC4_and_NFR02_student_cannot_admin`<br>`tests/test_audit.py::test_NFR05_audit_failure_rolls_back_business` |
| ST-3.2 | AC-1 | `tests/test_admin_queries.py::test_ST_3_2_AC1_combined_filter` |
| ST-3.2 | AC-2 | `tests/test_admin_queries.py::test_ST_3_2_AC2_pagination` |
| ST-3.2 | AC-3 | `tests/test_admin_queries.py::test_ST_3_2_AC3_forbidden` |
| ST-3.2 | AC-4 | `tests/test_admin_queries.py::test_ST_3_2_AC4_expire_before_filter` |
| ST-3.3 | AC-1 | `tests/test_checkout.py::test_ST_3_3_AC1_at_start_checkout` |
| ST-3.3 | AC-2 | `tests/test_checkout.py::test_ST_3_3_AC2_repeated_checkout` |
| ST-3.3 | AC-3 | `tests/test_concurrency.py::test_ST_3_3_AC3_physical_last_item_race` |
| ST-3.3 | AC-4 | `tests/test_checkout.py::test_ST_3_3_AC4_pickup_window` |
| ST-3.4 | AC-1 | `tests/test_return.py::test_ST_3_4_AC1_return_overdue_and_preserve_quota` |
| ST-3.4 | AC-2 | `tests/test_return.py::test_ST_3_4_AC2_repeat_return`<br>`tests/test_concurrency.py::test_concurrent_repeated_transition_only_counts_once` |
| ST-3.4 | AC-3 | `tests/test_return.py::test_ST_3_4_AC3_wrong_state_or_role`<br>`tests/test_audit.py::test_NFR05_audit_failure_rolls_back_business` |
| ST-3.4 | AC-4 | `tests/test_persistence.py::test_ST_3_4_AC4_new_process_preserves_reservation` |

## NFR 映射

| NFR | 验证入口 | 证据 |
|---|---|---|
| NFR-01 | tests/test_concurrency.py、tests/test_inventory_invariants.py | concurrency_*_round_*.json、pytest-results.xml |
| NFR-02 | tests/test_auth.py、test_permissions.py、test_csrf.py、test_catalog.py | pytest-results.xml |
| NFR-03 | tests/performance/benchmark.py | performance/summary.json、requests.csv |
| NFR-04 | scripts/verify_startup.py、tests/test_persistence.py | startup-http.json、clean-install.json、persistence.json |
| NFR-05 | tests/test_traceability.py、test_audit.py 及逐故事测试 | pytest-results.xml、coverage.json；人工验收另行完成 |
