# DeltaProof release guide

The production agent creates original episodes and reviews the rendered files. The queue worker can schedule reviewed releases independently. All commands below run from the repository root with the project virtual environment active.

## Setup

Install requirements.txt and scheduler/requirements-scheduler.txt and provide FFmpeg and FFprobe. Save your Desktop OAuth client in scheduler/secrets/client_secrets.json. Run the following once and choose the @DeltaProof channel.

    python scheduler/youtube_scheduler.py auth

Consent stays local. If quota is exhausted, the next eligible cycle verifies pending credentials. A different handle or channel ID stops uploads. The worker never opens a login window. Use scheduler/install_task.ps1 once on the publishing computer to register a limited, signed-in user task. Keep one authoritative scheduler database.

## Queue and review

    python scheduler/youtube_scheduler.py sync-r2
    python scheduler/youtube_scheduler.py plan
    python scheduler/youtube_scheduler.py publish
    python scheduler/youtube_scheduler.py review SLUG

Publish without --live only previews the queue. Review downloads the versioned package to scheduler/downloads and checks its hashes, duration, stream types, audio, blank frames, thumbnail and subtitles. Inspect the voice, cuts, chart claims, subtitles and covers. Only after editorial review, substitute the printed digest below.

    python scheduler/youtube_scheduler.py review SLUG --accept DIGEST
    python scheduler/youtube_scheduler.py cycle

Cycle can schedule public releases. It refreshes the queue, checks the account, reconciles remote IDs and schedules only approved packages. Main videos use Tuesdays and Fridays at 2 p.m. New York time. Each Short gets the next unoccupied non-master day. The scheduler keeps new uploads private until thumbnail and caption work succeeds. The local worker log and database stay outside Git. Pause automatic publishing by disabling both the Windows queue task and the separate studio automation. Already scheduled uploads remain scheduled on YouTube.

## Recovery

- An uploading row without an ID means the response was ambiguous. Compare YouTube Studio before any retry. Never erase the row and re-upload blindly.
- A finishing row retains the remote ID. Fix the issue with thumbnail or caption permissions and rerun cycle.
- A held row needs investigation in Studio. Do not automatically republish a video someone made private.
- A package with a different revision or file digest requires fresh review. Do not change the bytes of already scheduled releases.
- Keep the laptop online and signed in for local jobs. Once scheduling is confirmed, YouTube handles release without this computer.
