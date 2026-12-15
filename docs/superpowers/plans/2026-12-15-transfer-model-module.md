# Transfer Model Module (calculation vs. plotting) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เพิ่มส่วนนำเสนอ Transfer Model แบบ Transfer-only (ไม่มี Self-Bias) — โมดูลพล็อตแยกจากโมดูลคำนวณ และสคริปต์เดโมที่พิมพ์พารามิเตอร์/ผลลัพธ์พร้อมหน่วยและบันทึกกราฟ

**Architecture:** ใช้ `src/jfet_model.py` ที่มีอยู่เป็นโมดูลคำนวณ (Shockley/cutoff/model-limit/curve) โดยไม่ import `self_bias`; เพิ่ม `src/transfer_plot.py` สำหรับพล็อตเฉพาะ Transfer และ `scripts/run_transfer.py` เป็นตัวรัน/เดโมที่ bootstrap `src/` ลง `sys.path`

**Tech Stack:** Python 3.12, matplotlib (Agg), pytest

**Spec:** `docs/design.md` §3.1 FR-01/FR-02/FR-07, §4.1–§4.2, §5.3, §7 AC-01…AC-03, AC-10 (รูปแบบกราฟ) · `AGENTS.md` ข้อ 1, 4, 5 และข้อกำหนดโค้ด

## Global Constraints

- คำนวณภายใน SI (A, V, Ω); แปลง mA/kΩ ที่ขอบด้วย `units.py` เท่านั้น
- ห้าม import หรือเรียก `self_bias` ในงานนี้ (ยังไม่เพิ่ม Self-Bias Solver)
- ห้ามแก้ `tests/` เดิมให้ผ่าน; เพิ่ม test ใหม่เท่านั้น
- ค่า default ของสคริปต์ต้องประกาศในเอกสาร (design.md / README) ไม่มีค่าลับ
- ทุกค่าที่พิมพ์/พล็อตต้องมีหน่วยกำกับ; ทุกกราฟมี Title, X label, Y label, Legend, Grid
- ค่าที่รายงานต้องมาจากการรันจริง (บันทึกใน `docs/validation.md`)

## Review Focus

1. `V_P` ที่เป็นบวก → ต้อง exit 2 พร้อมข้อความ ไม่มี traceback
2. `V_GS > 0` → `ModelLimitError` ไม่คืนตัวเลข
3. `V_GS ≤ V_P` → `I_D = 0` (cutoff) และกราฟไม่หลุดช่วง `[V_P, 0]`
4. `curve_points` นอกช่วง 11–1001 → ต้องถูกปฏิเสธ แม้ไม่บันทึกกราฟ
5. ค่าที่พิมพ์ทาง console ต้องตรงกับข้อมูลที่พล็อต (มาจาก `transfer_curve` ชุดเดียวกัน)

---

### Task 1: Transfer-only plot module

**Files:**
- Create: `src/transfer_plot.py`
- Test: `tests/test_transfer_plot.py`

**Interfaces:**
- Consumes: `jfet_model.JfetParams`, `jfet_model.transfer_curve(params, points)`, `units.a_to_ma`, `units.ohm_to_kohm` (ไม่ต้องใช้ kΩ ในงานนี้)
- Produces:
  - `build_transfer_figure(params: JfetParams, points: int = 101) -> matplotlib.figure.Figure`
  - `plot_transfer_curve(params: JfetParams, out_path: Path, points: int = 101) -> Path`

- [ ] **Step 1: Write the failing test** — title/axes units/legend/grid; PNG > 10 kB + parent dirs; no `self_bias` import; marker values = `(V_P, 0)`, `(0, I_DSS)`, `(V_P/2, I_DSS/4)`
- [ ] **Step 2: Run test to verify it fails** — `pytest tests/test_transfer_plot.py -q` → ModuleNotFoundError
- [ ] **Step 3: Implement `src/transfer_plot.py`** — Agg backend, curve from `transfer_curve`, 3 markers, `axes.set_xlabel("V_GS (V)")`, `set_ylabel("I_D (mA)")`, title, `grid(True, alpha=0.35)`, `legend`, `savefig(dpi=150)`, `plt.close`
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit** — `git add src/transfer_plot.py tests/test_transfer_plot.py && git commit -m "feat(transfer): transfer-only plot module"`

### Task 2: Demo runner script

**Files:**
- Create: `scripts/run_transfer.py`
- Test: `tests/test_run_transfer.py`

**Interfaces:**
- Consumes: `units.ma_to_a`, `jfet_model.JfetParams/shockley_id/transfer_curve/InvalidParameterError/ModelLimitError`, `transfer_plot.plot_transfer_curve`
- Produces: `main(argv: list[str] | None = None) -> int`; exit `0` = สำเร็จ, `2` = อินพุตไม่ผ่าน; flags `--idss-mA` (8.0), `--vp-V` (-4.0), `--curve-points` (101), `--out` (`outputs/transfer_model.png`)

- [ ] **Step 1: Write the failing test** — console มี "I_DSS", "8.000 mA", "V_P", "-4.000 V", "2.000 mA", "Plot saved", "101"; `--out tmp` สร้างไฟล์; `--vp-V 1` → exit 2 ไม่มี traceback
- [ ] **Step 2: Run test to verify it fails**
- [ ] **Step 3: Implement script** — bootstrap `sys.path`, argparse, พิมพ์ตารางพารามิเตอร์/ผลลัพธ์ (0, V_P, V_P/2, max/min) พร้อมหน่วย, เรียก `plot_transfer_curve`
- [ ] **Step 4: Run test to verify it passes**
- [ ] **Step 5: Commit**

### Task 3: Docs + real-run evidence + full suite

**Files:**
- Modify: `docs/design.md` (§5.3 เพิ่มแถว `transfer_plot.py`, เพิ่ม §5.4 Transfer-only path)
- Modify: `README.md` (หัวข้อ Transfer Model: คำสั่งรัน, ค่า default, ผลลัพธ์)
- Modify: `docs/validation.md` (ตาราง T1–T3 จากรันจริง)

- [ ] **Step 1: อัปเดต design.md** — ระบุ signature, ค่า default, และว่าไม่แตะ `self_bias`
- [ ] **Step 2: รันจริงและบันทึก** — `python scripts/run_transfer.py` + `python scripts/run_transfer.py --out outputs/transfer_model.png`; คัดลอก stdout ลง validation.md
- [ ] **Step 3: อัปเดต README**
- [ ] **Step 4: รัน `pytest -q`** — คาด > 59 passed
- [ ] **Step 5: Commit**

---

## Self-Review

- **Spec coverage:** FR-01 (`shockley_id` มีอยู่ + ถูกใช้โดย script), FR-02 (`transfer_curve` + plot), FR-07 (PNG + console units), AC-01…AC-03 (ค่าที่พิมพ์), AC-10 (title/axes/legend/grid/marker) ครบ
- **Type consistency:** `build_transfer_figure`/`plot_transfer_curve` ใช้ `JfetParams` + `Path` + `int` เหมือนกันทั้ง Task 1–2
- **Review Focus:** ข้อ 1 → Task 2 test; ข้อ 2–3 → Task 2 test (V_GS>0 ผ่าน `--vp-V`? ไม่ใช่ — ใช้ `shockley_id` ตรงใน test เดโม); ข้อ 4 → Task 2 test `--curve-points 5`; ข้อ 5 → Task 1/2 ใช้ `transfer_curve` ชุดเดียว
