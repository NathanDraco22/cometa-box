import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from onion_auth import create_api_keys_router, create_auth_router
from register_exception_handlers import register_exception_handlers

from api.v1.router import router_v1
from app_lifespan import lifespan
from core.auth_factory import get_api_keys_controller, get_auth_controller
from middleware.depends import require_admin_user, require_branch, require_tenant

load_dotenv()

current_mode = os.getenv("MODE")
open_api_url = "/openapi.json"
if current_mode == "PROD":
    open_api_url = None

app = FastAPI(
    title="Server App",
    openapi_url=open_api_url,
    lifespan=lifespan,
)

cors_origins_env = os.getenv("CORS_ORIGINS", "*").strip()
cors_origins = (
    ["*"]
    if cors_origins_env == "*"
    else [origin.strip() for origin in cors_origins_env.split(",") if origin.strip()]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=cors_origins != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(router_v1, prefix="/api/v1")
app.include_router(
    create_auth_router(
        get_auth_controller(),
        prefix="/api/v1/auths",
        include_servin_status=True,
    ),
    dependencies=[Depends(require_tenant)],
)
app.include_router(
    create_api_keys_router(
        get_api_keys_controller(),
        prefix="/api/v1/api-keys",
    ),
    dependencies=[
        Depends(require_tenant),
        Depends(require_branch),
        Depends(require_admin_user),
    ],
)
