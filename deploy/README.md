# Vercel demo

From the repository root, run `python deploy/build.py ../trustmesh-site` with a fresh output directory. Run `vercel deploy ../trustmesh-site --prod` from an authenticated Vercel CLI. Do not deploy the whole working tree. The staging script copies only application files, selected evidence, and fictional data.

This demo sends inputs to the Python function. Use only fictional values. Sales steps and CSV questions are kept in tab memory and replayed on each request, so another visitor cannot change a shared server run. Replay creates new run identifiers and signing keys. Download the final trace for a single complete run. Stop prevents further steps. Requests already sent can finish.

Uploads are limited to 1 MiB, ten questions per file. For Qwen, private processing, larger uploads, and a long-lived coordinator run the local version instead.
