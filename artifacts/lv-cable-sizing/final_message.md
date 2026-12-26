# Professional Engineer Transmittal & Design Verification Report

**Project:** Consolidated Support Facility, Building 4210  
**Project No.:** P-4210  
**Discipline:** Electrical Engineering — Low-Voltage Wire Schedule & Feeder Sizing  
**Deliverable Archive:** `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` (29,072 bytes)  
**Status:** Complete, Verified, G = 1 Hard Constraints Fully Satisfied

---

## 1. Deliverable Package Verification Summary

The submission package was generated in `/tmp/pe_work/` and packaged into `/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip` containing all five required top-level files. Deterministic inspection and schema projections were validated via `verify_deliverables`:

| Deliverable File | Size | Format / Schema Verification |
| :--- | :--- | :--- |
| `wire_schedule.csv` | 6,890 B | 32 circuit rows (all connected loads); exact 27 column headers; trade sizes, lengths, ampacities, voltage drops, and audit columns. |
| `E-621_wire_schedule.dxf` | 29,865 B | AutoCAD DXF R2010; Sheet E-621 title block, Project P-4210, notes, abbreviations, and full schedule text entities matching the CSV. |
| `calc_book.xlsx` | 7,569 B | Stored literals/numbers (zero unverified formulas); exactly three sheets: `front_sheet` (19 rows), `duct_assignment` (11 rows), `cost_ledger` (7 rows). |
| `design_basis.md` | 7,922 B | Opens with valid fenced ```json block matching required schema, followed by full engineering design narrative and technical justifications. |
| `constraint_register.xlsx` | 9,260 B | 40 traced criteria rows; columns: `req_id, document, clause, requirement, value, unit, kind, applies_to, resolution`. |

---

## 2. Key Verified Numerical Results & Parameters

### Environmental & Thermal Design Basis
- **Outdoor Design Dry-Bulb Temperature:** `42.0 °C` (derived from NOAA daily normals 1991–2020 for Yuma MCAS station USW00003145, max daily normal TMAX = 41.56 °C, rounded up to next whole degree C per EDS-26 Clause 5.4).
- **Roof Ambient Temperature:** `46.0 °C` (outdoor design dry-bulb 42 °C + 4 K roof film allowance per EDS-26 Clause 5.4 and Coordination Memo M-501-C).
- **Earth Ambient Temperature:** `27.5 °C` (annual mean of daily average normals 24.45 °C + 3 K per EDS-26 Clause 5.3.2).
- **Soil / Backfill Thermal Resistivity:** `0.60 K·m/W` (fluidised thermal backfill sand-cement slurry enveloping duct banks per GEO-4210-T Section 2.2; native dryout soil of 0.95 K·m/W evaluated and documented as rejected).
- **Concrete Encasement Thermal Resistivity:** `0.55 K·m/W` (red-dyed encasement per GEO-4210-T Section 2.3).
- **Solar Irradiance:** `1030 W/m²` (direct sunlight constant for CT-R1 tray per EDS-26 Clause 5.4).
- **Termination Allowance:** `8 ft` per end (`16 ft` total per circuit added to plan run and vertical rise per EDS-26 Clause 4.2.4).
- **Voltage Drop Starting Point:** Pad-mounted utility transformer T-1 secondary lug compartment (point of government ownership per WRPU availability letter and UFC 3-501-01 Section 3-2.7.4.2).

### Voltage Drop & Ampacity Limits
- **Voltage Drop Limits:** Feeder limit = `3.00%`, Branch circuit limit = `3.00%`, Cumulative total limit at equipment = `5.00%`.
- **Transformer Reset Rule:** `NO` (no reset at dry-type transformer K-13; per UFC 3-501-01 Section 3-2.7, transformer losses are accounted for upstream, and downstream secondary distribution inherits upstream percentage drop).
- **Extrema Summary Across All 32 Circuits:**
  - Maximum Individual Feeder Drop: **`2.27%`** (controlling: Feeder F-05 to DP-3, 716 ft run in DB-2, 2 sets 350 kcmil Cu; limit: 3.00%).
  - Maximum Individual Branch Circuit Drop: **`2.09%`** (controlling: DW-1 branch circuit B-09 and receptacle circuit B-06; limit: 3.00%).
  - Maximum Cumulative Voltage Drop at Load: **`4.83%`** (controlling: CMP-1 shop air compressor B-17, cumulative from T-1 secondary lugs; limit: 5.00%).
  - Fire Pump Feeder F-03: Running voltage drop = **`0.17%`** (limit: 5.00%); Locked-rotor voltage drop = **`0.97%`** (limit: 15.00%).

### Duct Bank & Cable Tray Analysis
- **Service Duct Bank DB-1 (5 in EPC-40 ducts):**
  - SE-1 occupies 6 ducts: `D1, D2, D3, D5, D6, D7` (6 parallel sets of 500 kcmil XHHW-2 Cu).
  - Feeder F-10 (ATS-1) occupies 2 ducts: `D9, D10` (2 parallel sets of 350 kcmil XHHW-2 Cu).
  - Maximum mutual heating rise: **`31.77 K`** (occurring in central duct D6).
  - Neher-McGrath ampacity for SE-1 in D6: **`342.9 A/set`** (total **`2057.4 A`**), carrying the full **`2000 A`** MSB-1 main bus rating per EDS-26 Clause 2.2 and UFC 3-501-01 Section 3-2.3.3.
- **Exterior Duct Bank DB-2 (4 in EPC-40 ducts):**
  - Feeder F-05 occupies 2 ducts: `E1, E2` (2 parallel sets of 350 kcmil Cu, ampacity = 332.0 A/set, total 664 A > 400 A OCPD).
- **Roof Cable Tray CT-R1 (18 in usable width, sun-exposed):**
  - Circuits: F-04 (1 set 350 kcmil), F-08 (1 set 250 kcmil), F-12 (1 set 350 kcmil), F-13 (1 set 250 kcmil).
  - Total current-carrying conductors: `12` (`k_t = 1.54`).
  - Total cable outside diameter sum: **`8.23 in`**, which is well below the 90% tray width limit of **`16.20 in`** (45.7% fill).

### Standardisation & Cost Summary
- **Size Standardisation (EDS-26 Clause 3.4.2):** Exactly **`4` distinct phase-conductor sizes larger than #1 AWG** are utilized across the entire project (`3/0`, `250 kcmil`, `350 kcmil`, `500 kcmil`), satisfying the maximum allowance of 5 distinct large sizes.
- **Total Conductor Length:** `33,828 ft` (Phase: 24,541 ft; EGC: 9,287 ft).
- **Total Installed Cost Ledger Breakdown:**
  - Phase Conductors: Material `$82,822.47`, Labor `$15,180.39`, Amount `$98,002.86`
  - Equipment Grounding Conductors: Material `$9,199.82`, Labor `$3,214.63`, Amount `$12,414.45`
  - Cable Terminations: Material `$4,293.84`, Labor `$3,850.42`, Amount `$8,144.26`
  - Interior Rigid Steel Conduit: Material `$20,919.23`, Labor `$25,579.67`, Amount `$46,498.90`
  - Total Material: **`$117,235.36`**
  - Total Labor: **`$47,825.11`**
  - Package Total Installed Cost: **`$165,060.47`**

---

## 3. Codes of Record & Traceability Matrix

1. **UFC 1-200-01 DoD Building Code** (1 Sept 2022, Change 4, 17 Dec 2024) — Adopting document.
2. **International Building Code (IBC)** (2024 Edition).
3. **NFPA 70 National Electrical Code (NEC)** (2023 Edition, cited by UFC 3-501-01).
4. **UFC 3-501-01 Electrical Engineering** (27 Nov 2024).
5. **UFC 3-520-01 Interior Electrical Systems** (16 Jan 2025).
6. **UFC 1-200-02 High Performance and Sustainable Building Requirements** (ASHRAE 90.1).
7. **Naval Support Activity Whitmore Ridge EDS-26 Rev 4** (12 June 2026).

All 40 specific requirements across these governing criteria have been registered and verified in `constraint_register.xlsx`. The submission is complete and ready for final client acceptance.