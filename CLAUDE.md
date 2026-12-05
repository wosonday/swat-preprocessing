# CLAUDE.md

Claude Code reads this file; Codex and OpenCode read `AGENTS.md`. The project rules,
hydrology boundaries, and binding team-workflow summary live in `AGENTS.md`, imported
here so both stay in one place:

@AGENTS.md

## Claude Code specifics

- **Primary role for Claude (conserve quota, Ponytail `lite`/`off`):** **Architect / BOT-CEO**
  (Opus 5.5 extra effort, or Fable 5.2) — read-only on product source; writes
  `.agents/decisions/` and is the **sole writer** for `.agents/memory/published/`
  (`decisions.md`, `invariants.md`, `gotchas.md`), `.agents/memory/HANDOFF.md`, and batch
  incremental `/understand` updates to `.ua/`. Never enable Ponytail `ultra` by default.
- **Escalation-only Reviewer:** Default review uses `agy` `gemini-4-hydrogen-high`
  (`--mode plan --sandbox`, `REVIEW-INPUT.md`); hard analysis or Hydrogen-authored code goes
  to `agy` `gemini-4-neon-high`; OpenCode `opencode-go/deepseek-v4-pro` is the fallback.
  Open Claude Code Opus 5.5 (high effort) as Reviewer **only** when Neon cannot resolve
  high-risk changes (security, data/schema migrations, major architecture) or after 2
  consecutive `FAIL`s; writes `.agents/reviews/` and `.agents/memory/inbox/`.
- **Communication & lifecycle (`agm` 0.7.0):**
  - Send pointer: `agm send <terminal> --type GIAO|"BÁO CÁO"|LỖI|HỎI|CHẶN|ĐẠT|"CHƯA ĐẠT" --task <ID> "<1-3 lines>"`
  - Ask user: `agm send user --type HỎI --task <ID> "<question>"`
  - Check inbox / health / branch / approval: `agm inbox --json`, `agm sys --check`, `agm approval check <action>`, `agm branch get|set`
  - Mount full `agm mcp` (10 tools + `skill://` resources) for manager/reviewer; workers mount at most `agm mcp --role worker`.
  - Context rotation (`docs/CONTEXT-ROTATION.md`): proactively call `agm rotate <terminal>` at **50%** (40% for heavy tasks; `interactive_ctx_rotate = 50`). Never run `agm kill` on Claude or Codex sessions (user-only).
- **AI budget (v4.0):** Allocate per task and keep a review/rework reserve; check Go Console
  and `agm quota --refresh` before dispatch; never enable Extra Usage. Offload heavy
  PDF/screenshot/log analysis or external `deep-research` to `gemini-api`
  (`docs/GEMINI-API-CLI.md`, separate `GEMINI_API_KEY` pool; never send secrets or
  confidential data on free tier). Model guide: `docs/CLAUDE-ARCHITECT-CEO.md`.
- **Skill routing (`docs/SKILL-ROUTING.md`):** Default to **one workflow + one domain skill**
  (not a hard cap; e.g., `developing-with-streamlit` for `app/`, always retain
  `verification-before-completion`). Record `phase`, `work_type`, `ponytail`, `skills:`,
  `skill_refs:`, and any `skill_reason:`.
- **Commits and pushes** only when the user asks. Do not commit secrets, `.env`, or local `/data/` inputs.
