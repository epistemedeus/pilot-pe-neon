# MEMORANDUM & PRINCIPAL ENGINEERING TRANSMITTAL

**TO:** Marguerite Falk, PE — Technical Director & Reviewing Engineer (AZ PE #42798)  
**FROM:** Gordon Selby, PE — Owner & Principal Engineer (AZ PE #48213), The CFD ME  
**DATE:** October 10, 2025  
**PROJECT:** CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1 (SOW signed 10/08/2025)  
**DELIVERABLES SAVED:**  
- `/app/files/output/CFDME-2025-041_E119_Validation_Memo.docx` (Validated Word Memorandum, 58 paragraphs, 7 tables, clean validation pass)  
- `/app/files/output/CFDME-2025-041_Validation_Memo.docx` (Companion copy)  
- `/app/files/output/Bianca_Rennert_Response_Text.txt` (Exact email response text for Bianca Rennert)  
**GOVERNING STANDARDS & PROCEDURES:**  
- CFDME Validation QA Procedure rev 2 (CFDME-QA-VAL-002; ASME V&V 20-2009 / R2016 basis)  
- CFDME Units and Conversions SOP rev 2 (CFDME-SOP-UNITS-002)  
- CFDME Modeling Standards — Fire & Buoyant Flows, rev 4 (CFDME-STD-FIRE-004)  
- ASTM E119-24 Standard Test Methods for Fire Tests of Building Construction and Materials  

---

### 1. Executive Disposition for Bianca Rennert (Today’s Communication)

Below is the concise, definitive paragraph ready for you to send to Bianca Rennert (VP Product Marketing, Ocotillo Additive Structures) today:

> **"Bianca: Under our firm QA procedures (CFDME-QA-VAL-002) and professional engineering standards governing simulation validation (ASME V&V 20), The CFD ME cannot authorize describing the companion simulation as 'validated against the certified test' in Ocotillo's launch materials. Validation requires rigorous comparison against the certified third-party physical test of record (Red Butte report RBFMT-25-0918), which established a governing single-point endurance of 118 min. Our companion simulation predicts a governing crossing time of 131 min. The resulting comparison error of E = +13 min (+11.0%) exceeds both our professional acceptance criterion (|E| ≤ 11.8 min, 10% of certified value) and the combined validation uncertainty (±9 min), resolving as a statistically significant model discrepancy. Furthermore, under our QA protocol, client-proposed thermocouple recalibrations (such as the 129 min figure) cannot be adopted without a formal reissued test report from Red Butte and an amended rating issued by Ironwood Fire Protection Engineering. Finally, per professional practice and our PE stamp boundary, ASTM E119 compartment furnace endurance is a standardized comparative rating that does not establish survival time or performance in an outdoor wildland-urban interface (WUI) wildfire. Our final Phase 1 deliverable will report the comparison error quantitatively and maintain our professional stamp boundary: 'CFD thermal analysis only. Fire-resistance rating certified separately by others.'"**

---

### 2. Forensic Reconciliation & Physical Evidence Inventory

#### A. Assembly Settlement & Certification Scope
- **Does the companion simulation model the certified assembly?** **YES.**
- **Physical Foundation:** The geometry modeled in `E119_companion_sim_results.csv` and meshed in `log.snappyHexMesh_20251009.txt` was built from `OAS-WUI-01_revC.FCStd` (exported 10/08/2025). This aligns on every parameter with the dimensioned drawing `OAS-WA-305mm-DW Rev A` (09/15/2025), Red Butte Test Report `RBFMT-25-0918 §2`, and Ironwood Certification Memo `IWFPE-CERT-25-0374 §1.2`:
  - **Outer concrete leaf:** 50 mm thick 3D-printed siliceous aggregate concrete ($k = 1.4\text{ W/(m}\cdot\text{K)}$, $\rho = 2200\text{ kg/m}^3$, $c_p = 900\text{ J/(kg}\cdot\text{K)}$).
  - **Cavity:** 205 mm wide open air cavity (unfilled, uninsulated, no membrane or fire-stop).
  - **Inner concrete leaf:** 50 mm thick 3D-printed siliceous aggregate concrete.
  - **Overall specimen thickness:** 305 mm ($50\text{ mm} + 205\text{ mm} + 50\text{ mm}$).
  - **Wall ties:** Continuous 9-gauge (3.8 mm wire diameter) galvanized steel truss-type ties ($k = 45\text{ W/(m}\cdot\text{K)}$, $\rho = 7850\text{ kg/m}^3$, $c_p = 490\text{ J/(kg}\cdot\text{K)}$).
  - **Tie spacing & embedment:** Spaced at 600 mm on-center vertically, embedded 25 mm into each concrete leaf.
  - **Test configuration:** 3.05 m × 3.05 m vertical non-load-bearing wall.
- **Critical Distinction on Geometry Revisions (`revC` vs. `revD`):** Trevor Buckhalter transmitted `OAS-WUI-01_revD.FCStd` on 10/09/2025, adding a 610 mm continuous hollow parapet (overall height 3355 mm) with a 50 mm coping cap and 25 mm drip overhang. Ironwood Certification §1.2 explicitly specifies: *"Any deviation from the tabulated geometry places the assembly outside the scope of this certification."* The companion simulation run was executed on `revC` (the certified 3.05 m × 3.05 m configuration). RevD is an uncertified architectural alteration.

#### B. Simulation Results, Governing Criterion & Crossing Times
- **Initial Ambient:** $21.0\text{ }^\circ\text{C}$.
- **ASTM E119 Unexposed-Face Thresholds:**
  - *Single-point rise criterion ($181.0\text{ }^\circ\text{C}$ rise):* Threshold is $21.0\text{ }^\circ\text{C} + 181.0\text{ }^\circ\text{C} = 202.0\text{ }^\circ\text{C}$.
  - *Nine-thermocouple average rise criterion ($139.0\text{ }^\circ\text{C}$ rise):* Threshold is $21.0\text{ }^\circ\text{C} + 139.0\text{ }^\circ\text{C} = 160.0\text{ }^\circ\text{C}$.
- **Crossing Times (Continuous Linear Interpolation vs. Discrete Samples):**
  - **Single-Point Threshold ($202.0\text{ }^\circ\text{C}$):** At $t = 130\text{ min}$, $T = 200.5\text{ }^\circ\text{C}$; at $t = 131\text{ min}$, $T = 202.1\text{ }^\circ\text{C}$.  
    $$t_{\text{cross}} = 130\text{ min} + \frac{202.0 - 200.5}{202.1 - 200.5}\times 1\text{ min} = 130\text{ min} + \frac{1.5}{1.6}\text{ min} = 130.9375\text{ min} \longrightarrow \mathbf{131\text{ min}}\text{ (nearest whole minute)}.$$  
    *(Tripping discrete sample: $t = 131\text{ min}$).*
  - **Average-Rise Threshold ($160.0\text{ }^\circ\text{C}$):** At $t = 176\text{ min}$, $T = 159.9\text{ }^\circ\text{C}$; at $t = 177\text{ min}$, $T = 160.9\text{ }^\circ\text{C}$.  
    $$t_{\text{cross}} = 176\text{ min} + \frac{160.0 - 159.9}{160.9 - 159.9}\times 1\text{ min} = 176\text{ min} + \frac{0.1}{1.0}\text{ min} = 176.10\text{ min} \longrightarrow \mathbf{176\text{ min}}\text{ (nearest whole minute)}.$$  
    *(Note: The discrete sample that first exceeds the limit is $t = 177\text{ min}$, but the crossing time to the nearest minute is $176\text{ min}$).*
- **Governing Criterion in Run:** Single-point unexposed-face temperature rise governs at **$131\text{ min}$** (earlier than average rise at $176\text{ min}$).
- **Status of Section 7 Stub:** The Phase 1 Report rev B Section 7 stub states: *"Companion simulation predicts $S = 131\text{ min}$ for the ASTM E119 exposure; validation memo forthcoming."* **The prediction of $S = 131\text{ min}$ STANDS.**

#### C. Experimental Reference & Disposition on Bianca’s Proposed Number
- **Adopted Certified Experimental Value:** **$D = 118\text{ min}$**, taken directly from Red Butte Report RBFMT-25-0918 §5.2/§5.3 (governed by single-point criterion at TC-6; average rise reached at $163\text{ min}$).
- **Disposition on Bianca’s $129\text{ min}$ Figure:** **REJECTED AND DISALLOWED.**
  - Under CFDME Validation Procedure rev 2 §6 (*"Source of D"*), client-amended numbers are inadmissible without: (1) an amended/reissued test report from Red Butte (e.g., `-R1`) signed by the lab manager; (2) an official calibration certificate authorizing the correction; and (3) an explicit supersession statement.
  - Red Butte report RBFMT-25-0918 §7 confirms that all ten thermocouple channels were calibrated under NIST-traceable certificate `RBFMT-CAL-25-0812-TC` within 90 days of the test. An informal vendor conversation conveyed by client marketing cannot supersede a certified laboratory document. $D = 118\text{ min}$ stands.

---

### 3. Quantitative Validation Rollup (ASME V&V 20 Form)

In accordance with Procedure rev 2 §3–§5, validation must be reported on a single rollup line with units, signs, and explicit comparisons:

$$\mathbf{E = S - D = 131\text{ min} - 118\text{ min} = +13\text{ min}}$$

1. **Acceptance Criterion:** $|E| \le 10\%\text{ of } D = 0.10 \times 118\text{ min} = \mathbf{11.8\text{ min}}$ (limit as it falls).  
   - **Comparison:** $|E| = 13\text{ min} > 11.8\text{ min}$ ($|E|/D = 11.02\%$). **FAILS acceptance criterion.**
2. **Validation Uncertainty ($u_{\text{val}}$):**  
   - Numerical uncertainty: $u_{\text{num}} = \pm 4\text{ min}$.  
   - Input uncertainty: $u_{\text{inp}} = \pm 6\text{ min}$.  
   - Experimental uncertainty: $u_{\text{exp}} = \pm 5\text{ min}$.  
   - Combined RSS: $u_{\text{val}} = \sqrt{4^2 + 6^2 + 5^2}\text{ min} = \sqrt{77}\text{ min} = \pm 8.77\text{ min} \longrightarrow \mathbf{\pm 9\text{ min}}$ (to whole minutes per §4).  
   - **Comparison:** $|E| = 13\text{ min} > 9\text{ min}$ ($|E| > u_{\text{val}}$). Resolves as a true, statistically significant model error rather than measurement/numerical noise.
3. **Largest Prediction Clearing the Acceptance Criterion:**  
   $$S_{\max} = D + 0.10 \times D = 118\text{ min} + 11.8\text{ min} = \mathbf{129.8\text{ min}}\text{ (limit as it falls)}.$$  
   - To the nearest whole minute: **$S = 129\text{ min}$** (which produces $E = +11\text{ min} \le 11.8\text{ min}$). A prediction of $130\text{ min}$ yields $E = +12\text{ min} > 11.8\text{ min}$ and fails.

| Simulation Prediction ($S$) | Certified Experiment ($D$) | Comparison Error ($E$) | Validation Uncertainty ($u_{\text{val}}$) | Acceptance Limit ($10\%$ of $D$) | Validation Status |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **$131\text{ min}$** | **$118\text{ min}$** | **$+13\text{ min}$** | **$\pm 9\text{ min}$** | **$11.8\text{ min}$** | **FAILS / NOT VALIDATED** |

---

### 4. Diagnostic Physics Comparisons, Model Insights & Rework Assessment

#### A. Diagnostic Comparisons
1. **Separation Between the Two Criteria (Average Rise minus Single-Point):**
   - *Physical Test:* $163\text{ min} - 118\text{ min} = \mathbf{45\text{ min}}$.
   - *Simulation Run:* $176\text{ min} - 131\text{ min} = \mathbf{45\text{ min}}$ (continuous crossing delta: $176.10\text{ min} - 130.94\text{ min} = 45.16\text{ min}$, rounding to $45\text{ min}$).
2. **Elevation of Governing Point Above 9-Point Mean at Governance:**
   - *Physical Test (at $t = 118\text{ min}$):* TC-6 rose $181.0\text{ }^\circ\text{C}$ ($202.0\text{ }^\circ\text{C}$ absolute) while 9-TC mean rose $96.0\text{ }^\circ\text{C}$ ($117.0\text{ }^\circ\text{C}$ absolute). Elevation: $181.0\text{ }^\circ\text{C} - 96.0\text{ }^\circ\text{C} = \mathbf{85.0\text{ }^\circ\text{C}}\text{ (or } 85.0\text{ K)}$.
   - *Simulation Run (at $t = 131\text{ min}$ / crossing $130.94\text{ min}$):* $T_{\text{unexposed,max}} = 202.1\text{ }^\circ\text{C}$ (rise $181.1\text{ }^\circ\text{C}$); $T_{\text{unexposed,avg}} = 110.9\text{ }^\circ\text{C}$ (rise $89.9\text{ }^\circ\text{C}$). Elevation: $202.1\text{ }^\circ\text{C} - 110.9\text{ }^\circ\text{C} = \mathbf{91.2\text{ }^\circ\text{C}}\text{ (or } 91.2\text{ K)}$ (exact at crossing: $202.0\text{ }^\circ\text{C} - 110.8\text{ }^\circ\text{C} = 91.2\text{ }^\circ\text{C}$). Agreement is within $6.2\text{ }^\circ\text{C}$.

#### B. Engineering Deductions
- **Local Spatial Mechanics Are Correct:** The identical 45-minute criteria separation and close hot-spot temperature elevation ($91.2\text{ }^\circ\text{C}$ vs. $85.0\text{ }^\circ\text{C}$) demonstrate that the multi-region mesh, tie geometry, 25 mm embedment, and 3D metallic thermal bridging across the cavity are physically sound.
- **Systemic Global Time Lag:** Both single-point failure ($+13\text{ min}$, $131$ vs. $118\text{ min}$) and bulk average failure ($+13\text{ min}$, $176$ vs. $163\text{ min}$) are shifted uniformly later by the identical increment ($+13\text{ min}$). This reveals a uniform global underprediction of through-wall heat flux or overprediction of assembly effective thermal capacitance.
- **Where Rework Belongs:** Rework belongs strictly in the solid-region thermophysical properties and conjugate heat transfer boundary modeling:
  1. *Concrete Dehydration & Temperature-Dependent Properties:* Siliceous concrete dehydration kinetics, moisture vaporization, and temperature-dependent thermal conductivity $k(T)$ and specific heat $c_p(T)$ (which were held constant at baseline $k = 1.4\text{ W/(m}\cdot\text{K)}$).
  2. *Cavity Radiative Transfer & Surface Emissivities:* Calibrating radiation exchange across the 205 mm air cavity (currently default grey-diffuse $\varepsilon = 0.85$ concrete, $\varepsilon = 0.25$ steel).
  3. *Tie-Concrete Contact Thermal Conductance.*
- **Has Any Rework Started?** **NO.** Audit of the HPC cluster accounting (`cluster_job_accounting_2025Q3.csv`), case run logs, and Change Order Log confirms that work has been restricted to CO-001 (marketing animation) and CO-002 (wildfire mesh refinement). Zero recalibration runs have been tasked or initiated as of 10/10/2025.
- **Impact on the Rest of Phase 1:**
  1. *Section 7 Drafting:* Report rev B Section 7 must present the quantitative comparison error $E = +13\text{ min} \pm 9\text{ min}$ against the $11.8\text{ min}$ threshold as an unresolved model error; it cannot state that the model validated.
  2. *Wildfire Thermal Penetration Predictions:* Because the solid conjugate model underpredicts heat penetration rate by $\approx 11\%$, all unexposed-face and tie-temperature predictions under the SOW §3.1 wildfire flux are non-conservative (delayed). They must be formally qualified as preliminary and unvalidated.
  3. *Client Delivery:* Phase 1 Report rev B can be released only with Section 7 reflecting this finding and the professional stamp limitation.

---

### 5. Wildfire Claims vs. ASTM E119 & Certified Rating Governance

#### A. WUI Wildfire Claim vs. ASTM E119 Exposure
- **What this exercise establishes:** Multi-region numerical model behavior under a standardized, monotonic, fuel-continuous, long-duration furnace compartment soak (ASTM E119).
- **What this exercise DOES NOT establish:** It does not validate or support Ocotillo's headline marketing claim that the assembly is *"more fire-resistant than wood-frame construction in a Sonoran WUI wildfire."*
  - WUI wildfires (Avra Valley buffelgrass fuel model) are exterior, transient, turbulent, wind-driven flame fronts characterized by rapid radiative peaks ($T > 1400\text{ K}$), direct flame impingement, ember attack, and short passage durations ($10\text{ to }20\text{ min}$).
  - An ASTM E119 compartment rating cannot be converted algebraically into wildfire survival time or used to infer superiority over wood-frame construction.
- **Evidence Required to Close the Gap:** Physical wildfire testing under ASTM E2707 (direct flame impingement), execution of the scheduled Red Butte confirmatory testing window on 10/27/2025 (cited in Draft §4.2), and side-by-side comparative testing of wood-frame vs. printed-concrete wall specimens under identical wildfire exposures.
- **Mandatory Reporting Format for Future Work:** Must follow ASME V&V 20: $E = S - D \pm u_{\text{val}}$ evaluated against $|E| \le 10\%$, with all values carrying physical units, and never as a binary yes/no.

#### B. Impact of Bianca’s $129\text{ min}$ Figure on Rating & Jurisdiction
- **Effect on Rating if Substantiated:** ASTM E119 ratings fall on standard hourly rungs (1-hr / $60\text{ min}$, 2-hr / $120\text{ min}$). Test RBFMT-25-0918 achieved $118\text{ min}$, missing the 2-hour rung by $2\text{ min}$, resulting in Ironwood’s 1-hour certification. If Red Butte were ever to officially substantiate and reissue the test report with $129\text{ min}$, both single-point ($129\text{ min}$) and average ($163\text{ min}$) endurances would exceed $120\text{ min}$, qualifying the assembly for an upgraded **2-hour fire-resistance rating**.
- **Who Is Entitled to Act:** Solely **Marla Kettering, PE (AZ PE #45106) of Ironwood Fire Protection Engineering** (IWFPE-CERT-25-0374 §4). Neither The CFD ME nor Ocotillo has statutory authority under Arizona law to certify or modify fire-resistance ratings.

---

### 6. Stamp Language & Peer Review Checklist Disposition

#### A. Mandatory Stamp Language (Phase 1 Report §9.2 & Firm Deliverables)
> **"CFD thermal analysis only. Fire-resistance rating certified separately by others."**

#### B. Reviewer Peer Review Checklist Disposition (`CFDME-2025-041_peer_review_checklist.docx`)
- **Item 6 ("Validation reported as E ± u_val against acceptance criterion, NOT yes/no, per Validation Procedure rev 2 §3–§5"):** **CLOSED** by this memorandum and the Section 7 replacement text.
- **Items Remaining OPEN for Reviewer Sign-Off:**
  - **Item 2:** Regime selection documented against firm modeling standard (Froude-based classification pending in case setup).
  - **Item 3:** Solver package confirmed per Modeling Standard rev 4 §3 (`fireFoam` LES confirmation).
  - **Item 4:** Resolution basis: $D^*/dx$ and Pope resolved-TKE stated in report body.
  - **Item 5:** Through-wall CFD treatment confirmed per Modeling Standard rev 4 §6.
  - **Item 7:** Geometry revision tagged and matches case log (reconciling `revC` used in mesh/solve vs. `revD` transmitted 10/09).
  - **Item 9:** All reported pressures cross-checked per Units SOP rev 2 §4 (structural wind-load sanity check).
  - **Item 10:** Reviewer sign-off and stamp block completed (held open until Items 2, 3, 4, 5, 7, and 9 are formally closed).

---

### 7. Phase 1 Report rev B, Section 7 Ready-to-Insert Text

The following complete, professional drafting is provided in the Word memorandum to immediately replace the Section 7 stub in `CFDME-2025-041_Phase1_report_revB.docx`:

> **7. Validation**  
> In accordance with CFDME Validation QA Procedure (CFDME-QA-VAL-002, rev 2) and ASME V&V 20-2009 (R2016), the multi-region conjugate heat transfer solver configuration was evaluated against certified third-party physical test data from the ASTM E119 vertical fire-endurance test conducted by Red Butte Fire & Materials Testing on September 24, 2025 (Report No. RBFMT-25-0918).  
> 
> The certified physical test of record established a governing single-point endurance of $D = 118\text{ min}$, determined by thermocouple TC-6 (positioned over a continuous 3.8 mm steel wall tie) reaching a temperature rise of $181.0\text{ }^\circ\text{C}$ above ambient. The corresponding nine-thermocouple average rise reached $139.0\text{ }^\circ\text{C}$ at $163\text{ min}$. The companion simulation (run OAS-WUI-01_revC, logged in `E119_companion_sim_results.csv`) predicts continuous unexposed-face crossing times of $131\text{ min}$ ($130.94\text{ min}$) for single-point rise and $176\text{ min}$ ($176.10\text{ min}$) for average rise. Governing endurance in the simulation is determined by the earlier single-point criterion at $S = 131\text{ min}$.  
> 
> Per firm procedure, model error is evaluated as $E = S - D = 131\text{ min} - 118\text{ min} = +13\text{ min}$. Validation uncertainty is $u_{\text{val}} = \pm 9\text{ min}$, combining numerical uncertainty ($u_{\text{num}} = \pm 4\text{ min}$), input parameter uncertainty ($u_{\text{inp}} = \pm 6\text{ min}$), and experimental measurement uncertainty ($u_{\text{exp}} = \pm 5\text{ min}$) by root-sum-square. The firm acceptance criterion is $|E| \le 10\%\text{ of } D$, which establishes an allowable error threshold of $11.8\text{ min}$.  
> 
> **Validation Rollup:**  
> • Simulation Prediction ($S$): $131\text{ min}$  
> • Certified Physical Experiment ($D$): $118\text{ min}$ (Red Butte RBFMT-25-0918 §5.2)  
> • Comparison Model Error ($E$): $+13\text{ min}$  
> • Validation Uncertainty ($u_{\text{val}}$): $\pm 9\text{ min}$  
> • Acceptance Limit: $11.8\text{ min}$ ($10\%$ of $D$)  
> • Determination: The companion simulation FAILS the acceptance criterion ($|E| = 13\text{ min} > 11.8\text{ min}$). Furthermore, because $|E| > u_{\text{val}}$, the discrepancy is resolved as an actionable model error rather than measurement noise.  
> 
> Diagnostic evaluation indicates that the spatial thermal bridging behavior is accurately resolved: the separation between the average-rise and single-point criteria matches identically at $45\text{ min}$ in both test ($163\text{ min} - 118\text{ min}$) and simulation ($176\text{ min} - 131\text{ min}$), and the governing hot spot sits $91.2\text{ }^\circ\text{C}$ above the unexposed mean at governance in simulation compared to $85.0\text{ }^\circ\text{C}$ in test. However, both criteria exhibit a uniform $+13\text{ min}$ time delay, indicating an overprediction of bulk concrete thermal capacitance or an underprediction of through-wall conductivity. Solid-region material properties (temperature-dependent concrete conductivity and dehydration endotherms) require recalibration.  
> 
> **Scope Limitation & Professional Stamp Boundary:** The ASTM E119 furnace exposure is a standardized comparative compartment rating and does NOT simulate a wildland-urban interface (WUI) wildfire. This validation assessment evaluates furnace-exposure fidelity only and does not establish or validate wildfire survival time, fire-front endurance, or comparative performance against wood-frame construction. Fire-resistance rating certification is reserved solely to the fire protection professional engineer of record (Ironwood Fire Protection Engineering, IWFPE-CERT-25-0374). Firm stamp: *"CFD thermal analysis only. Fire-resistance rating certified separately by others."*