# Four-Judge Cross-Vendor Blind Semantic Audit Fusion (`split1_dev_diag`, N = 22)

## 1. Judge Summary (`kimi_prescreen_v1` verbatim prompt)

| Judge | Model ID | Any Defect | High Defect | Review Only | Clean |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `kimi` | `moonshot/kimi-k3.1-pro` | 15/22 | 15/22 | 0/22 | 7/22 |
| `qwen` | `qwen4-max` | 9/22 | 8/22 | 5/22 | 8/22 |
| `chatgpt` | `chatgpt/6.2sol` | 15/22 | 14/22 | 3/22 | 4/22 |
| `gemini` | `gemini/neon` | 20/22 | 17/22 | 1/22 | 1/22 |

## 2. Pairwise Inter-Judge Agreement (N = 22)

| Pair | Any-Defect Agree | Any-Defect $\kappa$ | High-Defect Agree | High-Defect $\kappa$ |
| :--- | :---: | :---: | :---: | :---: |
| `kimi_vs_qwen` | 14/22 (63.6%) | **0.3178** | 13/22 (59.1%) | **0.2556** |
| `kimi_vs_chatgpt` | 20/22 (90.9%) | **0.7905** | 21/22 (95.5%) | **0.8991** |
| `kimi_vs_gemini` | 17/22 (77.3%) | **0.3529** | 18/22 (81.8%) | **0.5464** |
| `qwen_vs_chatgpt` | 14/22 (63.6%) | **0.3178** | 14/22 (63.6%) | **0.3231** |
| `qwen_vs_gemini` | 11/22 (50.0%) | **0.1295** | 13/22 (59.1%) | **0.2878** |
| `chatgpt_vs_gemini` | 17/22 (77.3%) | **0.3529** | 17/22 (77.3%) | **0.4660** |

## 3. Stratified Validation Against Blind Strata

| Stratum | N | ChatGPT Any/High | Gemini Any/High | Ext Both Any/High | Ext Either Any/High |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `consensus_both_high_h3` | 7 | 7/7 | 7/7 | **7/7** | 7/7 |
| `disagree_kimi_only_high` | 8 | 7/7 | 8/7 | **7/6** | 8/8 |
| `disagree_qwen_only_high` | 1 | 0/0 | 1/1 | **0/0** | 1/1 |
| `both_clean_miss_probe` | 6 | 1/0 | 4/2 | **1/0** | 4/2 |

## 4. Per-Case Unblinded 4-Judge Matrix

| Case | Stratum | Model / Sample | Rem | Ent/Rel F1 | Kimi | Qwen | ChatGPT `6.2sol` | Gemini `neon` | Votes (D/H) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `CASE_001` | `consensus_both_high_h3` | `hy4` / `dev_src04_065` | 1 | 0.45/0.17 | **HIGH** (6H/6D) | **HIGH** (7H/8D) | **HIGH** (8H/8D) | **HIGH** (7H/7D) | 4/4 D, 4/4 H |
| `CASE_002` | `consensus_both_high_h3` | `hy4` / `dev_src04_007` | 2 | 0.70/0.54 | **HIGH** (2H/2D) | **HIGH** (4H/5D) | **HIGH** (2H/2D) | **HIGH** (2H/2D) | 4/4 D, 4/4 H |
| `CASE_003` | `consensus_both_high_h3` | `hy4` / `dev_src04_084` | 1 | 0.34/0.25 | **HIGH** (2H/2D) | **HIGH** (1H/2D) | **HIGH** (3H/3D) | **HIGH** (3H/3D) | 4/4 D, 4/4 H |
| `CASE_004` | `consensus_both_high_h3` | `dashscope/deepseek-v4.1-flash` / `dev_src04_018` | 1 | 0.56/0.26 | **HIGH** (2H/2D) | **HIGH** (1H/3D) | **HIGH** (3H/4D) | **HIGH** (2H/4D) | 4/4 D, 4/4 H |
| `CASE_005` | `consensus_both_high_h3` | `MiniMax-M3.1-Flash` / `dev_src04_011` | 2 | 0.76/0.27 | **HIGH** (1H/1D) | **HIGH** (1H/1D) | **HIGH** (2H/2D) | **HIGH** (2H/3D) | 4/4 D, 4/4 H |
| `CASE_006` | `consensus_both_high_h3` | `zhipu/glm-5.4` / `dev_src04_076` | 3 | 0.77/0.62 | **HIGH** (1H/1D) | **HIGH** (1H/1D) | **HIGH** (1H/1D) | **HIGH** (3H/3D) | 4/4 D, 4/4 H |
| `CASE_007` | `consensus_both_high_h3` | `qwen4-max` / `dev_src04_083` | 1 | 0.46/0.28 | **HIGH** (1H/1D) | **HIGH** (2H/2D) | **HIGH** (2H/2D) | **HIGH** (1H/1D) | 4/4 D, 4/4 H |
| `CASE_008` | `disagree_kimi_only_high` | `zhipu/glm-5.4` / `dev_src04_059` | 3 | 0.98/0.91 | **HIGH** (3H/3D) | clean | **HIGH** (7H/7D) | **HIGH** (3H/3D) | 3/4 D, 3/4 H |
| `CASE_009` | `disagree_kimi_only_high` | `dashscope/deepseek-v4.1-flash` / `dev_src04_067` | 1 | 0.41/0.22 | **HIGH** (2H/2D) | review (2R) | **HIGH** (3H/3D) | **HIGH** (3H/3D) | 3/4 D, 3/4 H |
| `CASE_010` | `disagree_kimi_only_high` | `dashscope/deepseek-v4.1-flash` / `dev_src04_074` | 1 | 0.51/0.32 | **HIGH** (2H/4D) | clean | **HIGH** (4H/4D) | **HIGH** (2H/4D) | 3/4 D, 3/4 H |
| `CASE_011` | `disagree_kimi_only_high` | `dashscope/deepseek-v4.1-flash` / `dev_src05_090` | 2 | 0.54/0.30 | **HIGH** (2H/2D) | DEF (1D) | **HIGH** (3H/3D) | **HIGH** (2H/3D) | 4/4 D, 3/4 H |
| `CASE_012` | `disagree_kimi_only_high` | `dashscope/deepseek-v4.1-flash` / `dev_src04_083` | 2 | 0.24/0.10 | **HIGH** (1H/1D) | review (1R) | review (2R) | **HIGH** (1H/1D) | 2/4 D, 2/4 H |
| `CASE_013` | `disagree_kimi_only_high` | `qwen4-max` / `dev_src04_084` | 2 | 0.28/0.11 | **HIGH** (1H/1D) | review (1R) | **HIGH** (2H/2D) | **HIGH** (1H/1D) | 3/4 D, 3/4 H |
| `CASE_014` | `disagree_kimi_only_high` | `hy4` / `dev_src04_083` | 1 | 0.31/0.16 | **HIGH** (1H/1D) | review (1R) | **HIGH** (1H/1D) | **HIGH** (1H/2D) | 3/4 D, 3/4 H |
| `CASE_015` | `disagree_kimi_only_high` | `hy4` / `dev_src05_090` | 1 | 0.37/0.21 | **HIGH** (1H/1D) | review (3R) | **HIGH** (2H/2D) | DEF (2D) | 3/4 D, 2/4 H |
| `CASE_016` | `disagree_qwen_only_high` | `qwen4-max` / `dev_src04_035` | 2 | 0.23/0.20 | clean | **HIGH** (1H/1D) | review (4R) | **HIGH** (1H/1D) | 2/4 D, 2/4 H |
| `CASE_017` | `both_clean_miss_probe` | `moonshot/kimi-k3.1-pro` / `dev_src04_010` | 1 | 0.38/0.02 | clean | clean | clean | DEF (1D) | 1/4 D, 0/4 H |
| `CASE_018` | `both_clean_miss_probe` | `MiniMax-M3.1-Flash` / `dev_src04_010` | 1 | 0.56/0.03 | clean | clean | review (1R) | review (1R) | 0/4 D, 0/4 H |
| `CASE_019` | `both_clean_miss_probe` | `dashscope/deepseek-v4.1-flash` / `dev_src04_010` | 1 | 0.56/0.05 | clean | clean | DEF (1D) | DEF (1D) | 2/4 D, 0/4 H |
| `CASE_020` | `both_clean_miss_probe` | `doubao-seed-2.1-pro` / `dev_src05_090` | 1 | 0.34/0.10 | clean | clean | clean | clean | 0/4 D, 0/4 H |
| `CASE_021` | `both_clean_miss_probe` | `MiniMax-M3.1-Flash` / `dev_src04_005` | 1 | 0.49/0.11 | clean | clean | clean | **HIGH** (2H/3D) | 1/4 D, 1/4 H |
| `CASE_022` | `both_clean_miss_probe` | `moonshot/kimi-k3.1-pro` / `dev_src04_003` | 2 | 0.50/0.12 | clean | clean | clean | **HIGH** (1H/2D) | 1/4 D, 1/4 H |

## 5. Verified H3-Eligible Pool (`remaining_budget >= 1`)

- **Strict (Both External Judges High Defect)**: **13** cases
- **Broad (Both External Judges Any Defect)**: **15** cases

- `CASE_001` (`hy4::dev_src04_065`, stratum=`consensus_both_high_h3`, rem=1, votes=4/4): ChatGPT=['relation::missing_control_flow_succession', 'constraint::unbound_multi_branch_conditions', 'element::missing_shared_attribute_assignment', 'constraint::unbound_second_conditional_guard', 'element::stubbed_named_loop', 'element::stubbed_sequential_while_loop', 'element::stubbed_unconditional_until_loop', 'element::missing_for_loop_iteration_semantics'] | Gemini=['relation::missing_control_flow_successions', 'element::missing_attribute_assignment_actions', 'constraint::uncoupled_multi_branch_conditional_guards', 'constraint::uncoupled_conditional_guard', 'element::stubbed_while_until_loop', 'element::stubbed_while_and_until_loops', 'element::stubbed_for_loop_iteration']
- `CASE_002` (`hy4::dev_src04_007`, stratum=`consensus_both_high_h3`, rem=2, votes=4/4): ChatGPT=['relation::incorrect_general_connection_end_multiplicities', 'relation::incorrect_specialized_connection_end_multiplicities'] | Gemini=['relation::connection_end_multiplicities_offloaded_to_proxy_items', 'relation::specialized_end_multiplicity_not_restricted']
- `CASE_003` (`hy4::dev_src04_084`, stratum=`consensus_both_high_h3`, rem=1, votes=4/4): ChatGPT=['element::workflow_termination_behavior_missing', 'element::processor_termination_behavior_missing', 'relation::termination_target_binding_missing'] | Gemini=['element::stubbed_workflow_termination_action', 'element::stubbed_processor_termination_action', 'relation::unbound_input_parameter']
- `CASE_004` (`dashscope/deepseek-v4.1-flash::dev_src04_018`, stratum=`consensus_both_high_h3`, rem=1, votes=4/4): ChatGPT=['element::missing_vehicle_instance', 'constraint::missing_bolt_position_constraints', 'relation::missing_bolt_frame_association', 'constraint::unbound_bolt_cardinality'] | Gemini=['constraint::uncoupled_and_unformalized_bolt_pattern_transforms', 'relation::unlinked_coordinate_frames_and_geometry', 'element::missing_vehicle_instantiation', 'constraint::conflicting_angular_spacing_rule']
- `CASE_005` (`MiniMax-M3.1-Flash::dev_src04_011`, stratum=`consensus_both_high_h3`, rem=2, votes=4/4): ChatGPT=['relation::missing_joint_multi_causation', 'relation::missing_direct_causation_semantics'] | Gemini=['relation::split_multicausation_relationship', 'relation::missing_causation_semantics', 'element::wrong_occurrence_kind']
- `CASE_006` (`zhipu/glm-5.4::dev_src04_076`, stratum=`consensus_both_high_h3`, rem=3, votes=4/4): ChatGPT=['constraint::aggregate_constraint_wrong_scope'] | Gemini=['constraint::misscoped_aggregate_multiplicity', 'constraint::subsetting_instead_of_redefinition', 'constraint::subsetting_instead_of_redefinition']
- `CASE_007` (`qwen4-max::dev_src04_083`, stratum=`consensus_both_high_h3`, rem=1, votes=4/4): ChatGPT=['element::missing_termination_action', 'relation::incorrect_parallel_branch_convergence'] | Gemini=['element::missing_terminate_action_semantics']
- `CASE_008` (`zhipu/glm-5.4::dev_src04_059`, stratum=`disagree_kimi_only_high`, rem=3, votes=3/4): ChatGPT=['element::missing_snapshot_semantics', 'element::missing_timeslice_semantics', 'element::missing_snapshot_semantics', 'element::missing_timeslice_semantics', 'element::missing_snapshot_semantics', 'element::missing_timeslice_semantics', 'element::missing_snapshot_semantics'] | Gemini=['element::wrong_occurrence_portion_kind', 'element::wrong_occurrence_portion_kind', 'element::wrong_occurrence_portion_kind']
- `CASE_009` (`dashscope/deepseek-v4.1-flash::dev_src04_067`, stratum=`disagree_kimi_only_high`, rem=1, votes=3/4): ChatGPT=['constraint::unformalized_maximization_objective', 'relation::missing_candidate_evaluation_binding', 'relation::hardcoded_selection_result'] | Gemini=['element::wrong_element_kind_objective', 'constraint::unformalized_maximization_constraint', 'relation::unbound_evaluation_pipeline']
- `CASE_010` (`dashscope/deepseek-v4.1-flash::dev_src04_074`, stratum=`disagree_kimi_only_high`, rem=1, votes=3/4): ChatGPT=['constraint::unasserted_clock_constraint', 'relation::unbound_output_item', 'relation::unbound_lifecycle_boundary_snapshots', 'relation::unbound_intermediate_boundary_snapshots'] | Gemini=['constraint::unasserted_current_time_constraint', 'relation::uncoupled_output_item_and_port', 'relation::unbound_boundary_snapshots_and_missing_temporal_ordering', 'element::dimensionless_duration_and_time_type_mismatch']
- `CASE_011` (`dashscope/deepseek-v4.1-flash::dev_src05_090`, stratum=`disagree_kimi_only_high`, rem=2, votes=4/4): ChatGPT=['relation::missing_constituent_identity_binding', 'relation::missing_cross_enterprise_constituent_binding', 'constraint::unformalized_ownership_classification_rule'] | Gemini=['relation::unlinked_constituent_systems', 'element::wrong_ownership_kind_composite_part', 'constraint::uncoupled_flags_and_doc_only_requirements']
- `CASE_013` (`qwen4-max::dev_src04_084`, stratum=`disagree_kimi_only_high`, rem=2, votes=3/4): ChatGPT=['element::stubbed_workflow_termination', 'element::stubbed_processor_termination'] | Gemini=['element::stubbed_terminate_actions']
- `CASE_014` (`hy4::dev_src04_083`, stratum=`disagree_kimi_only_high`, rem=1, votes=3/4): ChatGPT=['relation::incorrect_termination_target'] | Gemini=['element::terminate_wrong_enclosing_scope', 'element::extraneous_initial_action']
- `CASE_015` (`hy4::dev_src05_090`, stratum=`disagree_kimi_only_high`, rem=1, votes=3/4): ChatGPT=['relation::unbound_constituent_collection', 'constraint::unenforced_ownership_classification_rule'] | Gemini=['relation::unlinked_constituent_systems_feature', 'relation::unlinked_hosted_systems_feature']
- `CASE_019` (`dashscope/deepseek-v4.1-flash::dev_src04_010`, stratum=`both_clean_miss_probe`, rem=1, votes=2/4): ChatGPT=['relation::incorrect_metadata_attachment'] | Gemini=['relation::misattached_metadata_annotation']
