import uvicorn
import os

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8001))

    uvicorn.run(
        "app.main:app",
        host="localhost",  # Измените с 0.0.0.0 на 127.0.0.1
        port=port,
        reload=True,
        log_level="info"
    )