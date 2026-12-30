# BMO Business Trust and Payment Monitor (Development)

## Business sample workflow

The authenticated API can create a free demonstration sample linked to an existing prospect:

- `POST /api/v1/business/samples`
- `GET /api/v1/business/samples`
- `POST /api/v1/business/samples/{sample_id}/approve-for-manual-review`
- `GET /api/v1/business/trust-policy`

Samples must explicitly carry AI disclosure and no-fee flags. The workflow only records a draft or owner-approved-for-manual-sharing state. It does not send email, direct messages, advertisements, or publish sample material. Business permission is still required before using a business's brand assets or publishing anything. Pricing and scope must be agreed before paid work.

## Payment monitor simulator

The authenticated simulation endpoints are:

- `POST /api/v1/payments/simulated-signals`
- `GET /api/v1/payments/simulated-signals`
- `GET /api/v1/payments/monitor-capabilities`

Every accepted signal must set `simulation_only: true`. The source event ID is idempotent. A candidate match checks the simulated provider, amount, currency, and optional revenue record, but its verification status remains `unconfirmed`. It never changes a revenue record's payment status.

## Explicitly not implemented

- Android NotificationListenerService or notification permission request.
- Reading notification content or filtering real Venmo/Cash App notifications.
- Gmail connector or mailbox polling.
- Venmo, Cash App, bank, or payment processor APIs.
- QR-code display, payment links, transfers, refunds, invoicing, or live-money collection.
- Automatic payment confirmation or automatic delivery release.

A real notification or email is an alert, not settlement proof. Any future payment verification must use an official provider record and remain subject to applicable age, guardian, platform, and business requirements. Credentials and private notifications must never be pasted into chat or embedded in the APK.

## Test coverage

The test suite covers sample disclosure/no-fee requirements, manual-review-only approval, simulated signal matching, duplicate event rejection, and the invariant that simulation signals cannot mark a real invoice as paid.
