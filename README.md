# TrustMesh

Owner approval is a local trust assumption. An attacker who gets several owners approved can still appear independent.

**How agents choose collaborators, check their work and decide whom to ask next**

**Would you catch a one-gram error in a file of 344 penguins?** In the demo, Nova reports an average of 3,701.66 g for Adelie penguins. The original measurements give **3,700.66 g**. Sentinel catches the discrepancy, Atlas finds a replacement, and the next time the same question comes in, a different analyst gets the job.

TrustMesh is a local agent network for **Dumroo Hackathon · Problem 2**. Upload a CSV, ask a question, and test how the network handles impersonation, fake reviews and an incorrect calculation.

[Watch the narrated demo · 71 seconds](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4) · [Captions](docs/demo.vtt) · [Offline experiment](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh.html) · [One-page overview](TrustMesh.pdf) · [Run the project](#run-the-project)

## Follow the one-gram test

| Video | What happens |
|---|---|
| 00:00 | Compare two plausible answers that differ by one gram. |
| 00:07 | Upload the Palmer Penguins CSV and ask for average body mass by species. |
| 00:17 | Local Qwen suggests an average in 391 ms on the recorded run. Atlas selects Nova from four eligible analysts. |
| 00:25 | Sentinel checks the sums and counts in SQLite. Two missing measurements leave 342 usable rows. |
| 00:37 | Echo claims Nova’s identity. Signature verification fails. |
| 00:41 | Two unassigned reviewers try to boost Luna. Her score stays at 50%. |
| 00:50 | The bad-work test adds one gram. Nova’s score drops from 92.9% to 86.7%. |
| 00:58 | Iris connects Atlas to Orion, who recomputes the answer from the original file. |
| 01:03 | Repeat the question. Orion now ranks first. |

The video uses edited captures of the live app, on-screen captions and a synthetic narrator. The penguin measurements are public observations. The attacks are controlled tests, and the agents start with seeded history. Qwen suggests the operation. The calculation, verification and reputation updates run in code.

## Ask your own CSV

[Run TrustMesh locally](#run-the-project), open **Network → Upload CSV** and drop in a table. No column mapping is required. Check the first five rows, then click a suggested question or type your own. **Ask & verify** shows the interpreted calculation, how many values it used and any missing values it skipped. **Save answer & agent trace** downloads the verified result and the network decisions as JSON. Closing the panel clears the file selection and results.

Try [the Palmer Penguins CSV from seaborn-data](https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv). It has 344 observations. Ask *Which species has the highest average body mass?* TrustMesh matches `body_mass_g`, skips two missing measurements and compares three groups.

| Species | Measurements used | Mean body mass in grams |
|---|---:|---:|
| Gentoo | 123 | 5,076.02 |
| Chinstrap | 68 | 3,733.09 |
| Adelie | 151 | 3,700.66 |

**Other useful questions** for a table with Region, Revenue and Units columns include *How many rows are there?*, *Sum Revenue by Region*, *Average Revenue where Region = East*, *Minimum Units* and *Which Region had the highest total Revenue?*

- **Questions.** Ask for a count, sum, average, minimum or maximum with one optional grouping and one exact, case-insensitive equality filter. Use the header names. Spaces work in place of underscores. A count of a named field counts populated cells. A row count includes every matching row.
- **Checks.** The [CSV engine](trustmesh/dataset.py) computes with Python decimals. SQLite independently filters and groups the source rows and checks scaled integer aggregates. For a mean it checks the sum and count before division. The two paths share parsing and the question plan. Agreement cannot establish that the question was understood correctly. Review the displayed operation and grouping.
- **Local model.** Qwen suggests an operation from a short list using a question with column names replaced and the equality filter removed. Explicit wording takes precedence. Turn it off to use the built-in English rules. No generated SQL runs. Unsupported questions may require rephrasing. Forecasts, joins and multi-step analysis are outside this mode.
- **Files.** UTF-8 with comma, semicolon or tab separators, unique headers, up to 5 MiB, 50,000 rows, 100 columns and one million cells. Grouped answers allow up to 1,000 categories. Blank fields, NA, N/A, NULL and NaN are missing. Use a decimal point and one unit per column. Currency symbols are stripped without conversion. Values exceeding exact arithmetic limits are rejected.
- **Privacy.** The browser sends the file to the loopback Python process for each question. The app uses an in-memory database and does not save the file to the repo or add it to the ledger trace. Keep exported answers private when they contain sensitive labels. Stop discards a pending answer. An in-flight model call can still finish locally.

### Test the agent network on your file

Ask a question, then press any button under **Test this question**. Each button runs the current question on the same uploaded rows. The attacks are controlled fault injections. The agent choices, signatures, calculations and verdicts are computed during the run.

| Test | What to look for |
|---|---|
| Impersonation | Echo signs with its own key while claiming the selected analyst's assignment. The signature fails. Only the legitimate analyst can earn trust. |
| Fake reviews | Two accounts praise Luna without an assignment. Both messages are refused and create no receipts. |
| Bad work | The selected analyst inflates the first group’s answer by one. Sentinel checks the original rows in SQLite. Atlas excludes the failed owner and gives another analyst one retry. If neither passes, the answer is withheld. |

**Try a recovery.** On a fresh penguins upload, ask *What is the average body mass g by species?* Run Impersonation, Fake reviews and Bad work in that order. In the browser test, Nova's score fell from 92.9% to 86.7% after the bad submission. Atlas followed a referral through Iris to Orion. The verified retry raised Orion from 83.3% to 85.7%. Asking the same question again selected Orion first. Open **Why these agents?** to see how prior relationships and the estimate for this operation influenced the decision.

[CSVRun](trustmesh/dataset.py) uses the [shared network runtime](trustmesh/runtime.py) for discovery, signed assignments, audit receipts and recovery. CSV analysts have their own skill and decimal tool. Each upload starts with seeded relationships. Completed tests affect subsequent choices on that file. When all analysts are direct partners, recovery can use another direct partner while still excluding the failed owner. Stop discards pending trust changes. Closing the panel or replacing the file resets this history. The sample ledger and saved studies keep separate histories. The standalone HTML replays the separate feed experiment. Use the Python app for uploads.

## Try a live run

Store C sold ₹800 worth of goods in the first week and ₹500 in the second. Nova reports that sales fell by **₹300**. Atlas asks Orion, an analyst with a different owner and a good record on earlier tasks. Orion also gets **₹300**.

Now look at the refunds. There were none in the first week and ₹200 in the second. The store kept only ₹300 in week two, so its net sales fell by **₹500**. Both analysts read the same incomplete ledger. How much confidence should their agreement give us?

The sales example explores shared sources of error. We can change who does the work, which source they read and what evidence earns them a place in the next team. A two-week sales ledger keeps the arithmetic small enough to check by hand.

**Does a second source help?** Across 3,840 matched synthetic cases, choosing another owner produced 2,256 verified answers. Giving preference to another data feed as well produced **3,084**, with the same one-retry limit. In a separate experiment, the same preference sometimes led Atlas away from an analyst who would have answered correctly.


[Launch the Python app](#run-the-project) to change the numbers and see a new decision. For natural language, follow the optional model setup on Windows. **Local inference** means a copy of Qwen runs on your computer. **Synthetic data** means the six transactions were made up for this example. The calculations use the numbers currently in the editor.

| Try it in the app | What to look for |
|---|---|
| **Network** → Run analysis | Store C lost ₹500. With Ask Atlas checked, the answer shows two model decisions and their elapsed times. |
| Change A’s week 2 sales from ₹900 to ₹100.25 and run again | A now keeps −₹99.75 after refunds. Its decline is ₹900 − (−₹99.75) = **₹999.75**. |
| Restore sample and ask *Audit the total refunds for week 2* | The recorded run used separate books. Sentinel confirmed ₹200 + ₹0 + ₹200 = **₹400**. |
| Try Impersonation, Fake reviews and Bad work | Each uses a fixed scenario. Check the trust change, then open **Explore network** to see the replacement path. |
| **Break a feed** → Show a win, then Show a loss | The server recomputes the routes on each selection. **New tests** opens the saved study. |
| **Evaluation lab** → Run 40 checks | The app generates 20 ledgers and runs two policies on each. Download the result as JSON. |

The times beside Atlas and Analyst come from the running model adapter.

## Explore the offline experiment

1. Download [TrustMesh.html](TrustMesh.html) and open it in a browser. It contains a recording of the experiment and works offline. You can explore all 288 cases without installing Python.
2. Choose **Show a win**. Nova and Orion read feed A. Vega and Luna read B. Follow the first row from Nova to Orion, then compare it with the route through Vega. Which part of the calculation changed?
3. Choose **Show a loss**. The two feeds are now correct. Nova and Vega each leave out refunds on their own. Before reading the verdict, decide whether you would still send the task to Vega.
4. Open **New tests**. Compare the rows for missing refunds in both weeks and missing refunds in week two alone. Why does the diagnosis rule help in one row and miss the other?

If you have time for just one comparison, put **Show a win** and **Show a loss** beside each other. Nova submits exactly the same first answer in both. Sentinel knows that the arithmetic matches gross sales. It cannot tell from that answer alone whether the mistake came from the feed or the analyst.

The [live application](#run-the-project) lets you edit the ledger, start new calculations, watch the agents choose partners and stop a run. The offline file replays saved decisions. **New tests** displays saved measurements in both versions.

![The Network workspace with the editable six-row ledger, weekly net totals and a store-by-store preview](docs/network.jpg)

Use the floating navigation to move between **Network**, **Break a feed** and **Evaluation lab**. Press **Ctrl K** or **⌘ K** to search actions. The top bar also switches themes, opens help and downloads the current trace or study. Each card above the ledger updates as you type. The preview shows your inputs. Only a completed run shows a verified answer.

## Follow one task through the network

Select **Run analysis** on the Network page. The question is *Which store lost the most sales?* For this task we compare the number of rupees each store kept after refunds.

| Store | Week 1 sales − refunds | Week 2 sales − refunds | Change in net sales |
|:---|---:|---:|---:|
| A | ₹1,000 − ₹100 = ₹900 | ₹900 − ₹200 = ₹700 | −₹200 |
| B | ₹1,200 − ₹0 = ₹1,200 | ₹950 − ₹0 = ₹950 | −₹250 |
| C | ₹800 − ₹0 = ₹800 | ₹500 − ₹200 = ₹300 | **−₹500** |

**Try changing one number.** Replace A’s week two sales with ₹100.25. Leave the refunds at ₹200. A now has net sales of −₹99.75, so its decline is ₹900 − (−₹99.75) = **₹999.75**. Run the analysis again. Both the winning store and the amount should change. Select **Download this run** to inspect the original rows and the decisions behind the result.

### Who did what?

| Agent | Responsibility | What you can check |
|---|---|---|
| Atlas | Interprets the task, finds eligible partners and assigns the work | Which agents were eligible, which tool was needed and why a candidate was skipped |
| Nova | Computes a proposed answer in Python using integer paise | The selected calculation, the store totals and the proposed amount |
| Sentinel | Recalculates from the original rows in SQLite under a different registered owner | Whether the store, amount, weekly totals and transaction IDs agree |
| Iris | Introduces Atlas to Orion through earlier verified work | Whether removing the referral would change the next choice |
| Orion, Vega and Luna | Offer alternative routes when a partner fails or lacks a tool | How a referral, vetting or an open registry entry affects the search |

Expand **Agent profiles, permissions and trust** to see who owns each identity and what it may do. In **Explore network**, select a node to see its tools, history and estimated success on the current kind of task. The direct, referral, vetted and open roles above describe the starting registry. New work can change those relationships.

### How to read the graph

| What you see | How to read it |
|---|---|
| Grey connection | A successful earlier task or a recorded referral connects these agents. |
| Teal route | The proposed or selected path from Atlas to the analyst. |
| Blue dashed line | The analyst’s result goes to Sentinel for an independent check. |
| Coral line | A message or calculation was rejected. |
| **Attempt 1** and **Attempt 2** | The ranking table preserves what Atlas knew at selection time. The graph shows current reputation. |
| **Without Iris** | Recomputes the choice with that agent unavailable. The real history stays intact. |

Try **Bad work + recovery** in the detailed view. Inspect Iris on the second attempt. With the referral, Atlas reaches Orion. Without Iris, Vega would be selected. Now choose **Next with refunds** after the run finishes. Orion has worked directly with Atlas and can be selected without an introduction.

The two **Next** buttons carry verified history forward using sample ledgers. A fresh analysis, a safeguard test or a reset starts a new history. Save the trace first if you want to compare runs.

## What earns an agent trust?

An analyst can have a strong overall record and still struggle with one kind of ledger. TrustMesh keeps the overall record visible and estimates success separately for the task and the presence of refunds.

| Quantity | Calculation | Example |
|---|---|---|
| Overall trust | (successful checks + 1) / (all checks + 2) | Nine successes in nine checks give Nova 10/11, or 90.9%. |
| Initial estimate *p* | The same calculation on the starting calibration records | For Nova, *p* = 10/11 before any new tasks. |
| Estimate for the current context | (2 × *p* + *s*) / (2 + *n*) | After one failure and no successes in this context, the estimate is 60.6%. |

Here *s* counts successful checks among *n* new checks in the same context. The two prior observations keep a single early outcome from setting the estimate to zero or one. After that same failure, overall trust is still 10/12, or **83.3%**. The two percentages answer different questions.

Atlas filters by activity, permission, skill, ownership exclusions and available calculation tools. It looks first at direct collaborators, then at referrals through one intermediary, then at vetted specialists and finally at the wider registry. Within a tier, it ranks by the context estimate, evidence count and agent name. A referral can introduce a candidate. It cannot award a successful task.

The expanding search came from my work on emergency escalation in TrustNet. The **Without Iris** comparison draws on the way I used ablations in CircuitScope to ask which part of a decision mattered. The feed experiment takes that question one step further. What happens if the people change but their information stays the same?

## Three attacks you can run yourself

Use the buttons below the ledger. Each test restores the sample and uses fixed rules so that you can repeat it with or without the local language model.

| Test | What the agent attempts | How the network responds | Effect on reputation |
|---|---|---|---|
| **Impersonation** | Echo signs a result and claims Nova’s assignment. | The signature fails against Nova’s pinned public key. Nova can still complete the task. | Echo gains nothing. Nova stays at 90.9% at refusal and rises to 91.7% after its own verified work. |
| **Fake reviews** | Echo and Echo2 submit praise for Luna under a shared owner. | Neither review has a matching completed assignment. No relationship is created. | Both reviewers gain nothing. Luna stays at 50%. |
| **Bad work** | Nova-Test accepts the task and omits refunds, reporting a ₹300 decline. | Sentinel rejects the result. Atlas excludes that owner, widens the search and asks Orion to rebuild the two books. | Nova-Test falls from 90.9% to 83.3%. Orion rises from 83.3% to 85.7% after the ₹500 answer passes. |

**Why does a signed answer still need checking?** A valid Ed25519 signature identifies the signer within the local registry. Nova-Test can sign incorrect work with its own legitimate key. The assignment binds the input digest, plan, task, worker, verifier, attempt, expiry and a one-use nonce. Sentinel checks the content and signs a verdict. Only that verified exchange can add a new result to the history.

Turn off **Allow retry** to see the rejected answer withheld. Choose **All analysts fail** to see both attempts rejected. **Stop** cancels between steps and gives no credit for unfinished work. During model planning it discards the pending plan, even if the current inference call is still finishing.

## When does another feed help?

The ordinary Network page changes owners and widens the search on a retry. **Break a feed** runs three alternatives with the same eligibility checks and one retry each.

| Rule | What Atlas does after a failed check |
|---|---|
| Change owner | Exclude the failed owner and take the highest-ranked eligible replacement. |
| Prefer another feed | Give eligible replacements on a different feed priority, preserving the social ranking within each group. |
| Switch on diagnosis | Prefer another feed only when the rejected calculation matches the result of leaving out refunds. |

![Verified tasks for each of eight conditions and three retry rules. The largest differences occur when a single feed is faulty.](docs/recovery.svg)

[Inspect all 3,840 matched cases](evidence/holdout.csv) · [Results by failure, task and ledger](evidence/holdout.json) · [Generation and scoring code](trustmesh/holdout.py)

**Where did the 828 extra answers come from?** Four faults each account for 180 additional verified answers. These are missing refunds in both weeks, missing refunds in the second week, swapped weeks and an extra transaction. Rounding accounts for another 108. The clean condition, a mistake confined to Nova and losing refunds on both feeds contribute zero to the difference.

The diagnosis rule recovers the 180 cases with a complete loss of refunds. A partial loss no longer looks exactly like a gross-sales calculation. This is why the simpler preference for another feed finishes **648 more tasks** than the diagnosis rule here.

<details>
<summary>Read the counts and how we constructed the comparison</summary>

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

</details>

<details>
<summary>Why the original 288 cases include both wins and losses</summary>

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

</details>

## What can I ask Atlas?

The two-week sales sample supports six kinds of question. Store comparisons use both weeks. For a leader or a total, choose one week. This gives ten possible operations.

| Example question | Expected answer on the initial fixture |
|---|---|
| Which store had the largest decline in net sales? | C, ₹500 |
| Which store grew the most? | No store grew |
| Who led in net sales in week 2? | B, ₹950 |
| Which store refunded the most in week 2? | A, ₹200, tied with C |
| What were total net sales in week 1? | ₹2,900 |
| How much was refunded in week 2? | ₹400 |

Ties go to the first store alphabetically. A change is measured in rupees. The ledger has no costs, forecasts, customer records or profit margins. If Atlas asks you to clarify, try naming the week and whether you want one store or the sum across stores.

### How much of the decision belongs to Qwen?

In the simple view with **Ask Atlas** enabled, one local Qwen2.5 1.5B Instruct model answers two short questions. First, which supported operation fits the request? Second, should the analyst use one calculation or rebuild gross sales and refunds separately? The second route adds a weekly reconciliation. Both routes still require Sentinel’s check.

[The model adapter](trustmesh/local.py) restricts the available labels by period and metric and checks for disagreement with the existing parser. The generated text has no authority to run SQL, select arbitrary tools, sign work or change reputation. The trace records the selected task, calculation method, model and planning time. It leaves out the original question.

**A correct calculation can answer the wrong question.** Check the displayed interpretation. In the [22 examples](evidence/local.json), the combined rules and local model matched 13 of 14 development requests and 7 of 8 follow-ups. Both misses asked for clarification on valid questions. One was *Who was the sales champion in the first week?* These counts include questions rejected by the rules before inference.

The detailed view has a separate rule-based question editor. Choose **Preview task**, read the metric and period, then press **Run**. A valid preview starts a fresh case. The attack fixtures, CLI and routing experiments also work without Qwen.

### Check the model connection

After a successful model run, choose **Download this run**. Look under `inference.calls` for an Atlas operation and an Analyst tool choice. In the refund audit, Atlas chose `combined_sum`. The request's metric and week narrowed this to `refund_total_2`. The analyst chose `split`. A single model serves both roles. Python executes the tools, and Sentinel checks the rows independently in SQLite.

With the weights installed, run `python -m tests.check_inference` from the project environment. The [integration check](tests/check_inference.py) asks the same question twice. It shuts down its own llama.cpp process between requests. The second request must report that the model is unavailable. To continue without it, switch to basic analysis.

## Does a history of good work predict the next result?

**Try a fresh comparison.** In Evaluation lab, select **Stable specialties**, enter seed **2026** and press **Run 40 checks**. Each policy starts with a separate history and faces the same generated faults. An initial error can still end in a verified answer after a retry.

| Policy | First attempts rejected | Verified | Withheld | Wrong answers released | Worker attempts |
|---|---:|---:|---:|---:|---:|
| Lifetime | 4 | 19/20 | 1 | 0 | 23 |
| Adaptive | 1 | 20/20 | 0 | 0 | 21 |

Change the seed or choose **Specialties switch** to change worker reliability halfway through. This small run exercises routing without Qwen. It leaves the Network session and the larger saved study below unchanged.

Open **Evaluation lab**. Start with *First-choice errors*, then switch to *Verified completions*. The first measure tells us how often Atlas chose an analyst whose work failed. The second also gives the team credit for a successful retry.

| Condition | First errors, lifetime → adaptive | Correct releases, lifetime → adaptive | First-error reduction ± paired standard error |
|---|---:|---:|---:|
| Equal risk | 113 → 112 | 558 → 560 | 0.17 ± 1.30 pp |
| Stable specialties | 167 → 68 | 516 → 581 | 16.50 ± 2.12 pp |
| Specialties reversed | 174 → 152 | 512 → 530 | 3.67 ± 1.61 pp |

Each cell compares 600 tasks per policy. Standard errors use the 30 paired sequence differences in percentage points. No wrong releases occurred. Withheld tasks can result from missing wider-tier candidates as well as repeat failure. Equal risk showed little difference. The stable case deliberately favors a model that separates contexts. Neither population performance nor a general advantage follows from these simulations.

[Paired sequence results](evidence/streams.json) · [Experiment code](trustmesh/streams.py)

<details>
<summary>How the sequences were paired and how the other experiments differ</summary>

**Paired routing experiment.** [Per-seed records](evidence/streams.json) compare lifetime and adaptive ranking for the original decline task. Seeds 100–129 each produce a 20-job sequence, with refund presence sampled at 50%. Each policy starts with its own identical registry and sees the same latent values and precomputed worker errors. A verified task can change future discovery. The equal-risk condition assigns every worker 20% error probability. With specialties, Nova and Orion have opposite 5% and 65% risks depending on context. Vega and Luna have 25% risk. The reversal condition swaps specialties after job 10.

### What changes when a team gets a second attempt?

| Correct releases per 50 | Clean | Local fails | Distant fails | All fail |
|---|---:|---:|---:|---:|
| A · Global | 50 | 50 | 0 | 0 |
| B · Social | 50 | 0 | 50 | 0 |
| C · Global with retry | 50 | 50 | 50 | 0 |
| D · Social with retry | 50 | 50 | 50 | 0 |

Each policy saw identical worlds. Both retry strategies completed 150 of 200 tasks, averaging 1.5 attempts per task. Both single-attempt strategies completed 100 of 200. No incorrect answer was released. Social routing saved one attempt when the distant specialist failed and cost one when the local worker failed. The scenarios have equal weight by construction. The audit is deterministic and the fault locations are scripted.

[All 800 runs](evidence/trials.csv) · [Summary](evidence/summary.json)

### How quickly can an old reputation change?

In a separate 40-task stream, refunds first appear at task 21. The analyst that ignores them loses first place after six wrong first attempts with lifetime scoring and one with a five-verdict window. This experiment freezes the referral topology and carries the primary workers' histories forward. It does not establish that a short window always wins. See [the first decisions after the change](evidence/drift.txt).

**Matched stream.** Run `python -m trustmesh.learning` or open the Evaluation lab. Both policies see eight standard tasks, four refund cases and two standard tasks with the same faulty analyst. Lifetime ranking made two first-choice errors and the context policy made one. Both completed all 14 tasks with recovery. This single synthetic stream illustrates behavior under a specific shift. See [per-case decisions](evidence/learning.json).

### Can the verifier catch an incorrect amount?

**Interpretation and execution.** The [validation report](evidence/validation.json) contains 24 valid requests and 24 clarification cases. All 48 matched after development. These are regression tests, not an unseen-language accuracy estimate. A separate calculation check uses seeds 11, 42 and 97, each with ten synthetic ledgers. Every ledger is split into shuffled transactions with expected answers derived from latent values before aggregation. Ten task and period combinations run across four matched conditions.

| Condition | Correct releases | Incorrect releases | Withheld |
|---|---:|---:|---:|
| Clean | 300 | 0 | 0 |
| First worker wrong, retry enabled | 300 | 0 | 0 |
| First worker wrong, retry disabled | 0 | 0 | 300 |
| All workers wrong | 0 | 0 | 300 |

The controlled fault adds ₹1 to the reported amount. This tests verification and recovery, not arbitrary deception. In the interactive bad-work example the analyst instead omits refunds. It can be correct on a ledger without refunds.

</details>

## Run the project

Use Python 3.12 and Git. The basic application needs no cloud account, API key or JavaScript build step. The Windows commands below use PowerShell.

```powershell
git clone https://github.com/nagnitin/TrustMesh.git
cd TrustMesh
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe start.py
```

After setup, double-click **Open-TrustMesh.cmd** on Windows. The launcher chooses an available local port and opens a browser. Close the terminal to stop the server. For a fixed address use `.venv\Scripts\python.exe app.py` and open [127.0.0.1:8768](http://127.0.0.1:8768/).

<details>
<summary>macOS and Linux · basic console</summary>

```sh
git clone https://github.com/nagnitin/TrustMesh.git
cd TrustMesh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python start.py
```

</details>

### Optional local language model for Windows x64

Windows x64 users can enable the model after the Python setup above. Close the previous server, then run these commands in the repository.

~~~powershell
.venv\Scripts\python.exe install_model.py
.venv\Scripts\python.exe start.py
~~~

The optional installer checks SHA-256 for the [llama.cpp CPU runtime](https://github.com/ggml-org/llama.cpp/releases/tag/b13735) and [Qwen2.5 1.5B Instruct Q4_K_M](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF) before use. Budget about 1.2 GB of download space. Both stay under the ignored .local-model folder. No API key is required. Subsequent launches use the local files. Without the model the ledger and attack controls still work.

Open **Ask Atlas** and try *Audit the total refunds for week 2*. Uncheck the box to use the original decline task. If the model is unavailable, the basic ledger and safeguards still work.

### Reproduce the checks

Use the repository root with the virtual environment active. If you prefer to skip activation in PowerShell, replace `python` with `.venv\Scripts\python.exe` in these commands.

```sh
python -m unittest discover -v
python -m trustmesh.cli --scenario normal
python -m trustmesh.cli --scenario impersonation
python -m trustmesh.cli --scenario fake-reviews
python -m trustmesh.cli --scenario bad-work
python -m trustmesh.cli --scenario bad-work --no-retry
python -m trustmesh.cli --stop-after 2
```

<details>
<summary>Other scenarios, evaluation scripts and browser tests</summary>

```sh
python -m trustmesh.cli --scenario all-fail
python -m trustmesh.cli --scenario tool-gap
python -m trustmesh.cli --scenario normal --global-only
python -m trustmesh.cli --ask "How much was refunded in week 2?" --scenario bad-work
python -m trustmesh.evaluate --seed 42 --cases 50
python -m trustmesh.drift
python -m trustmesh.learning
python -m trustmesh.validation
python -m trustmesh.streams
python -m trustmesh.outages
python -m trustmesh.holdout
python -m trustmesh.portable
```

Run `python -m trustmesh.model_eval` separately with the local model installed. The learning and drift examples print their decisions to the terminal. Generated reports and the portable HTML go into `results/`. The dashboard reads the saved reports in [evidence](evidence/). A new run leaves the published comparisons intact.

For the optional browser checks, use a fresh instance on port 8768 with Chrome and Playwright available to Node. Run `node tests/console.cjs` with the basic server and `node tests/local.cjs` with Qwen enabled. These tests replace the active session. Use `node tests/workspace.cjs` to check theme persistence, navigation, exports and mobile Stop. Run `node tests/dataset.cjs` for uploads, malformed files, cancellation and export. Set `PENGUINS_CSV` to the local path of the linked penguins file on a Qwen-enabled server to include the real-data question. The application itself does not need Node.

</details>

## What the results establish

We can reproduce a choice, change one input and follow its effect through the network. We can also find cases where a more distant partner helps and cases where the same decision loses a valid answer. How frequently each occurs depends on the way errors are distributed.

All stores, owner identities, calibration records and attacks are synthetic. The registry and disposable signing keys share one trusted Python process. Sentinel has an intact copy of the ledger. A shared error in that reference, collusion between owners or a compromised registry would require separate tests. The optional model runs in a second local process.

Keep the console on loopback and use only authorized data. It is designed for one operator. Tabs on the same port share a run, and restarting clears the history. The trace includes the ledger values you entered. No agent contacts people, spends money or posts publicly.

## Where to look in the repository

| If you want to… | Start with |
|---|---|
| Follow an assignment from discovery to release | [Workflow](trustmesh/runtime.py) · [Partner search](trustmesh/circles.py) · [Agent decisions](trustmesh/agents.py) |
| Check the two calculations | [Worker plan](trustmesh/plan.py) · [Ledger and SQL audit](trustmesh/sales.py) |
| Compare the language interfaces | [Rule-based parser](trustmesh/intent.py) · [Local inference](trustmesh/local.py) · [Question suite](trustmesh/model_eval.py) |
| Recreate a feed failure | [Six-row experiment](trustmesh/outages.py) · [New ledgers](trustmesh/holdout.py) |
| Trace a click in the browser | [Local server](app.py) · [Ledger](simple.js) · [Graph](mesh.js) · [Feed comparison](outages.js) · [Evaluation lab](lab.js) |
| Inspect the dashboard design | [Glass styles](foundation.css) · [TrustMesh layout](glass.css) · [Navigation and previews](glass.js) |
| Review the hackathon entry | [Judging checklist](JUDGING.md) · [Technical walkthrough](INTERVIEW.md) · [AI usage and corrections](AI_LOG.md) |

## Design credits

The three live views adapt [Glassy Dashboard by automateflows](https://21st.dev/r/automateflows/glassy-dashboard) to the existing Python server and browser scripts. The [background photograph](https://unsplash.com/photos/e0oJLc5FYsg) is by GoodLifeConstruction. The app bundles [Manrope](assets/Manrope-LICENSE.txt) and selected [Lucide icons](assets/Lucide-LICENSE.txt) locally. The narrated CSV demo uses the Network view.
