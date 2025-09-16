from fastapi import FastAPI, Query, Response
import requests, base64
from bs4 import BeautifulSoup

app = FastAPI()

def normalize_url(url: str) -> str:
    """
    Fix Bubble-style URLs like //bubble.io/... by adding https:
    """
    if url.startswith("//"):
        return "https:" + url
    return url

def url_to_base64(img_url: str) -> str:
    """
    Download image from URL and convert to Base64 for KBY-AI API
    """
    img_url = normalize_url(img_url)
    resp = requests.get(img_url)
    mime = resp.headers.get("Content-Type", "image/jpeg")  # fallback jpeg
    b64 = base64.b64encode(resp.content).decode()
    return f"data:{mime};base64,{b64}"

# ✅ Healthcheck endpoint for UptimeRobot
@app.get("/health")
def healthcheck():
    return {"status": "ok"}

@app.head("/health")
def healthcheck_head():
    """
    UptimeRobot free plan sends only HEAD requests.
    Respond with 200 OK and empty body.
    """
    return Response(status_code=200)

@app.get("/extract-dob")
def extract_dob(front_url: str = Query(...)):
    # Convert front image to base64
    front_image = url_to_base64(front_url)

    # Call KBY-AI API
    url = "https://web.kby-ai.com/api/predict/"
    payload = {"fn_index": 6, "data": [front_image, None]}  # Only front image
    headers = {"Content-Type": "application/json"}

    resp = requests.post(url, json=payload, headers=headers)
    print("📡 KBY Response:", resp.text)  # Debugging log

    try:
        data = resp.json()
    except Exception:
        return {"error": "Invalid JSON response", "raw": resp.text}

    if "data" not in data or not data["data"]:
        return {"error": "No data field in API response", "raw": data}

    # KBY returns an HTML table as string
    html_output = data["data"][0]

    soup = BeautifulSoup(html_output, "html.parser")
    rows = soup.find_all("tr")

    extracted = {}
    for row in rows:
        cols = row.find_all("td")
        if len(cols) == 2:
            key = cols[0].get_text(strip=True)
            value = cols[1].get_text(strip=True)
            extracted[key] = value

    dob = extracted.get("Date of Birth")

    return {"dob": dob, "fields": extracted}
