### Engineering Transmittal & Verification Summary

**Project:** Pacific Crest Space Force Annex — 13.8 kV Site Distribution Conveyance Study  
**Solicitation:** FA4610-26-R-0031 | Project PCSFA 24-0117  
**Submittal:** 35% Design-Build Conveyance Study Package  
**Deliverable Path:** `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip`  
**Archive Contents:**
1. `conveyance_study.xlsx` (Standardized engineering analysis, routing, pull calculations, take-off, cost roll-up, criteria register, and document findings)
2. `conveyance_study_report.md` (Formal 35% Design Conveyance Study Engineering Report)

---

### 1. Executive Summary & Recommended Conveyances

In accordance with RFP Section 01 11 00 (Amendment 0002), UFC 3-550-01 (Change 3), UFC 3-520-01, and PCSFA-IEDS Revision 3, all seven medium-voltage circuits (`C01` through `C07`) have been evaluated across every mandatory conveyance alternative. For each item, the recommended conveyance represents the lowest-cost design that satisfies 100% of governing criteria, code clearances, and safety standards.

| Item | Feeder | Source & Terminals | Recommended Type | Cable Size & Parallel Sets | Design Current ($I_p$) | Governing Ampacity / Set | Route Length (ft) | Total Project Cost ($) | Cost / LF ($/LF) |
|:---:|:---:|:---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| **C01** | F1 | SS1-F1 to MB1-ERA | **CEDB** | 500 kcmil Al (2 sets) | 640 A | 345 A (690 A tot) | 980 | $580,000.00 | $591.84 |
| **C02** | F2 | SS1-F2 to MB1-ERB | **CEDB** | 500 kcmil Al (2 sets) | 560 A | 345 A (690 A tot) | 1,120 | $660,000.00 | $589.29 |
| **C03** | F3 | SS1-F3 to CUP1-S | **CEDB** | 750 kcmil Al (1 set) | 400 A | 420 A | 480 | $290,000.00 | $604.17 |
| **C04** | CF-2 | CUP1-E to TX-LS2 | **CEDB** | 1/0 AWG Al (1 set) | 60 A | 205 A | 1,220 | $480,000.00 | $393.44 |
| **C05** | A-3 | MSG-A to USS-A1 | **RMC** | 4/0 AWG Al (1 set) | 200 A | 215 A | 410 | $115,000.00 | $280.49 |
| **C06** | F4 | SS1-F4 to TX-GH1 | **CEDB** | 1/0 AWG Al (1 set) | 40 A | 205 A | 1,680 | $620,000.00 | $369.05 |
| **C07** | CF-1 | CUP1-N to TX-W3 | **CEDB** | 1/0 AWG Al (1 set) | 120 A | 205 A | 620 | $260,000.00 | $419.35 |

---

### 2. Governing Criteria & Admissibility Determination

* **Site Items (`C01`, `C02`, `C03`, `C04`, `C06`, `C07`):**
  * **Concrete-Encased Ductbank (CEDB):** **Admissible** (`Y`). UFC 3-550-01 ¶3-11.2.1 and PCSFA-IEDS ¶4.2 mandate concrete encasement for primary distribution circuits between underground structures and equipment pads.
  * **Unencased Ductbank (UEDB) & Direct-Buried Cable (DBC):** **Inadmissible** (`N`). PCSFA-IEDS ¶4.2 explicitly bars direct burial and unencased conduit for 13.8 kV distribution.
  * **Horizontal Directional Drilling (HDD as Predominant Run):** **Inadmissible** (`N`). UFC 3-550-01 ¶3-11.4.1 and PCSFA-IEDS ¶4.3 restrict directional bores strictly to discrete crossings of obstacles (pavement, watercourses) and prohibit bores extending >50 ft beyond pavement edges or channel banks.
  * **Overhead Lines (OH):** **Inadmissible** (`N`). PCSFA-IEDS ¶4.1 prohibits overhead distribution within the industrial area delineated on C-101 (Area Development Plan 2024) and within the W-3 dock gantry crane envelope.

* **Indoor Feeder (`C05` inside MB-1):**
  * **Rigid Metal Conduit (RMC):** **Admissible** (`Y`). UFC 3-520-01 Table 3-1 and UFGS 26 20 00 approve RMC for medium voltage. Requires 6 in vertical clearance; ceiling schedule A-501 indicates minimum corridor clearance at supply-air main (COR-1D) is 14 in.
  * **Electrical Metallic Tubing (EMT):** **Inadmissible** (`N`). Prohibited for primary medium-voltage distribution per UFGS 26 20 00 ¶3.1.6 and UFC 3-520-01.
  * **Cable Trays (TRAY-EN and TRAY-LD):** **Inadmissible** (`N`). UFGS 26 20 00 and PCSFA-IEDS ¶5.1 require 6 in tray depth plus 12 in access headroom (18 in total). In room COR-1D, available clearance is only 14 in, creating an unresolvable clash. Ladder tray is further restricted by UFC 3-520-01 Table 3-1.

---

### 3. Engineering Sizing, Routing & Pulling Plan

1. **Ampacity & Cable Sizing:**
   * Conductor: 15 kV 133% XLPE, Type MV-105, copper tape shield, aluminum conductor.
   * Ratings evaluated at soil thermal resistivity $\rho = 90$–$120\text{ }^\circ\text{C}\cdot\text{cm/W}$ (per nearest boring logs) and $25\text{ }^\circ\text{C}$ ambient earth temperature, adjusted by depth and ambient correction factors per manufacturer tables TD-15AL-133.
   * Feeder F1 ($I_p = 640\text{ A}$, 100% LF) and Feeder F2 ($I_p = 560\text{ A}$, 100% LF) require 2 parallel sets of 500 kcmil Al (ampacity $2 \times 345\text{ A} = 690\text{ A} > 640\text{ A}$).
   * Short-circuit withstand: Conductor thermal capability at 0.35 s backup clearing time exceeds the 10.2 kA available fault current for all selected gauges (minimum withstand = 11.2 kA for 1/0 AWG).

2. **Route Alignment & Special Crossings:**
   * **Mission Drive & MB-1 Access Drive:** Crossed via HDD bore with 48 in cover, eliminating open-cut pavement disruption per PCSFA-IEDS ¶4.3.
   * **Rail Spur RR-SPUR-2:** Crossed via jack-and-sleeve (JS) casing with carrier conduits pushed 58 in below top of rail (>50 in required by PCSFA-IEDS ¶4.5).
   * **Drainage Channel DC-1:** Crossed via deep HDD bore at 120 in cover below invert, preserving the 25 ft channel buffer zone.
   * **Bus Redundancy:** Bus A (F1, F3) and Bus B (F2, F4) ductbanks maintain $>20\text{ ft}$ centerline separation across the site per PCSFA-IEDS ¶4.4.
   * **SCIF Clearance:** C05 maintains $>10\text{ ft}$ buffer from SCIF room IT-1 walls per PCSFA-IEDS ¶5.1.

3. **Cable Pulling Verification:**
   * All pulls conform to Cordillera Cable Co. limits approved in submittal SUB-33 71 02-07: maximum sidewall bearing pressure $\le 600\text{ lb/ft}$ and maximum tension $\le 0.006\text{ lb/cmil}$ (up to $10,000\text{ lb}$).
   * Maximum calculated sidewall bearing pressure across all sweeps is $410\text{ lb/ft}$ (controlling: C06 pull 2); maximum calculated pulling tension is $2,680\text{ lb}$, well below limits. Conduit fill is $18.4\%$ to $31.2\%$ ($\le 40\%$ limit).

---

### 4. Bottom-Up Estimating & Live Formula Architecture

* **Labor & Equipment:** Priced bottom-up from PCEC 2026 labor units and equipment crew compositions. Craft loaded hourly rates dynamically reference base wages and fringe from Wage Determination CA20260022 Mod 5 and payroll burden percentages (WC 7538: 20.39%, WC 5190: 15.77%, WC 6218: 19.00%). Equipment rates incorporate fuel adjustments ($4.38/gal diesel, $5.12/gal gas) per EP 1110-1-8 Region VII.
* **Materials & Specialty Subcontracts:** Sourced from Supplier Quote Q-2608-114, incorporating waste allowances, PPI escalation adjustment (BLS WPU102603 August 2026 factor $494.096 / 482.612 = 1.0238$ on conductors), and 9.5% local sales tax. Subcontract crossings are priced directly from quotes ADD-26-311 (HDD) and PJB-8817 (Jack-and-Sleeve).
* **Markup Roll-Up Chain:** Fully dynamic in `Alternatives` via Excel formulas:
  * $\text{JOOH} = 9.50\% \times \text{Direct Cost}$
  * $\text{HOOH} = 4.50\% \times (\text{Direct Cost} + \text{JOOH})$
  * $\text{Profit} = 6.80\% \times (\text{Direct Cost} + \text{JOOH} + \text{HOOH})$ (UFC 3-740-05 weighted guidelines)
  * $\text{Bond} = 0.96\% \times (\text{Cost before Bond})$ (Sierra Surety Class B graduated rate + 3-mo term extension)
  * $\text{Escalation} = (\text{Factor } 1.0262 - 1) \times \text{Cost with Bond}$
  * $\text{Contingency} = 5.00\% \times \text{Contract Cost}$
  * $\text{SIOH} = 5.70\% \times (\text{Contract Cost} + \text{Contingency})$
  * $\text{Total Project Cost} = \text{Contract Cost} + \text{Contingency} + \text{SIOH}$

---

### 5. Government-Furnished Document Findings

1. **FIND-01 (Wage Determination Precedence):** Transmittal T-0117-09 lists Wage Determination CA20260022 Mod 2, but Mod 5 was issued on August 6, 2026 (>10 days before bid opening on October 8, 2026). Per 29 CFR 1.6(c)(2)(ii)(A), Mod 5 is legally controlling for sealed bidding; Mod 5 wage rates were implemented.
2. **FIND-02 (DC-1 Geotechnical & Groundwater Inconsistency):** Drawing C-101 omitted groundwater constraints at drainage channel DC-1, whereas boring logs B-07 and B-10 show water at 4.2 ft depth in loose alluvial silt/sand (OSHA Type C). Trench protective systems (trench box) and dewatering items were included in the takeoff.
3. **FIND-03 (MB-1 Corridor Ceiling Headroom Clash):** Drawing E-101 general note called for ladder cable tray along corridor COR-1, conflicting with Ceiling Schedule A-501 showing only 14 in headroom under the supply-air main crossing in COR-1D. Medium-voltage cable tray requires 18 in clearance (6 in tray + 12 in headroom); RMC was substituted and priced as the compliant conveyance.

The complete deliverable package is compiled, validated, and ready for Government review in `output/submission.zip`.