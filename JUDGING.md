# Judge walkthrough

Start with the [setup and three attacks](README.md). For each CSV run, open Why these agents and save the trace. Atlas ranks eligible profiles by relationship tier and audited experience. Review ratings only break remaining ties. The sample network inspector shows permissions and owners.

## Run network checks

Each button starts an isolated check on the sample. CLI equivalents use python -m trustmesh.proof followed by the action below.

| Action | Inspect |
|---|---|
| review | A completed requester review earns a separate rating. Echo and Echo2 lack completed audits. Impersonation fails signature verification. |
| normal | First analyst runs a loopback HTTP child. Its public key arrives via the startup pipe. |
| crash | First child exits. The coordinator blocks its owner and retries once. |
| cold | No seed receipts. First success takes trust from 1/2 to 2/3. |
| team | Till and Returns sign separate columns. Verify gross less refunds against the signed row differences. |
| dishonest | A signed false refund total fails. Only Returns loses trust. |

For CSV run python -m trustmesh.proof crash fictional-penguins.csv "Average body mass by species" or replace crash with review, normal or cold. Team and dishonest always use the sales sample. The normal upload dialog uses the local analyst. Stop cancels pending interactive runs. The standalone check buttons are synchronous and have no stop control.

[Protocol tests](tests/test_protocol.py) cover denial reasons. [Routing evidence](evidence/holdout.json) measures the earlier paired experiment, not live HTTP reliability. The trusted coordinator provisions owner keys locally. This is not independent identity vetting.
