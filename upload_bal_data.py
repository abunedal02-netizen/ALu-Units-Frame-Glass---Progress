import os
import pandas as pd
import psycopg2

# Use the same DATABASE_URL logic as main.py
DATABASE_URL = os.environ.get("DATABASE_URL",
                              "postgresql://postgres.socnpniyarjppyntykqg:X4n2DcaVRos4yx1I@aws-0-ap-northeast-1.pooler.supabase.com:5432/postgres")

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


def upload_bal():
    print(f"Reading {EXCEL_FILE}...")
    df = pd.read_excel(EXCEL_FILE, header=4)

    # Normalize column names (strip spaces, lower case for matching)
    df.columns = [str(c).strip() for c in df.columns]
    print("Excel columns found:", list(df.columns))

    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()

    # First delete existing BAL rows so re-upload is clean
    while True:
        cursor.execute("DELETE FROM openings WHERE id IN (SELECT id FROM openings WHERE scope = 'BAL' LIMIT 500)")
        deleted = cursor.rowcount
        conn.commit()
        if deleted == 0:
            break
        print(f"Deleted {deleted} old BAL rows...")

    inserted = 0

    for _, row in df.iterrows():
        try:
            zone = str(row.get("ZONE", "")).strip()
            if not zone or zone == "nan":
                continue

            villa_no = str(row.get("Villa No.", row.get("Villa No", ""))).strip()
            villa_type = str(row.get("Villa Type", "")).strip()
            bal_code = str(row.get("BAL Code", row.get("BAL Code", ""))).strip()
            level = str(row.get("Level", "")).strip()
            const_type = str(row.get("Const_type", row.get("Const.", ""))).strip()
            if const_type.lower() == "nan":
                const_type = ""

            bal_bracket_req = safe_int(row.get("bal_bracket_req", 0))
            bal_typical_glass_req = safe_int(row.get("bal_typical_glass_req", 0))
            bal_hold_glass_req = safe_int(row.get("bal_hold_glass_req", 0))
            lm_val = row.get("bal_lm", 0)
            bal_lm = float(lm_val) if pd.notna(lm_val) and str(lm_val).strip() != "" else 0.0
            bal_toprail_req = safe_int(row.get("bal_toprail_req", 0))

            balcony_url = clean_url(row.get("balcony_url", ""))
            floor_bal_url = clean_url(row.get("floor_bal_url", ""))
            isometric_url = clean_url(row.get("isometric_url", ""))

            # Insert into openings with scope = 'BAL'
            # We map BAL Code into cw_code column so the database uses the same identifier column.
            cursor.execute("""
                INSERT INTO openings (
                    scope, zone, villa_type, villa_no, level, cw_code,
                    const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
                    bal_lm, bal_toprail_req, balcony_url, floor_bal_url, isometric_url
                ) VALUES (
                    'BAL', %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
            """, (
                zone, villa_type, villa_no, level, bal_code,
                const_type, bal_bracket_req, bal_typical_glass_req, bal_hold_glass_req,
                bal_lm, bal_toprail_req, balcony_url, floor_bal_url, isometric_url
            ))
            inserted += 1
        except Exception as e:
            print(f"Row error: {e} | row: {row.to_dict()}")

    conn.commit()
    cursor.close()
    conn.close()
    print(f"Done! Inserted {inserted} BAL rows into openings.")


if __name__ == "__main__":
    upload_bal()
