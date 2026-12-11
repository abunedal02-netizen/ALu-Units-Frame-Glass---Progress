import json

# 1. CREATE MAIN.PY
main_code = """from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse, FileResponse
from fastapi.templating import Jinja2Templates
import os
import psycopg2
from datetime import date
import io
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
import traceback

app = FastAPI()
templates = Jinja2Templates(directory="templates")
DATABASE_URL = os.environ.get("DATABASE_URL", "postgresql://postgres.xxxx:[YOUR-PASSWORD]@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres")

def get_db():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("CREATE TABLE IF NOT EXISTS progress (id SERIAL PRIMARY KEY, team_leader TEXT, zone TEXT, villa_type TEXT, villa_no TEXT, level TEXT, cw_code TEXT, description TEXT, item_type TEXT, location TEXT, alum_req INTEGER, glass_fixed_req INTEGER, glass_shutter_req INTEGER, alum_inst INTEGER, glass_fixed_inst INTEGER, glass_shutter_inst INTEGER, notes TEXT, submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        conn.commit()
        cursor.close()
        conn.close()
        print("Database connected and progress table ready.")
    except Exception as e:
        print(f"Database connection error: {e}")

init_db()

@app.get("/manifest.json")
def get_manifest():
    return FileResponse("templates/manifest.json")

@app.get("/service-worker.js")
def get_service_worker():
    return FileResponse("service-worker.js", media_type="application/javascript")

@app.get("/icon.png")
def get_icon():
    return FileResponse("templates/icon.png", media_type="image/png")

@app.get("/", response_class=HTMLResponse)
def show_form(request: Request):
    return templates.TemplateResponse(request=request, name="form.html", context={"today": date.today().isoformat()})

@app.get("/api/villa_types")
def get_villa_types(zone: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT villa_type, isometric_url, drawing_url FROM openings WHERE zone = %s", (zone,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    grouped_data = {}
    for row in rows:
        v_type = row[0]
        iso = row[1]
        drawing = row[2]
        if v_type not in grouped_data:
            grouped_data[v_type] = {"isometric_url": "", "drawing_urls": []}
        if iso and iso.strip() != "" and grouped_data[v_type]["isometric_url"] == "":
            grouped_data[v_type]["isometric_url"] = iso.strip()
        if drawing and drawing.strip() != "":
            for d in drawing.split(','):
                clean_d = d.strip()
                if clean_d and clean_d not in grouped_data[v_type]["drawing_urls"]:
                    grouped_data[v_type]["drawing_urls"].append(clean_d)
    types_list = []
    for v_type in sorted(grouped_data.keys()):
        types_list.append({"villa_type": v_type, "isometric_url": grouped_data[v_type]["isometric_url"], "drawing_urls": grouped_data[v_type]["drawing_urls"]})
    return JSONResponse(content=types_list)

@app.get("/api/villas")
def get_villas(zone: str, villa_type: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT villa_no FROM openings WHERE zone = %s AND villa_type = %s ORDER BY villa_no", (zone, villa_type))
    villas = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return JSONResponse(content=villas)

@app.get("/api/levels")
def get_levels(zone: str, villa_type: str, villa_no: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT level, MAX(floor_plan_url) as plan_url FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s GROUP BY level ORDER BY level", (zone, villa_type, villa_no))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{"level": row[0], "floor_plan_url": row[1] if row[1] else ""} for row in rows])

@app.get("/api/codes")
def get_codes(zone: str, villa_type: str, villa_no: str, level: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT cw_code, alum_req, glass_fixed_req, glass_shutter_req FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s ORDER BY cw_code", (zone, villa_type, villa_no, level))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return JSONResponse(content=[{"cw_code": row[0], "alum_req": row[1], "glass_fixed_req": row[2], "glass_shutter_req": row[3]} for row in rows])

@app.get("/api/code_details")
def get_code_details(zone: str, villa_type: str, villa_no: str, level: str, cw_code: str):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, image_url, drawing_url FROM openings WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s", (zone, villa_type, villa_no, level, cw_code))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if row:
        return JSONResponse(content={"description": row[0], "item_type": row[1], "location": row[2], "alum_req": row[3], "glass_fixed_req": row[4], "glass_shutter_req": row[5], "image_url": row[6], "drawing_url": row[7]})
    return JSONResponse(content={})

@app.get("/api/progress-summary")
def get_progress_summary():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT zone, villa_type, villa_no, level, cw_code, SUM(alum_inst), SUM(glass_fixed_inst), SUM(glass_shutter_inst) FROM progress GROUP BY zone, villa_type, villa_no, level, cw_code")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{"zone": row[0], "villa_type": row[1], "villa_no": row[2], "level": row[3], "cw_code": row[4], "alum_inst": row[5], "glass_fixed_inst": row[6], "glass_shutter_inst": row[7]} for row in rows]

@app.get("/api/download-all")
def download_all():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, image_url, drawing_url, floor_plan_url, isometric_url FROM openings ORDER BY zone, villa_type, villa_no, level")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [{"zone": row[0], "villa_type": row[1], "villa_no": row[2], "level": row[3], "cw_code": row[4], "description": row[5], "item_type": row[6], "location": row[7], "alum_req": row[8], "glass_fixed_req": row[9], "glass_shutter_req": row[10], "image_url": row[11], "drawing_url": row[12], "floor_plan_url": row[13], "isometric_url": row[14]} for row in rows]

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
            cursor.execute("SELECT SUM(alum_inst), SUM(glass_fixed_inst), SUM(glass_shutter_inst) FROM progress WHERE zone = %s AND villa_type = %s AND villa_no = %s AND level = %s AND cw_code = %s", (zone, villa_type, villa_no, level, str(item['cw_code'])))
            result = cursor.fetchone()
            already_alum = result[0] or 0
            already_gfix = result[1] or 0
            already_gshut = result[2] or 0

            if (already_alum >= int(item['alum_req']) and already_gfix >= int(item['glass_fixed_req']) and already_gshut >= int(item['glass_shutter_req'])): 
                continue 

            final_notes = item.get('item_notes', '')
            if general_notes: 
                final_notes = f"{general_notes} | {final_notes}"

            cursor.execute("INSERT INTO progress (team_leader, zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, alum_inst, glass_fixed_inst, glass_shutter_inst, notes) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)", (
                str(team_leader), str(zone), str(villa_type), str(villa_no), str(level), 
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
    return templates.TemplateResponse(request=request, name="thanks.html", context={"site_name": "Multiple Items", "task": "Successfully saved to database."})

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
    return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": "attachment; filename=progress_report.xlsx"})
"""
with open("main.py", "w", encoding="utf-8") as f:
    f.write(main_code)

# 2. CREATE MANIFEST.JSON
manifest = {
    "name": "ALu-Units / Frame & Glass - Progress",
    "short_name": "ALu Progress",
    "start_url": "/",
    "display": "standalone",
    "orientation": "portrait",
    "background_color": "#f4f6f8",
    "theme_color": "#3b536b",
    "icons": [
        {
            "src": "/icon.png",
            "sizes": "192x192",
            "type": "image/png",
            "purpose": "any"
        },
        {
            "src": "/icon.png",
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "any maskable"
        }
    ]
}
with open("templates/manifest.json", "w", encoding="utf-8") as f:
    json.dump(manifest, f, indent=4)

# 3. CREATE SERVICE-WORKER.JS
sw_code = """const CACHE_NAME = 'alu-progress-v2';
const urlsToCache = [
    '/',
    '/manifest.json',
    '/icon.png'
];

self.addEventListener('install', event => {
    event.waitUntil(
        caches.open(CACHE_NAME).then(cache => cache.addAll(urlsToCache))
    );
});

self.addEventListener('fetch', event => {
    if (event.request.mode === 'navigate' || event.request.url.includes('/manifest.json') || event.request.url.includes('/icon.png')) {
        event.respondWith(
            caches.match(event.request).then(cachedResponse => {
                return cachedResponse || fetch(event.request);
            })
        );
    } 
    else if (event.request.url.match(/\\.(jpg|jpeg|png|webp|svg)$/)) {
        event.respondWith(
            caches.match(event.request).then(response => {
                return response || fetch(event.request);
            })
        );
    } 
    else {
        event.respondWith(
            fetch(event.request).catch(() => caches.match(event.request))
        );
    }
});

self.addEventListener('activate', event => {
    event.waitUntil(
        caches.keys().then(cacheNames => {
            return Promise.all(
                cacheNames.map(cacheName => {
                    if (cacheName !== CACHE_NAME) {
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
});

self.addEventListener('message', (event) => {
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});
"""
with open("service-worker.js", "w", encoding="utf-8") as f:
    f.write(sw_code)

print("✅ main.py, manifest.json, and service-worker.js are perfectly updated!")
