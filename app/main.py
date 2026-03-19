import json
import os
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

app = FastAPI(title="IBE-lernplattform")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR.parent / "data"
BUG_REPORTS_DIR = DATA_DIR / "bug-reports"
SCREENSHOTS_DIR = BUG_REPORTS_DIR / "screenshots"

DEV_MODE = os.environ.get("DEV_MODE", "false").lower() == "true"

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "templates")


def _ctx(request: Request, **extra):
    """Basis-Template-Kontext mit dev_mode und current_year."""
    return {"request": request, "current_year": datetime.now().year, "dev_mode": DEV_MODE, **extra}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", _ctx(request))


@app.get("/impressum", response_class=HTMLResponse)
async def impressum(request: Request):
    return templates.TemplateResponse("impressum.html", _ctx(request))


@app.get("/datenschutz", response_class=HTMLResponse)
async def datenschutz(request: Request):
    return templates.TemplateResponse("datenschutz.html", _ctx(request))


# ---------------------------------------------------------------------------
# Bug-Report API (nur im DEV_MODE)
# ---------------------------------------------------------------------------

@app.post("/api/bug-report")
async def create_bug_report(
    titel: str = Form(...),
    beschreibung: str = Form(...),
    prioritaet: str = Form("mittel"),
    screenshot: UploadFile | None = File(None),
):
    if not DEV_MODE:
        raise HTTPException(status_code=403, detail="Bug-Reports sind nur im DEV_MODE verfuegbar.")

    BUG_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

    report_id = str(uuid.uuid4())
    screenshot_filename = None

    if screenshot and screenshot.filename:
        ext = Path(screenshot.filename).suffix or ".png"
        screenshot_filename = f"{report_id}{ext}"
        screenshot_path = SCREENSHOTS_DIR / screenshot_filename
        content = await screenshot.read()
        screenshot_path.write_bytes(content)

    report = {
        "id": report_id,
        "titel": titel,
        "beschreibung": beschreibung,
        "prioritaet": prioritaet,
        "screenshot": screenshot_filename,
        "status": "offen",
        "erstellt": datetime.now().isoformat(),
    }

    report_file = BUG_REPORTS_DIR / f"{report_id}.json"
    report_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return JSONResponse(content={"ok": True, "id": report_id, "message": "Bug-Report gespeichert."})


# ---------------------------------------------------------------------------
# Admin: Bug-Report-Liste (nur im DEV_MODE)
# ---------------------------------------------------------------------------

@app.get("/admin/bugs", response_class=HTMLResponse)
async def admin_bugs(request: Request):
    if not DEV_MODE:
        raise HTTPException(status_code=403, detail="Nur im DEV_MODE verfuegbar.")

    BUG_REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    reports = []
    for f in sorted(BUG_REPORTS_DIR.glob("*.json"), reverse=True):
        try:
            reports.append(json.loads(f.read_text(encoding="utf-8")))
        except (json.JSONDecodeError, OSError):
            continue

    return templates.TemplateResponse("admin/bugs.html", _ctx(request, reports=reports))


# ---------------------------------------------------------------------------
# E-Mail-Funktionalitaet
# ---------------------------------------------------------------------------

from app.services.email_service import EmailService


class EmailSendRequest(BaseModel):
    to: str | list[str]
    subject: str
    body_html: str
    body_text: str | None = None
    template: str | None = None
    context: dict | None = None


@app.get("/admin/email/test")
async def admin_email_test(request: Request):
    """Sendet eine Test-E-Mail (nur im DEV_MODE)."""
    if not DEV_MODE:
        raise HTTPException(status_code=403, detail="Nur im DEV_MODE verfuegbar.")

    svc = EmailService()

    # Verbindung testen
    conn_result = svc.test_connection()

    # Test-E-Mail senden
    send_ok = svc.send_template_email(
        to=svc.smtp_from,
        subject="IBE-Lernplattform – Test-E-Mail",
        template_name="notification.html",
        context={
            "benutzername": "Administrator",
            "titel": "Test-E-Mail",
            "nachricht": "Dies ist eine automatische Test-E-Mail der IBE-Schulungsplattform.",
            "detail": "Wenn Sie diese E-Mail lesen koennen, funktioniert der E-Mail-Versand korrekt.",
        },
    )

    return JSONResponse(content={
        "ok": send_ok,
        "connection": conn_result,
        "message": "Test-E-Mail gesendet." if send_ok else "Fehler beim Senden der Test-E-Mail.",
    })


@app.post("/api/email/send")
async def api_email_send(payload: EmailSendRequest):
    """Sendet eine E-Mail ueber die API."""
    svc = EmailService()

    # Template-basierter Versand
    if payload.template:
        ok = svc.send_template_email(
            to=payload.to,
            subject=payload.subject,
            template_name=payload.template,
            context=payload.context or {},
        )
    else:
        ok = svc.send_email(
            to=payload.to,
            subject=payload.subject,
            body_html=payload.body_html,
            body_text=payload.body_text,
        )

    if not ok:
        raise HTTPException(status_code=500, detail="E-Mail konnte nicht gesendet werden.")

    return JSONResponse(content={"ok": True, "message": "E-Mail erfolgreich gesendet."})
