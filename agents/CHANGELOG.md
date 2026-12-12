# Changelog

All notable changes to the Behaverse Agents Schema are documented in this file.

## [26.1212] - 2026-12-12

### Added

- **Custom columns.** `agents.csv` accepts a column a dataset adds, when its name matches
  `^custom_[a-z][a-z0-9_]*$` (e.g., `custom_handedness`). Any other column the schema does
  not define is still refused, and each custom column is described in the codebook of the
  dataset card. Until this release the schema refused every such column, although the
  `Agent` table's note said "Datasets may add custom columns"; the note now gives the rule.
- `model_name` and `model_version` (optional strings), which name the model of an
  artificial agent and its version.

## [26.0804] - 2026-08-04

### Added

- Initial release of the `agents` family: the `Agent` table specifying `agents.csv` — one
  row per agent at the dataset root. Identity is the `agent_id` / `agent_index` pair
  (both required; `agent_id` is the key). Optional core attributes: `agent_type`
  (open enum: `human` · `animal` · `artificial`), `age` (years), `sex`
  (open enum), and `language` (BCP-47). Datasets may add custom columns.
- Per-agent data availability is deliberately out of scope: it is derivable from each
  agent's `studyflow_log.csv`, and duplicating it in the roster would invite drift.
