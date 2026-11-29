# COM source text refinement

2026-11-29, Cader Issue #20 / original large-sheet joint regression, checkpoint-fork draft PR #49.

The original 3,620-entity drawing has been saved, but complete source-window visual reviews reported oversized and overlapping labels. Cader traced a confirmed contributor to fitting text into padded OCR rectangles instead of isolated source ink. This change adds one observed COM operation, reusing the existing fit implementation; it does not add a public MCP tool or a drawing-specific template.

## Contract

`execute_observed_operation(operation="refit_text", arguments={object_id, fit_box, expected_text}, request_id, instance_id, document_id)` is advertised only by COM. `fit_box` is a finite positive XY rectangle. Admission resolves the entity in the bound document and requires exact `AcDbText` literal, current ModelSpace ownership, an unlocked/unfrozen layer, +Z normal, orthogonal rotation and left alignment. Unsupported frames are rejected before mutation.

The operation adjusts Height/ScaleFactor/position using the existing text fitting routine. It preserves entity identity, literal, style and rotation. Successful receipts list the ID in `affected_entities.modified`, never created. Client still must independently read back geometry and verify appearance. It is a multi-property edit, not an atomic transaction: loss of a native setter acknowledgement remains `result_unknown`; request IDs are not replayed. All normal document binding, Native tracking, journal, checkpoint and unknown barriers remain active.

## Tests and limits

`python -m pytest -q`: 357 passed, 34 skipped (real AutoCAD opt-in cases not enabled). Added tests cover modified-ID receipts, nonce reuse, literal mismatch, invalid box/entity/owner/frame/locked layer, lost setter ACK and actual in-memory MCP transport correlation with `get_execution_status`. These tests use deterministic Native fixtures, not real CAD.

Real joint typography correction of the original saved drawing has not yet run. The existing writer cannot safely hot-load this operation; reviewed checkpoint restoration and explicit task budget extension are required. The prior full-window failures and all drawings/evidence remain preserved. No whole-file formatting or unrelated web changes are included. The repository has pre-existing compact-style E701/E702 lint findings; this iteration does not claim an all-file Ruff pass.
