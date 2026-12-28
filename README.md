# Shop database chat

**Candidate — Kavin S**

Ask questions about the supplied shop in English. A small Python server serves one page at http://127.0.0.1:8501/. Each browser tab keeps its own conversation. New chat clears it.

## Windows PowerShell

Use Python 3.12 and Ollama. Run from the project root. If you already have Python, use its executable in place of `python` if needed.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --no-index -r requirements.txt
.\.venv\Scripts\python.exe database.py
.\.venv\Scripts\python.exe -m unittest -v
```

The application has no third-party Python dependencies. The repository excludes the Python environment. On Windows x64 without Python, use these commands in place of the first command above, then continue with the pip, database and test commands.

```powershell
New-Item -ItemType Directory -Force .tools
curl.exe -fsSL https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip -o .tools/uv.zip
Expand-Archive .tools/uv.zip .tools -Force
$env:UV_PYTHON_INSTALL_DIR="$PWD\.tools\python"
.\.tools\uv.exe venv --python 3.12 --seed
```

### Start Ollama

Ollama and its weights are excluded from Git. Extract the [Windows x64 release](https://github.com/ollama/ollama/releases/download/v0.40.26/ollama-windows-amd64.zip) into .tools with ollama.exe alongside lib. Alternatively use the [Windows installer](https://ollama.com/download/windows), substitute `ollama` for `.\.tools\ollama.exe` and skip the server launch if Ollama is already running locally. For the portable setup run the following once per server start.

```powershell
$env:OLLAMA_MODELS="$PWD\.tools\models"
$env:OLLAMA_NO_CLOUD="1"
$env:OLLAMA_HOST="127.0.0.1:11434"
Start-Process -WindowStyle Hidden -FilePath .\.tools\ollama.exe -ArgumentList serve -RedirectStandardError .tools\serve.log
Start-Sleep 4
.\.tools\ollama.exe list
```

Pull the model once while connected to the internet. The model weighs about 986 MB. After setup, queries work locally. Ollama may create its standard identity key under the Windows user profile.

```powershell
.\.tools\ollama.exe pull qwen2.5-coder:1.5b
$env:SHOP_MODEL="qwen2.5-coder:1.5b"
.\.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:8501/ in Edge. Stop the Python server with Ctrl+C. To change models, pull another local instruction model and set SHOP_MODEL before starting Python. Results may vary. If the app reports an unavailable model, check the list command and .tools/serve.log.

### Reproduce answers and video

With Ollama running, open another PowerShell in the same folder. Use the same SHOP_MODEL if you changed it.

```powershell
.\.venv\Scripts\python.exe live_checks.py
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe verify_questions.py
```

The first script checks additional questions against independent SQL. The second sends ten questions through the same Chat.ask method as the browser. Only questions one and two share history. It prints the actual output and writes SAMPLE_ANSWERS.md only when all ten tables match expectations. Expected values stay inside the verification script.

The third script compares 20 more answers with independent SQLite queries, including two city follow-ups. A Python audit hook rejects non-loopback socket connections in this test process. Ollama runs separately with cloud access disabled.

### Sample conversation

| Question | Answer |
| --- | --- |
| How many orders came from Chennai? | 57 orders |
| And for Coimbatore? | 31 orders |

See [all ten answers and executed SQL](SAMPLE_ANSWERS.md) and the [recorded demo](demo.mp4). Download the video if the browser does not preview it.

### Recording

Recording requires Microsoft Edge and a running app. These optional packages are separate from runtime dependencies.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-recording.txt
$env:PLAYWRIGHT_BROWSERS_PATH="$PWD\.tools\browsers"
.\.venv\Scripts\python.exe -m playwright install ffmpeg
.\.venv\Scripts\python.exe record.py
```

Playwright captures a fresh 1280 × 720 Edge tab. FFmpeg converts the WebM to H.264 demo.mp4 and decodes it to check playback. Raw recordings stay in .capture. For a manual retake, open just the app in a new Edge window and press Win+Alt+R with Xbox Game Bar enabled. Ask the Chennai question and the Coimbatore follow-up. Start a new chat, ask for counts by status across all cities, then request deletion of cancelled orders. Pause to show each result and SQL. Press Win+Alt+R again and review the file in Videos/Captures before sharing.

## How it works

1. database.py imports only the trusted shop.sql in a temporary directory, checks integrity, foreign keys and row counts, then replaces the generated shop.db. Rerunning resets that database. The original SQL stays intact.
2. app.py serves index.html on loopback. chat.py handles common requests for absent fields, changes and ambiguous names. A clarification is combined with the pending question. The model receives the schema, join rules and relevant prior context. Only local Ollama is contacted. The app rejects cloud tags and remote model metadata.
3. The model proposes SQL. For simple rankings that omit the sort value, Python adds it to the displayed columns and sorts ties by label. Short city follow-ups replace the previous city before generating fresh SQL. database.py uses one SQLite execute call, a read-only file URI, query_only, a restrictive authorizer for tables, operations and functions, and limits on work and row size. Invalid SQL gets one correction attempt. The table shows up to 100 rows and labels truncation.
4. The answer summarizes actual cells. Empty results and zero counts are distinct. SQL uses inline literals, so there are no hidden parameter values. The interface displays SQL as text.

Orders belong to the customer's city. All statuses count unless filtered. Order dates use orders.order_date. List price comes from products.price. Transaction value sums quantity times the recorded unit_price. Currency is unspecified. Distinct order IDs prevent duplicate counts across items. Different customer IDs can share a name.

## Limitations and troubleshooting

This is a local demonstration for one trusted user. A small model can produce valid SQL that answers a different question. Check the displayed joins, dates and filters. Complex multi-turn instructions, indirect wording and unsupported fields may need rephrasing. The query guard enforces read access, not the meaning of a question. Avoid exposing the server to a network.

If the browser cannot connect, check that app.py is still running and use the numeric loopback URL above. If a query fails, check that shop.db exists, start a new chat and specify the metric, time period and status. For a model timeout, verify the model tag with the list command and retry after the model loads.

## Verified on Windows

- Python 3.12.16, Ollama 0.40.26, qwen2.5-coder:1.5b (d7372fd82851), CPU inference with cloud disabled.
- SQLite integrity and foreign keys passed. The import produced 20 customers, 12 products, 200 orders and 395 line items.
- All 14 unit tests passed. Five substitute model responses or errors. The remaining nine test the database and deterministic checks directly.
- All 20 questions in verify_questions.py matched independent SQL.
- Four additional real-model checks passed. Kumar from Chennai placed 19 orders. The catalog has 12 products. There were 28 shipped orders and 15 orders from Salem.
- All [ten sample results](SAMPLE_ANSWERS.md) passed. A temporary clean environment using the same local Ollama server regenerated the identical file.
- [Screen recording](demo.mp4) runs for 77.88 seconds. The H.264 stream decoded successfully. Selected frames were reviewed for legibility.
