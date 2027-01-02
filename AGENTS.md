# DeltaProof production

Before choosing a topic, writing a hook or preparing a release, run
.venv/Scripts/python.exe scheduler/cloud_feedback.py pull from the local
production checkout. Read scheduler/feedback/latest.json and its comparisons.
If the pull fails or the report is older than 36 hours, inspect the daily
feedback workflow status. If Google authorization expired, notify the owner
to use Reconnect DeltaProof. Continue independent work without treating
missing reports as poor results. Never print private metrics in CI.

For each format, use the most recent eligible next_test as a single creative
experiment in the next new episode. Prefer a concrete change over an inference
from small samples. Check the source scene at largest_drop_seconds before
changing pacing. Do not compare Shorts to documentaries. If evidence is
insufficient, retain the approach and vary the subject. Write the hypothesis,
target metric, source video and new episode slug to scheduler/feedback/trials.jsonl
locally. Review prior trials against the daily archives at comparable days
since release before repeating a change. Report outcomes as observations only.

Never put private reports, identifiers from OAuth, tokens, or local trial
records into Git, uploads, rendered assets or model prompts. Keep existing
public releases unchanged unless the owner directs a change. Analytics alone
must never trigger paid calls, TTS, rerenders or duplicate uploads.
