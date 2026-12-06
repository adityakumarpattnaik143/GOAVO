# Reality Check Sample Audit Trail (demo-2a09b837)
**Claim:** Tech headlines claimed: "OpenAI's new benchmark model cut inference costs by 50% across every task and eliminated hallucinations."

## [ROUNDED] OpenAI's benchmark cut inference costs by 50% across every task.
Primary source reported up to 47.3% lower token cost on batch-cached coding tasks; later coverage rounded 47.3% to 50% and broadened scope to 'every task'.

- **Official Model Card & Pricing Addendum** (2026-11-25) [ORIGINAL]: "Batch-cached requests showed up to 47.3% lower token cost on long-context coding tasks." — https://example.org/official/model-card-2026-11-25
- **AI Digest Weekly** (2026-11-26) [MATCHES]: "reduced batch-cached inference pricing by 47.3% on coding evals" — https://example.org/ai-digest/batch-evals
- **Daily Tech Wire** (2026-11-28) [ROUNDED]: "cut inference costs by 50% across every task" — https://example.org/daily-tech-wire/cost-drop

**Dropped Failures (Step 04 Verify):**
- Broken Syndicate Mirror (https://example.org/404-dead-mirror): Link returned HTTP 404; Date 2026-11-20 precedes primary source date 2026-11-25

## [MISQUOTED] The release eliminated hallucinations.
Original safety evaluation explicitly stated unsupported claims still occur after an 18% error reduction; viral coverage reversed this into 'eliminated hallucinations'.

- **Official Model Card & Safety Eval** (2026-11-25) [ORIGINAL]: "Factual error rates declined by 18% on SimpleQA, though unsupported claims still occur." — https://example.org/official/safety-eval-2026-11-25
- **Viral Thread Recap** (2026-11-29) [MISQUOTED]: "eliminated hallucinations completely" — https://example.org/viral-recap/no-hallucinations
