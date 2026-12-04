from fastapi import FastAPI, Request
from fastapi.responses import Response
from backend.database import engine, Base, SessionLocal
from backend.routes import announcements, auth, user, admin, svyaz
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from backend.models import Ad
import os
from dotenv import load_dotenv
load_dotenv()

app = FastAPI( 
    title="Ad Service API",
    version="1.0.0",
    description="API для объявлений"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://localhost:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"]
)

def ensure_user_address_column():
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "address" in columns:
        return
    with engine.begin() as connection:
        if "city" in columns:
            connection.execute(text("ALTER TABLE users RENAME COLUMN city TO address"))
        else:
            connection.execute(text("ALTER TABLE users ADD COLUMN address VARCHAR"))


ensure_user_address_column()
Base.metadata.create_all(bind=engine)


def ensure_svyaz_id_column():
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("users")}
    if "svyaz_id" in columns:
        return
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE users ADD COLUMN svyaz_id VARCHAR"))
        connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_svyaz_id ON users (svyaz_id)"))


def ensure_handoff_token_column():
    from sqlalchemy import inspect, text

    inspector = inspect(engine)
    if "svyaz_handoff_codes" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("svyaz_handoff_codes")}
    if "svyaz_token" in columns:
        return
    with engine.begin() as connection:
        connection.execute(text("ALTER TABLE svyaz_handoff_codes ADD COLUMN svyaz_token VARCHAR"))


ensure_svyaz_id_column()
ensure_handoff_token_column()
os.makedirs("media", exist_ok=True)
app.mount("/media", StaticFiles(directory="media"), name="media")

def migrate_contact_data():
    db = SessionLocal()
    try:
        ads = db.query(Ad).all()
        for ad in ads:
            if ad.contact_info and isinstance(ad.contact_info, str):
                ad.contact_info = [ad.contact_info]
        db.commit()
    except Exception as e:
        print(f"Ошибка: {e}")
        db.rollback()
    finally:
        db.close()


migrate_contact_data()




@app.get("/")
def read_root():
    return {"message": "Главная страница"}

@app.get("/health")
def health_check():
    return {"status": "healthy", "message": "API is working"}

def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    
    openapi_schema = get_openapi(
        title="Ad Service API",
        version="1.0.0",
        description="API для объявлений",
        routes=app.routes,
    )
    
    openapi_schema["components"]["securitySchemes"] = {
        "OAuth2PasswordBearer": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT"
        }
    }

    
    app.openapi_schema = openapi_schema
    return app.openapi_schema

app.include_router(admin.router)
app.include_router(announcements.router)
app.include_router(auth.router)
app.include_router(svyaz.router)
app.include_router(user.router)
app.openapi = custom_openapi