# AI usage log

I used OpenAI Codex for research, assistance with the app UI and debugging code. It also helped implement the agent workflows, write and run tests, prepare documentation and record the demo.

## What changed after testing

- **Research and evaluation.** We compared retries by owner and by data feed. Two independent analyst errors exposed a case where switching feeds hurts. The demo includes that loss alongside the successful recovery.
- **Interface.** Codex helped adapt the supplied Glassy Dashboard to Network, Break a feed and Evaluation lab. Browser checks caught a navigation control that stayed disabled after reload. The controls now update together.
- **Debugging local inference.** The earlier display made it hard to distinguish a model decision from a scripted exercise. The live result now reports the two model outputs and call times. With the test model stopped, the same refund request returned an unavailable message.
- **Latest checks.** Codex helped add a repeatable comparison to Evaluation lab and record the three pages. Tests covered edited amounts, all three safeguards, cancellation and the seed 2026 comparison. The video uses example ledgers and condensed timing.

[Earlier development notes and corrections](https://github.com/nagnitin/TrustMesh/blob/6259db7002c0110ac580f7949b9b1101b0d5e61c/AI_LOG.md)

The optional Qwen model in the application is separate from the development assistance above. Its two decisions and limits are described in the [README](README.md).
