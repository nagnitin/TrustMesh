# TrustMesh

**What if two AI agents agree and both are wrong?** If both read a sales feed that dropped refunds, asking a different agent can repeat the same mistake. TrustMesh checks signed work against the source rows and can choose a replacement that uses a different feed. In [3,840 matched synthetic cases](evidence/holdout.json), that choice produced **828 more verified answers** than switching owners alone with the same retry budget.

[Live app](https://trustmesh-blond.vercel.app/) · [Demo video](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4) · [One-page overview](TrustMesh.pdf) · [Detailed guide](docs/guide.md) · [AI log](AI_LOG.md)

**Demo chapters** · 00:00 Shared mistakes · 00:17 One-gram error · 00:36 Verification and retry · 00:50 Reviews · 01:12 Impersonation · 01:21 Cold start · 01:30 HTTP analyst · 01:40 Crash recovery · 01:51 Signed ledgers · 02:13 False total · 02:24 Results · 02:37 Limitations

The [captions](docs/demo.vtt) accompany edited browser captures and synthetic narration. The demo uses fictional records and controlled attacks. On the Azure group, Nova reports **3,964.54 g**. SQLite finds **3,963.54 g**. Atlas follows a referral and retries with Orion.

The [hosted demo](deploy/README.md) uses rule-based questions. Use fictional data only. Uploads go to Vercel. For local Qwen, follow the steps below.

## Run locally

Use Python 3.12 from the repository root. Activate a virtual environment first.

```sh
python -m pip install -r requirements.txt
python start.py
```

On Windows x64, run `python install_model.py` before startup for optional local Qwen. The CSV rules work without it. Open **Network → Upload CSV**, choose [fictional-penguins.csv](fictional-penguins.csv) and ask *Average body mass by species*. Open **Run network checks** on the sample page for reviews, crash recovery, cold start and the two signed ledgers. Run `python -m unittest discover -v` to reproduce the checks.

## Try the attacks

Use the buttons under **Test this question** or the sample ledger safeguards.

| Button | What to inspect |
|---|---|
| Impersonation | Echo signs as someone else. Its signature fails. |
| Fake reviews | Two accounts lack completed assignments. Compare with the accepted requester review under Network checks. |
| Bad work | A signed but incorrect result fails the SQL check. Follow the replacement and trust changes. |

## When a second opinion repeats a mistake

Across [3,840 matched synthetic cases](evidence/holdout.json), switching owners verified 2,256 answers. Preferring another feed verified 3,084 with the same retry budget. **Break a feed → Show a loss** demonstrates when that preference hurts.

## Limitations

One local operator controls the registry and approves owners. An attacker who gets several owners approved can appear independent. Most actors share a process. The optional HTTP analyst runs separately for one request. Verification assumes intact source rows and a correct question plan. The uploaded data is local and the attack inputs are controlled fixtures. [Judging steps](JUDGING.md) · [Interview notes](INTERVIEW.md)
