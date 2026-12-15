# Lab 5 — Ideas & Scope (JFET Analyzer)

ไฟล์นี้แยกเป็น 2 ส่วนตามใบงาน: ความคิดของเจ้าของโปรเจกต์ก่อนใช้ AI และผลการ review โดย AI

---

## 1. Before AI — ความคิดของฉัน (เขียนก่อนเปิด AI)

> สถานะ: **ยังไม่กรอก** — ส่วนนี้ต้องเป็นถ้อยคำของเจ้าของโปรเจกต์เอง (ใบงานกำหนดชัดว่า
> ต้องเขียนก่อนให้ AI ช่วย) AI จะไม่แต่งแทน
>
> ต้องมีอย่างน้อย 5 บรรทัด ครอบหัวข้อ:
> 1. ใครจะใช้โปรแกรมนี้
> 2. เขาเจอปัญหาอะไรตอนทำด้วยมือ
> 3. โปรแกรมต้องรับค่าอะไร (ชื่อ + หน่วย)
> 4. โปรแกรมต้องแสดงอะไร
> 5. เรื่อง Engineering Electronics ที่ต้องระวัง (เช่น ช่วง `V_GS` ที่ Shockley ใช้ได้,
>    เงื่อนไข Saturation `V_DS ≥ V_GS − V_P`, หน่วย mA กับ kΩ)
>
> *(เขียนต่อท้ายหัวข้อนี้)*

1 นักศึกษาทำ Lab 5 ใช้ตอนเรียนในคาบ
2 แก้ใหม่เรื่อยๆ
3 IDSS (mA), VP (V, ติดลบ), VDD (V), RD, RS (kΩ), VGS
4 ช่วยเเสดงตารางให้หน่อย
5 VP ≤ VGS ≤ 0

---

## 2. AI Review — สิ่งที่ AI ถาม/ท้วง และการตัดสินใจของฉัน

บริบท: ผู้ใช้กำหนดขอบเขตหลักเอง (N-channel JFET 1 ชนิด, DC Transfer + Self-Bias, Shockley,
Python CLI + matplotlib, pytest, เอกสาร CLO3) แล้วให้ AI ช่วยตรวจความสอดคล้องและเลือก
รายละเอียดทางเทคนิค

| # | ประเด็นที่ AI ยกขึ้นมา | ข้อเสนอของ AI | การตัดสินใจ | เหตุผล |
|---|------------------------|----------------|-------------|--------|
| 1 | หน่วยอินพุต/ภายในไม่ชัด เสี่ยงคูณ mA×kΩ | รับอินพุตเป็น mA, kΩ, V แล้วแปลงเป็น SI ที่จุดเดียว | **รับ** | ตรงกับค่าที่ใบงานใช้ (`8 mA`, `1 kΩ`) แต่การคำนวณยังเป็น SI จึงไม่เกิดการคูณหน่วยปนกัน |
| 2 | ใบงานห้ามใช้ราก quadratic โดยไม่ตรวจช่วง | ใช้ Bisection เป็นตัวหลัก + quadratic เป็นตัวตรวจสอบ | **รับ** | ได้คำตอบที่อธิบายได้ และมีหลักฐานว่าสองวิธีตรงกัน |
| 3 | ถ้าไม่มี sign change ในช่วงค้นหา จะทำอย่างไร | ตรวจ sign change ก่อนเริ่ม bisection แล้ว error อย่างชัดเจน | **รับ** | ป้องกันการคืนค่าไร้ความหมายแบบเงียบ ๆ |
| 4 | `R_S = 0` ควรทำกรณีพิเศษไหม | ปฏิเสธอินพุต `R_S ≤ 0` | **รับ** | Self-Bias ที่ไม่มี `R_S` ไม่มีความหมาย และอยู่นอกขอบเขตใบงาน |
| 5 | ควรทำ packaging (`pyproject.toml` + `pip install -e .`) ไหม | ไม่ทำ ใช้ `src/` + `conftest.py` | **รับ** | ลดขั้นตอนติดตั้ง ให้นักศึกษารัน `python src/cli.py` ได้ทันที |
| 6 | ผลลัพธ์เมื่อ `V_DS < V_GS − V_P` | รายงาน `WARNING` + `model_valid = false` + exit code 3 ไม่รายงานเป็น Q-point ที่เชื่อถือได้ | **รับ** | ตรงกับข้อกำหนดใบงานว่าแบบจำลองไม่ครอบคลุมกรณีนี้ |
| 7 | ควรจำลองย่าน Ohmic เพื่อให้ได้ค่าแม้ไม่ผ่านเงื่อนไขไหม | ไม่จำลอง | **ปฏิเสธ** | อยู่นอก Scope และจะทำให้ตัวเลขที่ได้ดูน่าเชื่อถือเกินกว่าที่แบบจำลองรองรับ |
| 8 | ควรเพิ่ม Flask/กราฟ interactive หรือ export CSV ไหม | ไม่เพิ่ม | **ปฏิเสธ** | ใบงานห้ามเพิ่มความซับซ้อนที่ไม่จำเป็น (Flask/GUI) ในคาบนี้ |

**สรุป:** ข้อเสนอด้านความถูกต้องเชิงตัวเลขและการแจ้งเตือนรับทั้งหมด ส่วนข้อเสนอที่เพิ่ม
ความซับซ้อนนอกขอบเขตปฏิเสธ เพื่อให้งานเสร็จในคาบ 3 ชั่วโมงและตรวจสอบได้จริง

---

### 2.1 ผลรีวิวแบบเข้มงวด (Technical Reviewer)

> **สถานะของส่วน Before AI ณ วันที่รีวิว: ยังว่าง** (มีแต่คำใบ้ว่าต้องเขียนอะไร)
> จึงไม่มีถ้อยคำของผู้เขียนให้รีวิวโดยตรง และผมจะไม่แต่งเนื้อหาส่วนนั้นแทน
> สิ่งที่รีวิวด้านล่างคือ **ขอบเขตที่เจ้าของโปรเจกต์ประกาศไว้ในข้อความสั่งงาน**
> (N-channel JFET 1 ชนิด, DC Transfer + Self-Bias ตาม Shockley, Python CLI + matplotlib,
> pytest, เอกสาร CLO3 6 หมวด) ซึ่งเป็นถ้อยคำของผู้เขียนเอง แต่ยังไม่ได้อยู่ในไฟล์นี้

#### 1) จุดที่ชัดเจน และจุดที่ยังคลุมเครือ

**ชัดเจนแล้ว (ไม่ต้องถามซ้ำ)**

| ประเด็น | หลักฐานในโจทย์ |
|---------|----------------|
| ชนิดอุปกรณ์และสมการ | N-channel JFET 1 ชนิด, Shockley, ระบุช่วง `V_P ≤ V_GS ≤ 0` |
| สัญลักษณ์ `V_P` | ระบุ `V_P < 0` (= `V_GS(off)`) ชัดเจน ไม่สับสนกับค่าขนาดบวก |
| Cutoff | ระบุ `V_GS < V_P → I_D = 0 mA` |
| ขอบเขตแบบจำลอง | ระบุ `V_GS > 0` ต้องเตือน ไม่ใช้สมการต่อ |
| รูปแบบงาน | CLI + matplotlib, ห้าม Flask/ngspice/Playwright/GUI/MOSFET |
| สิ่งส่งมอบ | ระบุเอกสาร 6 หมวด + โค้ด + pytest + หลักฐานตรวจสอบ |

**ยังคลุมเครือ / ต้องนิยามเพิ่ม**

| # | จุดที่คลุมเครือ | ทำไมต้องแก้ก่อนออกแบบ | ต้องนิยามว่า |
|---|------------------|------------------------|--------------|
| U1 | "1 ชนิด" ไม่ได้ระบุรหัสอุปกรณ์ | ค่า `I_DSS`, `V_P` มาจากไหนกำหนดทั้งผลลัพธ์และข้ออ้างความถูกต้อง | ใช้ค่าที่ใบงานให้ (8 mA, −4 V) หรือ datasheet ของเบอร์ใด |
| U2 | "ค่าความคลาดเคลื่อนเชิงตัวเลข" ไม่มีตัวเลข | Acceptance Criteria วัดไม่ได้ถ้าไม่ระบุเกณฑ์ | absolute (A) หรือ relative (%), เท่าไร, ใช้กับ residual หรือ Q-point |
| U3 | "Simple Plot และ/หรือ Jupyter" | "และ/หรือ" ทำให้จำนวน deliverable ไม่ชัด | เลือกอย่างเดียว (CLI+PNG) หรือต้องมี notebook ด้วย |
| U4 | หน่วย "SI/วิศวกรรม" ไม่ระบุจุดแปลง | เสี่ยงคูณ mA×kΩ ปนกัน ซึ่งเป็น bug คลาสสิกของโจทย์นี้ | อินพุตหน่วยอะไร, คำนวณหน่วยอะไร, แปลงที่ชั้นไหน |
| U5 | วิธีแก้ Q-point ใช้คำว่า "เช่น" | "เช่น" ไม่ใช่ข้อกำหนด — ตรวจไม่ได้ว่าถูกหรือผิด | bisection / closed-form / ผสม และจะพิสูจน์อย่างไรว่าตรงกัน |
| U6 | พฤติกรรมเมื่อ `V_DS < V_GS − V_P` | บอกแค่ว่า "ตรวจ" ไม่ได้บอกว่าให้ทำอะไรต่อ | error หยุด / warning + ค่า / ไม่รายงานค่า |
| U7 | `R_G` ถูกกล่าวถึงแต่ไม่มีบทบาท | อาจทำให้เข้าใจผิดว่าต้องคำนวณกระแส Gate | ระบุ `I_G ≈ 0` และ `R_G` ไม่มีผลต่อ DC Q-point |
| U8 | ยังไม่ระบุข้อจำกัด `λ = 0`, gate current, breakdown, อุณหภูมิ | เป็นข้อจำกัดที่ต้องประกาศ ไม่ใช่ค้นพบทีหลัง | ระบุเป็นรายการปิดท้ายในเอกสาร |
| U9 | ยังไม่บอกว่า "ตรวจสอบได้" ต้องมีหลักฐานอะไร | งานแบบ evidence-based ต้องมีร่องรอยตรวจย้อนหลัง | log/JSON/กราฟ/ตาราง validation |

#### 2) ขอบเขตที่กว้างเกินไปหรือเสี่ยงหลุด scope (ควรล็อก Out-of-Scope)

| # | สิ่งที่เสี่ยง | ความเสี่ยง | ข้อกำหนดที่ควรล็อก |
|---|---------------|-----------|---------------------|
| S1 | จำลองย่าน Ohmic/Triode เพื่อให้ "ได้ค่าทุกกรณี" | ต้องใช้สมการอีกชุด + ตรวจ boundary ใหม่ ทั้งงานบานปลาย | **ไม่จำลอง** — รายงาน warning เมื่อไม่ผ่านเงื่อนไข saturation |
| S2 | เพิ่ม P-channel / JFET หลายตัว / multi-stage | เปลี่ยนสถาปัตยกรรมและข้อสอบยืนยัน | **1 ชนิด 1 ตัว เท่านั้น** |
| S3 | AC analysis, Bode, transient, noise | ต้องมี capacitances และ small-signal model | **DC เท่านั้น** |
| S4 | ดึงข้อมูลจาก datasheet อัตโนมัติ / curve fitting | กลายเป็นงาน data pipeline | **รับพารามิเตอร์จากผู้ใช้เท่านั้น** |
| S5 | ปรับอุณหภูมิ (`V_P`, `I_DSS` เปลี่ยนตาม T) | ต้องมี model เพิ่มและแหล่งข้อมูล | **อุณหภูมิคงที่** |
| S6 | GUI / web / interactive plot / CSV export | ใบงานห้ามเพิ่มความซับซ้อน | **CLI + PNG ไฟล์เดียว** |
| S7 | Parameter sweep / optimizer / auto-design ค่า `R_S` | เป็นฟีเจอร์ออกแบบวงจร ไม่ใช่วิเคราะห์ | **ไม่ทำ** (ถ้าอยากได้ ต้องเป็น Lab อื่น) |
| S8 | เพิ่ม dependency (numpy/scipy/pandas) | ขัดข้อกำหนด "ไม่เพิ่มความซับซ้อน" | **stdlib + matplotlib + pytest** |

#### 3) ประเด็นที่ต้องตัดสินใจก่อนเริ่มออกแบบระบบ

| # | คำถามที่ต้องตอบ | ตัวเลือก | ผลต่อการออกแบบ |
|---|------------------|----------|-----------------|
| D1 | แหล่งที่มาของ `I_DSS`, `V_P` | (a) ค่าคงที่จากใบงาน (b) ผู้ใช้กรอก (c) datasheet | กำหนดว่าโปรแกรมเป็น "เครื่องคิดเลข" หรือ "เครื่องมือวิเคราะห์" |
| D2 | เกณฑ์ยอมรับเชิงตัวเลข | absolute `1e-9 A` / relative `1e-6` / ตาม resolution ของมิเตอร์ | กำหนด test และข้อความ PASS/FAIL |
| D3 | วิธีแก้ Q-point + หลักฐานยืนยัน | bisection เดี่ยว / closed-form เดี่ยว / สองวิธีเทียบกัน | กำหนด API และจำนวน test |
| D4 | พฤติกรรมเมื่อโมเดลใช้ไม่ได้ | error exit 2 / warning + exit 3 / แสดงค่าพร้อมหมายเหตุ | กำหนด contract ของ CLI และผลต่อผู้ใช้ |
| D5 | หน่วยอินพุต/ภายใน | SI ล้วน / รับ mA,kΩ แล้วแปลงที่ขอบ | กำหนด signature ของทุกฟังก์ชัน |
| D6 | รูปแบบ deliverable | CLI+PNG / +notebook / +JSON | กำหนดขอบเขตงานและเวลาที่ใช้ |
| D7 | จำนวนจุดของ Transfer Curve | ค่าคงที่ / ผู้ใช้กำหนด / อิงความละเอียดกราฟ | กำหนด validation และกราฟ |
| D8 | นิยาม "ตรวจสอบได้" | unit test + residual + cross-check + ตาราง validation | กำหนดว่าอะไรคือหลักฐานขั้นต่ำที่ส่งได้ |

**ข้อสังเกตของผู้รีวิว:** โจทย์นี้มีจุดแข็งคือระบุสัญญาณและช่วงของแบบจำลองไว้ครบ
แต่จุดที่ยังเสี่ยงที่สุดคือ **U1 (ที่มาของพารามิเตอร์)** และ **U2 (เกณฑ์คลาดเคลื่อน)**
เพราะสองข้อนี้กำหนดว่าผลลัพธ์ "ถูก" หมายถึงอะไร หากไม่นิยามก่อนเขียนโค้ด
จะไม่สามารถเขียน Acceptance Criteria ที่ตรวจได้จริง และการตรวจสอบจะกลายเป็นการเถียงกันเรื่องตัวเลข

---

### 2.2 Reviewer pass (brainstorming) — decisions recorded

> Reviewer note: the pasted *Before AI* content in the review request was still the
> placeholder `[วางเนื้อหา Before AI ของคุณที่นี่]`, and §1 above is likewise unfilled.
> So there is no owner statement to review yet; the findings below review only the
> scope lines supplied with the request (topic, `VP = VGS(off) < 0`, CLI/Jupyter/simple
> plot, 3-hour limit). Nothing in §1 was changed.

**Clear already**
- Device/model: N-channel JFET, Shockley square law, DC transfer + self-bias only.
- Sign convention: `VP < 0`; model window `VP <= VGS <= 0`.

**Model-validity constraints that must be explicit before coding**
- Cutoff: `VGS <= VP` → `ID = 0` (do not extrapolate the square law below pinch-off).
- `VGS > 0`: outside this lab's model — must warn/error, never silently return a current.
- Saturation check: `VDS >= VGS - VP` must be tested at the Q-point; if violated the
  Shockley result is not a trustworthy Q-point (warning + invalid status required).
- Spurious-root risk: the self-bias quadratic can have a second root with `VGS < VP`;
  a solver must prove which root it returns.

**Missing / ambiguous (must be defined before design sign-off)**
- Parameter source and ranges for `IDSS`, `VP`, `VDD`, `RD`, `RS` (part number? lab values? user-entered?).
- Input/output units and the single conversion point (mA/kOhm at the boundary vs SI internally).
- Numeric acceptance tolerance (absolute A vs relative) for residual / cross-check.
- Exact behaviour on invalid input vs model-limit violation (stop? warn and continue? exit code?).
- Deliverable shape within 3 hours: CLI only, CLI+PNG, or notebook — "and/or" is not a spec.

**Scope risks to lock out for a 3-hour session**
- Ohmic-region model, temperature dependence, `lambda`/Early effect, gate current, breakdown.
- Datasheet parsing / curve fitting; P-channel, multi-device, AC/transient; web/GUI/ngspice.

**Owner decision 1 — parameter source (2026-12-15)**
- Where do `IDSS` and `VP` come from: (a) fixed lab defaults (8 mA, -4 V),
  (b) user-entered at run time with those as declared defaults, or
  (c) a named datasheet device? **Owner chose (b).**
  Consequence: parameters are run-time inputs with declared defaults; no datasheet
  parsing in scope.

**Owner decision 2 — deliverable shape (2026-12-15)**
- **Owner chose (b): CLI text output + one matplotlib PNG transfer plot.**
  Consequence: notebook and JSON output are out of scope for this lab.

**Owner decision 3 — units / conversion point (2026-12-15)**
- **Owner chose (b): CLI accepts mA/kOhm/V; one conversion boundary converts to SI
  (A/V/ohm) for all calculation; display converts back (mA).**
  Consequence: no mixed-unit arithmetic inside the model/solver.

**Owner decision 4 — numeric tolerance (2026-12-15)**
- **Owner chose (a): absolute `1e-9 A` on both residual and cross-check delta.**
  Consequence: pass/fail is one testable number, independent of operating-point size.

**Owner decision 5 — failure behaviour (2026-12-15)**
- **Owner chose (a): split contract.** Invalid input (out-of-range, `VP >= 0`,
  `RS <= 0`, non-finite) and requested `VGS > 0` -> error exit 2, no result.
  Solved point failing `VDS >= VGS - VP` (ohmic) -> values shown flagged
  `model_valid = false` + WARNING, exit 3. Residual is reported PASS/FAIL;
  a failed/absent cross-check also gates exit to 3.
- All five reviewer questions are now answered.

**Owner decision 6 — solver method (2026-12-15)**
- **Owner chose (c): bisection primary + closed-form quadratic cross-check.**
  Consequence: spurious root and small-`RS` precision loss become explicit test cases.
- Remaining step: owner approval of the short design doc
  (`docs/superpowers/specs/2026-12-15-jfet-analyzer-design.md`). No application code before that.

**Owner decision 7 — divergence gate (2026-12-15)**
- Short design was approved by owner (reply "1").
- **Owner chose (a): keep `--json` output and the marginal-saturation warning as
  documented extensions** (already in `docs/design.md` §4.4 / D13 and covered by tests),
  rather than removing them to match the short design exactly.

