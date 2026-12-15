# N-channel JFET Analyzer (ENG29 2121 · Lab 05)

โปรแกรม Python สำหรับวิเคราะห์ **DC Transfer Characteristic** และหา **Q-point ของวงจร Self-Bias**
ของ N-channel JFET หนึ่งตัวตามแบบจำลอง Shockley พร้อมตรวจสอบคำตอบ (residual, cross-check,
operating region) และวาดกราฟที่มีหน่วยกำกับ

โครงงานนี้เป็นงานเดี่ยวของ Lab 05 และสร้างใหม่แยกจาก BJT Simulator (Lab 2–4) โดยไม่มีการนำโค้ดเดิมมาใช้

## Features

- Transfer Curve `I_D(V_GS)` ตั้งแต่ `V_GS = V_P` ถึง `0 V`
- Self-Bias Q-point (`I_DQ`, `V_GSQ`, `V_DSQ`, `V_D`, `V_S`) ด้วยวิธี Bisection
- ตรวจสอบคำตอบด้วย residual, ผลต่างกับ closed-form quadratic และเงื่อนไข `V_DS ≥ V_GS − V_P`
- Warning + exit code เมื่อแบบจำลองไม่ครอบคลุม (ohmic / `V_GS > 0`)
- CLI (`--json` ได้) และกราฟ PNG

## ติดตั้ง

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

ต้องใช้ Python 3.12 ขึ้นไป (พัฒนาและทดสอบบน 3.12.7)

## รัน

```powershell
.\.venv\Scripts\python src\cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1
```

| Flag | หน่วย | ความหมาย | ค่าเริ่มต้น |
|------|-------|----------|-------------|
| `--idss-mA` | mA | `I_DSS` (ต้อง > 0 และ ≤ 100) | `8.0` |
| `--vp-V` | V | `V_P = V_GS(off)` (ต้องติดลบ, −20…−0.1) | `-4.0` |
| `--vdd-V` | V | `V_DD` (1…30) | `15.0` |
| `--rd-kohm` | kΩ | `R_D` (0…100) | `2.0` |
| `--rs-kohm` | kΩ | `R_S` (ต้อง > 0 และ ≤ 100) | `1.0` |
| `--curve-points` | – | จำนวนจุดของ Transfer Curve (11…1001) | `101` |
| `--vgs-V` | V | ประเมิน `I_D` ที่ `V_GS` ที่กำหนด (ไม่บังคับ) | – |
| `--json` | – | แสดงผลเป็น JSON | ปิด |
| `--save-plot` | – | บันทึก `outputs/transfer_curve.png` | ปิด |

### ตัวอย่างผลรันจริง (J4)

```
JFET Self-Bias Analysis
  Model        : N-channel JFET, Shockley square-law (lambda = 0)
  I_DSS        : 8.000 mA
  V_P          : -4.000 V
  V_DD         : 15.000 V
  R_D          : 2.000 kOhm
  R_S          : 1.000 kOhm

Q-POINT
  I_DQ         : 2.000 mA
  V_GSQ        : -2.000 V
  V_DSQ        : 9.000 V
  V_D          : 11.000 V
  V_S          : 2.000 V

VERIFICATION
  Region       : saturation
  Saturation   : V_DS (9.000 V) >= V_GS - V_P (2.000 V)  -> PASS
  Residual     : 0.0e+00 A  (limit 1e-09 A)  -> PASS
  Cross-check  : bisection vs quadratic delta = 0.0e+00 A  -> PASS
Plot saved   : outputs\transfer_curve.png
```

### Exit codes

| Code | ความหมาย |
|------|----------|
| `0` | สำเร็จ และ Q-point อยู่ในย่าน saturation |
| `2` | อินพุตไม่ถูกต้อง หรือ `V_GS` ที่ขออยู่นอกขอบเขตแบบจำลอง |
| `3` | แก้สมการได้แต่ผลไม่ผ่านการตรวจ (ohmic หรือ cross-check เกิน 1e-9 A) → มี Warning |

ตัวอย่างกรณีที่แบบจำลองไม่ครอบคลุม (`--vdd-V 6`):

```
  Saturation   : V_DS (0.000 V) >= V_GS - V_P (2.000 V)  -> FAIL
WARNING: V_DS (0.000 V) < V_GS - V_P (2.000 V); the JFET is in the ohmic region, which the Shockley model in this lab does not cover
```

## โมดูล Transfer Model (ไม่ใช้ Self-Bias)

สคริปต์เดโมสำหรับขั้น Transfer Characteristic อย่างเดียว — แยกฟังก์ชันคำนวณ (`jfet_model.py`)
ออกจากส่วนพล็อต (`transfer_plot.py`) ชัดเจน และ **ไม่ import `self_bias`** เลย

```powershell
.\.venv\Scripts\python scripts\run_transfer.py
```

| Flag | หน่วย | ความหมาย | ค่าเริ่มต้น |
|------|-------|----------|-------------|
| `--idss-mA` | mA | `I_DSS` (ต้อง > 0 และ ≤ 100) | `8.0` |
| `--vp-V` | V | `V_P = V_GS(off)` (ต้องติดลบ, −20…−0.1) | `-4.0` |
| `--curve-points` | – | จำนวนจุดของ Transfer Curve (11…1001) | `101` |
| `--vgs-V` | V | ประเมิน `I_D` ที่ `V_GS` ที่กำหนด (ไม่บังคับ) | – |
| `--out` | – | ไฟล์ PNG ปลายทาง | `outputs/transfer_model.png` |

ตัวอย่างผลรันจริง (ค่าเริ่มต้น):

```
Transfer Model - N-channel JFET (Shockley square-law, lambda = 0)
  Defaults source : docs/design.md section 4.1 (values printed below)

PARAMETERS
  I_DSS        : 8.000 mA
  V_P          : -4.000 V
  V_GS range   : -4.000 V to 0.000 V
  Curve points : 101

RESULTS
  I_D at V_GS = 0.000 V (I_DSS)   : 8.000 mA
  I_D at V_GS = -4.000 V (cutoff) : 0.000 mA
  I_D at V_GS = -2.000 V (V_P/2)  : 2.000 mA
  Curve maximum                    : 8.000 mA
  Curve minimum                    : 0.000 mA
Plot saved   : outputs\transfer_model.png
```

กราฟ `outputs/transfer_model.png` มี Title, แกน `V_GS (V)`, แกน `I_D (mA)`, Legend และ Grid;
marker คือจุดที่โมเดลกำหนด: `(V_P, 0)`, `(0, I_DSS)`, `(V_P/2, I_DSS/4)`
Exit code: `0` สำเร็จ, `2` อินพุตไม่ผ่าน

## สคริปต์เดโม Self-Bias Solver

```powershell
.\.venv\Scripts\python scripts\run_self_bias.py            # showcase 3 เคส
.\.venv\Scripts\python scripts\run_self_bias.py --single --vdd-V 12 --save-plot
```

โหมด showcase ใช้วงจร J4 เดิม (`I_DSS = 8 mA`, `V_P = −4 V`, `R_D = 2 kΩ`, `R_S = 1 kΩ`)
เปลี่ยนเฉพาะ `V_DD` เพื่อแสดง 3 สถานะ:

| เคส | `V_DD` | Region | ผลที่เห็น |
|-----|--------|--------|-----------|
| Normal (J4) | 15 V | `saturation` | `I_DQ 2.000 mA`, `V_DSQ 9.000 V`, margin `7.000 V`, ไม่มี warning |
| Marginal | 8.3 V | `saturation` | `V_DSQ 2.300 V`, margin `0.300 V` → WARNING บอกว่าใกล้ขอบ ohmic |
| Ohmic (J5) | 6 V | `ohmic` | `V_DSQ 0.000 V`, `model_valid=False` → WARNING + ข้อความระบุว่าโมเดลไม่ครอบคลุม |

- `--single` รันวงจรเดียวจาก flags (ค่าเริ่มต้นเดียวกับ CLI ในตารางด้านบน)
- `--save-plot` บันทึกกราฟ (Transfer + load line + Q marker) ไป `--out` (เริ่มต้น `outputs/self_bias.png`)
- Exit code ของสคริปต์เดโม: `0` = คำนวณครบทุกเคส (warning ยังแสดงใน output), `2` = อินพุตไม่ถูกต้อง — สัญญา exit `0/2/3` ที่ใช้ตัดสินผลยังอยู่ที่ `src/cli.py` เหมือนเดิม

## หน่วยและการแปลง (Unit Conventions)

- CLI รับหน่วยวิศวกรรม: กระแส **mA**, ความต้านทาน **kΩ**, แรงดัน **V**
- ภายในคำนวณเป็น SI ทั้งหมด (**A, V, Ω**) — แปลงที่ขอบอินพุตจุดเดียวใน `src/units.py`
  (`mA ÷ 1000 → A`, `kΩ × 1000 → Ω`) ไม่มีการคูณหน่วยปนกันในการคำนวณ
- ผลลัพธ์แสดงกลับเป็น mA/V/kΩ พร้อมหน่วยทุกค่า; `VP` ใช้สัญลักษณ์ `V_GS(off)` (ติดลบเสมอสำหรับ N-channel)

## การทดสอบ

```powershell
.\.venv\Scripts\python -m pytest -q
```

ผลจริงล่าสุด: **75 passed** (units, model, solver, plot, CLI, transfer-only, self-bias demo)

## โครงสร้าง

```
src/units.py          แปลงหน่วยที่ขอบ (mA ↔ A, kΩ ↔ Ω)
src/jfet_model.py     Shockley model, cutoff, model-limit, transfer curve
src/self_bias.py      bisection solver, quadratic cross-check, region/residual
src/plots.py          transfer curve + load line + Q marker (PNG)
src/transfer_plot.py  Transfer-only plot (ไม่มี Q-point/load line)
src/cli.py            CLI, JSON, exit codes
scripts/run_transfer.py  เดโม Transfer Model: พิมพ์ค่าพร้อมหน่วย + บันทึกกราฟ
scripts/run_self_bias.py เดโม Self-Bias: showcase Normal/Marginal/Ohmic + warning
tests/                pytest ตาม Acceptance Criteria
docs/ideas.md         ไอเดียก่อนใช้ AI + ผล review
docs/design.md        requirements, I/O contract, architecture
docs/validation.md    ผลตรวจ J1–J6, T1–T3 และ S1–S3 จากรันจริง
outputs/              กราฟที่สร้างจากการรันจริง
```

## แบบจำลองและข้อจำกัด

- `I_D = I_DSS (1 − V_GS/V_P)²` ในย่าน `V_P ≤ V_GS ≤ 0`; `V_GS ≤ V_P` → `I_D = 0`; `V_GS > 0` → error
- ไม่มี channel-length modulation (Early effect), อุณหภูมิคงที่, `I_G ≈ 0`, ไม่มี breakdown
- ไม่จำลองย่าน ohmic: ถ้า `V_DS < V_GS − V_P` โปรแกรมจะเตือนและไม่ถือว่าเป็น Q-point ที่เชื่อถือได้
- `V_P` ใช้สัญลักษณ์ `V_GS(off)` (ค่าติดลบ) ไม่ใช่ค่าขนาดบวก
- ตัวเลขทั้งหมดเป็นผลของแบบจำลองอุดมคติ ไม่ใช่ข้อมูลวัดจากอุปกรณ์จริง
