# WASH 2 – WiFi Sensing for Smart-Factory Zone Monitoring (DA1)

Team project for the AIoT Workshop (WASH 2, AIVOS × HaUI, Season 2), Common Track.
We detect presence, motion and falls in factory zones from WiFi CSI (channel state information), without cameras.

## Contents
| Path | What it is |
|---|---|
| `docs/TEAM.md` | Team members and roles |
| `docs/comparison.md` | Related work: 7 checked sources and the gap we target |
| `docs/problem_user_kpi.md` | Problem, personas and KPIs |
| `docs/dataflow.md` | Data-flow diagram (Mermaid) |
| `docs/prompts.md` | Our Claude prompt library |
| `docs/DESIGN.md` | **S3 A1** design document: problem, architecture (`docs/architecture.png`), MQTT topics, roles |
| `docs/BOM.md`, `docs/data-safety.md` | **S3 A1** bill of materials; data, consent & safety plan (Law 91/2025/QH15) |
| `tools/` | **S3 A1** synthetic CSI generator, replay, rate check (100 msg/s) — see `tools/README.md` |
| `src/` | Signal processing and model code (coming) |

## How we work (GitHub flow)
1. `main` is protected. Nobody pushes to it directly.
2. Every task is an issue on the Kanban board, with an assignee and a label.
3. For each task: create a branch (`docs/...`, `feat/...`, `fix/...`), commit, open a pull request that mentions the issue.
4. A teammate reviews and approves. Then the author merges.
5. Commit messages: `type: short summary` – types are `feat`, `fix`, `docs`, `chore`, `merge`.

## Status
- Repository set up (Lab S2).
