from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Piazza API", version="0.1.0")

    @app.get("/health", tags=["health"])
    def health():
        return {"status": "ok"}

    return app
