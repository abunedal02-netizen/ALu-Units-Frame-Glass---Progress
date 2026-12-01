from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import os
import psycopg2
from datetime import date
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

app = FastAPI()
templates = Jinja2Templates(directory="templates")

# ⚠️ YOUR SUPABASE CONNECTION STRING
DATABASE_URL = os.environ.get("DATABASE_URL",
                              "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres")


def get_db():
    return psycopg2.connect(DATABASE_URL)


def init_db():
    try:
        conn = get_db()
        cursor = conn.cursor()
        # Create the progress table for submissions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS progress (
                id SERIAL PRIMARY KEY,
                team_leader TEXT,
                zone TEXT,
                villa_type TEXT,
                villa_no TEXT,
                level TEXT,
                cw_code TEXT,
                description TEXT,
                item_type TEXT,
                location TEXT,
                alum_req INTEGER,
                glass_fixed_req INTEGER,
                glass_shutter_req INTEGER,
                alum_inst INTEGER,
                glass_fixed_inst INTEGER,
                glass_shutter_inst INTEGER,
                notes TEXT,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
        cursor.close()
        conn.close()
        print("✅ Database connected and progress table ready.")
    except Exception as e:
        print(f"❌ Database connection error: {e}")


init_db()


@app.get("/", response_class=HTMLResponse)
def show_form(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="form.html",
        context={"today": date.today().isoformat()}
    )


# --- API ENDPOINTS FOR CASCADING DROPDOWNS ---

@app.get("/api/villa_types")
def get_villa_types(zone: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT villa_type FROM openings WHERE zone = %s ORDER BY villa_type", (zone,))
    types = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=types)


@app.get("/api/villas")
def get_villas(zone: str, villa_type: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT villa_no FROM openings WHERE zone = %s AND villa_type = %s ORDER BY villa_no",
                   (zone, villa_type))
    villas = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=villas)


@app.get("/api/levels")
def get_levels(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT level FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s ORDER BY level",
        (zone, villa_type, villa_no))
    levels = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=levels)


@app.get("/api/codes")
def get_codes(zone: str, villa_type: str, villa_no: str, level: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT cw_code FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s ORDER BY cw_code",
        (zone, villa_type, villa_no, level))
    codes = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=codes)


@app.get("/api/code_details")
def get_code_details(zone: str, villa_type: str, villa_no: str, level: str, cw_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req 
        FROM openings 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s
    """, (zone, villa_type, villa_no, level, cw_code))
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if row:
        return JSONResponse(content={
            "description": row[0],
            "item_type": row[1],
            "location": row[2],
            "alum_req": row[3],
            "glass_fixed_req": row[4],
            "glass_shutter_req": row[5]
        })
    return JSONResponse(content={})


# --- SUBMIT FORM ---

@app.post("/submit", response_class=HTMLResponse)
def submit_form(
        request: Request,
        team_leader: str = Form(...),
        zone: str = Form(...),
        villa_type: str = Form(...),
        villa_no: str = Form(...),
        level: str = Form(...),
        cw_code: str = Form(...),
        description: str = Form(""),
        item_type: str = Form(""),
        location: str = Form(""),
        alum_req: int = Form(0),
        glass_fixed_req: int = Form(0),
        glass_shutter_req: int = Form(0),
        alum_inst: int = Form(0),
        glass_fixed_inst: int = Form(0),
        glass_shutter_inst: int = Form(0),
        notes: str = Form("")
):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO progress (team_leader, zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, alum_inst, glass_fixed_inst, glass_shutter_inst, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (team_leader, zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req,
          glass_fixed_req, glass_shutter_req, alum_inst, glass_fixed_inst, glass_shutter_inst, notes))
    conn.commit()
    cursor.close()
    conn.close()

    return templates.TemplateResponse(
        request=request,
        name="thanks.html",
        context={"site_name": f"Villa {villa_no} - {cw_code}",
                 "task": f"Alum: {alum_inst}, Glass Fixed: {glass_fixed_inst}, Glass Shutter: {glass_shutter_inst}"}
    )


@app.get("/download-excel")
def download_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM progress ORDER BY id DESC")
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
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

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=progress_report.xlsx"}
    )