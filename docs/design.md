# Lab 5 — N-channel JFET Analyzer · Requirements & Design

> เอกสาร CLO3 ของ ENG29 2121 Lab 05 · โครงงานใหม่แยกจาก BJT Simulator โดยสิ้นเชิง
> อ้างอิงความคิดและผลรีวิวใน `docs/ideas.md` (§2.1 U1–U9, §2.2 decisions 1–7) และตรงกับโค้ดจริงใน `src/`

---

## 1. Problem Statement

การหาจุดทำงาน DC ของวงจร N-channel JFET Self-Bias ทำมือได้ยาก เพราะต้องแก้สมการกำลังสอง
(Shockley) พร้อมกันกับเส้นโหลด `V_GS = −I_D·R_S` และคำตอบที่ได้อาจไม่ใช่รากที่ใช้ได้ทางฟิสิกส์
เครื่องคิดเลขให้ตัวเลขแต่ไม่บอกว่าอยู่ในย่าน Saturation หรือไม่ และไม่เตือนเมื่อสมการใช้ไม่ได้

โปรแกรมนี้รับพารามิเตอร์ของ JFET และวงจร แล้ว (1) สร้าง Transfer Curve, (2) แก้ Q-point,
(3) **ตรวจสอบคำตอบ** ด้วย residual + การเทียบวิธีแก้สองวิธี + เงื่อนไข `V_DS ≥ V_GS − V_P`,
(4) แสดงผลเป็นข้อความ CLI/JSON และกราฟ PNG ที่มีหน่วยกำกับ

---

## 2. Scope & Model Limitations

**In scope:** N-channel JFET 1 ตัว, DC, Shockley square-law, Self-Bias (`R_G`, `R_S`, `R_D`, `V_DD`),
Transfer Curve, Q-point, verification, CLI + PNG

**Out of scope (ล็อกจาก `ideas.md` S1–S8):** Ohmic/Triode model, P-channel, multi-stage, AC/transient,
datasheet parsing, temperature dependence, GUI/web/interactive plot, parameter sweep/optimizer,
dependency นอกเหนือ `matplotlib` + `pytest`

| # | ข้อจำกัดแบบจำลอง | ผลต่อผลลัพธ์ |
|---|-------------------|--------------|
| L1 | ไม่มี channel-length modulation (`λ = 0`) | `I_D` ไม่ขึ้นกับ `V_DS` ในย่าน saturation |
| L2 | Shockley เป็น square-law approximation | `I_DSS`, `V_P` ต้องมาจากผู้ใช้/ใบงาน ไม่ใช่การวัดโดยโปรแกรม |
| L3 | อุณหภูมิคงที่ | ใช้ได้ที่อุณหภูมิอ้างอิงเดียว |
| L4 | `I_G ≈ 0` (Gate reverse-biased) | `R_G` ไม่มีผลต่อ DC Q-point |
| L5 | ไม่มี Ohmic model | ถ้า `V_DS < V_GS − V_P` → `region = "ohmic"`, `model_valid = False`, exit 3 |
| L6 | ไม่มี breakdown / gate current สูง | นอกขอบเขต |
| L7 | `V_P < 0` (`V_GS(off)`) | ห้ามป้อนค่าขนาดบวก |

### 2.1 Out-of-Scope (explicit — นอกขอบเขต Lab นี้โดยชัดแจ้ง)

- AC analysis / small-signal / Bode / transient / noise — **DC เท่านั้น**
- MOSFET และอุปกรณ์อื่น (P-channel JFET, BJT, multi-stage) — **N-channel JFET 1 ตัว**
- Web UI / Flask / GUI framework / interactive plot / Playwright
- SPICE / ngspice simulation — โปรแกรมนี้คำนวณด้วยสูตร Shockley ใน Python เท่านั้น
- Ohmic/Triode model, temperature dependence, Early effect (`λ`), gate current, breakdown
- Datasheet parsing / curve fitting, parameter sweep / optimizer / auto-design

---

## 3. Requirements

### 3.1 Functional Requirements

| ID | ข้อกำหนด | Input | Output | หน่วย |
|----|-----------|-------|--------|-------|
| FR-01 | คำนวณ `I_D` ตาม Shockley ที่ `V_GS` ใด ๆ ในย่าน valid | `idss_a`, `vp_v`, `vgs_v` | `id_a` | A (แสดง mA) |
| FR-02 | สร้างชุดข้อมูล Transfer Curve ตั้งแต่ `V_GS = vp_v` ถึง `0` | `idss_a`, `vp_v`, `curve_points` | รายการ `(vgs_v, id_a)` จำนวน `curve_points` จุด | V, A |
| FR-03 | แก้ Q-point ด้วย Bisection บน `f(I_D) = I_D − shockley_id(−I_D·rs_ohm)` | `vdd_v`, `rd_ohm`, `rs_ohm`, `idss_a`, `vp_v` | `id_q_a`, `vgs_q_v`, `vds_q_v`, `vd_v`, `vs_v` | A, V |
| FR-04 | ตรวจคำตอบ: residual, ผลต่างกับ closed-form, เงื่อนไข saturation | ผลจาก FR-03 | `residual_a`, `cross_check_delta_a`, `region`, `model_valid` | A, A, –, – |
| FR-05 | เตือนเมื่อ `vds_q_v < vgs_q_v − vp_v` หรือ cross-check เกินเกณฑ์ โดยไม่เสนอค่าเป็น Q-point ที่เชื่อถือได้ | ผลจาก FR-04 | `warnings`, exit 3 | – |
| FR-06 | ปฏิเสธอินพุตผิดช่วง/ผิดชนิดด้วยข้อความอ่านรู้เรื่อง ไม่มี traceback | ค่าจาก CLI | ข้อความ + exit 2 | – |
| FR-07 | แสดงผล CLI, JSON (`--json`) และกราฟ PNG (`--save-plot`) ที่มีหน่วยครบ | ผลจาก FR-01…FR-05 | stdout / JSON / `outputs/transfer_curve.png` | – |

### 3.2 Non-Functional Requirements

| ID | ข้อกำหนด | เกณฑ์ที่วัดได้ | หน่วย |
|----|-----------|----------------|-------|
| NFR-01 | หน่วย | คำนวณภายใน SI ทั้งหมด; การแปลง mA↔A, kΩ↔Ω เกิดที่ `units.py` จุดเดียว; ทุกค่าที่แสดงมีหน่วยกำกับ | A, V, Ω |
| NFR-02 | ความถูกต้องเชิงตัวเลข | `abs(residual_a) ≤ 1e-9` และ `abs(cross_check_delta_a) ≤ 1e-9` ในกรณีปกติ | A |
| NFR-03 | โครงสร้าง/อ่านง่าย | แยก 5 โมดูลตามหน้าที่; ทุกฟังก์ชันคำนวณมี type hints + docstring ระบุหน่วย | – |
| NFR-04 | ประสิทธิภาพ/ขนาด | CLI จบภายใน 5 s; ไฟล์ PNG > 0 B และเปิดได้ | s, B |
| NFR-05 | ตรวจสอบได้ | ทุก AC มี test หรือหลักฐานรันจริง; `docs/validation.md` มี Observed จากรันจริง | – |
| NFR-06 | ห้ามรายงานผลปลอม (no false results) | อินพุตไม่ถูกต้อง → exit 2 ไม่มีผลลัพธ์; ผลนอกขอบเขตแบบจำลอง (ohmic) → ค่าแสดงพร้อม `model_valid = False` + WARNING + exit 3 เท่านั้น (ดู §4.4) | – |

---

## 4. Input / Output Contract

### 4.1 Input (CLI flags → ตัวแปรภายใน)

| Flag | ตัวแปร (`Namespace`) | ชนิด | หน่วยที่รับ | ช่วงที่ยอมรับ | ค่าเริ่มต้น | Validation |
|------|----------------------|------|-------------|----------------|-------------|------------|
| `--idss-mA` | `idss_ma` | float | mA | `(0, 100]` | `8.0` | `> 0` และ `≤ 100` mA |
| `--vp-V` | `vp_v` | float | V | `[-20, -0.1]` | `-4.0` | ต้อง `< 0` |
| `--vdd-V` | `vdd_v` | float | V | `[1, 30]` | `15.0` | ตามช่วง |
| `--rd-kohm` | `rd_kohm` | float | kΩ | `[0, 100]` | `2.0` | ตามช่วง |
| `--rs-kohm` | `rs_kohm` | float | kΩ | `(0, 100]` | `1.0` | ต้อง `> 0` |
| `--curve-points` | `curve_points` | int | – | `[11, 1001]` | `101` | ตรวจเสมอ (ไม่ขึ้นกับ `--save-plot`) |
| `--vgs-V` | `vgs_v` | float | V | `(-inf, 0]` | ไม่มี | `> 0` → `ModelLimitError` |
| `--json` | `json` | bool | – | – | `False` | – |
| `--save-plot` | `save_plot` | bool | – | – | `False` | – |

**Invalid / out-of-range cases (ปฏิเสธด้วย exit 2 พร้อมข้อความ ไม่มี traceback):**
`IDSS ≤ 0` หรือ `> 100 mA` · `VP ≥ 0` (N-channel ต้อง `VP < 0`) หรืออยู่นอก `[−20, −0.1] V` ·
`VDD` นอก `[1, 30] V` · `RD` นอก `[0, 100] kΩ` · `RS ≤ 0` หรือ `> 100 kΩ` ·
`curve_points` นอก `[11, 1001]` · `VGS > 0` (ขอนอกแบบจำลอง) · ค่า NaN/inf/ไม่ใช่ตัวเลข

### 4.2 ขอบเขตการแปลงหน่วย (เกิดที่นี่ที่เดียว)

```
idss_a  = idss_ma  / 1e3            [A]   = [mA] / 1000
rd_ohm  = rd_kohm  * 1e3            [Ω]   = [kΩ] × 1000
rs_ohm  = rs_kohm  * 1e3            [Ω]
vp_v, vdd_v, vgs_v                  [V]   ใช้ตรง ไม่แปลง
```

หลังบรรทัดนี้ ทุกฟังก์ชันใน `jfet_model`, `self_bias`, `plots` รับ/คืน **SI เท่านั้น**

### 4.3 Output — โครงสร้าง `QPoint`

| Field | ชนิด | หน่วย | นิยาม |
|-------|------|-------|-------|
| `id_q_a` | float | A | `I_D` ที่ Q |
| `id_q_ma` | float (property) | mA | `id_q_a × 1e3` |
| `vgs_q_v` | float | V | `−id_q_a · rs_ohm` |
| `vds_q_v` | float | V | `vdd_v − id_q_a · (rd_ohm + rs_ohm)` |
| `vd_v` | float | V | `vdd_v − id_q_a · rd_ohm` |
| `vs_v` | float | V | `id_q_a · rs_ohm` |
| `region` | str | – | `saturation` / `ohmic` / `cutoff` |
| `model_valid` | bool | – | `region == "saturation"` |
| `residual_a` | float | A | `id_q_a − shockley_id(vgs_q_v)` |
| `cross_check_delta_a` | float | A | `min(abs(id_q_a − root))` จาก closed-form; `NaN` เมื่อไม่พบ valid root |
| `warnings` | tuple[str, …] | – | ข้อความเตือน (ohmic / marginal saturation / cross-check ไม่พร้อม) |

### 4.4 Output — CLI / JSON / exit code

| รายการ | ค่า |
|--------|-----|
| ข้อความ CLI | บล็อก `JFET Self-Bias Analysis`, `Q-POINT`, `VERIFICATION` (ทุกบรรทัดมีหน่วย) |
| JSON keys | `inputs{idss_ma, vp_v, vdd_v, rd_kohm, rs_kohm}`, `id_q_a`, `id_q_ma`, `vgs_q_v`, `vds_q_v`, `vd_v`, `vs_v`, `region`, `model_valid`, `residual_a`, `cross_check_delta_a`, `warnings`, `single_point_id_ma`, `plot_path` |
| JSON strictness | `allow_nan=False`; `cross_check_delta_a` เป็น `null` เมื่อ `NaN` |
| Exit 0 | Q-point ผ่านทั้ง saturation และ cross-check |
| Exit 2 | อินพุตผิดช่วง/ผิดชนิด, `vgs_v > 0`, ไม่พบ sign change |
| Exit 3 | `model_valid == False` (ohmic) **หรือ** cross-check เกิน `1e-9 A` / ไม่พร้อม |

---

## 5. System / Signal / Data Flow

### 5.0 Data Flow ภาพรวม และขอบเขตโมดูล (Module Boundaries)

ภาพนี้เป็นมุมมองระดับระบบก่อนลงรายละเอียดโค้ดใน §5.1 — ขอบเขตแต่ละกล่องคือ
หน้าที่ที่แยกจากกัน (รายละเอียดฟังก์ชัน/ตัวแปรอยู่ใน §4 และ §5.3)

```mermaid
flowchart LR
    IN["User Inputs<br/>CLI flags + ค่าเริ่มต้นที่ประกาศ<br/>idss_ma, vp_v, vdd_v,<br/>rd_kohm, rs_kohm, curve_points, vgs_v"]
    VAL["Input Validation + Units<br/>units: mA/kOhm → SI (A, V, Ω)<br/>ranges / VP &lt; 0 / RS &gt; 0<br/>cutoff + model-limit ตรวจใน shockley_id"]
    TM["Transfer Model<br/>jfet_model<br/>shockley_id, transfer_curve<br/>cutoff: VGS ≤ VP → 0<br/>VGS &gt; 0 → ModelLimitError"]
    SS["Self-Bias Solver<br/>self_bias.solve_q_point<br/>bisection + quadratic cross-check<br/>region / marginal warning"]
    R["Results<br/>Table: รายงานข้อความ CLI<br/>Plot: PNG (transfer + load line + Q)<br/>Status: region, model_valid, exit 0/2/3<br/>Warning: ข้อความ + ค่าที่ผิดเงื่อนไข"]
    SV["Student Verification<br/>pytest + คำนวณมือเทียบผล<br/>docs/validation.md (V1–V4)"]

    IN --> VAL --> TM --> SS --> R --> SV
    VAL -->|"ไม่ถูกต้อง → exit 2"| R
    SS -->|"ohmic → WARNING + exit 3"| R
    SV -.->|"พบความไม่ตรงกัน → แก้โมเดล/อินพุต (ห้ามแก้ test ให้ผ่าน)"| VAL
```

| องค์ประกอบ | โมดูลหลัก | หน้าที่ (responsibility) | ขอบเขต (รับเข้า → ส่งออก) |
|------------|-----------|--------------------------|----------------------------|
| User Inputs | `cli.py` (flags) | รับค่าจากผู้ใช้ + ใช้ค่าเริ่มต้นที่ประกาศใน §4.1 | flags → ตัวแปร `Namespace` (§4.1) |
| Input Validation + Units | `units.py`, `jfet_model.validate_*`, `self_bias._validate_circuit` | แปลงหน่วยที่ขอบเดียวก่อนคำนวณ + ตรวจช่วง/ชนิด/`VP < 0`/`RS > 0` | mA/kΩ/V → SI (A/V/Ω); ผิด → `InvalidParameterError` |
| Transfer Model | `jfet_model.py` | Shockley `ID(VGS)`, cutoff, model-limit, ชุด Transfer Curve | `JfetParams` → `id_a` / `(vgs_v, id_a)[]` |
| Self-Bias Solver | `self_bias.py` | หา Q-point (bisection + cross-check), ตรวจ region, marginal warning | `SelfBiasCircuit` → `QPoint` (§4.3) |
| Results | `cli.py`, `plots.py`/`transfer_plot.py` | แสดงตาราง/ข้อความ, กราฟ PNG, สถานะ + Warning + exit code — ไม่คำนวณซ้ำ | `QPoint` + curve → stdout/JSON/PNG/exit |
| Student Verification | `tests/`, `docs/validation.md` | เทียบผลโปรแกรมกับการคำนวณมือและเกณฑ์ §7/§8 — อ่านอย่างเดียว ไม่แก้ผล | ผลรันจริง → หลักฐาน Pass/Fail |

กฎขอบเขต: (1) การแปลงหน่วยเกิดเฉพาะที่ Input Validation — โมดูลคำนวณข้างในใช้ SI เท่านั้น
(2) Results วาด/พิมพ์จากข้อมูลชุดเดียวกับที่คำนวณ (ห้ามคำนวณสูตรซ้ำในชั้นแสดงผล)
(3) Student Verification ไม่แก้โค้ดหรือ test ให้ผ่าน — ถ้าไม่ตรง ให้แก้โมเดล/อินพุตแล้วรันใหม่

### 5.1 Data Flow (module boundaries + ชื่อตัวแปรตามสัญญา)

```mermaid
flowchart LR
    CLI["cli.py<br/>idss_ma, vp_v, vdd_v,<br/>rd_kohm, rs_kohm, curve_points"] -->|"ma_to_a() / kohm_to_ohm()"| UNITS["units.py<br/>ma_to_a, kohm_to_ohm"]
    UNITS -->|"idss_a [A], rd_ohm [Ω], rs_ohm [Ω]"| VAL["jfet_model.validate_jfet()<br/>0 &lt; idss_a ≤ 0.1 A<br/>-20 ≤ vp_v ≤ -0.1 V"]
    VAL -->|"JfetParams(idss_a, vp_v)"| MODEL["jfet_model<br/>shockley_id(vgs_v)<br/>transfer_curve(curve_points)"]
    VAL -->|"JfetParams"| SOLVE["self_bias.solve_q_point()<br/>_bisect + _valid_quadratic_roots"]
    SOLVE -->|"QPoint<br/>id_q_a, vgs_q_v, vds_q_v,<br/>vd_v, vs_v, region, model_valid,<br/>residual_a, cross_check_delta_a"| CHECK{"ตรวจสอบ<br/>model_valid?<br/>abs(delta) ≤ 1e-9 A?"}
    MODEL -->|"(vgs_v, id_a)[]"| PLOT["plots.build_figure()<br/>plot_transfer()"]
    CLI -->|"curve_points"| MODEL
    CHECK -->|"QPoint"| PLOT
    PLOT --> PNG["outputs/transfer_curve.png"]
    CHECK -->|"QPoint + warnings"| OUT["cli.py<br/>ข้อความ / JSON"]
    CHECK -->|"ไม่ผ่าน"| EXIT3["exit 3 + WARNING"]
    VAL -->|"InvalidParameterError"| EXIT2["exit 2 (stderr)"]
    MODEL -->|"ModelLimitError"| EXIT2
```

> หมายเหตุ: ลูกศร `CHECK -->|"QPoint"| PLOT` คือเส้นทางที่ `cli.py` ส่ง `QPoint` (พารามิเตอร์
> `q_point`) เข้า `plots.build_figure()` เพื่อวาด marker และคำอธิบาย Q-point บนกราฟ

### 5.2 Signal Flow (เส้น Transfer + เส้น Self-Bias → Q-point)

```text
        V_GS [V]                                    I_D [A]
           │                                            ▲
           │  Shockley: I_D = idss_a·(1 − V_GS/vp_v)²   │
           └────────────────────────────────────────────┘
                     (ใช้ได้เฉพาะ vp_v ≤ V_GS ≤ 0)

        I_D [A] ──► Self-bias line: V_GS = −I_D·rs_ohm
                    │
                    ├── Bisection บน f(I_D) = I_D − shockley_id(−I_D·rs_ohm), I_D ∈ [0, idss_a]
                    ├── Closed-form (stable quadratic) → ตัวตรวจสอบ
                    └── จุดตัดที่ผ่าน vp_v ≤ V_GS ≤ 0  →  QPoint(id_q_a, vgs_q_v, vds_q_v)
```

### 5.3 Module contract (consumes → produces)

| โมดูล | ฟังก์ชัน | Consumes | Produces |
|-------|----------|----------|----------|
| `units.py` | `ma_to_a`, `a_to_ma`, `kohm_to_ohm`, `ohm_to_kohm` | `idss_ma`, `id_q_a`, `rd_kohm` | `idss_a`, `id_q_ma`, `rd_ohm` |
| `jfet_model.py` | `validate_jfet`, `validate_curve_points` | `idss_a`, `vp_v`, `curve_points` | `None` หรือ `InvalidParameterError` |
| `jfet_model.py` | `shockley_id` | `vgs_v`, `JfetParams` | `id_a` หรือ `ModelLimitError` |
| `jfet_model.py` | `transfer_curve` | `JfetParams`, `curve_points` | `list[(vgs_v, id_a)]` |
| `self_bias.py` | `solve_q_point` | `SelfBiasCircuit(vdd_v, rd_ohm, rs_ohm, jfet)` | `QPoint` |
| `plots.py` | `build_figure` | `JfetParams`, `SelfBiasCircuit`, `QPoint` | `Figure` |
| `plots.py` | `plot_transfer` | เดียวกัน + `out_path` | `Path` ของ PNG |
| `transfer_plot.py` | `build_transfer_figure` | `JfetParams`, `curve_points` | `Figure` (Transfer-only, ไม่มี Q-point) |
| `transfer_plot.py` | `plot_transfer_curve` | `JfetParams`, `out_path`, `curve_points` | `Path` ของ PNG |
| `scripts/run_self_bias.py` | `main` | `argv` (`--single`, `--idss-mA`, `--vp-V`, `--vdd-V`, `--rd-kohm`, `--rs-kohm`, `--save-plot`, `--out`) | exit code (0/2) + stdout/stderr; โหมด showcase รัน Normal/Marginal/Ohmic |
| `scripts/run_transfer.py` | `main` | `argv` (`--idss-mA`, `--vp-V`, `--curve-points`, `--vgs-V`, `--out`) | exit code (0/2) + stdout/stderr |
| `cli.py` | `main` | `argv` | exit code (0/2/3) + stdout/stderr |

### 5.4 Transfer-only path (ขั้น Transfer Model — ไม่แตะ Self-Bias)

เส้นทางนี้ใช้เมื่อต้องการเฉพาะ Transfer Characteristic (ไม่มี load line / Q-point)
และ **ไม่ import `self_bias`** ในทุกไฟล์ของเส้นทางนี้

| องค์ประกอบ | ไฟล์ | หน้าที่ |
|------------|------|---------|
| คำนวณ | `jfet_model.py` (เดิม) | `shockley_id`, `transfer_curve` — โมดูลคำนวณเดียวของโปรเจกต์ |
| พล็อต | `transfer_plot.py` (ใหม่) | `build_transfer_figure(params, points)`, `plot_transfer_curve(params, out_path, points)` |
| รัน | `scripts/run_transfer.py` (ใหม่) | พิมพ์พารามิเตอร์ + `I_D` ที่ `0`, `V_P`, `V_P/2`, max/min พร้อมหน่วย; บันทึก PNG |

ค่าเริ่มต้นของสคริปต์ (ประกาศชัด ไม่มีค่าลับ; ตรงกับ §4.1):

| Flag | หน่วย | ค่าเริ่มต้น |
|------|-------|-------------|
| `--idss-mA` | mA | `8.0` |
| `--vp-V` | V | `-4.0` |
| `--curve-points` | – | `101` |
| `--vgs-V` | V | ไม่ระบุ (ไม่ประเมินจุดเดี่ยว) |
| `--out` | – | `outputs/transfer_model.png` |

กราฟมี Title, แกน `V_GS (V)`, แกน `I_D (mA)`, Legend (curve + 3 marker) และ Grid;
marker คือจุดที่โมเดลกำหนด: `(V_P, 0)`, `(0, I_DSS)`, `(V_P/2, I_DSS/4)`
Exit code: `0` สำเร็จ, `2` อินพุตไม่ผ่าน (เช่น `V_P > 0`, `V_GS > 0`, `curve_points` นอกช่วง)

---

## 6. Design Decisions

| # | เรื่อง | ทางเลือกที่พิจารณา | ที่เลือก | Trade-off / เหตุผล |
|---|-------|--------------------|----------|---------------------|
| D1 | แหล่งพารามิเตอร์ | (a) ค่าคงที่ในโค้ด (b) ผู้ใช้กรอก (c) datasheet parsing | **(b)** | ยืดหยุ่นและตรงกับ I/O Contract; แลกกับการที่ผู้ใช้ต้องรู้ `I_DSS`, `V_P` ของตัวเอง (ระบุใน README) |
| D2 | หน่วยอินพุต | (a) SI ล้วน (b) mA/kΩ แล้วแปลงที่ขอบ | **(b)** | ตรงกับค่าที่ใบงานใช้ (`8 mA`, `1 kΩ`); แลกกับต้องมี `units.py` และวินัยหนึ่งจุดแปลง |
| D3 | วิธีแก้ Q-point | (a) closed-form เดี่ยว (b) bisection เดี่ยว (c) bisection + closed-form | **(c)** | ได้คำตอบที่อธิบายได้ + หลักฐานยืนยัน; แลกกับโค้ดเพิ่ม ~30 บรรทัด |
| D4 | นิยาม residual | (a) `I_D − rhs` (b) `rhs − I_D` (c) normalized | **(a)** | เครื่องหมายสื่อความหมาย ("กระแสเกิน/ขาด"); แลกกับต้องใช้ค่าสัมบูรณ์ตอนเทียบเกณฑ์ |
| D5 | รากที่ยอมรับ | (a) ทุกคำตอบของ quadratic (b) เฉพาะ `vp_v ≤ vgs_v ≤ 0` (c) b + ตรวจ residual | **(b)** | กันรากปลอมที่ `V_GS < V_P` (เคส `idss_a·rs_ohm > abs(vp_v)`); แลกกับต้องมี fallback เมื่อไม่มีราก |
| D6 | พฤติกรรมเมื่อโมเดลใช้ไม่ได้ | (a) ไม่แสดงค่า (b) แสดงค่า + warning (c) แสดงค่าเงียบ ๆ | **(b)** | ยังเห็นตัวเลขเพื่อการเรียนรู้ แต่ `model_valid=False` + exit 3 กันการอ้างว่าใช้ได้; แลกกับ output ที่ดูขัดกันถ้าอ่านไม่ครบ |
| D7 | Cross-check ไม่ผ่าน | (a) เตือนเฉย ๆ (b) exit 3 | **(b)** | Q-point ที่ตรวจสอบอิสระไม่ผ่านไม่ควรดูเหมือนกรณีปกติ; แลกกับ exit code 3 มีสองความหมาย (ohmic / ตรวจไม่ผ่าน) — ระบุใน §4.4 |
| D8 | วิธีคำนวณ closed-form | (a) สูตรมาตรฐาน (b) stable form + tolerance ที่ขอบ `idss_a` | **(b)** | กัน catastrophic cancellation เมื่อ `rs_ohm` เล็ก; แลกกับโค้ดที่อ่านยากขึ้นเล็กน้อย |
| D9 | โครงสร้างโมดูล | (a) ไฟล์เดียว (b) แยก 5 โมดูล (c) แพ็กเกจ + `pyproject` | **(b)** | ทดสอบแยกชั้นได้ ไม่ต้องติดตั้ง; แลกกับต้องมี `conftest.py` เติม `sys.path` |
| D10 | ช่วง Bisection | (a) `[0, idss_a]` (b) `[0, vdd_v/(rd_ohm+rs_ohm)]` | **(a)** | จำกัดด้วยฟิสิกส์ของอุปกรณ์ และ sign change มีการรับประกันเมื่อใช้ cutoff-aware objective; แลกกับต้องตรวจ sign change ก่อนเริ่ม |
| D11 | กราฟ | (a) interactive/HTML (b) PNG จาก matplotlib | **(b)** | ไฟล์เดียวตรวจย้อนหลังได้ ไม่ต้องมี runtime; แลกกับดูละเอียดแบบ interactive ไม่ได้ |
| D12 | `R_S ≤ 0` | (a) รองรับกรณีพิเศษ (b) ปฏิเสธ | **(b)** | Self-Bias ไม่มี `R_S` ไม่มีความหมาย; แลกกับอินพุตบางค่าที่ผู้ใช้อาจอยากลองถูกปฏิเสธ |
| D13 | Warning ใกล้ขอบ saturation | (a) ไม่มี (เงียบถ้ายัง saturation) (b) marginal warning เมื่อ margin < 0.5 V | **(b)** | margin = `V_DS − (V_GS−V_P)`; ต่ำกว่า 0.5 V ยังถือว่า saturation (`model_valid=True`, exit ใน CLI ไม่เปลี่ยน) แต่เตือนเพราะเปลี่ยน `V_DD`/R เล็กน้อยจะหลุดไป ohmic; threshold ประกาศเป็นค่าคงที่ชื่อ `MARGINAL_SATURATION_MARGIN_V` ไม่ใช่ค่าลับ |

---

## 7. Acceptance Criteria

| ID | Given | When | Then (เกณฑ์ผ่าน) |
|----|-------|------|------------------|
| AC-01 | `idss_a = 8e-3`, `vp_v = -4` | `shockley_id(0.0)` | `id_a = 8.000 mA` ±`1e-9 A` |
| AC-02 | ค่าเดิม | `shockley_id(vp_v)` | `id_a = 0 A` และ CLI รายงาน `(cutoff)` |
| AC-03 | ค่าเดิม | `shockley_id(-2.0)` | `id_a = 2.000 mA` ±`1e-9 A` |
| AC-04 | `vdd_v=15`, `rd_ohm=2e3`, `rs_ohm=1e3`, `idss_a=8e-3`, `vp_v=-4` | `solve_q_point()` | `id_q_ma=2.000`, `vgs_q_v=-2.000`, `vds_q_v=9.000`, `region="saturation"`, `abs(residual_a) ≤ 1e-9`, `abs(cross_check_delta_a) ≤ 1e-9` |
| AC-05 | เปลี่ยน `vdd_v=6.0` | `solve_q_point()` + CLI | `vds_q_v=0.000`, `region="ohmic"`, `model_valid=False`, มี `WARNING`, exit 3 |
| AC-06 | `vp_v=+1` | CLI | exit 2, ข้อความระบุ `V_P` ต้องติดลบ, ไม่มี traceback |
| AC-07 | `vgs_v=+0.5` | `shockley_id()` | `ModelLimitError` (ไม่คืนตัวเลข) |
| AC-08 | `idss_ma=0` | CLI | exit 2, ข้อความระบุ `I_DSS` |
| AC-09 | `rs_kohm=0` | CLI | exit 2, ข้อความระบุ `R_S` |
| AC-10 | อินพุต AC-04 | `--save-plot` | PNG > 10 kB, แกน `V_GS (V)` / `I_D (mA)`, มี marker `Q-point` |

---

## 8. Consistency Check (Contract ↔ Diagram ↔ Code ↔ Test)

| ตัวแปร | §4 Contract | §5 Diagram | โค้ด (`file: function`) | Test |
|--------|-------------|------------|------------------------|------|
| `idss_ma` | 4.1 | 5.1 `CLI`, 5.3 | `cli.py:build_parser` | `test_cli.py:J4` |
| `idss_a` | 4.2 | 5.1 `UNITS→VAL`, 5.3 | `jfet_model.JfetParams` | `test_jfet_model.py` |
| `vp_v` | 4.1 | 5.1 `VAL`, 5.2 | `jfet_model.validate_jfet` | `test_jfet_model.py` |
| `vdd_v` | 4.1 | 5.1 `SOLVE` | `self_bias.SelfBiasCircuit` | `test_self_bias.py` |
| `rd_ohm` / `rs_ohm` | 4.2 | 5.1 `UNITS`, 5.2 | `self_bias._validate_circuit` | `test_self_bias.py` |
| `curve_points` | 4.1 | 5.1 `MODEL` | `jfet_model.validate_curve_points` | `test_jfet_model.py` |
| `vgs_v` | 4.1 | 5.2 | `jfet_model.shockley_id` | `test_jfet_model.py` |
| `id_q_a` / `id_q_ma` | 4.3 | 5.1 `QPoint` | `self_bias.QPoint` | `test_self_bias.py` |
| `vgs_q_v`, `vds_q_v`, `vd_v`, `vs_v` | 4.3 | 5.1 `QPoint` | `self_bias.solve_q_point` | `test_self_bias.py` |
| `region`, `model_valid` | 4.3 | 5.1 `CHECK` | `self_bias.solve_q_point` | `test_self_bias.py:J4/J5` |
| `residual_a` | 4.3 | 5.1 `CHECK` | `self_bias.solve_q_point` | `test_self_bias.py` |
| `cross_check_delta_a` | 4.3 | 5.1 `CHECK` | `self_bias._valid_quadratic_roots` | `test_self_bias.py:small_rs` |
| `warnings` | 4.3 | 5.1 `EXIT3` | `self_bias.solve_q_point` | `test_cli.py:low_supply` |
| `plot_path` (`out_path` ใน API) | 4.4 | 5.1 `PNG` | `plots.plot_transfer` | `test_plots.py` |

---

## 9. Approval

- [x] Design reviewed and approved by me
  *(อนุมัติโดยเจ้าของโปรเจกต์ 2026-12-15 หลังรีวิวฉบับปรับโครงสร้างสเปก — การแก้รอบนั้นเป็นการจัดโครงสร้าง/เติมจุดที่ขาดเท่านั้น ไม่เปลี่ยน decisions)*
- เหตุผลเชิงโครงสร้าง: แยก validation ออกจาก model และ solver เพื่อให้ทดสอบแต่ละชั้นได้
  และให้กราฟใช้ข้อมูลชุดเดียวกับผลคำนวณ (ไม่คำนวณซ้ำด้วยสูตรอื่น)
