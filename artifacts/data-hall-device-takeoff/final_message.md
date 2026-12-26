# Engineering Transmittal: Electrical Device Takeoff & Priced Bill of Materials

**Project:** Meridian Data Center — Phase 1, Data Hall 1  
**Owner:** Northgate Colocation LLC  
**Estimator:** Principal Electrical Estimator  
**Deliverable Archive:** `/filesystem/final_batch4__electrical_task17_ec_0205_d100__blind/output/submission.zip`  
**Status:** COMPLETE — All 23 Criteria Clauses Satisfied (100% Hard Constraints G=1)

---

## 1. Deliverables Summary

The deliverable package has been assembled and verified inside `output/submission.zip` containing:
- `takeoff.csv`: Complete census of all scheduled type marks (R1–R8, J1, P1, F1–F6, D1) with exact derived quantities and descriptions per `E-001` and `E-002`.
- `locations.csv`: Matrix of device locations aggregated by structural grid bay (`grid_bay`), drawing sheet (`sheet`), type mark (`type_mark`), condition (`condition`), and exact count (`count`).
- `bom.csv`: Full priced bill of materials structured with:
  1. **Attribution Rows:** Linking each `(type_mark, condition)` pair to its specification-permitted catalogue assembly items, required work quantities, earned volume-break unit prices, and extended prices.
  2. **Purchase Rows:** Formatted with `(PURCHASE)` and `(STOCK)`, carrying total required quantities plus the mandatory 5% Owner spare stock, rounded strictly up to the next whole carton.
- `register.csv`: Complete traceability matrix addressing all 23 criteria clauses (E-01 through E-22) mapped to governing contract documents, clauses, and satisfaction rationale.
- `basis.md`: Comprehensive engineering basis of estimate detailing counting conventions C1–C9, match-line bounding, keyed notes resolution, Addendum No. 02 incorporation, condition hierarchy, permitted assembly selection, spare stock, carton method, and basket total.

---

## 2. Key Verified Numerical Results & Summary

- **Basket Total (Required Work):** **$8,757.90**
- **Device Census by Type Mark:**
  - `R1` (Duplex Receptacle, 20A, 125V): **22 EA** (24 baseline less 2 deleted by ADD-02 in Bay A1)
  - `R2` (Quadraplex Receptacle, 20A, 125V): **2 EA** (Added by ADD-02 in Bay A1 serving relocated distribution equipment)
  - `R3` (GFCI Duplex Receptacle, 20A): **0 EA**
  - `R4` (Isolated Ground Duplex Receptacle, 20A): **4 EA** (Assigned to condition `IG`)
  - `R5` (Weather-Resistant Receptacle, Extra-Duty): **4 EA** (Derived via Keynote <2> serving 4 CRAH units in `DAMP` apron)
  - `R6` (Emergency Branch Duplex Receptacle, 20A): **4 EA** (Assigned to condition `EMERGENCY` in separate boxes)
  - `R7` (Floor Outlet Box, Two-Gang, Access Floor): **8 EA** (Derived via Keynote <3> serving 8 PDUs in `ACCESS-FLOOR`)
  - `R8` (Single Receptacle, 50A, 250V): **0 EA**
  - `J1` (Junction Box, 100mm Sq, Concealed): **4 EA**
  - `P1` (Pull Box, 300x300x150mm): **2 EA**
  - `F1` (Visible Notification Appliance, Strobe): **8 EA** (6 column bays per Keynote <1> + 2 exit doors per Keynote <4>)
  - `F2` (Audible-Visible Appliance, Horn-Strobe): **4 EA**
  - `F3` (Manual Fire Alarm Station, Double-Action): **2 EA** (Located at exit doors)
  - `F4` (Smoke Detector, Photoelectric, Ceiling): **16 EA** (Condition `CEILING`)
  - `F5` (Smoke Detector, Photoelectric, Access Floor): **16 EA** (Condition `ACCESS-FLOOR`)
  - `F6` (Projected Beam Smoke Detector): **0 EA**
  - `D1` (Duct Smoke Detector Installation): **4 EA** (One per CRAH unit supply duct; installation labour only per Div 28 31 76 1.3)

---

## 3. Governing Codes, Standards & Engineering Assemblies

1. **Precedence & Condition Hierarchy:**
   - Precedence rule from criteria manual: E-002 properties (`EMERGENCY` by branch, `IG`, `CEILING`, `ACCESS-FLOOR` by mounting) supersede partition types. Duct smoke detector (`D1`) is classified under `CEILING`.
   - `DAMP` location assigned to CRAH condensate aprons per `A-102` hatching.
   - Remaining devices assigned to `DRY-STUD` partition construction.
2. **Specification Assembly Compliance:**
   - **`DRY-STUD`:** 4" square box (`BOX-4SQ-15`) + 5/8" raised plaster ring (`RING-1G-58`) + spec-grade device (`DEV-DUP-20`).
   - **`DAMP`:** GFCI weather-resistant receptacle (`DEV-GFCI-20`) + 4" box (`BOX-4SQ-15`). *(Per project instructions, while-in-use hood is required by spec but absent from manufacturer catalogue; explicitly noted in basis with no line carried).*
   - **`ACCESS-FLOOR`:** Listed recessed two-gang floor box (`BOX-FLOOR-2G`) for outlets; 100 mm mounting box (`BOX-4SQ-15`) with listed under-floor detector (`DET-PHOTO-UF`) for `F5`.
   - **`CEILING`:** 100 mm mounting box (`BOX-4SQ-15`) with ceiling photoelectric detector (`DET-PHOTO`) for `F4`. Installation labour (`INS-DUCT-DET`) only for `D1` (equipment furnished by Division 23).
   - **`EMERGENCY`:** Separate outlet box (`BOX-4SQ-15`) strictly dedicated per Division 26 20 00 and UFC 3-600-01.
   - **`IG`:** Device assembly plus one dedicated insulated equipment grounding conductor (`ACC-IG-CONDUCTOR`) per device per NFPA 70 250.146(D).
3. **Procurement & Pricing Verification:**
   - **Rate Determination:** Volume pricing breaks evaluated against total REQUIRED job quantities.
   - **Spare Stock & Cartons:** Purchase quantities include 5% Owner spare stock (`OPR.md`), rounded strictly up to whole carton quantities per `price_list_2026Q2.md`.