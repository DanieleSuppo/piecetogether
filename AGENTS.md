## Agent skills

### Issue tracker

Issues live in GitHub Issues via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Use the default five canonical triage labels. See `docs/agents/triage-labels.md`.

### Domain docs

This is a single-context repository. See `docs/agents/domain.md`.

## Context sources

- [Agent skills configuration](docs/agents/)

## Current project handoff

Read the [README development workflow and next handoff](README.md#development-workflow-and-next-handoff-2026-10-26) before selecting a new task. The README points to the current SPEC/Wayfinder issues and the next unblocked stage. Follow the installed agent skills and the issue tracker configuration above; this is a phase pointer only, not a replacement for the skills' default workflow.

## Recovery and handoff

- Use the current SPEC and linked issue to distinguish approved changes from hypotheses. Link superseded decisions to their replacements. For a correction, check both the revised claim and the unrelated claims that should survive it.
- When a check fails, compare expected and observed behavior, use the evidence to form a new hypothesis, then try a focused change and verify its effect. Use each result to choose the next step.
- Preserve the checks for grounding and provenance. If a fixture appears wrong, compare it with the contract and report the discrepancy separately while continuing independent checks.
- Continue independent work within scope while resolving blockers. Ask for input only on decisions or permissions you cannot obtain from the available sources. In the existing issue or PR, leave the verified outcome, relevant evidence and any remaining work so another agent can resume without the chat.
