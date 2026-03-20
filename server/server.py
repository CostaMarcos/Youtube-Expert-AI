"""
Entrypoint para iniciar o servidor FastAPI.

Uso:
    python server.py
    python server.py --port 8080
    python server.py --reload   # modo desenvolvimento
"""

import argparse

import uvicorn
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inicia o servidor da API YouTube Analyzer.")
    parser.add_argument("--host", default="0.0.0.0", help="Host (padrão: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Porta (padrão: 8000)")
    parser.add_argument("--reload", action="store_true", help="Hot reload (desenvolvimento)")
    args = parser.parse_args()

    uvicorn.run(
        "api.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
    )
