from src.database.session import get_db

# We simply expose get_db so routers can use Depends(get_db)
# This keeps database concerns exactly where they belong in Phase 1-6.
