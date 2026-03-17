"""
Gerenciamento da conexão com o MongoDB via Motor (driver async).

Uso:
    await connect_db(uri)   # chamado no lifespan do FastAPI
    await disconnect_db()   # chamado no shutdown
    get_db()                # retorna a database para uso nos repositórios
"""

from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

_client: AsyncIOMotorClient | None = None
DB_NAME = "youtube_analyzer"


async def connect_db(uri: str) -> None:
    """Inicializa o cliente Motor e verifica a conexão."""
    global _client
    _client = AsyncIOMotorClient(uri)
    await _client.admin.command("ping")
    print(f"✅ MongoDB conectado: {uri} → banco '{DB_NAME}'")


async def disconnect_db() -> None:
    """Fecha a conexão com o MongoDB."""
    global _client
    if _client:
        _client.close()
        _client = None
        print("🔌 MongoDB desconectado.")


def get_db() -> AsyncIOMotorDatabase:
    """Retorna a database. Lança RuntimeError se não houver conexão ativa."""
    if _client is None:
        raise RuntimeError("MongoDB não está conectado. Verifique o lifespan da aplicação.")
    return _client[DB_NAME]
