import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"
)

EXCEL_FILE = "master_list_shw.xlsx"


def clean_url(val):
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.lower() == "nan":
        return ""
    return s


def safe_int(val):
    try:
        if pd.isna(val) or str(val).strip() == "":
            return 0
        return int(float(val))
    except Exception:
        return 0


def safe_float(val):
    try:
        if pd.isna(val) or str(val).strip() == "":
            return 0.0
        return float(val)
    except Exception:
        return 0.0


def upload_shw():
    print(f"Reading {EXCEL_FILE}...")
    df_raw = pd.read_excel(EXCEL_FILE, header=None)

    # find header row containing ZONE and SHW Code
    header_row = None
    for i in range(min(20, len(df_raw))):
        row_vals = [str(v).strip().upper() for v in df_raw.iloc[i].tolist()]
        if any("ZONE" == v.upper() for v in row_vals) and any("SHW" in v and "CODE" in v for v in row_vals):
            header_row = i
            break

    if header_row is None:
        print("Could not find header row!")
        print(df_raw.head(10))
        return

    print(f"Detected header row at index {header_row}")
    df = pd.read_excel(EXCEL_FILE, header=header_row)
    df.columns = [str(c).strip() for c in df.columns]
    print("Excel columns found:", list(df.columns))

    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    # clear old SHW rows in batches
    while True:
        cursor.execute("DELETE FROM openings WHERE id IN (SELECT id FROM openings WHERE scope = 'SHW' LIMIT 1000)")
        deleted = cursor.rowcount
        conn.commit()
        if deleted == 0:
            break
        print(f"Deleted {deleted} old SHW rows...")

    rows_to_insert = []
    for _, row in df.iterrows():
        zone = str(row.get("ZONE", "")).strip()
        if not zone or zone == "nan":
            continue

        villa_type = str(row.get("Villa Type", "")).strip()
        villa_no = str(row.get("Villa No.", row.get("Villa No", ""))).strip()
        level = str(row.get("Level", "")).strip()
        shw_code = str(row.get("SHW Code", "")).strip()
        item_type = str(row.get("ITEM/TYPE", "")).strip()
        const_type = str(row.get("Const.", "")).strip()
        location = str(row.get("LOCATION", "")).strip()

        shw_sub_req = safe_int(row.get("shw_sub_req", 0))
        shw_channel_req = safe_int(row.get("shw_channel_req", 0))
        gl_door_req = safe_int(row.get("gl_door_req", 0))
        gl_notched_req = safe_int(row.get("gl_notched_req", 0))
        gl_plain_req = safe_int(row.get("gl_plain_req", 0))
        gl_total_req = safe_int(row.get("gl_total_req", gl_door_req + gl_notched_req + gl_plain_req))
        lm = safe_float(row.get("LM", 0))

        site_layout_url = clean_url(row.get("site_layout_url", row.get("site_layout_url", "")))
        elevation_url = clean_url(row.get("elevation_url", ""))
        shower_url = clean_url(row.get("shower_url", ""))
        drawing_url = clean_url(row.get("drawing_url", ""))
        floor_shower_url = clean_url(row.get("floor_shower_url", ""))
        isometric_url = clean_url(row.get("isometric_url", ""))

        rows_to_insert.append((
            'SHW', zone, villa_type, villa_no, level, shw_code,
            const_type, item_type, location,
            shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
            site_layout_url, elevation_url, shower_url, drawing_url, floor_shower_url, isometric_url
        ))

    if rows_to_insert:
        execute_values(
            cursor,
            """
            INSERT INTO openings (
                scope, zone, villa_type, villa_no, level, cw_code,
                const_type, item_type, location,
                shw_sub_req, shw_channel_req, gl_door_req, gl_notched_req, gl_plain_req, gl_total_req, lm,
                site_layout_url, elevation_url, shower_url, drawing_url, floor_shower_url, isometric_url
            ) VALUES %s
            """,
            rows_to_insert,
            page_size=1000
        )
        conn.commit()

    cursor.close()
    conn.close()
    print(f"Done! Inserted {len(rows_to_insert)} SHW rows (bulk).")


if __name__ == "__main__":
    upload_shw()