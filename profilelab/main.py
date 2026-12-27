from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from .parser import CandidateProfile, parse_cv_text, parse_resume_pdf

web = Path(__file__).parent / "static"
app = FastAPI(title="ProfileLab")


@app.middleware("http")
async def privacy(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Content-Security-Policy"] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'"
    return response


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(web / "index.html")


@app.post("/api/parse", response_model=CandidateProfile)
async def parse(request: Request):
    """Send raw UTF-8 text/plain or application/pdf bytes."""
    mime = request.headers.get("content-type", "").split(";")[0].lower()
    if mime not in ("text/plain", "application/pdf"):
        raise HTTPException(415, "Send résumé text or a PDF.")
    pdf = mime == "application/pdf"
    body = bytearray()
    async for block in request.stream():
        body.extend(block)
        if len(body) > (4 * 1024 * 1024 if pdf else 100000):
            raise HTTPException(413, "Limit PDFs to 4 MB and text to 100 KB.")
    if pdf and not body.startswith(b"%PDF-"):
        raise HTTPException(422, "Choose a valid PDF file.")
    try:
        if pdf:
            return await run_in_threadpool(parse_resume_pdf, bytes(body))
        text = body.decode("utf-8-sig")
        if not text.strip():
            raise ValueError("Paste a résumé first.")
        return await run_in_threadpool(parse_cv_text, text)
    except ModuleNotFoundError:
        raise HTTPException(503, "Install requirements.txt and restart the server to enable PDF parsing.")
    except ValueError as error:
        raise HTTPException(422, str(error)[:250])
    except Exception:
        raise HTTPException(422, "Could not read the résumé. Try pasting text in the example format.")


app.mount("/assets", StaticFiles(directory=web), name="assets")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

