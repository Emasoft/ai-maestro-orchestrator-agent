# W4 — templates vocabulary to 3-pillars spec 4.0.0

Verification: grep across all 5 owned files for `3.0.0`, `approval-tier`, `docs_dev/3-pillars`, `Backlog, Todo` returns zero hits (exit 1). Spec clauses 3P-KAN-17..21 read from the spec source; universal-kanban.md vocabulary used as normative baseline.

Per file:

1. **github-projects-guide.md**
   - Spec reference `docs_dev/3-pillars-spec-*.md` → "the 3-pillars spec 4.0.0".
   - Status Labels Convention mini-table: descriptions contradicted the 22-column table above it ("Ready to start" for todo, "Ready to merge" for publish, "Completed and merged" for complete) → aligned with 4.0.0 meanings; added pointer to full 22-label table above (the file now covers all 22 via that table).
   - Two ACK example flows did `todo → dev`, skipping dispatch/verify_assumptions/plan (dispatch now precedes dev; the orchestrator dispatches, so the assignee's old label is `status:dispatch`) → fixed both to `dispatch → dev`.
   - "Common Fields and Values" Status row listed a pre-4.0 ad-hoc option set (Backlog, In Progress, Merge/Release, Done) → points to the 22-column table.

2. **KANBAN_SYNC_PROTOCOL.md**
   - Heading "3-Pillars 3.0.0" → "3-Pillars 4.0.0"; spec reference → prose form.
   - Valid Transitions ASCII diagram drew `Publish ► Complete` (publish before complete) and omitted publish/deploy branch origin → corrected: `AI Review → Complete`, with `Complete → Publish → Published` and `Complete → Deploy → Live → (Live Auditing)` branches per 3P-KAN-04. Added parenthesized optional stages `(Design Human Review)` matching spec.

3. **PROJECT_SETUP.md**
   - Two spec references → "the 3-pillars spec 4.0.0" (column structure + label SSOT preamble).
   - Example Usage step 3 used a stale 17-option Status field list (missing Approval, Design AI Review, Design Human Review, Verify Assumptions, Plan) → replaced with the full 22-option list matching the canonical field-create command above it.
   - Label creation block already had all 22 labels with `min-approval-requirement:` wording — no change needed.

4. **cross-plugin-protocol.md**
   - Spec reference → prose 4.0.0 form. Status table already carried all 22 labels with `min-approval-requirement:` — no other change.

5. **label-categories-detailed.md**
   - Spec reference → prose 4.0.0 form.
   - Status Workflow diagram: made `design_human_review`/`human_review` parenthesized (skippable per 3P-KAN-18/04) and branched publish/deploy off `complete` (was drawn as sequential `publish → published` then `→ deploy`, implying deploy follows published).

No `approval-tier:` emit-instructions or frontmatter examples existed in any of the 5 files (grep-verified pre-edit); all files already used `min-approval-requirement:`. All 22 board columns have label mappings in every file that shows a mapping table.
