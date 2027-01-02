# DeltaProof production

The primary producer and scheduler are GitHub Actions channel.yml. Daily
analytics run in private-feedback.yml. Do not run parallel production,
manual upload cycles or additional narration from local automations.
For maintenance, inspect workflow status first. Use check_only=true to
verify the publisher. Never replay a locked or ambiguous YouTube insert.
Only the private encrypted cloud queue is authoritative for new episodes.
The Windows database contains legacy releases.

For local editorial analysis use scheduler/cloud_feedback.py pull and
read scheduler/feedback/latest.json. Missing data is not poor performance.
Never commit private reports, tokens, databases, or working media. Never
send metrics or credentials to editorial models. Reconnect DeltaProof
refreshes both cloud grants only if Google authorization is lost.
