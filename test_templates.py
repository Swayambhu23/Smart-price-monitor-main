from fastapi.templating import Jinja2Templates
from fastapi import Request

# Try to load template
try:
    templates = Jinja2Templates(directory="templates")
    print("✓ Templates loaded successfully")
    
    # Try to get the login template
    template = templates.get_template("login.html")
    print("✓ Login template found")
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
