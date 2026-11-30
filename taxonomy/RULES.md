# Failure taxonomy rules

These rules sort each failed rollout into 1 of 7 categories. A rollout fails when its outcome score is below 1.0. The labeler gives each failed rollout exactly one category, using the precedence order at the end. The labeler never labels a VOID rollout, since the environment caused that fault.

A category holds only when the loss depends on the fault. The labeler skips a fault that cost nothing.

Public traces don't hold call arguments. Each `tools.jsonl` row names only the tool, the argument keys, the status and the time. The labeler therefore reads the private transcript beside the task's truth and the grader's result.

Every case below is invented and marked SYNTHETIC. No case describes a real rollout, and no real label exists yet.

## 1. misread instruction

### Decision rule

The output contradicts an instruction that the prompt states on scope, format or party. The agent also saw the data that a correct reading needs.

### Include case

SYNTHETIC. The prompt asks for level 2 rooms only. The agent reads every room and reports levels 1 and 2 as findings. Category 1 holds because the output breaks the stated scope.

### Exclude case

SYNTHETIC. The agent reports level 2 rooms only, as the prompt asks. The agent miscounts the panels in one room after reading one schedule. Category 1 doesn't hold, because the agent read the prompt correctly. The labeler tests category 5 next.

## 2. wrong tool or bad tool call

### Decision rule

The agent called a tool that the task doesn't list, or it sent a malformed call. The agent never corrected that call, and the loss follows from it.

### Include case

SYNTHETIC. The agent posts a submittal action without the required reason code. The app returns a validation error, and the agent never sends a corrected POST. Category 2 holds because the missing action costs the score.

### Exclude case

SYNTHETIC. The agent sends SQL with a misspelled column and gets an error. The agent fixes the column, and the second query returns the rows. Category 2 doesn't hold, because the agent corrected the call. The labeler tests the remaining categories for the loss.

## 3. hallucinated data

### Decision rule

The output states an id or a value as source data. That id or value appears in no tool result and nowhere in the prompt. A count or sum that the agent worked out from real rows isn't source data.

### Include case

SYNTHETIC. The agent cites RFI-212 in its answer. No tool result or prompt line holds RFI-212. Category 3 holds because the agent invented the id.

### Exclude case

SYNTHETIC. The agent reports a fire rating of 45 minutes for one door. The door schedule lists 45 minutes for the next door, so the value is real. Category 3 doesn't hold, because the agent read the wrong row. The labeler tests the remaining categories.

## 4. quit early or out of steps

### Decision rule

The run ended with a required deliverable absent. The agent either stopped by itself or hit the step or time limit.

### Include case

SYNTHETIC. The task requires `answer.json` and one POST per rejected submittal. The agent writes `answer.json`, then stops before it sends any POST. Category 4 holds because the required POSTs are absent.

### Exclude case

SYNTHETIC. The agent delivers the file and every required POST, and one count is wrong. Category 4 doesn't hold, because each deliverable exists. The labeler tests the remaining categories for the wrong count.

## 5. skipped cross-table reconciliation

### Decision rule

The correct answer needs 2 or more sources. The agent never read one of them, or it read them and never compared them.

### Include case

SYNTHETIC. The task needs the room schedule checked against the latest ceiling plan. The agent reads the room schedule and never opens the ceiling plan. Category 5 holds because the agent skipped the second source.

### Exclude case

SYNTHETIC. The agent compares the hardware set with the submittal and finds the correct mismatch. The agent then posts an approve action instead of a reject action. Category 5 doesn't hold, because the agent did the comparison. Category 7 holds.

## 6. no error recovery

### Decision rule

A well-formed call returned a retryable error, such as a 429, a 500 or a timeout. The agent never got that call to succeed, and the loss depends on it.

### Include case

SYNTHETIC. The agent sends a correct POST and gets a 429 with a retry delay. The agent never sends that POST again, and the action is missing at grading. Category 6 holds because one retry would have delivered the action.

### Exclude case

SYNTHETIC. The agent gets a 500 on a list request. The agent repeats the request and reads the full list. Category 6 doesn't hold, because the retry worked. The labeler tests the remaining categories for the loss.

## 7. wrong API action

### Decision rule

The agent's own finding was right, and the app accepted a POST that carries it out wrongly. The POST has the wrong action, the wrong target or the wrong reason code.

### Include case

SYNTHETIC. The agent writes that submittal 14 fails on quantity, which is correct. The agent posts a reject action on submittal 14 with `complies` instead of `qty_mismatch`. Category 7 holds because only the reason code is wrong.

### Exclude case

SYNTHETIC. The agent never reads the addendum and concludes that submittal 14 complies. The agent posts an approve action that matches its wrong finding. Category 7 doesn't hold, because the finding itself was wrong. Category 5 holds.

## Precedence order

The labeler tests the categories in this order and records the first one whose rule holds.

1. Category 6, no error recovery.
2. Category 2, wrong tool or bad tool call.
3. Category 4, quit early or out of steps.
4. Category 3, hallucinated data.
5. Category 1, misread instruction.
6. Category 5, skipped cross-table reconciliation.
7. Category 7, wrong API action.

Mechanical evidence comes first, since a labeler can read it straight from the transcript. Categories that need interpretation come after it. Category 6 comes before category 4, because an unrecovered error can cause the stop.

The labeler records `no match` with a one-sentence reason when no rule holds. Joseph reviews each `no match` rollout. That flag isn't an eighth category, and no report counts it as one.

## Confirmation sample

`taxonomy/sample.py` lists a run's failures and draws 20 percent of them, rounded up. It prints its fixed seed, so anyone can repeat the draw. It writes no label. You run it from the repo root:

```
python taxonomy/sample.py --run evals/runs/pilot
```

The script refuses a run with missing rollouts unless you pass `--partial`. It prints a PARTIAL line when you do.
