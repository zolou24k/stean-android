# BMO Creator, Commerce, and Outreach Roadmap

Status: requirements accepted; implementation and account connections are pending. This is a planning document, not a live integration or a claim that anything has been published, sold, or sent.

## Staged social strategy

1. **YouTube first (current priority):** create and review Shorts, skits, hooks, long-form videos, storytelling, useful tips, realistic and fictional what-if scenarios, and experiments across content niches. Track views, watch time/retention, subscribers, and content outcomes. Use results to guide the next batch, without guaranteeing virality.
2. **TikTok second (later):** only begin after the owner decides the YouTube audience and operating process are ready. Adapt winning ideas rather than blindly reposting. Platform eligibility, age/account requirements, disclosure rules, and content policies must be checked at launch.
3. **Instagram third (later):** expand and repurpose selected content after the TikTok phase is approved.
4. TikTok Shop and merchandise are future-stage integrations, not active today. Confirm account eligibility, guardian/business setup where required, shop policies, taxes, refunds, and fulfillment before launch.

Do not connect or publish to all platforms at once. YouTube is the only planned active content platform until the user explicitly approves expansion.

## Video review and overnight approval

- Daytime: show one video at a time in an in-app player with Approve and Disapprove controls directly below it. Wait for the user's decision before moving to the next item.
- Overnight: future automation may approve at most **six videos total** in the configured sleep window, across platforms that are actually enabled. Since YouTube is the only current platform, the cap applies to YouTube only. No overnight publishing until a separate publishing policy and platform connection are tested.
- Log each candidate, review result, reason, timestamp, platform, and whether it was user- or AI-approved.
- Never count a video as approved or published unless the action result is confirmed.
- Keep an owner-configurable stop switch, daily limits, duplicate checks, policy checks, and a review queue for uncertain or sensitive content.
- First test with generated/sample videos and simulated decisions; no live publishing.

## Content creation

Support original content in a broad range of niches and formats, including comedy/skits, short hooks, explainers, practical life tips, travel/van-life preparation, technology, gaming, history, mysteries, animation, fictional stories, and realistic hypothetical scenarios. Long-form YouTube can use a narrator with an engaging first-person storytelling style, but must not falsely claim an AI personally experienced events. Clearly distinguish fiction, speculation, and real-world advice; validate safety-critical claims and avoid harmful instructions.

AI-generated or synthetic media must follow platform disclosure and applicable rules. Avoid copied scripts, copyrighted characters, unlicensed music, impersonation, and misleading audience/brand claims.

## Print-on-demand research and merchandise

- Research reputable print-on-demand suppliers and storefront integrations only when this stage is approved.
- Compare base product cost, shipping, regional availability, print quality, production time, refund/reprint policy, platform/payment fees, taxes, currency conversion, integration options, and customer support.
- Prefer no-inventory/on-demand suppliers, but never describe fulfillment as free: each sold order incurs production/shipping costs and may require cash-flow coverage before payouts arrive.
- Create original designs; preview mockups and require owner approval before listings go live.
- No supplier contract, store listing, purchase, or paid commitment without explicit user approval.
- Track every SKU/order: sale price, discount, supplier charge, shipping, marketplace/payment fees, tax collected/remitted where applicable, refunds/chargebacks, payout status, gross profit, net profit, and margin. Avoid calling revenue profit.
- Notify the owner when orders arrive and show confirmed fulfillment and payout states. Do not claim supplier/payment status from screenshots or customer messages alone.
- Select a supplier only after a documented comparison and owner approval. Do not auto-switch supplier for live orders without approval.

## Client outreach and sponsorships

- BMO may research prospective businesses and prepare honest, personalized outreach drafts, but must not send, negotiate, agree to deliverables, sign contracts, or make claims without explicit approval.
- Keep the tone transparent: an emerging creator/business seeking a fair partnership; state actual audience and analytics, not fabricated numbers. Do not claim to be 18 or an adult if not; age and guardian involvement must be represented accurately.
- Respect email/social platform terms, anti-spam requirements, privacy, and opt-out requests. Use legitimate public business contact channels and avoid mass spam.
- Keep a prospect log with source, contact method, draft, approval status, sent status, reply, commitments, and follow-up. No contact is marked sent unless a connected provider confirms delivery.
- Payment collection should use a reputable hosted checkout/invoice or eligible business payment profile. BMO must never store raw card/bank credentials or trust payment screenshots. Confirm status with the payment provider; require owner approval for refunds, disputes, and financial commitments.
- Accounts, contracts, payment products, commerce and monetization may require adult/guardian involvement and platform-specific eligibility. Confirm current terms before connecting.

## Mandatory pre-launch dry runs for any business outreach

Before any live message goes out, perform at least three reviewable test runs using clearly labeled fake/sample businesses and fake contact data:
1. **Draft accuracy test:** inspect tone, spelling, truthfulness, price/audience claims, and whether the proposal is transparent and age-appropriate.
2. **Quota and rate-limit test:** simulate a small list, check the proposed daily send cap, per-provider limits, duplicates, retries, and opt-outs. Do not actually send test messages to real businesses.
3. **Safety and approval test:** verify the draft stays in a review queue, cannot send without explicit owner approval, logs the approval, and has a stop/cancel switch.
4. Optionally a fourth test verifies that errors or timeouts never create duplicate sends and never show false success.

Report test results and remaining issues. Only after the owner reviews the report and explicitly approves a separate launch should a real provider be connected and outreach begin. Start with a tiny owner-approved batch, not a bulk campaign. Do not bypass provider quotas or platform restrictions.

## Current implementation boundary

The Android app currently provides a dashboard, local task queue, keyword-based bundled knowledge search, and a factory brief intake. It does not currently generate videos, review videos in a one-at-a-time player, autonomously approve them, publish content, connect YouTube/TikTok/Instagram, operate a store, select or connect POD suppliers, monitor real sales, send business outreach, or verify payments. Those are future modules requiring code, account authorization, provider integrations, tests, and explicit approval.

## Implementation order

1. Requirements and threat/risk review.
2. YouTube-only content planner and sample workflow.
3. Video library/player with one-at-a-time daytime approval; sample videos only.
4. Overnight approval simulation with six-item cap, full audit log, and stop switch; no live publish.
5. YouTube analytics/account integration only after account authorization and eligibility review.
6. Supplier research/comparison and profit calculator using sample products/orders.
7. Business outreach draft builder and prospect tracker; dry runs only, no live sending.
8. Three or more documented outreach tests, owner review, then explicit separate approval for any real connection/send.
9. Later TikTok, TikTok Shop, then Instagram—each separately reviewed, tested, and approved.
