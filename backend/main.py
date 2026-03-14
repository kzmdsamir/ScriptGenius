from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routes import scripts, analyze

load_dotenv()

app = FastAPI(
    title="Script Optimizer API",
    description="AI-Powered Script Optimization API",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scripts.router)
app.include_router(analyze.router)


@app.get("/api/health")
async def health_check():
    return {"status": "healthy", "service": "Script Optimizer API"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
