from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse, RedirectResponse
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

    # 1. Get all possible codes and their required quantities
    cursor.execute("""
        SELECT cw_code, alum_req, glass_fixed_req, glass_shutter_req 
        FROM openings 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s 
        ORDER BY cw_code
    """, (zone, villa_type, villa_no, level))
    rows = cursor.fetchall()

    # 2. Get total installed quantities for each code from the progress table
    cursor.execute("""
        SELECT cw_code, 
               SUM(alum_inst), 
               SUM(glass_fixed_inst), 
               SUM(glass_shutter_inst) 
        FROM progress 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s
        GROUP BY cw_code
    """, (zone, villa_type, villa_no, level))
    progress_data = cursor.fetchall()

    cursor.close()
    conn.close()

    # Create a dictionary of progress for easy lookup: {'CW12': {'alum': 1, 'gfix': 2, 'gshut': 0}}
    progress_dict = {row[0]: {'alum': row[1], 'gfix': row[2], 'gshut': row[3]} for row in progress_data}

    codes_list = []
    for row in rows:
        code = row[0]
        req_alum = row[1]
        req_gfix = row[2]
        req_gshut = row[3]

        # Get installed quantities (default to 0 if none)
        inst_alum = progress_dict.get(code, {}).get('alum', 0) or 0
        inst_gfix = progress_dict.get(code, {}).get('gfix', 0) or 0
        inst_gshut = progress_dict.get(code, {}).get('gshut', 0) or 0

        # Check if fully completed
        is_completed = (inst_alum >= req_alum) and (inst_gfix >= req_gfix) and (inst_gshut >= req_gshut)

        codes_list.append({
            "cw_code": code,
            "is_completed": is_completed,
            "remaining_alum": max(0, req_alum - inst_alum),
            "remaining_gfix": max(0, req_gfix - inst_gfix),
            "remaining_gshut": max(0, req_gshut - inst_gshut)
        })

    return JSONResponse(content=codes_list)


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

@app.post("/submit")
async def submit_form(request: Request):
    # We now receive JSON data instead of Form data for multiple codes
    data = await request.json()
    team_leader = data.get('team_leader')
    zone = data.get('zone')
    villa_type = data.get('villa_type')
    villa_no = data.get('villa_no')
    level = data.get('level')
    notes = data.get('notes')
    items = data.get('items')  # This is the list of CW codes and quantities

    conn = get_db()
    cursor = conn.cursor()

    # Loop through each item the team added
    # Loop through each item the team added
    for item in items:
        # CHECK: Is this code already fully completed in the database?
        cursor.execute("""
            SELECT SUM(alum_inst), SUM(glass_fixed_inst), SUM(glass_shutter_inst)
            FROM progress
            WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s
        """, (zone, villa_type, villa_no, level, item['cw_code']))
        result = cursor.fetchone()

        already_alum = result[0] or 0
        already_gfix = result[1] or 0
        already_gshut = result[2] or 0

        # If they try to submit an item that is already fully installed, skip it!
        if (already_alum >= item['alum_req'] and
                already_gfix >= item['glass_fixed_req'] and
                already_gshut >= item['glass_shutter_req']):
            print(f"Skipping duplicate submission for {item['cw_code']}")
            continue  # Skip to the next item in the list

        # If not completed, insert it normally
        cursor.execute("""
            INSERT INTO progress (team_leader, zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, alum_inst, glass_fixed_inst, glass_shutter_inst, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            team_leader, zone, villa_type, villa_no, level, item['cw_code'], item['description'], item['item_type'],
            item['location'],
            item['alum_req'], item['glass_fixed_req'], item['glass_shutter_req'],
            item['alum_inst'], item['glass_fixed_inst'], item['glass_shutter_inst'], notes
        ))

    conn.commit()
    cursor.close()
    conn.close()

    return JSONResponse(content={"status": "success"})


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
@app.get("/success", response_class=HTMLResponse)
def success_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="thanks.html",
        context={"site_name": "Multiple Items", "task": "Successfully saved to database."}
    )
