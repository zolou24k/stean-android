# BMO Provider Hub — fast, safe multi-provider setup

## The low-effort route

1. Create **one OpenRouter account/key** to access a broad catalog of hosted models through a single OpenAI-compatible API endpoint. This is a gateway, not a bundle of direct provider accounts; model availability, pricing, limits, and terms vary.
2. In BMO's **backend hosting secret/environment settings**, set:
   - `BMO_OPENROUTER_API_KEY` = your key
   - `BMO_CREATOR_API_BASE` = `https://openrouter.ai/api/v1`
   - `BMO_CREATOR_MODEL` = a model ID chosen from the gateway's current catalog
3. Restart/redeploy the backend and run a test plan request. The Android app does not receive the key.

## Direct providers supported by the status inventory

BMO's provider hub recognizes these backend secret names (readiness only; this is not a claim that every provider has been wired into every feature):

| Provider | Secret name | API base |
|---|---|---|
| OpenAI | `BMO_OPENAI_API_KEY` | `https://api.openai.com/v1` |
| OpenRouter | `BMO_OPENROUTER_API_KEY` | `https://openrouter.ai/api/v1` |
| Google Gemini compatible endpoint | `BMO_GEMINI_API_KEY` | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Groq | `BMO_GROQ_API_KEY` | `https://api.groq.com/openai/v1` |
| Together AI | `BMO_TOGETHER_API_KEY` | `https://api.together.xyz/v1` |
| Fireworks AI | `BMO_FIREWORKS_API_KEY` | `https://api.fireworks.ai/inference/v1` |
| DeepSeek | `BMO_DEEPSEEK_API_KEY` | `https://api.deepseek.com/v1` |
| Mistral | `BMO_MISTRAL_API_KEY` | `https://api.mistral.ai/v1` |
| xAI | `BMO_XAI_API_KEY` | `https://api.x.ai/v1` |
| Custom compatible endpoint | `BMO_CUSTOM_COMPAT_API_KEY` | Set `BMO_CUSTOM_COMPAT_API_BASE` |

## Bulk setup / key management

- Use your hosting provider's **secret manager** and paste keys there individually; many platforms support importing a dotenv file or setting multiple environment secrets in one batch. Never commit a real `.env` file.
- BMO's authenticated `GET /api/v1/providers/status` reports provider names, configured/not-configured status, and environment variable names only. It does **not** return secret values.
- Do not paste keys into ChatGPT, app source, Android assets, GitHub issues, or logs. If a key was exposed, revoke and replace it.
- An aggregator key reduces account/key chores, but does not make models free, grant access to every model, or remove provider limits.
- The status inventory is not yet an automatic installer or universal router. Existing Creator plan generation currently uses the single OpenAI-compatible configuration `BMO_CREATOR_API_KEY`, `BMO_CREATOR_API_BASE`, and `BMO_CREATOR_MODEL`; configure the gateway there for the quickest current path.
- Local model weights are separate downloads and can be several GB each. BMO should check model license, file integrity, available storage, memory/runtime compatibility, and user confirmation before downloading. Android phone performance/battery varies; do not bulk-install huge models blindly.

## Current capability boundary

Provider status and setup guide are being added now. This does not provision accounts, create keys, run cloud deployment, download weights, or automatically switch the Creator runtime between all listed providers.


## Automatic provider failover

Creator plan generation now tries configured OpenAI-compatible providers in priority order and falls through on request errors, timeouts, rate limits, or invalid responses. Set `BMO_PROVIDER_ORDER` as comma-separated IDs; default order is `openrouter,openai,groq,together,fireworks,deepseek,mistral,xai,gemini,custom,legacy_creator`. Providers without keys are skipped. It stops at the first valid plan and records `provider_used` and `provider_failover` in the provider result. This is text-plan routing only; separate image/video/audio, browsing, and task-specific integrations remain to be built.

For each supported provider set its backend secret key, optional base URL, and model ID using the `BMO_<PROVIDER>_API_KEY`, `BMO_<PROVIDER>_API_BASE`, and `BMO_<PROVIDER>_MODEL` variables (provider-specific prefixes shown in the provider table above). OpenRouter is the easiest single-key multi-model gateway, but model use can cost money and has account limits. Never put keys in the APK, source control, or chat. The user must create/authorize accounts and supply keys; BMO cannot provision them automatically.

Failover is currently request-by-request, without persistent provider health scoring or cost/quality benchmarking. Local model weights are separate from hosted APIs and still need a safe download manager, license checks, storage/runtime checks, integrity validation, and explicit install approval.
