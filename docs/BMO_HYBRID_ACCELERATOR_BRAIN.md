# BMO Hybrid Accelerator Brain — model and provider hub

## Goal
BMO should use task-specialized AI models and plugins rather than assume one model is best. Route chat, planning, code, product/brand creation, scripts/storyboards, image concepts, speech transcription, and future video tasks to a suitable local model or configured hosted provider.

## Hybrid design
1. Local models on Android: optional downloaded, quantized models for offline/private/lightweight tasks. Files live in app-managed storage; runtime compatibility and device limits are checked before installation.
2. Remote provider adapters: server-side connections for stronger text, image, audio, video, and specialist tasks. Secrets stay in backend secret storage, never in the APK.
3. Task router: select by capability, quality, latency, privacy, connectivity, and owner-set spend ceiling. Fall back only to compatible models and report the chosen path.
4. Model/plugin catalog: discover candidates, inspect exact model cards and licenses, check runtime and hardware, estimate download size, then offer install/enable.
5. Feedback loop: benchmark outcomes and user ratings; recommend upgrades. BMO must request explicit user approval before editing its own source code.

## Free-model discovery and download policy
- Free to download does not mean unrestricted or open source. Verify exact revision license, attribution, usage limits, and commercial/API hosting terms.
- Scan model hubs and official project catalogs periodically; never blindly download every model.
- Download only opted-in models, with storage cap, Wi-Fi-only option, battery/charging policy, and device compatibility check. Default is catalog scanning only, no unattended downloads.
- Manifest records publisher, repository/revision, exact license, checksum, size, tasks, runtime, minimum RAM/storage, install status, and verification date.
- Do not install executable plugins, runtimes, or arbitrary code as a side effect of a model download. Plugins require explicit installation and permission approval.
- Support pause/resume, cancellation, uninstall, and cleanup. Respect Android background execution and battery limits.

## Starter catalog
agency-backend/app/model_catalog.py defines task families and validation policies. It is metadata only—not an active downloader, and not proof that any model is installed or tested on the phone.

## Status
- Starter task-family catalog and license/device policy: this milestone.
- Model discovery crawler, exact license/revision validation, checksums, device benchmark, download manager, local inference runtime, and install UI: not implemented yet.
- Multi-model/plugin provider routing: architecture defined; current Creator plan provider still uses one configured OpenAI-compatible endpoint.
- Secure backend hosting, app-to-backend integration, image/video/audio providers, renderer, and YouTube OAuth/upload: separate milestones.

Hugging Face Hub provides model cards and local runtime compatibility guidance, including formats such as GGUF: https://huggingface.co/docs/hub/local-apps

Local inference avoids per-request hosted inference charges, but still uses storage, battery, and device compute.

## Live model discovery milestone

The backend now exposes authenticated `GET /api/v1/brain/discover?task=text-generation&query=...`, which queries public Hugging Face metadata and returns model cards, task tags, download/like counts, and a license tag hint. It explicitly marks licenses as unverified and downloads disabled. The Android dashboard includes a session-only backend URL/token form and displays model cards using text-safe DOM rendering. It does not save the token, download weights, or install code.

The model hub endpoint is public metadata discovery, not an allowlist or guarantee of quality, safety, free use, Android runtime compatibility, or commercial permission. Review the exact model card and dependencies. The next implementation step is device-side model download manager plus checksum/revision pinning and a tested local runtime.


Current feature branch includes the live discovery API, dashboard search UI, API tests, and long-form review fixture correction. CI must be run against the final branch tip before an APK from these commits is called verified.
