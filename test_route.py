from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient

app = FastAPI()
templates = Jinja2Templates(directory="templates")

@app.get("/login")
def login_page(request: Request):
    try:
        response = templates.TemplateResponse(
            "login.html",
            {"request": request}
        )
        print("✓ Template response created successfully")
        return response
    except Exception as e:
        print(f"✗ Error rendering template: {e}")
        import traceback
        traceback.print_exc()
        return {"error": str(e)}

# Test it
client = TestClient(app)
response = client.get("/login")
print(f"Status: {response.status_code}")
if response.status_code != 200:
    print(f"Response: {response.text[:500]}")
