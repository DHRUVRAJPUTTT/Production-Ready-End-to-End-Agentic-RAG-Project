
import getpass
import requests
from pathlib import Path

API_URL = "https://jkdqd4m2yf.execute-api.ap-south-1.amazonaws.com/api/ingest"

file_path = Path("test_ingestion.txt")

if not file_path.exists():
    raise FileNotFoundError(f"File not found: {file_path}")

admin_key = getpass.getpass("Enter your new admin API key: ")

headers = {
    "x-admin-key": admin_key
}

with file_path.open("rb") as document:
    response = requests.post(
        API_URL,
        headers=headers,
        files={
            "file": (
                file_path.name,
                document,
                "text/plain"
            )
        },
        timeout=120
    )

print("HTTP Status:", response.status_code)
print("Response:")

try:
    print(response.json())
except ValueError:
    print(response.text)

response.raise_for_status()
