# TrustMesh

**First visit** — [Set up Python once](#start-the-console). On Windows, double-click **Open-TrustMesh.cmd** after setup. On other systems run `python start.py` with the environment active. This opens a new local session. Close the terminal to stop it.

1. Select **Run analysis**. Store C drops from ₹800 to ₹300.
2. Change A’s week 2 sales to 100.25. Run again. A now drops from ₹900 to −₹99.75, a ₹999.75 decline. Download the trace for the input rows, decisions and checks.
3. Try **Impersonation**, **Fake reviews** or **Bad work**. Each replaces the ledger with the sample and starts fresh. Press **Stop** during a run to cancel between steps.
4. Expand **Agent profiles, permissions and trust** or select **Explore network** for the graph, other questions, step controls and automated tour. To retain reputation between tasks in the detailed view, use **Next with refunds** or **Next without refunds** after completion. Those follow-ups use the sample ledger.

The live Network executes Python policies, per-run signatures and SQLite verification locally. The data, ownership and adversaries are synthetic. The simple form accepts six fixed store/week rows with amounts from ₹0 to ₹999,999.99. Use fabricated values. Each browser window on the same port shares a single run. The downloadable HTML below only replays recorded experiments. The video uses a compact presentation layout with held frames and edited timing.

## Ask Atlas with local Qwen

Windows x64 users can enable the model after the Python setup below. Close the previous server, then run these commands in the repository.

~~~powershell
.venv\Scripts\python.exe install_model.py
.venv\Scripts\python.exe start.py
~~~

The optional installer checks SHA-256 for the [llama.cpp CPU runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b13735) and [Qwen2.5 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) before use. Budget about 1.2 GB of download space. Both stay under the ignored .local-model folder. No API key is required. Subsequent launches use the local files. Without the model the ledger and attack controls still work.

When the checkbox shows **Ask Atlas**, type a question and select **Run analysis**. Try “Which store led sales in week 2?” or “Audit the total refunds for week 2”. Uncheck the box for the original decline task. The separate attack scenarios and routing experiments run fixed policies for repeatability.

One shared local model serves two roles. Atlas maps your text to one of ten tasks or asks for clarification. The analyst sees the request and refund row count and selects a direct tool or split ledgers with weekly reconciliation. Constrained decoding limits both decisions to known labels. The original parser vetoes conflicting recognized tasks and some unsupported operations. Check the displayed interpretation because a model can select the wrong valid task. SQL verifies its arithmetic, not the meaning of your question.

The model never writes SQL, signs work, awards reputation or authorizes a release. A background planning job leaves Stop available. Cancellation discards its plan even if an inference call is still finishing. The runtime and viewer bind to loopback for one trusted local user. The generated trace records the selected model, task, method and elapsed time. It omits raw question text.

Run `python -m trustmesh.model_eval` with the model installed to test the authored question suite. Run `node tests/local.cjs` against a fresh model-enabled server on 8768 with Playwright and Chrome installed.

**If two analysts use the same broken ledger, what does a second opinion buy you?**

[Download the interactive offline experiment](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh.html) and open it in a browser, or start the server below and select **Break a feed** to execute fresh runs. Pick **Show a win**, then **Show a loss**. Select **New tests** to compare results by failure, task or ledger. [Watch the captioned demo](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4).

The [local model results](evidence/local.json) cover 14 development questions and eight follow-up questions. The combined model and validation rules matched 13/14 and 7/8 respectively. Both misses asked for clarification on a valid question. This small authored check includes inputs rejected by rules before inference. It measures the complete workflow. The earlier 48-question regression suite tests the original parser separately.

## What happened on new cases?

**Preferring a different feed verified 828 more tasks than changing owners alone** at the same one-retry limit. That is a 21.56 percentage point gain in this synthetic mix. The diagnosis rule only recognized a narrow symptom.

| Condition | Owner only | Prefer a different feed | Switch on diagnosis |
|---|---:|---:|---:|
| Clean | 480 | 480 | 480 |
| Only the first analyst ignores refunds | 480 | 480 | 480 |
| Feed A loses all refunds | 240 | 420 | 420 |
| Feed A loses week 2 refunds | 240 | 420 | 240 |
| Feed A swaps weeks | 240 | 420 | 240 |
| Feed A duplicates a transaction | 240 | 420 | 240 |
| Feed A rounds gross down to whole rupees | 336 | 444 | 336 |
| Both feeds lose all refunds | 0 | 0 | 0 |
| **Verified / 3,840** | **2,256 (58.8%)** | **3,084 (80.3%)** | **2,436 (63.4%)** |

Each row contains 480 matched cases. Of 11,520 executions, zero released a wrong store or amount against an oracle computed from pre-split totals. Other runs withheld results. Gross rounding leaves refund-only tasks intact. A duplicate can invalidate row coverage even when the winning store stays the same.

We used the [unchanged routing and verifier](https://github.com/nagnitin/TrustMesh/tree/0cf7a016ced2f01efac56e6bd77f0c8311e30c8d/trustmesh) on 48 new synthetic ledgers. Six profiles cover two-store kiosks, 32-store chains, large wholesale values, heavy refunds, seasonal zeros and tied stores. Each profile has eight seeds, one per feed layout with Nova fixed on A. Each ledger supports ten task variants and eight conditions. The worker alone sees the altered view. The verifier has the original. The partial omission, week swap, duplicated row and rounding conditions were added after policy design. Clean and familiar cases serve as controls.

Every ledger profile produced identical completion totals (376, 514 and 406 out of 640). The design tests routing and fault patterns more directly than sensitivity to transaction values. The experiment favors feed diversity because most injected errors are shared. It reuses ledgers across tasks, pairs layouts with seeds and uses known fault definitions. These are descriptive totals from a post-design challenge, not independent field observations or a blind external benchmark. Both feeds failing defeats all three strategies. The original grid below gives a counterexample where switching skips a healthy analyst.

Run `python -m trustmesh.holdout` to regenerate the [case-level routes](evidence/holdout.csv) and [grouped results](evidence/holdout.json) under results/. The dashboard reads the checked-in summaries.

## Original six-row experiment

When the first analyst’s feed omitted refunds, changing owners recovered **8/16** cases. Preferring another feed after a matching diagnosis recovered **14/16**. The remaining two layouts have no alternate feed. Across all 32 feed tests, including 16 where the first analyst was unaffected, verified completions rose from 24 to 30.

| Fixed ledger, one retry | Owner only | Prefer another feed | Switch on diagnosis | Diagnosis wins / losses vs owner |
|---|---:|---:|---:|---:|
| One stale feed | 24/32 | 30/32 | 30/32 | 6 / 0 |
| One analyst adds ₹1 | 64/64 | 64/64 | 64/64 | 0 / 0 |
| Two analysts add ₹1 | 80/96 | 80/96 | 80/96 | 0 / 0 |
| Two analysts independently omit refunds | 80/96 | 80/96 | 80/96 | 6 / 6 |

The aggregate tie hides different decisions. Always switching feeds loses six previously successful tasks in the two-analyst ₹1 condition and saves six others. The diagnosis rule keeps the original route in that condition. Independent omissions still mimic a broken feed. See [every route](evidence/outages.json).

Each of four analysts can use A or B. The experiment crosses all 16 assignments with 18 fault settings and three policies. These are 864 deterministic executions on one synthetic ledger, including symmetric layouts. There were zero incorrect releases against the fixed C / ₹500 reference. This measures coverage of specified faults. It cannot estimate production reliability.

The planner only sees the previous verifier diagnosis and trusted feed labels. It keeps owner exclusion, tool checks, social tier floor and a one-retry limit. Within eligible retries it prefers an alternate feed when indicated. SQL has an independent reference copy. A feed outage is simulated by dropping refunds during worker calculation. A shared error in the reference would undermine the check.

Run `python -m trustmesh.outages` to regenerate results/outages.json and `python -m trustmesh.portable` to export results/TrustMesh.html with compact offline traces. The server returns full decision traces. The main Network workflow retains the original policy.

## Core network

**Can a familiar collaborator be the wrong choice?** Atlas picks a sales analyst through prior verified collaborations. When that analyst ignores refunds, Sentinel catches the incorrect ₹300 decline. Atlas follows a two-hop connection through Iris to Orion, who reports the independently verified ₹500 decline at store C.

This is a local multi-agent prototype with an online Bayesian ranking policy and deterministic verification for Dumroo Problem 2. All identities, transactions and calibration histories are synthetic. The basic workflow works without a cloud account, API key or model.

**[Watch or download the updated demo](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4) · [Technical walkthrough](INTERVIEW.md)**

**[Judging audit](JUDGING.md) · [One-page design and AI summary](TrustMesh.pdf) · [Full AI log](AI_LOG.md)**

The [captioned MP4](TrustMesh-Demo.mp4) records a live local run. It covers automatic discovery, impersonation, self-serving reviews, incorrect work, a two-hop recovery, the human stop control and paired experiments. It is silent and includes on-screen explanations. The recording uses a compact presentation layout and includes held frames of the live feed comparison.

## Start the console

Use Python 3.12. These commands use PowerShell from the repository root.

~~~powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest -v
.venv\Scripts\python.exe app.py
~~~

Open [the local console](http://127.0.0.1:8768). On macOS or Linux use .venv/bin/python instead. The commands below assume your virtual environment is active.

**Play judge demo** runs the normal task, impersonation, self-serving reviews, bad work and safe failure in order. It resets the current case and uses live signed calculations. Pause, resume, set 0.5× to 4× speed or stop the sequence. The tour is local and uses a fresh synthetic fixture per scene. For a single case, use these controls.

1. Run **Normal workflow**. Compare the direct collaborator with the global candidate in the Partner ranking panel.
2. Select **Bad work + recovery**. Step through the rejection and the Atlas → Iris → Orion referral. The alternative route uses the same pre-decision scores.
3. Clear **Allow retry** and run again. The system withholds the answer. Try Stop before verification to cancel without a penalty.
4. Try the two identity and review scenarios. The invalid messages are refused. A legitimate task then continues. Save trace exports a JSON record without signing keys.
5. Open **Evaluation lab** to compare errors, releases, abstentions and attempts. Expand the sequence table for seed-level evidence or download the paired JSON. Changing scenario, retry settings or resetting starts a fresh fixture.

## Ask Atlas

Enter a short English question and select **Preview task**. Check the interpreted metric and period before pressing **Run**. The example buttons populate the editor. A valid preview starts a fresh case. If clarification is needed, the old case stays intact. Next keeps the interpreted task and history while changing the refund context. Reset clears history and keeps the last valid task.

| Example question | Expected answer on the initial fixture |
|---|---|
| Which store had the largest decline in net sales? | C, ₹500 |
| Which store grew the most? | No store grew |
| Who led in net sales in week 2? | B, ₹950 |
| Which store refunded the most in week 2? | A, ₹200, tied with C |
| What were total net sales in week 1? | ₹2,900 |
| How much was refunded in week 2? | ₹400 |

Net means gross less refunds. Change is an absolute rupee difference from week 1 to week 2. Leaders and totals need a single week. Ties use alphabetical store order. The offline parser recognizes phrases, synonyms and week names. It is a bounded English grammar and can misread unfamiliar wording. Avoid percentages, filters, forecasts and mixed requests. The displayed task is the contract. Only a typed operation and week enter the signed assignment. The raw question never enters SQL or the exported trace.

The planner uses separate context estimates by operation and refund presence. The shared net-sales capability still supplies collaboration edges and calibration. Each analyst returns supporting rows and both weekly totals. Sentinel independently recomputes results in SQLite. The default decline output retains the original drop field. Other tasks use amount. Both are integer paise.

## Explore the network

Click any node or use Tab and Enter. Drag nodes to rearrange them. Plus and minus zoom around the selected node. Fit restores the layout. Teal marks the proposed or selected path, gray shows current verified relationships, blue leads to the auditor and coral marks rejected work or messages. The graph shows current reputation even when replaying an older assignment. The ranking table and removal comparison are frozen at that decision.

**Try the recovery story.** Run Bad work + recovery. Select Attempt 2 and inspect Iris. Removing Iris from that snapshot would send Atlas to Vega. The inspector recomputes eligibility and referral paths with that node unavailable, without changing a receipt. Then choose Next with refunds. Orion now has direct evidence and can win immediately. Finish that task and choose Next without refunds to see the separate context estimate. These buttons preserve the ledger across cases in memory. Save each trace before starting the next one.

**Learning model.** In the closest eligible tier, Atlas estimates success separately for transactions with and without refunds. Synthetic calibration gives a smoothed prior p. With s verified successes in n matching tasks, the posterior mean is (2p + s) / (2 + n). The two pseudo-observations are a design choice. Tier eligibility, permissions and independent checks still apply. Sentinel can identify answers that exactly match a second SQL calculation with refunds removed. No unverified message trains the estimator.

**Matched stream.** Run python -m trustmesh.learning or open the Evaluation lab. Both policies see eight standard tasks, four refund cases and two standard tasks with the same faulty analyst. Lifetime ranking made two first-choice errors and the context policy made one. Both completed all 14 tasks with recovery. This single synthetic stream illustrates behavior under a specific shift. It is separate from the original benchmark below. See [per-case decisions](evidence/learning.json).

## Reproduce from the terminal

~~~sh
python -m trustmesh.cli --ask "How much was refunded in week 2?" --scenario bad-work
python -m trustmesh.validation
python -m trustmesh.streams
python -m trustmesh.cli --scenario normal
python -m trustmesh.cli --scenario impersonation
python -m trustmesh.cli --scenario fake-reviews
python -m trustmesh.cli --scenario bad-work
python -m trustmesh.cli --scenario bad-work --no-retry
python -m trustmesh.cli --ask "How much was refunded in week 2?" --scenario bad-work
python -m trustmesh.validation
python -m trustmesh.streams
python -m trustmesh.cli --scenario normal --global-only
python -m trustmesh.cli --scenario all-fail
python -m trustmesh.cli --scenario tool-gap
python -m trustmesh.cli --stop-after 2
python -m trustmesh.evaluate --seed 42 --cases 50
python -m trustmesh.drift
~~~

The benchmark writes fresh trials.csv and summary.json to results/. The console reads the frozen [summary](evidence/summary.json). Inspect [raw runs](evidence/trials.csv) and the [shift experiment](evidence/drift.txt). Timings vary by machine.

For an optional browser smoke test, run the server on port 8768 with no active user. With Chrome and the Playwright Node package available, run `node tests/console.cjs`. This resets the local demo session. The app itself needs neither Node nor Playwright.

## How the network decides

The planner turns the task and ledger into an executable source, reduction and check list. The candidate must have access to the selected tool. Missing calculation tool limits Nova to gross totals so an input with refunds routes through Iris to Orion. The signed assignment binds the plan. On rejection the replacement computes separate gross and refund books, combines the weekly aggregates and submits the result for SQL verification and conservation checks. A worker cannot choose an easier retry path.



- **Atlas** searches direct collaborators, two-hop referrals, vetted specialists and then other registered workers. Each edge points to successful calibration or task evidence. The scheduler filters eligibility before ranking by context estimate, then sample count and ID. Lifetime mode uses (successes + 1) / (verdicts + 2). The same selector with circles disabled supplies the alternative choice.
- **Nova or Orion** computes net sales in Python using integer paise. **Sentinel**, selected under a separate owner, independently aggregates original rows in SQLite and compares totals, store, amount and row coverage. Global newcomers get an additional conservation check.
- **Recovery** excludes the failed owner and widens the search once. No qualified replacement or a second rejection yields abstention. Stop takes effect between bounded steps. Invalid messages and cancellation do not lower the victim's score.
- **Identity** uses per-run Ed25519 keys and pinned public keys. Signed results and verdicts bind a task digest, attempt, recipient roles, deadline and one-use nonce. Only a verified assignment can earn a receipt. A referral changes search order without adding reputation.

The social search draws on prior work on multi-tier emergency escalation in TrustNet. CircuitScope-style ablations inspired the comparison with circles disabled. Structured evaluation and prior work on changes in model performance across datasets motivated the fault matrix and refund shift.

## Observed outcomes

| Local fixture | Behavior |
|---|---|
| Impersonation | A test signer submits in place of Nova. Signature mismatch. Both scores unchanged at refusal. |
| Fake reviews | Echo and Echo2 try to boost Luna under the same owner. Both reviews receive no credit. No relationship is created. |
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

## Extended evaluation

**Interpretation and execution.** The [validation report](evidence/validation.json) contains 24 valid requests and 24 clarification cases. All 48 matched after development. These are regression tests, not an unseen-language accuracy estimate. A separate calculation check uses seeds 11, 42 and 97, each with ten synthetic ledgers. Every ledger is split into shuffled transactions with expected answers derived from latent values before aggregation. Ten task and period combinations run across four matched conditions.

| Condition | Correct releases | Incorrect releases | Withheld |
|---|---:|---:|---:|
| Clean | 300 | 0 | 0 |
| First worker wrong, retry enabled | 300 | 0 | 0 |
| First worker wrong, retry disabled | 0 | 0 | 300 |
| All workers wrong | 0 | 0 | 300 |

The controlled fault adds ₹1 to the reported amount. This tests verification and recovery, not arbitrary deception. In the interactive bad-work example the analyst instead omits refunds. It can be correct on a ledger without refunds.

**Paired routing experiment.** [Per-seed records](evidence/streams.json) compare lifetime and adaptive ranking for the original decline task. Seeds 100–129 each produce a 20-job sequence, with refund presence sampled at 50%. Each policy starts with its own identical registry and sees the same latent values and precomputed worker errors. A verified task can change future discovery. The equal-risk condition assigns every worker 20% error probability. With specialties, Nova and Orion have opposite 5% and 65% risks depending on context. Vega and Luna have 25% risk. The reversal condition swaps specialties after job 10.

| Condition | First errors, lifetime → adaptive | Correct releases, lifetime → adaptive | First-error reduction ± paired standard error |
|---|---:|---:|---:|
| Equal risk | 113 → 112 | 558 → 560 | 0.17 ± 1.30 pp |
| Stable specialties | 167 → 68 | 516 → 581 | 16.50 ± 2.12 pp |
| Specialties reversed | 174 → 152 | 512 → 530 | 3.67 ± 1.61 pp |

Each cell compares 600 tasks per policy. Standard errors use the 30 paired sequence differences in percentage points. No wrong releases occurred. Withheld tasks can result from missing wider-tier candidates as well as repeat failure. Equal risk showed little difference. The stable case deliberately favors a model that separates contexts. Neither population performance nor a general advantage follows from these simulations.

Fresh validation.json and streams.json go into results/. The Evaluation lab shows saved results. The original 800-run benchmark, the paired routing experiment and the task checks answer different questions and should be reported separately.

## Boundaries

All roles and disposable test keys share a trusted process. The local registry controls owners and vetting. There is no independent identity provider, remote isolation, collusion defense or general-purpose verification of free-form answers. The single-operator console shares one in-memory run across tabs. Restarting discards live state. Keep the console on loopback. No agent contacts real people, spends money or posts publicly.

See [AI usage log](AI_LOG.md) for generated work, corrections and verification.
