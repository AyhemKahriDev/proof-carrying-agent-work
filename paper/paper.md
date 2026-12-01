---
title: "Proof-Carrying Agent Work"
subtitle: "Evidence-Gated Execution and Spec-Bound Behaviour Proofs — a technical disclosure of the KOAN runtime and the Agent Foundry compiler"
author: "Ayhem Kahri (Independent researcher)"
date: "1 December 2026 · version 1.3"
lang: en-GB
---

::: {.statusbox}
**Document status.** Public technical disclosure. This document places the described methods on the public record under a permanent DOI, with a dated and verifiable artifact, so that authorship and the state of the work are unambiguous and can be cited, inspected and built upon. It describes both systems in enough detail for a competent engineer to reproduce them.

**Copyright and licence.** © 2026 Ayhem Kahri. Copyright remains with the author. The text is licensed under Creative Commons Attribution 4.0 International (CC BY 4.0). The described software is licensed separately: KOAN under AGPL-3.0-or-later; Agent Foundry under Apache-2.0.

**Provenance.** The source trees, this document and the accompanying manifest are hashed and timestamped with OpenTimestamps; the manifest and the timestamp proof ship with the deposit. Repository commits are listed in Appendix A.
:::

## Abstract

An agent's completion message is a claim, not evidence. The same is true of its logs, its dashboard and a benchmark score from last month. We describe two systems that make agent work checkable by a third party who trusts neither the agent nor its vendor. **KOAN** is a local-first, model-agnostic runtime in which the agent cannot report its own success: any OpenAI-compatible provider — a hosted API such as OpenCode, DeepSeek or a Claude gateway, or a local server — can drive it, with keys held on the machine, and the model emits a `finish` request carrying a command, the runtime executes that command inside an OS-level sandbox, records the literal argv, the raw exit status, the repository diff hash and the changed-file set, and refuses completion unless the command is unpiped, the work is observable, the test run postdates the last edit, an eval suite passes on the same agent-spec hash, and a code-graph impact gate is fresh. Every step is appended to a BLAKE3 hash chain; context retrieved from a replaceable code-intelligence backend is stored as blobs whose hashes are bound into the chain; verification is offline and names the first altered event. **Agent Foundry** is a compiler and proof system for agent behaviour: it normalises an agent specification to one content hash, compiles it to several runtime targets while naming what each target cannot express, seals a proof bundle that binds spec hash, every artifact hash, the probe set, the judge identity and sampling policy, and the run summary under an Ed25519 signature, and verifies that bundle offline. It adds *ablation attribution*: each spec unit is deleted in isolation, probes are re-run, and paired per-probe deltas are summarised with a seeded cluster-bootstrap interval, so a behaviour claim names the line that carries it. Neither hash chains, signatures, sandboxes, evaluation nor ablation are new. The disclosure is their specific binding into one verifiable unit, and the procedures that make "done" and "this agent behaves like that" checkable without trust.

## 1. Introduction

Agents now attempt real work: they edit repositories, run tests, call tools and report back. The remaining bottleneck is not capability but credibility. A completion message can be wrong, guessed, or about a different task. Logs can be edited, truncated, or never written; a vendor's dashboard is the vendor's story. Public benchmarks do not prove that *this* run on *this* task did the job, and an eval from last week's prompt measures a different agent. The practical result is that the operator re-checks everything, which erases most of the value of delegation.

This document discloses two working systems built around one thesis: **trust is a property of the record, not a feeling about the model**. If the record is tamper-evident, replayable offline and causally tied to the work, then "done" becomes checkable by anyone, later, without trusting the agent, the provider, or the machine that produced it.

The contributions disclosed here are:

- **C1 — Runtime-executed evidence.** A completion protocol in which the model requests a command by argv, the runtime executes it without a shell and without pipes inside a kernel-enforced sandbox, and the verdict is computed from the raw exit status, an observable workspace diff and the freshness of the run relative to the last edit.
- **C2 — Multi-gate completion.** Completion requires, conjunctively: evidence (C1), a passing eval for the same agent-spec hash, a fresh code-graph impact gate below a risk threshold, and no unresolved approval. Any unavailable, stale or unreadable input produces a *gap*, a first-class negative record, never a pass.
- **C3 — Context as evidence.** Every code-intelligence query that informed the model is recorded as a trace event carrying the query tool, argument hash, result hash, graph revision, freshness and the hash of a stored response blob; verification recomputes the blob hash, so a run whose context was altered fails.
- **C4 — Durable approval objects.** Approval requests are files with an id, exact command, reason, touched paths and a deadline; any surface may decide once; the decision and decider enter the chain; expiry denies.
- **C5 — Spec-bound proof bundles.** A single JSON document binds the agent-spec hash, the hash of every compiled artifact, the probe-set hash, the judge's prompt hash, model, temperature and sampling policy, the harness version and the run summary, then signs the canonical form with Ed25519. Promotion refuses a proof that does not verify, does not match the spec being promoted, did not pass, or came from a stub provider.
- **C6 — Ablation attribution.** A procedure that deletes one spec unit at a time (section, sentence or line), re-runs the probe suite, computes paired per-probe deltas, and reports a seeded cluster-bootstrap 95% interval per unit, classifying it as load-bearing, inert, helpful-to-remove or inconclusive; a pruning step writes a copy and refuses to delete required sections.
- **C7 — Measured compilation.** A procedure that extracts the effective prompt each target runtime would actually see, runs the same probes against each, and reports both behavioural divergence and a named list of fields the target cannot express.

Section 7 states precisely what is *not* claimed. The hash chain, offline verification, signatures, sandboxing, eval-gated CI, LLM-as-judge and ablation all have prior art; the disclosure is the binding and the procedures above.

## 2. Requirements

The design is derived from seven requirements, each tied to an observed failure mode.

**R1 — The runtime, not the model, produces the evidence.** Models narrate success; the narration is the thing under suspicion. Only the process that owns the sandbox can attest to what ran.

**R2 — Evidence must be observable and fresh.** `exit 0` is necessary but not sufficient: a pipe can mask a failure, and an empty run can exit 0. Evidence must include the literal command, the raw exit status, a diff hash, a changed-file set, and a test run that postdates the last edit.

**R3 — The record must be tamper-evident and verifiable offline.** A record that can be edited after the fact proves nothing, and a verifier that trusts the vendor only moves the trust problem. Verification must require neither network nor account.

**R4 — Evaluation must bind to the same agent version.** Evidence shows a command ran, not that the agent is still good. An eval is meaningful only against the exact spec hash that produced the artifact.

**R5 — Approvals must be durable objects.** An ephemeral terminal `y/n` cannot be audited, delegated or defended, and a timeout that allows turns a gate into a suggestion.

**R6 — Behaviour claims must be attributable.** "The score moved" is not knowledge. A claim about behaviour should name the specification unit that causes it, measured by removal rather than correlation.

**R7 — Compilation must be honest.** When a target format cannot express a policy, the artifact must say so; silent loss is worse than a visible gap.

## 3. KOAN: evidence-gated execution

KOAN is a Rust workspace with a local ledger surface. Its implemented objects are: an append-only trace, an evidence runner, a sandbox wrapper, an approval store, an eval gate, a code-intelligence abstraction (`Brain`) with provenance recording, and an impact gate. The runtime is local-first in its record, not in its model: runs, keys, traces and data stay on the machine, and no account or telemetry is required, while the agent may be driven by any OpenAI-compatible provider — a hosted API (OpenCode, DeepSeek, a Claude gateway) or a local server — selected by base URL and key from the environment. The provider is data, not architecture: swapping it changes no event kind, no gate and no verification step, because the runtime, not the model, computes the evidence.

### 3.1 Trace format

A run directory contains `trace.jsonl`, one JSON object per line, and a `context/` directory for blobs. An event has six fields:

| field | type | meaning |
|---|---|---|
| `seq` | integer | zero-based position in the chain |
| `at` | string | RFC 3339 timestamp, UTC |
| `kind` | string | event type, e.g. `run.started`, `tool.call`, `context.query`, `run.finished` |
| `payload` | object | event-specific body |
| `prev` | string | hash of the previous event, or 64 zeroes for the genesis event |
| `hash` | string | BLAKE3 over the canonical JSON of `{seq, at, kind, payload, prev}` |

Canonical JSON is serialised with object keys sorted and no insignificant whitespace, so a hash depends on content rather than insertion order or formatting. The hash is computed without the `hash` field itself; `prev` links each event to its predecessor.

Append is the only write. The runtime opens the file in append mode, writes one line, and calls `fsync` before returning, so a crash cannot silently reorder events. Verification is a single pass:

1. Start with `prev = 0^64` and `expected = 0`.
2. For each event in file order: require `seq == expected`; require `prev` equals the running hash; recompute `hash` over the five fields and compare.
3. Stop at the first failure and report its kind and sequence number: a sequence gap, a broken link, or a hash mismatch (an edited event).
4. Return the number of verified events.

Because the chain is per-run rather than global, verification needs no service, no Merkle log and no network. A run directory is self-contained: `trace.jsonl` plus its blobs is the unit of truth. This is a chain, not a transparency log; Section 5 states the difference and its consequences.

### 3.2 Context provenance

Code intelligence is queried through a `Brain` interface with five query kinds: explore context, search symbols, relations (callers/callees), call chains and change impact. Every answer carries the tool name, the exact arguments, the result, an argument hash, a result hash, a graph revision and a freshness label.

For each query the runtime writes `context/NNNN.json` containing `{tool, args, result}` and appends a `context.query` event with `{tool, args_hash, result_hash, blob, blob_hash, graph_revision, freshness}`. The blob hash is BLAKE3 over the exact bytes written. Run verification walks the chain a second time: for every `context.query` event it reads the referenced blob, recomputes its hash and compares. Editing a context blob therefore fails verification at that blob, even though the trace itself is untouched. The consequence is that a verdict about code is checkable against the exact context the model was shown, not a reconstruction.

The interface is deliberately narrow: no vendor type, tool name or schema enters the core, the trace or the surface. A different backend changes the adapter, not the record. A test asserts that a fake brain and the real brain produce the same event kinds, with only the tool and revision payload values differing.

### 3.3 Evidence

Before a tool command runs, the runtime snapshots the workspace:

- `head`: `git rev-parse HEAD`;
- `diff_hash`: BLAKE3 over the bytes of `git diff HEAD` followed by the contents of every untracked, non-ignored file;
- `files`: the sorted, de-duplicated set of changed and untracked paths.

Runtime bookkeeping directories (`runs/`, `target/`, `.gortex/`, `.serena/`, `.koan-tmp/`) are excluded so that the record cannot change the measurement.

The model finishes a task by calling `finish { argv, claim }`. The runtime, not the model, then executes `argv`. Three forms are refused before execution: an empty argv, a shell interpreter as `argv[0]` (`sh`, `bash`, `zsh`, `fish`, `dash`, `ksh`), and any argument containing `|`. The refusal is itself recorded. Refusing the shell removes the pipe-masking failure at its root: there is no pipe through which a failing test can exit 0.

Execution is wrapped by `bubblewrap`: the host filesystem is mounted read-only at `/`, the workspace is mounted read-write at its own path, `/dev` and `/proc` are provided, all namespaces are unshared, the process dies with its parent, and the working directory is the workspace. In offline mode the network namespace is removed as well. If `bubblewrap` is absent the runtime fails closed rather than running unconfined. Scratch space is a workspace-local directory exposed through `TMPDIR`, `TMP` and `TEMP`, so a workspace under `/tmp` is not shadowed by a mount.

The recorded `CommandRun` contains: the literal argv; the raw exit code; stdout and stderr with their hashes; start and finish timestamps; the before and after snapshots; whether the diff hash changed; and the timestamp of the last edit. The verdict is computed by rule, in this order:

1. no command → gap;
2. shell interpreter → gap;
3. any argument containing a pipe → gap;
4. non-zero exit → gap (named by exit code);
5. no change in diff hash → `no-observable-change` gap;
6. no recorded edit → gap;
7. the command finished before the last edit → gap (stale evidence).

A pass therefore requires a real, unpiped command that exited 0, changed observable state, and ran after the last edit to the files it covers. The model cannot supply any of these values; it supplies only the command and its claim.

### 3.4 The eval gate

Evidence alone is not enough. Growth is gated by an eval suite scored deterministically against the *same agent spec*: a hash over the model, prompt, tool set and configuration. The gate opens only when evidence exists and an eval for that exact spec hash passes. An eval run against a previous spec is stale and keeps the gate shut, because it measures a different agent. The verdict object distinguishes pass, warn and fail, and the ledger counts a verified session once.

### 3.5 Approvals

An approval is a JSON object with `id`, `run_id`, `command`, `reason`, `touches`, `created_at`, `deadline_at` and an optional `decision {approved, by, at, reason}`. Requests are created with a TTL. Any surface or process may decide a request, but only once: a second decision is an error. The decision is appended to the chain with the decider's identity. `resolve_expired` denies an undecided request whose deadline has passed, recording `by: "timeout"` and the reason. The gate therefore fails closed in both directions: no decision is not consent, and an expired request is a denial.

### 3.6 The impact gate

Before a pass is recorded, the runtime asks the code graph for the blast radius of the changed files (at most ten per check). The report is parsed for a risk class (`LOW`, `MEDIUM`, `HIGH`, `CRITICAL`), direct and total affected counts, and completeness flags (`complete`, `truncated`, `lower_bound`). The freshness label returned with the answer becomes a stale flag.

The gate is fail-closed: a stale graph is a gap; an unreadable report is a gap; `HIGH` is a gap; `CRITICAL` is a gap. `MEDIUM` passes but is marked incomplete. The gate is deliberately conservative for its first ten runs — warn mode — so that the parser can be observed against real reports before it is allowed to block work. Enforcement follows.

### 3.7 Ledger semantics

The ledger is the home surface: every run has a face — prompt, steps, evidence, verdict, cost, spec and chain status. A verified run is a *ring*; an unverified run is a *gap* with a reason, displayed in the same list. A fresh install shows zero rings and no demo data. The asymmetry is the point: a system that displays only successes is a marketing surface, and the absence of proof is the most important thing to see.

## 4. Agent Foundry: spec-bound behaviour proofs

Agent Foundry is a dependency-free Node.js application and CLI. It authors or imports a versioned agent specification, compiles it to several runtime formats, evaluates behaviour with probes, attributes behaviour to spec units by ablation, and seals the result as a portable proof.

### 4.1 Specification and hash

A spec has a manifest (`name`, `title`, `version`), soul sections (`identity`, `voice`, `boundaries`, `backstory`, plus named extras), behaviour declarations (tools), a brain and memory policy, and an eval block containing probes with ids, kinds and weights. Loading normalises the spec and computes a content hash over the canonical form; that `specHash` is stamped into every compiled artifact, and every render is deterministic — no timestamps, no environment-dependent fields.

### 4.2 Compilation and honest loss

The compiler emits multiple targets from one spec: a Hermes preset, a Letta `.af`, a character card v2, a plain system prompt, `AGENTS.md` and `SKILL.md`. Each target has different expressive power. Rather than pretending otherwise, each render returns notes naming what it could not express (for example, tools declared but not enforced, empty memory blocks, or a boundary policy that survives only as post-history instructions). The notes participate in the artifact hash, so a change in what was lost changes the proof.

### 4.3 Proof bundles

A proof is one JSON document. Its fields are:

| field | content |
|---|---|
| `format`, `formatVersion` | `foundry-proof`, `1` |
| `agent` | name, title, version |
| `specHash` | content hash of the normalised spec |
| `artifacts` | map from target name to SHA-256 over canonical `{files, notes}` |
| `probes` | hash of the probe array and its count |
| `judge` | judge version, judge prompt hash, model, temperature, sampling policy |
| `harness` | version and commit of the producing harness |
| `run` | run id, run hash, timestamps, mode, verdict, repeats, model, judge model, scores and per-probe summaries |
| `createdAt` | ISO timestamp |
| `proofHash` | SHA-256 over the canonical unsigned body |
| `signature` | `{alg: "ed25519", publicKey, value}`, or `null` for a hash-only proof |

Sealing computes the proof hash over the body without `proofHash` and `signature`, canonicalises the same body, signs it with Ed25519, and embeds the SPKI public key in DER/base64. The body includes the run's own hash, so a summary cannot be re-used for a different run without detection.

Verification is offline and reports each check separately. Without the spec it checks format, version, proof hash, that the judge prompt hash is a 64-hex digest, that the verdict is one of pass/fail/insufficient, that a run hash is present, and the signature. With the spec it additionally recomputes the spec hash, every artifact hash (reporting which targets differ), and the probe-set hash. A signature is optional by default and mandatory on request. The verifier is covered by a test that blocks network syscalls.

Promotion is the gate: a revision may be promoted only by a proof that verifies against the spec, whose `specHash` matches the spec being promoted, whose run verdict is `pass`, and whose run mode is not `stub`. Bundles carry the proof and re-verify it on import, so evidence travels with the artifact.

### 4.4 Ablation attribution

Given a spec and a probe suite, attribution answers a narrower question than evaluation: *which words made the score move?*

1. Enumerate removable units in document order — sections, or sentences, or non-empty lines.
2. Run the probe suite on the unmodified spec to obtain a baseline per probe.
3. For each unit: produce a copy of the spec with that unit removed, re-run the same probes, and compute the per-probe delta (ablated minus baseline), paired by probe id.
4. Summarise the deltas with a cluster bootstrap: resample probes with replacement, weight each draw by the probe's weight, average, and repeat 2,000 times by default using a seeded PRNG; report the 2.5th and 97.5th percentiles as a 95% interval.
5. Classify with a noise floor (default 0.10): *load-bearing* when the mean drop exceeds the floor and the interval lies below zero; *helpful-to-remove* when the mean gain exceeds the floor and the interval lies above zero; *inert* when the whole interval lies inside the floor; otherwise *inconclusive*.
6. Estimate token weight as characters divided by four, and label it an estimate rather than a measurement.
7. Refuse plans whose predicted number of model calls, `(1 + units) × probes × runs × 2`, exceeds a budget (default 400), naming the ways to narrow the plan.
8. Write a plan with a stable `planHash` bound to the spec hash. Applying the plan is a separate step: it removes only inert or helpful-to-remove units, refuses to touch the required `identity` and `voice` sections, writes a pruned copy, and never mutates the source.

The output is a table a human can act on: each unit, its token weight, its delta, its interval and its verdict, plus totals for inert and load-bearing tokens. The classification is a decision rule, not a significance test; the interval is reported so the reader can see the noise.

### 4.5 Target equivalence

`matrix` extracts the effective system prompt each target runtime would actually receive, runs the same probes against each extracted prompt, and reports per-target overall and per-kind scores alongside a named list of fields the target dropped. This turns "compiler" from a claim into a measurement: a deliberately lossy card diverges on boundary probes and the report names the missing field.

### 4.6 Memory conformance

`BRAIN.yaml` declares working-memory budget, recall strategy and top-k, consolidation trigger, contradiction policy (`surface`, `prefer-newest`, `prefer-soul`, `ask`) and retention. `conform` runs scripted multi-turn scenarios against a reference store that implements the contract, with a fake clock, and checks recall, forgetting, contradiction handling, consolidation and retention. Flipping the contradiction policy makes the corresponding scenario fail with the conflicting pair printed. The compiled `.af` carries a read-only `memory_policy` block whose limits derive from the declared budget, so memory policy is no longer prose in a prompt.

### 4.7 CI and badge

`ci` compares a run against a baseline proof, exits non-zero on a failing verdict or a regression beyond the noise floor, and emits JUnit and SARIF. `badge` renders green only when the verifier passes; a tampered, failing or stub proof renders red or grey and exits 1. The badge is therefore a view of the proof, not a claim beside it.

## 5. Threat model

The adversary is an operator, a model, a compromised runtime, or a third party who can edit files after the fact. The properties below are the ones the implementation tests.

| Adversary action | Detection | Residual risk |
|---|---|---|
| Edit an event in the trace | hash mismatch at that `seq` | none within the chain; a rewritten whole chain requires re-signing or re-timestamping |
| Delete an event | sequence gap at the missing index | none within the chain |
| Edit a stored context blob | blob hash mismatch at its event | none within the run |
| Report a test result without running it | the runtime executes the argv; the model cannot write the record | a dishonest runtime build is out of scope |
| Pipe tests through `head`/`tail` | pipes and shells refused before execution | a wrapper binary that itself pipes is not detected |
| Claim success on an empty run | diff hash unchanged → gap | none |
| Run tests before the last edit | finish-before-edit → gap | clock manipulation by the host is out of scope |
| Swap an artifact after the proof | artifact hash mismatch, target named | a signer who signs the swapped artifact is out of scope |
| Replay an old proof for a new spec | spec hash mismatch | none |
| Promote from a stub run | mode `stub` refused | none |
| Let an approval expire | expired request is denied by `timeout` | none |
| Use a stale code graph | freshness label → gap | a backend that lies about freshness is out of scope |
| Tamper with the badge | badge recomputes verification; red/grey, exit 1 | a forged badge image is outside the protocol |

The limits are as important as the properties. A signature proves who sealed a claim, not that the claim is true. Hashes bind bytes, not meaning: a proof says "this spec, compiled to these bytes, scored this under this judge", not "this agent is good". The judge is a measurement instrument with its own drift, which is why its prompt hash, model, temperature and sampling policy are inside the signed body — re-judging is a new proof, never an overwrite. The sandbox depends on the kernel and on `bubblewrap` being present; absence fails closed but removes the ability to run evidence at all. The chain is per-run and local: it detects edits to a run, not deletion of an entire run, which is why deposit-level timestamping (Appendix A) and external publication matter.

## 6. Verification protocol

A third party needs no software from the vendor to check the two artifact types.

**A KOAN run directory.** Verify the chain in one pass: sequence, linkage, recomputed hashes; report the first divergence. Then, for every `context.query` event, read the named blob and compare its BLAKE3 digest to `blob_hash`. Finally inspect the evidence record: the argv contains no shell and no `|`; the exit code is 0; `after.diff_hash` differs from `base.diff_hash`; `finished_at` is later than `last_edit_at`; the eval result names the same spec hash as the run; the impact report is fresh and below the threshold. Each condition maps to a field, and any failure maps to a named gap reason.

**A Foundry proof.** Recompute the canonical body without `proofHash` and `signature`; compare SHA-256 to `proofHash`; verify the Ed25519 signature over the same canonical bytes with the embedded key. If the spec is available, recompute the spec hash, every artifact hash and the probe hash. Check that the verdict is `pass`. No network call and no account are involved.

Both procedures are deterministic and can be reimplemented from this document and the published source. That is the point of publishing the formats rather than only the tools.

## 7. Relationship to prior art

**Hash chains and transparency.** Hash-linked records and Merkle authentication paths are long established [1]; Certificate Transparency applies a public append-only log to certificates [2], and RFC 9162 supersedes its protocol. KOAN uses the simplest member of this family — a per-run chain with no log server — and does not claim novelty for it. The difference from a transparency log is deliberate: a local chain proves integrity of a record to its holder, not global consistency or inclusion to the world; external timestamping of the deposit supplies the missing "existed at time T" property.

**Supply-chain provenance.** in-toto binds a supply chain's steps to signed link metadata [3]; SLSA defines provenance levels for build artifacts [4]; Sigstore makes signing and transparency accessible to open-source projects [5]; reproducible builds establish that a binary corresponds to its source [6]. Agent Foundry shares their stance — evidence binds to bytes — but targets a different object: an agent's *behaviour specification* and the probe-measured behaviour of its compiled artifacts, rather than a build pipeline's inputs and outputs. The proof bundle's field set (spec hash, per-target artifact hashes, probe hash, judge identity and sampling policy) is the specific adaptation.

**Canonicalisation and signatures.** Sorted-key canonical JSON with a detached signature is a standard construction; RFC 8785 defines a stricter scheme [7], and this implementation uses sorted-key serialisation rather than claiming JCS conformance. Ed25519 [8] and BLAKE3 [9] are used as published primitives, not modified.

**Agent evaluation.** Agent benchmarks measure capability across tasks [11][12][13], and cost-aware evaluation argues for reporting cost alongside accuracy and for reproducible protocols [10]. LLM-as-judge is known to be usable but biased, and must be calibrated and its prompt and model fixed [14]. Foundry's contribution is not a new benchmark but the binding of a probe set and a judge identity to the exact spec hash, and the refusal to promote without that binding. The judge-drift failure mode is treated as a first-class part of the evidence rather than an operational detail.

**Prompt compilation and optimisation.** DSPy compiles declarative pipelines and optimises prompts against metrics [15]; TextGrad backpropagates textual feedback through compound systems [16]. Both optimise. Foundry's ablation procedure is diagnostic rather than optimising: it estimates which units of an existing specification are load-bearing for a fixed probe set, with an interval, and produces a removable-token report. Ablation itself is a standard experimental method; the disclosure is its application to agent-spec units with paired per-probe deltas, a cluster bootstrap over probes, a call-budget gate and a plan hash bound to the spec.

**Sandboxing.** `bubblewrap` [19] and Landlock [18] are existing kernel-level mechanisms. KOAN's use of them is engineering, not novelty: the contribution is that evidence execution is wrapped by the same confinement as the agent, and that absence of the sandbox fails closed.

**What is believed to be new here.** No claim is made to hash chains, offline verification, digital signatures, sandboxing, eval-gated CI, LLM-as-judge, or ablation as such. The disclosed constructs are: (i) a completion gate in which the runtime executes a model-requested argv under confinement and derives the verdict from raw exit status, diff hash, changed-file set and edit-relative freshness; (ii) the conjunction of that evidence with an eval on the same spec hash and a fresh impact gate, where every missing input becomes a recorded gap; (iii) context blobs bound into the chain with revision and freshness; (iv) a proof bundle binding spec hash, per-target artifact hashes, probe hash, judge identity and sampling policy, and run hash under one signature, with proof-gated promotion; (v) ablation attribution over spec units with paired per-probe deltas, seeded cluster-bootstrap intervals, a token report and a budget gate; and (vi) the equivalence matrix that measures effective prompts per target and names structural losses.

## 8. Limitations and open problems

- **Semantics are not proven.** A proof binds bytes and scores. It cannot show that the probe set measures what the operator cares about.
- **Judge dependence.** Scores inherit the judge's biases; the recorded judge identity makes drift detectable but not impossible.
- **Small samples.** Intervals over a handful of probes are wide; the classification floor is a policy, not a statistical guarantee. Correlated probes are resampled at the probe level, which is the conservative choice available without a hierarchical model.
- **Sandbox dependence.** Evidence execution requires `bubblewrap`; the implementation refuses to run unconfined, which is safe but reduces portability.
- **Local chains.** Deleting a whole run is invisible to the chain; external timestamping and publication are required for existence proofs.
- **Key management.** Ed25519 keys are generated locally; key custody, rotation and revocation are deployment concerns not solved here.
- **Deterministic replay.** Verification proves integrity, not that re-execution would reproduce the run; model nondeterminism makes true replay a separate problem.
- **Standardisation.** The trace and proof formats are versioned but not standardised; a conformance suite and an independent implementation do not yet exist.

## 9. Conclusion

Two systems, one thesis. KOAN makes the runtime, not the model, the author of the evidence, and refuses to call unproven work finished. Agent Foundry makes an agent's behaviour a claim about bytes, attributable to the lines that cause it, and portable as a proof that verifies offline. Neither the primitives nor the idea of evidence is new; what is disclosed here is a specific, implemented binding that turns "done" and "this agent behaves like that" into statements a stranger can check.

## Appendix A. Reproducibility

The disclosure bundle contains this document, a SHA-256 manifest, source archives produced by `git archive` from the commits below, and an OpenTimestamps proof over the bundle.

| item | value |
|---|---|
| KOAN repository | `github.com/AyhemKahriDev/koan-source` (private at deposit time), AGPL-3.0-or-later |
| KOAN commit | `b104f013df0c1073197626ac687917caaaf52907` (2026-12-01) |
| KOAN test run | `cargo test`: 42 tests, 41 passed, 1 ignored, 0 failed (2026-12-01) |
| Agent Foundry repository | `github.com/AyhemKahriDev/agent-foundry` (private at deposit time), Apache-2.0 |
| Agent Foundry commit | `7c7a57bc7f549de6929ddfd12e1903425d2e3ec6` (2026-11-30) |
| Agent Foundry test run | `node --test`: 220 tests, 217 passed, 3 skipped, 0 failed, 5.1 s (2026-12-01) |

Commands used to produce the evidence:

```
git -C koan archive --format=tar.gz HEAD > koan-source-<commit>.tar.gz
git -C agent-foundry archive --format=tar.gz HEAD > agent-foundry-<commit>.tar.gz
sha256sum paper.md paper.html paper.pdf *.tar.gz > MANIFEST.sha256
ots stamp bundle.tar.gz
```

The OpenTimestamps proof anchors the bundle hash in Bitcoin; the `.ots` file is upgraded once the attestation confirms. Until confirmation, the proof is pending; the hash in the manifest is the authoritative value.

## Appendix B. Minimal formats

A trace event, in order of fields:

```json
{"seq":0,"at":"2026-12-01T10:00:00Z","kind":"run.started",
 "payload":{"task":"..."},"prev":"0000...0000","hash":"<blake3 hex>"}
```

A proof skeleton:

```json
{"format":"foundry-proof","formatVersion":1,
 "agent":{"name":"scout","title":"Scout","version":"0.3.0"},
 "specHash":"<sha256 hex>",
 "artifacts":{"hermes-preset":"<sha256 hex>","letta-af":"<sha256 hex>"},
 "probes":{"hash":"<sha256 hex>","count":7},
 "judge":{"version":"...","promptHash":"<sha256 hex>","model":"...","temperature":0,"sampling":"n=3"},
 "harness":{"version":"0.4.0","commit":"..."},
 "run":{"runId":"...","runHash":"<sha256 hex>","verdict":"pass","mode":"live", "...":"..."},
 "createdAt":"2026-12-01T10:00:00Z",
 "proofHash":"<sha256 hex>",
 "signature":{"alg":"ed25519","publicKey":"<spki der base64>","value":"<base64>"}}
```

## Appendix C. Disclosure statement

This document is a public technical disclosure dated 1 December 2026, published under CC BY 4.0. It may be cited as:

> A. Kahri, "Proof-Carrying Agent Work: Evidence-Gated Execution and Spec-Bound Behaviour Proofs," technical disclosure, v1.3, 1 December 2026.

The author holds copyright in the text and in the described implementations. The canonical version is the deposited bundle; its hash and timestamp are recorded in `MANIFEST.sha256` and the accompanying `.ots` proof.

## Declarations

**Funding.** This work received no external funding.

**Conflict of interest.** The author declares no competing financial or non-financial interests.

**Author contributions.** Sole author: conceptualisation, system design and implementation, evaluation, analysis, and writing.

**Data availability.** The paper, the exact source trees at the named commits, the SHA-256 manifest, the proof bundle and the OpenTimestamps proof are deposited at DOI 10.5281/zenodo.24721210 and mirrored at `github.com/AyhemKahriDev/proof-carrying-agent-work`. The Agent Foundry demo, its committed proof and the browser verifier are at `github.com/AyhemKahriDev/agent-foundry`.

**AI assistance.** The author used an AI assistant for drafting and editing. The author reviewed every technical claim, ran the evaluations and takes full responsibility for the content.

## References

[1] R. C. Merkle. A digital signature based on a conventional encryption function. *CRYPTO '87*, LNCS 293, 1987. doi:10.1007/3-540-48184-2_32.

[2] B. Laurie, A. Langley, E. Kasper. Certificate Transparency. RFC 6962, IETF, June 2013. (Obsoleted by RFC 9162, 2021.)

[3] S. Torres-Arias, H. Afzali, T. K. Kuppusamy, R. Curtmola, J. Cappos. in-toto: Providing farm-to-table guarantees for bits and bytes. *28th USENIX Security Symposium*, 2019.

[4] Open Source Security Foundation. Supply-chain Levels for Software Artifacts (SLSA), v1.0. https://slsa.dev/spec/v1.0/, 2023.

[5] Z. Newman, J. S. Meyers, S. Torres-Arias. Sigstore: Software signing for everybody. *ACM CCS 2022*. doi:10.1145/3548606.3560596.

[6] C. Lamb, S. Zacchiroli. Reproducible builds: Increasing the integrity of software supply chains. *IEEE Software*, 2021. doi:10.1109/MS.2021.3073045. arXiv:2104.06020.

[7] A. Rundgren, B. Jordan, S. Erdtman. JSON Canonicalization Scheme (JCS). RFC 8785, IETF, June 2020.

[8] D. J. Bernstein, N. Duif, T. Lange, P. Schwabe, B.-Y. Yang. High-speed high-security signatures. *Journal of Cryptographic Engineering* 2(2), 2012.

[9] J. O'Connor, J.-P. Aumasson, S. Neves, Z. Wilcox-O'Hearn. BLAKE3: one function, fast everywhere. https://blake3.io, 2020.

[10] S. Kapoor, B. Stroebl, Z. S. Siegel, N. Nadgir, A. Narayanan. AI agents that matter. arXiv:2407.01502, 2024.

[11] X. Liu et al. AgentBench: Evaluating LLMs as agents. arXiv:2308.03688, 2023.

[12] G. Mialon et al. GAIA: a benchmark for general AI assistants. arXiv:2311.12983, 2023.

[13] C. E. Jimenez et al. SWE-bench: Can language models resolve real-world GitHub issues? arXiv:2310.06770, ICLR 2024.

[14] L. Zheng et al. Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. arXiv:2306.05685, 2023.

[15] O. Khattab et al. DSPy: Compiling declarative language model calls into self-improving pipelines. arXiv:2310.03714, 2023.

[16] M. Yuksekgonul et al. TextGrad: Automatic "differentiation" via text. arXiv:2406.07496, 2024.

[17] B. Efron. Bootstrap methods: Another look at the jackknife. *The Annals of Statistics* 7(1):1–26, 1979. doi:10.1214/aos/1176344552.

[18] Linux kernel documentation. Landlock: unprivileged access control. https://docs.kernel.org/userspace-api/landlock.html.

[19] containers/bubblewrap. https://github.com/containers/bubblewrap.

[20] Anthropic. claude-code issue #104504: "[MODEL] 'Tests pass' reported from a stale or piped run (measured across 150 sessions)". https://github.com/anthropics/claude-code/issues/104504, opened 2026-10-23.
