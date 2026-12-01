# Proof-Carrying Agent Work

**A technical disclosure of evidence-gated agent execution and spec-bound behaviour proofs — published as a public, dated record.**

- **Paper (PDF):** [paper/paper.pdf](paper/paper.pdf) · [HTML](paper/paper.html) · [Markdown source](paper/paper.md)
- **Deposit bundle:** `bundle.tar.gz` is attached to [release v1.2](../../releases/tag/v1.2); its OpenTimestamps proof is in `bundle.tar.gz.ots`
- **Manifest:** `MANIFEST.sha256` covers every file in the bundle; `BUNDLE.sha256` has the bundle's own SHA-256

## What this is

An agent's completion message is a claim, not evidence. This paper describes two implemented systems that make agent work checkable by a third party who trusts neither the agent nor its vendor:

- **KOAN** — a local-first, model-agnostic runtime where the model cannot report its own success. Any OpenAI-compatible provider (OpenCode, DeepSeek, a Claude gateway, or a local server) can drive it, with keys held locally. It requests a command by `argv`; the runtime executes it without a shell or pipes inside a bubblewrap sandbox, records the literal command, raw exit status, repository diff hash, changed-file set and edit-relative freshness, and refuses completion unless the work is observable, an eval passes on the same agent-spec hash, a code-graph impact gate is fresh, and no approval is unresolved. Every step is a BLAKE3 hash chain; code-intelligence context is bound in as hashed blobs; verification is offline and names the first altered event.
- **Agent Foundry** — a compiler and proof system for agent behaviour. A spec hash, every compiled artifact hash, the probe-set hash and the judge's identity and sampling policy are sealed with Ed25519 into a portable proof that verifies offline and gates promotion. Its ablation procedure deletes one spec unit at a time, re-runs probes, and reports paired per-probe deltas with a seeded cluster-bootstrap interval and a token report.

Hash chains, signatures, sandboxing, evaluation and ablation are prior art and are **not** claimed as such. Section 7 of the paper lists what is and is not claimed; the disclosure is the specific binding of these mechanisms into one verifiable unit (constructs C1–C7).

## Verify

```bash
sha256sum -c MANIFEST.sha256          # from a clean extraction of bundle.tar.gz
ots info bundle.tar.gz.ots            # timestamp attestations (pending → Bitcoin block)
```

The bundle contains the paper, `git archive` of both source repositories at the commits named in Appendix A, the manifest and the deposit metadata.

## Status

- Public technical disclosure, version 1.2, 1 December 2026. © 2026 Ayhem Kahri.
- Paper: CC BY 4.0. KOAN: AGPL-3.0-or-later. Agent Foundry: Apache-2.0.
- DOI: 10.5281/zenodo.24721210 (concept; v1.2 = 24727381)

## Cite

> A. Kahri, "Proof-Carrying Agent Work: Evidence-Gated Execution and Spec-Bound Behaviour Proofs," technical disclosure, v1.0, 1 December 2026.

See [CITATION.cff](CITATION.cff).
