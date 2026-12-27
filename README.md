# TrustMesh

**Can a familiar collaborator be the wrong choice?** Atlas picks a sales analyst through prior verified collaborations. When that analyst ignores refunds, Sentinel catches the incorrect ₹300 decline. Atlas follows a two-hop connection through Iris to Orion, who reports the independently verified ₹500 decline at store C.

This is a local, rule-based multi-agent prototype for Dumroo Problem 2. All identities, transactions and calibration histories are synthetic. No cloud account, API key or LLM is required.

## Start the console

Use Python 3.12. These commands use PowerShell from the repository root.

~~~powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe app.py
~~~

Open [the local console](http://127.0.0.1:8765). On macOS or Linux use .venv/bin/python instead. The commands below assume your virtual environment is active.

1. Run **Normal workflow**. Compare the direct collaborator with the global candidate under “Why this agent?”.
2. Select **Bad work + recovery**. Step through the rejection and the Atlas → Iris → Orion referral. The alternative route uses the same pre-decision scores.
3. Clear **Allow retry** and run again. The system withholds the answer. Try Stop before verification to cancel without a penalty.
4. Try the two identity and review scenarios. The invalid messages are refused. A legitimate task then continues. Save trace exports a JSON record without signing keys.
5. Open **Evaluation lab** for the committed seed-42 experiment. Changing scenario, retry settings or resetting starts a fresh fixture.

## Reproduce from the terminal

~~~sh
python -m trustmesh.cli --scenario normal
python -m trustmesh.cli --scenario impersonation
python -m trustmesh.cli --scenario fake-reviews
python -m trustmesh.cli --scenario bad-work
python -m trustmesh.cli --scenario bad-work --no-retry
python -m trustmesh.cli --scenario normal --global-only
python -m trustmesh.cli --scenario all-fail
python -m trustmesh.cli --stop-after 2
python -m trustmesh.evaluate --seed 42 --cases 50
python -m trustmesh.drift
~~~

The benchmark writes fresh trials.csv and summary.json to results/. The console reads the frozen [summary](evidence/summary.json). Inspect [raw runs](evidence/trials.csv) and the [shift experiment](evidence/drift.txt). Timings vary by machine.

## How the network decides

- **Atlas** searches direct collaborators, two-hop referrals, vetted specialists and then other registered workers. Each edge points to successful calibration or task evidence. The scheduler filters eligibility before ranking by (successes + 1) / (verdicts + 2), then sample count and ID. The same selector with circles disabled supplies the alternative choice.
- **Nova or Orion** computes net sales in Python using integer paise. **Sentinel**, selected under a separate owner, independently aggregates original rows in SQLite and compares totals, store, amount and row coverage. Global newcomers get an additional conservation check.
- **Recovery** excludes the failed owner and widens the search once. No qualified replacement or a second rejection yields abstention. Stop takes effect between bounded steps. Invalid messages and cancellation do not lower the victim's score.
- **Identity** uses per-run Ed25519 keys and pinned public keys. Signed results and verdicts bind a task digest, attempt, recipient roles, deadline and one-use nonce. Only a verified assignment can earn a receipt. A referral changes search order without adding reputation.

The social search draws on prior work on multi-tier emergency escalation in TrustNet. CircuitScope-style ablations inspired the comparison with circles disabled. Structured evaluation and prior work on changes in model performance across datasets motivated the fault matrix and refund shift.

## Observed outcomes

| Local fixture | Behavior |
|---|---|
| Impersonation | A test signer submits in place of Nova. Signature mismatch. Both scores unchanged at refusal. |
| Fake reviews | Two unsolicited positive reviews receive no credit. No relationship is created. |
| Bad work | Nova-Test drops from 10/11 to 10/12. Orion completes the replacement task and rises from 5/6 to 6/7. |
| Universal failure | Both attempts fail. No result is released. |

| Correct releases per 50 | Clean | Local fails | Distant fails | All fail |
|---|---:|---:|---:|---:|
| A · Global | 50 | 50 | 0 | 0 |
| B · Social | 50 | 0 | 50 | 0 |
| C · Global with retry | 50 | 50 | 50 | 0 |
| D · Social with retry | 50 | 50 | 50 | 0 |

Each policy saw identical worlds. Both retry strategies completed 150 of 200 tasks, averaging 1.5 attempts per task. Both single-attempt strategies completed 100 of 200. No incorrect answer was released. Social routing saved one attempt when the distant specialist failed and cost one when the local worker failed. The scenarios have equal weight by construction. The audit is deterministic and the fault locations are scripted.

In a separate 40-task stream, refunds first appear at task 21. The analyst that ignores them loses first place after six wrong first attempts with lifetime scoring and one with a five-verdict window. This experiment freezes the referral topology and carries the primary workers' histories forward. It does not establish that a short window always wins.

## Boundaries

All roles and disposable test keys share a trusted process. The local registry controls owners and vetting. There is no independent identity provider, remote isolation, collusion defense or general-purpose verification of free-form answers. The single-operator console shares one in-memory run across tabs. Restarting discards live state. Keep the console on loopback. No agent contacts real people, spends money or posts publicly.

See [AI usage log](AI_LOG.md) for generated work, corrections and verification.
