# From drawing to delivered file

This is an engineering agent for [Physical Engineering's Last Exam](https://www.kaggle.com/competitions/physical-engineerings-last-exam). It solves a task in the evaluator’s workspace, then gives a second context a narrower assignment. Can a reader reconstruct each important claim from the package that will reach the grader?

The repository name comes from the first prototype. The active configuration in [submission.yaml](submission.yaml) selects Gemini 3.8 Flash with high reasoning. Both passes use the same model. A second context can catch a handoff error, but it can also share the solver’s mistaken assumptions.

## Spend the budget on a complete delivery

A single electrical takeoff in the initial evaluation took more than 190 model calls before its first review. Each turn sent the growing history again. The submitted profile gives the solver 28 acknowledged calls, the reader nine and a correction six. The last call of each phase is available for a summary. Time limits still take priority. Streams that fail before a complete reply can incur additional cost. The count is a planning limit, not a billing meter.

The solver is asked to batch related calculations in code and save a complete first version halfway through its turns. The reader has separate time and access to the actual files. A short task with 15 minutes or less and a brief prompt can take the direct path. To repeat the longer control, remove `PE_COST_PROFILE` from `submission.yaml` and restore `PE_MAX_FIX_ROUNDS` to `"2"` in a separate checkout. Keep artifacts from different runs apart.

## Try the two failure cases

With Python 3.12 and [uv](https://docs.astral.sh/uv/) installed, run this from the repository root.

```bash
uv run --no-project --python 3.12 --with-requirements requirements.txt python readback_test.py -v
```

[The test](readback_test.py) creates both examples in memory. It needs no account, benchmark files or model calls.

* **A drawing can render successfully and lose the identifier.** The two plates have identical geometry. Only the middle digit in PART 580 and PART 530 differs. On Linux without system fonts, the original renderer drew empty rectangles for both labels. Test the full image, a crop and a repeated render. The renderer now registers the fonts packaged with Matplotlib. Different pixels establish that the renderer can distinguish these labels. They cannot establish whether the model read them correctly.
* **A valid ZIP can contain the previous revision.** The same archive member and cell contain revision A in one delivery and B in the next. The reviewer requests that exact sheet and coordinate, a blank neighbor and a formula. The output separates saved literals, blanks and unverified formula results. Asking for another member must fail.

## How the handoff works

[serve.py](serve.py) handles model turns, tool access and time. [harness.py](harness.py) contains the solver, review and continuation instructions. [taskbridge.py](taskbridge.py) talks to the evaluator through its WebSocket protocol. [eng_tools.py](eng_tools.py) implements the drawing, calculation and file tools.

1. The solver receives the task and an initial file inventory. It can consult the supplied project tools, inspect drawings, run engineering calculations and produce the required deliverables.
2. The solver works with a temporary copy during local calculations. The transfer step checks what changed and rejects ambiguous file choices. A failed computation cannot publish its partial local output. A remote write whose reply is lost still needs reconciliation.
3. The reviewer starts a fresh conversation with the original task, inventory and solver’s conclusions. It can list and read files, inspect images and check deliverables. It has no command, write or application tools. A bounded workbook request targets a single file or ZIP member. The solver receives specific defects while time remains. Up to two review rounds can run.
4. The kit grades the submitted artifacts. A successful tool call or a reviewer’s approval alone earns no credit.

## Run with the official kit

Follow the setup and account instructions in the [evaluation guide](https://github.com/google-research/ple/blob/40357c967e22240509792623c54ffd4a61e044d3/eval/README.md). The example assumes this repository sits alongside the kit checkout. Run these commands inside the kit. The last command requests a model run and may incur provider charges.

```bash
uv run python -m kit validate ../pilot-pe-neon
uv run python eval/run.py ../pilot-pe-neon --tasks data-hall-device-takeoff
```

The [artifact format](https://github.com/google-research/ple/blob/40357c967e22240509792623c54ffd4a61e044d3/docs/artifacts.md) binds delivered files to their generating source. Keep the generated manifest intact. Record the model, harness revision, data revision, runtime and token counts for every comparison. The 29-task average counts missing tasks as zero.

Released under the [repository license](LICENSE).
