# Lab 5 — N-channel JFET Analyzer · Requirements & Design

> เอกสารนี้เป็นส่วนหนึ่งของงาน CLO3 (Software Design) ของ ENG29 2121 Lab 05
> โปรเจกต์ใหม่แยกจาก BJT Simulator โดยสิ้นเชิง ไม่มีการอ้างอิงหรือนำโค้ดเดิมมาใช้

---

## 1. Problem Statement

นักศึกษาวิศวกรรมไฟฟ้าต้องตรวจสอบจุดทำงาน DC ของวงจร N-channel JFET Self-Bias ซึ่งแก้ด้วยมือได้ยากเพราะสมการ Shockley เป็นกำลังสองและจุดทำงานคือรากที่ต้องสอดคล้องทั้งเส้น Transfer Curve และเส้น Self-Bias load line (`V_GS = -I_D·R_S`) พร้อมกัน เครื่องคิดเลขทั่วไปให้ตัวเลขแต่ไม่บอกว่า **รากที่ได้อยู่ในย่าน Saturation จริงหรือไม่** และไม่เตือนเมื่อสมการ Shockley ใช้ไม่ได้

โปรแกรมนี้จึงรับพารามิเตอร์ของ JFET และวงจร แล้ว

1. สร้างชุดข้อมูล Transfer Curve `I_D(V_GS)` ในย่านที่แบบจำลองใช้ได้
2. แก้หาจุดตัดของ Transfer Curve กับ Self-Bias line เพื่อให้ได้ `I_DQ`, `V_GSQ`, `V_DSQ`
3. **ตรวจสอบคำตอบ** ด้วย residual ของสมการ, การเทียบวิธีแก้สองวิธี และเงื่อนไข `V_DS ≥ V_GS − V_P`
4. แสดงผลเป็นข้อความ CLI และกราฟที่มีหน่วยกำกับครบ

ผู้ใช้คือ นักศึกษา/ผู้สอนที่ต้องการตรวจการบ้านหรือออกแบบไบอัส และต้องตรวจย้อนกลับได้ว่าคำตอบนั้นเชื่อถือได้หรือไม่

---

## 2. Goals / Non-goals

**Goals**

- คำนวณ Transfer Characteristic และ Self-Bias Q-point ของ N-channel JFET 1 ชนิดได้ถูกต้องและตรวจสอบได้
- ทุกผลลัพธ์มีหน่วย และทุกกรณีที่แบบจำลองใช้ไม่ได้ต้องมี Warning ชัดเจน ไม่รายงานเป็นค่าที่เชื่อถือได้
- เอกสาร (requirements, contract, architecture, validation) สอดคล้องกับโค้ดจริง

**Non-goals (Out-of-Scope)**

- AC analysis, frequency response, Bode plot, transient
- MOSFET, P-channel JFET, JFET หลายตัว/หลาย stage
- Web UI, GUI, Flask, ngspice, Playwright, database
- การวัดค่าจริงจากฮาร์ดแวร์ หรือ curve tracer
- Channel-length modulation / Early effect, temperature dependence, gate current, breakdown, ohmic-region model

---

## 3. Scope & Model Limitations

### 3.1 สมการที่ใช้

Shockley square-law ในย่าน Saturation/Pinch-off:

```
I_D = I_DSS · (1 − V_GS / V_P)²        สำหรับ  V_P ≤ V_GS ≤ 0   (V_P < 0)
I_D = 0                                สำหรับ  V_GS ≤ V_P        (Cutoff)
V_GS > 0                               → แจ้ง Model Limit (ไม่อยู่ในขอบเขต Lab นี้)
```

Self-Bias (Gate ต่อกราวด์ผ่าน `R_G`, `I_G ≈ 0`):

```
V_G ≈ 0 V
V_S = I_D · R_S
V_GS = −I_D · R_S
V_D = V_DD − I_D · R_D
V_DS = V_DD − I_D · (R_D + R_S)
```

เงื่อนไข Saturation ของ N-channel JFET (ต้องตรวจทุกครั้ง):

```
V_DS ≥ V_GS − V_P
```

### 3.2 ข้อจำกัดของแบบจำลอง (ต้องแสดง/อ้างอิงในผลลัพธ์และเอกสาร)

| # | ข้อจำกัด | ผลต่อผลลัพธ์ |
|---|----------|--------------|
| L1 | ไม่มี Channel-length modulation / Early effect (`λ = 0`) | `I_D` ไม่เปลี่ยนตาม `V_DS` ในย่าน saturation ค่าที่ได้จึงเป็นค่าอุดมคติ |
| L2 | Shockley เป็น square-law approximation ไม่ใช่ข้อมูลวัดจริง | ค่า `I_DSS`, `V_P` ต้องมาจาก datasheet/การวัดของผู้ใช้ |
| L3 | อุณหภูมิคงที่ (ไม่มีการชดเชย `V_P`, `I_DSS` ตามอุณหภูมิ) | ใช้ได้ที่อุณหภูมิอ้างอิงเดียว |
| L4 | `I_G ≈ 0` (Gate current ละเลย) | ใช้กับ JFET ที่ Gate junction reverse-biased เท่านั้น |
| L5 | ไม่ครอบคลุมย่าน Ohmic/Triode | หาก `V_DS < V_GS − V_P` โปรแกรมเตือนว่าแบบจำลองไม่ครอบคลุม ไม่คำนวณต่อ |
| L6 | ไม่มี Breakdown / Gate current สูง / P-channel | นอกขอบเขต |
| L7 | สัญลักษณ์ `V_P < 0` (เท่ากับ `V_GS(off)`) | ต้องไม่ป้อน `|V_P|` เป็นค่าบวก |

---

## 4. Functional Requirements

| ID | Requirement | Input | Output |
|----|-------------|-------|--------|
| FR-01 | คำนวณกระแส Drain ตาม Shockley ที่ `V_GS` ใด ๆ ในย่าน valid | `idss`, `vp`, `vgs` | `id` (mA) หรือ Cutoff / Model-Limit error |
| FR-02 | สร้างชุดข้อมูล Transfer Curve ตั้งแต่ `V_GS = V_P` ถึง `V_GS = 0` | `idss`, `vp`, จำนวนจุด `n` | ชุด `(V_GS, I_D)` จำนวน `n` จุด สำหรับวาดกราฟ |
| FR-03 | แก้หา Q-point ของ Self-Bias ด้วยวิธี Bisection บน `f(I_D) = I_D − I_DSS(1 + I_D·R_S/V_P)²` | `vdd, rd, rs, idss, vp` | `I_DQ, V_GSQ, V_DSQ, V_D, V_S` |
| FR-04 | ตรวจสอบคำตอบ: residual ของสมการ, ผลต่างกับคำตอบ closed-form (quadratic), และเงื่อนไข saturation | ผลจาก FR-03 | `residual`, `cross_check_delta`, `region`, `model_valid` |
| FR-05 | แจ้ง Warning เมื่อ `V_DS < V_GS − V_P` หรือ `V_GS` อยู่นอกช่วง พร้อมไม่รายงานค่าเป็น Q-point ที่เชื่อถือได้ | ผลจาก FR-04 | ข้อความ Warning + exit code 3 |
| FR-06 | ปฏิเสธอินพุตที่ไม่ถูกต้อง (เช่น `I_DSS ≤ 0`, `V_P ≥ 0`, `R_S ≤ 0`, ค่าไม่ใช่ตัวเลข) ด้วยข้อความภาษาไทย/อังกฤษที่อ่านรู้เรื่อง | ค่าจาก CLI | ข้อความ error + exit code 2 (ไม่มี traceback) |
| FR-07 | แสดงผลเป็นข้อความ CLI (และ JSON ด้วย `--json`) และบันทึกกราฟ `outputs/transfer_curve.png` ที่มี Transfer Curve, Self-Bias load line, จุด Q และหน่วยบนแกน | ผลจาก FR-01…FR-05 | ข้อความ + ไฟล์ PNG |

---

## 5. Non-functional Requirements

| ID | Requirement |
|----|-------------|
| NFR-01 | **หน่วย**: การคำนวณภายในใช้ SI (A, V, Ω) ทั้งหมด การแปลงจาก mA/kΩ เกิดที่ `units.py` จุดเดียว และทุกค่าที่แสดงต้องมีหน่วยกำกับ |
| NFR-02 | **ความถูกต้องเชิงตัวเลข**: residual ของสมการ Shockley ≤ `1e-9 A` และผลต่างระหว่าง Bisection กับ closed-form ≤ `1e-9 A` ในกรณีปกติ |
| NFR-03 | **ความอ่านง่าย/บำรุงรักษา**: แยกโมดูลตามหน้าที่, ทุกฟังก์ชันคำนวณมี type hints + docstring ที่ระบุหน่วย, ไม่มี dependency นอก `matplotlib` (runtime) และ `pytest` (dev) |
| NFR-04 | **ความเร็ว/ขนาด**: รันจบภายใน 5 วินาทีบนเครื่องนักศึกษา, ไฟล์กราฟมีขนาด > 0 และเปิดได้ด้วย image viewer มาตรฐาน |
| NFR-05 | **ตรวจสอบได้**: ทุกกรณีใน `docs/validation.md` ต้องมี Observed value ที่คัดลอกมาจากการรันจริง และต้องมี test ที่ครอบคลุมกรณีนั้น |

---

## 6. Acceptance Criteria

> ค่าคาดหมายด้านล่างคำนวณมือจากสมการใน §3.1 (แสดงการแทนค่าใน `docs/validation.md`)
> ค่า Observed ต้องมาจากการรันโปรแกรมจริงเท่านั้น ห้ามคัดลอกค่าคาดหมายไปใส่เป็นผล

| ID | Given | When | Then (เกณฑ์ผ่าน) |
|----|-------|------|------------------|
| AC-01 | `I_DSS = 8 mA`, `V_P = −4 V` | ประเมินที่ `V_GS = 0 V` | `I_D = 8.000 mA` คลาดเคลื่อน ≤ `1e-9 A` |
| AC-02 | ค่าเดิม | ประเมินที่ `V_GS = V_P = −4 V` | `I_D = 0 mA` และรายงาน `cutoff` (ไม่ใช่ผลจาก quadratic) |
| AC-03 | ค่าเดิม | ประเมินที่ `V_GS = −2 V` | `I_D = 2.000 mA` (มือ: `8·(1−0.5)² = 2 mA`) คลาดเคลื่อน ≤ `1e-9 A` |
| AC-04 | `V_DD = 15 V`, `R_D = 2 kΩ`, `R_S = 1 kΩ`, `I_DSS = 8 mA`, `V_P = −4 V` | แก้ Q-point | `I_DQ = 2.000 mA`, `V_GSQ = −2.000 V`, `V_DSQ = 9.000 V`, `region = saturation`, `residual ≤ 1e-9 A`, `|bisection − quadratic| ≤ 1e-9 A` |
| AC-05 | เปลี่ยนเฉพาะ `V_DD = 6 V` จาก AC-04 | แก้ Q-point | `V_DSQ = 0.000 V`, เงื่อนไข `V_DS ≥ V_GS − V_P` เป็นเท็จ → `model_valid = false`, มี Warning, exit code 3 |
| AC-06 | `V_P = +1 V` | รัน CLI | exit code 2, ข้อความบอกว่า `V_P` ต้องติดลบ, ไม่มี traceback |
| AC-07 | `V_GS = +0.5 V` | ประเมินกระแส | โยน `ModelLimitError` (ข้อความ: นอกขอบเขตแบบจำลอง) ไม่คืนตัวเลข |
| AC-08 | `I_DSS = 0 mA` | รัน CLI | exit code 2, ข้อความบอก `I_DSS` ต้องมากกว่า 0 |
| AC-09 | `R_S = 0 kΩ` | รัน CLI | exit code 2, ข้อความระบุว่า Self-Bias ต้องมี `R_S > 0` (นอกขอบเขต) |
| AC-10 | อินพุต AC-04 | รันด้วย `--save-plot` | ไฟล์ `outputs/transfer_curve.png` ถูกสร้างจริง, ขนาด > 10 kB, แกนมีข้อความ `V_GS (V)` และ `I_D (mA)` และมีจุด Q |

---

## 7. Input / Output Contract

### 7.1 Input (CLI flags และฟังก์ชัน)

| ชื่อ | ชนิด | หน่วยที่รับ | ขอบเขตที่ยอมรับ | ค่าเริ่มต้น | Validation |
|------|------|-------------|------------------|-------------|------------|
| `idss_ma` (`--idss-mA`) | float | mA | `(0, 100]` | `8.0` | ต้อง > 0 |
| `vp_v` (`--vp-V`) | float | V | `[−20, −0.1]` | `−4.0` | ต้อง < 0 (สัญลักษณ์ `V_GS(off)`) |
| `vdd_v` (`--vdd-V`) | float | V | `[1, 30]` | `15.0` | ต้อง > 0 |
| `rd_kohm` (`--rd-kohm`) | float | kΩ | `[0, 100]` | `2.0` | ต้อง ≥ 0 |
| `rs_kohm` (`--rs-kohm`) | float | kΩ | `(0, 100]` | `1.0` | ต้อง > 0 (Self-Bias ต้องมี `R_S`) |
| `curve_points` (`--curve-points`) | int | – | `[11, 1001]` | `101` | จำนวนจุดของกราฟ |
| `vgs_v` (`--vgs-V`, optional) | float | V | `(−∞, 0]` ตามแบบจำลอง | ไม่มี | ใช้ประเมิน `I_D` จุดเดียว (ถ้าให้มา) |
| `json_out` (`--json`) | flag | – | – | ปิด | แสดงผลเป็น JSON |
| `save_plot` (`--save-plot`) | flag | – | – | ปิด | บันทึกกราฟลง `outputs/transfer_curve.png` |

**การแปลงหน่วย (ที่ขอบเดียว, ใน `units.py`)**

```
I_DSS [A] = idss_ma × 1e-3
R_D, R_S [Ω] = kΩ × 1e3
```

### 7.2 Output

**ข้อความ CLI (ค่า default)**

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
  Residual     : 0.0e+00 A  (limit 1e-9 A)  -> PASS
  Cross-check  : bisection vs quadratic delta = ... A  -> PASS
```

**โครงสร้างข้อมูล (JSON / dataclass)**

| field | ชนิด | หน่วย | ความหมาย |
|-------|------|-------|----------|
| `id_q_a` / `id_q_ma` | float | A / mA | กระแส Drain ที่ Q |
| `vgs_q_v` | float | V | `V_GS` ที่ Q |
| `vds_q_v` | float | V | `V_DS` ที่ Q |
| `vd_v`, `vs_v` | float | V | แรงดันที่ Drain / Source เทียบกราวด์ |
| `region` | str | – | `saturation` / `ohmic` / `cutoff` |
| `model_valid` | bool | – | ผลรวมของการตรวจเงื่อนไขแบบจำลอง |
| `residual_a` | float | A | `I_DQ − I_DSS(1 − V_GSQ/V_P)²` |
| `cross_check_delta_a` | float | A | ผลต่าง Bisection กับ closed-form |
| `warnings` | list[str] | – | ข้อความเตือนทั้งหมด |

**Exit codes**: `0` = สำเร็จ, `2` = อินพุตไม่ถูกต้อง, `3` = แบบจำลองไม่ครอบคลุมผลลัพธ์ หรือ cross-check ไม่ผ่านเกณฑ์ `1e-9 A`

---

## 8. System Architecture

```mermaid
flowchart LR
    A["User / CLI<br/>flags: mA, kOhm, V"] --> B["units.py<br/>engineering -> SI"]
    B --> C["validate<br/>ranges & signs"]
    C -->|invalid| E["stderr message<br/>exit 2"]
    C --> D1["jfet_model.py<br/>shockley_id()<br/>transfer_curve()"]
    C --> D2["self_bias.py<br/>solve_q_point()<br/>bisection + quadratic"]
    D1 --> CK["checks<br/>region, residual,<br/>cross-check"]
    D2 --> CK
    CK -->|model not valid| W["WARNING + exit 3"]
    CK --> P["plots.py<br/>transfer + load line + Q"]
    D1 --> P
    P --> IMG["outputs/transfer_curve.png"]
    CK --> O["cli.py<br/>text / JSON output"]
    D1 --> O
```

### 8.1 Module responsibilities

| โมดูล | หน้าที่ | ฟังก์ชันหลัก (planned) |
|-------|--------|------------------------|
| `src/units.py` | แปลงหน่วยที่ขอบอินพุต/แสดงผล | `ma_to_a()`, `a_to_ma()`, `kohm_to_ohm()`, `format_with_unit()` |
| `src/jfet_model.py` | Shockley model + Transfer Curve + validation ของ JFET | `JfetParams`, `validate_jfet()`, `shockley_id()`, `transfer_curve()` |
| `src/self_bias.py` | แก้ Q-point, ตรวจ region/residual/cross-check | `SelfBiasCircuit`, `solve_q_point()`, `_bisect()`, `_quadratic_root()` |
| `src/plots.py` | วาดกราฟจากข้อมูลจริง | `plot_transfer()` |
| `src/cli.py` | parse args, เรียกโมดูล, พิมพ์ผล, exit code | `main()` |
| `tests/` | pytest ตาม Acceptance Criteria | `test_jfet_model.py`, `test_self_bias.py`, `test_cli.py` |

### 8.2 Data flow narrative

1. `cli.py` รับค่าหน่วยวิศวกรรม (mA, kΩ, V) แล้วส่งให้ `units.py` แปลงเป็น SI
2. `jfet_model.validate_jfet()` ตรวจ `I_DSS > 0` และ `V_P < 0` — ถ้าไม่ผ่าน ออกที่ exit 2
3. `transfer_curve()` สร้างจุด `V_GS ∈ [V_P, 0]` ตามจำนวนที่ขอ (ใช้ loop/array ไม่ hardcode)
4. `solve_q_point()` ใช้ Bisection บน `f(I_D)` ในช่วง `[0, I_DSS]` แล้วคำนวณ closed-form มาเปรียบเทียบ และเลือกเฉพาะรากที่อยู่ใน `V_P ≤ V_GS ≤ 0`
5. `checks` ประเมิน `V_DS ≥ V_GS − V_P`, residual และ cross-check
6. `plots.py` วาด Transfer Curve + Self-Bias line โดยใช้ข้อมูลชุดเดียวกับที่คำนวณ (ไม่คำนวณซ้ำด้วยสูตรอื่น) และ mark จุด Q
7. `cli.py` พิมพ์ผล (หรือ JSON) และคืน exit code ตามผลการตรวจ

---

## 9. Design Decisions (บันทึกการตัดสินใจ)

| # | เรื่อง | ทางเลือกที่พิจารณา | ที่เลือก | เหตุผล |
|---|-------|--------------------|----------|--------|
| D1 | หน่วยอินพุต | (a) SI ล้วน (b) รับ mA/kΩ แล้วแปลงที่ขอบ | **(b)** | ค่าที่ใบงาน/ตำราใช้คือ `I_DSS = 8 mA`, `R_S = 1 kΩ`; ลดความผิดพลาดของผู้ใช้ และการคำนวณยังเป็น SI ทั้งหมด |
| D2 | วิธีแก้ Q-point | (a) quadratic อย่างเดียว (b) bisection อย่างเดียว (c) bisection + quadratic ตรวจสอบ | **(c)** | ใบงานห้ามใช้ราก quadratic โดยไม่ตรวจช่วง; สองวิธีที่ต้องตรงกันคือหลักฐานเชิงตัวเลข |
| D3 | Interval ของ Bisection | (a) `[0, I_DSS]` (b) `[0, V_DD/(R_D+R_S)]` | **(a)** | `I_D` ทางฟิสิกส์ต้องไม่เกิน `I_DSS`; ตรวจ sign change ก่อนเริ่มและ error ถ้าไม่พบ |
| D4 | `R_S = 0` | (a) รองรับเป็นกรณีพิเศษ (b) ปฏิเสธ | **(b)** | Self-Bias ที่ไม่มี `R_S` ไม่มีความหมาย (`V_GS` ค้าง 0) และอยู่นอกขอบเขตใบงาน; เก็บ logic ให้เรียบง่าย |
| D5 | การแพ็กเกจ | (a) `pyproject.toml` + `pip install -e .` (b) `src/` + `conftest.py` เติม `sys.path` | **(b)** | รันได้ทันทีด้วย `python src/cli.py` ตามที่ใบงานต้องการ ไม่ต้องติดตั้งแพ็กเกจเพิ่ม |
| D6 | กราฟ | (a) แยกไฟล์ HTML (b) matplotlib PNG | **(b)** | ใบงานระบุ Simple Plot และ matplotlib; ไฟล์เดียวตรวจย้อนหลังได้ |

---

## 10. Verification Plan (map ไปยัง Step 7)

| AC | Test / หลักฐาน | ไฟล์ |
|----|----------------|------|
| AC-01, AC-02, AC-03, AC-07, AC-08 | unit test ของ `shockley_id` และ `validate_jfet` | `tests/test_jfet_model.py` |
| AC-04, AC-05 | unit test ของ `solve_q_point` (J4, J5) | `tests/test_self_bias.py` |
| AC-06, AC-09, AC-10 | CLI integration test (exit code + ไฟล์กราฟ) | `tests/test_cli.py` |
| ทั้งหมด | ตาราง J1–J6 พร้อม Observed จากรันจริง | `docs/validation.md` |

---

## 11. Approval

- [x] Design reviewed and approved by me
- เหตุผลที่เลือกโครงสร้างนี้: แยก validation ออกจาก model และ solver เพื่อให้ทดสอบแต่ละชั้นได้ และให้กราฟใช้ข้อมูลชุดเดียวกับผลคำนวณ
