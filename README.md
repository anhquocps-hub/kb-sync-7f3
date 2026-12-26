# Support Bot Mini-Clone

Scrapes help-center articles, converts them to clean Markdown and syncs them to a Gemini File Search store once a day. A small script asks the bot questions about them.

## Setup
Needs Python 3.12+ and a [Gemini API key](https://aistudio.google.com).
```bash
pip install -r requirements.txt
cp .env.sample .env   # then add your key as API_KEY
```

## Run locally
```bash
python main.py                                  # scrape and sync
python ask.py "How do I add a YouTube video?"   # ask the bot
pip install pytest && python -m pytest          # tests, no API calls
```
With Docker (runs once, exits 0):
```bash
docker build -t mini-bot .
docker run --rm -e API_KEY=... mini-bot main.py
```
`MAX_ARTICLES` limits the run; `0` means all (~400, about an hour the first time). Docker defaults to 40.

## How it works
- **Scrape:** Zendesk API, then HTML to Markdown in `articles/`. Headings, links, code blocks and tables are kept; TIP/NOTE boxes become quotes.
- **Chunking:** 400 words with a 40-word overlap. About 90% of H2 sections fit in one chunk, and the overlap protects steps at the cut. The article URL is repeated under each H2 and H3 so that nearly every chunk carries its source (96% in a local simulation).
- **Delta:** the SHA-256 of each Markdown file is stored as metadata in the store, so the job needs no local state. A changed article is uploaded before its old copy is deleted.
- **Logs:** files embedded, chunks embedded, and added/updated/skipped/failed. The chunk count is an estimate because the API does not return it.

## Daily job
GitHub Actions is scheduled to run the container daily at 06:47 UTC: [job logs](https://github.com/anhquocps-hub/kb-sync-7f3/actions/workflows/daily.yml). GitHub may ask you to sign in to see the full log. [First cloud run](https://github.com/anhquocps-hub/kb-sync-7f3/actions/runs/51744710628), after an initial local upload of 40 articles:
```text
scraped=40
added=0 updated=0 skipped=40 failed=0
```
As of 26 Dec 2026, GitHub had not yet triggered a scheduled run, so the runs so far were started manually with the same workflow.

## Sample answer
![Assistant answering with a cited URL](screenshot.png)

Taken from `ask.py`: the AI Studio chat did not offer File Search in its Tools menu, so the store could not be attached there. The script uses the required system prompt and the same store.

## Not done
- Articles deleted from the help center stay in the store.
- No retry on rate limits during upload; failed articles are picked up by the next run.
