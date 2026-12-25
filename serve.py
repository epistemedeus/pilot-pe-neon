"""pilot-pe-neon: Multimodal Physical-Engineering Agent Harness for PLE.

Built on the PLE streaming + MCP + thought-signature + compaction protocol,
upgraded with four physical-engineering advantages:
1. Gemini 4 Neon at xhigh reasoning with 240k compaction headroom.
2. Native multimodal visual inspection (inspect_visual) for PDF drawings,
   blueprints, DXF CAD sheets, plots, and generated deliverables.
3. Offline engineering solver runtime (solver_python) with pre-installed
   ortools, scipy, sympy, pint, shapely, ifcopenshell, pymupdf, openpyxl,
   python-docx, ezdxf, and reportlab.
4. Automated Phase-0 recon + independent Adversarial PE Verifier gate enforcing
   hard safety/code constraints (G=1), objective optimization (O'->1), and
   deterministic deliverable integrity before completion.
"""

from __future__ import annotations

import asyncio
import json
import os
import posixpath
import re
import sys
import types
from typing import Any

import eng_tools
import openai
import taskbridge

MODEL = os.environ.get("MODEL_NAME", "")
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
XHIGH_MODELS = ("gemini-4-neon", "gemini-4-hydrogen", "gemini-helium")
EFFORT = os.environ.get("REASONING_EFFORT") or (
    "xhigh"
    if any(m in MODEL.lower() for m in XHIGH_MODELS)
    else (
        "max"
        if any(m in MODEL.lower() for m in MAX_EFFORT_MODELS)
        else "high"
    )
)
RESPONSES_MODELS = ("gpt-6",)
RESPONSES_ONLY = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CACHE_MARK = "claude" in MODEL.lower()
COMPACT_AT_TOKENS = int(os.environ.get("COMPACT_AT_TOKENS", "450000"))
MAX_FIX_ROUNDS = int(os.environ.get("PE_MAX_FIX_ROUNDS", "2"))
TOOL_RESULT_CHARS = 32_000
DIRECT_MCP_CHARS = 40_000
MAX_TOOLS = 128
KEEP_RECENT_RESULTS = 12
FINISH_MARGIN_SEC = 180
VERIFIER_MIN_LEFT_SEC = 720
RETRY_WAITS = (5, 15, 30, 60, 120)

CONTEXT_FULL = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
MIN_OUTPUT = 1024
UNREAD_KEEP = 600
CONTEXT_MARGIN = 1024
UNSUPPORTED = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}
BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})

client = openai.AsyncOpenAI(
    base_url=os.environ.get("MODEL_BASE_URL"),
    api_key=os.environ.get("MODEL_API_KEY") or "none",
    max_retries=0,
    timeout=1800,
)

FAST_SYSTEM = """You are an expert engineer working inside a Linux container (workdir: {workdir}, no internet access).{mcp}
Follow the instruction exactly. Do not create any extra or temporary files inside {workdir} beyond what the task asks for. When finished, reply concisely without calling a tool."""

PE_SOLVER_SYSTEM = """You are a Principal Licensed Professional Engineer (PE) solving a complex real-world physical-engineering task inside a Linux container (workdir: {workdir}, no internet access).{mcp}

Core Tools:
- `bash`, `read_file`, `write_file`, `edit_file`: act inside the task container.
- `inspect_visual`: renders PDF pages, DXF CAD drawings, PNG/JPG figures, and generated PDFs at high DPI (with optional normalized crop `[x0,y0,x1,y1]`) directly into your vision input. ALWAYS visually inspect engineering drawings, site maps, title blocks, callouts, charts, and schedules rather than relying on raw text alone.
- `solver_python`: executes Python in the offline engineering solver environment pre-installed with `ortools`, `scipy`, `sympy`, `pint`, `numpy`, `pandas`, `shapely`, `networkx`, `pymupdf`, `pdfplumber`, `openpyxl`, `python-docx`, `python-pptx`, `reportlab`, `ezdxf`, `ifcopenshell`, `matplotlib`, and `pillow`. Use `sync_from` to pull task files in and `sync_to` to push generated outputs back to the task container.
- `verify_deliverables`: deterministically validates deliverable archives, spreadsheets, docs, PDFs, IFC models, and Python scripts.

Non-Negotiable Physical-Engineering Protocol:
1. Complete Forensic Reconnaissance FIRST:
   - Read the entire task prompt, every input spec/PDF/drawing/spreadsheet, and query ALL relevant MCP tools (emails, project apps, spreadsheets, approvals, addenda, review comments) before locking assumptions.
   - Keep ALL temporary working scripts and scratch files strictly in `/tmp/pe_work/` so deliverable directories remain spotless.
2. Hard-Constraint First (`G = 1` Gate):
   - Many engineering tasks are scored as `s = 0.4*p + 0.6*G*O'` where breaking even ONE hard safety, code, clearance, clash, structural, or regulatory constraint sets `G = 0` and caps score at `0.40`.
   - Extract every hard constraint and required deliverable path into a deterministic Python validator script in `/tmp/pe_work/check_all.py`. Test every candidate against 100% hard constraints and units (`pint`).
   - Discipline trap checks: Structural (LRFD vs ASD load combos, kip/lbf & ft-kip/in-kip units, diaphragm shear & L/360 deflection); Civil/BIM (verify `IfcSIUnit` mm vs m before geometry math, 3D bounding-box clash checks, geotech FS >= required static/seismic); Electrical (NEC 310.15 temp+conduit ampacity derating, 1-ph `2*K*I*L/CM` vs 3-ph `sqrt(3)*K*I*L/CM` voltage drop <= 3%/5%, breaker trip coordination); Mechanical/MEP (3D rack/obstacle clearances, bend radius, Darcy-Weisbach pressure drop, BTU/hr vs kW vs 12,000-BTU/hr tons).
3. Early Feasible Deliverable, Then Aggressive Optimization (`O' -> 1.0`):
   - Write a valid, fully compliant deliverable early so time pressure can never leave a zero.
   - For optimization, routing, layout, sizing, or cost-minimization tasks, DO NOT settle for a naive feasible baseline. Use formal optimization (`ortools` CP-SAT/LP/MIP, `scipy.optimize`, multi-start local search, or exact enumeration) via `solver_python` or `bash` to push the objective as close to the theoretical lower/upper bound as possible while preserving `G = 1` with explicit margin.
4. Production-Grade Deliverables & Rubric Completeness:
   - Write every deliverable to its EXACT required path, filename, archive layout (e.g. `submission.zip`), and native binary format (`.xlsx` with live formulas & zero `#REF!/#DIV/0!`, `.docx`, `.pdf`, `.ifc`, `.py`).
   - Run `verify_deliverables` on every output file and visually inspect key generated plots/PDFs with `inspect_visual`.
   - You have about {minutes} minutes total; remaining time is shown after tool calls.

When finished, reply without calling a tool: provide a crisp, thorough engineering transmittal listing every deliverable path, key verified numerical results, governing codes/assumptions, constraint-check results, and any MCP actions completed. That message is graded alongside your files."""

PE_VERIFIER_SYSTEM = """You are an Independent Adversarial PE Reviewer auditing another engineer's deliverables inside a Linux container (workdir: {workdir}, no internet access).{mcp}
Do NOT create or modify any task deliverables; inspect only (any temporary check scripts must live strictly inside `/tmp/pe_audit/` and never touch deliverable directories).

Your audit checklist:
1. Exact Deliverable Paths & Integrity: call `verify_deliverables` on every deliverable path requested by the task. Confirm exact path, non-empty size, valid ZIP/XLSX/DOCX/PDF/IFC/Python structure, zero placeholder/TODO/NaN/Excel-error tokens.
2. Hard-Constraint & Calculation Re-Verification (`G = 1`): independently recompute the critical engineering numbers, units, load combinations, safety factors, clearances, clashes, and code limits from the raw input files and MCP records (and visually verify key drawings/pages via `inspect_visual` if drawings are involved).
3. Optimization Headroom (`O'`): if the task has a quantitative design objective (cost, cable/pipe length, clashes, weight, utilization), check whether the delivered design is genuinely optimized or leaves obvious >5% improvement on the table.
4. Rubric & MCP Completeness: verify every explicit question, review comment, stakeholder email/MCP action, and deliverable section was addressed accurately.

If EVERY requirement, hard constraint, deliverable format, and calculation holds with no material gaps, reply with the single word:
PASS

Otherwise, reply with a concise numbered list of concrete, actionable defects (exact file paths, exact wrong numbers/constraints, exact missing items) so the solver can fix every one immediately."""

MCP_DIRECT = """

The task also provides project application tools named `<server>__<tool>`."""

MCP_CATALOG = """

The task provides project application tools listed below by server. Call `mcp_find` to inspect parameter schemas and `mcp_call` to invoke them.
{catalog}"""

SUMMARY_PROMPT = """The conversation is approaching the context threshold, so earlier turns will be compacted. Write dense, exact engineering notes preserving:
1. Every deliverable path, required format, and current file status on disk.
2. Every verified engineering constant, governing code/standard, hard constraint (G), and current best objective (O).
3. Every key finding from PDFs/drawings, spreadsheets, and MCP apps (with exact numbers/IDs).
4. Exactly what remains to finish or optimize."""


def tool(
    name: str, description: str, required: list[str], **properties: Any
) -> dict[str, Any]:
  return {
      "type": "function",
      "function": {
          "name": name,
          "description": description,
          "parameters": {
              "type": "object",
              "properties": properties,
              "required": required,
          },
      },
  }


CORE_TOOLS = [
    tool(
        "bash",
        "Run a bash command in the task container and return its exit code and"
        " output. Starts in workdir; only files persist between calls.",
        ["command"],
        command={"type": "string"},
        timeout_sec={
            "type": "integer",
            "description": "Timeout in seconds (default 120, max 600).",
        },
    ),
    tool(
        "read_file",
        "Read a UTF-8 text file from the task container.",
        ["path"],
        path={"type": "string"},
    ),
    tool(
        "write_file",
        "Create or overwrite a text file in the task container; creates parent"
        " directories automatically.",
        ["path", "content"],
        path={"type": "string"},
        content={"type": "string"},
        append={"type": "boolean"},
    ),
    tool(
        "edit_file",
        "Replace exact text in a file inside the task container.",
        ["path", "old_text", "new_text"],
        path={"type": "string"},
        old_text={"type": "string"},
        new_text={"type": "string"},
        replace_all={"type": "boolean"},
    ),
    tool(
        "inspect_visual",
        "Render a PDF page, DXF CAD drawing, or image file from the task"
        " container at high DPI and attach the rendered PNG for direct visual"
        " inspection. Supports normalized crop=[x0,y0,x1,y1] in [0,1] to zoom"
        " into title blocks, dimensions, schedules, or schematic details.",
        ["path"],
        path={"type": "string", "description": "Container path to PDF/DXF/PNG/JPG."},
        page={"type": "integer", "description": "1-indexed PDF page number (default 1)."},
        dpi={"type": "integer", "description": "Render DPI 72-400 (default 180; use 300-400 for zoomed crops)."},
        crop={
            "type": "array",
            "items": {"type": "number"},
            "description": "Optional normalized [x0, y0, x1, y1] region in 0..1.",
        },
    ),
    tool(
        "solver_python",
        "Run Python inside the offline engineering solver environment"
        " pre-installed with ortools, scipy, sympy, pint, numpy, pandas,"
        " shapely, networkx, pymupdf, pdfplumber, openpyxl, python-docx,"
        " python-pptx, reportlab, ezdxf, ifcopenshell, matplotlib, pillow."
        " Sync input files from the task container via sync_from (found under"
        " os.environ['TASK_FS'] + container_path and by basename in CWD) and"
        " push output files back via sync_to.",
        ["code"],
        code={"type": "string", "description": "Python script source to execute."},
        sync_from={
            "type": "array",
            "items": {"type": "string"},
            "description": "Task container file paths to pull into solver workspace before running.",
        },
        sync_to={
            "type": "array",
            "items": {"type": "string"},
            "description": "Task container file paths to push back from solver workspace after running.",
        },
        timeout_sec={"type": "integer", "description": "Timeout in seconds (default 180, max 600)."},
    ),
    tool(
        "verify_deliverables",
        "Run deterministic format and integrity checks on deliverable files"
        " (.zip, .xlsx, .docx, .pdf, .ifc, .py, .json, text) in the task"
        " container.",
        ["paths"],
        paths={
            "type": "array",
            "items": {"type": "string"},
            "description": "List of task container deliverable file paths to audit.",
        },
    ),
]

READ_ONLY_CORE_TOOLS = [
    t for t in CORE_TOOLS if t["function"]["name"] not in ("write_file", "edit_file")
]

MCP_TOOLS = [
    tool(
        "mcp_find",
        "Show the description and parameter schema of task MCP tools matching"
        " a query.",
        ["query"],
        query={"type": "string"},
    ),
    tool(
        "mcp_call",
        "Invoke one of the task's MCP tools.",
        ["tool", "arguments"],
        tool={"type": "string"},
        arguments={"type": "object"},
    ),
]


def clip(text: str, limit: int = TOOL_RESULT_CHARS) -> str:
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  def reject(constant):
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def unique_name(name: str, taken: Any) -> str:
  candidate, n = name[:64], 1
  while candidate in taken:
    n += 1
    candidate = f"{name[:63 - len(str(n))]}_{n}"
  return candidate


def visible(text: str) -> str:
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def merged(old: Any, new: Any, key: str = "") -> Any:
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def signed(block: Any) -> bool:
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Any = lambda block: False
) -> dict[str, Any]:
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def marked(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  if not CACHE_MARK:
    return messages
  out = list(messages)
  for i in {0, len(out) - 1}:
    m, content = out[i], out[i].get("content")
    if isinstance(content, str) and content:
      out[i] = {
          **m,
          "content": [{
              "type": "text",
              "text": content,
              "cache_control": {"type": "ephemeral"},
          }],
      }
    else:
      out[i] = {**m, "cache_control": {"type": "ephemeral"}}
  return out


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  items = []
  for m in messages:
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        conv = []
        for part in content:
          if part.get("type") == "text":
            conv.append({"type": "input_text", "text": part.get("text", "")})
          elif part.get("type") == "image_url":
            conv.append({
                "type": "input_image",
                "image_url": part["image_url"]["url"],
            })
        items.append({"role": m["role"], "content": conv})
      else:
        items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = next(calls, None) if item.get("type") == "function_call" else None
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items += [
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      ]
  return items


def chat_usage(usage: Any) -> Any:
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=usage.input_tokens or 0,
      completion_tokens=usage.output_tokens or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class MCPServer(taskbridge.MCPClient):
  def __init__(self, session: taskbridge.Session, spec: dict[str, Any]):
    super().__init__(session, spec["url"], client="pilot-pe-neon")
    self.name = spec["name"]
    self.tools: list[dict[str, Any]] = []

  async def start(self) -> None:
    await self.initialize()
    self.tools = await self.list_tools()

  async def call(self, name: str, arguments: dict[str, Any]) -> str:
    result = await self.call_tool(name, arguments)
    parts = []
    content = (
        result.get("content") if isinstance(result.get("content"), list) else []
    )
    for item in content:
      kind = item.get("type") if isinstance(item, dict) else None
      if kind == "text":
        parts.append(str(item.get("text", "")))
      elif kind == "resource":
        parts.append(json.dumps(item.get("resource"))[:TOOL_RESULT_CHARS])
      elif kind == "resource_link":
        parts.append(json.dumps(item)[:TOOL_RESULT_CHARS])
      else:
        parts.append(f"[{kind or 'unknown'} content not shown]")
    if not parts and result.get("structuredContent") is not None:
      parts.append(json.dumps(result["structuredContent"]))
    text = "\n".join(parts) or "(no content)"
    return f"error: {text}" if result.get("isError") else text


class Reply:
  def __init__(self):
    self.text, self.reasoning, self.calls, self.usage, self.finish = (
        "",
        "",
        {},
        None,
        None,
    )
    self.extra: dict[str, Any] = {}
    self._by_index: dict[Any, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    index = getattr(part, "index", None)
    call_id = getattr(part, "id", None) or ""
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if key is not None and call_id and self.calls[key]["id"] not in ("", call_id):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    message = {**self.extra, "role": "assistant", "content": self.text or None}
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class OutOfTime(Exception):
  pass


class CutOff(asyncio.TimeoutError):
  pass


class StreamBadRequest(openai.OpenAIError):
  pass


class StreamCut(openai.OpenAIError):
  pass


def stream_error(error: Any) -> openai.OpenAIError:
  def field(name: str) -> Any:
    return error.get(name) if isinstance(error, dict) else getattr(error, name, None)

  message = str(field("message") or "")
  named = {field("type"), field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


class LoopRunner:
  """Reusable streaming tool-calling loop with multimodal vision & compaction."""

  def __init__(
      self,
      session: taskbridge.Session,
      tools: list[dict[str, Any]],
      mcp: dict[str, tuple[MCPServer, dict[str, Any]]],
      *,
      read_only: bool = False,
      finish_margin: float = FINISH_MARGIN_SEC,
      record_final: bool = True,
  ):
    self.session = session
    self.tools = list(tools)
    self.mcp = mcp
    self.read_only = read_only
    self.finish_margin = finish_margin
    self.record_final = record_final
    self.messages: list[dict[str, Any]] = []
    self.prompt_tokens = 0
    self.output_ceiling = int(os.environ.get("MAX_OUTPUT_TOKENS", "65536"))
    self.context_window: int | None = None
    self.max_output = self.output_ceiling
    self.token_limit = "max_completion_tokens"
    self.effort = {"reasoning_effort": EFFORT}
    self.responses = MODEL.lower().startswith(RESPONSES_MODELS)
    self.pending_images: list[dict[str, Any]] = []

  async def run_turns(
      self, messages: list[dict[str, Any]], reserve: float | None = None
  ) -> str:
    self.messages = messages
    stop_margin = self.finish_margin if reserve is None else reserve
    nudges, head = 0, ""
    while True:
      left = self.session.time_left()
      if left is not None and left < stop_margin:
        return await self.finish("Time budget for this phase is almost up.", stop_margin)
      try:
        reply = await self.complete(reserve=stop_margin, head=head)
      except OutOfTime:
        return await self.finish(
            "Time is almost up, and the model is not answering.", stop_margin
        )
      except CutOff:
        return await self.finish("Time budget reached.", stop_margin)

      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if self.record_final and text:
        self.session.final_message = text

      if not reply.calls:
        if visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply hit the {self.max_output}-token limit. Continue"
                  " where it stopped, and place large content in files with"
                  " write_file."
              ),
          })
          continue
        if visible(reply.text) or nudges >= 2:
          return text or self.session.final_message
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": "Continue and conclude with your complete answer.",
        })
        continue

      nudges, head = 0, ""
      self.pending_images.clear()
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.run_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Reply hit {self.max_output}-token limit; write large files in"
              " chunks."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )
      left = self.session.time_left()
      if left is not None:
        self.messages[-1]["content"] += f"\n[{int(left // 60)} minutes left]"

      if self.pending_images:
        parts: list[dict[str, Any]] = [{
            "type": "text",
            "text": (
                "Rendered visual(s) from inspect_visual for direct inspection:"
                " " + "; ".join(img["label"] for img in self.pending_images)
            ),
        }]
        for img in self.pending_images:
          parts.append({
              "type": "image_url",
              "image_url": {"url": img["data_url"]},
          })
        self.messages.append({"role": "user", "content": parts})
        self.pending_images.clear()

      if self.prompt_tokens > self.compact_at():
        await self.compact()

  async def finish(self, why: str, stop_margin: float) -> str:
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop calling tools now and reply with your complete"
            " summary: deliverable paths, verified numbers, and status."
        ),
    })
    left = self.session.time_left()
    reserve = (
        0 if left is None else max(0.0, left - max(5.0, taskbridge.time_share(left, 30)))
    )
    try:
      text = visible(
          (
              await self.complete(tool_choice="none", reserve=reserve, head="")
          ).text
      )
    except (CutOff, openai.OpenAIError, OutOfTime):
      text = ""
    return text or (self.session.final_message if self.record_final else "")

  async def complete(
      self,
      tool_choice: str = "auto",
      reserve: float | None = None,
      head: str | None = None,
  ) -> Reply:
    reserve = self.finish_margin if reserve is None else reserve
    waits = iter(RETRY_WAITS)
    while True:
      try:
        reply = await self.stream(self.messages, tool_choice, reserve, head)
        if reply.finish is None:
          raise StreamCut("stream ended without finish reason")
        await self.record(reply)
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(str(exc)):
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc)):
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc
      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:250]}); no time left for {wait}s wait"
        )
        raise OutOfTime(str(failure)[:250]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:250]}); retrying in {wait}s"
      )
      await asyncio.sleep(wait)

  async def remedy(self, error: str) -> bool:
    if CONTEXT_FULL.search(error):
      sent, measured = self.max_output, self.learn_context(error)
      if measured and self.room() >= MIN_OUTPUT and self.output_limit() < sent:
        return True
      return bool(
          await self.compact(force=True)
          or (not measured and self.output_limit() < sent)
          or self.cut_unread()
      )
    # Strip images only if an endpoint explicitly rejects multimodal image_url
    if re.search(r"image_url|multimodal|image.*not supported", error, re.I):
      stripped = False
      for m in self.messages:
        if isinstance(m.get("content"), list):
          texts = [p.get("text", "") for p in m["content"] if p.get("type") == "text"]
          if len(texts) != len(m["content"]):
            m["content"] = "\n".join(texts) + "\n[image stripped: endpoint rejected image_url]"
            stripped = True
      if stripped:
        await self.session.log("endpoint rejected image_url; stripped visual blocks")
        return True
    return (
        self.use_responses(error)
        or self.use_max_tokens(error)
        or self.drop_effort(error)
        or self.shrink_output(error)
    )

  def use_responses(self, error: str) -> bool:
    if self.responses or not RESPONSES_ONLY.search(error):
      return False
    self.responses = True
    return True

  def use_max_tokens(self, error: str) -> bool:
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def drop_effort(self, error: str) -> bool:
    if not self.effort or not re.search(r"reasoning[._]effort", error):
      return False
    # Step down xhigh -> high before dropping completely
    if self.effort.get("reasoning_effort") == "xhigh":
      self.effort = {"reasoning_effort": "high"}
      return True
    self.effort = {}
    return True

  def shrink_output(self, error: str) -> bool:
    if UNSUPPORTED.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < MIN_OUTPUT:
      return False
    self.output_ceiling = new
    return True

  def learn_context(self, error: str) -> bool:
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)

  def room(self) -> int | None:
    return (
        self.context_window - self.prompt_tokens - CONTEXT_MARGIN
        if self.context_window
        else None
    )

  def output_limit(self) -> int:
    room = self.room()
    return (
        self.output_ceiling
        if room is None
        else max(MIN_OUTPUT, min(self.output_ceiling, room))
    )

  def compact_at(self) -> int:
    if not self.context_window:
      return COMPACT_AT_TOKENS
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(COMPACT_AT_TOKENS, self.context_window - room - CONTEXT_MARGIN),
    )

  def estimate_prompt_tokens(self) -> int:
    total = 0
    for m in self.messages:
      content = m.get("content")
      if isinstance(content, list):
        for p in content:
          if p.get("type") == "image_url":
            total += 1500
          else:
            total += len(json.dumps(p)) // 4
      else:
        total += len(json.dumps({k: v for k, v in m.items() if k != "output_items"})) // 4
    return total

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      head: str | None = None,
  ) -> Reply:
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()

    async def read():
      if self.responses:
        await self.respond(reply, messages, tool_choice)
        return
      stream = await client.chat.completions.create(
          model=MODEL,
          messages=marked(messages),
          tools=self.tools,
          tool_choice=tool_choice,
          stream=True,
          stream_options={"include_usage": True},
          **self.effort,
          **{self.token_limit: self.max_output},
      )
      async for chunk in stream:
        reply.usage = chunk.usage or reply.usage
        if not chunk.choices:
          continue
        delta = chunk.choices[0].delta
        reply.finish = chunk.choices[0].finish_reason or reply.finish
        reply.text += delta.content or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in delta.tool_calls or []:
          reply.add_call(part)

    try:
      await asyncio.wait_for(read(), None if left is None else max(1.0, left - reserve))
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None and self.record_final:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc
    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(self.messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def respond(
      self, reply: Reply, messages: list[dict[str, Any]], tool_choice: str
  ) -> None:
    effort = self.effort.get("reasoning_effort")
    stream = await client.responses.create(
        model=MODEL,
        input=response_input(messages),
        tools=[
            {"type": "function", **t["function"], "strict": False}
            for t in self.tools
        ],
        tool_choice=tool_choice,
        stream=True,
        store=False,
        include=["reasoning.encrypted_content"],
        max_output_tokens=self.max_output,
        **({"reasoning": {"effort": effort}} if effort else {}),
    )
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += event.delta or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def record(self, reply: Reply) -> None:
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens()
      return
    self.prompt_tokens = reply.usage.prompt_tokens or 0
    await self.report(reply)

  async def report(self, reply: Reply) -> None:
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        MODEL, usage.prompt_tokens or 0, usage.completion_tokens or 0, cached
    )

  def find_mcp(self, query: str) -> str:
    words = [w for w in re.split(r"[^a-z0-9]+", query.lower()) if w]

    def score(item):
      name, (_, t) = item
      text = f"{name} {t.get('description') or ''}".lower()
      return (
          (query == name) * 100
          + sum(w in name.lower() for w in words) * 3
          + sum(w in text for w in words)
      )

    best = [
        item
        for item in sorted(self.mcp.items(), key=score, reverse=True)[:8]
        if score(item) > 0
    ]
    if not best:
      return f"no tool matches {query!r}; see catalog in system prompt"
    found = [
        f"{name}: {(t.get('description') or '')[:400]}\nparameters:"
        f" {json.dumps(t.get('inputSchema') or {})}"
        for name, (_, t) in best
    ]
    while len(found) > 1 and len("\n\n".join(found)) > TOOL_RESULT_CHARS:
      found.pop()
    return "\n\n".join(found)

  async def run_tool(self, name: str, args: dict[str, Any]) -> str:
    await self.session.log(f"{name} {json.dumps(args)[:400]}")
    try:
      if name == "mcp_call":
        name, args = str(args.get("tool", "")), args.get("arguments") or {}
        args = json.loads(args) if isinstance(args, str) else args
        if name not in self.mcp:
          return f"error: no tool named {name!r}; use mcp_find"
      if name in self.mcp:
        server, t = self.mcp[name]
        return clip(await server.call(t["name"], args))
      if name == "mcp_find":
        return self.find_mcp(str(args.get("query", "")))
      if name == "inspect_visual":
        text, attachment = await eng_tools.inspect_visual(
            self.session,
            path=str(args["path"]),
            page=int(args.get("page") or 1),
            dpi=int(args.get("dpi") or 180),
            crop=args.get("crop"),
        )
        if attachment is not None:
          self.pending_images.append(attachment)
        return clip(text)
      if name == "solver_python":
        sync_to = [] if self.read_only else args.get("sync_to")
        return clip(
            await eng_tools.solver_python(
                self.session,
                code=str(args["code"]),
                sync_from=args.get("sync_from"),
                sync_to=sync_to,
                timeout_sec=int(args.get("timeout_sec") or 180),
            )
        )
      if name == "verify_deliverables":
        return clip(
            await eng_tools.verify_deliverables(
                self.session, list(args.get("paths") or [])
            )
        )
      if self.read_only and name in ("write_file", "edit_file"):
        return "error: write tools are disabled during read-only audit"
      handler = {
          "bash": self.bash,
          "read_file": self.read_file,
          "write_file": self.write_file,
          "edit_file": self.edit_file,
      }.get(name)
      return (
          clip(await handler(**args))
          if handler
          else f"error: there is no tool named {name}"
      )
    except taskbridge.TaskError as exc:
      return f"error: {exc}"
    except (
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
        RuntimeError,
    ) as exc:
      return f"error: {type(exc).__name__}: {exc}"

  def path(self, path: str) -> str:
    return (
        path
        if path.startswith("/")
        else posixpath.join(self.session.workdir, path)
    )

  async def bash(self, command: str, timeout_sec: int = 120) -> str:
    cap = int(self.session.limits.get("exec_timeout_sec") or 600)
    left = self.session.time_left()
    if left is not None:
      cap = min(cap, max(1, int(left - self.finish_margin)))
    result = await self.session.exec(
        command, taskbridge.positive_int(timeout_sec, 120, cap)
    )
    note = " (timed out)" if result.get("timed_out") else ""
    return (
        f"exit code {result['exit_code']}{note}\n"
        f"{result['output'] or '(no output)'}"
    )

  async def read_file(self, path: str) -> str:
    data = await self.session.read_file(self.path(path))
    if b"\0" in data[:8192]:
      return (
          f"{path} is binary ({len(data)} bytes); use inspect_visual for"
          " PDF/DXF/images or solver_python/bash for office/IFC/ZIP archives."
      )
    return data.decode("utf-8", "replace") or "(empty file)"

  async def write_file(
      self, path: str, content: str, append: bool = False
  ) -> str:
    size = await self.session.write_file(
        self.path(path), content, append=bool(append)
    )
    return f"{path} now holds {size} bytes"

  async def edit_file(
      self, path: str, old_text: str, new_text: str, replace_all: bool = False
  ) -> str:
    text = (await self.session.read_file(self.path(path))).decode("utf-8")
    count = text.count(old_text) if old_text else 0
    if count == 0:
      return f"error: old_text was not found in {path}"
    if count > 1 and not replace_all:
      return (
          f"error: old_text occurs {count} times in {path}; add context or set"
          " replace_all"
      )
    await self.session.write_file(
        self.path(path),
        text.replace(old_text, new_text, -1 if replace_all else 1),
    )
    return f"replaced {count if replace_all else 1} occurrence(s) in {path}"

  def unread(self) -> list[dict[str, Any]]:
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    unread = {id(m) for m in self.unread()}
    # Drop older visual image blocks first so text context stays dense
    dropped_imgs = 0
    for m in self.messages[:-4]:
      if m.get("role") == "user" and isinstance(m.get("content"), list):
        if any(p.get("type") == "image_url" for p in m["content"]):
          texts = [p.get("text", "") for p in m["content"] if p.get("type") == "text"]
          m["content"] = "\n".join(texts) + "\n[earlier visual compacted; call inspect_visual again if needed]"
          dropped_imgs += 1
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    cuts, size = [], max(
        self.estimate_prompt_tokens(), self.prompt_tokens if force else 0
    )
    for n, m in results if force else results[:-KEEP_RECENT_RESULTS]:
      if force and self.context_window and size <= self.compact_at():
        break
      if isinstance(m["content"], str) and len(m["content"]) > 600 and id(m) not in unread:
        size -= (len(m["content"]) - 400) // 4
        m["content"] = (
            m["content"][:400]
            + "\n[... compacted to save context; re-run tool if needed ...]"
        )
        cuts.append(n)
    if dropped_imgs or cuts:
      await self.session.log(
          f"context: dropped {dropped_imgs} old visual(s), cut {len(cuts)} tool outputs"
      )
      self.prompt_tokens = self.estimate_prompt_tokens()
      if (
          not force
          or not self.context_window
          or self.prompt_tokens <= self.compact_at()
      ):
        return True
    cut = len(self.messages) - 6
    while cut > 3 and self.messages[cut]["role"] == "tool":
      cut -= 1
    if cut < 10:
      return bool(cuts or dropped_imgs)
    try:
      notes = await self.stream(
          self.messages[:cut] + [{"role": "user", "content": SUMMARY_PROMPT}],
          "none",
          self.finish_margin,
      )
    except (openai.APIError, StreamCut, asyncio.TimeoutError) as exc:
      await self.session.log(f"context: summary failed ({str(exc)[:200]})")
      return bool(cuts or dropped_imgs)
    await self.report(notes)
    text = visible(notes.text) if notes.finish is not None else ""
    if not text:
      return bool(cuts or dropped_imgs)
    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": "Engineering state notes (earlier turns compacted):\n" + text,
        }]
        + self.messages[cut:]
    )
    await self.session.log(f"context: summarized {cut - 2} messages")
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True

  def cut_unread(self) -> bool:
    unread = [
        m
        for m in self.unread()
        if isinstance(m.get("content"), str) and len(m["content"]) > 2 * UNREAD_KEEP
    ]
    if not unread:
      return False
    share = None
    if self.context_window:
      rest = (
          self.estimate_prompt_tokens()
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(UNREAD_KEEP, keep))
    self.prompt_tokens = self.estimate_prompt_tokens()
    return True


async def connect_mcp(
    session: taskbridge.Session, base_tools: list[dict[str, Any]]
) -> tuple[dict[str, tuple[MCPServer, dict[str, Any]]], list[dict[str, Any]], str]:
  mcp: dict[str, tuple[MCPServer, dict[str, Any]]] = {}
  for spec in session.mcp_servers:
    server = MCPServer(session, spec)
    try:
      await server.start()
    except (taskbridge.TaskError, RuntimeError, ValueError) as exc:
      await session.log(f"MCP server {server.name} unavailable: {exc}")
      continue
    for t in server.tools:
      name = re.sub(r"[^A-Za-z0-9_-]", "_", f"{server.name}__{t['name']}")
      mcp[unique_name(name, mcp)] = (server, t)
    await session.log(f"MCP server {server.name}: {len(server.tools)} tools")
  if not mcp:
    return mcp, [], ""
  functions = [
      {
          "type": "function",
          "function": {
              "name": name,
              "description": (t.get("description") or t["name"])[:1024],
              "parameters": (
                  {
                      k: v
                      for k, v in (t.get("inputSchema") or {}).items()
                      if k != "$schema"
                  }
                  or {"type": "object", "properties": {}}
              ),
          },
      }
      for name, (_, t) in mcp.items()
  ]
  if (
      len(json.dumps(functions)) <= DIRECT_MCP_CHARS
      and len(base_tools) + len(functions) <= MAX_TOOLS
  ):
    return mcp, functions, MCP_DIRECT
  servers: dict[str, list[str]] = {}
  for name, (server, _) in mcp.items():
    servers.setdefault(server.name, []).append(name)
  return (
      mcp,
      list(MCP_TOOLS),
      MCP_CATALOG.format(
          catalog="\n".join(f"{s}: {', '.join(ns)}" for s, ns in servers.items())
      ),
  )


def is_short_smoke_task(session: taskbridge.Session) -> bool:
  left = session.time_left()
  return len(session.instruction.strip()) < 450 and (
      left is not None and left <= 900
  )


async def solve(session: taskbridge.Session) -> str:
  print(
      f"pilot-pe-neon: workdir={session.workdir}, model={MODEL},"
      f" effort={EFFORT}, mcp={len(session.mcp_servers)}",
      file=sys.stderr,
  )
  mcp, mcp_tools, mcp_prompt = await connect_mcp(session, CORE_TOOLS)
  left = session.time_left()
  finish_margin = (
      FINISH_MARGIN_SEC
      if left is None
      else min(FINISH_MARGIN_SEC, max(left, 0) / 4)
  )

  # Fast Direct Mode for brief smoke/MCP kit checks (zero extra files or turns)
  if is_short_smoke_task(session):
    tools = CORE_TOOLS[:4] + mcp_tools
    runner = LoopRunner(
        session, tools, mcp, read_only=False, finish_margin=finish_margin
    )
    messages = [
        {
            "role": "system",
            "content": FAST_SYSTEM.format(workdir=session.workdir, mcp=mcp_prompt),
        },
        {"role": "user", "content": session.instruction},
    ]
    return await runner.run_turns(messages)

  # Full Physical-Engineering Mode: Phase 0 Recon + Solver + Adversarial PE Verifier
  recon = await eng_tools.auto_recon(session)
  user_prompt = session.instruction
  if recon:
    user_prompt += (
        "\n\n---\n[Automatic Phase-0 Workspace Inventory (read-only)]\n" + recon
    )

  solver_tools = list(CORE_TOOLS) + mcp_tools
  solver = LoopRunner(
      session,
      solver_tools,
      mcp,
      read_only=False,
      finish_margin=finish_margin,
      record_final=True,
  )
  solver_messages = [
      {
          "role": "system",
          "content": PE_SOLVER_SYSTEM.format(
              workdir=session.workdir,
              mcp=mcp_prompt,
              minutes=int(left / 60) if left else "unlimited",
          ),
      },
      {"role": "user", "content": user_prompt},
  ]

  # Reserve 22% of total time (capped at 45 min) for Adversarial PE Audit & fixes
  audit_reserve = (
      finish_margin
      if left is None
      else max(finish_margin, min(2700.0, left * 0.22))
  )
  answer = await solver.run_turns(solver_messages, reserve=audit_reserve)

  # Stage 2: Independent Adversarial PE Verifier (fresh conversation!)
  verifier_tools = list(READ_ONLY_CORE_TOOLS) + mcp_tools
  for round_idx in range(1, MAX_FIX_ROUNDS + 1):
    rem = session.time_left()
    if rem is not None and rem < VERIFIER_MIN_LEFT_SEC:
      await session.log(
          f"pe-verifier: skipping round {round_idx} ({int(rem)}s left)"
      )
      break
    await session.log(f"pe-verifier: starting independent audit round {round_idx}")
    verifier = LoopRunner(
        session,
        verifier_tools,
        mcp,
        read_only=True,
        finish_margin=finish_margin,
        record_final=False,
    )
    verdict = await verifier.run_turns(
        [
            {
                "role": "system",
                "content": PE_VERIFIER_SYSTEM.format(
                    workdir=session.workdir, mcp=mcp_prompt
                ),
            },
            {
                "role": "user",
                "content": (
                    f"ORIGINAL ENGINEERING TASK:\n{session.instruction}\n\n"
                    f"ENGINEER'S DELIVERABLE SUMMARY:\n{answer}\n\n"
                    "Audit every deliverable on disk, verify all hard"
                    " constraints (G=1), check optimization quality (O'), and"
                    " reply PASS or a numbered defect list."
                ),
            },
        ],
        reserve=max(finish_margin, (rem * 0.45) if rem else finish_margin),
    )
    cleaned = verdict.strip()
    await session.log(f"pe-verifier round {round_idx} verdict: {cleaned[:300]}")
    if re.fullmatch(r"PASS[.!]?", cleaned, re.IGNORECASE):
      break
    rem_after = session.time_left()
    if rem_after is not None and rem_after < finish_margin + 120:
      break
    solver_messages.append({
        "role": "user",
        "content": (
            f"Independent PE Review (Round {round_idx}) identified the"
            f" following defects:\n\n{cleaned}\n\nFix every defect cleanly"
            " (remember: keep scratch files in /tmp/pe_work/, re-run"
            " verify_deliverables, and re-verify hard constraints G=1), then"
            " provide your updated final engineering summary."
        ),
    })
    answer = await solver.run_turns(solver_messages, reserve=finish_margin)

  return answer or session.final_message


if __name__ == "__main__":
  taskbridge.run(solve)
