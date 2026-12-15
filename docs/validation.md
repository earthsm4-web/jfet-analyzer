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
