import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.responses import FileResponse

# Import route routers
from app.backend.routes import auth_routes, claim_routes, reviewer_routes, health_routes, portal_routes, admin_routes

parent_dir_path = os.path.dirname(os.path.realpath(__file__))

app = FastAPI(
    title="Insurance Claims Pre-Assessment API",
    description="Backend API for AI-assisted claim pre-assessment",
    version="1.0.0"
)

# Include API Routers
app.include_router(auth_routes.router)
app.include_router(claim_routes.router)
app.include_router(reviewer_routes.router)
app.include_router(health_routes.router)
app.include_router(portal_routes.router)
app.include_router(admin_routes.router)

# Mount Static Files
static_dir = os.path.join(parent_dir_path, "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)
    
app.mount("/static", StaticFiles(directory=static_dir), name="static")

@app.get("/")
async def read_index():
    """Serves the Single Page Application index file."""
    return FileResponse(os.path.join(static_dir, "index.html"))

@app.get("/hello")
def hello_message():
    return {"message": "Hello, Welcome to Claims Pre-Assessment Hub!"}