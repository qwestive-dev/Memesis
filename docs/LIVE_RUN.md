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
controls at the provider. Calls to the same model endpoint are spaced at least 65 seconds apart in the hosted workflow. A 429 can be retried once per logical request within the shared HTTP attempt cap, honoring short Retry-After intervals (up to 120 seconds). Longer waits stop the run. No scheduled spending occurs.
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

The workflow remains manually triggered. The pace and retry cap reduce burst
traffic but do not enforce a provider-wide daily token or request quota; keep
the provider on its free plan, and avoid running unrelated jobs at the same time.
