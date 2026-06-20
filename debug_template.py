from fastapi.templating import Jinja2Templates
from starlette.requests import Request

try:
    templates = Jinja2Templates(directory="templates")
    print("✓ Templates loaded")
    
    # Create a minimal request object
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/login",
        "query_string": b"",
        "headers": [],
        "server": ("localhost", 8000),
        "asgi": {"version": "3.0"},
    }
    request = Request(scope)
    
    # Try to render
    template = templates.get_template("login.html")
    html = template.render(request=request)
    print(f"✓ Template rendered ({len(html)} bytes)")
    
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
