from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse as FastJSONResponse
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
import os

APP_SCOPE = os.environ.get("APP_SCOPE", "ALU").upper()
APP_ACCESS_KEY_FULL = os.environ.get("APP_ACCESS_KEY_FULL", "mlUvuq1y-WUUZ4teRewS0vovs-xku_tAMOa_gqaq3-U")
APP_ACCESS_KEY_VIEWER = os.environ.get("APP_ACCESS_KEY_VIEWER", "JPkCnIBvXzgCE3aqG6QJ2h04cch61IibWUETmLVk5Rw")
import psycopg2
from datetime import date
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
import traceback

app = FastAPI()
FULL_ONLY_PREFIXES = [
    "/submit",
    "/api/download-excel",
    "/api/export-master-excel",
    "/api/export-villa-excel",
    "/api/recent-progress",
    "/api/export-compact-status-excel",
    "/api/bal/submit",
    "/api/bal/download-excel",
    "/api/bal/export-master-excel",
    "/api/bal/export-villa-excel",
    "/api/bal/recent-progress",
]

PROTECTED_PREFIXES = [
    "/api/",
    "/submit",
]


@app.middleware("http")
async def access_key_middleware(request: Request, call_next):
    path = request.url.path

    # Skip protection for static/HTML/SW/manifest/root pages
    if not any(path.startswith(p) for p in PROTECTED_PREFIXES):
        return await call_next(request)

    key = request.headers.get("X-App-Key") or request.query_params.get("key") or ""

    is_full_only = any(path.startswith(p) for p in FULL_ONLY_PREFIXES)

    if is_full_only:
        if not APP_ACCESS_KEY_FULL or key != APP_ACCESS_KEY_FULL:
            return FastJSONResponse(status_code=401, content={"detail": "Unauthorized: full access key required"})
    else:
        allowed = [k for k in [APP_ACCESS_KEY_FULL, APP_ACCESS_KEY_VIEWER] if k]
        if not allowed or key not in allowed:
            return FastJSONResponse(status_code=401, content={"detail": "Unauthorized: invalid access key"})

    return await call_next(request)


templates = Jinja2Templates(directory="templates")
DATABASE_URL = os.environ.get("DATABASE_URL",
                              "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres")


def get_db():
    return psycopg2.connect(DATABASE_URL)


def init_db():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS progress (id SERIAL PRIMARY KEY, team_leader TEXT, zone TEXT, villa_type TEXT, villa_no TEXT, level TEXT, cw_code TEXT, description TEXT, item_type TEXT, location TEXT, alum_req INTEGER, glass_fixed_req INTEGER, glass_shutter_req INTEGER, alum_inst INTEGER, glass_fixed_inst INTEGER, glass_shutter_inst INTEGER, notes TEXT, submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        # --- SMART DB: SCOPE & BAL COLUMNS ---
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS scope TEXT DEFAULT 'ALU'")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS const_type TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS bal_bracket_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS bal_typical_glass_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS bal_hold_glass_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS bal_lm NUMERIC(10, 3)")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS bal_toprail_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS balcony_url TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS floor_bal_url TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS site_layout_url TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS elevation_url TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS in_ex TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS drawing_url TEXT")
        # --- SHOWER (SHW) COLUMNS ---
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS shw_sub_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS shw_channel_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS gl_door_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS gl_notched_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS gl_plain_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS gl_total_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS lm NUMERIC(10, 3)")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS shower_url TEXT")
        cursor.execute("ALTER TABLE openings ADD COLUMN IF NOT EXISTS floor_shower_url TEXT")

        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS scope TEXT DEFAULT 'ALU'")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS const_type TEXT")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS in_ex TEXT")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_bracket_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_typical_glass_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_hold_glass_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_lm NUMERIC(10, 3)")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_toprail_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_bracket_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_typical_glass_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_hold_glass_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS bal_toprail_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS shw_sub_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS shw_channel_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_door_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_notched_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_plain_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_total_req INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS lm NUMERIC(10, 3)")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS shw_sub_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS shw_channel_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_door_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_notched_inst INTEGER DEFAULT 0")
        cursor.execute("ALTER TABLE progress ADD COLUMN IF NOT EXISTS gl_plain_inst INTEGER DEFAULT 0")
        conn.commit()
        cursor.close()
        conn.close()
        print("Database connected and progress table ready.")
    except Exception as e:
        print(f"Database connection error: {e}")


init_db()


@app.get("/manifest.json")
def get_manifest():
    if APP_SCOPE == "SHW":
        return FileResponse("manifest_shw.json", media_type="application/manifest+json")
    if APP_SCOPE == "BAL":
        return FileResponse("manifest_bal.json", media_type="application/manifest+json")
    return FileResponse("manifest.json", media_type="application/manifest+json")


@app.get("/service-worker.js")
def get_service_worker():
    if APP_SCOPE == "SHW":
        return FileResponse("service-worker-shw.js", media_type="application/javascript")
    if APP_SCOPE == "BAL":
        return FileResponse("service-worker-bal.js", media_type="application/javascript")
    return FileResponse("service-worker.js", media_type="application/javascript")


@app.get("/al.png")
def get_icon():
    return FileResponse("al.png", media_type="image/png")


@app.get("/shw.png")
def get_shw_icon():
    return FileResponse("shw.png", media_type="image/png")


@app.get("/", response_class=HTMLResponse)
def show_form(request: Request):
    if APP_SCOPE == "SHW":
        return templates.TemplateResponse(request=request, name="form_shw.html",
                                          context={"today": date.today().isoformat()})
    if APP_SCOPE == "BAL":
        return templates.TemplateResponse(request=request, name="form_bal.html",
                                          context={"today": date.today().isoformat()})
    return templates.TemplateResponse(request=request, name="form.html", context={"today": date.today().isoformat()})


@app.get("/bal/manifest.json")
def get_bal_manifest():
    return FileResponse("manifest_bal.json", media_type="application/manifest+json")


@app.get("/bal/service-worker.js")
def get_bal_service_worker():
    return FileResponse("service-worker-bal.js", media_type="application/javascript")


@app.get("/bal.png")
def get_bal_icon():
    return FileResponse("bal.png", media_type="image/png")


@app.get("/bal")
def show_bal_form(request: Request):
    return templates.TemplateResponse(request=request, name="form_bal.html",
                                      context={"today": date.today().isoformat()})


@app.get("/api/villa_types")
def get_villa_types(zone: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT villa_type, isometric_url, drawing_url, elevation_url
        FROM openings
        WHERE zone = %s AND (scope = 'ALU' OR scope IS NULL)
    """, (zone,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    grouped_data = {}
    for row in rows:
        v_type = row[0]
        iso = row[1]
        drawing = row[2]
        elevation = row[3]
        if v_type not in grouped_data:
            grouped_data[v_type] = {"isometric_url": "", "drawing_urls": [], "elevation_urls": []}
        if iso and iso.strip() != "" and grouped_data[v_type]["isometric_url"] == "":
            grouped_data[v_type]["isometric_url"] = iso.strip()
        if drawing and drawing.strip() != "":
            for d in drawing.split(','):
                clean_d = d.strip()
                if clean_d and clean_d not in grouped_data[v_type]["drawing_urls"]:
                    grouped_data[v_type]["drawing_urls"].append(clean_d)
        if elevation and elevation.strip() != "":
            for e in elevation.split(','):
                clean_e = e.strip()
                if clean_e and clean_e not in grouped_data[v_type]["elevation_urls"]:
                    grouped_data[v_type]["elevation_urls"].append(clean_e)
    types_list = []
    for v_type in sorted(grouped_data.keys()):
        types_list.append({
            "villa_type": v_type,
            "isometric_url": grouped_data[v_type]["isometric_url"],
            "drawing_urls": grouped_data[v_type]["drawing_urls"],
            "elevation_urls": grouped_data[v_type]["elevation_urls"]
        })
    return JSONResponse(content=types_list)


@app.get("/api/villas")
def get_villas(zone: str, villa_type: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT villa_no FROM openings WHERE zone = %s AND villa_type = %s AND (scope = 'ALU' OR scope IS NULL) ORDER BY villa_no",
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
        "SELECT level, MAX(floor_plan_url) as plan_url FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND (scope = 'ALU' OR scope IS NULL) GROUP BY level ORDER BY level",
        (zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{"level": row[0], "floor_plan_url": row[1] if row[1] else ""} for row in rows])


@app.get("/api/codes")
def get_codes(zone: str, villa_type: str, villa_no: str, level: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT cw_code, alum_req, glass_fixed_req, glass_shutter_req FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND (scope = 'ALU' OR scope IS NULL) ORDER BY cw_code",
        (zone, villa_type, villa_no, level))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(
        content=[{"cw_code": row[0], "alum_req": row[1], "glass_fixed_req": row[2], "glass_shutter_req": row[3]} for row
                 in rows])


@app.get("/api/code_details")
def get_code_details(zone: str, villa_type: str, villa_no: str, level: str, cw_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, image_url, drawing_url FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s AND (scope = 'ALU' OR scope IS NULL)",
        (zone, villa_type, villa_no, level, cw_code))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return JSONResponse(content={"description": row[0], "item_type": row[1], "location": row[2], "alum_req": row[3],
                                     "glass_fixed_req": row[4], "glass_shutter_req": row[5], "image_url": row[6],
                                     "drawing_url": row[7]})
    return JSONResponse(content={})


@app.get("/api/progress-summary")
def get_progress_summary():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT zone, villa_type, villa_no, level, cw_code, SUM(alum_inst), SUM(glass_fixed_inst), SUM(glass_shutter_inst) FROM progress WHERE (scope = 'ALU' OR scope IS NULL) GROUP BY zone, villa_type, villa_no, level, cw_code")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{"zone": row[0], "villa_type": row[1], "villa_no": row[2], "level": row[3], "cw_code": row[4],
             "alum_inst": row[5], "glass_fixed_inst": row[6], "glass_shutter_inst": row[7]} for row in rows]


@app.get("/api/progress-count")
def get_progress_count():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM progress WHERE (scope = 'ALU' OR scope IS NULL)")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return {"total": total}


@app.get("/api/progress-all")
def get_progress_all(limit: int = 500, offset: int = 0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code, "
        "description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, "
        "alum_inst, glass_fixed_inst, glass_shutter_inst, notes, submitted_at "
        "FROM progress WHERE (scope = 'ALU' OR scope IS NULL) ORDER BY id ASC LIMIT %s OFFSET %s",
        (limit, offset)
    )
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, row)) for row in rows]


@app.get("/api/download-all")
def download_all():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT zone, villa_type, villa_no, level, cw_code, description, item_type, location,
               alum_req, glass_fixed_req, glass_shutter_req,
               image_url, drawing_url, floor_plan_url, isometric_url,
               const_type, site_layout_url, elevation_url
        FROM openings
        WHERE (scope = 'ALU' OR scope IS NULL)
        ORDER BY zone, villa_type, villa_no, level
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{
        "zone": r[0], "villa_type": r[1], "villa_no": r[2], "level": r[3],
        "cw_code": r[4], "description": r[5], "item_type": r[6], "location": r[7],
        "alum_req": r[8], "glass_fixed_req": r[9], "glass_shutter_req": r[10],
        "image_url": r[11], "drawing_url": r[12], "floor_plan_url": r[13],
        "isometric_url": r[14],
        "const_type": r[15] or "",
        "site_layout_url": r[16] or "",
        "elevation_url": r[17] or ""
    } for r in rows]


@app.post("/submit")
async def submit_form(request: Request):
    try:
        data = await request.json()
        team_leader = data.get('team_leader')
        zone = data.get('zone')
        villa_type = data.get('villa_type')
        villa_no = data.get('villa_no')
        level = data.get('level')
        general_notes = data.get('general_notes', '')
        items = data.get('items', [])

        conn = get_db()
        cursor = conn.cursor()

        for item in items:
            item_level = str(item.get('level', level))

            # 1. Get what has already been installed for this specific item
            cursor.execute(
                "SELECT SUM(alum_inst), SUM(glass_fixed_inst), SUM(glass_shutter_inst) FROM progress WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s AND (scope = 'ALU' OR scope IS NULL)",
                (zone, villa_type, villa_no, item_level, str(item['cw_code'])))
            result = cursor.fetchone()
            already_alum = result[0] or 0
            already_gfix = result[1] or 0
            already_gshut = result[2] or 0

            actual_rem_alum = max(0, int(item['alum_req']) - already_alum)
            actual_rem_gfix = max(0, int(item['glass_fixed_req']) - already_gfix)
            actual_rem_gshut = max(0, int(item['glass_shutter_req']) - already_gshut)

            if (int(item['alum_inst']) == 0 and int(item['glass_fixed_inst']) == 0 and int(
                    item['glass_shutter_inst']) == 0):
                print(f"Skipping {item['cw_code']} because 0 was entered for all installations.")
                continue

            final_notes = item.get('item_notes', '')
            if general_notes:
                final_notes = f"{general_notes} | {final_notes}"

            cursor.execute(
                "INSERT INTO progress (scope, team_leader, zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, alum_inst, glass_fixed_inst, glass_shutter_inst, notes) VALUES ('ALU', %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    str(team_leader), str(zone), str(villa_type), str(villa_no), item_level,
                    str(item['cw_code']), str(item['description']), str(item['item_type']), str(item['location']),
                    int(item['alum_req']), int(item['glass_fixed_req']), int(item['glass_shutter_req']),
                    int(item['alum_inst']), int(item['glass_fixed_inst']), int(item['glass_shutter_inst']),
                    str(final_notes)
                ))

        conn.commit()
        cursor.close()
        conn.close()
        return JSONResponse(content={"status": "success"})
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


@app.get("/success", response_class=HTMLResponse)
def success_page(request: Request):
    return templates.TemplateResponse(request=request, name="thanks.html", context={"site_name": "Multiple Items",
                                                                                    "task": "Successfully saved to database."})


@app.get("/api/download-excel")
def download_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM progress WHERE (scope = 'ALU' OR scope IS NULL) ORDER BY id DESC")
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    if not rows:
        return HTMLResponse("<h3>No data yet!</h3>")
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
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=progress_report.xlsx"})


from fastapi.responses import StreamingResponse
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill


# ==========================================
# MASTER PROJECT STATUS EXCEL (ALL ZONES)
# ==========================================
@app.get("/api/export-master-excel")
def export_master_excel():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT o.zone, o.villa_type, o.villa_no, o.level, o.cw_code, o.item_type, o.location, 
               o.alum_req, o.glass_fixed_req, o.glass_shutter_req,
               COALESCE(p.sum_alum, 0), COALESCE(p.sum_gfix, 0), COALESCE(p.sum_gshut, 0)
        FROM openings o
        LEFT JOIN (
            SELECT zone, villa_type, villa_no, level, cw_code, 
                   SUM(alum_inst) as sum_alum, 
                   SUM(glass_fixed_inst) as sum_gfix, 
                   SUM(glass_shutter_inst) as sum_gshut
            FROM progress
            WHERE (scope = 'ALU' OR scope IS NULL)
            GROUP BY zone, villa_type, villa_no, level, cw_code
        ) p ON o.zone = p.zone AND o.villa_type = p.villa_type AND o.villa_no = p.villa_no 
               AND o.level = p.level AND o.cw_code = p.cw_code
        WHERE (o.scope = 'ALU' OR o.scope IS NULL)
        ORDER BY o.zone, o.villa_type, o.villa_no, o.level, o.cw_code
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    # Identify villas that have at least one installed quantity > 0
    villas_with_progress = set()
    for row in rows:
        zone, vtype, vno, level, cw, itype, loc, req_alum, req_gfix, req_gshut, inst_alum, inst_gfix, inst_gshut = row
        if (inst_alum or 0) > 0 or (inst_gfix or 0) > 0 or (inst_gshut or 0) > 0:
            villas_with_progress.add((zone, vtype, vno))

    wb = Workbook()
    ws = wb.active
    ws.title = "Master Status"

    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "CW Code", "Item Type", "Location",
        "Alum Req", "Alum Inst", "Glass Fix Req", "Glass Fix Inst", "Glass Shut Req", "Glass Shut Inst",
        "Status"
    ]
    ws.append(headers)

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="3B536B", end_color="3B536B", fill_type="solid")

    for row in rows:
        zone, vtype, vno, level, cw, itype, loc, req_alum, req_gfix, req_gshut, inst_alum, inst_gfix, inst_gshut = row

        # Exclude villas that have NO progress at all
        if (zone, vtype, vno) not in villas_with_progress:
            continue

        if (inst_alum or 0) >= (req_alum or 0) and (inst_gfix or 0) >= (req_gfix or 0) and (inst_gshut or 0) >= (
                req_gshut or 0):
            status = "DONE"
            color = "C6EFCE"
        else:
            status = "IN PROGRESS"
            color = "FFEB9C"

        ws.append([
            zone, vtype, vno, level, cw, itype, loc,
            req_alum, inst_alum,
            req_gfix, inst_gfix,
            req_gshut, inst_gshut,
            status
        ])
        ws.cell(row=ws.max_row, column=14).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=Master_Project_Status.xlsx"})


# ==========================================
# SELECTED VILLA STATUS EXCEL (ONE VILLA)
# ==========================================
@app.get("/api/export-villa-excel")
def export_villa_excel(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT o.level, o.cw_code, o.item_type, o.location, 
               o.alum_req, o.glass_fixed_req, o.glass_shutter_req,
               COALESCE(p.sum_alum, 0), COALESCE(p.sum_gfix, 0), COALESCE(p.sum_gshut, 0)
        FROM openings o
        LEFT JOIN (
            SELECT level, cw_code, 
                   SUM(alum_inst) as sum_alum, 
                   SUM(glass_fixed_inst) as sum_gfix, 
                   SUM(glass_shutter_inst) as sum_gshut
            FROM progress
            WHERE zone = %s AND villa_type = %s AND villa_no = %s
              AND (scope = 'ALU' OR scope IS NULL)
            GROUP BY level, cw_code
        ) p ON o.level = p.level AND o.cw_code = p.cw_code
        WHERE o.zone = %s AND o.villa_type = %s AND o.villa_no = %s
          AND (o.scope = 'ALU' OR o.scope IS NULL)
        ORDER BY o.level, o.cw_code
    """, (zone, villa_type, villa_no, zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = f"Villa {villa_no} Status"

    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "CW Code", "Item Type", "Location",
        "Alum Req", "Alum Inst", "Glass Fix Req", "Glass Fix Inst", "Glass Shut Req", "Glass Shut Inst",
        "Status"
    ]
    ws.append(headers)

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="3B536B", end_color="3B536B", fill_type="solid")

    for row in rows:
        level, cw, itype, loc, req_alum, req_gfix, req_gshut, inst_alum, inst_gfix, inst_gshut = row

        if (inst_alum or 0) >= (req_alum or 0) and (inst_gfix or 0) >= (req_gfix or 0) and (inst_gshut or 0) >= (
                req_gshut or 0):
            status = "DONE"
            color = "C6EFCE"
        elif (inst_alum or 0) == 0 and (inst_gfix or 0) == 0 and (inst_gshut or 0) == 0:
            status = "NOT STARTED"
            color = "FFC7CE"
        else:
            status = "IN PROGRESS"
            color = "FFEB9C"

        ws.append([
            zone, villa_type, villa_no, level, cw, itype, loc,
            req_alum, inst_alum,
            req_gfix, inst_gfix,
            req_gshut, inst_gshut,
            status
        ])
        ws.cell(row=ws.max_row, column=14).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename=Villa_{villa_no}_Status.xlsx"})


@app.get("/api/recent-progress")
def get_recent_progress(limit: int = 10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code, 
               alum_inst, glass_fixed_inst, glass_shutter_inst, submitted_at
        FROM progress 
        WHERE (scope = 'ALU' OR scope IS NULL)
        ORDER BY id DESC 
        LIMIT %s
    """, (limit,))
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, row)) for row in rows]


# ==========================================
# BAL (BALUSTRADE) ENDPOINTS
# ==========================================

@app.get("/api/bal/villa_types")
def get_bal_villa_types(zone: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT villa_type, isometric_url, elevation_url, drawing_url 
        FROM openings 
        WHERE zone = %s AND scope = 'BAL'
    """, (zone,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    grouped = {}
    for row in rows:
        vtype = row[0]
        iso = row[1]
        elev = row[2]
        drawing = row[3]
        if vtype not in grouped:
            grouped[vtype] = {"isometric_urls": [], "elevation_urls": [], "drawing_urls": []}
        if iso and iso.strip() != "":
            for u in iso.replace(';', ',').split(','):
                clean_u = u.strip()
                if clean_u and clean_u not in grouped[vtype]["isometric_urls"]:
                    grouped[vtype]["isometric_urls"].append(clean_u)
        if elev and elev.strip() != "":
            for e in elev.replace(';', ',').split(','):
                clean_e = e.strip()
                if clean_e and clean_e not in grouped[vtype]["elevation_urls"]:
                    grouped[vtype]["elevation_urls"].append(clean_e)
        if drawing and drawing.strip() != "":
            for d in drawing.replace(';', ',').split(','):
                clean_d = d.strip()
                if clean_d and clean_d not in grouped[vtype]["drawing_urls"]:
                    grouped[vtype]["drawing_urls"].append(clean_d)

    result = [{
        "villa_type": k,
        "isometric_urls": v["isometric_urls"],
        "elevation_urls": v["elevation_urls"],
        "drawing_urls": v["drawing_urls"]
    } for k, v in sorted(grouped.items())]
    return JSONResponse(content=result)


@app.get("/api/bal/villas")
def get_bal_villas(zone: str, villa_type: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT villa_no FROM openings 
        WHERE zone = %s AND villa_type = %s AND scope = 'BAL' 
        ORDER BY villa_no
    """, (zone, villa_type))
    villas = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=villas)


@app.get("/api/bal/levels")
def get_bal_levels(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT level, MAX(floor_bal_url) as floor_bal_url 
        FROM openings 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND scope = 'BAL' 
        GROUP BY level ORDER BY level
    """, (zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{"level": r[0], "floor_bal_url": r[1] if r[1] else ""} for r in rows])


@app.get("/api/bal/codes")
def get_bal_codes(zone: str, villa_type: str, villa_no: str, level: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cw_code, const_type, bal_bracket_req, bal_typical_glass_req, 
               bal_hold_glass_req, bal_lm, bal_toprail_req
        FROM openings 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND scope = 'BAL' 
        ORDER BY cw_code
    """, (zone, villa_type, villa_no, level))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{
        "cw_code": r[0],
        "const_type": r[1],
        "bal_bracket_req": r[2],
        "bal_typical_glass_req": r[3],
        "bal_hold_glass_req": r[4],
        "bal_lm": float(r[5]) if r[5] else 0,
        "bal_toprail_req": r[6]
    } for r in rows])


@app.get("/api/bal/code_details")
def get_bal_code_details(zone: str, villa_type: str, villa_no: str, level: str, cw_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req, 
               bal_lm, bal_toprail_req, balcony_url, floor_bal_url
        FROM openings 
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s AND scope = 'BAL'
    """, (zone, villa_type, villa_no, level, cw_code))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return JSONResponse(content={
            "const_type": row[0],
            "bal_bracket_req": row[1],
            "bal_typical_glass_req": row[2],
            "bal_hold_glass_req": row[3],
            "bal_lm": float(row[4]) if row[4] else 0,
            "bal_toprail_req": row[5],
            "balcony_url": row[6] or "",
            "floor_bal_url": row[7] or ""
        })
    return JSONResponse(content={})


@app.get("/api/bal/download-all")
def bal_download_all():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT zone, villa_type, villa_no, level, cw_code, const_type,
               bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
               bal_lm, bal_toprail_req, balcony_url, floor_bal_url, isometric_url,
               site_layout_url, elevation_url, in_ex, drawing_url
        FROM openings 
        WHERE scope = 'BAL'
        ORDER BY zone, villa_type, villa_no, level, cw_code
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{
        "zone": r[0], "villa_type": r[1], "villa_no": r[2], "level": r[3],
        "cw_code": r[4], "const_type": r[5],
        "bal_bracket_req": r[6], "bal_typical_glass_req": r[7],
        "bal_hold_glass_req": r[8], "bal_lm": float(r[9]) if r[9] else 0,
        "bal_toprail_req": r[10], "balcony_url": r[11] or "",
        "floor_bal_url": r[12] or "", "isometric_url": r[13] or "",
        "site_layout_url": r[14] or "", "elevation_url": r[15] or "",
        "bracket_type": r[16] or "", "drawing_url": r[17] or ""
    } for r in rows]


@app.get("/api/bal/progress-count")
def get_bal_progress_count():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM progress WHERE scope = 'BAL'")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return {"total": total}


@app.get("/api/bal/progress-all")
def get_bal_progress_all(limit: int = 500, offset: int = 0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code,
               const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
               bal_lm, bal_toprail_req, bal_bracket_inst, bal_typical_glass_inst,
               bal_hold_glass_inst, bal_toprail_inst, notes, submitted_at
        FROM progress
        WHERE scope = 'BAL'
        ORDER BY id ASC
        LIMIT %s OFFSET %s
    """, (limit, offset))
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, row)) for row in rows]


@app.post("/api/bal/submit")
async def submit_bal_form(request: Request):
    try:
        data = await request.json()
        team_leader = data.get('team_leader')
        zone = data.get('zone')
        villa_type = data.get('villa_type')
        villa_no = data.get('villa_no')
        level = data.get('level')
        general_notes = data.get('general_notes', '')
        items = data.get('items', [])

        conn = get_db()
        cursor = conn.cursor()

        for item in items:
            if (int(item.get('bal_bracket_inst', 0)) == 0 and
                    int(item.get('bal_typical_glass_inst', 0)) == 0 and
                    int(item.get('bal_hold_glass_inst', 0)) == 0 and
                    int(item.get('bal_toprail_inst', 0)) == 0):
                continue

            final_notes = item.get('item_notes', '')
            if general_notes:
                final_notes = f"{general_notes} | {final_notes}"

            item_level = str(item.get('level', level))

            cursor.execute("""
                INSERT INTO progress (
                    scope, team_leader, zone, villa_type, villa_no, level, cw_code,
                    const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
                    bal_lm, bal_toprail_req, bal_bracket_inst, bal_typical_glass_inst,
                    bal_hold_glass_inst, bal_toprail_inst, notes
                ) VALUES (
                    'BAL', %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s
                )
            """, (
                str(team_leader), str(zone), str(villa_type), str(villa_no), item_level,
                str(item['cw_code']), str(item.get('const_type', '')),
                int(item.get('bal_bracket_req', 0)), int(item.get('bal_typical_glass_req', 0)),
                int(item.get('bal_hold_glass_req', 0)), float(item.get('bal_lm', 0) or 0),
                int(item.get('bal_toprail_req', 0)),
                int(item.get('bal_bracket_inst', 0)), int(item.get('bal_typical_glass_inst', 0)),
                int(item.get('bal_hold_glass_inst', 0)), int(item.get('bal_toprail_inst', 0)),
                str(final_notes)
            ))

        conn.commit()
        cursor.close()
        conn.close()
        return JSONResponse(content={"status": "success"})
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


# ==========================================
# BAL ADMIN: NOTIFICATIONS & EXCEL EXPORTS
# ==========================================

@app.get("/api/bal/recent-progress")
def get_bal_recent_progress(limit: int = 10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code, 
               bal_bracket_inst, bal_typical_glass_inst, bal_hold_glass_inst, bal_toprail_inst, submitted_at
        FROM progress 
        WHERE scope = 'BAL'
        ORDER BY id DESC 
        LIMIT %s
    """, (limit,))
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, row)) for row in rows]


@app.get("/api/bal/download-excel")
def download_bal_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM progress WHERE scope = 'BAL' ORDER BY id DESC")
    rows = cursor.fetchall()
    col_names = [desc[0] for desc in cursor.description]
    cursor.close()
    conn.close()
    if not rows:
        return HTMLResponse("<h3>No BAL data yet!</h3>")
    wb = Workbook()
    ws = wb.active
    ws.title = "BAL Progress"
    ws.append(col_names)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="0B6CF0", end_color="0B6CF0", fill_type="solid")
    for row in rows:
        ws.append(list(row))
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=bal_progress_report.xlsx"})


@app.get("/api/bal/export-master-excel")
def export_bal_master_excel():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT o.zone, o.villa_type, o.villa_no, o.level, o.cw_code, o.const_type,
               o.bal_bracket_req, o.bal_typical_glass_req, o.bal_hold_glass_req, o.bal_lm, o.bal_toprail_req,
               COALESCE(p.sum_br, 0), COALESCE(p.sum_tg, 0), COALESCE(p.sum_hg, 0), COALESCE(p.sum_tr, 0)
        FROM openings o
        LEFT JOIN (
            SELECT zone, villa_type, villa_no, level, cw_code, 
                   SUM(bal_bracket_inst) as sum_br, 
                   SUM(bal_typical_glass_inst) as sum_tg, 
                   SUM(bal_hold_glass_inst) as sum_hg, 
                   SUM(bal_toprail_inst) as sum_tr
            FROM progress
            WHERE scope = 'BAL'
            GROUP BY zone, villa_type, villa_no, level, cw_code
        ) p ON o.zone = p.zone AND o.villa_type = p.villa_type AND o.villa_no = p.villa_no 
               AND o.level = p.level AND o.cw_code = p.cw_code
        WHERE o.scope = 'BAL'
        ORDER BY o.zone, o.villa_type, o.villa_no, o.level, o.cw_code
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    # Keep villas that have at least one installed > 0
    villas_with_progress = set()
    for row in rows:
        zone, vtype, vno, level, cw, const_t, req_br, req_tg, req_hg, lm, req_tr, inst_br, inst_tg, inst_hg, inst_tr = row
        if (inst_br or 0) > 0 or (inst_tg or 0) > 0 or (inst_hg or 0) > 0 or (inst_tr or 0) > 0:
            villas_with_progress.add((zone, vtype, vno))

    wb = Workbook()
    ws = wb.active
    ws.title = "BAL Master Status"

    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "BAL Code", "Const.",
        "Bracket Req", "Bracket Inst", "Typical Glass Req", "Typical Glass Inst",
        "Hold Glass Req", "Hold Glass Inst", "LM (Display)", "Toprail Req", "Toprail Inst",
        "Status"
    ]
    ws.append(headers)

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="3B536B", end_color="3B536B", fill_type="solid")

    for row in rows:
        zone, vtype, vno, level, cw, const_t, req_br, req_tg, req_hg, lm, req_tr, inst_br, inst_tg, inst_hg, inst_tr = row

        if (zone, vtype, vno) not in villas_with_progress:
            continue

        if ((inst_br or 0) >= (req_br or 0) and (inst_tg or 0) >= (req_tg or 0) and
                (inst_hg or 0) >= (req_hg or 0) and (inst_tr or 0) >= (req_tr or 0)):
            status = "DONE"
            color = "C6EFCE"
        else:
            status = "IN PROGRESS"
            color = "FFEB9C"

        ws.append([
            zone, vtype, vno, level, cw, const_t or "",
            req_br, inst_br, req_tg, inst_tg, req_hg, inst_hg, lm, req_tr, inst_tr,
            status
        ])
        ws.cell(row=ws.max_row, column=16).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=Master_BAL_Status.xlsx"})


@app.get("/api/bal/export-villa-excel")
def export_bal_villa_excel(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT o.level, o.cw_code, o.const_type, 
               o.bal_bracket_req, o.bal_typical_glass_req, o.bal_hold_glass_req, o.bal_lm, o.bal_toprail_req,
               COALESCE(p.sum_br, 0), COALESCE(p.sum_tg, 0), COALESCE(p.sum_hg, 0), COALESCE(p.sum_tr, 0)
        FROM openings o
        LEFT JOIN (
            SELECT level, cw_code, 
                   SUM(bal_bracket_inst) as sum_br, 
                   SUM(bal_typical_glass_inst) as sum_tg, 
                   SUM(bal_hold_glass_inst) as sum_hg, 
                   SUM(bal_toprail_inst) as sum_tr
            FROM progress
            WHERE zone = %s AND villa_type = %s AND villa_no = %s AND scope = 'BAL'
            GROUP BY level, cw_code
        ) p ON o.level = p.level AND o.cw_code = p.cw_code
        WHERE o.zone = %s AND o.villa_type = %s AND o.villa_no = %s AND o.scope = 'BAL'
        ORDER BY o.level, o.cw_code
    """, (zone, villa_type, villa_no, zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = f"Villa {villa_no} BAL"

    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "BAL Code", "Const.",
        "Bracket Req", "Bracket Inst", "Typical Glass Req", "Typical Glass Inst",
        "Hold Glass Req", "Hold Glass Inst", "LM (Display)", "Toprail Req", "Toprail Inst",
        "Status"
    ]
    ws.append(headers)

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="3B536B", end_color="3B536B", fill_type="solid")

    for row in rows:
        level, cw, const_t, req_br, req_tg, req_hg, lm, req_tr, inst_br, inst_tg, inst_hg, inst_tr = row

        if ((inst_br or 0) >= (req_br or 0) and (inst_tg or 0) >= (req_tg or 0) and
                (inst_hg or 0) >= (req_hg or 0) and (inst_tr or 0) >= (req_tr or 0)):
            status = "DONE"
            color = "C6EFCE"
        elif (inst_br or 0) == 0 and (inst_tg or 0) == 0 and (inst_hg or 0) == 0 and (inst_tr or 0) == 0:
            status = "NOT STARTED"
            color = "FFC7CE"
        else:
            status = "IN PROGRESS"
            color = "FFEB9C"

        ws.append([
            zone, villa_type, villa_no, level, cw, const_t or "",
            req_br, inst_br, req_tg, inst_tg, req_hg, inst_hg, lm, req_tr, inst_tr,
            status
        ])
        ws.cell(row=ws.max_row, column=16).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length: max_length = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[column].width = max_length + 2

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename=Villa_{villa_no}_BAL_Status.xlsx"})


@app.post("/api/export-compact-status-excel")
async def export_compact_status_excel(request: Request):
    try:
        data = await request.json()
        title = data.get("title", "Status")
        rows = data.get("rows", [])
        totals = data.get("totals", {})

        has_villa_type = any("villa_type" in r for r in rows)
        title_lower = str(title).lower()
        is_item = "item" in title_lower
        is_zone_col = title_lower.endswith("(by zone)") or "(by zone)" in title_lower

        if is_item:
            headers = [
                "Item Type", "Villas", "Units",
                "Alum Req", "Alum Inst",
                "Glass Fix Req", "Glass Fix Inst",
                "Glass Shut Req", "Glass Shut Inst",
                "%", "Status"
            ]
        elif has_villa_type:
            headers = [
                "Villa No", "Villa Type", "Villa W/P", "Units",
                "Alum Req", "Alum Inst",
                "Glass Fix Req", "Glass Fix Inst",
                "Glass Shut Req", "Glass Shut Inst",
                "%", "Status"
            ]
        elif is_zone_col:
            headers = [
                "Zone", "Villas", "Villa W/P", "Units",
                "Alum Req", "Alum Inst",
                "Glass Fix Req", "Glass Fix Inst",
                "Glass Shut Req", "Glass Shut Inst",
                "%", "Status"
            ]
        else:
            headers = [
                "Group", "Villas", "Villa W/P", "Units",
                "Alum Req", "Alum Inst",
                "Glass Fix Req", "Glass Fix Inst",
                "Glass Shut Req", "Glass Shut Inst",
                "%", "Status"
            ]

        wb = Workbook()
        ws = wb.active
        ws.title = "Status"

        ws.append([title] + [""] * (len(headers) - 1))
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        ws.cell(row=1, column=1).font = Font(bold=True, size=14)
        ws.cell(row=1, column=1).alignment = Alignment(horizontal="center")

        ws.append(headers)
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="3B536B", end_color="3B536B", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for r in rows:
            if is_item:
                row_vals = [
                    r.get("label", ""),
                    r.get("villas", 0),
                    r.get("units", 0),
                    r.get("req_alum", 0), r.get("inst_alum", 0),
                    r.get("req_gfix", 0), r.get("inst_gfix", 0),
                    r.get("req_gshut", 0), r.get("inst_gshut", 0),
                    f"{r.get('percent', 0)}%",
                    r.get("status", "")
                ]
            elif has_villa_type:
                row_vals = [
                    r.get("label", ""),
                    r.get("villa_type", ""),
                    r.get("startedVillas", 0),
                    r.get("units", 0),
                    r.get("req_alum", 0), r.get("inst_alum", 0),
                    r.get("req_gfix", 0), r.get("inst_gfix", 0),
                    r.get("req_gshut", 0), r.get("inst_gshut", 0),
                    f"{r.get('percent', 0)}%",
                    r.get("status", "")
                ]
            else:
                row_vals = [
                    r.get("label", ""),
                    r.get("villas", 0),
                    r.get("startedVillas", 0),
                    r.get("units", 0),
                    r.get("req_alum", 0), r.get("inst_alum", 0),
                    r.get("req_gfix", 0), r.get("inst_gfix", 0),
                    r.get("req_gshut", 0), r.get("inst_gshut", 0),
                    f"{r.get('percent', 0)}%",
                    r.get("status", "")
                ]

            ws.append(row_vals)
            row_index = ws.max_row

            status = str(r.get("status", ""))
            if "Done" in status:
                fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
                font = Font(bold=True, color="155724")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font
            elif "In Progress" in status:
                fill = PatternFill(start_color="FFE8B3", end_color="FFE8B3", fill_type="solid")
                font = Font(bold=True, color="856404")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font

        if is_item:
            totals_vals = [
                "Totals",
                totals.get("villas", 0),
                totals.get("units", 0),
                totals.get("req_alum", 0), totals.get("inst_alum", 0),
                totals.get("req_gfix", 0), totals.get("inst_gfix", 0),
                totals.get("req_gshut", 0), totals.get("inst_gshut", 0),
                f"{totals.get('percent', 0)}%",
                totals.get("status", "")
            ]
        elif has_villa_type:
            totals_vals = [
                "Totals",
                f"{totals.get('villas', 0)} villas",
                totals.get("startedVillas", 0),
                totals.get("units", 0),
                totals.get("req_alum", 0), totals.get("inst_alum", 0),
                totals.get("req_gfix", 0), totals.get("inst_gfix", 0),
                totals.get("req_gshut", 0), totals.get("inst_gshut", 0),
                f"{totals.get('percent', 0)}%",
                totals.get("status", "")
            ]
        else:
            totals_vals = [
                "Totals",
                totals.get("villas", 0),
                totals.get("startedVillas", 0),
                totals.get("units", 0),
                totals.get("req_alum", 0), totals.get("inst_alum", 0),
                totals.get("req_gfix", 0), totals.get("inst_gfix", 0),
                totals.get("req_gshut", 0), totals.get("inst_gshut", 0),
                f"{totals.get('percent', 0)}%",
                totals.get("status", "")
            ]

        ws.append(totals_vals)
        for cell in ws[ws.max_row]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="EEF1F4", end_color="EEF1F4", fill_type="solid")

        from openpyxl.utils import get_column_letter
        for col_idx in range(1, len(headers) + 1):
            col_letter = get_column_letter(col_idx)
            max_len = 0
            for row_idx in range(2, ws.max_row + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                if cell.value is not None:
                    val_len = len(str(cell.value))
                    if val_len > max_len:
                        max_len = val_len
            ws.column_dimensions[col_letter].width = max_len + 3

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=status_export.xlsx"}
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


@app.post("/api/bal/export-compact-status-excel")
async def export_bal_compact_status_excel(request: Request):
    try:
        data = await request.json()
        title = data.get("title", "Status")
        rows = data.get("rows", [])
        totals = data.get("totals", {})

        has_villa_type = any("villa_type" in r for r in rows)
        title_lower = str(title).lower()
        is_inex = "in/ex" in title_lower or "in_ex" in title_lower or "bracket" in title_lower
        is_zone_col = "(by zone)" in title_lower
        is_level_col = "(by level)" in title_lower

        if has_villa_type:
            headers = [
                "Villa No", "Villa Type", "Villa W/P", "Units",
                "Bracket Req", "Bracket Inst",
                "Typ. Glass Req", "Typ. Glass Inst",
                "Hold Glass Req", "Hold Glass Inst",
                "Toprail Req", "Toprail Inst",
                "%", "Status"
            ]
        elif is_inex:
            headers = [
                "bracket_type", "Villas", "Villa W/P", "Units",
                "Bracket Req", "Bracket Inst",
                "Typ. Glass Req", "Typ. Glass Inst",
                "Hold Glass Req", "Hold Glass Inst",
                "Toprail Req", "Toprail Inst",
                "%", "Status"
            ]
        elif is_level_col:
            headers = [
                "Level", "Villas", "Units",
                "Bracket Req", "Bracket Inst",
                "Typ. Glass Req", "Typ. Glass Inst",
                "Hold Glass Req", "Hold Glass Inst",
                "Toprail Req", "Toprail Inst",
                "%", "Status"
            ]
        elif is_zone_col:
            headers = [
                "Zone", "Villas", "Villa W/P", "Units",
                "Bracket Req", "Bracket Inst",
                "Typ. Glass Req", "Typ. Glass Inst",
                "Hold Glass Req", "Hold Glass Inst",
                "Toprail Req", "Toprail Inst",
                "%", "Status"
            ]
        else:
            headers = [
                "Group", "Villas", "Villa W/P", "Units",
                "Bracket Req", "Bracket Inst",
                "Typ. Glass Req", "Typ. Glass Inst",
                "Hold Glass Req", "Hold Glass Inst",
                "Toprail Req", "Toprail Inst",
                "%", "Status"
            ]

        wb = Workbook()
        ws = wb.active
        ws.title = "BAL Status"

        ws.append([title] + [""] * (len(headers) - 1))
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        ws.cell(row=1, column=1).font = Font(bold=True, size=14)
        ws.cell(row=1, column=1).alignment = Alignment(horizontal="center")

        ws.append(headers)
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="B85C5C", end_color="B85C5C", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for r in rows:
            if has_villa_type:
                row_vals = [
                    r.get("label", ""), r.get("villa_type", ""), r.get("startedVillas", 0), r.get("units", 0),
                    r.get("req_br", 0), r.get("inst_br", 0),
                    r.get("req_tg", 0), r.get("inst_tg", 0),
                    r.get("req_hg", 0), r.get("inst_hg", 0),
                    r.get("req_tr", 0), r.get("inst_tr", 0),
                    f"{r.get('percent', 0)}%", r.get("status", "")
                ]
            elif is_level_col:
                row_vals = [
                    r.get("label", ""), r.get("villas", 0), r.get("units", 0),
                    r.get("req_br", 0), r.get("inst_br", 0),
                    r.get("req_tg", 0), r.get("inst_tg", 0),
                    r.get("req_hg", 0), r.get("inst_hg", 0),
                    r.get("req_tr", 0), r.get("inst_tr", 0),
                    f"{r.get('percent', 0)}%", r.get("status", "")
                ]
            else:
                row_vals = [
                    r.get("label", ""), r.get("villas", 0), r.get("startedVillas", 0), r.get("units", 0),
                    r.get("req_br", 0), r.get("inst_br", 0),
                    r.get("req_tg", 0), r.get("inst_tg", 0),
                    r.get("req_hg", 0), r.get("inst_hg", 0),
                    r.get("req_tr", 0), r.get("inst_tr", 0),
                    f"{r.get('percent', 0)}%", r.get("status", "")
                ]

            ws.append(row_vals)
            row_index = ws.max_row
            status = str(r.get("status", ""))
            if "Done" in status:
                fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
                font = Font(bold=True, color="155724")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font
            elif "In Progress" in status:
                fill = PatternFill(start_color="FFE8B3", end_color="FFE8B3", fill_type="solid")
                font = Font(bold=True, color="856404")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font

        if has_villa_type:
            totals_vals = [
                "Totals", f"{totals.get('villas', 0)} villas", totals.get("startedVillas", 0), totals.get("units", 0),
                totals.get("req_br", 0), totals.get("inst_br", 0),
                totals.get("req_tg", 0), totals.get("inst_tg", 0),
                totals.get("req_hg", 0), totals.get("inst_hg", 0),
                totals.get("req_tr", 0), totals.get("inst_tr", 0),
                f"{totals.get('percent', 0)}%", totals.get("status", "")
            ]
        elif is_level_col:
            totals_vals = [
                "Totals", totals.get("villas", 0), totals.get("units", 0),
                totals.get("req_br", 0), totals.get("inst_br", 0),
                totals.get("req_tg", 0), totals.get("inst_tg", 0),
                totals.get("req_hg", 0), totals.get("inst_hg", 0),
                totals.get("req_tr", 0), totals.get("inst_tr", 0),
                f"{totals.get('percent', 0)}%", totals.get("status", "")
            ]
        else:
            totals_vals = [
                "Totals", totals.get("villas", 0), totals.get("startedVillas", 0), totals.get("units", 0),
                totals.get("req_br", 0), totals.get("inst_br", 0),
                totals.get("req_tg", 0), totals.get("inst_tg", 0),
                totals.get("req_hg", 0), totals.get("inst_hg", 0),
                totals.get("req_tr", 0), totals.get("inst_tr", 0),
                f"{totals.get('percent', 0)}%", totals.get("status", "")
            ]

        ws.append(totals_vals)
        for cell in ws[ws.max_row]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="EEF1F4", end_color="EEF1F4", fill_type="solid")

        from openpyxl.utils import get_column_letter
        for col_idx in range(1, len(headers) + 1):
            col_letter = get_column_letter(col_idx)
            max_len = 0
            for row_idx in range(2, ws.max_row + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                if cell.value is not None:
                    val_len = len(str(cell.value))
                    if val_len > max_len:
                        max_len = val_len
            ws.column_dimensions[col_letter].width = max_len + 3

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return StreamingResponse(
            output,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=bal_status_export.xlsx"}
        )
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


# ==========================================
# SHW (SHOWER) ENDPOINTS
# ==========================================

@app.get("/api/shw/villa_types")
def get_shw_villa_types(zone: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT villa_type, isometric_url, elevation_url, drawing_url
        FROM openings
        WHERE zone = %s AND scope = 'SHW'
    """, (zone,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    grouped = {}
    for row in rows:
        vtype, iso, elev, drawing = row
        if vtype not in grouped:
            grouped[vtype] = {"isometric_urls": [], "elevation_urls": [], "drawing_urls": []}
        if iso and iso.strip():
            for u in iso.replace(';', ',').split(','):
                c = u.strip()
                if c and c not in grouped[vtype]["isometric_urls"]:
                    grouped[vtype]["isometric_urls"].append(c)
        if elev and elev.strip():
            for e in elev.replace(';', ',').split(','):
                c = e.strip()
                if c and c not in grouped[vtype]["elevation_urls"]:
                    grouped[vtype]["elevation_urls"].append(c)
        if drawing and drawing.strip():
            for d in drawing.replace(';', ',').split(','):
                c = d.strip()
                if c and c not in grouped[vtype]["drawing_urls"]:
                    grouped[vtype]["drawing_urls"].append(c)
    result = [{"villa_type": k, "isometric_urls": v["isometric_urls"],
               "elevation_urls": v["elevation_urls"], "drawing_urls": v["drawing_urls"]}
              for k, v in sorted(grouped.items())]
    return JSONResponse(content=result)


@app.get("/api/shw/villas")
def get_shw_villas(zone: str, villa_type: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT villa_no FROM openings
        WHERE zone = %s AND villa_type = %s AND scope = 'SHW'
        ORDER BY villa_no
    """, (zone, villa_type))
    villas = [r[0] for r in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=villas)


@app.get("/api/shw/levels")
def get_shw_levels(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT level, MAX(floor_shower_url) as floor_shower_url
        FROM openings
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND scope = 'SHW'
        GROUP BY level ORDER BY level
    """, (zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{"level": r[0], "floor_shower_url": r[1] or ""} for r in rows])


@app.get("/api/shw/codes")
def get_shw_codes(zone: str, villa_type: str, villa_no: str, level: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT cw_code, const_type, item_type, location,
               shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm
        FROM openings
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND scope = 'SHW'
        ORDER BY cw_code
    """, (zone, villa_type, villa_no, level))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{
        "cw_code": r[0], "const_type": r[1], "item_type": r[2], "location": r[3],
        "shw_sub_req": r[4], "shw_channel_req": r[5], "gl_door_req": r[6],
        "gl_notched_req": r[7], "gl_plain_req": r[8], "gl_total_req": r[9],
        "lm": float(r[10]) if r[10] else 0
    } for r in rows])


@app.get("/api/shw/code_details")
def get_shw_code_details(zone: str, villa_type: str, villa_no: str, level: str, cw_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT const_type, item_type, location,
               shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
               shower_url, floor_shower_url
        FROM openings
        WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s AND scope = 'SHW'
    """, (zone, villa_type, villa_no, level, cw_code))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return JSONResponse(content={
            "const_type": row[0], "item_type": row[1], "location": row[2],
            "shw_sub_req": row[3], "shw_channel_req": row[4], "gl_door_req": row[5],
            "gl_notched_req": row[6], "gl_plain_req": row[7], "gl_total_req": row[8],
            "lm": float(row[9]) if row[9] else 0,
            "shower_url": row[10] or "", "floor_shower_url": row[11] or ""
        })
    return JSONResponse(content={})


@app.get("/api/shw/download-all")
def shw_download_all():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT zone, villa_type, villa_no, level, cw_code, const_type, item_type, location,
               shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
               site_layout_url, elevation_url, shower_url, drawing_url, floor_shower_url, isometric_url
        FROM openings
        WHERE scope = 'SHW'
        ORDER BY zone, villa_type, villa_no, level, cw_code
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{
        "zone": r[0], "villa_type": r[1], "villa_no": r[2], "level": r[3], "cw_code": r[4],
        "const_type": r[5] or "", "item_type": r[6] or "", "location": r[7] or "",
        "shw_sub_req": r[8], "shw_channel_req": r[9], "gl_door_req": r[10],
        "gl_notched_req": r[11], "gl_plain_req": r[12], "gl_total_req": r[13],
        "lm": float(r[14]) if r[14] else 0,
        "site_layout_url": r[15] or "", "elevation_url": r[16] or "",
        "shower_url": r[17] or "", "drawing_url": r[18] or "",
        "floor_shower_url": r[19] or "", "isometric_url": r[20] or ""
    } for r in rows]


@app.get("/api/shw/progress-count")
def get_shw_progress_count():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM progress WHERE scope = 'SHW'")
    total = cursor.fetchone()[0]
    cursor.close()
    conn.close()
    return {"total": total}


@app.get("/api/shw/progress-all")
def get_shw_progress_all(limit: int = 500, offset: int = 0):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code,
               const_type, item_type, location,
               shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
               shw_sub_inst, shw_channel_inst, gl_door_inst, gl_notched_inst, gl_plain_inst,
               notes, submitted_at
        FROM progress
        WHERE scope = 'SHW'
        ORDER BY id ASC
        LIMIT %s OFFSET %s
    """, (limit, offset))
    rows = cursor.fetchall()
    col_names = [d[0] for d in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, r)) for r in rows]


@app.post("/api/shw/submit")
async def submit_shw_form(request: Request):
    try:
        data = await request.json()
        team_leader = data.get('team_leader')
        zone = data.get('zone')
        villa_type = data.get('villa_type')
        villa_no = data.get('villa_no')
        level = data.get('level')
        general_notes = data.get('general_notes', '')
        items = data.get('items', [])

        conn = get_db()
        cursor = conn.cursor()

        for item in items:
            if (int(item.get('shw_sub_inst', 0)) == 0 and
                    int(item.get('shw_channel_inst', 0)) == 0 and
                    int(item.get('gl_door_inst', 0)) == 0 and
                    int(item.get('gl_notched_inst', 0)) == 0 and
                    int(item.get('gl_plain_inst', 0)) == 0):
                continue

            final_notes = item.get('item_notes', '')
            if general_notes:
                final_notes = f"{general_notes} | {final_notes}"

            item_level = str(item.get('level', level))

            cursor.execute("""
                INSERT INTO progress (
                    scope, team_leader, zone, villa_type, villa_no, level, cw_code,
                    const_type, item_type, location,
                    shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
                    shw_sub_inst, shw_channel_inst, gl_door_inst, gl_notched_inst, gl_plain_inst, notes
                ) VALUES (
                    'SHW', %s, %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s
                )
            """, (
                str(team_leader), str(zone), str(villa_type), str(villa_no), item_level,
                str(item['cw_code']),
                str(item.get('const_type', '')), str(item.get('item_type', '')), str(item.get('location', '')),
                int(item.get('shw_sub_req', 0)), int(item.get('shw_channel_req', 0)),
                int(item.get('gl_door_req', 0)), int(item.get('gl_notched_req', 0)),
                int(item.get('gl_plain_req', 0)), int(item.get('gl_total_req', 0)),
                float(item.get('lm', 0) or 0),
                int(item.get('shw_sub_inst', 0)), int(item.get('shw_channel_inst', 0)),
                int(item.get('gl_door_inst', 0)), int(item.get('gl_notched_inst', 0)),
                int(item.get('gl_plain_inst', 0)),
                str(final_notes)
            ))

        conn.commit()
        cursor.close()
        conn.close()
        return JSONResponse(content={"status": "success"})
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)


@app.get("/api/shw/recent-progress")
def get_shw_recent_progress(limit: int = 10):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, team_leader, zone, villa_type, villa_no, level, cw_code,
               shw_sub_inst, shw_channel_inst, gl_door_inst, gl_notched_inst, gl_plain_inst, submitted_at
        FROM progress
        WHERE scope = 'SHW'
        ORDER BY id DESC LIMIT %s
    """, (limit,))
    rows = cursor.fetchall()
    col_names = [d[0] for d in cursor.description]
    cursor.close()
    conn.close()
    return [dict(zip(col_names, r)) for r in rows]


# ==========================================
# SHW EXCEL EXPORTS
# ==========================================

@app.get("/api/shw/download-excel")
def download_shw_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM progress WHERE scope = 'SHW' ORDER BY id DESC")
    rows = cursor.fetchall()
    col_names = [d[0] for d in cursor.description]
    cursor.close()
    conn.close()
    if not rows:
        return HTMLResponse("<h3>No SHW data yet!</h3>")
    wb = Workbook()
    ws = wb.active
    ws.title = "SHW Progress"
    ws.append(col_names)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="0B6CF0", end_color="0B6CF0", fill_type="solid")
    for row in rows:
        ws.append(list(row))
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output,
                             media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=shw_progress_report.xlsx"})


@app.get("/api/shw/export-master-excel")
def export_shw_master_excel():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.zone, o.villa_type, o.villa_no, o.level, o.cw_code, o.const_type, o.item_type, o.location,
               o.shw_sub_req, o.shw_channel_req, o.gl_door_req, o.gl_notched_req, o.gl_plain_req, o.gl_total_req, o.lm,
               COALESCE(p.sum_sub, 0), COALESCE(p.sum_ch, 0), COALESCE(p.sum_gd, 0), COALESCE(p.sum_gn, 0), COALESCE(p.sum_gp, 0)
        FROM openings o
        LEFT JOIN (
            SELECT zone, villa_type, villa_no, level, cw_code,
                   SUM(shw_sub_inst) as sum_sub,
                   SUM(shw_channel_inst) as sum_ch,
                   SUM(gl_door_inst) as sum_gd,
                   SUM(gl_notched_inst) as sum_gn,
                   SUM(gl_plain_inst) as sum_gp
            FROM progress WHERE scope = 'SHW'
            GROUP BY zone, villa_type, villa_no, level, cw_code
        ) p ON o.zone = p.zone AND o.villa_type = p.villa_type AND o.villa_no = p.villa_no
               AND o.level = p.level AND o.cw_code = p.cw_code
        WHERE o.scope = 'SHW'
        ORDER BY o.zone, o.villa_type, o.villa_no, o.level, o.cw_code
    """)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    villas_with_progress = set()
    for row in rows:
        (zone, vtype, vno, level, cw, const_t, itype, loc,
         r_sub, r_ch, r_gd, r_gn, r_gp, r_tot, lm,
         i_sub, i_ch, i_gd, i_gn, i_gp) = row
        if (i_sub or 0) > 0 or (i_ch or 0) > 0 or (i_gd or 0) > 0 or (i_gn or 0) > 0 or (i_gp or 0) > 0:
            villas_with_progress.add((zone, vtype, vno))

    wb = Workbook()
    ws = wb.active
    ws.title = "SHW Master"
    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "SHW Code", "Const.", "Item Type", "Location",
        "Sub Req", "Sub Inst", "Channel Req", "Channel Inst",
        "Glass Door Req", "Glass Door Inst", "Glass Notched Req", "Glass Notched Inst",
        "Glass Plain Req", "Glass Plain Inst", "Glass Total Req", "LM (Display)", "Status"
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="2F7D7A", end_color="2F7D7A", fill_type="solid")

    for row in rows:
        (zone, vtype, vno, level, cw, const_t, itype, loc,
         r_sub, r_ch, r_gd, r_gn, r_gp, r_tot, lm,
         i_sub, i_ch, i_gd, i_gn, i_gp) = row
        if (zone, vtype, vno) not in villas_with_progress:
            continue
        all_done = ((i_sub or 0) >= (r_sub or 0) and (i_ch or 0) >= (r_ch or 0)
                    and (i_gd or 0) >= (r_gd or 0) and (i_gn or 0) >= (r_gn or 0) and (i_gp or 0) >= (r_gp or 0))
        status = "DONE" if all_done else "IN PROGRESS"
        color = "C6EFCE" if all_done else "FFEB9C"
        ws.append([
            zone, vtype, vno, level, cw, const_t or "", itype or "", loc or "",
            r_sub, i_sub, r_ch, i_ch, r_gd, i_gd, r_gn, i_gn, r_gp, i_gp, r_tot, lm, status
        ])
        ws.cell(row=ws.max_row, column=21).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        ml = 0
        col_l = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > ml: ml = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[col_l].width = ml + 2
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output,
                             media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": "attachment; filename=Master_SHW_Status.xlsx"})


@app.get("/api/shw/export-villa-excel")
def export_shw_villa_excel(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT o.level, o.cw_code, o.const_type, o.item_type, o.location,
               o.shw_sub_req, o.shw_channel_req, o.gl_door_req, o.gl_notched_req, o.gl_plain_req, o.gl_total_req, o.lm,
               COALESCE(p.sum_sub, 0), COALESCE(p.sum_ch, 0), COALESCE(p.sum_gd, 0), COALESCE(p.sum_gn, 0), COALESCE(p.sum_gp, 0)
        FROM openings o
        LEFT JOIN (
            SELECT level, cw_code,
                   SUM(shw_sub_inst) as sum_sub, SUM(shw_channel_inst) as sum_ch,
                   SUM(gl_door_inst) as sum_gd, SUM(gl_notched_inst) as sum_gn, SUM(gl_plain_inst) as sum_gp
            FROM progress WHERE zone = %s AND villa_type = %s AND villa_no = %s AND scope = 'SHW'
            GROUP BY level, cw_code
        ) p ON o.level = p.level AND o.cw_code = p.cw_code
        WHERE o.zone = %s AND o.villa_type = %s AND o.villa_no = %s AND o.scope = 'SHW'
        ORDER BY o.level, o.cw_code
    """, (zone, villa_type, villa_no, zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.title = f"Villa {villa_no} SHW"
    headers = [
        "Zone", "Villa Type", "Villa No", "Level", "SHW Code", "Const.", "Item Type", "Location",
        "Sub Req", "Sub Inst", "Channel Req", "Channel Inst",
        "Glass Door Req", "Glass Door Inst", "Glass Notched Req", "Glass Notched Inst",
        "Glass Plain Req", "Glass Plain Inst", "Glass Total Req", "LM (Display)", "Status"
    ]
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(start_color="2F7D7A", end_color="2F7D7A", fill_type="solid")

    for row in rows:
        (level, cw, const_t, itype, loc,
         r_sub, r_ch, r_gd, r_gn, r_gp, r_tot, lm,
         i_sub, i_ch, i_gd, i_gn, i_gp) = row
        all_done = ((i_sub or 0) >= (r_sub or 0) and (i_ch or 0) >= (r_ch or 0)
                    and (i_gd or 0) >= (r_gd or 0) and (i_gn or 0) >= (r_gn or 0) and (i_gp or 0) >= (r_gp or 0))
        if all_done:
            status = "DONE";
            color = "C6EFCE"
        elif all((i_sub or 0) == 0 and (i_ch or 0) == 0 and (i_gd or 0) == 0 and (i_gn or 0) == 0 and (i_gp or 0) == 0):
            status = "NOT STARTED";
            color = "FFC7CE"
        else:
            status = "IN PROGRESS";
            color = "FFEB9C"
        ws.append([
            zone, villa_type, villa_no, level, cw, const_t or "", itype or "", loc or "",
            r_sub, i_sub, r_ch, i_ch, r_gd, i_gd, r_gn, i_gn, r_gp, i_gp, r_tot, lm, status
        ])
        ws.cell(row=ws.max_row, column=21).fill = PatternFill(start_color=color, end_color=color, fill_type="solid")

    for col in ws.columns:
        ml = 0
        col_l = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > ml: ml = len(str(cell.value))
            except:
                pass
        ws.column_dimensions[col_l].width = ml + 2
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return StreamingResponse(output,
                             media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f"attachment; filename=Villa_{villa_no}_SHW_Status.xlsx"})


@app.post("/api/shw/export-compact-status-excel")
async def export_shw_compact_status_excel(request: Request):
    try:
        data = await request.json()
        title = data.get("title", "Status")
        rows = data.get("rows", [])
        totals = data.get("totals", {})

        has_villa_type = any("villa_type" in r for r in rows)
        title_lower = str(title).lower()
        is_item = "item" in title_lower
        is_zone_col = "(by zone)" in title_lower

        qty_headers = ["Sub Req", "Sub Inst", "Channel Req", "Channel Inst",
                       "Gls Door Req", "Gls Door Inst", "Gls Notched Req", "Gls Notched Inst",
                       "Gls Plain Req", "Gls Plain Inst", "%", "Status"]

        if is_item:
            headers = ["Item Type", "Villas", "Units"] + qty_headers
        elif has_villa_type:
            headers = ["Villa No", "Villa Type", "Villa W/P", "Units"] + qty_headers
        elif is_zone_col:
            headers = ["Zone", "Villas", "Villa W/P", "Units"] + qty_headers
        else:
            headers = ["Group", "Villas", "Villa W/P", "Units"] + qty_headers

        wb = Workbook()
        ws = wb.active
        ws.title = "SHW Status"
        ws.append([title] + [""] * (len(headers) - 1))
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
        ws.cell(row=1, column=1).font = Font(bold=True, size=14)
        ws.cell(row=1, column=1).alignment = Alignment(horizontal="center")

        ws.append(headers)
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill(start_color="2F7D7A", end_color="2F7D7A", fill_type="solid")
            cell.alignment = Alignment(horizontal="center", vertical="center")

        for r in rows:
            base = [r.get("label", "")]
            if is_item:
                base += [r.get("villas", 0), r.get("units", 0)]
            elif has_villa_type:
                base += [r.get("villa_type", ""), r.get("startedVillas", 0), r.get("units", 0)]
            else:
                base += [r.get("villas", 0), r.get("startedVillas", 0), r.get("units", 0)]

            vals = base + [
                r.get("req_sub", 0), r.get("inst_sub", 0),
                r.get("req_ch", 0), r.get("inst_ch", 0),
                r.get("req_gd", 0), r.get("inst_gd", 0),
                r.get("req_gn", 0), r.get("inst_gn", 0),
                r.get("req_gp", 0), r.get("inst_gp", 0),
                f"{r.get('percent', 0)}%", r.get("status", "")
            ]
            ws.append(vals)
            row_index = ws.max_row
            status = str(r.get("status", ""))
            if "Done" in status:
                fill = PatternFill(start_color="D4EDDA", end_color="D4EDDA", fill_type="solid")
                font = Font(bold=True, color="155724")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font
            elif "In Progress" in status:
                fill = PatternFill(start_color="FFE8B3", end_color="FFE8B3", fill_type="solid")
                font = Font(bold=True, color="856404")
                for c in (1, 2):
                    ws.cell(row=row_index, column=c).fill = fill
                    ws.cell(row=row_index, column=c).font = font

        if is_item:
            tbase = ["Totals", totals.get("villas", 0), totals.get("units", 0)]
        elif has_villa_type:
            tbase = ["Totals", f"{totals.get('villas', 0)} villas", totals.get("startedVillas", 0),
                     totals.get("units", 0)]
        else:
            tbase = ["Totals", totals.get("villas", 0), totals.get("startedVillas", 0), totals.get("units", 0)]

        tvals = tbase + [
            totals.get("req_sub", 0), totals.get("inst_sub", 0),
            totals.get("req_ch", 0), totals.get("inst_ch", 0),
            totals.get("req_gd", 0), totals.get("inst_gd", 0),
            totals.get("req_gn", 0), totals.get("inst_gn", 0),
            totals.get("req_gp", 0), totals.get("inst_gp", 0),
            f"{totals.get('percent', 0)}%", totals.get("status", "")
        ]
        ws.append(tvals)
        for cell in ws[ws.max_row]:
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="EEF1F4", end_color="EEF1F4", fill_type="solid")

        from openpyxl.utils import get_column_letter
        for col_idx in range(1, len(headers) + 1):
            col_l = get_column_letter(col_idx)
            ml = 0
            for row_idx in range(2, ws.max_row + 1):
                cell = ws.cell(row=row_idx, column=col_idx)
                if cell.value is not None:
                    vl = len(str(cell.value))
                    if vl > ml: ml = vl
            ws.column_dimensions[col_l].width = ml + 3

        output = io.BytesIO()
        wb.save(output)
        output.seek(0)
        return StreamingResponse(output,
                                 media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                 headers={"Content-Disposition": "attachment; filename=shw_status_export.xlsx"})
    except Exception as e:
        traceback.print_exc()
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)
