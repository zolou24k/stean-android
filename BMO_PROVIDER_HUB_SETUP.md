# BMO AI Provider Hub

## What is implemented

- Encrypted provider credential storage through `/api/v1/connections`.
- Provider route selection through `/api/v1/model-router/resolve`.
- Live text/chat invocation through `/api/v1/model-router/invoke`.
- A bounded agent worker through `/api/v1/runtime/worker/run-ai-next`.
- Creator Lab script/storyboard plan generation reads encrypted vault connections first, then existing backend environment-secret providers as fallback.

The current live adapter supports OpenAI-compatible chat-completion endpoints only. It does not yet implement native image, video, audio, embeddings, tool calling, browsing, or file-upload APIs. Those capabilities are deliberately not advertised as connected.

## Supported connection profiles

- OpenAI
- OpenRouter
- Google Gemini OpenAI-compatible endpoint
- Groq
- Together AI
- Fireworks AI
- DeepSeek
- Mistral
- xAI
- Custom OpenAI-compatible endpoint

A provider name in the list is a supported profile, not proof that an account or credential exists. A connection is ready only after a credential is securely saved and a live test succeeds.

## Required backend configuration

Set these values in the backend hosting platform's secret manager, never in the Android APK, repository, app preferences, or chat:

- `BMO_AGENCY_API_TOKEN`: a strong private API bearer token.
- `BMO_CREDENTIALS_ENCRYPTION_KEY`: a Fernet key generated with the Python cryptography library.
- `BMO_AGENCY_DATABASE_URL`: a durable database URL for production; the default SQLite file is intended for local/development use.

Generate a Fernet key on a trusted machine or deployment secret manager:

```sh
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Keep the key backed up in the hosting provider's protected secret-management system. Losing it makes previously stored credentials undecryptable. Rotating it requires a planned re-encryption migration; do not simply replace it on a live installation.

## Bare-minimum activation checklist

The goal is one short first-run setup—not a pile of separate keys. For a first usable online BMO session, the required items are:

**Backend owner/deployment setup (one-time, entered into the host's secret settings):**
1. `BMO_AGENCY_API_TOKEN` — one private bearer token shared with the Android app session.
2. `BMO_CREDENTIALS_ENCRYPTION_KEY` — one Fernet key for encrypting provider credentials.
3. `BMO_AGENCY_DATABASE_URL` — a persistent database connection; SQLite is only for development and can lose state when a host restarts or replaces its filesystem.

**Your Android setup (one-time address, token per app session):**
1. The backend's public HTTPS URL.
2. The private BMO bearer token. The app holds it in session storage and does not save it permanently.
3. One AI provider profile, its model name, and its API key entered directly into the HTTPS provider vault. The app can then run a real provider test and AI draft workflows.

That is the minimum for the current online AI/task foundation. Creator video production adds services only when you enable those features: video/image generation API, text-to-speech, FFmpeg runtime, persistent media storage, and YouTube OAuth. They are not all required just to start BMO or use text AI. The activation screen/readiness report must continue to show which capabilities are configured versus implemented; never mark a feature ready merely because a key exists.

## Safe setup sequence

1. Configure the backend token, encryption key, and durable database.
2. Deploy the backend only through the separately approved release process.
3. Open the Android command center's Model Hub and enter the private HTTPS backend URL and bearer token.
4. Select a provider profile, enter its exact model ID and official API base URL, and submit the credential directly to the HTTPS backend.
5. Confirm the key field clears and the provider appears in the connection list.
6. Run a harmless test prompt and verify a real response from the selected provider.
7. Start with a low usage limit and monitor the provider's own usage dashboard. Some providers may charge per token or request.

Do not connect a paid provider or incur charges without checking the account terms, pricing, and required adult/guardian authorization first. Never paste credentials into ChatGPT.

## API examples

All private endpoints require `Authorization: Bearer <BMO_AGENCY_API_TOKEN>`.

- `GET /api/v1/connections`: list provider metadata; secrets are never returned.
- `PUT /api/v1/connections`: save an encrypted provider credential.
- `DELETE /api/v1/connections/{provider_id}`: remove a provider.
- `GET /api/v1/model-router/capabilities`: list currently supported chat task families.
- `POST /api/v1/model-router/invoke`: invoke one configured model.
- `POST /api/v1/runtime/worker/run-ai-next?worker_id=<id>`: process one queued internal task using a configured vault provider.

The AI worker is bounded to internal drafts and task outputs. It does not publish, send messages, make purchases, pay, change accounts, deploy, or edit source code. Owner approval gates remain separate from model execution.

## Verification status

Automated tests mock the provider HTTP response to verify routing and secret handling. They do not prove a live third-party account, real provider key, paid quota, production deployment, or physical Android device works. A live connection must be tested after the owner configures an eligible provider credential in the deployed backend.
