# Findings reconstruction request (paste into a FRESH session)

Use this for work whose original session can't be resumed. Fill in the three inputs, then paste everything below the line.

> **TOPIC:** `<from paper/notes/_manifest.md>`
> **SOURCES (markdown files, paths relative to `/scratch/jdervan/flukastudy/g4fluka/`):**
> - `<file 1>`
> - `<file 2>`
> **COMMIT RANGE (in `/scratch/jdervan/flukastudy/g4fluka`):** `<from>..<to>`

---

We are starting a paper write-up. The session that did the work on TOPIC no longer exists. Your job is to reconstruct its findings **from the listed sources alone** and write them in a fixed template. You are a fresh session with no memory of this work. That is the point: write only what the sources support.

## What to do

1. Read `/scratch/jdervan/flukastudy/g4fluka/paper/CLAUDE.md` first: the paper's scope, the evidence and status rules, and where things live.
2. Read every file in SOURCES in full. Inspect the COMMIT RANGE with `git log --stat <range>` and `git show <commit>` (messages and diffs).
3. **What counts as a source.**
   - These count: the SOURCES files, the commits in the range, and files those two **explicitly name** (a result file, script or figure path). You may open a named file to confirm it exists and to read numbers from it.
   - These don't count: anything else in the repository, including other write-ups; your auto-loaded memory notes (`MEMORY.md` and the files it indexes); and your general knowledge of Geant4/FLUKA.
   - If you notice that a non-source file seems relevant, mention it under "Open questions", but don't use it as evidence.
4. **Anything that can't be backed by those sources gets `Status: open`**, with a note saying what is missing. Don't fill gaps by inference. If a source states a conclusion without its supporting number or file, the claim is `open` ("asserted in <source>, no evidence found").
5. **Don't run anything.** No jobs, analysis scripts, builds or plots. Read-only commands only (`cat`, `grep`, `ls`, `git log`, `git show`). Don't edit any file except the one you write. Don't commit.
6. Write exactly **one** file: `/scratch/jdervan/flukastudy/g4fluka/paper/notes/YYYY-MM-DD_<topic>.md`.
   - Take `YYYY-MM-DD` from the latest date of physics work in the sources: the last commit in the range, or the latest result date stated in the SOURCES files, whichever is later.
   - If a source records a later material change to the conclusions (a correction or reattribution without new runs), use that date instead.
   - Say which you used.
7. **Record dead ends and overturned conclusions explicitly.**
   - A hypothesis a source rejects, a number a source corrects, or a superseded approach each becomes a claim with `Status: superseded (by what, when)`.
   - If a later source in your list supersedes an earlier one, record both.
   - Don't silently pick one.
8. Copy numbers **exactly** as they appear, citing the file and, where useful, the section. Use absolute dates. Don't round.
9. Open the file with one line under the title: `Reconstructed <today's date> from: <SOURCES>, commits <range>. No original session.`

## Template (use it as is; add the "Claim check" section at the end)

```markdown
# <topic> — findings handoff
Reconstructed <date> from: <sources>, commits <range>. No original session.
Date range / commits:
## Claims
- Claim:
  Evidence: <path / run ID / script / config>
  Status: settled | superseded (by what, when) | open
## Methods details worth stating in the paper
## Caveats and unverified assumptions
## Open questions
## Claim check
- C1: confirm | contradict | not-my-area — <evidence, required for contradict>
- C2: ...
```

Notes on the template:
- **Status `settled`** requires that the sources show the evidence: a number in a file, a figure path that exists, or a commit that produced it. A conclusion that a source merely states is not enough.
- Make the evidence pointer specific: a path relative to `g4fluka/`, a campaign name or OSPool cluster number, a script with its arguments, a config name, or a commit hash.
- If the work is old (for example Geant4 11.2-era) and plausibly superseded by later work you weren't given, still record it as the sources state it. Note under "Caveats" that later work may supersede it. Synthesis is done later; you don't decide supersession from outside your sources.

## Claim check

For each claim below, write one line in "Claim check":
- `confirm`: your sources support it; cite where.
- `contradict`: your sources say otherwise. **Evidence is required.**
- `not-my-area`: your sources don't address it. Expect this for most claims.

Paths are relative to `g4fluka/`.

The claim list is the same as in `paper/notes/HANDOFF_REQUEST.md`, section "Claim check" (claims C1–C38). Read it there and keep the numbering.
