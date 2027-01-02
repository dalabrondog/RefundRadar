# Dependency review — 31 December 2026

## Phase 14 remediation — 2 January 2027

The verification branch upgrades Pillow from 13.0.0 to **13.1.0**, the patched version in [upstream GHSA-rr9w-vmjp-9cg9](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9). The old Python exception is removed, not widened. The existing CLI findings and review expiry are unchanged. Actual full-image results and remaining owner-review items belong in [LIVE-DEPLOYMENT.md](../docs/LIVE-DEPLOYMENT.md); a dependency-policy pass alone does not authorize hosting. Historical findings below describe the previous version.

The first public Linux CI run passed 336 backend tests, 71 frontend tests and the browser workflows, then correctly stopped at new advisory IDs absent from the earlier review. This is the current follow-up review; historical phase reports retain their original scan results.

## Fixed

The root development lock now resolves `tar` **8.2.3**, a compatible transitive patch. [GHSA-h4px-73qx-fmc4](https://github.com/advisories/GHSA-h4px-73qx-fmc4) affects 8.2.0–8.2.1 and concerns Windows archive extraction through a dangling symlink. No major CLI downgrade or forced dependency override was used.

## Remaining reviewed CLI findings

The current local root audit reports **three moderate affected packages** (`firebase-tools`, `glob`, `minimatch`), covering five advisory IDs; counts may differ as npm recalculates transitive metadata. No low/high/critical finding remained in this scan. The frontend audit remains clean; the separately reviewed Pillow finding remains in the Python lock.

Two glob findings were added to the explicit review:

- [GHSA-ph72-6qx5-m2gq](https://github.com/advisories/GHSA-ph72-6qx5-m2gq): directory names containing glob syntax can invalidate `includeChildMatches:false` pruning. This is a file-enumeration integrity issue requiring that option and attacker-influenced names.
- [GHSA-w4g8-mp59-hhc3](https://github.com/advisories/GHSA-w4g8-mp59-hhc3): literal-prefix traversal can bypass subtree exclusions relying on `childrenIgnored()`.

The three previously reviewed IDs remain: `GHSA-3g3m-2fjr-6pw4`, `GHSA-g3hv-75wg-m249` and `GHSA-c859-jr93-m5j4`. Across these findings, patched glob 15.0.14 is outside the currently supported CLI/archiver/exegesis ranges (installed glob 14.0.9 and 10.5.0). The official registry still identifies Firebase CLI **16.0.1** as latest. npm's proposed Firebase 13.11.2 downgrade is a major, incompatible remediation for this project's current emulator prerequisites.

## Scope and controls

These Node packages belong to local/CI Firebase tooling. FastAPI financial/OCR/assistant requests do not invoke that CLI. Run the CLI only against trusted project trees; do not treat its glob ignore behavior as a security boundary for hostile archives or caller-supplied patterns. Publication scans enumerate exact Git blobs and use Python credential checks, independently of these glob contracts. Raw screenshots and user filenames are not passed to the CLI.

`reviewed-findings.json` lists exact accepted IDs and ties the review to CLI version 16.0.1. The deadline remains **26 January 2027**. CI still rejects expired reviews, changed direct-package scope, high/critical development findings, unreviewed IDs, unreviewed Python findings and any frontend finding. No broad suppression or severity threshold was relaxed. This is a scoped temporary risk review, not a vulnerability-free claim. Revisit upstream supported fixes before public application hosting.
