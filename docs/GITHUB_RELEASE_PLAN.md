# PHŌNĒ — GitHub Release Governance & Safe `main` Initialization Plan (`Decision 010`)

**Date:** `2026-12-01`  
**Repository:** `https://github.com/AudioJones-Dev/aj-phone.git`  
**Current Remote State:** Only `origin/bootstrap/phone-foundation` exists (`main` does not exist yet; zero commits on `main`).  
**Non-Negotiable Rules:**
- Preserve all existing commits on `bootstrap/phone-foundation` intact (never rewrite or force-push).
- **Never** initialize `main` directly from the full unreviewed feature branch and then represent that same branch as independently reviewed through a PR.
- **Never** publish a public release tag (`v0.1.0`) without explicit owner authorization and clearing `BLK-001`..`BLK-004`.

---

## 1. Proposed Safe Baseline & Branch Structure

### Step 1 — Initialize Clean Minimal `main` Baseline (Owner-Authorized)
Create an orphan/root `main` branch containing **only** minimal repository governance scaffolding (e.g., `LICENSE`, `README.md` stub, `.gitignore`, `CODEOWNERS`), pushed once as the true uncontaminated base commit (`<main-root-sha>`):

```powershell
# Executed ONLY after explicit owner authorization:
git checkout --orphan main
git rm -rf .
# Add minimal LICENSE + README.md + .gitignore + .github/CODEOWNERS
git commit -m "chore(repo): initialize clean main baseline for PR governance"
git push -u origin main
```

### Step 2 — Configure Branch Protection on `main`
- Require Pull Requests before merging into `main` (disallow direct pushes & force-pushes).
- Require status checks (`ajphone check` CI workflow once enabled).
- Require human owner review sign-off.

### Step 3 — Rebase/Merge Readiness & Independent Review of `bootstrap/phone-foundation`
Because `bootstrap/phone-foundation` has its own root history (`4511de2`..HEAD), there are two clean options for opening PR #1 against `main`:
- **Recommended Option A (Clean Linear PR History on a Review Branch):** Create a review branch `pr/phone-foundation-v0.1` branched from `main` (or rebase `bootstrap/phone-foundation` onto `main` into a new `pr/` branch while preserving `bootstrap/phone-foundation` untouched!), so GitHub computes a clean merge base (`<main-root-sha>`) and ELENCHOS can run:
  ```powershell
  elenchos review --repo . --base <main-root-sha> --head <pr-head-sha> --scans-only --lock pnpm-lock.yaml --format json
  elenchos validate <report_path> --format json
  ```
- **Option B (Empty-Tree Initial PR):** Keep `bootstrap/phone-foundation` history as-is and perform a single owner-approved merge commit (`--allow-unrelated-histories`) only after running ELENCHOS against `4b825dc642cb6eb9a060e54bf8d69288fbee4904` (Git empty tree SHA) + human review.

*(Option A with a non-destructive `pr/phone-foundation-v0.1` branch is strictly preferred because standard GitHub PR diffs and `elenchos review --base <main-sha> --head <head-sha>` work out of the box with zero `--allow-unrelated-histories` edge cases while keeping `bootstrap/phone-foundation` 100% preserved.)*

---

## 2. Two-Stage Release Gate

| Release Tier | Tag / Channel | Prerequisites |
|---|---|---|
| **Private Operational Alpha** | `bootstrap/phone-foundation` (no public tag) | `49/49` automated tests + local workstation installation via `install-windows.ps1`. **Active now.** |
| **Internal Reviewed `main` Baseline** | PR #1 merged to `main` (no public binary yet) | `main` initialized + `BLK-001` (ELENCHOS clean) + `BLK-003` (12-item operator checklist signed off) + explicit owner merge approval. |
| **Public `v0.1.0` Release** | Signed Git tag `v0.1.0` + GitHub Release | All above + `BLK-002` (ADR-003 GPL-3.0 / Misaki resolved) + `BLK-005` (Inno Setup `.exe` built & verified) + explicit owner release authorization. |
