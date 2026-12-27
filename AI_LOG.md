# AI usage log

## 1. Planning and discovery
Codex helped turn the TrustNet escalation idea and CircuitScope ablations into a receipt graph, a global comparison and a synthetic sales task. Codex wrote the Python selector, independent SQLite calculation and unittest checks. The earlier plan included a web framework and a classifier. We deferred the classifier because a fixed sales question needs no intent classification. The demo uses transparent rules. The first checks compare hand calculations with Python and SQL and remove referral evidence to test routing.
The first run incorrectly expected Luna after removing the Iris edge. Orion still qualified globally with a better score. Corrected the test and added a separate exclusion check.

## 2. Identity, audit and bounded recovery
Codex implemented the local rule-based workflow, per-run Ed25519 key pairs, single-use signed results and verdicts, three isolated safety fixtures, tier escalation and operator stop. Eight unittest checks passed including tampered amounts, duplicate delivery, same-owner audit refusal and failure with retries disabled. A legitimate subsequent task can still earn credit after an invalid message is refused. The fixture actors and signing keys share a process, so this is a protocol simulation with a trusted runtime.
