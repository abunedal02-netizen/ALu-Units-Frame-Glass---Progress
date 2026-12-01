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
            glass_shutter_req INTEGER
        )
    """)
    conn.commit()

    print("Reading master_list.xlsx...")
    df = pd.read_excel("master_list.xlsx", header=2)

    df.columns = [str(c).strip().lower() for c in df.columns]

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
        'glass_req_shutter': 'glass_shutter_req'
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

        data_to_insert.append((
            str(row['zone']).strip(),
            str(row['villa_type']).strip(),
            str(row['villa_no']).strip(),
            str(row['level']).strip(),
            str(row['cw_code']).strip(),
            str(row['description']).strip(),
            str(row['item_type']).strip(),
            str(row['location']).strip(),
            safe_int(row['alum_req']),
            safe_int(row['glass_fixed_req']),
            safe_int(row['glass_shutter_req'])
        ))

    print(f"Uploading {len(data_to_insert)} rows ALL AT ONCE (this is very fast)...")

    # ⚡ This is the magic fast command
    execute_values(
        cursor,
        """
        INSERT INTO openings (zone, villa_type, villa_no, level, cw_code, description, item_type, location, alum_req, glass_fixed_req, glass_shutter_req)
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