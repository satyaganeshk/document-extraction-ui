# Document Extraction UI

A web app that turns document images and PDFs into structured JSON with OpenAI's GPT-4o vision model, and compares two PDFs against each other.

> **Proof of concept.** This is a demo built to explore document extraction and PDF comparison with a vision LLM. It is not production software: there is no authentication, results are not verified, and CORS is open for local development.

- **Frontend:** React (Create React App), Axios, `react-pdf`
- **Backend:** Python, FastAPI, PyMuPDF
- **Model:** GPT-4o vision (configurable through `OPENAI_MODEL`)

## What it does

**Image extraction.** Upload one or more document images and the app returns the extracted fields as JSON. The result is shown as a table and can be copied or downloaded.

**Template-driven extraction.** Supply a JSON template describing the fields you want, either inline (`POST /extract`) or as an uploaded file (`POST /extract-with-template`), and the backend builds the extraction schema from it. Signature-line fields can be extracted on their own (`POST /extract-signatures`).

**PDF comparison.** `POST /compare-pdfs` takes a main PDF (the source of truth) and a reference PDF. Pages are rendered to images with PyMuPDF, matched between the two documents, and their fields are aligned using the extracted coordinates. Matching is tuned with a page-similarity threshold, a coordinate tolerance and a pass/fail threshold. `POST /validate-pdfs` is a simpler variant that compares pages side by side with the vision model.

## Architecture

```text
React UI  --multipart upload-->  FastAPI
                                   |-- routes/       extraction.py, extraction_simple.py
                                   |-- services/     openai_service.py, pdf_processor.py
                                   |-- prompts/      comparison_prompt.py
                                   |-- utils/        schema_builder.py, storage_manager.py
                                   '-- config.py     environment-driven settings
```

| Endpoint | Purpose |
| --- | --- |
| `POST /extract` | Extract fields from a document image (optional inline JSON template) |
| `POST /extract-with-template` | Extract using an uploaded template file |
| `POST /extract-signatures` | Extract signature-line fields |
| `POST /compare-pdfs` | Compare two PDFs with page matching and field alignment |
| `POST /validate-pdfs` | Side-by-side visual validation of two PDFs |
| `GET /health` | Health check |

## Run locally

You need Python 3.10+, Node.js 18+ and an OpenAI API key.

**Backend**

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env           # then set OPENAI_API_KEY
python run.py
```

The API starts on http://localhost:8000 and interactive docs are at http://localhost:8000/docs.

**Frontend**

```bash
cd frontend
npm install
npm start
```

The UI starts on http://localhost:3000. To point it at a different API, set `REACT_APP_API_URL`.

## Configuration

All settings are environment variables, listed in [`backend/.env.example`](backend/.env.example).

| Variable | Default | Meaning |
| --- | --- | --- |
| `OPENAI_API_KEY` | - | Required |
| `OPENAI_MODEL` | `gpt-4o` | Vision model used for extraction |
| `IMAGE_DPI` | `300` | Resolution used when rendering PDF pages |
| `COMPARISON_THRESHOLD` | `0.95` | Score needed for a comparison to pass |
| `PAGE_SIMILARITY_THRESHOLD` | `0.7` | Score needed to match pages between documents |
| `COORDINATE_TOLERANCE` | `10` | Allowed pixel offset when aligning fields |

## Notes

- Uploaded documents are written to `backend/uploads/`, which is git-ignored. Do not commit real documents.
- CORS is open for local development. Restrict `ALLOWED_ORIGINS` in `backend/app/config.py` before deploying.
- Extraction output comes from an LLM, so review it before relying on it.
