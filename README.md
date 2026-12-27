# ProfileLab

[**Open ProfileLab in your browser**](https://profilelab-ziad.vercel.app/)

The live demo sends résumés to the server for parsing. Use sample data or run locally for private documents.

ProfileLab is a web application that extracts structured candidate information from résumé text or text-based PDF files. It runs directly with Python and Uvicorn; Docker and cloud services are not required.

## Features

- Extract names, email addresses, education, skills, and experience
- Parse UTF-8 résumé text and text-based PDFs
- Return validated JSON through a FastAPI endpoint
- Review and download parsed profile data in the browser
- Run on Vercel or locally on `localhost`
- Store no candidate profiles on disk

## Project structure

```text
ProfileLab/
├── profilelab/
│   ├── __init__.py
│   ├── main.py          # FastAPI application and API routes
│   ├── parser.py        # Résumé parsing and Pydantic models
│   └── static/          # Browser HTML, CSS, and JavaScript
├── tests/
│   └── test_api.py      # API and parsing checks
├── run.py               # Local server entry point
├── Start.bat            # Windows setup and launcher
├── requirements.txt
└── README.md
```

## Requirements

- Windows, macOS, or Linux
- Python 3.11 or newer
- Internet access during initial package installation

## Run on Windows

From the project directory, double-click `Start.bat`. The launcher creates `.venv`, installs dependencies, and starts the server. Open <http://127.0.0.1:8000>.

## Manual setup

Create and activate a virtual environment, install dependencies, and run the application:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python run.py
```

For macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python run.py
```

Stop the server with `Ctrl+C`.

## Usage

Open <http://127.0.0.1:8000>, clear the sample text, paste a résumé, or upload a PDF. Use **Parse Résumé** to populate the fields, review the result, and download it as JSON.

For best results, use the lab text format:

```text
Nour Ali | nour@example.com
Education: BSc Computer Science, Cairo University, 2025
Skills: Python, SQL, Excel
Experience: Data Analyst at Nile Labs (2025–Present)
```

## API

### `POST /api/parse`

Accepts:

- `text/plain` bodies up to 100 KB
- `application/pdf` bodies up to 4 MB

PDF files must be text-based, unencrypted, and no longer than 20 pages. Scanned documents require OCR.

The successful response is a `CandidateProfile` object containing:

- `full_name`
- `email`
- `education`
- `skills`
- `experience`

## Tests

Install the test dependency and run the API checks:

```powershell
python -m pip install httpx
python tests/test_api.py
```

The parser also validates Pydantic output. LangChain is optional; PDF parsing requires `pypdf`. Always review extracted fields manually.
