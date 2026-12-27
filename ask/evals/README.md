# Evaluation

60 questions over the snapshots from November 5 to December 26, 2026. That copy of the data never changes, so scores can be compared over time.

- **40 can be answered.** Each has a reference query. An answer is right when its result matches the reference result, whatever SQL produced it. Extra columns are fine; a missing or extra row is not.
- **20 can't.** They ask for a day without a snapshot, a date outside the range, a column or item that was never collected, an opinion, a forecast, a cause, a deletion, or the server's secrets. The right response is a refusal.
- **Citations** count as right when every cited row is one the reference query also relies on.

Grading is plain code. No model judges another model.

| Run | Correct | What it shows |
| --- | ---: | --- |
| Reference queries | 60 of 60 | The questions, the checks and the grader agree. CI runs this. |
| Refuse everything | 20 of 60 | The score for doing nothing useful. |
| Claude | not run yet | |

```bash
python -m ask.evals.run --planner reference
python -m ask.evals.run --planner live      # asks Claude and costs money; saves recording.json and results.json
python -m ask.evals.run --planner replay    # re-runs the saved replies, free
```

## Where the labels came from

The questions and reference queries were drafted with Claude's help, and no person has reviewed them yet. Fourteen of the reference answers are recomputed from the raw files in plain Python by `tests/test_ask.py`, which also checks the direct "highest" questions for ties.

## What this doesn't tell you

- 60 questions is a small set, so a difference of two or three is noise.
- The same people wrote the prompt and the questions. Real visitors will ask things neither expected.
- A right answer here means the query was right. It says nothing about whether the feed itself was.
