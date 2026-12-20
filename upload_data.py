import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

DATABASE_URL = "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"


def safe_str(val):
    if pd.isna(val):
        return ""
    s = str(val).strip()
    if s.lower() == "nan":
        return ""
    return s


def safe_int(val):
    if pd.isna(val):
        return 0
    try:
        return int(float(val))
    except Exception:
        return 0


def upload_excel_to_supabase():
    print("Connecting to Supabase...")
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    # Make sure required columns exist (do NOT drop table — BAL shares it!)
    for col_def in [
        "scope TEXT DEFAULT 'ALU'",
        "const_type TEXT",
        "site_layout_url TEXT",
        "elevation_url TEXT",
        "bal_bracket_req INTEGER DEFAULT 0",
        "bal_typical_glass_req INTEGER DEFAULT 0",
        "bal_hold_glass_req INTEGER DEFAULT 0",
        "bal_lm NUMERIC(10, 3)",
        "bal_toprail_req INTEGER DEFAULT 0",
        "balcony_url TEXT",
        "floor_bal_url TEXT",
    ]:
        col_name = col_def.split()[0]
        cursor.execute(f"ALTER TABLE openings ADD COLUMN IF NOT EXISTS {col_def}")
    conn.commit()

    print("Reading master_list.xlsx...")
    df = pd.read_excel("master_list.xlsx", header=2)
    df.columns = [str(c).strip().lower() for c in df.columns]
    print("Excel columns found:", list(df.columns))

    rename_map = {
        'zone': 'zone',
        'site_layout_url': 'site_layout_url',
        'site layout_url': 'site_layout_url',
        'site layout url': 'site_layout_url',
        'villa type': 'villa_type',
        'elevation_url': 'elevation_url',
        'elevation url': 'elevation_url',
        'villa no.': 'villa_no',
        'villa no': 'villa_no',
        'const_type': 'const_type',
        'const type': 'const_type',
        'level': 'level',
        'cw code': 'cw_code',
        'description / item': 'description',
        'item/type': 'item_type',
        'location': 'location',
        'alum_req': 'alum_req',
        'glass_req_fixed': 'glass_fixed_req',
        'glass_req_shutter': 'glass_shutter_req',
        'image_url': 'image_url',
        'drawing_url': 'drawing_url',
        'floor_plan_url': 'floor_plan_url',
        'isometric_url': 'isometric_url',
    }
    df = df.rename(columns=rename_map)

    for col in ['image_url', 'drawing_url', 'floor_plan_url', 'isometric_url',
                'site_layout_url', 'elevation_url', 'const_type']:
        if col not in df.columns:
            df[col] = ""

    # Delete only ALU rows (keep BAL untouched)
    while True:
        cursor.execute(
            "DELETE FROM openings WHERE id IN (SELECT id FROM openings WHERE scope = 'ALU' OR scope IS NULL LIMIT 1000)")
        deleted = cursor.rowcount
        conn.commit()
        if deleted == 0:
            break
        print(f"Deleted {deleted} old ALU rows...")

    data_to_insert = []
    for _, row in df.iterrows():
        if pd.isna(row['zone']) or str(row['zone']).strip() == "":
            continue

        data_to_insert.append((
            'ALU',
            safe_str(row['zone']),
            safe_str(row['villa_type']),
            safe_str(row['villa_no']),
            safe_str(row['level']),
            safe_str(row['cw_code']),
            safe_str(row['description']),
            safe_str(row['item_type']),
            safe_str(row['location']),
            safe_int(row['alum_req']),
            safe_int(row['glass_fixed_req']),
            safe_int(row['glass_shutter_req']),
            safe_str(row['image_url']),
            safe_str(row['drawing_url']),
            safe_str(row['floor_plan_url']),
            safe_str(row['isometric_url']),
            safe_str(row['const_type']),
            safe_str(row['site_layout_url']),
            safe_str(row['elevation_url']),
        ))

    print(f"Uploading {len(data_to_insert)} ALU rows in bulk...")

    execute_values(
        cursor,
        """
        INSERT INTO openings (
            scope, zone, villa_type, villa_no, level, cw_code, description, item_type, location,
            alum_req, glass_fixed_req, glass_shutter_req,
            image_url, drawing_url, floor_plan_url, isometric_url,
            const_type, site_layout_url, elevation_url
        ) VALUES %s
        """,
        data_to_insert,
        page_size=1000
    )

    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ Successfully uploaded {len(data_to_insert)} ALU rows to Supabase!")


if __name__ == "__main__":
    upload_excel_to_supabase()
