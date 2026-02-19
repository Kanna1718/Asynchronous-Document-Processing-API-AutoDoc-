import os
import sys

# Add the current directory to sys.path
sys.path.append(os.getcwd())

print("Checking imports...")

try:
    from app.main import app
    print("✅ app.main imported successfully")
except Exception as e:
    print(f"❌ Failed to import app.main: {e}")

try:
    from app.tasks.celery_app import celery
    print("✅ app.tasks.celery_app imported successfully")
except Exception as e:
    print(f"❌ Failed to import app.tasks.celery_app: {e}")

try:
    from app.api.v1.routers import router
    print("✅ app.api.v1.routers imported successfully")
except Exception as e:
    print(f"❌ Failed to import app.api.v1.routers: {e}")

try:
    from app.api.v1.routes_auth import router as auth_router
    print("✅ app.api.v1.routes_auth imported successfully")
except Exception as e:
    print(f"❌ Failed to import app.api.v1.routes_auth: {e}")

print("Verification complete.")
