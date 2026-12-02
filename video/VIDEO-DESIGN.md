# Judge-C videos: design and layout (2026-12-01)

The source of truth for the three videos. Scripts in `video/script/` are written TO this layout, beat by beat. A script line that doesn't fit its beat gets cut, not squeezed.

## Directive (Joseph, 2026-12-01)
- Each video runs 2 minutes or less. Digestible: one message per video.
- The full script is spoken word for word, and each line says what's on screen.
- Every script passes the humanize pass, and every script matches this layout.
- Story headline (Joseph, 2026-12-01): his probe system, a local predictor of a multi-model review board with measured accuracy. Judge-C's case files were built and tuned with it. "Anthropic models only" is a narrow fact about one eval run, never the frame.
- This replaces the earlier longer cuts: V1 at 6-8 min over 12 scenes, V2 at 2-3 min and V3 at 60-90 s.

## The three videos

| Video | One message | Who it's for | Beats (scene ids) |
|---|---|---|---|
| V1 "I predict how a review board will grade a task" | I built a local predictor of a multi-model review board, and here's how accurate it is. | hiring managers in AI training and evals | 01-04 |
| V2 "What 750 graded runs taught me" | My environment caught that part of a model gap was an app artifact, not difficulty, and I published the negative result too. | eval engineers and researchers | 05-08 |
| V3 "Run Judge-C yourself" | It's public, citable and installable in one command. | practitioners who want to try it | 09-12 |

Each video stands alone. V1 ends by pointing to V2 and V3, and V2 and V3 open with a one-line "who I am".

## Timing budget (per video, 120 s at 145 spoken words per minute)
Pace counts spoken words, with every digit counted the way it is read aloud: "11.9" is eleven point nine (3 words), "199" is one hundred ninety-nine (3), "T08" is tee oh eight (3), and "v1.0.0" is six words. Read-aloud tokens count the same way: "vf-run" is 3 words, "uv" 2, "WSL" 3, "DOI" 3, "MBA" 3, "AI" 2, "to_party" 2, "cites_json" 2, "v2" 2, and a hyphenated word such as "read-only" counts each part.
| Beat | Job | Spoken words (window) |
|---|---|---|
| 1 Hook | the claim in one sentence plus why it matters | about 55 (42-68) |
| 2 Show | the thing itself on screen | about 80 (60-100) |
| 3 Proof | the numbers, each with a visible source | about 80 (60-100) |
| 4 Close | what it means, plus where to go | about 55 (42-68) |
Every beat stays inside its window, counted in spoken words. Every video runs 290 spoken words or fewer, which is 2:00 at 145 wpm. The lint also fails any video over 300 whitespace words. Read-through timing is checked per beat.

## Screen layout (1920x1080; V3 also gets a 1080x1920 cut)
- **Canvas:** cream `#fdf8ee` background with a subtle grain (the Judge-C light brand). Accent amber `#D4900A`. Text near-black `#1a1a1a`. No gradients, no drop shadows, corner radius at most 8 px (global design defaults).
- **Fonts:** Bricolage Grotesque for headings and number cards, DM Sans for captions and labels. Both are in `video/fonts/` (OFL).
- **Webcam picture-in-picture:** bottom-right, 22% of frame width, 32 px margin, 8 px radius. It goes full frame only on the first sentence of Hook beats 01, 05 and 09. A row with no content element says so with the shape `webcam PiP, content area empty`.
- **Content area:** the left 70% of the frame. One element at a time: a document capture, a terminal, a number card or a diagram. Never two competing focal points.
- **Captions:** burned in, DM Sans 40 px, max 2 lines, centered in the bottom 18%, offset left of the picture-in-picture. Timed with faster-whisper and corrected against the script text.
- **Point cue:** a SHOW cell ending in "(point: left)" means Joseph looks or gestures toward the content area. The edit adds a soft amber underline or box on the referenced element at that moment.
- **Number cards:** every on-screen number is rendered at build time from its SOURCE file (the evals json and csv files, including `evals/predictor/accuracy.json`). Nobody types a number by hand.
- **Motion:** cut or 0.4 s crossfade between elements. Slow Ken Burns at most 1.05 on static captures. Nothing bounces, nothing spins.

## Element types (what a SHOW cell may say)
| Type | Example SHOW text | Built with |
|---|---|---|
| `webcam` | webcam full frame (a hook's first sentence only), or webcam PiP, content area empty | the take |
| `doc:<file>#<anchor>` | doc: REPORT.md#pass-rates-by-model, highlight Opus row | Playwright capture of the tagged GitHub page |
| `term:<tape>` | term: install.tape, `prime env install judge-c/judge-c-construction` | VHS tape (typed, not run when it would spend model calls) |
| `card:<id>` | card: t08-gap "18 of 19 failures posted a dropped field" | videolib number card, value from SOURCE |
| `diagram:<id>` | diagram: sandbox (container, 5 tools, locked network) | videolib static card |
| `end` | end card: repo, DOI, case study | videolib static card |

## Beat sheet (the messages are fixed now; number lines are filled from confirmed sources only)

### V1: the predictor (01-04)
- **01 Hook:** who Joseph is in one line (Marine infantry veteran, MBA, AI evaluation), plus the claim: he built a local predictor of how a multi-model review board grades a task.
- **02 Show:** how it works in plain words. Probes built from real pass and fail outcomes stand in for the board's models. It's a method diagram, not code. The code stays private.
- **03 Proof:** the measured accuracy: the average miss against the board's main model, the lean under 50 (about 7 points, not statistically significant), the safer line's coverage, the pass/fail call against the always-under-50 baseline (no edge), and the miss on a second model family (it doesn't predict that family). The author track record stays in the README only.
- **04 Close:** plan for the gap that covered 9 of 12 in-range checks (15 points, so a local score of 35 or lower), not the 7-point average lean; the board still decides. When the public expert task missed the target, its real score was published anyway (REPORT.md#the-expert-task-case-file). Then "watch V2 for what it found, V3 to run it".

### V2: the finding (05-08)
- **05 Hook:** 750 graded runs, three models, and one template split the field.
- **06 Show:** the environment in one diagram: a Dockerized document-control app, 5 tools, a locked network and a deterministic grader.
- **07 Proof:** T08. In 18 of 19 runs below 1.0 the model posted a field the app silently dropped (`to` instead of `to_party`, `cites_json` instead of `cites`). Part of the gap, not all of it.
- **08 Close:** the rebuild with a strict contract scored 1.0 on all 18 runs. The kill gate stopped v2, and he published the negative result.

### V3: run it (09-12)
- **09 Hook:** who Joseph is in one line, plus "you can run my environment in one command".
- **10 Show:** `prime env install judge-c/judge-c-construction`, then the README run command.
- **11 Proof:** reading the results: the summary table and what pass at exactly 1.0 means.
- **12 Close:** cite it with DOI 10.5281/zenodo.24735717, plus the repo and case study.

## Script format (lint-enforced)
One table per beat file `script/scene-NN.md`, with the columns `| SAY | SHOW | SOURCE |`. One sentence per row, 8-20 words. Each beat may carry one short row of 4-6 words for voice. SHOW uses an element type above. SOURCE is required for any row with a number. Copy rules: no em dashes, no banned words, contractions fine, first person.

## Build list (every asset the scripts reference; all are built and ship under video/)
- Cards: in-range-lean, target-bar, predictor-mae, in-range-count, local-line-coverage, call-vs-baseline, blind-spot, graded-runs, t08-gap, t08-dropped-field, v2-spike, kill-gate, pass-rule, model-passes.
- Diagrams: predictor-method, judge-c-env.
- Tapes: install.tape, build.tape, run.tape.
- End cards: the V1 next-videos card, the V3 DOI card, the V3 links card (repo link, REPORT.md link, case study link), the V3 license line and the V3 back-to-V1 card.

## Gates before recording
1. The script lint passes, with the table format extension.
2. Each beat is within its spoken-word window, each video runs 290 spoken words or fewer at 145 wpm, and the lint's 300-word cap holds.
3. Layout alignment check: every SHOW cell uses a defined element type, and every `card:`/`doc:`/`term:` asset exists or is on the build list.
4. Blind check: an agent that sees only this file plus the scripts confirms each beat's job is met and nothing contradicts the sources.
5. Humanize pass, then run the fact-lock check on before and after text so no number or claim drifts.
6. Joseph reads it through (about 10 min for all three) before any take.
