# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างโปรแกรม Python CLI + PNG plot ที่คำนวณ Transfer Curve และ Self-Bias Q-point ของ N-channel JFET ตาม Shockley พร้อมตรวจ region/residual และปฏิเสธกรณีที่แบบจำลองใช้ไม่ได้

**Architecture:** แยก `units` (แปลงหน่วยที่ขอบ), `jfet_model` (Shockley + curve + validation), `self_bias` (bisection + quadratic cross-check + region), `plots`, `cli` — ทุกโมดูลคำนวณใน SI และไม่มี dependency กับโปรเจกต์ BJT เดิม

**Tech Stack:** Python 3.12, matplotlib 3.11.2, pytest 9.2.0 (เท่านั้น)

**Spec:** `docs/design.md`

## Global Constraints

- การคำนวณภายในเป็น SI (A, V, Ω); อินพุต CLI เป็น mA, kΩ, V และแปลงที่ `units.py` เท่านั้น
- Dependency: `matplotlib` (runtime) + `pytest` (dev) เท่านั้น; ห้าม Flask / ngspice / Playwright / GUI / MOSFET
- ห้ามคัดลอกหรือ import โค้ดจาก repo BJT เดิม
- ทุกฟังก์ชันคำนวณมี type hints + docstring ที่ระบุหน่วย
- ค่าตัวเลขที่เขียนใน `docs/validation.md` และ README ต้องมาจากการรันจริง
- Exit codes: `0` สำเร็จ / `2` อินพุตไม่ถูกต้อง / `3` แบบจำลองไม่ครอบคลุม
- `V_P < 0` (สัญลักษณ์ `V_GS(off)`), `I_DSS > 0`, `R_S > 0`, `R_D ≥ 0`, `V_DD > 0`
- Tolerance: residual และ cross-check ≤ `1e-9 A`

## Review Focus

- `V_GS > 0` → ต้องได้ `ModelLimitError` ไม่ใช่ตัวเลขจากสมการ (Task 2 test)
- `I_DSS·R_S ≥ |V_P|` (เคส J4 พอดี) → ห้ามคืนราก spurious ที่ `V_GS < V_P` (Task 3 test)
- `V_DD` ต่ำจน `V_DS < V_GS − V_P` → `region=ohmic`, `model_valid=False`, exit 3 (Task 3 + 5)
- `R_S = 0` หรือค่าติดลบ → exit 2 ไม่ใช่ ZeroDivisionError (Task 3 + 5)
- อินพุต `NaN` / `inf` / ข้อความที่ไม่ใช่ตัวเลข → exit 2 พร้อมข้อความ ไม่มี traceback (Task 2 + 5)

---

### Task 1: Test harness + `units.py`

**Files:**
- Create: `conftest.py`
- Create: `src/units.py`
- Test: `tests/test_units.py`

**Interfaces:**
- Produces: `ma_to_a(value_ma: float) -> float`, `a_to_ma(value_a: float) -> float`, `kohm_to_ohm(value_kohm: float) -> float`, `ohm_to_kohm(value_ohm: float) -> float`

- [ ] **Step 1: เขียน failing test**

```python
# tests/test_units.py
from units import ma_to_a, a_to_ma, kohm_to_ohm, ohm_to_kohm

def test_ma_to_a():
    assert ma_to_a(8.0) == 0.008

def test_round_trip():
    assert a_to_ma(ma_to_a(2.0)) == 2.0

def test_kohm_to_ohm():
    assert kohm_to_ohm(1.0) == 1000.0
    assert ohm_to_kohm(kohm_to_ohm(2.2)) == 2.2
```

- [ ] **Step 2: รันให้เห็นว่า fail**

Run: `.\.venv\Scripts\python -m pytest tests\test_units.py -q`
Expected: FAIL `ModuleNotFoundError: No module named 'units'`

- [ ] **Step 3: เขียน `conftest.py` (เติม `src/` เข้า `sys.path`) และ `src/units.py`**

```python
# conftest.py
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
```

`src/units.py`: ค่าคงที่ `MA_PER_A = 1e3`, `OHM_PER_KOHM = 1e3` และฟังก์ชันคูณ/หารตาม signature ข้างบน (docstring ระบุหน่วย)

- [ ] **Step 4: รันให้ผ่าน**

Run: `.\.venv\Scripts\python -m pytest tests\test_units.py -q`
Expected: `3 passed`

- [ ] **Step 5: Commit**

```bash
git add conftest.py src/units.py tests/test_units.py
git commit -m "feat(units): add mA/A and kOhm/Ohm conversion helpers"
```

---

### Task 2: `src/jfet_model.py` (Shockley + Transfer Curve)

**Files:**
- Create: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Produces:
  - `class InvalidParameterError(ValueError)`, `class ModelLimitError(ValueError)`
  - `@dataclass(frozen=True) class JfetParams(idss_a: float, vp_v: float)`
  - `validate_jfet(idss_a: float, vp_v: float) -> None`
  - `shockley_id(vgs_v: float, params: JfetParams) -> float` (คืน A)
  - `transfer_curve(params: JfetParams, points: int = 101) -> list[tuple[float, float]]` (V, A)

- [ ] **Step 1: เขียน failing test**

```python
# tests/test_jfet_model.py
import math
import pytest
from jfet_model import JfetParams, InvalidParameterError, ModelLimitError, shockley_id, transfer_curve

P = JfetParams(idss_a=8e-3, vp_v=-4.0)

def test_id_at_zero_vgs_equals_idss():
    assert abs(shockley_id(0.0, P) - 8e-3) <= 1e-9

def test_id_at_pinch_off_is_zero():
    assert shockley_id(-4.0, P) == 0.0

def test_id_below_pinch_off_is_zero():
    assert shockley_id(-100.0, P) == 0.0

def test_id_at_minus_two_volts():
    assert abs(shockley_id(-2.0, P) - 2e-3) <= 1e-9

def test_vgs_above_zero_is_model_limit():
    with pytest.raises(ModelLimitError):
        shockley_id(0.5, P)

@pytest.mark.parametrize("vgs", [math.nan, math.inf, -math.inf])
def test_non_finite_vgs_rejected(vgs):
    with pytest.raises(InvalidParameterError):
        shockley_id(vgs, P)

@pytest.mark.parametrize("idss,vp", [(0.0, -4.0), (-1e-3, -4.0), (8e-3, 0.0), (8e-3, 1.0), (math.nan, -4.0), (1e-1, -4.0)])
def test_invalid_jfet_parameters(idss, vp):
    with pytest.raises(InvalidParameterError):
        validate_jfet(idss, vp)

def test_transfer_curve_endpoints_and_count():
    curve = transfer_curve(P, points=101)
    assert len(curve) == 101
    assert curve[0][0] == pytest.approx(-4.0)
    assert curve[-1][0] == pytest.approx(0.0)
    assert curve[-1][1] == pytest.approx(8e-3)

def test_transfer_curve_is_monotonic_increasing():
    ids = [i for _, i in transfer_curve(P, points=41)]
    assert all(b >= a for a, b in zip(ids, ids[1:]))
```

- [ ] **Step 2: รันให้ fail**

Run: `.\.venv\Scripts\python -m pytest tests\test_jfet_model.py -q`
Expected: FAIL `ModuleNotFoundError: No module named 'jfet_model'`

- [ ] **Step 3: implement `src/jfet_model.py`**

กติกาภายใน:
- `validate_jfet`: ต้อง finite, `0 < idss_a <= 0.1`, `-20.0 <= vp_v <= -0.1`; ผิด → `InvalidParameterError` พร้อมข้อความภาษาไทย+หน่วย
- `shockley_id`: ไม่ finite → `InvalidParameterError`; `vgs_v > 0` → `ModelLimitError`; `vgs_v <= vp_v` → `0.0`; อย่างอื่น → `idss_a * (1 - vgs_v / vp_v) ** 2`
- `transfer_curve`: `points` ต้อง `11 <= points <= 1001` ไม่งั้น `InvalidParameterError`; สร้าง `n` จุดเท่ากันจาก `vp_v` ถึง `0.0` แบบ inclusive (loop หรือ list comprehension ธรรมดา ไม่ใช้ numpy)

- [ ] **Step 4: รันให้ผ่าน**

Run: `.\.venv\Scripts\python -m pytest tests\test_jfet_model.py -q`
Expected: ทุก test ผ่าน (ไม่มี skip/xfail)

- [ ] **Step 5: Commit**

```bash
git add src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat(model): Shockley transfer curve with cutoff and model-limit handling"
```

---

### Task 3: `src/self_bias.py` (Q-point + region + residual)

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: `JfetParams`, `shockley_id`, `InvalidParameterError` จาก Task 2
- Produces:
  - `@dataclass(frozen=True) class SelfBiasCircuit(vdd_v: float, rd_ohm: float, rs_ohm: float, jfet: JfetParams)`
  - `@dataclass(frozen=True) class QPoint(id_q_a, vgs_q_v, vds_q_v, vd_v, vs_v, region, model_valid, residual_a, cross_check_delta_a, warnings)` + property `id_q_ma`
  - `solve_q_point(circuit: SelfBiasCircuit, iterations: int = 200) -> QPoint`
  - `REGION_SATURATION = "saturation"`, `REGION_OHMIC = "ohmic"`, `REGION_CUTOFF = "cutoff"`

- [ ] **Step 1: เขียน failing test**

```python
# tests/test_self_bias.py
import pytest
from jfet_model import JfetParams, InvalidParameterError
from self_bias import SelfBiasCircuit, solve_q_point

J = JfetParams(idss_a=8e-3, vp_v=-4.0)

def _cct(vdd=15.0, rd=2e3, rs=1e3):
    return SelfBiasCircuit(vdd_v=vdd, rd_ohm=rd, rs_ohm=rs, jfet=J)

def test_j4_q_point_matches_hand_calculation():
    q = solve_q_point(_cct())
    assert q.id_q_a == pytest.approx(2e-3, abs=1e-9)
    assert q.vgs_q_v == pytest.approx(-2.0, abs=1e-6)
    assert q.vds_q_v == pytest.approx(9.0, abs=1e-6)
    assert q.vd_v == pytest.approx(11.0, abs=1e-6)
    assert q.vs_v == pytest.approx(2.0, abs=1e-6)
    assert q.region == "saturation"
    assert q.model_valid is True
    assert q.warnings == ()

def test_j4_residual_and_cross_check_within_tolerance():
    q = solve_q_point(_cct())
    assert abs(q.residual_a) <= 1e-9
    assert abs(q.cross_check_delta_a) <= 1e-9

def test_j5_low_supply_reports_ohmic_warning():
    q = solve_q_point(_cct(vdd=6.0))
    assert q.vds_q_v == pytest.approx(0.0, abs=1e-6)
    assert q.region == "ohmic"
    assert q.model_valid is False
    assert any("V_DS" in w for w in q.warnings)

def test_spurious_quadratic_root_is_not_returned():
    # I_DSS*R_S = 8 V > |V_P| = 4 V; ราก I_D = I_DSS ทำให้ V_GS < V_P ต้องไม่ถูกคืน
    q = solve_q_point(_cct())
    assert q.vgs_q_v >= J.vp_v

@pytest.mark.parametrize("rs", [0.0, -1e3])
def test_non_positive_rs_rejected(rs):
    with pytest.raises(InvalidParameterError):
        solve_q_point(_cct(rs=rs))

def test_id_q_ma_property():
    assert solve_q_point(_cct()).id_q_ma == pytest.approx(2.0, abs=1e-6)
```

- [ ] **Step 2: รันให้ fail**

Run: `.\.venv\Scripts\python -m pytest tests\test_self_bias.py -q`
Expected: FAIL `ModuleNotFoundError: No module named 'self_bias'`

- [ ] **Step 3: implement `src/self_bias.py`**

กติกาภายใน:
- validate วงจร: finite ทั้งหมด, `vdd_v > 0`, `rd_ohm >= 0`, `rs_ohm > 0` → ผิด `InvalidParameterError`
- objective `f(i) = i - shockley_id(-i * rs_ohm, jfet)` (ใช้ cutoff branch จาก Task 2 โดยตรง; **ห้าม**ใช้สูตร `(1 + i·R_S/V_P)²` ดิบ เพราะจะสร้างรากปลอมที่ `V_GS < V_P`)
- bisection บน `[0.0, idss_a]`; ตรวจ `f(lo) < 0 < f(hi)` ก่อน ถ้าไม่ผ่าน → `InvalidParameterError("no sign change")`
- closed form: `idss*a² i² + (2·idss·a − 1) i + idss = 0` โดย `a = rs/vp`; เก็บเฉพาะรากที่ `0 ≤ i ≤ idss` และ `vp ≤ -i·rs ≤ 0`; ถ้าไม่มี → `cross_check_delta_a = float("nan")` + warning
- `region`: `cutoff` ถ้า `i < 1e-12`, `saturation` ถ้า `vds >= vgs - vp - 1e-12`, ไม่งั้น `ohmic`
- `model_valid = (region == "saturation")`; `ohmic` → warning ที่มีคำว่า `V_DS`
- `iterations` ต้อง `>= 50` ไม่งั้น `InvalidParameterError`

- [ ] **Step 4: รันให้ผ่าน**

Run: `.\.venv\Scripts\python -m pytest tests\test_self_bias.py -q`
Expected: ทุก test ผ่าน

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat(solver): self-bias Q-point with bisection, quadratic cross-check and region warning"
```

---

### Task 4: `src/plots.py`

**Files:**
- Create: `src/plots.py`
- Test: `tests/test_plots.py`

**Interfaces:**
- Consumes: `JfetParams`, `transfer_curve`, `SelfBiasCircuit`, `QPoint`
- Produces: `plot_transfer(params: JfetParams, circuit: SelfBiasCircuit, q: QPoint, out_path: Path, points: int = 101) -> Path`

- [ ] **Step 1: เขียน failing test**

```python
# tests/test_plots.py
from pathlib import Path
from jfet_model import JfetParams
from plots import plot_transfer
from self_bias import SelfBiasCircuit, solve_q_point

def test_plot_writes_png(tmp_path):
    j = JfetParams(idss_a=8e-3, vp_v=-4.0)
    cct = SelfBiasCircuit(vdd_v=15.0, rd_ohm=2e3, rs_ohm=1e3, jfet=j)
    out = tmp_path / "curve.png"
    result = plot_transfer(j, cct, solve_q_point(cct), out)
    assert result == out and out.exists() and out.stat().st_size > 10_000
```

- [ ] **Step 2: รันให้ fail**

Run: `.\.venv\Scripts\python -m pytest tests\test_plots.py -q`
Expected: FAIL `ModuleNotFoundError: No module named 'plots'`

- [ ] **Step 3: implement `src/plots.py`**

กติกาภายใน:
- เรียก `matplotlib.use("Agg")` ก่อน import `pyplot` (ให้รันได้แบบไม่มีจอ)
- วาด 3 อย่างจากข้อมูลจริง: เส้น Transfer จาก `transfer_curve()`, เส้น Self-Bias `I = -V_GS/R_S` (แปลงเป็น mA), จุด Q จาก `QPoint`
- แกน: x = `V_GS (V)`, y = `I_D (mA)`, มี legend, title, grid; สร้างโฟลเดอร์ปลายทางถ้ายังไม่มี
- คืน `Path` ของไฟล์ที่บันทึก (ใช้ `fig.savefig(..., dpi=150)`) แล้ว `pyplot.close(fig)`

- [ ] **Step 4: รันให้ผ่าน**

Run: `.\.venv\Scripts\python -m pytest tests\test_plots.py -q`
Expected: PASS และไฟล์ PNG > 10 kB ใน `tmp_path`

- [ ] **Step 5: Commit**

```bash
git add src/plots.py tests/test_plots.py
git commit -m "feat(plot): transfer curve, self-bias load line and Q marker"
```

---

### Task 5: `src/cli.py` + exit codes + real run

**Files:**
- Create: `src/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: ทุกโมดูลจาก Task 1–4
- Produces: `main(argv: list[str] | None = None) -> int`

- [ ] **Step 1: เขียน failing test**

```python
# tests/test_cli.py
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _run(*args):
    return subprocess.run([sys.executable, "src/cli.py", *args], cwd=ROOT,
                          capture_output=True, text=True)

def test_success_prints_units_and_q_point():
    r = _run("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "15", "--rd-kohm", "2", "--rs-kohm", "1")
    assert r.returncode == 0
    assert "2.000 mA" in r.stdout and "9.000 V" in r.stdout and "saturation" in r.stdout

def test_json_output_is_valid():
    r = _run("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "15", "--rd-kohm", "2", "--rs-kohm", "1", "--json")
    data = json.loads(r.stdout)
    assert data["region"] == "saturation" and abs(data["id_q_ma"] - 2.0) < 1e-6

def test_positive_vp_exits_2():
    r = _run("--vp-V", "1")
    assert r.returncode == 2 and "V_P" in (r.stdout + r.stderr) and "Traceback" not in r.stderr

def test_zero_rs_exits_2():
    r = _run("--rs-kohm", "0")
    assert r.returncode == 2 and "R_S" in (r.stdout + r.stderr)

def test_non_numeric_argument_exits_2():
    r = _run("--idss-mA", "abc")
    assert r.returncode == 2 and "Traceback" not in r.stderr

def test_low_supply_exits_3_with_warning():
    r = _run("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "6", "--rd-kohm", "2", "--rs-kohm", "1")
    assert r.returncode == 3 and "WARNING" in r.stdout

def test_save_plot_creates_file():
    r = _run("--idss-mA", "8", "--vp-V", "-4", "--vdd-V", "15", "--rd-kohm", "2", "--rs-kohm", "1", "--save-plot")
    assert r.returncode == 0 and (ROOT / "outputs" / "transfer_curve.png").stat().st_size > 10_000
```

- [ ] **Step 2: รันให้ fail**

Run: `.\.venv\Scripts\python -m pytest tests\test_cli.py -q`
Expected: FAIL (`src/cli.py` ไม่มี / return code ไม่ตรง)

- [ ] **Step 3: implement `src/cli.py`**

กติกาภายใน:
- `argparse` ตาม I/O Contract ใน `docs/design.md` §7.1 (default: `idss=8`, `vp=-4`, `vdd=15`, `rd=2`, `rs=1`, `curve-points=101`)
- แปลงหน่วยผ่าน `units.py` เท่านั้น; `InvalidParameterError` → พิมพ์ `ERROR: ...` ทาง stderr คืน `2`; `ModelLimitError` → คืน `2` พร้อมข้อความ model limit
- พิมพ์บล็อกข้อความตามรูปแบบใน `docs/design.md` §7.2 (มีหน่วยทุกบรรทัด) หรือ JSON ด้วย `--json`
- `--save-plot` → เรียก `plot_transfer(...)` ไปที่ `outputs/transfer_curve.png` และพิมพ์ path
- คืน `3` เมื่อ `model_valid is False` (พร้อม `WARNING` ใน stdout)
- `--vgs-V` (optional) พิมพ์ `I_D` ที่ `V_GS` นั้นเพิ่มอีกบรรทัด

- [ ] **Step 4: รัน test ให้ผ่าน แล้วรัน CLI จริง**

Run: `.\.venv\Scripts\python -m pytest tests\test_cli.py -q`
Expected: ทุก test ผ่าน

Run: `.\.venv\Scripts\python src\cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1 --save-plot`
Expected: exit 0, พิมพ์ Q-point ที่มีหน่วย, สร้าง `outputs/transfer_curve.png` — คัดลอก stdout จริงไว้ใช้ใน Task 6

- [ ] **Step 5: Commit**

```bash
git add src/cli.py tests/test_cli.py outputs/transfer_curve.png
git commit -m "feat(cli): JFET analyzer command line with exit codes and plot output"
```

---

### Task 6: `docs/validation.md`, `README.md`, push

**Files:**
- Modify: `docs/validation.md` (เดิมว่าง)
- Modify: `README.md` (เดิมว่าง)
- Modify: `docs/design.md` (เติม approval)

**Interfaces:**
- Consumes: stdout/JSON และ PNG จาก Task 5

- [ ] **Step 1: เขียนตาราง J1–J6 ใน `docs/validation.md`**

คอลัมน์: `Case | Input | Expected (ที่มา) | Observed (รันจริง) | PASS/FAIL`
แถว: J1 (`V_GS=0` → `I_DSS`), J2 (`V_GS=V_P` → 0), J3 (`V_GS=-2V` → 2 mA), J4 (Q-point 15 V), J5 (`V_DD=6 V` → warning), J6 (`V_P=+1` → error)
ต้องมี 1 กรณีที่แสดงการแทนค่ามือของ Transfer และ 1 กรณีของ Self-Bias พร้อมอธิบายการเลือกราก

- [ ] **Step 2: รันซ้ำและคัดลอกผลจริง**

Run: `.\.venv\Scripts\python -m pytest -q` → Expected: ทุก test ผ่าน
Run: CLI 6 คำสั่งของ J1–J6 → คัดลอกค่าจริงลงตาราง (ห้ามคัดลอกจาก Expected)

- [ ] **Step 3: เขียน `README.md`**

ติดตั้ง (`python -m venv .venv`, `pip install -r requirements.txt`), คำสั่งรัน, ตัวอย่าง input/output จริง, ข้อจำกัดแบบจำลอง (L1–L7), วิธีรัน test

- [ ] **Step 4: เติม approval ใน `docs/design.md`**

เปลี่ยน `- [ ] Design reviewed and approved by me — (รอ...)` เป็น `- [x] Design reviewed and approved by me` (ทำหลังเจ้าของโปรเจกต์อนุมัติแล้วเท่านั้น)

- [ ] **Step 5: Commit + push**

```bash
git add -A
git commit -m "docs(lab5): validation evidence, README and approved design"
git rev-parse HEAD
git remote add origin https://github.com/<USERNAME>/<REPO>.git
git push -u origin main
```

Expected: URL เปิดได้, มี `README.md`, `docs/`, `src/`, `outputs/transfer_curve.png`, `tests/` ครบ
