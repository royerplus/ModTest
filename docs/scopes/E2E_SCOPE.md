# Scope Decomposition — E2E Testing Track (`sub_orch_e2e_r4`, Feature F24)

## Rationale & Execution Topology
Adopted from proven `sub_orch_e2e_track_gen3/SCOPE.md`, executing from checkpoint commit `bb8b6ce`. Each sub-milestone has strictly disjoint exclusive file ownership and is delegated to a nested `teamwork_preview_sub_orchestrator` so Tiers 1–4 run in parallel after E2E-1 passes Gate, keeping spawn counts well below 20.

```text
Checkpoint bb8b6ce (TEST_INFRA.md + WIP unverified tests/e2e/harness/*.ts)
       │
       ▼
  [ E2E-1 ]  tests/e2e/harness/**
  (Audit, typecheck, fix & verify opaque-box Bedrock 1.26.60.5 driver,
   pack/schema/.mcaddon inspector, contract loader & SPD v4.0.3 oracles)
       │  (Notify Parent on Gate PASS for git commit)
       ├───────────────────┬───────────────────┬───────────────────┐
       ▼                   ▼                   ▼                   ▼
  [ E2E-2A ]          [ E2E-2B ]          [ E2E-2C ]          [ E2E-2D ]
tests/e2e/tier1/**  tests/e2e/tier2/**  tests/e2e/tier3/**  tests/e2e/tier4/**
(≥115 tests,        (≥115 tests,        (≥25 pairwise       (≥12 full E2E
 ≥5/feat F01-F23)    ≥5/feat F01-F23)    combinations)       playthroughs)
       │                   │                   │                   │
       └───────────────────┴───────────────────┴───────────────────┘
       │  (Notify Parent as each passes Gate for git commit)
       ▼
  [ Track-Wide Verification Wave (2R + 2C + 1A Intermediate Track Audit) ]
       │
       ▼
  Publish /home/antigravity/royerplus/ModTest/TEST_READY.md + Hard handoff.md
```

## Sub-Milestone Specifications & Strict Disjoint File Ownership

### 1. `E2E-1`: Opaque-Box Test Harness (`sub_orch_e2e_r4_harness`)
- **State Folder**: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_r4/e2e_1_harness`
- **Exclusive Owned Files**: `tests/e2e/harness/**` (pure library `.ts` modules ONLY — ZERO `*.test.ts` files inside `harness/`)
- **Required Files**:
  - `tests/e2e/harness/bedrock-runtime-driver.ts`
  - `tests/e2e/harness/pack-inspector.ts`
  - `tests/e2e/harness/contract-loader.ts`
  - `tests/e2e/harness/index.ts`
- **Baseline & Iteration 1 Reuse**:
  - Commit `bb8b6ce` contains WIP versions of all 4 files (syntax-checked only, UNVERIFIED, NOT typechecked).
  - Iteration 1 reuses the 3 completed Gen1 Explorer handoffs:
    - `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_track/e2e_1_harness/iter1/explorer_1/handoff.md`
    - `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_track/e2e_1_harness/iter1/explorer_2/handoff.md`
    - `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_track/e2e_1_harness/iter1/explorer_3/handoff.md`
  - Worker must audit, typecheck (`tsc --noEmit` via ephemeral `/tmp` tsconfig, zero repo pollution), fix all gaps/bugs/type errors against all 3 Explorer handoffs AND the actual public export surface of `packages/shared/src/**` (now present in `bb8b6ce` — zero static imports of `packages/**`, pure dynamic loading!), verify ZERO `node_modules` dependency, verify runtime behavior with ephemeral `/tmp` Bun probes (cleaned up before reporting), and pass 5-agent Verification Wave (2R + 2C + 1A labeled **intermediate track audit** naming `tests/e2e/harness/**`).

### 2. `E2E-2A`: Tier 1 Feature Coverage (`sub_orch_e2e_r4_tier1`)
- **State Folder**: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_r4/e2e_2a_tier1`
- **Exclusive Owned Files**: `tests/e2e/tier1/**`
- **Worker Role**: `teamwork_preview_test_writer`
- **Dependencies**: `E2E-1` Gate PASS
- **Target**: **≥5 isolated happy-path tests per feature across ALL 23 features `F01`–`F23` → ≥115 tests**, tagged `[FXX]`, across 5 files:
  - `tests/e2e/tier1/f01-f07-packs-assets-i18n.test.ts`
  - `tests/e2e/tier1/f08-f10-levelgen-fov-turns.test.ts`
  - `tests/e2e/tier1/f11-f13-classes-combat-bestiary.test.ts`
  - `tests/e2e/tier1/f14-f18-world-entities-vision-audio-cinematics.test.ts`
  - `tests/e2e/tier1/f19-f23-controls-ui-hud-runtime.test.ts`

### 3. `E2E-2B`: Tier 2 Boundary & Corner Cases (`sub_orch_e2e_r4_tier2`)
- **State Folder**: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_r4/e2e_2b_tier2`
- **Exclusive Owned Files**: `tests/e2e/tier2/**`
- **Worker Role**: `teamwork_preview_test_writer`
- **Dependencies**: `E2E-1` Gate PASS
- **Target**: **≥5 boundary/corner/negative tests per feature across ALL 23 features `F01`–`F23` → ≥115 tests**, tagged `[FXX]`, across 5 files:
  - `tests/e2e/tier2/f01-f07-pack-schema-boundaries.test.ts`
  - `tests/e2e/tier2/f08-f10-core-engine-boundaries.test.ts`
  - `tests/e2e/tier2/f11-f13-combat-mob-boundaries.test.ts`
  - `tests/e2e/tier2/f14-f18-bedrock-world-boundaries.test.ts`
  - `tests/e2e/tier2/f19-f23-input-ui-hud-boundaries.test.ts`

### 4. `E2E-2C`: Tier 3 Cross-Feature Pairwise Combinations (`sub_orch_e2e_r4_tier3`)
- **State Folder**: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_r4/e2e_2c_tier3`
- **Exclusive Owned Files**: `tests/e2e/tier3/**`
- **Worker Role**: `teamwork_preview_test_writer`
- **Dependencies**: `E2E-1` Gate PASS
- **Target**: **≥25 cross-feature pairwise combination tests** (`FXX × FYY` tagged) across 5 thematic files:
  - `tests/e2e/tier3/ui-lobby-locale-arena.test.ts`
  - `tests/e2e/tier3/movement-fov-combat-popups.test.ts`
  - `tests/e2e/tier3/vision-grass-stealth-items.test.ts`
  - `tests/e2e/tier3/chasm-stairs-cinematics-arenas.test.ts`
  - `tests/e2e/tier3/boss-quest-pack-integration.test.ts`

### 5. `E2E-2D`: Tier 4 Real-World Playthrough Scenarios (`sub_orch_e2e_r4_tier4`)
- **State Folder**: `/home/antigravity/royerplus/ModTest/.agents/teamwork/sub_orch_e2e_r4/e2e_2d_tier4`
- **Exclusive Owned Files**: `tests/e2e/tier4/**`
- **Worker Role**: `teamwork_preview_test_writer`
- **Dependencies**: `E2E-1` Gate PASS
- **Target**: **≥12 full end-to-end real-world playthrough scenarios** (`S01`–`S12`) across 3 files:
  - `tests/e2e/tier4/playthrough-all-6-classes.test.ts` (S01–S06)
  - `tests/e2e/tier4/playthrough-sewers-full-chapter.test.ts` (S07–S10)
  - `tests/e2e/tier4/playthrough-release-mcaddon.test.ts` (S11–S12)

### 6. Track-Wide Verification Wave & `TEST_READY.md` Publication
- Run at `sub_orch_e2e_r4` level strictly AFTER `E2E-2A`, `E2E-2B`, `E2E-2C`, and `E2E-2D` all pass Gate.
- 2 Reviewers + 2 Challengers + 1 Forensic Auditor (**intermediate track audit** on `TEST_INFRA.md`, `tests/e2e/**`, `TEST_READY.md`).
- Verifies ≥267 distinct executable tests, exact `[F01]`..`[F23]` coverage counts in Tier 1 & Tier 2, ≥25 Tier 3, ≥12 Tier 4, clean `bun test tests/e2e` discovery, deterministic `ContractNotReadyError` / genuine assertion failures on unbuilt targets, zero syntax/import/type crashes, zero `test.skip`/`test.todo`/tautologies/mocking, and zero ownership violations.
- Publish `/home/antigravity/royerplus/ModTest/TEST_READY.md` ONLY after Track-Wide Gate PASS.
