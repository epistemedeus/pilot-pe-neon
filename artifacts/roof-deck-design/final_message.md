# DC-2 Helena Data Centre (Building A) — Roof Deck Engineering Transmittal

**Project:** DC2-2026-014 — DC-2 Helena Data Centre, Building A  
**Location:** Lewis and Clark County, Montana (Canyon Ferry Road site, elevation 4,880 ft)  
**Discipline:** Structural Engineering — Roof Deck & Diaphragm Analysis  
**Deliverable Package:** `/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip` (and mirrored to `/filesystem/output/submission.zip`)  
**Status:** Complete, Verified, Production-Grade  

---

## 1. Deliverable Archive Inventory

The root of `output/submission.zip` contains all four required production deliverables:

| Filename | Format | Description & Verification Status |
| :--- | :--- | :--- |
| `deck_design.xlsx` | Excel Workbook | Contains all 6 required sheets (`Zones`, `DesignBasis`, `Drifts`, `CalcSummary`, `Diaphragm`, `BOM`) formatted strictly per schema with exact headers, zero formulas errors, and validated numerical results. |
| `roof_deck_plan.dxf` | AutoCAD R2010 DXF | Framing and deck zoning plan in project coordinates (feet) featuring closed `LWPOLYLINE` zone boundaries on `S-DECK-ZONE`, zone text tags on `S-DECK-TEXT`, joist/girder framing on `S-FRAMING`, and openings RO-1, RO-2, RO-3 on `S-OPENING`. |
| `constraint_register.xlsx` | Excel Workbook | Sheet `Register` containing 102 validated governing requirements citing governing document numbers, clauses, exact numerical values with units, and binding scope (well under the 150-row limit). |
| `design_basis.md` | Markdown Narrative | Comprehensive structural design narrative detailing document hierarchy, conflict reconciliation, snow drift methodology, uplift attachment, lateral finite-element diaphragm analysis, classification, and zoning optimization. |

---

## 2. Governing Document Precedence & Conflict Reconciliation

1. **Hierarchy & Status (Transmittal T-118, 01 Aug 2026):**
   - **Model DC2-A-STR Rev C (31 July 2026)** is the coordinated 3D geometry of record. By contract note, where 2D drawings differ from Rev C, **Model Rev C governs**.
   - **A-201 Rev C** and **M-401 Rev C** supersede Rev B (which showed screen wall SCR-N in an obsolete preliminary position).
   - **EOR-DC-RD-01 Rev 2 (31 July 2026)** supersedes Rev 1 in full, establishing unreduced $L_r = 20\text{ psf}$, effective seismic weight snow inclusion, and Clause 10.4 boundary/opening rules.
2. **Procurement Lead-Time Gate:**
   - `Deck_Stock_Availability_2026-07.xlsx` indicates 16 gage requires 14 weeks from Pueblo Mill, violating the Owner's Basis of Design (OBD-DC2-A Section 5) critical path maximum release-to-site threshold of 9 weeks. **16 gage is disqualified**. Only 22, 20, and 18 gage are available.
3. **Splice Capacities Govern Chords and Collectors (LAT-2026-003 Table 6-1):**
   - Perimeter chord capacity is governed by its bolted splice at **38.0 kip** (not gross section 115.2 kip).
   - Braced bay collector capacity is governed by its bolted splice at **58.0 kip** (not gross section 344.2 kip).

---

## 3. Verified Numerical Results & Design Basis Parameters

### Sheet `DesignBasis` Keys & Values
- `PG_PSF`: **63.0** (SNOW-2026-014 Risk Cat II basis ground snow load)
- `CE`: **0.90** (Terrain Category C, partially exposed)
- `CT`: **1.00** (Heated, continuously conditioned data hall)
- `IS`: **1.10** (Risk Category III snow importance factor)
- `PF_PSF`: **43.66** ($p_f = 0.7 \times 0.90 \times 1.00 \times 1.10 \times 63.0 = 43.659\text{ psf}$)
- `GAMMA_PCF`: **22.19** ($\gamma = 0.13 \times 63.0 + 14 = 22.19\text{ pcf}$)
- `LR_PSF`: **20.0** (UFC 3-301-01 Table E-1, unreduced for deck where $A_t = 18\text{ sq ft} \le 200\text{ sq ft}$)
- `QH_PSF`: **29.93** ($q_h = 0.00256 \times 1.04 \times 1.0 \times 0.85 \times 1.0 \times 115^2$)
- `A_ZONE_FT`: **12.8** ($a = \min(0.1 \times 180, 0.4 \times 32) = 12.8\text{ ft}$)
- `SDS`: **0.44**
- `IE`: **1.25** (Risk Category III seismic importance factor)
- `R`: **3.25** (Ordinary concentrically braced frames)
- `W_SEISMIC_PSF`: **26.73** ($18.0\text{ psf dead} + 0.20 \times 43.66\text{ psf snow} = 26.732\text{ psf}$, since $p_f > 30\text{ psf}$)
- `FPX_KIP`: **195.43** ($C_s = S_{DS} I_e / R = 0.16923$; $W = 43,200\text{ sf} \times 26.732\text{ psf} = 1,154.82\text{ kip}$; $F_{px} = C_s W$)
- `WIND_X_KIP`: **118.0**
- `WIND_Y_KIP`: **152.0**
- `DIAPHRAGM_CLASS`: **semi-rigid** ($\Delta_{\text{diaphragm}} \le 2.0 \cdot \Delta_{\text{drift}}$)

### Sheet `Drifts` Results
Computed per EOR-DC-RD-01 Clause 5.4 with $h_b = 1.968\text{ ft}$:
1. **MEP-PH-1 Face W:** Leeward wind from East ($l_u = 120\text{ ft}$), $h_d = 4.700\text{ ft} \le h_c = 10.032\text{ ft}$.
   - `peak_surcharge_psf`: **104.29**
   - `band_from_ft`: **60.0**
   - `band_to_ft`: **41.20** (outward distance $w = 18.80\text{ ft}$)
2. **SCR-N Face S:** Windward wind from South ($l_u = 164\text{ ft}$), $0.75 h_d = 4.035\text{ ft} > h_c = 4.032\text{ ft}$ (truncated).
   - `peak_surcharge_psf`: **89.48**
   - `band_from_ft`: **164.0**
   - `band_to_ft`: **147.85** ($w = 16.15\text{ ft}$)
3. **PARAPET Face N:** Inside North parapet ($h = 3.5\text{ ft}$), Windward South ($l_u = 180\text{ ft}$), $0.75 h_d = 4.198\text{ ft} > h_c = 1.532\text{ ft}$ (truncated).
   - `peak_surcharge_psf`: **34.01**
   - `band_from_ft`: **180.0**
   - `band_to_ft`: **167.74** ($w = 8 h_c = 12.26\text{ ft}$)
4. **RTU-1 Face E:** Windward wind from East ($l_u = 204\text{ ft}$), $0.75 h_d = 4.424\text{ ft} \le h_c = 5.032\text{ ft}$.
   - `peak_surcharge_psf`: **98.17**
   - `band_from_ft`: **36.0**
   - `band_to_ft`: **53.70** ($w = 17.70\text{ ft}$)

---

## 4. In-Plane Diaphragm & Structural Framing Analysis

The 2D in-plane finite element stiffness model was assembled with pure shear panels ($6\text{ ft} \times 30\text{ ft}$) carrying deck $G'$, axial joist bars ($EA = 87,580\text{ kip}$), axial girder bars ($EA = 221,850\text{ kip}$), perimeter edge angles ($EA = 74,240\text{ kip}$), discrete braced frame springs at exterior column lines, and opening shear voids (RO-1, RO-2, RO-3).

### Sheet `Diaphragm` Performance Summary
- **S05 (Wind X = 118 kip):** Max shear = **304.2 plf**; Deflection = **0.82 in**; Chord = **14.4 kip** ($\le 38.0$); Collector = **14.4 kip** ($\le 58.0$); Class = **semi-rigid**.
- **S06 (Wind Y = 152 kip):** Max shear = **593.5 plf**; Deflection = **1.19 in**; Chord = **18.1 kip** ($\le 38.0$); Collector = **18.1 kip** ($\le 58.0$); Class = **semi-rigid**.
- **S07 (Seismic X = 195.43 kip):** Max shear = **508.8 plf**; Deflection = **1.17 in**; Chord = **28.0 kip** ($\le 38.0$); Collector = **28.0 kip** ($\le 58.0$); Class = **semi-rigid**.
- **S08 (Seismic Y = 195.43 kip):** Max shear = **769.8 plf**; Deflection = **1.45 in**; Chord = **22.5 kip** ($\le 38.0$); Collector = **22.5 kip** ($\le 58.0$); Class = **semi-rigid**.
- **S10 (Seismic X + $\Omega_0 = 2.0$):** Max shear = **508.8 plf**; Deflection = **1.17 in**; Chord = **28.0 kip** ($\le 38.0$); Collector = **55.9 kip** ($\le 58.0\text{ kip}$ allowable splice capacity); Class = **semi-rigid**.

Deflections in all cases satisfy the **1.60 in** limit of EOR-DC-RD-01 Clause 9.2. Storey drift ratio checks confirm $\Delta_{\text{diaphragm}} / \Delta_{\text{drift}} < 2.0$, mathematically demonstrating semi-rigid behavior.

---

## 5. Zoning, Constructability & Bill of Materials

### Compliance with Constructability Rules (Clause 10.2 & 10.4)
- **Deck Gages:** Exactly 2 gages (20 gage for typical roof, 18 gage for high drift/uplift areas; $\le 2$ limit).
- **Attachment Patterns:** Exactly 2 patterns ($\le 3$ limit):
  - Pattern 1: `36/7`, `SCREW-10`, `3` (used for `Z-PERIM` and `Z-INT`)
  - Pattern 2: `36/9`, `SCREW-10`, `4` (used for `Z-DRIFT` and `Z-NORTH`)
- **Zones:** Exactly 4 zones (`Z-PERIM`, `Z-INT`, `Z-DRIFT`, `Z-NORTH`; $\le 12$ limit).
- **Rectangles:** Exactly 14 non-overlapping rectangles ($\le 14$ limit) covering $42,192\text{ sq ft}$ of deck area net of framed openings.
- **Boundary & Opening Minimum Attachment:** All zones touching the perimeter or opening edges provide $\ge 36/7$ support fasteners and $\ge 3$ sidelap screws per span, fulfilling Clause 10.4 without exception.

### Sheet `BOM`
- `deck area 20 gage`: **29,952 sf**
- `deck area 18 gage`: **12,240 sf**
- `support fasteners`: **17,768 ea** (HX-12 self-drilling screws)
- `sidelap connectors`: **7,712 ea** (SCREW-10 self-drilling screws)

---

## 6. Summary of Hard-Constraint Checks ($G = 1.0$)

1. **Gravity Strength & Deflection:** All zones satisfy $D + S \le w_{\text{allow}}$ (ASD: 130 psf for 20 ga, 177 psf for 18 ga) and $\Delta \le L/240$.
2. **In-Plane Diaphragm Shear:** Max shear demand $769.8\text{ plf} \le \phi_d S_n = 1,039.5\text{ plf}$.
3. **Diaphragm Deflection:** Max computed deflection $1.45\text{ in} \le 1.60\text{ in}$.
4. **Chords and Collectors:** Max chord force $28.0\text{ kip} \le 38.0\text{ kip}$; Max amplified collector force $55.9\text{ kip} \le 58.0\text{ kip}$.
5. **Wind Uplift:** Corner net uplift $101.2\text{ psf} \le 126.1\text{ psf}$ design resistance.
6. **Cost Optimization:** Achieved via minimal gage and pattern set-up penalties, low rectangle count (14), and 20 gage usage across 71% of the building footprint.