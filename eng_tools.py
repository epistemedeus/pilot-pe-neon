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
   An optional bounded projection can read selected named-sheet cells from
   one saved workbook, including an exact ZIP member, without extraction
   or formula evaluation.
4. auto_recon: read-only Phase-0 workspace inventory so the agent starts
   Turn 1 with complete situational awareness.
"""

from __future__ import annotations

import ast
import asyncio
import base64
import hashlib
import io
import json
import os
import pathlib
import posixpath
import re
import shlex
import stat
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


_EZDXF_MPL_FONTS_READY = False


def _ensure_ezdxf_matplotlib_fonts() -> None:
  """Expose Matplotlib's bundled fonts to ezdxf when the OS has none.

  The slim evaluator image is not guaranteed to ship system fonts. ezdxf
  searches only OS font directories, so DXF labels and dimension values
  otherwise collapse to empty fallback boxes. Matplotlib already vendors
  DejaVu faces under /opt/harness, which remain available offline.
  """
  global _EZDXF_MPL_FONTS_READY
  if _EZDXF_MPL_FONTS_READY:
    return
  import matplotlib  # pylint: disable=g-import-not-at-top
  from ezdxf.fonts import fonts  # pylint: disable=g-import-not-at-top

  ttf_dir = pathlib.Path(matplotlib.get_data_path()) / "fonts" / "ttf"
  font_manager = fonts.font_manager
  # Rebuild so a stale empty cache or a prior failed fallback lookup cannot
  # hide newly registered faces. System fonts, when present, are scanned too.
  font_manager.clear()
  font_manager.build()
  if ttf_dir.is_dir():
    font_manager.scan_folder(ttf_dir)
  _EZDXF_MPL_FONTS_READY = True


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

    _ensure_ezdxf_matplotlib_fonts()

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


_Digest = tuple[int, bytes]
_HASH_CHUNK = 1 << 20


def _blob_digest(blob: bytes) -> _Digest:
  return (len(blob), hashlib.sha256(blob).digest())


def _regular_file_digest(path: pathlib.Path) -> _Digest | None:
  """Streams a SHA-256 digest for a regular file without retaining its bytes."""
  try:
    mode = path.lstat().st_mode
  except OSError:
    return None
  if not stat.S_ISREG(mode):
    return None
  hasher = hashlib.sha256()
  size = 0
  try:
    with path.open("rb") as handle:
      while True:
        chunk = handle.read(_HASH_CHUNK)
        if not chunk:
          break
        size += len(chunk)
        hasher.update(chunk)
  except OSError:
    return None
  return (size, hasher.digest())


def _read_regular_file(path: pathlib.Path) -> bytes | None:
  try:
    mode = path.lstat().st_mode
  except OSError:
    return None
  if not stat.S_ISREG(mode):
    return None
  try:
    return path.read_bytes()
  except OSError:
    return None


def _sync_candidate_paths(
    root: pathlib.Path,
    mirror: pathlib.Path,
    session: taskbridge.Session,
    target: str,
) -> tuple[str, list[pathlib.Path], pathlib.Path]:
  """Local producer paths that may hold one sync_to destination."""
  cpath = _resolve(session.workdir, target)
  basename_path = root / posixpath.basename(cpath)
  ordered: list[pathlib.Path] = []
  for path in (
      mirror / cpath.lstrip("/"),
      root / str(target).lstrip("/"),
      root / cpath.lstrip("/"),
      basename_path,
  ):
    if path not in ordered:
      ordered.append(path)
  return cpath, ordered, basename_path


def _resolved_basename_counts(
    session: taskbridge.Session, paths: list[str]
) -> dict[str, int]:
  counts: dict[str, int] = {}
  seen: set[str] = set()
  for raw in paths:
    cpath = _resolve(session.workdir, raw)
    if cpath in seen:
      continue
    seen.add(cpath)
    base = posixpath.basename(cpath)
    counts[base] = counts.get(base, 0) + 1
  return counts


def _basename_changed(
    basename_path: pathlib.Path,
    snapshot: dict[pathlib.Path, _Digest | None],
) -> bool:
  before = snapshot.get(basename_path)
  now = _regular_file_digest(basename_path)
  return now != before


def _basename_eligible(
    basename_path: pathlib.Path,
    dest_initial: _Digest | None,
    snapshot: dict[pathlib.Path, _Digest | None],
    sync_to_basename_count: int,
    sync_from_basename_count: int,
) -> bool:
  """CWD basename copies are usable only when they uniquely belong here."""
  if sync_to_basename_count > 1 or sync_from_basename_count > 1:
    return False
  before = snapshot.get(basename_path)
  if before is None:
    return True
  return dest_initial is not None and before == dest_initial


def _resolve_sync_target(
    *,
    target: str,
    cpath: str,
    candidates: list[pathlib.Path],
    basename_path: pathlib.Path,
    dest_initial: _Digest | None,
    snapshot: dict[pathlib.Path, _Digest | None],
    basename_ok: bool,
) -> tuple[str, pathlib.Path | None, str]:
  """Chooses a producer path from snapshotted digests, never mtime or name length.

  Returns (status, path, message) where status is ready, missing, conflict,
  or ambiguous.
  """
  produced: list[tuple[pathlib.Path, _Digest]] = []
  unchanged: list[tuple[pathlib.Path, _Digest]] = []
  disappeared = False
  for path in candidates:
    if path == basename_path and not basename_ok:
      continue
    now = _regular_file_digest(path)
    before = snapshot.get(path)
    if before is not None and now is None:
      disappeared = True
      continue
    if now is None:
      continue
    if before is None or now != before:
      produced.append((path, now))
    else:
      unchanged.append((path, now))

  produced_unique: list[_Digest] = []
  produced_path: pathlib.Path | None = None
  for path, digest in produced:
    if digest not in produced_unique:
      produced_unique.append(digest)
      if produced_path is None:
        produced_path = path
  if len(produced_unique) > 1:
    return (
        "conflict",
        None,
        f"WARN sync_to conflict for {cpath}: differing candidate updates;"
        " previous results preserved",
    )
  if len(produced_unique) == 1:
    return ("ready", produced_path, "")

  if disappeared:
    return (
        "ambiguous",
        None,
        f"WARN sync_to incomplete for {cpath}: a snapshotted producer file"
        " is no longer a regular file; previous results preserved",
    )

  if (not basename_ok) and _basename_changed(basename_path, snapshot):
    return (
        "ambiguous",
        None,
        f"WARN sync_to ambiguous for {cpath}: edited basename"
        f" {posixpath.basename(cpath)} is not unique; previous results"
        " preserved",
    )

  unchanged_unique: list[_Digest] = []
  unchanged_path: pathlib.Path | None = None
  for path, digest in unchanged:
    if digest not in unchanged_unique:
      unchanged_unique.append(digest)
      if unchanged_path is None:
        unchanged_path = path
  if not unchanged_unique:
    return (
        "missing",
        None,
        f"WARN sync_to missing locally: {target}",
    )
  if len(unchanged_unique) > 1:
    return (
        "ambiguous",
        None,
        f"WARN sync_to ambiguous for {cpath}: unchanged copies disagree;"
        " previous results preserved",
    )
  digest = unchanged_unique[0]
  if dest_initial is not None and digest == dest_initial:
    return ("ready", unchanged_path, "")
  return (
      "ambiguous",
      None,
      f"WARN sync_to ambiguous for {cpath}: leftover bytes are not the"
      " initial content of this destination; previous results preserved",
  )


async def solver_python(
    session: taskbridge.Session,
    code: str,
    sync_from: list[str] | None = None,
    sync_to: list[str] | None = None,
    timeout_sec: int = 180,
) -> str:
  """Runs Python in /opt/harness/venv with full offline engineering libraries.

  Synced input files are placed under `TASK_FS` (preserving container paths
  relative to `/`, plus convenience copies by basename in CWD). Any files listed
  in `sync_to` (either container paths like `/app/out.xlsx` or relative paths
  resolved against `session.workdir`) written inside the temp workspace under
  the matching relative path or basename are uploaded back to the task
  container.

  Delivery is resolved from digests snapshotted at the producer before the
  solver runs. An untouched seed copy does not outrank a revised candidate.
  Differing candidate updates, a shared or ambiguous basename, a missing member
  of a multi-file set, a nonzero exit, or a timeout do not overwrite previous
  container files. A zero-length file is transported as written.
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
    initial_digest: dict[str, _Digest] = {}
    unavailable_sources: set[str] = set()
    claimed_basename: dict[str, str] = {}
    for rel in sync_from:
      cpath = _resolve(session.workdir, rel)
      try:
        blob = await session.read_file(cpath)
      except taskbridge.TaskError as exc:
        unavailable_sources.add(cpath)
        pulled.append(f"unavailable source {cpath}: {exc}")
        continue
      digest = _blob_digest(blob)
      dest = mirror / cpath.lstrip("/")
      dest.parent.mkdir(parents=True, exist_ok=True)
      dest.write_bytes(blob)
      initial_digest[cpath] = digest
      base = posixpath.basename(cpath)
      flat = root / base
      owner = claimed_basename.get(base)
      if owner is None:
        flat.write_bytes(blob)
        claimed_basename[base] = cpath
      elif owner != cpath:
        pulled.append(f"WARN input basename ambiguous: {base}")
      pulled.append(f"pulled {cpath} ({digest[0]} bytes) -> {dest}")
      del blob

    snapshot: dict[pathlib.Path, _Digest | None] = {}
    for target in sync_to:
      _, candidates, basename_path = _sync_candidate_paths(
          root, mirror, session, target
      )
      for path in candidates:
        if path not in snapshot:
          snapshot[path] = _regular_file_digest(path)
      if basename_path not in snapshot:
        snapshot[basename_path] = _regular_file_digest(basename_path)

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
    if timed_out:
      if sync_to:
        pushed.append(
            "WARN sync_to withheld: solver timed out; previous results preserved"
        )
    elif proc.returncode != 0:
      if sync_to:
        pushed.append(
            "WARN sync_to withheld: solver exit code"
            f" {proc.returncode}; previous results preserved"
        )
    elif sync_to:
      output_basename_counts = _resolved_basename_counts(session, sync_to)
      input_basename_counts = _resolved_basename_counts(session, sync_from)
      shared_changed = []
      for base, count in output_basename_counts.items():
        if count <= 1:
          continue
        path = root / base
        if _basename_changed(path, snapshot):
          shared_changed.append(base)
      if shared_changed:
        pushed.append(
            "WARN sync_to ambiguous: shared basename"
            f" {', '.join(shared_changed)} changed; previous results preserved"
        )
      resolved_order: list[str] = []
      resolved_targets: dict[str, list[str]] = {}
      for target in ([] if shared_changed else sync_to):
        cpath = _resolve(session.workdir, target)
        if cpath not in resolved_targets:
          resolved_order.append(cpath)
          resolved_targets[cpath] = [target]
        elif target not in resolved_targets[cpath]:
          resolved_targets[cpath].append(target)
          pushed.append(f"NOTE coalesced alias {target} -> {cpath}")

      planned: list[tuple[str, pathlib.Path]] = []
      blocked = False
      for cpath in resolved_order:
        aliases = resolved_targets[cpath]
        target = aliases[0]
        candidates: list[pathlib.Path] = []
        basename_path = root / posixpath.basename(cpath)
        for alias in aliases:
          _, alias_candidates, basename_path = _sync_candidate_paths(
              root, mirror, session, alias
          )
          for path in alias_candidates:
            if path not in candidates:
              candidates.append(path)
        dest_initial = initial_digest.get(cpath)
        base = posixpath.basename(cpath)
        basename_ok = _basename_eligible(
            basename_path,
            dest_initial,
            snapshot,
            output_basename_counts.get(base, 0),
            input_basename_counts.get(base, 0),
        )
        status, src_path, message = _resolve_sync_target(
            target=target,
            cpath=cpath,
            candidates=candidates,
            basename_path=basename_path,
            dest_initial=dest_initial,
            snapshot=snapshot,
            basename_ok=basename_ok,
        )
        if status != "ready" or src_path is None:
          blocked = True
          if (
              cpath in unavailable_sources
              and dest_initial is None
              and status == "missing"
          ):
            pushed.append(
                f"unavailable source {cpath}: no local output for sync_to;"
                " previous results preserved"
            )
          else:
            pushed.append(message)
          continue
        planned.append((cpath, src_path))

      if blocked:
        if planned:
          pushed.append(
              "WARN sync_to withheld: multi-file set is incomplete or"
              " ambiguous; previous results preserved"
          )
        planned = []

      for cpath, src_path in planned:
        blob = _read_regular_file(src_path)
        if blob is None:
          pushed.append(
              f"unknown write state {cpath}: source disappeared before write;"
              " previous writes were not rolled back"
          )
          break
        try:
          size = await session.write_file(cpath, blob)
        except taskbridge.Cancelled:
          raise
        except Exception as exc:  # pylint: disable=broad-except
          pushed.append(
              f"unknown write state {cpath}: {type(exc).__name__}: {exc}"
          )
          break
        finally:
          del blob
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


MAX_PROJ_FILE_BYTES = 8 * 1024 * 1024
MAX_PROJ_MEMBER_BYTES = 4 * 1024 * 1024
MAX_PROJ_ROWS = 24
MAX_PROJ_COLS = 10
MAX_PROJ_CELLS = 160
MAX_PROJ_CELL_CHARS = 180
MAX_PROJ_OUTPUT_CHARS = 12000
MAX_PROJ_ZIP_MEMBERS = 400


def _projection_requested(
    member: Any, sheet: Any, rows: Any, columns: Any
) -> bool:
  return not (
      member is None and sheet is None and rows is None and columns is None
  )


def _col_to_index(col: Any) -> int:
  if isinstance(col, bool) or col is None:
    raise ValueError("column must be a letter or 1-indexed integer")
  if isinstance(col, int):
    if col < 1 or col > 16384:
      raise ValueError("column index out of range")
    return col
  if isinstance(col, float) and float(col).is_integer():
    return _col_to_index(int(col))
  if isinstance(col, str):
    text = col.strip().upper()
    if text.isdigit():
      return _col_to_index(int(text))
    if not text.isalpha() or not (1 <= len(text) <= 3):
      raise ValueError("column must be a letter or 1-indexed integer")
    n = 0
    for ch in text:
      n = n * 26 + (ord(ch) - 64)
    if n < 1 or n > 16384:
      raise ValueError("column index out of range")
    return n
  raise ValueError("column must be a letter or 1-indexed integer")


def _index_to_col(idx: int) -> str:
  chars: list[str] = []
  n = int(idx)
  while n:
    n, rem = divmod(n - 1, 26)
    chars.append(chr(65 + rem))
  return "".join(reversed(chars))


def _parse_proj_rows(rows: Any) -> list[int]:
  if not isinstance(rows, list) or not rows:
    raise ValueError("rows must be a non-empty list of 1-indexed integers")
  out: list[int] = []
  seen: set[int] = set()
  for item in rows:
    if isinstance(item, bool) or not isinstance(item, (int, float)):
      raise ValueError("rows must be a non-empty list of 1-indexed integers")
    if isinstance(item, float):
      if not item.is_integer():
        raise ValueError("rows must be a non-empty list of 1-indexed integers")
      item = int(item)
    if item < 1 or item > 1_048_576:
      raise ValueError("row index out of range")
    if item not in seen:
      seen.add(item)
      out.append(item)
  return out


def _parse_proj_columns(columns: Any) -> list[int]:
  if not isinstance(columns, list) or not columns:
    raise ValueError(
        "columns must be a non-empty list of letters or 1-indexed integers"
    )
  out: list[int] = []
  seen: set[int] = set()
  for item in columns:
    idx = _col_to_index(item)
    if idx not in seen:
      seen.add(idx)
      out.append(idx)
  return out


def _clip_cell(value: Any) -> str:
  if value is None:
    return "none"
  if isinstance(value, bool):
    text = "true" if value else "false"
  elif isinstance(value, bytes):
    text = value.decode("utf-8", "replace")
  else:
    text = str(value)
  text = text.replace("\r", "\\r").replace("\n", "\\n")
  if len(text) > MAX_PROJ_CELL_CHARS:
    extra = len(text) - MAX_PROJ_CELL_CHARS
    return text[:MAX_PROJ_CELL_CHARS] + f"...<clipped {extra} chars>"
  return text


def _formula_text(cell: Any) -> str | None:
  raw = cell.value
  if getattr(cell, "data_type", None) == "f":
    if isinstance(raw, str):
      return raw if raw.startswith("=") else f"={raw}"
    return str(raw)
  if isinstance(raw, str) and raw.startswith("="):
    return raw
  return None


def _xlsx_projection(
    label: str, data: bytes, sheet: str, rows: list[int], cols: list[int]
) -> str:
  """Reads selected cells from workbook bytes. Does not evaluate formulas."""
  import openpyxl  # pylint: disable=g-import-not-at-top

  if len(data) > MAX_PROJ_MEMBER_BYTES:
    return (
        f"error: workbook {label} is {len(data)} bytes, over the"
        f" {MAX_PROJ_MEMBER_BYTES} byte projection bound"
    )
  try:
    wb_f = openpyxl.load_workbook(io.BytesIO(data), data_only=False)
  except Exception as exc:  # pylint: disable=broad-except
    return f"error: invalid XLSX {label}: {type(exc).__name__}: {exc}"
  wb_c = None
  try:
    try:
      wb_c = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    except Exception:  # pylint: disable=broad-except
      wb_c = None
    if sheet not in wb_f.sheetnames:
      return f"error: sheet {sheet!r} not in {label}; sheets={wb_f.sheetnames}"
    ws = wb_f[sheet]
    ws_c = wb_c[sheet] if wb_c is not None and sheet in wb_c.sheetnames else None
    used_row = int(ws.max_row or 0)
    used_col = int(ws.max_column or 0)
    lines = [
        f"PROJECTION {label}",
        f"  sheet={sheet!r} used_range={used_row}x{used_col}",
        "  extraction=none evaluation=none",
        "  formula_results=unverified cached_values_are_not_proof",
        "  selected_rows="
        + ",".join(str(r) for r in rows)
        + " selected_columns="
        + ",".join(_index_to_col(c) for c in cols),
        "  unread: cells outside this selection were not inspected",
        "  blank means the stored cell is empty; it is not an unverified formula",
    ]
    omitted: list[str] = []
    shown = 0
    bound_hit = False
    for row in rows:
      for col in cols:
        addr = f"{_index_to_col(col)}{row}"
        if bound_hit:
          omitted.append(addr)
          continue
        cell = ws.cell(row=row, column=col)
        formula = _formula_text(cell)
        cached = (
            ws_c.cell(row=row, column=col).value if ws_c is not None else None
        )
        if formula is not None:
          detail = (
              f"{addr} kind=formula formula={_clip_cell(formula)!r}"
              f" cached={(_clip_cell(cached) if cached is not None else 'none')!r}"
              " status=unverified"
          )
        elif cell.value is None:
          detail = f"{addr} kind=blank"
          if row > used_row or col > used_col:
            detail += " note=beyond_used_range"
        else:
          detail = f"{addr} kind=literal value={_clip_cell(cell.value)!r}"
        candidate = "  " + detail
        next_len = len("\n".join(lines + [candidate]))
        if shown >= MAX_PROJ_CELLS or next_len > MAX_PROJ_OUTPUT_CHARS - 240:
          omitted.append(addr)
          bound_hit = True
          continue
        lines.append(candidate)
        shown += 1
    if omitted:
      lines.append(
          "OMITTED: selected cells not shown because the projection bound was"
          f" reached: {', '.join(omitted)}"
      )
    else:
      lines.append("OMITTED: none of the selected cells")
    text = "\n".join(lines)
    if len(text) > MAX_PROJ_OUTPUT_CHARS:
      return (
          text[: MAX_PROJ_OUTPUT_CHARS - 80]
          + "\nOMITTED: projection output clipped at bound"
      )
    return text
  finally:
    wb_f.close()
    if wb_c is not None:
      wb_c.close()


def _zip_member_bytes(data: bytes, member: str) -> tuple[bytes | None, str | None]:
  """Returns exact ZIP member bytes without extracting to disk."""
  try:
    zf = zipfile.ZipFile(io.BytesIO(data))
  except Exception as exc:  # pylint: disable=broad-except
    return None, f"error: invalid ZIP: {type(exc).__name__}: {exc}"
  try:
    infos = zf.infolist()
    if len(infos) > MAX_PROJ_ZIP_MEMBERS:
      return None, (
          f"error: ZIP has {len(infos)} members, over the"
          f" {MAX_PROJ_ZIP_MEMBERS} projection scan bound"
      )
    matches = [info for info in infos if info.filename == member]
    if not matches:
      names = [info.filename for info in infos[:40]]
      extra = "" if len(infos) <= 40 else f" ... +{len(infos) - 40} more"
      return None, (
          f"error: exact archive member {member!r} not found;"
          f" members={names}{extra}"
      )
    if len(matches) > 1:
      return None, (
          f"error: duplicate archive member {member!r} appears"
          f" {len(matches)} times; refuse to guess which bytes are"
          " authoritative"
      )
    info = matches[0]
    if info.is_dir() or member.endswith("/"):
      return None, f"error: archive member {member!r} is a directory"
    if info.file_size > MAX_PROJ_MEMBER_BYTES:
      return None, (
          f"error: archive member {member!r} is {info.file_size} bytes,"
          f" over the {MAX_PROJ_MEMBER_BYTES} byte projection bound"
      )
    with zf.open(info, "r") as handle:
      blob = handle.read(MAX_PROJ_MEMBER_BYTES + 1)
    if len(blob) > MAX_PROJ_MEMBER_BYTES:
      return None, (
          f"error: archive member {member!r} expanded past the"
          f" {MAX_PROJ_MEMBER_BYTES} byte projection bound"
      )
    return blob, None
  except Exception as exc:  # pylint: disable=broad-except
    return None, f"error: invalid ZIP member {member!r}: {type(exc).__name__}: {exc}"
  finally:
    zf.close()


def _project_saved_workbook(
    cpath: str,
    data: bytes,
    member: Any,
    sheet: Any,
    rows: Any,
    columns: Any,
) -> str:
  if not isinstance(sheet, str) or not sheet.strip():
    return "error: projection requires a named sheet"
  sheet_name = sheet.strip()
  try:
    row_idx = _parse_proj_rows(rows)
    col_idx = _parse_proj_columns(columns)
  except ValueError as exc:
    return f"error: {exc}"
  if (
      len(row_idx) > MAX_PROJ_ROWS
      or len(col_idx) > MAX_PROJ_COLS
      or (len(row_idx) * len(col_idx)) > MAX_PROJ_CELLS
  ):
    return (
        "error: projection request exceeds bounds:"
        f" rows<={MAX_PROJ_ROWS} columns<={MAX_PROJ_COLS}"
        f" cells<={MAX_PROJ_CELLS}"
    )
  ext = posixpath.splitext(cpath)[1].lower()
  if ext == ".zip":
    if not isinstance(member, str) or not member:
      return (
          "error: projection of a ZIP requires the exact archive member"
          " name; extraction is not performed"
      )
    blob, err = _zip_member_bytes(data, member)
    if err:
      return err
    assert blob is not None
    sub_ext = posixpath.splitext(member)[1].lower()
    if sub_ext != ".xlsx":
      return (
          f"error: archive member {member!r} is not an .xlsx workbook"
      )
    label = f"{cpath} :: member={member}"
    return _xlsx_projection(label, blob, sheet_name, row_idx, col_idx)
  if ext == ".xlsx":
    if member not in (None, ""):
      return "error: member is only valid when the path is a ZIP archive"
    return _xlsx_projection(cpath, data, sheet_name, row_idx, col_idx)
  return (
      f"error: projection supports one .xlsx file or one .xlsx ZIP member,"
      f" not {cpath}"
  )


async def verify_deliverables(
    session: taskbridge.Session,
    paths: list[str],
    member: Any = None,
    sheet: Any = None,
    rows: Any = None,
    columns: Any = None,
) -> str:
  """Runs deterministic format/integrity checks across deliverable paths.

  Default calls keep the original format audit. Optional member/sheet/rows/
  columns request a bounded cell projection of exactly one saved workbook.
  """
  if _projection_requested(member, sheet, rows, columns):
    if not isinstance(paths, list) or len(paths) != 1 or not isinstance(paths[0], str):
      return (
          "error: workbook projection reads exactly one deliverable path"
      )
    if not paths[0] or "\x00" in paths[0]:
      return "error: projection path is empty or invalid"
    cpath = _resolve(session.workdir, paths[0])
    try:
      data = await session.read_file(cpath)
    except taskbridge.Cancelled:
      raise
    except taskbridge.TaskError as exc:
      return f"{cpath}: ERROR unreadable ({exc})"
    if len(data) > MAX_PROJ_FILE_BYTES:
      return (
          f"error: {cpath} is {len(data)} bytes, over the"
          f" {MAX_PROJ_FILE_BYTES} byte projection bound"
      )
    return await asyncio.to_thread(
        _project_saved_workbook, cpath, data, member, sheet, rows, columns
    )

  if not paths:
    return "error: pass one or more deliverable paths to verify"
  report: list[str] = []
  for raw_path in paths[:30]:
    cpath = _resolve(session.workdir, raw_path)
    try:
      data = await session.read_file(cpath)
    except taskbridge.Cancelled:
      raise
    except taskbridge.TaskError as exc:
      report.append(f"{cpath}: ERROR unreadable ({exc})")
      continue
    lines = await asyncio.to_thread(_audit_bytes, cpath, data)
    report.extend(lines)
  return "\n".join(report)


LIST_FILES_LIMIT = 160
LIST_FILES_CHARS = 12000
INSPECTION_ROOTS = ("/app", "/filesystem")
_LIST_FILES_SCRIPT = r"""
import os, sys
root = sys.argv[1]
limit = int(sys.argv[2])
skip = {'.git', '__pycache__', 'node_modules', '.venv', 'venv'}
if not os.path.lexists(root):
    print(f'error: path not found: {root}')
    raise SystemExit(0)
if os.path.islink(root):
    if os.path.isdir(root):
        print(f'error: directory symlink not followed: {root}')
        raise SystemExit(0)
    try:
        sz = os.path.getsize(root)
    except OSError:
        sz = -1
    print(f'{root} ({sz} B)')
    raise SystemExit(0)
if os.path.isfile(root):
    try:
        sz = os.path.getsize(root)
    except OSError:
        sz = -1
    print(f'{root} ({sz} B)')
    raise SystemExit(0)
if not os.path.isdir(root):
    print(f'error: not a listable path: {root}')
    raise SystemExit(0)
files = []
skipped = []
for dp, dns, fns in os.walk(root, followlinks=False):
    kept = []
    for d in sorted(dns):
        full = os.path.join(dp, d)
        if d in skip:
            continue
        if os.path.islink(full):
            skipped.append(full)
            continue
        kept.append(d)
    dns[:] = kept
    for f in sorted(fns):
        p = os.path.join(dp, f)
        try:
            sz = os.path.getsize(p)
        except OSError:
            sz = -1
        files.append((p, sz))
        if len(files) > limit:
            break
    if len(files) > limit:
        break
truncated = len(files) > limit
files = files[:limit]
print(f'ROOT {root} ({len(files)} shown):')
for s in skipped:
    print(f'  SKIPPED directory symlink (not followed): {s}')
# A long working directory can consume the entire observation budget on its own.
if sum(len(path) + 20 for path, _ in files) > 11000:
    print('  Paths below are relative to ROOT.')
    files = [(os.path.relpath(path, root), sz) for path, sz in files]
for p, sz in files:
    print(f'  {p} ({sz} B)')
if truncated:
    print(
        f'TRUNCATED: listing of {root} stopped at {limit} files; more files'
        ' may exist. List a narrower required path, including /app and'
        ' /filesystem. Flag missing verification if a required file is not'
        ' shown.'
    )
"""


def inspection_roots(workdir: str | None) -> list[str]:
  """Required observation roots for independent file inspection."""
  roots: list[str] = []
  for root in ((workdir or "/app"),) + INSPECTION_ROOTS:
    if root and root not in roots:
      roots.append(root)
  return roots


async def _list_one(session: taskbridge.Session, root: str) -> str:
  cmd = "python3 -c {} {} {}".format(
      shlex.quote(_LIST_FILES_SCRIPT),
      shlex.quote(root),
      LIST_FILES_LIMIT,
  )
  try:
    res = await session.exec(cmd, timeout_sec=30)
  except taskbridge.TaskError as exc:
    return f"error: list_files failed ({exc})"
  output = (res.get("output") or "").strip()
  if res.get("exit_code") not in (0, None) and not output:
    return f"error: list_files exit {res.get('exit_code')}"
  if not output:
    return "(no files)"
  if len(output) > LIST_FILES_CHARS:
    return (
        output[:LIST_FILES_CHARS]
        + "\nTRUNCATED: listing text exceeded"
        f" {LIST_FILES_CHARS} characters. Flag missing verification and list a"
        " narrower required path."
    )
  return output


async def list_files(
    session: taskbridge.Session, path: Any = None
) -> str:
  """Observation-only listing of task-container files and sizes.

  Uses a fixed interpreter script and a quoted path. The reviewer cannot supply
  a shell command. The walk does not follow directory symlinks and writes
  nothing. A missing path argument lists `/app`, `/filesystem`, and the task
  workdir. Non-string paths return an error.
  """
  if path is not None and not isinstance(path, str):
    return "error: list_files path must be a string"
  if isinstance(path, str) and "\x00" in path:
    return "error: list_files path is empty or invalid"
  if path is None or path == "":
    chunks = [
        await _list_one(session, root)
        for root in inspection_roots(session.workdir)
    ]
    return "\n\n".join(chunks)
  root = _resolve(session.workdir, path)
  if not isinstance(root, str) or not root or "\x00" in root:
    return "error: list_files path is empty or invalid"
  return await _list_one(session, root)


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
