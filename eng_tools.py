"""Domain-specific physical-engineering tools for the pilot-pe-neon harness.

Provides four high-leverage capabilities unavailable in generic coding agents:
1. inspect_visual: pulls PDFs, CAD DXFs, and raster images from the task
   container and renders crisp high-DPI PNGs (with optional normalized region
   zoom cropping) for native multimodal vision inspection.
2. solver_python: executes Python inside /opt/harness/venv (bundled offline
   with scipy, sympy, pint, ortools, shapely, networkx, pymupdf, openpyxl,
   python-docx, ezdxf, ifcopenshell, matplotlib, reportlab) on synced task
   files without polluting the task container's deliverable directories.
3. verify_deliverables: deterministically parses deliverable files (.zip,
   .xlsx, .docx, .pptx, .pdf, .ifc, .py, .json, .csv, .md) to verify
   readability, structure, and absence of NaN/TODO/placeholder defects.
4. auto_recon: read-only Phase-0 workspace inventory so the agent starts
   Turn 1 with complete situational awareness.
"""

from __future__ import annotations

import ast
import asyncio
import base64
import io
import json
import os
import pathlib
import posixpath
import re
import sys
import tempfile
import zipfile
from typing import Any

import taskbridge

MAX_IMAGE_EDGE = 2048
MAX_IMAGE_BYTES = 2_400_000
MAX_SYNC_FILES = 24
PLACEHOLDER_RE = re.compile(
    r"\b(?:TODO|TBD|FIXME|XXX|PLACEHOLDER|INSERT HERE|LOREM IPSUM)\b",
    re.IGNORECASE,
)


def _resolve(workdir: str, path: str) -> str:
  return path if path.startswith("/") else posixpath.join(workdir, path)


def _clamp_png_bytes(img: Any) -> tuple[bytes, str, tuple[int, int]]:
  """Resizes a PIL Image if needed and encodes as PNG (or JPEG if huge)."""
  from PIL import Image  # pylint: disable=g-import-not-at-top

  if img.mode not in ("RGB", "RGBA"):
    img = img.convert("RGB")
  w, h = img.size
  if max(w, h) > MAX_IMAGE_EDGE:
    scale = MAX_IMAGE_EDGE / float(max(w, h))
    img = img.resize(
        (max(1, int(w * scale)), max(1, int(h * scale))),
        Image.Resampling.LANCZOS,
    )
  buf = io.BytesIO()
  img.save(buf, format="PNG", optimize=True)
  raw = buf.getvalue()
  if len(raw) <= MAX_IMAGE_BYTES:
    return raw, "image/png", img.size
  rgb = img.convert("RGB")
  buf = io.BytesIO()
  rgb.save(buf, format="JPEG", quality=88, optimize=True)
  return buf.getvalue(), "image/jpeg", rgb.size


def _apply_crop(img: Any, crop: list[float] | None) -> Any:
  if not crop or len(crop) != 4:
    return img
  x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
  if x1 <= x0 or y1 <= y0:
    return img
  w, h = img.size
  box = (int(x0 * w), int(y0 * h), max(int(x0 * w) + 1, int(x1 * w)), max(int(y0 * h) + 1, int(y1 * h)))
  return img.crop(box)


def _render_bytes(
    data: bytes,
    ext: str,
    page: int = 1,
    dpi: int = 180,
    crop: list[float] | None = None,
) -> tuple[bytes, str, str]:
  """Renders PDF, DXF, or raster image bytes into an inspectable image."""
  from PIL import Image  # pylint: disable=g-import-not-at-top

  dpi = max(72, min(400, int(dpi or 180)))
  ext = ext.lower()
  meta_lines: list[str] = []

  if ext == ".pdf":
    import pymupdf as fitz  # pylint: disable=g-import-not-at-top

    doc = fitz.open(stream=data, filetype="pdf")
    total = len(doc)
    if total == 0:
      raise ValueError("PDF has 0 pages")
    idx = max(0, min(total - 1, int(page or 1) - 1))
    pg = doc[idx]
    rect = pg.rect
    meta_lines.append(
        f"PDF page {idx + 1}/{total} ({rect.width:.1f}x{rect.height:.1f} pt,"
        f" rendered at {dpi} DPI)"
    )
    clip_rect = None
    if crop and len(crop) == 4:
      x0, y0, x1, y1 = [max(0.0, min(1.0, float(v))) for v in crop]
      if x1 > x0 and y1 > y0:
        clip_rect = fitz.Rect(
            rect.x0 + x0 * rect.width,
            rect.y0 + y0 * rect.height,
            rect.x0 + x1 * rect.width,
            rect.y0 + y1 * rect.height,
        )
        meta_lines.append(f"Crop region normalized=[{x0:.3f}, {y0:.3f}, {x1:.3f}, {y1:.3f}]")
    mat = fitz.Matrix(dpi / 72.0, dpi / 72.0)
    pix = pg.get_pixmap(matrix=mat, clip=clip_rect, alpha=False)
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    snippet = (pg.get_text("text", clip=clip_rect) or "").strip()
    if snippet:
      meta_lines.append(
          "Extracted text preview:\n" + snippet[:1600]
      )
    doc.close()
    raw, mime, final_sz = _clamp_png_bytes(img)
    meta_lines.append(f"Image size: {final_sz[0]}x{final_sz[1]} px ({len(raw)} bytes, {mime})")
    return raw, mime, "\n".join(meta_lines)

  if ext == ".dxf":
    import ezdxf  # pylint: disable=g-import-not-at-top
    from ezdxf.addons.drawing import Frontend, RenderContext  # pylint: disable=g-import-not-at-top
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend  # pylint: disable=g-import-not-at-top
    import matplotlib  # pylint: disable=g-import-not-at-top

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt  # pylint: disable=g-import-not-at-top

    with tempfile.NamedTemporaryFile(suffix=".dxf", delete=False) as tf:
      tf.write(data)
      dxf_path = tf.name
    try:
      doc = ezdxf.readfile(dxf_path)
      msp = doc.modelspace()
      fig = plt.figure(figsize=(12, 9), dpi=max(100, min(250, dpi)))
      ax = fig.add_axes([0, 0, 1, 1])
      ctx = RenderContext(doc)
      out = MatplotlibBackend(ax)
      Frontend(ctx, out).draw_layout(msp, finalize=True)
      buf = io.BytesIO()
      fig.savefig(buf, format="png", facecolor="white")
      plt.close(fig)
      buf.seek(0)
      img = _apply_crop(Image.open(buf), crop)
      raw, mime, final_sz = _clamp_png_bytes(img)
      layers = [l.dxf.name for l in doc.layers][:30]
      meta = (
          f"DXF modelspace rendered ({len(list(msp))} entities, layers:"
          f" {', '.join(layers)})\nImage size: {final_sz[0]}x{final_sz[1]} px"
      )
      return raw, mime, meta
    finally:
      with contextlib.suppress(OSError):
        os.unlink(dxf_path)

  img = Image.open(io.BytesIO(data))
  orig_sz = img.size
  img = _apply_crop(img, crop)
  raw, mime, final_sz = _clamp_png_bytes(img)
  meta = (
      f"Raster image ({ext or 'image'}), original {orig_sz[0]}x{orig_sz[1]} px,"
      f" returned {final_sz[0]}x{final_sz[1]} px ({len(raw)} bytes, {mime})"
  )
  return raw, mime, meta


import contextlib  # noqa: E402


async def inspect_visual(
    session: taskbridge.Session,
    path: str,
    page: int = 1,
    dpi: int = 180,
    crop: list[float] | None = None,
) -> tuple[str, dict[str, Any] | None]:
  """Reads a visual/engineering file from the task container and renders it."""
  full = _resolve(session.workdir, path)
  data = await session.read_file(full)
  ext = posixpath.splitext(full)[1].lower()
  try:
    raw, mime, meta = await asyncio.to_thread(
        _render_bytes, data, ext, page, dpi, crop
    )
  except Exception as exc:  # pylint: disable=broad-except
    return f"error rendering {full}: {type(exc).__name__}: {exc}", None
  b64 = base64.b64encode(raw).decode("ascii")
  attachment = {
      "label": f"{full} (page={page}, dpi={dpi}, crop={crop})",
      "data_url": f"data:{mime};base64,{b64}",
  }
  return (
      f"Visual rendered for {full}:\n{meta}\nThe rendered image is attached in"
      " the immediately following user message for direct visual inspection.",
      attachment,
  )


async def solver_python(
    session: taskbridge.Session,
    code: str,
    sync_from: list[str] | None = None,
    sync_to: list[str] | None = None,
    timeout_sec: int = 180,
) -> str:
  """Runs Python in /opt/harness/venv with full offline engineering libraries.

  Synced input files are placed under `TASK_ROOT` (preserving container paths
  relative to `/`, plus convenience copies by basename in CWD). Any files listed
  in `sync_to` (either container paths like `/app/out.xlsx` or relative paths
  resolved against `session.workdir`) written inside the temp workspace under
  the matching relative path or basename are uploaded back to the task
  container.
  """
  sync_from = list(sync_from or [])[:MAX_SYNC_FILES]
  sync_to = list(sync_to or [])[:MAX_SYNC_FILES]
  cap = max(5, min(600, int(timeout_sec or 180)))
  left = session.time_left()
  if left is not None:
    cap = min(cap, max(5, int(left - 60)))

  with tempfile.TemporaryDirectory(prefix="pe_solver_") as tmp:
    root = pathlib.Path(tmp)
    mirror = root / "task_fs"
    mirror.mkdir(parents=True, exist_ok=True)
    pulled: list[str] = []
    for rel in sync_from:
      cpath = _resolve(session.workdir, rel)
      try:
        blob = await session.read_file(cpath)
      except taskbridge.TaskError as exc:
        pulled.append(f"WARN could not pull {cpath}: {exc}")
        continue
      dest = mirror / cpath.lstrip("/")
      dest.parent.mkdir(parents=True, exist_ok=True)
      dest.write_bytes(blob)
      flat = root / posixpath.basename(cpath)
      if not flat.exists():
        flat.write_bytes(blob)
      pulled.append(f"pulled {cpath} ({len(blob)} bytes) -> {dest}")

    script = root / "_run_solver.py"
    script.write_text(code, encoding="utf-8")
    env = {
        **os.environ,
        "TASK_FS": str(mirror),
        "TASK_WORKDIR": str(mirror / session.workdir.lstrip("/")),
        "SOLVER_WORKDIR": str(root),
        "MPLBACKEND": "Agg",
    }
    proc = await asyncio.create_subprocess_exec(
        sys.executable,
        str(script),
        cwd=str(root),
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    timed_out = False
    try:
      out_bytes, _ = await asyncio.wait_for(proc.communicate(), timeout=cap)
    except asyncio.TimeoutError:
      timed_out = True
      proc.kill()
      out_bytes, _ = await proc.communicate()

    pushed: list[str] = []
    if not timed_out:
      for target in sync_to:
        cpath = _resolve(session.workdir, target)
        cand1 = mirror / cpath.lstrip("/")
        cand2 = root / target.lstrip("/")
        cand3 = root / posixpath.basename(cpath)
        src_file = next((p for p in (cand1, cand2, cand3) if p.is_file()), None)
        if src_file is None:
          pushed.append(f"WARN sync_to missing locally: {target}")
          continue
        blob = src_file.read_bytes()
        size = await session.write_file(cpath, blob)
        pushed.append(f"pushed {cpath} ({size} bytes)")

    output = out_bytes.decode("utf-8", "replace")
    header = []
    if pulled:
      header.append("Sync in:\n" + "\n".join(pulled))
    if pushed:
      header.append("Sync out:\n" + "\n".join(pushed))
    status = f"exit code {proc.returncode}" + (" (timed out)" if timed_out else "")
    prefix = ("\n".join(header) + "\n") if header else ""
    return f"{prefix}{status}\n{output or '(no output)'}"


def _audit_bytes(cpath: str, data: bytes) -> list[str]:
  """Deterministically inspects one deliverable file's bytes."""
  ext = posixpath.splitext(cpath)[1].lower()
  notes = [f"{cpath}: {len(data)} bytes"]
  if not data:
    notes.append("  ERROR: file is 0 bytes (empty)")
    return notes

  if ext == ".zip":
    try:
      with zipfile.ZipFile(io.BytesIO(data)) as zf:
        bad = zf.testzip()
        names = zf.namelist()
        notes.append(f"  ZIP valid: {len(names)} entries, testzip={bad}")
        for info in zf.infolist()[:40]:
          notes.append(f"    - {info.filename} ({info.file_size} B)")
        if len(names) > 40:
          notes.append(f"    ... +{len(names) - 40} more entries")
        # Recursively check text/xlsx/pdf/py entries inside zip for placeholders
        for info in zf.infolist():
          if info.is_dir() or info.file_size == 0:
            if not info.is_dir():
              notes.append(f"  WARN empty zip member: {info.filename}")
            continue
          sub_ext = posixpath.splitext(info.filename)[1].lower()
          if sub_ext in (".md", ".txt", ".csv", ".json", ".py", ".yaml", ".yml"):
            txt = zf.read(info.filename).decode("utf-8", "replace")
            if PLACEHOLDER_RE.search(txt):
              notes.append(f"  WARN placeholder token in {info.filename}")
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid ZIP: {exc}")
    return notes

  if ext == ".xlsx":
    try:
      import openpyxl  # pylint: disable=g-import-not-at-top

      wb = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
      notes.append(f"  XLSX valid: sheets={wb.sheetnames}")
      err_cells = []
      for sname in wb.sheetnames:
        ws = wb[sname]
        notes.append(f"    - sheet {sname!r}: {ws.max_row}x{ws.max_column}")
        for row in ws.iter_rows(values_only=True):
          for v in row:
            if isinstance(v, str) and (
                v.startswith(("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!"))
                or PLACEHOLDER_RE.search(v)
            ):
              err_cells.append(f"{sname}:{v[:40]}")
      if err_cells:
        notes.append(f"  WARN suspicious/error cells: {err_cells[:10]}")
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid XLSX: {exc}")
    return notes

  if ext == ".docx":
    try:
      import docx  # pylint: disable=g-import-not-at-top

      d = docx.Document(io.BytesIO(data))
      txt = "\n".join(p.text for p in d.paragraphs)
      notes.append(
          f"  DOCX valid: {len(d.paragraphs)} paragraphs, {len(d.tables)} tables,"
          f" {len(txt)} chars"
      )
      if PLACEHOLDER_RE.search(txt):
        notes.append("  WARN placeholder token found in DOCX text")
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid DOCX: {exc}")
    return notes

  if ext == ".pdf":
    try:
      import pymupdf as fitz  # pylint: disable=g-import-not-at-top

      doc = fitz.open(stream=data, filetype="pdf")
      txt = "\n".join(p.get_text("text") for p in doc)
      notes.append(f"  PDF valid: {len(doc)} pages, {len(txt)} extracted chars")
      if PLACEHOLDER_RE.search(txt):
        notes.append("  WARN placeholder token found in PDF text")
      doc.close()
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid PDF: {exc}")
    return notes

  if ext == ".ifc":
    try:
      import ifcopenshell  # pylint: disable=g-import-not-at-top

      with tempfile.NamedTemporaryFile(suffix=".ifc", delete=False) as tf:
        tf.write(data)
        ifc_path = tf.name
      try:
        model = ifcopenshell.open(ifc_path)
        notes.append(
            f"  IFC valid: schema={model.schema},"
            f" entities={len(list(model))},"
            f" buildings={len(model.by_type('IfcBuilding'))},"
            f" sites={len(model.by_type('IfcSite'))}"
        )
      finally:
        with contextlib.suppress(OSError):
          os.unlink(ifc_path)
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid IFC: {exc}")
    return notes

  if ext == ".py":
    txt = data.decode("utf-8", "replace")
    try:
      ast.parse(txt)
      notes.append(f"  Python syntax valid ({len(txt.splitlines())} lines)")
    except SyntaxError as exc:
      notes.append(f"  ERROR Python syntax error: {exc}")
    if PLACEHOLDER_RE.search(txt):
      notes.append("  WARN placeholder token found in Python file")
    return notes

  if ext == ".json":
    try:
      obj = json.loads(data.decode("utf-8"))
      kind = type(obj).__name__
      size_info = len(obj) if isinstance(obj, (dict, list)) else ""
      notes.append(f"  JSON valid ({kind} {size_info})")
    except Exception as exc:  # pylint: disable=broad-except
      notes.append(f"  ERROR invalid JSON: {exc}")
    return notes

  if b"\0" not in data[:4096]:
    txt = data.decode("utf-8", "replace")
    notes.append(f"  Text file ({len(txt.splitlines())} lines)")
    if PLACEHOLDER_RE.search(txt):
      notes.append("  WARN placeholder token found")
    if re.search(r"\b(?:NaN|inf|-inf)\b", txt):
      notes.append("  WARN NaN/inf token found")
  return notes


async def verify_deliverables(
    session: taskbridge.Session, paths: list[str]
) -> str:
  """Runs deterministic format/integrity checks across deliverable paths."""
  if not paths:
    return "error: pass one or more deliverable paths to verify"
  report: list[str] = []
  for raw_path in paths[:30]:
    cpath = _resolve(session.workdir, raw_path)
    try:
      data = await session.read_file(cpath)
    except taskbridge.TaskError as exc:
      report.append(f"{cpath}: ERROR unreadable ({exc})")
      continue
    lines = await asyncio.to_thread(_audit_bytes, cpath, data)
    report.extend(lines)
  return "\n".join(report)


async def auto_recon(session: taskbridge.Session) -> str:
  """Lightweight read-only Phase-0 inventory of workspace files."""
  cmd = (
      "python3 - <<'PY'\n"
      "import os\n"
      "roots = [r for r in [os.getcwd(), '/app/files', '/filesystem', '/app/output'] if os.path.isdir(r)]\n"
      "seen = set()\n"
      "out = []\n"
      "for root in roots:\n"
      "    rp = os.path.realpath(root)\n"
      "    if rp in seen: continue\n"
      "    seen.add(rp)\n"
      "    files = []\n"
      "    for dp, dns, fns in os.walk(root):\n"
      "        dns[:] = [d for d in sorted(dns) if d not in ('.git', '__pycache__', 'node_modules', '.venv', 'venv')]\n"
      "        for f in sorted(fns):\n"
      "            p = os.path.join(dp, f)\n"
      "            try: sz = os.path.getsize(p)\n"
      "            except OSError: sz = -1\n"
      "            files.append((p, sz))\n"
      "            if len(files) >= 160: break\n"
      "        if len(files) >= 160: break\n"
      "    out.append(f'ROOT {root} ({len(files)} shown):')\n"
      "    for p, sz in files:\n"
      "        out.append(f'  {p} ({sz} B)')\n"
      "print('\\n'.join(out))\n"
      "PY"
  )
  try:
    res = await session.exec(cmd, timeout_sec=30)
    if res.get("exit_code") == 0 and res.get("output"):
      return res["output"][:12000]
  except taskbridge.TaskError:
    pass
  return ""
