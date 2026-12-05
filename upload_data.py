import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

# ⚠️ PASTE YOUR SUPABASE CONNECTION STRING HERE
DATABASE_URL = "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres"


def upload_excel_to_supabase():
    print("Connecting to Supabase...")
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
    except Exception as e:
        print(f"❌ Could not connect to database: {e}")
        return

    print("Re-creating table 'openings'...")
    cursor.execute("DROP TABLE IF EXISTS openings")

    # CREATE TABLE NOW INCLUDES image_url AND drawing_url
    cursor.execute("""
        CREATE TABLE openings (
            id SERIAL PRIMARY KEY,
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
            image_url TEXT,
            drawing_url TEXT
        )
    """)
    conn.commit()

    print("Reading master_list.xlsx...")
    # Skip the first 2 rows (headers on row 3)
    df = pd.read_excel("master_list.xlsx", header=2)

    df.columns = [str(c).strip().lower() for c in df.columns]

    # Ensure the columns exist in the dataframe, even if empty in Excel
    if 'image_url' not in df.columns:
        df['image_url'] = ""
    if 'drawing_url' not in df.columns:
        df['drawing_url'] = ""

    rename_map = {
        'zone': 'zone',
        'villa type': 'villa_type',
        'villa no.': 'villa_no',
        'villa no': 'villa_no',
        'level': 'level',
        'cw code': 'cw_code',
        'description / item': 'description',
        'item/type': 'item_type',
        'location': 'location',
        'alum_req': 'alum_req',
        'glass_req_fixed': 'glass_fixed_req',
        'glass_req_shutter': 'glass_shutter_req',
        'image_url': 'image_url',
        'drawing_url': 'drawing_url'
    }
    df = df.rename(columns=rename_map)

    print(f"Preparing {len(df)} rows for fast upload...")

    data_to_insert = []
    for index, row in df.iterrows():
        if pd.isna(row['zone']) or str(row['zone']).strip() == "":
            continue

        def safe_int(val):
            if pd.isna(val): return 0
            try:
                return int(val)
            except:
                return 0

        def safe_str(val):
            if pd.isna(val): return ""
            return str(val).strip()

        data_to_insert.append((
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
            safe_str(row.get('image_url', '')),
            safe_str(row.get('drawing_url', ''))
        ))

    print(f"Uploading {len(data_to_insert)} rows ALL AT ONCE (this is very fast)...")

    execute_values(
        cursor,
        """
        INSERT INTO openings (zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req, image_url, drawing_url)
        VALUES %s
        """,
        data_to_insert,
        page_size=1000
    )

    conn.commit()
    cursor.close()
    conn.close()
    print(f"✅ Successfully uploaded {len(data_to_insert)} rows to Supabase in seconds!")


if __name__ == "__main__":
    upload_excel_to_supabase()