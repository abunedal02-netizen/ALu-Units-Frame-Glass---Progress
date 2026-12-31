import os
import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DATABASE_URL = os.environ.get(
    "DATABASE_URL",
    "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"
)

EXCEL_FILE = "master_list_bal.xlsx"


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


def upload_bal():
    print(f"Reading {EXCEL_FILE}...")
    df_raw = pd.read_excel(EXCEL_FILE, header=None)
    header_row = None
    for i in range(min(15, len(df_raw))):
        row_vals = [str(v).strip().upper() for v in df_raw.iloc[i].tolist()]
        if any("ZONE" == v.upper() for v in row_vals) and any("BAL CODE" in v for v in row_vals):
            header_row = i
            break

    if header_row is None:
        print("Could not find header row!")
        return

    print(f"Detected header row at index {header_row}")
    df = pd.read_excel(EXCEL_FILE, header=header_row)
    df.columns = [str(c).strip() for c in df.columns]
    print("Excel columns found:", list(df.columns))

    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    # Fast batched delete
    while True:
        cursor.execute("DELETE FROM openings WHERE id IN (SELECT id FROM openings WHERE scope = 'BAL' LIMIT 1000)")
        deleted = cursor.rowcount
        conn.commit()
        if deleted == 0:
            break
        print(f"Deleted {deleted} old BAL rows...")

    rows_to_insert = []
    for _, row in df.iterrows():
        zone = str(row.get("ZONE", "")).strip()
        if not zone or zone == "nan":
            continue

        villa_no = str(row.get("Villa No.", row.get("Villa No", ""))).strip()
        villa_type = str(row.get("Villa Type", "")).strip()
        bal_code = str(row.get("BAL Code", "")).strip()
        level = str(row.get("Level", "")).strip()
        const_type = str(row.get("Const_type", row.get("Const.", ""))).strip()
        if const_type.lower() == "nan":
            const_type = ""

        bal_bracket_req = safe_int(row.get("bal_bracket_req", 0))
        bal_typical_glass_req = safe_int(row.get("bal_typical_glass_req", 0))
        bal_hold_glass_req = safe_int(row.get("bal_hold_glass_req", 0))
        bal_lm = safe_float(row.get("bal_lm", 0))
        bal_toprail_req = safe_int(row.get("bal_toprail_req", 0))

        balcony_url = clean_url(row.get("balcony_url", ""))
        floor_bal_url = clean_url(row.get("floor_bal_url", ""))
        isometric_url = clean_url(row.get("isometric_url", ""))
        drawing_url = clean_url(row.get("drawing_url", ""))
        bracket_type = str(row.get("bracket_type", row.get("in_ex", ""))).strip()
        if bracket_type.lower() == "nan":
            bracket_type = ""

        site_layout_url = clean_url(row.get("site_layout_url", ""))
        elevation_url = clean_url(row.get("elevation_url", ""))

        rows_to_insert.append((
            'BAL', zone, villa_type, villa_no, level, bal_code,
            const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
            bal_lm, bal_toprail_req, balcony_url, floor_bal_url, isometric_url,
            site_layout_url, elevation_url, bracket_type, drawing_url
        ))

    if rows_to_insert:
        execute_values(
            cursor,
            """
            INSERT INTO openings (
                scope, zone, villa_type, villa_no, level, cw_code,
                const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
                bal_lm, bal_toprail_req, balcony_url, floor_bal_url, isometric_url,
                site_layout_url, elevation_url, in_ex, drawing_url
            ) VALUES %s
            """,
            rows_to_insert,
            page_size=1000
        )
        conn.commit()

    cursor.close()
    conn.close()
    print(f"Done! Inserted {len(rows_to_insert)} BAL rows into openings (fast bulk).")


if __name__ == "__main__":
    upload_bal()
