# Mimbo social agent

This is a review-only pipeline. It does not have X credentials, does not send
posts or messages, and has no automatic posting schedule.

The draft command selects the latest verified descendant of the configured
live-trial root, then provides the character card, bounded evolutionary
memory and last twelve manually recorded posts to the existing model client.
One model request is used normally; one additional request is allowed after a text-validation failure, with a 65-second interval. The artifact records the source run,
champion, persona, model, request count, and available token usage. A meme
draft also exports the exact recorded champion as an SVG.

## Run on GitHub

1. Open Actions → Mimbo social drafts → Run workflow (main).
2. Choose action `draft` and kind `observation`, `diary` or `meme`.
3. Leave posted_text empty. The workflow uses the existing MEMESIS_API_KEY
   secret and configured model; no X credentials are needed.
4. Download the mimbo-draft artifact. Review post.txt, draft.json and, for
   a meme, champion.svg (convert to PNG before uploading to X).
5. If appropriate, copy the text to the Mimbo account and publish manually.
6. Run the workflow again with action `record`, and paste only the exact
   public text just posted. This commits the manually recorded text and
   timestamp to social/history.json; it does not contact X.

The manual ledger is public and is not an independent verification of X posts.
Do not record private text, secrets or unpublished drafts. The two-post UTC
daily limit applies to recorded posts; it cannot prevent unrecorded posts
or cap all manual draft requests. The similarity check detects obvious text
reuse, not every repeated idea. Draft rules restrict posts to short printable
text without links, mentions, hashtags, or cashtags. Common typographic punctuation
and line breaks are normalized; numbers used in jokes are allowed. Human review
must check factual claims, safety, accuracy and whether the attached meme
is appropriate. Character voice is fictional, not evidence of consciousness.

## Local commands

```sh
python -m scripts.social_draft draft --kind diary --out runs/social
python -m scripts.social_draft record --text "the exact public post text"
```

Configure model environment variables as in LIVE_RUN.md. No posting API
or new paid service is used. Real provider requests still count toward the
provider's existing usage limits.

Before adding an X publisher: obtain authorized user-context access,
check the platform's current rules and pricing, use a separate secret store,
implement idempotency, per-day spending caps, a kill switch and explicit
approval. Never put X credentials in Git history. No such publisher exists yet.
