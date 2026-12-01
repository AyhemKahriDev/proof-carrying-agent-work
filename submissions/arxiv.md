# arXiv submission sheet

Status: **prepared, not submitted.** arXiv is free but gated: a first-time submitter needs an endorsement, and every submission passes moderation as a "topical and refereeable scientific contribution". This document is a technical disclosure without experimental results, so acceptance is plausible (cs.SE publishes system descriptions) but not guaranteed. Treat arXiv as optional reach, not as the prior-art step.

## Metadata

- **Title:** Proof-Carrying Agent Work: Evidence-Gated Execution and Spec-Bound Behaviour Proofs
- **Authors:** Ayhem Kahri
- **Primary category:** cs.SE (Software Engineering)
- **Cross-list:** cs.CR (Cryptography and Security)
- **License:** CC BY 4.0 (irrevocable on arXiv)
- **Comments:** 13 pages; technical disclosure of the KOAN runtime and the Agent Foundry compiler. Source trees, hash manifest and OpenTimestamps proof are in the deposit (DOI to be added).
- **File to upload:** `paper/paper.pdf` (PDF-only submission is accepted; LaTeX source is preferred but this document was typeset from Markdown/HTML, so PDF is the honest format)

## Abstract (for the arXiv metadata field)

An agent's completion message is a claim, not evidence, and so are its logs, its dashboard and last month's benchmark score. We describe two implemented systems that make agent work checkable by a third party who trusts neither the agent nor its vendor. KOAN is a local-first, model-agnostic runtime in which the model cannot report its own success: any OpenAI-compatible provider (OpenCode, DeepSeek, a Claude gateway, or a local server) can drive it, with keys held locally; it requests a command by argv, the runtime executes it without a shell or pipes inside a kernel-enforced sandbox, and records the literal command, raw exit status, repository diff hash, changed-file set and edit-relative freshness. Completion is refused unless that evidence exists, an eval passes on the same agent-spec hash, a code-graph impact gate is fresh, and no approval is unresolved. Every step is appended to a BLAKE3 hash chain; code-intelligence context is bound in as hashed blobs; verification is offline and names the first altered event. Agent Foundry binds behaviour to bytes: a spec hash, the hash of every compiled target, the probe-set hash and the judge's identity and sampling policy are sealed with Ed25519 into a portable proof that verifies offline and gates promotion. Its ablation procedure deletes one spec unit at a time, re-runs probes, and reports paired per-probe deltas with a seeded cluster-bootstrap interval and a token report. Hash chains, signatures, sandboxing, evaluation and ablation are prior art and are not claimed as such; the contribution is their specific binding into one verifiable unit, disclosed in reproducible detail as a defensive publication.

## Endorsement

1. Register at arxiv.org (institutional email speeds this up; you have none on record, so expect personal endorsement).
2. Start a new submission and choose cs.SE; arXiv emails an endorsement request containing a six-character code.
3. Send the code to an established arXiv author in software engineering or security whom you know personally. Do not mass-email endorsers.
4. Template request:

> Subject: Endorsement request for arXiv cs.SE submission
>
> Hi [name],
>
> I have written a technical disclosure on evidence-gated AI agent runtimes and spec-bound behaviour proofs (13 pages, no experimental claims; it documents two implemented systems and their verification protocols). I am a first-time arXiv submitter and need an endorsement for cs.SE. Would you be willing to endorse me? My endorsement code is [CODE], and I can send the PDF first if that helps.
>
> Thanks,
> Ayhem

No endorsement, no submission. This is the only hard gate.
