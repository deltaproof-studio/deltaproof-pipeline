# DeltaProof release guide

GitHub Actions runs the live queue. Keep the legacy Windows task disabled. The Windows database only represents older releases.

## Daily operation

- Daily feedback runs at 08:17 UTC. It reads YouTube Analytics and Reporting data, compares releases at the same age and saves 28 days of encrypted snapshots in R2.
- DeltaProof studio runs at 08:43 UTC. It checks the pinned @DeltaProof channel and encrypted queue. It starts production within 88 hours of the next free slot. GitHub can delay scheduled jobs.
- Long videos target Tuesday and Friday at 2 p.m. New York time. The next two days are reserved for Shorts. YouTube handles publication after accepting the schedules.
- A writer receives public source data and editorial instructions. A different model must accept the script. Code computes numeric substitutions and checks output structure. Review is fallible. Never give private metrics, access tokens or local records to editorial models.
- One cached narration supplies the main video and both Shorts. Word alignment, audio checks, rendering, captions and media inspection run on the standard Linux runner. Final uploads start private. The queue records the upload intent before YouTube insert and checkpoints the resulting ID before attaching assets or scheduling.

## Verification and costs

Run the workflow manually with its default check_only enabled for a read-only connection check. Clear check_only and select draft_only to prepare the next episode without generating audio or uploading. A successful draft is kept for the next eligible slot. Clearing both options runs the live queue.

The project must remain on the Gemini free tier. The allowlist is a snapshot of eligible model families. Check AI Studio after model or billing changes. Daily text reservations count failed attempts, use Pacific dates, limit the channel to 14 requests and separate same-model starts by at least 16 seconds. TTS uses a separate conditional R2 reservation of one new call per Pacific day. Other clients sharing the project consume their own portions of the project limits. An API quota failure cannot enable billing.

Use only standard public runners. Keep cloud storage within the account-wide free allowance. The production bucket check stops new work near its ceiling. No private reports or media should be published as Actions artifacts. Protect publisher and analytics environments with main-only deployment policies. Review any new code before allowing it on main.

## Recovery

- Pause future production by disabling channel.yml. Already scheduled releases stay on YouTube. Public repository inactivity can disable scheduled workflows after 60 days.
- An uploading checkpoint without a video ID means an ambiguous insert. Inspect YouTube Studio before reconciling. Never clear the queue or repeat the insert blindly.
- A finishing checkpoint keeps the remote ID. Resolve any permissions or media issue before resuming. An unavailable independent reviewer or failed media check holds publication.
- Keep an offline backup of the keys in the ignored secrets directory. Lost credentials may require the Reconnect DeltaProof shortcut to renew the cloud grants. Keep project billing disabled.
- Cloud queue history is authoritative. Do not resubmit an old release from the local database or restore an older checkpoint over a newer one.
