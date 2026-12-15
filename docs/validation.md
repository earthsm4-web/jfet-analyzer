# Lab 5 — Validation Evidence

> ทุกค่าในคอลัมน์ **Observed** คัดลอกมาจากการรันโปรแกรมจริงบนเครื่องนี้ (ไม่ใช่ค่าคาดหมาย)
> วันที่รัน: 2026-12-15 · Python 3.12.7 · matplotlib 3.11.2 · pytest 9.2.0

## 1. สภาพแวดล้อมและคำสั่งที่ใช้

```powershell
.\.venv\Scripts\python -m pytest -q
.\.venv\Scripts\python src\cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1 --save-plot
```

ผลรวมของชุดทดสอบ: **75 passed** (`tests/test_units.py`, `test_jfet_model.py`, `test_self_bias.py`,
`test_plots.py`, `test_cli.py`, `test_transfer_plot.py`, `test_run_transfer.py`, `test_run_self_bias.py`)

## 2. ตารางผลตรวจ J1–J6

| Case | Input / เงื่อนไข | Expected (ที่มา) | Observed (รันจริง) | ผล |
|------|------------------|------------------|--------------------|-----|
| J1 | `I_DSS = 8 mA`, `V_P = −4 V`, `V_GS = 0 V` | `I_D = I_DSS = 8.000 mA` (Shockley ที่ `V_GS = 0`) | `I_D at V_GS = 0.000 V : 8.000 mA` (exit 0) | **PASS** |
| J2 | ค่าเดิม, `V_GS = V_P = −4 V` | `I_D = 0.000 mA` (cutoff branch) | `I_D at V_GS = -4.000 V : 0.000 mA` (exit 0) | **PASS** |
| J3 | ค่าเดิม, `V_GS = −2 V` | `I_D = 8·(1 − 0.5)² = 2.000 mA` | `I_D at V_GS = -2.000 V : 2.000 mA` | **PASS** |
| J4 | `V_DD = 15 V`, `R_D = 2 kΩ`, `R_S = 1 kΩ`, `I_DSS = 8 mA`, `V_P = −4 V` | `I_DQ = 2.000 mA`, `V_GSQ = −2.000 V`, `V_DSQ = 9.000 V`, region `saturation` | `I_DQ 2.000 mA`, `V_GSQ -2.000 V`, `V_DSQ 9.000 V`, `V_D 11.000 V`, `V_S 2.000 V`, `Region saturation`, residual `0.0e+00 A`, cross-check delta `0.0e+00 A` (exit 0) | **PASS** |
| J5 | เปลี่ยนเฉพาะ `V_DD = 6 V` จาก J4 | `V_DSQ = 0.000 V`; เงื่อนไข `V_DS ≥ V_GS − V_P` เป็นเท็จ → ต้องมี Warning | `V_DSQ 0.000 V`, `Region ohmic`, `Saturation ... -> FAIL`, `WARNING: V_DS (0.000 V) < V_GS - V_P (2.000 V); the JFET is in the ohmic region, which the Shockley model in this lab does not cover` (exit 3) | **PASS** |
| J6 | `V_P = +1 V` | ปฏิเสธอินพุต พร้อมข้อความ ไม่มี traceback | `ERROR: V_P must be negative and within [-20, -0.1] V (got 1.000 V); ...` (exit 2, ไม่มี `Traceback`) | **PASS** |

## 3. การคำนวณมือที่ใช้เป็นค่าอ้างอิง

### 3.1 Transfer (J3) — แทนค่าในสมการ Shockley

```
I_D = I_DSS · (1 − V_GS / V_P)²
    = 8 mA · (1 − (−2 V)/(−4 V))²
    = 8 mA · (1 − 0.5)²
    = 8 mA · 0.25
    = 2.000 mA
```

### 3.2 Self-Bias (J4) — เลือกรากที่ถูกต้อง

ให้ `x = I_D · R_S / |V_P| = 0.25 · I_D[mA]` สมการ `I_D = I_DSS(1 − V_GS/V_P)²`
โดย `V_GS = −I_D·R_S` เขียนใหม่ได้

```
2x² − 5x + 2 = 0   →   x = 2  หรือ  x = 0.5
```

| ราก | `I_D` | `V_GS = −I_D·R_S` | อยู่ในช่วง `V_P ≤ V_GS ≤ 0`? |
|-----|-------|-------------------|------------------------------|
| `x = 2` | 8.000 mA | −8.000 V | **ไม่** (ต่ำกว่า `V_P = −4 V`) → ทิ้ง |
| `x = 0.5` | 2.000 mA | −2.000 V | ใช่ → คำตอบ |

ตรวจต่อ: `V_DS = V_DD − I_D(R_D + R_S) = 15 − 2 mA × 3 kΩ = 9.000 V`
และ `V_DS ≥ V_GS − V_P` → `9.000 ≥ 2.000` ผ่าน (saturation)

> ราก `x = 2` คือรากปลอมที่โปรแกรมต้องไม่คืนค่า — มี unit test
> `test_spurious_quadratic_root_is_not_returned` คุมไว้โดยตรง

## 4. หลักฐานประกอบ

| หลักฐาน | ที่อยู่ |
|----------|---------|
| ชุดทดสอบ | `tests/` (75 tests) |
| กราฟจากข้อมูลจริง | `outputs/transfer_curve.png`, `outputs/transfer_model.png` |
| คำสั่งที่ใช้สร้าง Observed | §1 ด้านบน (รันซ้ำได้ทุกค่า) |

## 5. ข้อจำกัดที่ยังคงอยู่

- ค่าทั้งหมดเป็นผลของแบบจำลองอุดมคติ (ไม่มี Early effect, อุณหภูมิคงที่, `I_G = 0`) — ไม่ใช่ข้อมูลวัดจากอุปกรณ์จริง
- กรณี `V_DS < V_GS − V_P` โปรแกรมรายงาน `ohmic` + Warning และ **ไม่** ให้ค่าที่ถือว่าเชื่อถือได้ (ตาม J5)
- ไม่มีการทดสอบกับ JFET datasheet จริงในLab นี้ เพราะไม่ได้กำหนดรหัสอุปกรณ์

## 6. Transfer Model module (T1–T3)

> เส้นทาง Transfer-only: `src/transfer_plot.py` + `scripts/run_transfer.py` ไม่ import `self_bias`
> Observed ทุกบรรทัดคัดลอกจากการรันจริง (Python 3.12.7, matplotlib 3.11.2)

| Case | เงื่อนไข | Observed (รันจริง) | Exit | ผล |
|------|----------|--------------------|------|-----|
| T1 | ค่าเริ่มต้น `8 mA`, `−4 V`, 101 จุด | `I_DSS 8.000 mA`, `V_P -4.000 V`, `V_GS range -4.000 V to 0.000 V`, `I_D(0 V) 8.000 mA`, `I_D(V_P) 0.000 mA`, `I_D(V_P/2 = -2.000 V) 2.000 mA`, `max 8.000 mA`, `min 0.000 mA` | 0 | **PASS** |
| T2 | `--vgs-V -1` | `I_D at V_GS = -1.000 V : 4.500 mA` | 0 | **PASS** |
| T3a | `--vp-V 1` | `ERROR: V_P must be negative and within [-20, -0.1] V (got 1.000 V); ...` | 2 | **PASS** |
| T3b | `--vgs-V 0.5` | `ERROR: V_GS = 0.500 V is above 0 V; outside the Shockley model range ...` | 2 | **PASS** |
| T3c | `--curve-points 5` | `ERROR: points must be within [11, 1001] (got 5)` | 2 | **PASS** |

กราฟ `outputs/transfer_model.png` (58,966 bytes จากการรันจริง) มี Title, แกน `V_GS (V)`,
แกน `I_D (mA)`, Legend (curve + 3 marker) และ Grid; marker อยู่ที่ `(V_P, 0)`, `(0, I_DSS)`,
`(V_P/2, I_DSS/4)` ตามลำดับ

การคำนวณมือสำหรับ T2: `I_D = 8 mA · (1 − (−1)/(−4))² = 8 mA · 0.75² = 4.500 mA`

## 7. Self-Bias Solver demo (S1–S3)

> สคริปต์ `scripts/run_self_bias.py` โหมด showcase: วงจร J4 เดิม เปลี่ยนเฉพาะ `V_DD`
> Observed ทุกบรรทัดคัดลอกจากการรันจริง (exit ของสคริปต์เดโม = 0 เมื่อคำนวณครบ;
> สัญญา exit 0/2/3 สำหรับตัดสินผลอยู่ที่ `src/cli.py` ตามเดิม)

| Case | เงื่อนไข | Observed (รันจริง) | ผล |
|------|----------|--------------------|-----|
| S1 Normal | `V_DD = 15.000 V` | `Region saturation`, `ModelValid TRUE`, `Margin 7.000 V`, `I_DQ 2.000 mA`, `V_DSQ 9.000 V`, ไม่มี WARNING | **PASS** |
| S2 Marginal | `V_DD = 8.300 V` | `Region saturation`, `ModelValid TRUE`, `Margin 0.300 V`, `V_DSQ 2.300 V`, `WARNING: marginal saturation - V_DS margin above V_GS - V_P is only 0.300 V (threshold 0.500 V); ...` | **PASS** |
| S3 Ohmic | `V_DD = 6.000 V` | `Region ohmic`, `ModelValid FALSE (model limit)`, `Margin -2.000 V`, `V_DSQ 0.000 V`, `WARNING: V_DS (0.000 V) < V_GS - V_P (2.000 V); ...` | **PASS** |

การคำนวณมือสำหรับ S2: `V_DS = V_DD − I_D(R_D+R_S) = 8.3 − 2 mA × 3 kΩ = 2.300 V`;
margin `= 2.300 − (−2 − (−4)) = 0.300 V` ซึ่งน้อยกว่า threshold `0.500 V` (D13) จึงเตือนแต่ยัง saturation

กราฟ `outputs/self_bias.png` (66,303 bytes จากการรันจริงด้วย `--single --save-plot`)
วาด Transfer + เส้น Self-Bias + จุด Q จาก `src/plots.py` เดิม ไม่ได้สร้างกราฟใหม่

---

## 8. Verification Cases (V1–V4) — รันจริงรอบตรวจสอบ 2026-12-15

> เคสชุดนี้รันใหม่ทั้งหมดในรอบตรวจสอบนี้เพื่อยืนยัน build ปัจจุบัน
> (ไม่ใช่การคัดลอกค่าจาก J/T/S) · Python 3.12.7 · matplotlib 3.11.2 · pytest 9.2.0
> คำสั่งพื้นฐาน: `src/cli.py`, `scripts/run_self_bias.py`, `scripts/run_transfer.py`, `pytest -q`

### V1 — Normal Case

| หัวข้อ | รายละเอียด |
|--------|------------|
| ชื่อเคส / วัตถุประสงค์ | V1 Normal Q-point — ยืนยันว่าเคสมาตรฐาน J4 ให้คำตอบตรงกับการคำนวณมือ |
| Input | `I_DSS = 8 mA`, `V_P = −4 V`, `V_DD = 15 V`, `R_D = 2 kΩ`, `R_S = 1 kΩ` (`src/cli.py` ค่าเริ่มต้น) |
| Expected / Pass Criteria | `I_DQ = 2.000 mA`, `V_GSQ = −2.000 V`, `V_DSQ = 9.000 V`, `region = saturation`, `|residual| ≤ 1e−9 A`, `|cross-check| ≤ 1e−9 A`, exit 0 |
| ผลจริง (รอบนี้) | `I_DQ 2.000 mA`, `V_GSQ -2.000 V`, `V_DSQ 9.000 V`, `V_D 11.000 V`, `V_S 2.000 V`, `Region saturation`, `Residual 0.0e+00 A`, `Cross-check 0.0e+00 A`, exit 0 |
| สถานะการยืนยัน | **รันจริงรอบนี้** (ยืนยัน J4 ซ้ำ ค่าเดียวกันทุกตัว) |
| สรุป | **PASS** — ข้อสังเกต: เป็นเคสเดียวกับ J4 ในตาราง §2 ใช้ร่วมกันได้เมื่ออ้างอิง |

### V2 — Boundary / Edge Cases

| เคสย่อย | Input (พร้อมหน่วย) | Pass Criteria | ผลจริง (รอบนี้) | สถานะ |
|---------|--------------------|---------------|-----------------|-------|
| V2a Cutoff edge | `V_GS = V_P = −4.000 V` (`--vgs-V -4`) | `I_D = 0.000 mA` พร้อมป้าย `(cutoff)`, exit 0 | `I_D at V_GS = -4.000 V : 0.000 mA (cutoff)`, exit 0 | **PASS** · รันจริงรอบนี้ |
| V2b Marginal threshold | `V_DD = 8.5 V` (อื่น ๆ ตาม J4) → margin 0.500 V | `region = saturation`, ไม่มี WARNING (threshold คือ `< 0.5 V`) | `Margin 0.500 V`, ไม่มี WARNING, exit 0 (สคริปต์เดโม) | **PASS** · รันจริงรอบนี้ |
| V2c I_DSS upper bound | `I_DSS = 100 mA` (ขอบบน inclusive ตาม §4.1), อื่น ๆ ตาม J4 | ยอมรับอินพุต, residual/cross-check ≤ `1e−9 A`, exit 0 | `V_DSQ 5.172 V`, `saturation`, residual `−3.9e−18 A`, cross-check `4.3e−19 A`, exit 0 | **PASS** · รันจริงรอบนี้ |

ข้อสังเกต V2c: `I_DSS` ที่ขอบบนยังแก้ได้และ residual อยู่ในเกณฑ์ — ไม่ใช่ค่าที่ต้องสงสัยเอง
(เป็นผลจาก solver ไม่ใช่มือคำนวณ)

### V3 — Extreme / Out-of-range / Warning Cases

| เคสย่อย | Input (พร้อมหน่วย) | Pass Criteria | ผลจริง (รอบนี้) | สถานะ |
|---------|--------------------|---------------|-----------------|-------|
| V3a Ohmic (warning) | `V_DD = 6 V` (อื่น ๆ ตาม J4) | `region = ohmic`, `model_valid = False`, มี WARNING ระบุค่า, exit 3 | `WARNING: V_DS (0.000 V) < V_GS - V_P (2.000 V); ...`, exit 3 | **PASS** · รันจริงรอบนี้ (ยืนยัน J5/S3 ซ้ำ) |
| V3b `V_P > 0` | `--vp-V 1` | exit 2, ข้อความระบุ `V_P` ต้องติดลบ, ไม่มี traceback | `ERROR: V_P must be negative and within [-20, -0.1] V (got 1.000 V); ...`, exit 2 | **PASS** · รันจริงรอบนี้ |
| V3c `R_S = 0` | `--rs-kohm 0` | exit 2, ข้อความระบุ `R_S`, ไม่มี `ZeroDivisionError` | `ERROR: R_S must be greater than 0 and at most 100 kOhm; ... (got 0.000000 kOhm)`, exit 2 | **PASS** · รันจริงรอบนี้ |
| V3d `V_GS > 0` | `--vgs-V 0.5` | exit 2 (`ModelLimitError`), ไม่คืนตัวเลข | `ERROR: V_GS = 0.500 V is above 0 V; outside the Shockley model range ...`, exit 2 | **PASS** · รันจริงรอบนี้ |
| V3e `V_DD` นอกช่วงสัญญา | `--vdd-V 50` | exit 2 | `ERROR: V_DD must be within [1, 30] V (got 50.000 V)`, exit 2 | **PASS** · รันจริงรอบนี้ |

### V4 — Sensitivity / Parameter Variation

วิธี: เปลี่ยนพารามิเตอร์ทีละตัวจากฐาน J4 (`I_DSS = 8 mA`, `V_P = −4 V`, `V_DD = 15 V`,
`R_D = 2 kΩ`, `R_S = 1 kΩ`) ผ่าน `solve_q_point` โดยตรง — รันจริงรอบนี้ทุกแถว

| พารามิเตอร์ที่เปลี่ยน | ค่า | `I_DQ` (mA) | `V_GSQ` (V) | `V_DSQ` (V) | Region |
|----------------------|------|-------------|-------------|-------------|--------|
| `R_S` | 0.5 kΩ | 3.0557 | −1.5279 | 7.361 | saturation |
| | **1.0 kΩ (ฐาน)** | **2.0000** | **−2.0000** | **9.000** | saturation |
| | 2.0 kΩ | 1.2192 | −2.4384 | 10.123 | saturation |
| | 4.0 kΩ | 0.7035 | −2.8139 | 10.779 | saturation |
| `R_D` | 1.0 kΩ | 2.0000 | −2.0000 | 11.000 | saturation |
| | **2.0 kΩ (ฐาน)** | **2.0000** | **−2.0000** | **9.000** | saturation |
| | 4.0 kΩ | 2.0000 | −2.0000 | 5.000 | saturation |
| | 6.0 kΩ | 2.0000 | −2.0000 | 1.000 | **ohmic + WARNING** |
| `V_DD` | 15 / 12 / 9 V | 2.0000 ทุกค่า | −2.0000 | 9.000 / 6.000 / 3.000 | saturation |
| | 8.3 V | 2.0000 | −2.0000 | 2.300 | saturation + **marginal WARNING** |
| | 6.0 V | 2.0000 | −2.0000 | 0.000 | **ohmic + WARNING** |
| `I_DSS` | 4 mA | 1.5279 | −1.5279 | 10.416 | saturation |
| | 16 mA | 2.4384 | −2.4384 | 7.685 | saturation |
| `V_P` | −2 V | 1.2192 | −1.2192 | 11.342 | saturation |
| | −6 V | 2.5876 | −2.5876 | 7.237 | saturation |
| | −8 V | 3.0557 | −3.0557 | 5.833 | saturation |

**Pass Criteria (V4):** ทิศทางการเปลี่ยนแปลงตรงฟิสิกส์ของ self-bias และแบบจำลอง:
(1) `R_S` เพิ่ม → `I_DQ` ลดแบบ monotonic; (2) ใน saturation `I_DQ` ไม่ขึ้นกับ `R_D`/`V_DD`
(ผลของ `λ = 0`) แต่ `V_DSQ` เปลี่ยนตาม และเมื่อหลุดเงื่อนไข `V_DS ≥ V_GS−V_P` ต้องพลิกเป็น
`ohmic` พร้อม WARNING; (3) `I_DSS`/`|V_P|` เพิ่ม → `I_DQ` เพิ่มแบบ sub-linear (feedback ผ่าน `R_S`)
**ผลจริง:** ตรงทั้ง 3 ข้อตามตารางด้านบน — **PASS** · รันจริงรอบนี้

ข้อสังเกต: แถว `R_S = 0.5 kΩ` ให้ค่าเดียวกับ `V_P = −8 V` (3.0557 mA) เพราะสเกล
`I_D·R_S/|V_P|` เท่ากัน — เป็นความสอดคล้องภายในของสมการ ไม่ใช่ข้อผิดพลาด

### สถานะการยืนยันโดยรวม (อะไรรันจริงแล้ว / อะไรต้องยืนยันซ้ำ)

| กลุ่มหลักฐาน | สถานะ |
|--------------|-------|
| V1–V4 (§8 นี้) | **รันจริงรอบตรวจสอบนี้** ทุกเคส |
| J1–J6 (§2) | รันจริงในรอบก่อนหน้า; ค่าหลัก (J2 cutoff, J4, J5 ohmic) **ยืนยันซ้ำในรอบนี้** ผ่าน V1/V2a/V3a ค่าเดียวกัน |
| T1–T3 (§6) | รันจริงรอบก่อนหน้า; **ยืนยันซ้ำรอบนี้** (`run_transfer.py` ค่าเริ่มต้นให้ค่าเดิมทุกบรรทัด, exit 0) |
| S1–S3 (§7) | รันจริงรอบก่อนหน้า; ยืนยันซ้ำบางส่วนรอบนี้ (V2b margin 0.500 V ไม่มี warning, V3a ohmic) — โค้ด solver ไม่เปลี่ยนหลังรัน S |
| ชุดทดสอบรวม | **รันจริงรอบนี้: 75 passed** (`pytest -q`) |
| ขนาดไฟล์ PNG | ตรวจจากไฟล์จริงรอบนี้: `transfer_curve.png` 66,303 B, `transfer_model.png` 58,966 B, `self_bias.png` 66,303 B — **ต้องยืนยันซ้ำ** ถ้า regenerate กราฟด้วย matplotlib คนละเวอร์ชัน (ขนาดเปลี่ยนได้แม้ภาพเหมือนเดิม) |
| จำนวน tests ในเอกสาร | 75 — **ต้องยืนยันซ้ำ** (`pytest -q`) ทุกครั้งที่เพิ่ม/แก้ test ก่อนส่ง |

---

## 9. รายการไฟล์หลักฐานก่อน Commit / Push / ส่ง Moodle

| ไฟล์ | หน้าที่ | สถานะ ณ รอบตรวจสอบนี้ |
|------|--------|------------------------|
| `docs/ideas.md` | Before AI + AI Review (§2, §2.1) | ⚠️ **ส่วน Before AI ยังว่าง** — เจ้าของโปรเจกต์ต้องกรอกเองก่อนส่ง Moodle (AI ห้ามแต่งแทน) |
| `docs/design.md` | Requirements, I/O Contract, Diagrams, Decisions D1–D13, AC | ✅ ครบและตรงโค้ด |
| `docs/validation.md` | ไฟล์นี้: J/T/S + V1–V4 + checklist | ✅ อัปเดตรอบนี้ |
| `src/jfet_model.py`, `src/units.py` | โมดูลคำนวณ + แปลงหน่วย | ✅ |
| `src/self_bias.py` | Solver + region + marginal warning | ✅ |
| `src/plots.py`, `src/transfer_plot.py` | กราฟ (Q-point / Transfer-only) | ✅ |
| `src/cli.py` | CLI authoritative (exit 0/2/3, JSON) | ✅ |
| `scripts/run_transfer.py`, `scripts/run_self_bias.py` | สคริปต์เดโม/ตัวอย่าง | ✅ |
| `tests/` (7 ไฟล์) + `conftest.py` | pytest 75 tests | ✅ รันจริงรอบนี้ |
| `outputs/*.png` (3 ไฟล์) | กราฟจากข้อมูลจริง | ✅ มีอยู่จริง ขนาดตาม §8 |
| `README.md`, `requirements.txt`, `AGENTS.md`, `.gitignore` | วิธีใช้/dependency/กติกา | ✅ |

### คำสั่ง git ตรวจสอบสถานะก่อน push (รันจาก root ของ repo)

```powershell
git status --short          # ต้องสะอาด (หรือเห็นเฉพาะไฟล์ที่ตั้งใจ commit)
git branch -vv              # ปัจจุบัน: main @ 3f2f873, feat/lab5-jfet-analyzer @ b904463
git log --oneline -5        # ดูประวัติล่าสุด
git diff --stat             # สรุปการเปลี่ยนแปลงที่ยังไม่ commit
git remote -v               # ปัจจุบัน: ว่าง (ยังไม่มี remote)
```

### ขั้นตอน push เมื่อได้ URL repo จาก GitHub (ทำครั้งเดียว)

```powershell
git remote add origin <URL_REPO_GITHUB>   # เช่น https://github.com/<user>/<repo>.git
git push -u origin main
```

> หมายเหตุ: repo บน GitHub ต้องสร้างแบบ **empty repository** (ไม่ต้องติ๊ก README/.gitignore
> อัตโนมัติ) เพื่อไม่ให้มี commit คนละสายกับ local · โปรเจกต์เดี่ยวไม่จำเป็นต้องเปิด PR

### ขั้นตอนส่ง Moodle หลัง push

```powershell
git rev-parse HEAD    # คัดลอก SHA นี้ไปส่งใน Moodle พร้อม repo URL
git status --short    # ต้องไม่มี output (tree สะอาด) จึงค่อย push/ส่ง
```

ส่ง 2 อย่างใน Moodle: (1) URL ของ GitHub repository, (2) commit SHA จาก `git rev-parse HEAD`

---

## 10. Submission Test Cases (TC1–TC4) — เจ้าของต้องเทียบคำนวณมือเอง

> คอลัมน์ Expected อ้างอิงการคำนวณมือใน §3 ของไฟล์นี้ — **ทุกแถวต้องให้เจ้าของโปรเจกต์
> คำนวณด้วยเครื่องคิดเลข/มือของตนเองเทียบอีกครั้ง** และรันคำสั่งซ้ำตาม §1 ในรันสุดท้ายก่อนส่ง
> คอลัมน์ Actual มาจากรันจริงรอบเอกสารนี้ (2026-12-15) · suite รวม 75 passed

| Case ID / Name | Input (พร้อมหน่วย) | Expected / Reference | Actual (รันจริง) | Status |
|---|---|---|---|---|
| **TC1** Transfer characteristic | `IDSS = 8 mA`, `VP = −4 V` | `ID(0)=8.000 mA`, `ID(VP)=0.000 mA`, `ID(−2 V)=2.000 mA` (§3.1) — **รอเทียบคำนวณมือเจ้าของ** | `8.000 / 0.000 / 2.000 mA`, กราฟมี Title/แกน/legend/grid, exit 0 | **PASS** (รันจริง) · มือยืนยันซ้ำ |
| **TC2** Normal self-bias Q-point | `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=−4 V` | `IDQ=2.000 mA, VGSQ=−2.000 V, VDSQ=9.000 V`, saturation, residual ≤ `1e-9 A` (§3.2) — **รอเทียบคำนวณมือเจ้าของ** | ค่าเดียวกันทุกตัว, `Region saturation`, exit 0 | **PASS** (รันจริง) · มือยืนยันซ้ำ |
| **TC3** Low-VDD warning / model-limit | จาก TC2 เปลี่ยน `VDD = 6 V` เท่านั้น | `VDSQ = 0.000 V`, `VDS < VGS−VP` → WARNING + `model_valid=False`, exit 3 — **รอเทียบคำนวณมือเจ้าของ** | `WARNING: V_DS (0.000 V) < V_GS - V_P (2.000 V); ...`, exit 3 | **PASS** (รันจริง) · มือยืนยันซ้ำ |
| **TC4** Invalid / out-of-range input | `VP = +1 V` (ผิดเครื่องหมาย N-channel) | ปฏิเสธ exit 2 พร้อมข้อความ ไม่มี traceback — **รอเทียบสเปก §4.1 ด้วยตนเอง** | `ERROR: V_P must be negative and within [-20, -0.1] V...`, exit 2 | **PASS** (รันจริง) · มือยืนยันซ้ำ |

คำสั่งเฉพาะเคส (รันจาก root):

```powershell
.\.venv\Scripts\python scripts\run_transfer.py --idss-mA 8 --vp-V -4
.\.venv\Scripts\python src\cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1
.\.venv\Scripts\python src\cli.py --vdd-V 6
.\.venv\Scripts\python src\cli.py --vp-V 1
```
