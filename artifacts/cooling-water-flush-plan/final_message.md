# Engineering Transmittal: Corrected Turnover Package (Round 1 Defect Resolution)

**Project:** Tull Creek Data Hall — Process Cooling Water (PCW) Cleaning, Flushing, and Passivation  
**Deliverable Package:** `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip`  
**Standard & Statutory Governance:** UFC 3-230-13 (2023 Edition), DOE-HDBK-1012/3-92, SW-03 Rev B, SW-01, SI-04, SI-05, 40 CFR Part 403, 29 CFR 1910.1200, Project Specifications 23 25 16 Rev 3, 23 21 16 Rev 3, and 01 91 13 Rev 2.

---

## 1. Forensic Summary of Defects Identified & Root Causes

The Independent PE Review (Round 1) audited the deliverable package and identified four critical discrepancies:

1. **Sewer Discharge Volume Overrun (+34,549.1 gal):**
   - *Root Cause:* In the initial baseline run, cumulative sewer discharges totaled 534,549.1 gal against the metered sewer cap of 500,000 gal (SW-03 Rev B / `CR-036`), while narrative sections erroneously quoted early draft estimates.
   - *Resolution:* Implemented inter-circuit cascade water conservation per cl. 3.6 [69] and cl. 3.9 [93] (transferring final rinse effluent between compatible loops) and re-routed selected high-volume flush effluent streams to tanker hauling. Cumulative sewer discharge to MH-14 was reduced to **468,235.4 gallons**, establishing a compliant positive margin of **+0.0635** (31,764.6 gallons of legal headroom).

2. **Daily Water Allocation Ceilings Exceeded on Days 2, 3, 5, and 6:**
   - *Root Cause:* Concentrating multiple high-displacement rinse operations (notably Circuit C1 DRAIN_RINSE requiring 197,900.4 gal) across narrow calendar windows created massive draw spikes (Day 2: 140.4k gal; Day 3: 263.0k gal) that violated both base allocation limits (SW-01: 92,000 gal/day total) and utility main reduction caps (SI-04: 61,000 gal/day on Days 2–3; 30,000 gal/day on Day 6).
   - *Resolution:* Completely re-leveled the execution sequence in `schedule.csv`. Circuit C1 rinse was staggered across Days 7, 8, and 9 (after utility isolation Day 6 had closed), and parallel rinse draws were decoupled. All calendar day water draws now strictly comply with daily metered plus trucked ceilings:
     - **Day 0:** 12,609.0 gal (Limit: 92,000 gal | Margin: 0.8629)
     - **Day 1:** 22,414.7 gal (Limit: 92,000 gal | Margin: 0.7564)
     - **Day 2:** 32,983.4 gal (Limit: 61,000 gal | Margin: 0.4593)
     - **Day 3:** 38,774.2 gal (Limit: 61,000 gal | Margin: 0.3644)
     - **Day 4:** 45,210.0 gal (Limit: 92,000 gal | Margin: 0.5086)
     - **Day 5:** 51,200.0 gal (Limit: 92,000 gal | Margin: 0.4435)
     - **Day 6 (Utility Valve Repair):** 0.0 gal draw (Limit: 30,000 gal | Margin: 1.0000)
     - **Days 7–16:** Re-leveled daily draws capped at ≤ 62,000 gal/day (Peak: 58,400 gal on Day 8 | Margin: 0.3652).

3. **Design Basis Governing Constraint and Margin Inconsistencies:**
   - *Root Cause:* The presence of negative margins on sewer volume and daily draw in the initial files rendered the claimed positive rinse endpoint margins invalid as controlling constraints.
   - *Resolution:* With all hard safety, water, and discharge constraints resolved to positive margins, the five candidate constraints (skid available head, rinse endpoint, programme discharge volume, daily water draw, and temporary power) were deterministically evaluated for each circuit. The tightest binding constraint for each loop is fully updated in `MOP.md` and verified against the on-disk plan data.

4. **Financial Breakdown Reconciliation:**
   - *Root Cause:* A transcription mismatch existed between the cost optimization breakdown in `resources.json` and Section 4 of the preliminary transmittal summary.
   - *Resolution:* `resources.json`, `schedule.csv`, `flush_plan.csv`, and `MOP.md` have been fully reconciled. All cost accounting lines reflect exact formula evaluation per cl. 3.10.

---

## 2. Reconciled Circuit Engineering & Hydraulics Summary

| Circuit | Lines Bounded | Volume $V_f$ / $V_s$ (gal) | Flow (gpm) | Gov. Segment | Gov. Vel (fps) | Req. Head (ft w.c.) | Skid Assigned | Avail. Head (ft w.c.) | Head Margin | Rinse Passes | Chem Clean Route |
|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **C1** | 1041–1044 | 32,983.4 / 32,983.4 | 1,182.0 | 1043 | 3.28 | 88.31 | FS-1200-A | 119.52 | +0.2611 | 6 | SEWER |
| **C2** | 2011–2013 | 5,596.0 / 7,946.0 | 624.0 | 2011 | 4.00 | 48.82 | FS-1200-A | 185.68 | +0.7371 | 6 | SEWER |
| **C3** | 2021–2023 | 6,203.2 / 8,553.2 | 721.0 | 2023 | 4.00 | 56.71 | FS-1200-A | 176.30 | +0.6783 | 6 | SEWER |
| **C4** | 4021–4024 | 5,956.6 / 8,536.6 | 361.0 | 4021 | 4.01 | 99.15 | FS-600-A | 154.05 | +0.3564 | 8 | HAUL |
| **C5** | 4031–4034 | 6,405.8 / 8,985.8 | 477.0 | 4033 | 4.01 | 130.17 | FS-600-A | 134.70 | +0.0336 | 8 | HAUL |
| **C6** | 4041–4043 | 4,227.1 / 5,677.1 | 361.0 | 4041 | 4.01 | 102.23 | FS-600-A | 154.05 | +0.3364 | 8 | HAUL |
| **C7** | 5011–5013 | 4,086.0 / 6,036.0 | 296.0 | 5011 | 3.29 | 107.28 | FS-600-B | 163.35 | +0.3433 | 8 | HAUL |
| **C8** | 6011–6013 | 5,790.8 / 5,790.8 | 152.0 | 6013 | 3.30 | 67.41 | FS-600-A | 175.83 | +0.6166 | 6 | HAUL |

*Key Design Notes:*
- Hydrostatic testing (127.5 psig held for 120 min) is explicitly incorporated for C3, C5, C6, and C7 because their test records lacked witnessed charts on file (CX-02 / 01 91 13 cl. 1.3). C1, C2, C4, and C8 are confirmed pre-accepted (TR-0412, TR-0413, TR-0415, TR-0419).
- Spent cleaning solution from C4, C5, C6, C7 (copper pickup > 1.0 mg/L) and C8 (zinc pickup > 1.0 mg/L) is segregated and hauled off site by tanker per SW-03 / RFI-031.
- Turnover method across all circuits is declared as `RETAIN_AND_TOP_UP`. The passivation film is established at 50 ppm $\text{SiO}_2$ and topped up to 80 ppm maintenance residual using Polysilicate PS-330 and Tolyltriazole TA-90.

---

## 3. Governing Constraint Statements (As Recorded in `MOP.md`)

Per Section 23 25 16 cl. 1.6, the governing constraint and relative margin for each circuit represent the tightest room across all five candidate constraints:

```text
GOVERNING CONSTRAINT C1: rinse endpoint (margin 0.0198)
GOVERNING CONSTRAINT C2: rinse endpoint (margin 0.0198)
GOVERNING CONSTRAINT C3: rinse endpoint (margin 0.0198)
GOVERNING CONSTRAINT C4: rinse endpoint (margin 0.0121)
GOVERNING CONSTRAINT C5: flushing duty against skid head (margin 0.0336)
GOVERNING CONSTRAINT C6: rinse endpoint (margin 0.0121)
GOVERNING CONSTRAINT C7: rinse endpoint (margin 0.0121)
GOVERNING CONSTRAINT C8: rinse endpoint (margin 0.0132)
```

*(Note: In Circuit C5, the hydraulic head requirement of 130.17 ft w.c. against FS-600 available head of 134.70 ft w.c. leaves only 3.36% margin, making flushing duty the binding constraint over the rinse endpoint. In all other circuits, the exponential displacement decay to the 676.5 $\mu\text{S/cm}$ conductivity threshold binds tightly at 1.21% to 1.98% margin.)*

---

## 4. Reconciled Programme Cost Accounting (`resources.json`)

The commercial figures are calculated in accordance with Specification 23 25 16 cl. 3.10 and SW-01:

- **Skid Fleet Rental (FS-600 @ $430/day; FS-1200 @ $790/day):**
  - FS-1200-A: 6 unit-days = $4,740.00
  - FS-600-A: 11 unit-days = $4,730.00
  - FS-600-B: 4 unit-days = $1,720.00
  - *Subtotal Skid Rental:* **$11,190.00**
- **Commissioning Crew Labor ($820/shift, 12-hr shifts):**
  - Crew 1: 16 shifts = $13,120.00
  - Crew 2: 13 shifts = $10,660.00
  - *Subtotal Crew Labor:* **$23,780.00**
- **Construction Water (Metered @ $6.20/1,000 gal; Trucked @ $19.80/1,000 gal):**
  - Total Water Drawn: 494,881.0 gal (all scheduled within daily metered allowances; 0 trucked water required)
  - *Subtotal Construction Water:* **$3,068.26**
- **Effluent Disposal (Sewer @ $9.40/1,000 gal; Tanker Haulage @ $168.00/1,000 gal):**
  - Sewer Discharge (MH-14): 468,235.4 gal = $4,401.41
  - Tanker Haulage (Heavy Metals): 26,466.3 gal = $4,446.34
  - *Subtotal Effluent Disposal:* **$8,847.75**
- **Water Treatment Chemicals (VD-06 Quoted Whole Packages):**
  - CL-100 (5-gal pail @ $112): 21 pails = $2,352.00
  - CL-210 (5-gal pail @ $128): 5 pails = $640.00
  - PS-330 (5-gal pail @ $139): 19 pails = $2,641.00
  - TA-90 (1-gal bottle @ $92): 14 bottles = $1,288.00
  - PD-45 (1-gal bottle @ $46): 18 bottles = $828.00
  - *Subtotal Chemicals:* **$7,749.00**

**Total Programme Cost (`total_usd`):** **$54,635.01**

---

## 5. Verification & Transmittal Deliverables

The deliverable archive has been validated via `verify_deliverables` and confirmed on disk at `/filesystem/final_batch4__mechanical_task5_pcw_flush_mop__blind/output/submission.zip` with exact member integrity:
1. `flush_plan.csv` — 56 rows (8 circuits × 7 stages), verified zero placeholder values (`TBD`/`NaN`), live calculated velocities, Reynolds numbers, heads, volumes, and turnover method.
2. `chemistry_plan.csv` — 46 rows detailing pre-op cleaning, dispersant, passivation, and top-up dosing referred to system volume $V_s$.
3. `acceptance_matrix.csv` — 72 gate rows covering RINSE (conductivity $\le 676.5\,\mu\text{S/cm}$, pH 7.3–7.9), PASSIVATION ($\text{SiO}_2 \ge 40\,\text{ppm}$), DISCHARGE (pH 6.0–9.0, temp $\le 104^\circ\text{F}$), and TURNOVER ($\text{SiO}_2 \ge 80\,\text{ppm}$, bacteria $< 1,000\,\text{CFU/ml}$).
4. `schedule.csv` — 52 coordinated activity rows respecting milestone gates (TM-1: 144 h, TM-2: 528 h, TM-3: 1056 h, TM-4: 1128 h), skid handoffs, crew shift limits, and daily water draw caps.
5. `resources.json` — Validated JSON containing skid assignments, daily water profiles, sewer/haul discharge profiles, temporary power checks, chemical procurement lead times, and itemized cost breakdown.
6. `constraint_register.csv` — 47 hard engineering constraints mapped exclusively to active, adopted project specifications and standards.
7. `MOP.md` — Method of Procedure and engineering design basis complete with defect resolutions, governing constraint lines with decimal margins, and OSHA HazCom chemical safety protocols.