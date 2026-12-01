from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.templating import Jinja2Templates
import os
import psycopg2
from datetime import date
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

app = FastAPI()
templates = Jinja2Templates(directory="templates")

import os # Make sure this is at the very top of your file

# ⚠️ SECURE DATABASE CONNECTION
# Render will use the hidden Environment Variable.
# Your laptop will use the fallback string below.
DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"
)
def get_db():
    # Connect to Supabase PostgreSQL
    return psycopg2.connect(DATABASE_URL)


def init_db():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                id SERIAL PRIMARY KEY,
                site_name TEXT NOT NULL,
                floor TEXT,
                task TEXT NOT NULL,
                status TEXT NOT NULL,
                report_date TEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        print("✅ Database connected and table ready.")
    except Exception as e:
        print(f"❌ Database connection error: {e}")


# Initialize DB on startup
init_db()


@app.get("/", response_class=HTMLResponse)
def show_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="form.html",
        context={"today": date.today().isoformat()}
    )


@app.post("/submit", response_class=HTMLResponse)
def submit_form(
        request: Request,
        site_name: str = Form(...),
        floor: str = Form(""),
        task: str = Form(...),
        status: str = Form(...),
        report_date: str = Form(...),
):
    conn = get_db()
    cursor = conn.cursor()
    # PostgreSQL uses %s instead of ? for parameters
    cursor.execute(
        "INSERT INTO progress (site_name, floor, task, status, report_date) VALUES (%s, %s, %s, %s, %s)",
        (site_name, floor, task, status, report_date),
    )
    conn.commit()
    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="thanks.html",
        context={"site_name": site_name, "task": task}
    )


@app.get("/list", response_class=HTMLResponse)
def list_all(request: Request):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT site_name, floor, task, status, report_date, submitted_at FROM progress ORDER BY id DESC"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    html = "<h2>All submissions</h2>"
    if not rows:
        html += "<p>No submissions yet.</p>"
    for r in rows:
        html += f"<p>{r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} | {r[5]}</p>"
    html += '<p><a href="/">Back to form</a></p>'
    return HTMLResponse(html)


@app.get("/download-excel")
def download_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT site_name, floor, task, status, report_date, submitted_at FROM progress ORDER BY id DESC")
    rows = cursor.fetchall()
    col_names = [description[0] for description in cursor.description]
    cursor.close()
    conn.close()

    if not rows:
        return HTMLResponse("<h3>No data yet! Please submit a form first.</h3>")

    wb = Workbook()
    ws = wb.active
    ws.title = "Progress"

    ws.append(col_names)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="0B6CF0", end_color="0B6CF0", fill_type="solid")

    for row in rows:
        ws.append(list(row))

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = min(max_length + 2, 40)

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=progress_report.xlsx"}
    )