import requests
import os
from datetime import datetime

# ⚠️ PASTE YOUR LIVE RENDER LINK HERE (Make sure it ends with /download-excel)
CLOUD_URL = "https://site-progress-app.onrender.com/download-excel"

# ⚠️ CHOOSE WHERE YOU WANT TO SAVE THE FILE (Example for OneDrive below)
# OUTPUT_FOLDER = r"C:\Users\Oibrahim\OneDrive\Site Reports"
OUTPUT_FOLDER = r"C:\Users\Oibrahim\PycharmProjects\PythonProject"
OUTPUT_FILE = os.path.join(OUTPUT_FOLDER, "progress_report.xlsx")


def download_report():
    print(f"[{datetime.now().strftime('%H:%M:%S')}] Connecting to cloud server...")
    try:
        # We give it 90 seconds because the free Render tier takes time to wake up
        response = requests.get(CLOUD_URL, timeout=90)
        response.raise_for_status()

        # 🛡️ THE CONTENT-TYPE CHECK
        # This checks if the server actually sent an Excel file. If it sent an error page, we stop here.
        if "spreadsheet" not in response.headers.get("Content-Type", ""):
            print("❌ Error: The server did not send an Excel file.")
            print("Server response:", response.text)
            return

        # Save the file (only if the check above passes)
        with open(OUTPUT_FILE, "wb") as f:
            f.write(response.content)

        print(f"✅ Report successfully saved to: {OUTPUT_FILE}")
    except Exception as e:
        print(f"❌ Error downloading report: {e}")


if __name__ == "__main__":
    download_report()