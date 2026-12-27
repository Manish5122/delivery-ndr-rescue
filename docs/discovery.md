# Dellivery NDR Rescue — Discovery Note

## Users and workflow
Customers with failed delivery attempts; the 40-person NDR desk; operations leadership; TMS engineering. Today the desk calls from spreadsheets and reaches roughly 35% of customers, often after return processing has begun. The pilot polls NDR events, contacts customers in their language, collects a structured resolution, validates it, writes the outcome to the TMS and exposes the full timeline to operations.

## Success metrics
Business targets from the client brief: reduce pilot-brand RTO from 31% to below 24% within four weeks; achieve reattempt success above 70%; median resolution under two hours. Operational metrics: time-to-first-contact under 30 minutes; contact rate; resolution rate; rescue rate; TMS write failure rate; duplicate-write count (target zero); opt-out compliance; cost per rescued shipment (finance threshold ₹10).

## Scope
NDR polling with pagination and rate limits; multilingual chat in English, Hindi, Hinglish and Tamil; reattempt scheduling; address correction with pincode validation; COD-to-prepaid; RTO/refusal handling; one reminder; STOP opt-out; polite abuse closure; TMS write-back; per-shipment timeline; ops filters, conversation inspection and human takeover; evaluation on 300 labelled conversations.

## Non-scope
Refunds, discounts or free-delivery promises; repeated reminders; autonomous resolution of ambiguous disputes; replacing the TMS or courier application.

## Risks and controls
TMS 5xx/timeout: bounded exponential backoff and explicit uncertain-write state. Lost write response: stable idempotency key per logical operation. Rate limiting: token pacing below 30 requests/minute and Retry-After handling. Incorrect address: collect house number, landmark and pincode; check serviceability before write. Language errors: deterministic workflow constraints and multilingual eval. PII: redact phone/pincode from logs and LLM context. STOP: persist opt-out and block further contact. Abuse/refusal: close politely and escalate uncertain cases. Customer silence: exactly one reminder, then human queue.

## Architecture
TMS poller/API client → event deduplication → conversation state machine and language layer → customer chat channel → validated TMS command → durable event timeline → React operations console. Production deployment should use PostgreSQL for durable state, Redis for distributed rate limiting/locks and a worker queue for polling/reminders.
