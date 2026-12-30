# First live model run

The local search needs no API. To run a genuine model-backed experiment remotely,
use the manual GitHub Actions workflow. You need a chat-completions-compatible
provider account and an API key. A ChatGPT subscription is not itself an API key.

1. In the repository's **Settings → Secrets and variables → Actions**, create
   a repository secret named `MEMESIS_API_KEY`. Never add the key to a file,
   repository variable, browser script, or public message.
2. The hosted workflow uses Groq’s HTTPS endpoint, with GPT-OSS 20B as
   creator and GPT-OSS 120B as judge. Check that both are available under your
   account’s free plan before running. Optional repository variables
   `MEMESIS_MODEL` and `MEMESIS_JUDGE_MODEL` override the model IDs.
3. Keep the provider account on its free tier. Do not enable billing.
   The API key is used only in the model-run step, not the browser or ledger.
4. Under **Actions**, open **Run live model trial**, choose **Run workflow**
   on main, and start with 2 generations, seed 99. Leave publish unchecked
   if you want to review the workflow artifact first.
5. A successful two-generation run produces four model responses (one creator
   and one judge per generation). The workflow artifact is available to signed-in
   users of the public repository. Check publish only if you want the verified
   ledger committed to
   [examples/live](../examples/live). The publish job requires write access
   to main; if branch protection blocks it, the verified artifact remains
   available in the workflow run. Never publish an incomplete run as complete.

The workflow runs only by manual dispatch, with 1–20 new generations, six
candidates per population, and at most 40 successful responses plus at most two additional HTTP attempts per run. Each request caps output
at 3,000 tokens. Providers can bill for input and output tokens; set spending
controls at the provider. Calls to the same model endpoint are spaced at least 65 seconds apart in the hosted workflow. A 429 can be retried once per logical request within the shared HTTP attempt cap, honoring short Retry-After intervals (up to 120 seconds). Longer waits stop the run. Scheduled runs are opt-in; see the autonomous mode below.
The first run can fail if a model returns malformed JSON, declines the request,
or does not accept the adapter's parameters. The partial checkpoint is retained.

Use the project GitHub account rather than a personal account if you do not
want your personal GitHub username associated with public workflow activity.
Only the existing public repository identifiers, model configuration, and
experiment data appear in the ledger; provider response identifiers are hashed.

A model receives the parents and their previous feedback for generation. A
separate blinded batch supplies captions and ASCII art to the judge. The
checkpoint preserves the scores and selection; the call ledger retains decoded
responses and request bodies. No secrets are passed as prompt text.

The website includes a separate model-trials archive, with a champion
timeline, candidate rankings, judge assessments and clickable parent records.
The publish job refreshes the static data after replay verification. Redeploy
the website to see new records. The local lab remains independent and the
website does not initiate live API requests.


## Continue a lineage

Set the manual workflow's optional **resume_run** field to a published complete
trial ID and attempt (for example, `52667472897-1`). The generator continues
from its verified checkpoint with the original seed and population. The new
ledger retains the preceding requests and responses and replays the entire
lineage from generation one, with a 100-generation total cap. The new
generations input counts only additional rounds. The original archive is
unchanged. Incomplete runs cannot be resumed by this version.

The workflow supports manual trials and opt-in scheduled batches. The pace and retry cap reduce burst
traffic but do not enforce a provider-wide daily token or request quota; keep
the provider on its free plan, and avoid running unrelated jobs at the same time.


## Autonomous mode (opt-in)

The schedule runs at minute 17 every six hours. It does nothing until the
repository Actions variable `MEMESIS_AUTONOMOUS` is set to exactly `true`.
Before enabling it, run and publish a manual continuation of the chosen root
and check that the provider account remains free. The optional variable
`MEMESIS_AUTONOMOUS_ROOT` selects the root run ID and attempt; it defaults
to `52667472897-1`. The planner verifies the root and selects the longest
published verified extension with an identical checkpoint and response prefix.
Unrelated runs are ignored; exceeding 100 rounds is prevented.

Each scheduled batch adds at most two generations, with four successful
model responses and at most six HTTP attempts including retries. Four
scheduled batches per day target up to eight new rounds, not a guarantee.
GitHub can delay or skip scheduled runs, other jobs can use the same provider
quota, and a failed batch retains its artifact without publishing it as
complete. Re-runs of scheduled jobs are skipped. Disable by setting
`MEMESIS_AUTONOMOUS` to `false`; cancel any already running job separately.

A successful batch publishes its verified ledger and refreshes the website's
public static records. A separately hosted static website needs the updated
archive-sync script once; thereafter each page load checks public published
records, with a four-second timeout and the bundled records as fallback.
No visitor can trigger a model request or obtain the API key from this page.


## Evolutionary memory, protocol 1

Hosted trials now pass `--memory`. The creator receives a bounded, deterministic
summary of the full verified history: two higher-rated examples, up to two
lower-rated examples, and six past punchlines prioritized by frequency and
recency. Examples include the most recently recorded score and short feedback.
The judge remains blind to history; the call count remains two per generation,
although the creator's input tokens increase. This is retrieval from prior
records, not model retraining or a guarantee of better humor or no duplicates.

The ledger records `memory_from_generation` and the generator request includes
the exact memory payload. Continuing an old ledger activates memory only on
the next round; existing requests, scores, and ancestral checkpoints remain
unchanged. Resuming a memory-enabled ledger preserves its activation round.
Offline replay rebuilds the memory from prior generations and verifies the
recorded requests. The local CLI can opt in with `--memory` on
`scripts.live_trial`; previous ledgers remain compatible.

## Personality development, protocol 1

Hosted trials also pass `--personality`, which adds a deterministic persona
selection profile to the creator prompt and each new round. It does not alter
the judge prompt or earlier ledger entries. See [personality development](PERSONALITY.md)
for the profile definition and character-card export. Replay verifies the
recorded activation round, prompt and profile.
