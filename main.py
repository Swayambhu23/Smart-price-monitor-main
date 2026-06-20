from fastapi import FastAPI, Request, Form, Cookie, Depends
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from jose import jwt, JWTError
from sqlalchemy.orm import joinedload, Session
from contextlib import asynccontextmanager
import logging

from database import Base, engine, SessionLocal, get_db
from models import Product, PriceHistory, User
from auth import hash_password, verify_password, create_access_token

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# =========================
# DATABASE INITIALIZATION
# =========================
def init_db():
    """Initialize database tables"""
    logger.info("Initializing database...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialized")

# Initialize DB on startup
init_db()

# =========================
# APP SETUP
# =========================
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Server starting...")
    yield
    # Shutdown
    logger.info("Server shutting down...")

app = FastAPI(lifespan=lifespan)

SECRET_KEY = "my_super_secret_key_123"
ALGORITHM = "HS256"

# Mount static files with caching
app.mount("/static", StaticFiles(directory="static", check_dir=False), name="static")
templates = Jinja2Templates(directory="templates")


# =========================
# HEALTH CHECK
# =========================
@app.get("/health")
def health_check():
    """Quick health check endpoint"""
    return {"status": "ok", "message": "Server is running"}


# =========================
# AUTH ROUTES
# =========================
@app.get("/signup")
async def signup_page(request: Request):
    try:
        return templates.TemplateResponse(
            "signup.html",
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Signup page error: {e}", exc_info=True)
        raise


@app.post("/signup")
def signup(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    existing_user = db.query(User).filter(
        User.username == username
    ).first()

    if existing_user:
        return RedirectResponse("/signup", status_code=303)

    new_user = User(
        username=username,
        hashed_password=hash_password(password)
    )

    db.add(new_user)
    db.commit()

    return RedirectResponse("/login", status_code=303)


@app.get("/login")
@app.get("/login")
async def login_page(request: Request):
    try:
        return templates.TemplateResponse(
            "login.html",
            {"request": request}
        )
    except Exception as e:
        logger.error(f"Login page error: {e}", exc_info=True)
        raise


@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db)
):
    user = db.query(User).filter(
        User.username == username
    ).first()

    if not user:
        return RedirectResponse("/login", status_code=303)

    if not verify_password(password, user.hashed_password):
        return RedirectResponse("/login", status_code=303)

    token = create_access_token({"sub": username})

    response = RedirectResponse("/", status_code=303)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True
    )

    return response


@app.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("access_token")
    return response


# =========================
# HOME DASHBOARD
# =========================
@app.get("/")
def home(
    request: Request,
    db: Session = Depends(get_db),
    access_token: str = Cookie(None)
):
    if not access_token:
        return RedirectResponse("/login", status_code=303)

    try:
        jwt.decode(
            access_token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )
    except JWTError:
        return RedirectResponse("/login", status_code=303)

    # Fetch products with limit to reduce load
    products = db.query(Product).limit(1000).all()
    
    # Fetch only recent history for chart (limit to 50 records)
    history = db.query(PriceHistory).order_by(
        PriceHistory.id.desc()
    ).limit(50).all()
    
    # Reverse to get chronological order
    history = list(reversed(history))

    response = templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "products": products,
            "history": history
        }
    )

    return response


# =========================
# ADD PRODUCT
# =========================
@app.post("/add-product")
def add_product(
    product_name: str = Form(...),
    your_price: float = Form(...),
    amazon_price: float = Form(...),
    flipkart_price: float = Form(...),
    db: Session = Depends(get_db)
):
    product = Product(
        product_name=product_name,
        your_price=your_price,
        amazon_price=amazon_price,
        flipkart_price=flipkart_price
    )

    db.add(product)
    db.commit()
    db.refresh(product)

    history = PriceHistory(
        product_id=product.id,
        day="Day 1",
        your_price=your_price,
        amazon_price=amazon_price,
        flipkart_price=flipkart_price
    )

    db.add(history)
    db.commit()

    return RedirectResponse("/", status_code=303)


# =========================
# DELETE PRODUCT
# =========================
@app.post("/delete-product/{product_id}")
def delete_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if product:
        db.delete(product)
        db.commit()

    return RedirectResponse("/", status_code=303)


# =========================
# EDIT PAGE
# =========================
@app.get("/edit-product/{product_id}")
def edit_product_page(
    request: Request, 
    product_id: int, 
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    response = templates.TemplateResponse(
        "edit.html",
        {
            "request": request,
            "product": product
        }
    )

    return response


# =========================
# UPDATE PRODUCT
# =========================
@app.post("/update-product/{product_id}")
def update_product(
    product_id: int,
    product_name: str = Form(...),
    your_price: float = Form(...),
    amazon_price: float = Form(...),
    flipkart_price: float = Form(...),
    db: Session = Depends(get_db)
):
    product = db.query(Product).filter(
        Product.id == product_id
    ).first()

    if product:
        product.product_name = product_name
        product.your_price = your_price
        product.amazon_price = amazon_price
        product.flipkart_price = flipkart_price

        db.commit()

        history_count = db.query(PriceHistory).filter(
            PriceHistory.product_id == product_id
        ).count()

        new_history = PriceHistory(
            product_id=product_id,
            day=f"Day {history_count + 1}",
            your_price=your_price,
            amazon_price=amazon_price,
            flipkart_price=flipkart_price
        )

        db.add(new_history)
        db.commit()

    return RedirectResponse("/", status_code=303)