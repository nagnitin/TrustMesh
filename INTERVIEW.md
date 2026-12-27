# TrustMesh | 15-minute technical walkthrough

The brief specifies a 15-minute call with a code explanation and a small change. This is a practice schedule. The interviewer sets the actual agenda.

## 0:00–1:00 · Open with the failure

> What happens if the analyst you trust most returns a plausible wrong answer? My work on emergency-response networks at LNMIIT gave me the idea of widening the search through social connections. In TrustMesh, a referral helps an agent get discovered. Only audited work earns credit. I'll show you how a signed ₹300 answer gets rejected, how another analyst recovers the correct ₹500, and what happens when recovery is disabled.

Keep the [demo](TrustMesh-Demo.mp4) ready as a fallback. For a live run, start the console before the call, select Bad work + recovery on the default decline task and use Step.

## 1:00–4:00 · Walk through six steps

| Step | Visible evidence | Code to point at |
|---|---|---|
| 1 | Atlas picks Nova-Test from Tier 1, despite Vega's 95% global score. Sentinel must have a different owner. | [Planner.rank and snapshot](trustmesh/agents.py), [Registry.discover](trustmesh/circles.py) |
| 2 | The analyst reports store C, ₹300. Gross falls from ₹800 to ₹500. Week two refunds are ₹200. | [Run.work](trustmesh/runtime.py), [Plan.execute](trustmesh/plan.py) |
| 3 | SQL finds ₹800 minus ₹300 = ₹500. The result is rejected. Score falls from 10/11 to 10/12. | [Auditor.inspect](trustmesh/agents.py), [audit](trustmesh/sales.py) |
| 4 | Atlas excludes the failed owner, moves outward and follows Atlas → Iris → Orion. The tool changes to separate books. | [Run.verify and discover](trustmesh/runtime.py) |
| 5 | Orion reconstructs gross and refund totals separately. The immutable input stays the same. | [build and execute](trustmesh/plan.py) |
| 6 | Independent verification succeeds. Orion moves from 5/6 to 6/7. Only now is the answer released. | [Run.verify](trustmesh/runtime.py) |

Select Iris on Attempt 2. Without the bridge, Vega would win. The frozen comparison changes no receipts. The new Atlas → Orion edge is visible after success, but was unavailable when the choice was made.

## 4:00–6:00 · Defend the design

**Why is this an agent network?** Atlas selects a plan, partner and independent verifier based on the task, registry, history and last verdict. An analyst runs a tool. Sentinel recomputes and diagnoses. A bounded coordinator controls transitions. The optional local Qwen runtime serves two roles. Atlas maps a request to a supported task, then an analyst chooses a direct or split calculation. Both choices use restricted output labels. A wrong interpretation can still yield valid arithmetic. Sentinel works independently of the model. Discovery, signed receipts and recovery remain bounded Python policies. There is no distributed isolation.

**Why can a signed answer still be wrong?** The signature binds a result to the registered signing key, assignment, task, plan and attempt. It cannot prove the calculation is correct. The runtime checks the key, role, expiry, active assignment and nonce. The separate SQL calculation checks correctness. The registry, process and verifier are trusted.

**Why don't fake reviews count?** There is no review-to-score path. Only the runtime writes a receipt after an authorized verdict. Echo and Echo2 share an owner with Luna. Both reviews are ignored, leaving Luna at 50%. This does not solve fraudulent registrations, compromised verification or collusion.

**How do I explain the math?** Lifetime score is (successes + 1)/(verdicts + 2). For a context, use (2p + s)/(2 + n) where p comes from calibration, s counts verified successes and n counts verified outcomes in this context. Two pseudo-observations are a design choice. With p = 10/11 and one failure, the refund-context estimate is 20/33, about 60.6%. The lifetime score is 10/12, about 83.3%. They answer different questions.

## 6:00–8:00 · Explain the experiments

- **Recovery** raised completion from 100/200 to 150/200 for social routing in the balanced fixture. That is 25 percentage points. Global routing tied both totals. The first route changes which failure costs another attempt.
- **Context** reduced first-choice errors from 167 to 68 per 600 tasks when specialties stayed stable. That is a 16.5 percentage point reduction. Equal risk yielded 113 versus 112. Swapping specialties halfway yielded 174 versus 152. Explain why history can become stale.
- **Uncertainty** uses the 30 paired sequence differences as independent observations in each regime. A standard error is the sample standard deviation of those differences divided by the square root of 30. Adjacent tasks share history.
- **Verification** withheld 600 of 1,200 controlled task checks and released 600 correct answers. Zero incorrect releases is specific to this fault model. The language suite has 48 authored regression examples. Do not call it unseen accuracy.

## 8:00–12:00 · Practise the live change

**Prompt:** “Nova just gained the net sales tool. Can it handle the missing-tool case without hardcoding a winner?”

Use a practice copy with the same environment. Predict the route before editing. In [Run.__init__](trustmesh/runtime.py), find the tool-gap fixture and extend only its tools tuple.

~~~python
# Original restriction
tools=("gross-ledger",)

# Proposed change inside the same replace(...) call
tools=("gross-ledger", "net-ledger")
~~~

Before and after the edit, run this short check from the project root with the virtual environment active.

~~~sh
python -c "from trustmesh.runtime import Run; r=Run('tool-gap').finish(); print(r.worker, r.state, r.output['drop'])"
~~~

The tested baseline is **Orion ACCEPTED 50000**. The change produces **Nova ACCEPTED 50000**. Amounts are integer paise. Say why the nearest eligible partner changes while the independently verified amount stays fixed.

The original missing-tool regression test should fail while its premise has been changed. Show the failure and explain it. For a lasting feature, keep the original fixture and add a separate positive case. For rehearsal, undo just your edit, then run the checks below. Avoid changing a test simply to obtain a pass.

~~~sh
python -m unittest tests.test_plans.Autonomy.test_route_around_missing_tool
python -m unittest -v
~~~

**Alternative prompt:** “No automatic recovery is allowed.” Run the following pair. Point to the retry budget in Run.verify. The second run must end in ABSTAINED with no output. A CLI switch demonstrates the existing behavior. If asked to change code, implement the requested policy in a practice copy and add a test.

~~~sh
python -m trustmesh.cli --scenario bad-work
python -m trustmesh.cli --scenario bad-work --no-retry
~~~

## 12:00–15:00 · Prepare for follow-ups

**Why skip the same tier after failure?** It demonstrates deliberate outward escalation and excludes a failed owner. It can skip a sound peer. A useful next comparison is best remaining eligible candidate versus strictly wider search under the same retry budget.

**What if Sentinel is wrong?** The SQL path is independently written but still relies on the same definition and inputs. Seeded latent truth catches some shared mistakes in testing. In production, use independent ownership, more than one verifier for critical decisions and human review on disagreement.

**What does Stop guarantee?** It cancels uncompleted local assignments between bounded steps. It cannot undo an accepted result or interrupt an individual calculation halfway through.

**What is the first scaling bottleneck?** Each selection scans receipts and recomputes hypothetical removals. Cache per-skill counts, maintain a two-hop adjacency index and calculate removal comparisons on demand. Benchmark before claiming a speedup.

**What did AI do?** Codex helped design and implement the prototype, automate tests, record the demo and draft documentation. Explain the actual corrections in [AI_LOG.md](AI_LOG.md), including the original fake-review target and the missing “sell” synonym. Distinguish architecture you understand and can modify from work generated with assistance.

**Closing line:** “The experiment showed me where context helps and where it doesn't. The invariant I care most about is that a failed verification never becomes a released answer.”

## Final self-check

Without reading the answer, predict the two scores after Nova-Test fails, name the independent truth source, trace the two-hop path, explain why a no-retry case withholds, and identify one result where the simpler policy tied. Then rehearse the edit under a four-minute timer.

## What changed when you tested new failures?

The diagnosis rule recognized a full missing-refund pattern. Partial omissions and swapped weeks did not match. Preferring another feed completed 3,084 of 3,840 cases, 648 more than diagnosis. Five of eight conditions target feed A, which the first analyst always uses. Different fault frequencies could reverse this ranking. There are 48 generated ledgers, not 11,520 independent datasets. If both feeds omit refunds, every policy abstains. If the verifier itself reads stale data, the experiment gives no assurance.

## A 45-second challenge for the interviewer

Open Break a feed. Ask which analyst should retry if Nova reports ₹300. Orion has a verified referral through Iris. Reveal that both read A. Switch to Vega on B and recover ₹500. In Show a loss, Nova and Vega each omit refunds locally. Orion would have succeeded. Both failures look identical to Sentinel on the first attempt.

Point to Run.verify in trustmesh/runtime.py and Planner.rank in trustmesh/agents.py. The simulation fault is private to the work step. A matching gross-only calculation is evidence for the policy, never proof of a shared cause. The comparison enumerates 16 feed assignments on a fixed ledger. A useful next experiment would independently verify feed provenance and vary whether the reference itself is stale.
