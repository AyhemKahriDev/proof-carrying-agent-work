# TDCommons submission sheet

Technical Disclosure Commons (tdcommons.org) is the venue built for this exact purpose: free defensive publications, auto-dated on upload, indexed by Google Patents so examiners find them. Operated by bepress for Google. Free to publish and free to search.

Status: **submitted 2026-12-01 with paper v1.0**, article id **15036**, status **under review** (My Account dashboard). Confirmation captured at `submissions/tdcommons-confirmation.{html,txt}`; the uploaded file's download link is `https://www.tdcommons.org/cgi/viewcontent.cgi?article=15036&context=dpubs_series`. Awaiting posting (typically within one business day); public URL still 404 until then.

**Correction (v1.1).** Paper v1.1 adds the model-agnostic provider statement (OpenCode, DeepSeek, a Claude gateway, or a local server; keys local) — DOI `10.5281/zenodo.24722932`. TDCommons holds the v1.0 PDF. Ask `dc_support@elsevier.com` to replace the file for article 15036 with the v1.1 PDF, or add a note on the posted record once it appears.

## Fields

- **Title:** Proof-Carrying Agent Work: Evidence-Gated Execution and Spec-Bound Behaviour Proofs
- **Inventor / author:** Ayhem Kahri
- **Email:** the one on the account (must be a working contact address)
- **Suggested series:** Defensive Publications Series
- **Keywords:** AI agents; agent runtime; provenance; hash chain; Ed25519; evaluation; ablation; reproducibility; defensive publication
- **File to upload:** `paper/paper.pdf` (13 pages, A4)
- **Publication date:** assigned automatically at upload — this is the prior-art date that matters

## Abstract for the form

An agent's completion message is a claim, not evidence. The same is true of its logs, its dashboard and a benchmark score from last month. This disclosure describes two implemented systems that make agent work checkable by a third party who trusts neither the agent nor its vendor. KOAN is a local-first runtime in which the model cannot report its own success: the model requests a command by argv, the runtime executes it without a shell or pipes inside a kernel-enforced sandbox, records the literal argv, raw exit status, repository diff hash, changed-file set and edit-relative freshness, and refuses completion unless the work is observable, an eval passes on the same agent-spec hash, a code-graph impact gate is fresh, and no approval is unresolved. Every step is appended to a BLAKE3 hash chain; code-intelligence context is bound in as hashed blobs; verification is offline and names the first altered event. Agent Foundry binds an agent's behaviour to bytes: a spec content hash, the hash of every compiled target, the probe-set hash and the judge's identity and sampling policy are sealed with Ed25519 into a portable proof that verifies offline and gates promotion; its ablation procedure deletes one spec unit at a time, re-runs probes, and reports paired per-probe deltas with a seeded cluster-bootstrap interval. Hash chains, signatures, sandboxing, evaluation and ablation are prior art and are not claimed as such; the disclosure is their specific binding into one verifiable unit (constructs C1-C7 in the paper).

## Steps

1. Create an account at https://www.tdcommons.org (sign up).
2. Choose **Submit a Defensive Publication**.
3. Paste the title and abstract above, add the keywords, upload `paper/paper.pdf`.
4. Submit; allow up to 72 hours for posting. The date shown on the site and on the PDF's first page is the upload date.
5. Record the resulting URL in the vault note and in `submissions/README.md`.
