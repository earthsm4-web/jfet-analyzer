# JFET Analyzer — Staged Implementation Plan (Transfer Model → Self-Bias Solver)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the N-channel JFET analyzer in small verified stages — Transfer Model first (units → Shockley model → transfer plot/demo), then Self-Bias Solver (Q-point → CLI integration → verification evidence).

**Architecture:** Strict module boundaries from `docs/design.md` §5.0: `units` converts at one edge (SI inside), `jfet_model` owns Shockley/cutoff/model-limit, `self_bias` owns bisection + quadratic cross-check + region, `plots`/`transfer_plot` only draw computed data, `cli` owns flags/exit codes. Each stage ends with its own test file green before the next stage starts.

**Tech Stack:** Python 3.12, matplotlib (Agg), pytest. No other dependencies.

**Spec:** `docs/superpowers/specs/2026-12-15-jfet-analyzer-design.md` (approved), `docs/design.md` §§1–9, owner decisions 1–7 in `docs/ideas.md` §2.2.

## Global Constraints

- Owner decisions: user-entered params with declared defaults (`IDSS 8 mA`, `VP −4 V`); CLI text + PNG plot; mA/kOhm/V at edge, SI inside; tolerance `1e-9 A` absolute; invalid input or requested `VGS > 0` → exit 2 no result; ohmic solved point → flagged values + WARNING + exit 3 (`--json` and marginal warning kept as documented extensions per decision 7 / D13).
- `VP < 0` always; model window `VP ≤ VGS ≤ 0`; `VGS ≤ VP` → cutoff `ID = 0`; saturation iff `VDS ≥ VGS − VP`.
- Ranges (§4.1): `IDSS (0,100] mA`, `VP [−20,−0.1] V`, `VDD [1,30] V`, `RD [0,100] kOhm`, `RS (0,100] kOhm`, curve points `[11,1001]`.
- No fabricated numbers: every value in docs/plots comes from a real run; never edit tests to pass — fix implementation or record a ruling.
- If a module already exists and its tests pass, the RED step becomes: run the named tests against a stub/absent copy in a scratch checkout, or record GREEN-on-existing with test output. Do not rewrite working code.

## Review Focus

1. Spurious quadratic root when `IDSS·RS > |VP|` (J4 case) — must return physical root only. → Task 4 test.
2. Requested `VGS > 0` — exit 2 via `ModelLimitError`, never a number. → Tasks 2, 5.
3. Ohmic solved point — WARNING with offending values + `model_valid=false` + exit 3. → Tasks 4, 5.
4. Small-`RS` catastrophic cancellation in closed-form — cross-check must stay ≤ `1e-9 A`. → Task 4 test.
5. Boundary values (margin exactly 0.500 V; `IDSS = 100 mA`) — semantics pinned, not approximate. → Tasks 4, 6.

---

### Task 1: Units boundary

**Files:** Create `src/units.py`; Test `tests/test_units.py`; bootstrap `conftest.py` (adds `src/` to `sys.path`)

**Interfaces:** Produces `ma_to_a(float)->float`, `a_to_ma(float)->float`, `kohm_to_ohm(float)->float`, `ohm_to_kohm(float)->float`; constants `MA_PER_A`, `OHM_PER_KOHM`.

- [ ] **Step 1:** Write tests: `ma_to_a(8.0)==0.008`, round-trip `a_to_ma(ma_to_a(2.0))==2.0`, `kohm_to_ohm(1.0)==1000.0` + inverse.
- [ ] **Step 2:** Run `pytest tests/test_units.py -q` → RED (ModuleNotFoundError).
- [ ] **Step 3:** Implement the four converters in `src/units.py` with unit docstrings.
- [ ] **Step 4:** Run → GREEN (3 passed).
- [ ] **Step 5:** Commit `feat(units): engineering-unit boundary conversions`.

### Task 2: Transfer Model (Shockley core)

**Files:** Create `src/jfet_model.py`; Test `tests/test_jfet_model.py`

**Interfaces:** Consumes Task 1 constants only for ranges. Produces `JfetParams(idss_a: float, vp_v: float)`, `validate_jfet(idss_a, vp_v)`, `validate_curve_points(points)`, `shockley_id(vgs_v, params) -> float` (A), `transfer_curve(params, points=101) -> list[tuple[float,float]]`, errors `InvalidParameterError`, `ModelLimitError`.

- [ ] **Step 1:** Write tests: `shockley_id(0)==IDSS`; `shockley_id(VP)==0`; `shockley_id(-2)==2e-3` (8 mA/−4 V fixture); `VGS>0` raises `ModelLimitError`; NaN/inf rejected; invalid `(IDSS,VP)` pairs incl. `VP=+1`, `IDSS=0`; `IDSS=100 mA` boundary accepted; curve endpoints/count/monotonic; points outside `[11,1001]` rejected.
- [ ] **Step 2:** Run `pytest tests/test_jfet_model.py -q` → RED (ImportError).
- [ ] **Step 3:** Implement Shockley with cutoff branch `vgs<=vp → 0.0`, model-limit branch `vgs>0`, finiteness checks, inclusive endpoint at `VGS=0`.
- [ ] **Step 4:** Run → GREEN (20 passed at plan time).
- [ ] **Step 5:** Commit `feat(model): Shockley transfer curve with cutoff and model-limit handling`.

### Task 3: Transfer plot + demo runner

**Files:** Create `src/transfer_plot.py`, `scripts/run_transfer.py`; Test `tests/test_transfer_plot.py`, `tests/test_run_transfer.py`

**Interfaces:** Consumes `JfetParams`, `transfer_curve`, `a_to_ma`. Produces `build_transfer_figure(params, points=101) -> Figure`, `plot_transfer_curve(params, out_path, points=101) -> Path`; script `main(argv)->int` exit 0/2, flags `--idss-mA/--vp-V/--curve-points/--vgs-V/--out` with spec defaults.

- [ ] **Step 1:** Write tests: title `transfer`, xlabel `V_GS (V)`, ylabel `I_D (mA)`, legend + grid visible; curve spans `[VP, 0]` with `ID` 0→IDSS; markers at `(VP,0)`, `(0,IDSS)`, `(VP/2,IDSS/4)`; PNG > 10 kB + parent creation; module must not import `self_bias`; script prints `8.000 mA`, `-4.000 V`, `2.000 mA`, evaluates `--vgs-V -1` → `4.500 mA`; `--vp-V 1`, `--vgs-V 0.5`, `--curve-points 5` → exit 2 no traceback.
- [ ] **Step 2:** Run both test files → RED.
- [ ] **Step 3:** Implement plot (Agg, markers via `shockley_id`, axis limits `[VP,0]`×`[0,…]`) and demo script (bootstrap `src/` on `sys.path`, print params/results with units, save PNG).
- [ ] **Step 4:** Run → GREEN (10 passed). Eyeball the PNG once.
- [ ] **Step 5:** Commit `feat(transfer): transfer-only plot and demo runner`.

### Task 4: Self-Bias Solver

**Files:** Create `src/self_bias.py`; Test `tests/test_self_bias.py`

**Interfaces:** Consumes `JfetParams`, `shockley_id`, `a_to_ma`. Produces `SelfBiasCircuit(vdd_v, rd_ohm, rs_ohm, jfet)` (validated §4.1 ranges, `RS>0`), `solve_q_point(circuit, iterations=200) -> QPoint` with fields `id_q_a/id_q_ma, vgs_q_v, vds_q_v, vd_v, vs_v, region, model_valid, residual_a, cross_check_delta_a, warnings`; constants incl. `MARGINAL_SATURATION_MARGIN_V = 0.5` (D13).

- [ ] **Step 1:** Write tests: J4 (`15 V/2 kOhm/1 kOhm` → `2.000 mA, −2.000 V, 9.000 V, saturation`, residual & delta ≤ `1e-9 A`); J5 (`VDD=6` → `VDSQ=0`, `ohmic`, `model_valid=False`, WARNING); spurious root never returned (`VGSQ ≥ VP`); tiny-`RS` cross-check finite & ≤ `1e-9 A`; marginal (`VDD=8.3`, margin `0.300 V` → WARNING, still valid) and threshold (`VDD=8.5`, margin `0.500 V` → no warning); `RS≤0`, `VDD` outside `[1,30]`, `RD/RS > 100 kOhm`, `iterations<50` rejected.
- [ ] **Step 2:** Run `pytest tests/test_self_bias.py -q` → RED.
- [ ] **Step 3:** Implement bisection on cutoff-aware objective over `[0, IDSS]`; stable-form quadratic roots filtered to `VP ≤ VGS ≤ 0`; region classification + marginal warning; residual/cross-check evidence on `QPoint`.
- [ ] **Step 4:** Run → GREEN (19 passed). Sanity: J4 printout `2.000000 mA / -2.000000 V / 9.000000 V`.
- [ ] **Step 5:** Commit `feat(solver): self-bias Q-point with cross-check, region and marginal warning`.

### Task 5: CLI integration + full plot + solver demo

**Files:** Create `src/cli.py`, `src/plots.py`, `scripts/run_self_bias.py`; Test `tests/test_cli.py`, `tests/test_plots.py`, `tests/test_run_self_bias.py`

**Interfaces:** Consumes Tasks 1–4. Produces `cli.main(argv)->int` (0/2/3, `--json` strict `allow_nan=False`), `plots.build_figure/plot_transfer` (curve + load line + Q marker), demo `run_self_bias.main` (showcase Normal/Marginal/Ohmic + `--single`).

- [ ] **Step 1:** Write tests: success prints units + `2.000 mA`/`9.000 V`/`saturation`; JSON valid + strict (reject NaN constants); `VP>0`, `RS=0`, `VDD=50`, `RD/RS` out-of-range, `--curve-points 5` (even without plot), non-numeric → exit 2 no traceback; low supply → exit 3 + WARNING; `--vgs-V -4` reports `(cutoff)`, `0.5` → exit 2; `--save-plot` PNG > 10 kB; plot axes units + `Q-point` legend; demo showcase contains all 3 cases + both WARNING kinds.
- [ ] **Step 2:** Run three test files → RED.
- [ ] **Step 3:** Implement CLI dispatch (validate → solve → print/JSON → plot), plot builder consuming only computed data, demo script reusing solver.
- [ ] **Step 4:** Run → GREEN (24 passed). Full suite expect 75.
- [ ] **Step 5:** Commit `feat(cli): analyzer CLI with exit-code contract and solver demo`.

### Task 6: Verification evidence + docs close-out

**Files:** Modify `docs/validation.md`, `README.md` (design.md only if a clause changed)

**Interfaces:** Consumes Tasks 1–5 outputs. Produces V1–V4 evidence rows (Normal / Boundary / Extreme-Warning / Sensitivity) with fresh observed values.

- [ ] **Step 1:** Run `pytest -q` (expect 75 passed) and the V1–V3 CLI/demo commands; run sensitivity sweep via solver (vary `RS/RD/VDD/IDSS/VP` one at a time).
- [ ] **Step 2:** Write observed values into `validation.md` §8 with hand-calculation provenance; mark re-confirm items (PNG sizes, test count).
- [ ] **Step 3:** Update README run examples/counts from real output only.
- [ ] **Step 4:** Run full suite once more; commit `docs: verification evidence V1-V4 and usage docs`.

---

## Self-Review

- **Spec coverage:** decisions 1–7 → Tasks 1–5 (source/defaults T2/T5, CLI+PNG T3/T5, units T1, tolerance T4/T5, failure split T5, solver T4, extensions T5); §5.0 boundaries → module split per task; AC-01…10 → tests named in Tasks 2–5; validation → Task 6. No gaps.
- **Step scan:** every step names an exact file/test/command with an observable result; no TBDs. Bodies are withheld where signatures+tests already determine behaviour.
- **Type consistency:** `JfetParams`, `shockley_id`, `transfer_curve`, `SelfBiasCircuit`, `solve_q_point`, `QPoint.id_q_ma`, `plot_transfer_curve`, exit codes 0/2/3 used identically across all tasks.
- **Review Focus:** all five lines pinned by named tests in Tasks 2/4/5/6.
- **Proportion:** ~1 page of tasks for ~700 lines of code — plan argues, code executes; signatures live in Interfaces blocks only.
