from app.application import Application

# Uvicorn imports this ASGI application after the components are composed.
app = Application().app

from app.city.api import router as city_router
app.include_router(city_router)
