# CareerOS job screenshot intake

Local, read-only Gmail client + Tesseract OCR. No LinkedIn requests, no LLM, and no cloud compute. Captures OCR **as-is** for review, plus JSON source metadata. It neither generates nor submits applications.

## Linux setup

```sh
sudo apt install tesseract-ocr tesseract-ocr-eng
uv sync
```

In Google Cloud Console, enable the Gmail API, configure the OAuth consent screen for your Google account, and create an OAuth Client ID of type **Desktop app**. Add your Gmail account as a test user if necessary. Download its JSON file and place it here:

```sh
mkdir -p -m 700 ~/.config/careeros
# Replace ~/Downloads/client_secret_*.json with the exact downloaded file:
install -m 600 ~/Downloads/client_secret_*.json ~/.config/careeros/credentials.json
```

Optional shared configuration (`~/.config/careeros/config.toml`) for `llm_wiki_dir`, shared Gmail credentials, and tool settings (also configurable via `CAREEROS_*` environment variables or `.env`):

```toml
llm_wiki_dir = "~/llm-wiki"

[gmail]
credentials_path = "~/.config/careeros/credentials.json"
token_path = "~/.config/careeros/token.json"

[jd_intake]
output_dir = "~/careeros-job-inbox"
language = "eng"
```

Use a new private project if convenient. The first run opens your browser for Google sign-in and consent to `gmail.readonly`. Later runs refresh the saved token. This permission allows reading mail across the account; the script itself filters queries. An external OAuth application left in Google's **Testing** publishing state may get refresh tokens that expire after seven days; reauthorize or configure a suitable production consent status. Do not copy tokens to public repos or CI logs. ChatGPT's Gmail connection cannot be reused as your Python client's access token.

Official setup: https://developers.google.com/workspace/gmail/api/quickstart/python
Token expiry: https://developers.google.com/identity/protocols/oauth2#expiration

## Run

```sh
uv run careeros-jd-intake
# Or restrict an initial test to yesterday/today's screenshot messages:
uv run careeros-jd-intake --query 'from:me to:me subject:JOB has:attachment newer_than:2d'
# OCR alone:
uv run careeros-ocr ~/Pictures/job-screenshot.png > jd.txt
```

By default, the script scans self-addressed JOB emails with named image attachments from the past 30 days and saves one UTF-8 `.txt` + `.json` per attachment in `~/careeros-job-inbox/`. The JSON includes the original Gmail ID and any canonical LinkedIn job URLs found in the mail body. Files already saved for the same message and attachment are skipped, regardless of read/unread state. It doesn't mark mail read, alter labels, delete mail, or send messages. It doesn't fetch LinkedIn. If you send the exact screenshot in a different email it will be treated as a new capture; the SHA-256 in the metadata can be used to spot duplicates.

Send a scrolling screenshot from Chrome starting at the title/company and continuing through the end of the job description. Include the LinkedIn URL in the body if possible. Avoid including unrelated personal details. Raw OCR can misrecognise `AI` as `Al` or bullet symbols as letters, so review before feeding to `cv-gen`. Multiple images are saved separately in MIME order and should be combined/reviewed manually if they overlap. No inferred text or missing requirements are filled in.

Run manually or use your laptop's systemd user timer/cron after the first successful login. Run serially (avoid overlapping executions), with an absolute Python path and private output directory. Failed messages can be retried on the next run. Do not commit the output, downloaded OAuth credentials, or tokens to CareerOS's public repo.

## Offline tests

`uv run python -m unittest discover -s tests -v` tests the MIME/URL extraction, correct attachment data decoding, and idempotent output using a fake Gmail service and mocked OCR. Real OAuth login must be completed by you on your laptop. Tesseract can be verified against a screenshot using `uv run careeros-ocr path/to/image.png`.
