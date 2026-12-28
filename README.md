# TrustMesh

Would you catch a one-gram error in 344 penguin records? In the bad-work test an analyst reports **3,701.66 g** for Adelie penguins. SQLite finds **3,700.66 g**. Atlas excludes the failed owner, follows a referral and asks another analyst to recompute the mean.

[Demo](https://raw.githubusercontent.com/nagnitin/TrustMesh/main/TrustMesh-Demo.mp4) · [One-page overview](TrustMesh.pdf) · [Detailed guide](docs/guide.md) · [AI log](AI_LOG.md)

**Demo chapters** · 00:00 One-gram error · 00:18 SQL and recovery · 00:39 Reviews · 01:00 Impersonation · 01:09 Cold start · 01:18 HTTP analyst · 01:28 Crash and retry · 01:39 Signed ledgers · 02:00 False total · 02:11 Shared feed · 02:21 Saved comparison · 02:34 Owner limitation

The [captions](docs/demo.vtt) accompany a synthetic voiceover and edited browser captures. Attack inputs are controlled. The recorded run starts with bad work on a fresh upload.

## Run locally

Use Python 3.12 from the repository root. Activate a virtual environment first.

```sh
python -m pip install -r requirements.txt
python start.py
```

On Windows x64, run `python install_model.py` before startup for optional local Qwen. The CSV rules work without it. Open **Network → Upload CSV**, choose [penguins.csv](https://raw.githubusercontent.com/mwaskom/seaborn-data/master/penguins.csv) and ask *Average body mass by species*. Open **Run network checks** on the sample page for reviews, crash recovery, cold start and the two signed ledgers. Run `python -m unittest discover -v` to reproduce the checks.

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
