# JFET Analyzer — Short Design (for owner approval)

- Date: 2026-12-15
- Status: **approved by owner 2026-12-15** (see `docs/ideas.md` §2.2 decisions 1–7)
- Input: owner scope in `docs/ideas.md` §2.2 (decisions 1–7)

> Superseded after approval: decision 7 keeps `--json` output and the
> marginal-saturation warning as documented extensions, overriding the
> "no JSON" (row 2) and "marginal not in design" notes below.

## Intent

A second-year EE student hand-solving a self-bias Q-point gets a number with no
proof: wrong quadratic root, mixed mA/kOhm units, or an ohmic point reported as
valid. This program computes the N-channel JFET transfer curve and self-bias
Q-point, then *proves* the answer (residual + independent cross-check + region
check) and shows it as CLI text + one PNG plot.

## Owner decisions (made in review, not by the builder)

| # | Decision | Choice |
|---|----------|--------|
| 1 | Parameter source | User-entered at run time; declared defaults `IDSS = 8 mA`, `VP = −4 V` |
| 2 | Deliverable | CLI text + one matplotlib PNG; no notebook, no JSON |
| 3 | Units | mA/kOhm/V at the CLI edge; SI (A/V/ohm) for all calculation; mA on display |
| 4 | Tolerance | Absolute `1e-9 A` on residual and cross-check delta |
| 5 | Failure behaviour | Invalid input and requested `VGS > 0` → error exit 2, no result. Solved ohmic point (`VDS < VGS − VP`) → flagged values + WARNING, exit 3. Residual reported PASS/FAIL; failed/absent cross-check also gates exit 3 |
| 6 | Solver | Bisection primary + closed-form quadratic cross-check |

## Scope lock (3-hour feasibility)

**In:** N-channel JFET ×1, DC Shockley transfer, self-bias Q-point, region check
(cutoff / saturation / ohmic), CLI + PNG, pytest, validation evidence.

**Out:** ohmic-region model, temperature, `lambda`/Early effect, gate current,
breakdown, datasheet parsing, P-channel/multi-device, AC/transient, web/GUI/ngspice.

## Model-validity rules (non-negotiable)

- `VP < 0` (`VGS(off)`); window `VP ≤ VGS ≤ 0`; `VGS ≤ VP` → cutoff `ID = 0`
- `VGS > 0` → model-limit error, exit 2, never a silent number
- Q-point accepted only if `VDS ≥ VGS − VP`; otherwise `ohmic`, `model_valid = false`
- Quadratic roots filtered to `VP ≤ VGS ≤ 0` (spurious-root trap is a test case)

## Proposed structure (builder to detail in plan)

| Part | Responsibility |
|------|----------------|
| units conversion | mA↔A, kOhm↔ohm at one boundary only |
| JFET model | Shockley `ID(VGS)`, cutoff, model-limit, transfer samples |
| self-bias solver | bisection + quadratic cross-check + region + warnings |
| plot | transfer curve (+ load line/Q-point later step), units on axes |
| CLI | flags, validation, printed report with units, exit codes 0/2/3 |

Proposed input ranges (from existing contract — *approve or amend*):
`IDSS (0, 100] mA`, `VP [−20, −0.1] V`, `VDD [1, 30] V`, `RD [0, 100] kOhm`,
`RS (0, 100] kOhm`, curve points `[11, 1001]`.

## Acceptance sketch

1. Normal case matches hand calculation (J4-style numbers) within `1e-9 A`.
2. Cutoff edge `VGS = VP` → `0 mA`; `VGS = 0` → `IDSS`.
3. Ohmic case → WARNING with the offending values + exit 3.
4. Invalid inputs (`VP > 0`, `RS = 0`, out-of-range) → exit 2, message, no traceback.
5. Spurious-root case (`IDSS·RS > |VP|`) returns the physical root only.

## Calls made by the reviewer (correctable at approval)

- Exit-code split (2 vs 3) implements decision 5 — flagged here because the
  owner's scope line said only "warn when out of model range".
- Input ranges above are carried from the existing I/O contract, not re-decided.
- Near-boundary ("marginal saturation") warning: **not decided at design time**;
  later kept as a documented extension by owner decision 7 (see banner above).

## Next step if approved

Write the implementation plan (`writing-plans`), then implement task-by-task with TDD.
