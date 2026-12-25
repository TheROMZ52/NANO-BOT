from typing import Any

from app.storage.supabase import SupabaseREST


class MessageRepository:
    def __init__(self, db: SupabaseREST) -> None:
        self.db = db

    async def save_message(self, message: dict[str, Any]) -> Any:
        """Insert or update one message using the platform event identity."""
        return await self.db.upsert(
            "nano_messages",
            message,
            on_conflict="platform,chat_id,message_id",
        )

    async def recent_messages(
        self, platform: str, chat_id: str, user_id: str, limit: int = 12
    ) -> Any:
        return await self.db.select(
            "nano_messages",
            columns="role,content,created_at",
            filters={
                "platform": f"eq.{platform}",
                "chat_id": f"eq.{chat_id}",
                "user_id": f"eq.{user_id}",
                "order": "created_at.desc",
                "limit": str(max(1, min(limit, 50))),
            },
        )


class MemoryRepository:
    def __init__(self, db: SupabaseREST) -> None:
        self.db = db

    async def get_user_memories(self, platform: str, user_id: str) -> Any:
        return await self.db.select(
            "nano_memories",
            columns="id,memory,updated_at",
            filters={
                "platform": f"eq.{platform}",
                "user_id": f"eq.{user_id}",
                "order": "updated_at.desc",
                "limit": "20",
            },
        )

    async def add_memory(
        self, platform: str, user_id: str, memory: str
    ) -> Any:
        return await self.db.insert(
            "nano_memories",
            {"platform": platform, "user_id": user_id, "memory": memory},
        )
