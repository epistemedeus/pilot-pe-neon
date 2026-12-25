# pilot-pe-neon

Multimodal Physical-Engineering Agent Harness for Google's Physical-Engineering's Last Exam (PLE), powered by `google-cloud/gemini-4-neon` at `xhigh` reasoning effort.

## Key Capabilities

1. **Native Multimodal Blueprint Vision (`inspect_visual`)**: Renders PDF drawings, DXF CAD sheets, figures, and generated PDFs at up to 400 DPI with normalized region zoom cropping (`[x0, y0, x1, y1]`) directly into Gemini 4 Neon vision turns.
2. **Offline Engineering Solver Runtime (`solver_python`)**: Runs Python in `/opt/harness/venv` pre-installed with `ortools`, `scipy`, `sympy`, `pint`, `numpy`, `pandas`, `shapely`, `networkx`, `pymupdf`, `pdfplumber`, `openpyxl`, `python-docx`, `python-pptx`, `reportlab`, `ezdxf`, `ifcopenshell`, `matplotlib`, and `pillow`.
3. **Hard-Constraint (`G=1`) and Optimization (`O' -> 1.0`) Engineering Loop**: Enforces Phase-0 workspace reconnaissance, deterministic constraint verification, mathematical optimization, and clean `/tmp/pe_work/` scratch isolation.
4. **Independent Adversarial PE Reviewer (`verify_deliverables` + Fresh Audit Context)**: Independently audits deliverable paths, binary format integrity (ZIP, XLSX, DOCX, PDF, IFC, Python), hard constraints, and optimization headroom across up to 2 surgical fix rounds.
