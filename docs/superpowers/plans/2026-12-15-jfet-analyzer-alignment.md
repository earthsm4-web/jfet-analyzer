# JFET Analyzer Design Alignment & Verification Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify the existing implementation satisfies the owner-approved short design, record any divergences explicitly, and re-confirm the evidence — without rewriting working code.

**Architecture:** The approved design (user-entered parameters, CLI+PNG, SI-inside units, `1e-9 A` tolerance, split failure contract, bisection+quadratic) already maps onto `src/units.py`, `src/jfet_model.py`, `src/self_bias.py`, `src/plots.py`, `src/cli.py`. This plan audits that mapping clause-by-clause, gates on the two known extensions (JSON output, marginal-saturation warning), then re-runs the full test suite and the V1–V4 verification cases.

**Tech Stack:** Python 3.12, matplotlib, pytest; PowerShell + git on Windows.

**Spec:** `docs/superpowers/specs/2026-12-15-jfet-analyzer-design.md`; owner decisions in `docs/ideas.md` §2.2 (decisions 1–7); contract details in `docs/design.md`.

## Global Constraints

- Do not modify the *Before AI* section of `docs/ideas.md` (owner-owned; still unfilled — flag, never fill).
- Do not change existing behaviour to force alignment; a mismatch is recorded and decided, not silently patched.
- No new dependencies; no Flask/ngspice/Playwright/GUI/MOSFET (3-hour scope lock).
- Every reported number comes from a real run in this session (AGENTS.md rule 1).
- JSON output and the marginal-saturation warning exist in code but were excluded by the approved short design — divergence is a decision gate (Task 2), not a unilateral removal.

## Review Focus

1. Spurious quadratic root (`IDSS·RS > |VP|`, J4 case) — solver must return the physical root only. → Task 1 audit + Task 3 rerun.
2. `VGS > 0` request — must exit 2 via model-limit, never return a current. → Task 3.
3. Ohmic result (`VDS < VGS − VP`) — must show WARNING + `model_valid=false` + exit 3, never look valid. → Task 3.
4. Invalid inputs (`VP ≥ 0`, `RS ≤ 0`, out-of-contract ranges) — exit 2 with message, no traceback. → Task 3.
5. Marginal-saturation threshold (margin = 0.500 V exactly) — boundary semantics must match the documented `< 0.5 V` rule if the extension is kept. → Task 2 gate, Task 3 rerun.

---

### Task 1: Clause-by-clause audit (design → code → test)

**Files:**
- Modify: none (read-only audit; findings go to Task 2)
- Test: `tests/` (existing suite referenced, not changed)

**Interfaces:**
- Consumes: approved spec decisions 1–6; `src/units.py`, `src/jfet_model.py`, `src/self_bias.py`, `src/plots.py`, `src/cli.py`
- Produces: mapping table (design clause → file:function → test name) recorded in the execution notes

- [ ] **Step 1:** For each decision 1–6, locate the implementing function and its pinning test (e.g. decision 6 → `self_bias.solve_q_point` + `test_spurious_quadratic_root_is_not_returned`).
- [ ] **Step 2:** Verify unit boundary: grep `src/` for `1e3` in arithmetic paths outside `units.py` (error-message display formatting is exempt); confirm CLI converts at entry only.
- [ ] **Step 3:** Verify failure split: invalid input raises `InvalidParameterError` (exit 2); ohmic sets `model_valid=False` (exit 3).
- [ ] **Step 4:** Record any clause with no code or no test as a finding for Task 2. Expected: clause coverage complete except the two known extensions.

### Task 2: Divergence gate (JSON output, marginal warning)

**Files:**
- Modify: `docs/ideas.md` §2.2 (record owner decision — review notes only, never §1)
- Test: none (documentation decision)

**Interfaces:**
- Consumes: Task 1 findings
- Produces: owner decision to *keep as documented extensions* or *schedule removal* for (i) `--json` in `src/cli.py`, (ii) marginal warning in `src/self_bias.py`

- [ ] **Step 1:** Present both divergences with evidence (design.md §4.4 documents JSON; decision D13 documents marginal < 0.5 V).
- [ ] **Step 2:** Record the owner's choice in §2.2. If "remove": stop this plan and write a follow-up removal plan with RED tests first — do not improvise here.
- [ ] **Step 3:** Commit the recorded decision.

### Task 3: Re-run full verification (evidence refresh)

**Files:**
- Modify: `docs/validation.md` §8 only if an observed value changed
- Test: `tests/` (full suite), CLI/demo scripts as black-box checks

**Interfaces:**
- Consumes: Task 2 decision (extensions kept or not — verification commands identical either way)
- Produces: fresh observed values for V1 (normal J4), V2 (cutoff/threshold/`IDSS=100 mA`), V3 (ohmic + four exit-2 cases), V4 sensitivity spot-checks

- [ ] **Step 1:** Run `.\.venv\Scripts\python -m pytest -q` — expected: all pass (75 at plan time).
- [ ] **Step 2:** Run V1/V2a/V3a–e commands from `docs/validation.md` §8; compare exit codes (0 / 2 / 3) and key values (`2.000 mA`, margin `0.500 V`, WARNING texts).
- [ ] **Step 3:** If every value matches §8, leave the file unchanged and note "re-confirmed, no drift"; else update the changed cells with the new observed values and mark which run produced them.
- [ ] **Step 4:** Confirm PNG artefacts exist without regenerating them — CLI deliverable is `outputs/transfer_curve.png` (opt-in via `--save-plot`); `outputs/transfer_model.png` and `outputs/self_bias.png` are demo-script artefacts.

### Task 4: Close-out

**Files:**
- Modify: `.superpowers/sdd/2026-12-15-jfet-analyzer/progress.md` (ledger, local only)

**Interfaces:**
- Consumes: Tasks 1–3 results
- Produces: final status summary + remaining owner actions

- [ ] **Step 1:** Append audit outcome, divergence decision, and verification results to the ledger.
- [ ] **Step 2:** Report: suite result, any drift found, and the two remaining owner items — fill *Before AI* in `docs/ideas.md`, and provide a GitHub repo URL if push is wanted.
- [ ] **Step 3:** Present finishing options (merge state / push / keep branch) — no push without a remote URL and credentials.

---

## Self-Review

- **Spec coverage:** decisions 1–3 → Task 1 (source/units/deliverable mapping); decision 4 → Task 1 + Task 3 tolerances; decision 5 → Task 1 failure split + Task 3 exit codes; decision 6 → Task 1 solver audit + Task 3 spurious-root rerun. Scope lock → Task 2 gate prevents silent scope change. No gaps.
- **Step scan:** each step ends in an observable artefact (mapping table, recorded decision, test output, ledger entry); no step prescribes code that the audit in Task 1 hasn't yet justified.
- **Type consistency:** function names (`solve_q_point`, `shockley_id`, `ma_to_a`) match existing code exactly; no new names introduced.
- **Review Focus:** all five lines map to Task 3 reruns or the Task 2 gate.
- **Proportion:** plan is shorter than the code it audits — correct for an alignment plan; implementation detail lives in the existing modules, not restated here.
