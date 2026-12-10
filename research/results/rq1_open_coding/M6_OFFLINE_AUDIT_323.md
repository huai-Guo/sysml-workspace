# M6 Evidence-Grounded Obligation Offline Audit (323 Valid `vanilla_gcr` Outputs, `split1_dev_diag`)

## 1. Overall Trigger & Determinability Summary

- **Valid outputs audited**: `323` (Pilot `0.63.1` `semantic_model` available: `323`)
- **Total extracted obligations**: `402` (`covered=295`, `missing=40`, `unverifiable=67`)
- **Determinability rate** (`(covered + missing) / total`): **`83.3%`** (`335 / 402`)
- **Outputs with >=1 extracted obligation**: `160 / 323` (`49.5%`)
- **Outputs with >=1 determinable obligation**: `129 / 323` (`39.9%`)
- **Trigger rate (`missing >= 1`)**: **`24 / 323` (`7.4%`)** across **`12`** distinct requirements
- **Unconnected port inspection notes**: `430` (all `status="unverifiable"`, **`0` triggered as `missing`**)

## 2. Breakdown by Obligation Code

| Code | Total | Covered | Missing | Unverifiable | Determinability | Triggered Outputs |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `connection_end_multiplicity_offloaded` | 10 | 8 | 2 | 0 | 100.0% | 1 |
| `event_occurrence_degraded_to_occurrence` | 4 | 3 | 1 | 0 | 100.0% | 1 |
| `explicit_connection_or_flow` | 125 | 63 | 0 | 62 | 50.4% | 0 |
| `explicit_state_transition` | 21 | 16 | 0 | 5 | 76.2% | 0 |
| `missing_terminate_action` | 8 | 4 | 4 | 0 | 100.0% | 4 |
| `nested_aggregate_multiplicity_conflict` | 6 | 5 | 1 | 0 | 100.0% | 1 |
| `port_missing_direction` | 43 | 42 | 1 | 0 | 100.0% | 1 |
| `requirement_group_missing_require` | 4 | 0 | 4 | 0 | 100.0% | 4 |
| `requirement_unformalized` | 6 | 6 | 0 | 0 | 100.0% | 0 |
| `split_multicausation_connection` | 10 | 9 | 1 | 0 | 100.0% | 1 |
| `state_machine_no_transitions` | 15 | 15 | 0 | 0 | 100.0% | 0 |
| `stubbed_control_flow_action` | 2 | 1 | 1 | 0 | 100.0% | 1 |
| `temporal_portion_degraded_to_occurrence` | 55 | 48 | 7 | 0 | 100.0% | 1 |
| `terminate_wrong_enclosing_scope` | 2 | 0 | 2 | 0 | 100.0% | 2 |
| `unasserted_part_constraint` | 81 | 67 | 14 | 0 | 100.0% | 6 |
| `unattached_package_metadata` | 10 | 8 | 2 | 0 | 100.0% | 2 |

## 3. Breakdown by Model

| Model | Valid | Triggered | Trigger Rate | Covered | Missing | Unverifiable |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `MiniMax-M3.1-Flash` | 27 | 1 | 3.7% | 17 | 2 | 7 |
| `dashscope/deepseek-v4.1-flash` | 54 | 6 | 11.1% | 43 | 6 | 13 |
| `doubao-seed-2.1-pro` | 24 | 1 | 4.2% | 25 | 1 | 3 |
| `hy4` | 49 | 9 | 18.4% | 32 | 17 | 9 |
| `moonshot/kimi-k3.1-pro` | 64 | 1 | 1.6% | 70 | 1 | 18 |
| `qwen4-max` | 62 | 4 | 6.5% | 87 | 5 | 10 |
| `zhipu/glm-5.4` | 43 | 2 | 4.7% | 21 | 8 | 7 |

## 4. Bucket A — Triggered (`missing >= 1`) Sample Cases for False-Positive Audit

### A1. `hy4` / `dev_src05_092` (`port_missing_direction`, Ent-F1=0.4985, Rel-F1=0.3362)
- **Target**: `ForceInputPort, ForceOutputPort`
- **Audit message**: Requirement requests directional transfer ports, and `port def` block(s) (ForceInputPort, ForceOutputPort) declare features without explicit `in`/`out`/`inout` directions or conjugated `~` port usages.
- **Observed Pilot relations (preview)**: `ConnectionUsage: LawnMowerSpecification::Engine::piston.LawnMowerSpecification::Piston::outputForcePort -> LawnMowerSpecification::Engine::connectingRod.LawnMowerSpecification::ConnectingRod::inputForcePort [pistonToConnectingRod]; ConnectionUsage: LawnMowerSpecification::Engine::connectingRod.LawnMowerSpecification::ConnectingRod::outputForcePort -> LawnMowerSpecification::Engine::crankshaft.LawnMowerSpecification::Crankshaft::inputForcePort [connectingRodToCrankshaft]; ConnectionUsage: LawnMowerSpecification::Engine::crankshaft.LawnMowerSpecification::Crankshaft::outputForcePort -> LawnMowerSpecification::Engine::crankshaftBearing.LawnMowerSpecification::CrankshaftBearing::inputForcePort [crankshaftToBearing]; ConnectionUsage: LawnMowerSpecification::Engine::crankshaftBearing.LawnMowerSpecification::CrankshaftBearing::outputForcePort -> LawnMowerSpecification::Engine::engineBlock.LawnMowerSpecification::EngineBlock::inputForcePort [bearingToBlock]`

## 5. Bucket B — Untriggered (`0 missing`) Sample Cases for Miss-Rate Audit

### B1. `MiniMax-M3.1-Flash` / `dev_src04_080` (`low_entity_f1_untriggered`, Ent-F1=0.0, Rel-F1=0.0)
- **Summary**: `total=2`, `covered=0`, `missing=0`, `unverifiable=2`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_connection_or_flow] axle -> wheel hub` -> Cannot reliably locate both endpoints (`axle` resolved=False, `wheel hub` resolved=False) in Pilot semantic_model.
- **Unverifiable**: `[explicit_connection_or_flow] axle mount port <-> wheel hub port` -> Cannot reliably locate both endpoints (`axle mount port` resolved=False, `wheel hub port` resolved=False) in Pilot semantic_model.

### B2. `MiniMax-M3.1-Flash` / `dev_src04_055` (`low_entity_f1_untriggered`, Ent-F1=0.0, Rel-F1=0.0)
- **Summary**: `total=0`, `covered=0`, `missing=0`, `unverifiable=0`, `unconnected_port_notes=0`

### B3. `dashscope/deepseek-v4.1-flash` / `dev_src04_086` (`low_entity_f1_untriggered`, Ent-F1=0.0014, Rel-F1=0.0)
- **Summary**: `total=0`, `covered=0`, `missing=0`, `unverifiable=0`, `unconnected_port_notes=4`

### B4. `zhipu/glm-5.4` / `dev_src04_004` (`low_entity_f1_untriggered`, Ent-F1=0.0034, Rel-F1=0.0)
- **Summary**: `total=0`, `covered=0`, `missing=0`, `unverifiable=0`, `unconnected_port_notes=0`

### B5. `MiniMax-M3.1-Flash` / `dev_src04_071` (`low_entity_f1_untriggered`, Ent-F1=0.0408, Rel-F1=0.0)
- **Summary**: `total=0`, `covered=0`, `missing=0`, `unverifiable=0`, `unconnected_port_notes=0`

### B6. `MiniMax-M3.1-Flash` / `dev_src04_050` (`low_entity_f1_untriggered`, Ent-F1=0.0754, Rel-F1=0.0)
- **Summary**: `total=1`, `covered=0`, `missing=0`, `unverifiable=1`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_state_transition] action A1 -> action A2 [trigger: x equals 0]` -> Cannot reliably locate both states (`action A1` resolved=True, `action A2` resolved=False) in Pilot semantic_model.

### B7. `qwen4-max` / `dev_src04_011` (`high_unverifiable_untriggered`, Ent-F1=0.36, Rel-F1=0.1656)
- **Summary**: `total=5`, `covered=2`, `missing=0`, `unverifiable=3`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_connection_or_flow] subsystem battery faults <-> device malfunction` -> Cannot reliably locate both endpoints (`subsystem battery faults` resolved=False, `device malfunction` resolved=False) in Pilot semantic_model.
- **Unverifiable**: `[explicit_connection_or_flow] subsystem battery faults <-> patient impact` -> Cannot reliably locate both endpoints (`subsystem battery faults` resolved=False, `patient impact` resolved=False) in Pilot semantic_model.
- **Covered**: `[event_occurrence_degraded_to_occurrence] EventOccurrenceUsage` -> Model includes 4 formal `event occurrence` usage(s).

### B8. `dashscope/deepseek-v4.1-flash` / `dev_src04_041` (`high_unverifiable_untriggered`, Ent-F1=0.8031, Rel-F1=0.6087)
- **Summary**: `total=3`, `covered=0`, `missing=0`, `unverifiable=3`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_connection_or_flow] logical component of l <-> local assembly element` -> Cannot reliably locate both endpoints (`logical component of l` resolved=False, `local assembly element` resolved=False) in Pilot semantic_model.
- **Unverifiable**: `[explicit_connection_or_flow] Logical_to_Physical connecting a logical endpoint Logical -> physical endpoint Physical` -> Cannot reliably locate both endpoints (`Logical_to_Physical connecting a logical endpoint Logical` resolved=False, `physical endpoint Physical` resolved=True) in Pilot semantic_model.

### B9. `dashscope/deepseek-v4.1-flash` / `dev_src04_081` (`high_unverifiable_untriggered`, Ent-F1=0.4777, Rel-F1=0.1451)
- **Summary**: `total=3`, `covered=1`, `missing=0`, `unverifiable=2`, `unconnected_port_notes=2`
- **Unverifiable**: `[explicit_connection_or_flow] left and right axle ports <-> wheel hubs` -> Cannot reliably locate both endpoints (`left and right axle ports` resolved=False, `wheel hubs` resolved=False) in Pilot semantic_model.
- **Unverifiable**: `[explicit_state_transition] front-left at t0 -> front-right at t1` -> Cannot reliably locate both states (`front-left at t0` resolved=False, `front-right at t1` resolved=False) in Pilot semantic_model.
- **Covered**: `[port_missing_direction] DrivePort, DriveInputPort, DriveOutputPort, MountingPort` -> Directional port features (`in`/`out`/`inout` or conjugation `~`) are declared.

### B10. `moonshot/kimi-k3.1-pro` / `dev_src04_046` (`high_unverifiable_untriggered`, Ent-F1=0.8421, Rel-F1=0.6732)
- **Summary**: `total=2`, `covered=0`, `missing=0`, `unverifiable=2`, `unconnected_port_notes=4`
- **Unverifiable**: `[explicit_connection_or_flow] endpoints p3 <-> p` -> Cannot reliably locate both endpoints (`endpoints p3` resolved=False, `p` resolved=True) in Pilot semantic_model.
- **Unverifiable**: `[explicit_connection_or_flow] p4 <-> p` -> Cannot reliably locate both endpoints (`p4` resolved=False, `p` resolved=True) in Pilot semantic_model.

### B11. `hy4` / `dev_src04_029` (`high_unverifiable_untriggered`, Ent-F1=0.4118, Rel-F1=0.3333)
- **Summary**: `total=1`, `covered=0`, `missing=0`, `unverifiable=1`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_connection_or_flow] explanation field <-> engineTradeOffAnalysis element` -> Cannot reliably locate both endpoints (`explanation field` resolved=False, `engineTradeOffAnalysis element` resolved=False) in Pilot semantic_model.

### B12. `hy4` / `dev_src04_082` (`high_unverifiable_untriggered`, Ent-F1=0.486, Rel-F1=0.227)
- **Summary**: `total=3`, `covered=2`, `missing=0`, `unverifiable=1`, `unconnected_port_notes=0`
- **Unverifiable**: `[explicit_connection_or_flow] left and right axle ports <-> wheel hubs` -> Cannot reliably locate both endpoints (`left and right axle ports` resolved=False, `wheel hubs` resolved=True) in Pilot semantic_model.
- **Covered**: `[explicit_connection_or_flow] axle port -> hub port` -> Verified connection/flow `axle port -> hub port` via pilot_relation (FlowUsage).

## 6. Bucket C — Legitimate Equivalent Variants Recognized as `covered`

### C1. `zhipu/glm-5.4` / `dev_src04_010` (`pilot_connector_definition_ends`, Ent-F1=0.4762)
- **Requirement sentence**: Define four component types—two causal entities and two affected entities—and a four-way multi-causation connection linking two cause ends to two effect ends.
- **Target**: `cause ends <-> effect ends`
- **Witness**: `{"witness_type": "pilot_connector_definition_ends", "definition_id": "e21", "definition_kind": "ConnectionDefinition", "definition_name": "MultiCausation", "is_flow_capable": false}`

### C2. `dashscope/deepseek-v4.1-flash` / `dev_src04_013` (`pilot_relation`, Ent-F1=0.5673)
- **Requirement sentence**: Connect the user command port to the flashlight via an interface carrying the command flow.
- **Target**: `user command port <-> flashlight`
- **Witness**: `{"witness_type": "pilot_relation", "relation_id": "r46", "relation_kind": "InterfaceUsage", "relation_name": "commandInterface", "payload": null, "is_flow_capable": false, "direction_matched": "forward"}`

### C3. `dashscope/deepseek-v4.1-flash` / `dev_src04_082` (`pilot_relation`, Ent-F1=0.576)
- **Requirement sentence**: Directional ports carry drive and mounting torques, while a mounting interface routes transferred torque from an axle port to a hub port.
- **Target**: `axle port -> hub port`
- **Witness**: `{"witness_type": "pilot_relation", "relation_id": "r50", "relation_kind": "FlowUsage", "relation_name": null, "payload": null, "is_flow_capable": true, "direction_matched": "forward"}`

### C4. `dashscope/deepseek-v4.1-flash` / `dev_src05_088` (`pilot_relation`, Ent-F1=0.736)
- **Requirement sentence**: This logical interface specification defines standardized power and command ports, exchangeable payloads, and slot interfaces connecting a spacecraft hull to modular equipment.
- **Target**: `spacecraft hull <-> modular equipment`
- **Witness**: `{"witness_type": "pilot_relation", "relation_id": "r126", "relation_kind": "InterfaceUsage", "relation_name": "highSlotInterface", "payload": null, "is_flow_capable": true, "direction_matched": "forward"}`

### C5. `dashscope/deepseek-v4.1-flash` / `dev_src04_064` (`pilot_transition`, Ent-F1=0.7945)
- **Requirement sentence**: S1 transitions to S2 when triggered by signal s of Sig while performing action D, and another transition moves from S1 on the same trigger and action to S2.S3.
- **Target**: `S1 -> S2 [trigger: the same trigger and action]`
- **Witness**: `{"witness_type": "pilot_transition", "relation_id": "r39", "relation_kind": "TransitionUsage", "label": "s : Sig / action D", "source": "HierarchicalConcurrentStateMachines::S::S1", "target": "HierarchicalConcurrentStateMachines::S::S2"}`

### C6. `moonshot/kimi-k3.1-pro` / `dev_src05_094` (`pilot_transition`, Ent-F1=0.8519)
- **Requirement sentence**: Receiving the vehicle start signal triggers a transition from ready to the running state.
- **Target**: `ready -> running`
- **Witness**: `{"witness_type": "pilot_transition", "relation_id": "r14", "relation_kind": "TransitionUsage", "label": "readyStartSignal : VehicleStartSignal", "source": "StopwatchControllerSpecification::StopwatchControllerStateMachine::ready", "target": "StopwatchControllerSpecification::StopwatchControllerStateMachine::running"}`

### C7. `qwen4-max` / `dev_src04_043` (`pilot_transition`, Ent-F1=0.7511)
- **Requirement sentence**: Receiving an Incr trigger causes a transition to the increment state, which executes an assignment adding one to count and returns to wait.
- **Target**: `increment -> wait`
- **Witness**: `{"witness_type": "pilot_transition", "relation_id": "r78", "relation_kind": "TransitionUsage", "label": "incrementDone", "source": "AssignmentTest::Counting::increment", "target": "AssignmentTest::Counting::wait"}`
