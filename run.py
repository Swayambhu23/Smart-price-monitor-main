#!/usr/bin/env python
"""
Run the FastAPI application with optimized settings
"""
import uvicorn
import sys

if __name__ == "__main__":
    # Run with optimized settings for better performance
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        workers=1,  # Single worker for SQLite
        loop="auto",
        http="auto",
        reload=False,  # Disable auto-reload in production
        log_level="info",
        access_log=False  # Disable access logs for speed
    )
