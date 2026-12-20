from fastapi import FastAPI
from main import agent
import uvicorn

app = FastAPI()


@app.get("/")
def info():
    return {"app": "My FastAPI Application", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/test")
def test():
    return {"message": "Test endpoint is working!"}


@app.get("/generate_tagline")
def generate_tagline(topic: str, audience: str):
    tagline = agent(topic, audience)
    return {"tagline": tagline}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
