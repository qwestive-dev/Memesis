# Railway scheduler (disabled by default)

One-shot cron task that dispatches the existing X publication workflow using a scoped GitHub token. It does not hold X OAuth or model keys, publish directly, adjust the publisher's existing budgets, or change live configuration. Use a single service with root directory `/deploy/scheduler`, Dockerfile builder, restart policy Never, cron `*/6 * * * *` (UTC). Railway cron timing may vary. Ten evenly spaced standalone publishing opportunities per hour, including overnight. Skipped runs are not backfilled.

Variables:
- `MIMBO_SCHEDULER_TOKEN`: fine-grained token for Memesis only, Actions read/write and Metadata read. Never log or commit.
- `MIMBO_SCHEDULER_MODE`: disabled (default), check (read-only eligibility check), publish (dispatch one eligible workflow).
- `MIMBO_SCHEDULER_DAILY_LIMIT`: default and maximum 240; can be reduced.
- GitHub Actions variable `MIMBO_DAILY_LIMIT` should match the scheduler's rolling daily limit. The implementation supports up to 240; the production configuration observed on January 1 retained 216 for both services. The old lifetime cap is replaced by rolling daily and clock-hour caps; use the X Developer Console spending limit for actual billing.

Start with check mode. Review the cron logs. Disable the old scheduled trigger only after Railway check is successful, then explicitly enable publish mode. The existing GitHub workflow still requires MIMBO_X_ENABLED=true and enforces cooldown, duplicate prevention, safety review, rolling daily/hourly limits, and unresolved-attempt checks. An accepted dispatch is not proof of a successful post. Do not retry ambiguous dispatches; inspect the GitHub run and ledger. Railway may require a paid plan for cron and has separate usage charges.

Run tests: `node --test scheduler.test.cjs`.
