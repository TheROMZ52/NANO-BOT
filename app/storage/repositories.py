from typing import Any

from app.storage.supabase import SupabaseREST


class UserRepository:
    def __init__(self, db: SupabaseREST) -> None:
        self.db = db

    async def touch(self, platform: str, user_id: str) -> Any:
        return await self.db.upsert(
            "nano_users",
            {"platform": platform, "platform_user_id": user_id},
            on_conflict="platform,platform_user_id",
        )


class ChatRepository:
    def __init__(self, db: SupabaseREST) -> None:
        self.db = db

    async def touch(self, platform: str, chat_id: str, chat_type: str) -> Any:
        return await self.db.upsert(
            "nano_chats",
            {"platform": platform, "chat_id": chat_id, "chat_type": chat_type},
            on_conflict="platform,chat_id",
        )

    async def smart_mode_enabled(self, platform: str, chat_id: str) -> bool:
        rows = await self.db.select(
            "nano_chats",
            columns="smart_mode_enabled",
            filters={
                "platform": f"eq.{platform}",
                "chat_id": f"eq.{chat_id}",
                "limit": "1",
            },
        )
        return bool(rows and rows[0].get("smart_mode_enabled"))


class MessageRepository:
    def __init__(self, db: SupabaseREST) -> None:
        self.db = db

    async def claim_inbox_event(
        self,
        platform: str,
        chat_id: str,
        message_id: str,
        user_id: str,
        payload: dict[str, Any],
    ) -> bool:
        result = await self.db.rpc(
            "nano_claim_inbox_event",
            {
                "p_platform": platform,
                "p_chat_id": chat_id,
                "p_message_id": message_id,
                "p_user_id": user_id,
                "p_payload": payload,
            },
        )
        return result is True

    async def complete_inbox_event(
        self, platform: str, chat_id: str, message_id: str
    ) -> Any:
        return await self.db.rpc(
            "nano_complete_inbox_event",
            {
                "p_platform": platform,
                "p_chat_id": chat_id,
                "p_message_id": message_id,
            },
        )

    async def fail_inbox_event(
        self,
        platform: str,
        chat_id: str,
        message_id: str,
        error_code: str,
    ) -> Any:
        return await self.db.rpc(
            "nano_fail_inbox_event",
            {
                "p_platform": platform,
                "p_chat_id": chat_id,
                "p_message_id": message_id,
                "p_error_code": error_code[:80],
            },
        )

    async def save_message(self, message: dict[str, Any]) -> Any:
        return await self.db.upsert(
            "nano_messages",
            message,
            on_conflict="platform,chat_id,message_id",
        )

    async def save_message_if_new(self, message: dict[str, Any]) -> bool:
        rows = await self.db.request(
            "POST",
            "nano_messages",
            params={"on_conflict": "platform,chat_id,message_id"},
            payload=message,
            prefer="resolution=ignore-duplicates,return=representation",
        )
        return bool(rows)

    async def promote_incoming_message(
        self,
        platform: str,
        chat_id: str,
        user_id: str,
        message_id: str,
        content: str,
    ) -> Any:
        return await self.db.request(
            "PATCH",
            "nano_messages",
            params={
                "platform": f"eq.{platform}",
                "chat_id": f"eq.{chat_id}",
                "user_id": f"eq.{user_id}",
                "message_id": f"eq.{message_id}",
                "role": "eq.system",
            },
            payload={"role": "user", "content": content},
            prefer="return=minimal",
        )

    async def get_message_context(
        self, platform: str, chat_id: str, message_id: str
    ) -> dict[str, Any] | None:
        rows = await self.db.select(
            "nano_messages",
            columns="user_id,message_id,role,content,created_at",
            filters={
                "platform": f"eq.{platform}",
                "chat_id": f"eq.{chat_id}",
                "message_id": f"eq.{message_id}",
                "limit": "1",
            },
        )
        return rows[0] if rows else None

    async def is_assistant_message(
        self, platform: str, chat_id: str, message_id: str
    ) -> bool:
        rows = await self.db.select(
            "nano_messages",
            columns="message_id",
            filters={
                "platform": f"eq.{platform}",
                "chat_id": f"eq.{chat_id}",
                "message_id": f"eq.{message_id}",
                "role": "eq.assistant",
                "limit": "1",
            },
        )
        return bool(rows)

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
            columns="id,memory,visibility,updated_at",
            filters={
                "platform": f"eq.{platform}",
                "user_id": f"eq.{user_id}",
                "order": "updated_at.desc",
                "limit": "20",
            },
        )

    async def get_shared_memories(self, platform: str, user_id: str) -> Any:
        return await self.db.select(
            "nano_memories",
            columns="id,memory,visibility,updated_at",
            filters={
                "platform": f"eq.{platform}",
                "user_id": f"eq.{user_id}",
                "visibility": "eq.shared",
                "order": "updated_at.desc",
                "limit": "20",
            },
        )

    async def add_memory(
        self,
        platform: str,
        user_id: str,
        memory: str,
        visibility: str = "private",
    ) -> Any:
        if visibility not in {"private", "shared"}:
            raise ValueError("Invalid memory visibility")
        return await self.db.insert(
            "nano_memories",
            {
                "platform": platform,
                "user_id": user_id,
                "memory": memory,
                "visibility": visibility,
            },
        )
