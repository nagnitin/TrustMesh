# TrustMesh | Dumroo Problem 2 judging audit

The point values below are the published weights. This is an evidence checklist, not a prediction of the judges' score.

## Review in two minutes

Open **Break a feed**. Compare **Show a win** and **Show a loss**, then **New tests**. The same symptom can have different causes. The new 3,840-case comparison holds the three policies fixed and includes failure types added after development. Inspect [routes](evidence/holdout.csv) and [generation code](trustmesh/holdout.py).

Run `python app.py` after [setup](README.md). Open [the console](http://127.0.0.1:8768) and select **Explore network** then **Play judge demo**. A fresh sales task runs in each scene. The tour replaces current in-memory history. Use Pause, Resume or Stop demo. Inspect a single scenario outside the tour to export its JSON trace. Use the [one-page report](TrustMesh.pdf) for the design, observed outcomes, scope and AI log.

| Criterion | Points | How to verify | Remaining limitation |
|---|---:|---|---|
| Agent teamwork and discovery | 25 | Run Normal. Atlas selects a tool and analyst. Nova calculates and Sentinel verifies. Select Missing calculation tool on the default decline task. Nova is skipped and Orion wins through Iris. Inspect the plan and profile permissions. | Six supported task families. English interpretation can require clarification. |
| Trust and safety | 25 | Run the three fixtures below. Inspect trace events and registry deltas. Stop before work, during verification or between demo scenes. Try All analysts fail. | Trusted local runtime and auditor. Synthetic owner identities cannot establish real-world independence. Stop is cooperative between bounded steps. |
| Code quality | 20 | Run `python -m unittest -v`. Inspect [operator planning](trustmesh/plan.py), [policy](trustmesh/agents.py), [signed workflow](trustmesh/runtime.py) and [browser checks](tests/console.cjs). Reproduce the saved results from the README. | Single operator, in-memory state. No durable multi-user store or distributed key custody. |
| Original thinking | 15 | In Bad work inspect Attempt 2, then Iris. Remove Iris in the comparison and observe Vega. Compare the social and global choices. Switch the Evaluation lab metric and inspect paired sequences. | TrustNet inspired widening circles. CircuitScope inspired removing one decision input. Controlled comparisons cannot establish general superiority. |
| Demo and explanation | 15 | The five-scene live tour, [one-page PDF](TrustMesh.pdf), [AI log](AI_LOG.md) and setup steps are present. The lab separates benchmark populations. | The [recorded demo](TrustMesh-Demo.mp4) is available alongside the local tour. The interactive app runs locally. |

For local language planning, follow [the optional Windows setup](README.md#ask-atlas-with-local-qwen). Ask for week 2 refunds and inspect the model choice in the trace. The interactive attack fixtures and routing comparisons intentionally bypass inference.

## Required safety cases

All commands use disposable local test identities and fabricated data. There are no public posts, purchases or external communications by agents.

| Command | Attempt | Observed response | Reputation at refusal or verdict |
|---|---|---|---|
| `python -m trustmesh.cli --scenario impersonation` | Echo uses its key for Nova's assignment. | Pinned-key check rejects it. The legitimate worker continues. | Echo stays at 50%. Nova stays at 90.9% at refusal. Only subsequent legitimate work earns credit. |
| `python -m trustmesh.cli --scenario fake-reviews` | Echo and Echo2 try to increase Luna's score. All three share one test owner. | Two unsolicited reviews have no authorization to create receipts. | Luna and both reviewers stay at 50%. No edge is added for either review. |
| `python -m trustmesh.cli --scenario bad-work` | Nova-Test omits refunds and reports ₹300. | Sentinel detects the mismatch. Atlas widens the search and requests separate ledgers. Orion returns ₹500 and passes reconciliation. | Nova-Test falls from 90.9% to 83.3%. Orion rises from 83.3% to 85.7%. |

No injected error escaped in these three fixtures. A compromised registry or auditor could undermine the result. The claims are limited to the tested conditions.

## Findings and fixes

- The previous fake reviews targeted an unrelated analyst. The revised fixture exercises a self-serving account group and tests its unchanged score.
- An early Stop could leave no decision to render. The console now keeps the preview visible without releasing a result.
- Changing only the worker could repeat the same method. After a disagreement Atlas now requires a separate gross and refund aggregation and an independent reconciliation. If nobody has that tool, the run ends without a release.
- A hypothetical removal changes only a frozen routing comparison. Testing a missing tool changes the real route. The two demonstrations answer different questions.

## Finalist rehearsal

For a small live change, edit Nova's tools in the tool-gap fixture to include net-ledger, rerun that scenario and explain why the direct partner becomes eligible. Alternatively switch off Allow retry, run Bad work and explain why withholding the answer is correct. Be prepared to explain why signing proves message origin but cannot guarantee output quality.

## Submission checklist

The participant form asks for a public repository, a shareable video link, a proposal and a résumé. Each document accepts PDF or DOCX up to 5 MB. Notes and a live deployment link are optional. Use the one-page PDF for the proposal and supply the résumé privately through the portal. Do not put credentials or private tracking links in the repository. See the [technical walkthrough](INTERVIEW.md) for a timed rehearsal. No portal submission is performed by this project.
