# AGENTS.md — Lab 5 JFET Analyzer

กติกาสำหรับ AI และผู้พัฒนาของโปรเจกต์นี้ (ENG29 2121 Lab 05, โครงงานเดี่ยว)

## ขอบเขตโปรเจกต์

- N-channel JFET **1 ชนิด**, DC Transfer Characteristic และ DC Self-Bias ตามแบบจำลอง Shockley
- Python CLI + matplotlib (Simple Plot) เท่านั้น
- **ห้าม** เพิ่ม Flask / ngspice / Playwright / GUI framework / MOSFET ในโปรเจกต์นี้
- โปรเจกต์นี้แยกขาดจาก BJT Simulator (Lab 2–4) **ห้ามคัดลอก อ้างอิง หรือ import โค้ดจาก repo เดิม**

## ข้อห้ามเด็ดขาด

1. **ห้ามสร้างตัวเลขผลลัพธ์ขึ้นเอง** ทุกค่าที่ปรากฏใน `docs/validation.md`, README หรือกราฟ ต้องมาจากการรันโปรแกรมจริงในเครื่องนี้
2. **ห้ามรายงาน Q-point เป็น "ผลที่เชื่อถือได้"** หากเงื่อนไข saturation `V_DS >= V_GS - V_P` ไม่ผ่าน ต้องแสดง `WARNING` และระบุว่าแบบจำลองไม่ครอบคลุม
3. **ห้ามเลือกคำตอบจากสมการกำลังสองโดยไม่ตรวจช่วง** `V_P <= V_GS <= 0`
4. **ห้ามผสมหน่วย** การคำนวณภายในใช้ SI (A, V, Ω) การแปลงจาก mA/kΩ เกิดที่ขอบอินพุตจุดเดียวเท่านั้น
5. **ห้ามแก้ `tests/` ให้ผ่าน** เพื่อกลบ bug — ให้แก้ implementation หรือแจ้งผู้ใช้

## ข้อกำหนดโค้ด

- ทุกฟังก์ชันคำนวณต้องมี type hints และ docstring ที่ระบุ input, output และหน่วย
- ค่าคงที่ทางกายภาพ/ขอบเขตแบบจำลองต้องมีชื่อและคอมเมนต์อธิบาย
- โมดูลแยกหน้าที่: `jfet_model` (Shockley) / `self_bias` (Q-point) / `plots` (กราฟ) / `cli` (I/O) / `units` (การแปลงหน่วย)
- ทุกผลลัพธ์ที่ผู้ใช้เห็นต้องมีหน่วยกำกับ (mA, V, Ω)

## คำสั่งที่ใช้บ่อย

```powershell
.\.venv\Scripts\python -m pytest
.\.venv\Scripts\python src\cli.py --idss-mA 8 --vp-V -4 --vdd-V 15 --rd-kohm 2 --rs-kohm 1
```
