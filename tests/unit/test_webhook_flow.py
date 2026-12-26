import asyncio
from types import SimpleNamespace

import main


def _settings():
    return SimpleNamespace(
        rubika_token="rubika-test",
        supabase_url="https://supabase.invalid",
        supabase_service_role_key="service-test",
        nano_owner_rubika_id=None,
        max_history_messages=12,
        openrouter_api_key="openrouter-test",
        openrouter_model="primary/model",
        openrouter_base_url="https://openrouter.invalid/api/v1",
        openrouter_timeout=2,
        max_output_tokens=128,
    )


class FakeRubika:
    instances = []
    chat_type = "User"

    def __init__(self, token):
        self.sent = []
        self.chat = {"chat_type": self.__class__.chat_type, "first_name": "Test"}
        self.__class__.instances.append(self)

    async def get_chat(self, chat_id):
        return self.chat

    async def send_message(self, chat_id, text, reply_to_message_id=None, metadata=None):
        self.sent.append((chat_id, text, reply_to_message_id, metadata))
        return f"assistant-{len(self.sent)}"


class FakeDB:
    def __init__(self):
        self.requests = []

    async def request(self, method, table, **kwargs):
        self.requests.append((method, table, kwargs))
        return None


class FakeUsers:
    def __init__(self, db):
        pass

    async def touch(self, *args):
        return None


class FakeChats:
    def __init__(self, db):
        pass

    async def touch(self, *args):
        return None

    async def smart_mode_enabled(self, *args):
        return False


class FakeMessages:
    claimed = set()
    claim_calls = []
    promoted = []
    assistant_reply = False
    reply_context = None

    def __init__(self, db):
        pass

    async def save_message_if_new(self, message):
        key = (message["platform"], message["chat_id"], message["message_id"])
        self.__class__.claim_calls.append(message)
        if key in self.__class__.claimed:
            return False
        self.__class__.claimed.add(key)
        return True

    async def get_message_context(self, *args):
        return self.__class__.reply_context

    async def promote_incoming_message(self, *args):
        self.__class__.promoted.append(args)

    async def recent_messages(self, *args):
        return []

    async def is_assistant_message(self, *args):
        return self.__class__.assistant_reply


class FakeMemories:
    added = []
    shared_reads = []
    private_reads = []

    def __init__(self, db):
        pass

    async def add_memory(self, *args):
        self.__class__.added.append(args)

    async def get_user_memories(self, *args):
        self.__class__.private_reads.append(args)
        return [{"memory": "PRIVATE_ONLY_SECRET_FACT", "visibility": "private"}]

    async def get_shared_memories(self, *args):
        self.__class__.shared_reads.append(args)
        return [{"memory": "SHARED_CPP_INTEREST", "visibility": "shared"}]


class FakeOpenRouter:
    calls = 0
    conversations = []

    def __init__(self, *args):
        pass

    async def complete(self, conversation):
        self.__class__.calls += 1
        self.__class__.conversations.append(conversation)
        return "پاسخ آزمایشی"

    async def complete_with_tools(self, conversation, tools, tool_executor):
        self.__class__.calls += 1
        self.__class__.conversations.append(conversation)
        return "پاسخ آزمایشی"


def _patch(monkeypatch):
    FakeRubika.instances.clear()
    FakeRubika.chat_type = "User"
    FakeMessages.claimed.clear()
    FakeMessages.claim_calls.clear()
    FakeMessages.promoted.clear()
    FakeMessages.assistant_reply = False
    FakeMessages.reply_context = None
    FakeMemories.added.clear()
    FakeMemories.shared_reads.clear()
    FakeMemories.private_reads.clear()
    FakeOpenRouter.calls = 0
    FakeOpenRouter.conversations.clear()
    db = FakeDB()
    monkeypatch.setattr(main, "_database", lambda settings: db)
    monkeypatch.setattr(main, "RubikaClient", FakeRubika)
    monkeypatch.setattr(main, "UserRepository", FakeUsers)
    monkeypatch.setattr(main, "ChatRepository", FakeChats)
    monkeypatch.setattr(main, "MessageRepository", FakeMessages)
    monkeypatch.setattr(main, "MemoryRepository", FakeMemories)
    monkeypatch.setattr(main, "OpenRouterClient", FakeOpenRouter)
    return db


def _update(message_id, text, chat_type="User", reply_to_message_id=None):
    update = {
        "chat_id": "chat-test",
        "new_message": {
            "sender_type": "User",
            "sender_id": "user-test",
            "message_id": message_id,
            "text": text,
        },
    }
    if reply_to_message_id:
        update["new_message"]["reply_to_message_id"] = reply_to_message_id
    return update


def test_duplicate_start_only_sends_one_reply(monkeypatch):
    _patch(monkeypatch)
    settings = _settings()
    update = _update("start-1", "/start")

    asyncio.run(main._handle_new_message(update, settings))
    asyncio.run(main._handle_new_message(update, settings))

    assert len(FakeRubika.instances[0].sent) == 1
    assert len(FakeMessages.claim_calls) == 2
    assert FakeOpenRouter.calls == 0


def test_duplicate_remember_command_saves_memory_once(monkeypatch):
    _patch(monkeypatch)
    settings = _settings()
    update = _update("remember-1", "/remember من C++ دوست دارم")

    asyncio.run(main._handle_new_message(update, settings))
    asyncio.run(main._handle_new_message(update, settings))

    assert len(FakeMemories.added) == 1
    assert FakeMemories.added[0][0:3] == (
        "rubika",
        "user-test",
        "من C++ دوست دارم",
    )
    assert FakeOpenRouter.calls == 0


def test_duplicate_natural_remember_does_not_repeat_side_effect(monkeypatch):
    _patch(monkeypatch)
    settings = _settings()
    update = _update("natural-1", "یادت باشه من C++ دوست دارم")

    asyncio.run(main._handle_new_message(update, settings))
    asyncio.run(main._handle_new_message(update, settings))

    assert len(FakeMemories.added) == 1
    assert len(FakeRubika.instances[0].sent) == 1
    assert FakeOpenRouter.calls == 0


def test_duplicate_ordinary_message_calls_model_once(monkeypatch):
    _patch(monkeypatch)
    settings = _settings()
    update = _update("ordinary-1", "سلام نانو")

    asyncio.run(main._handle_new_message(update, settings))
    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 1
    assert len(FakeMessages.promoted) == 1
    assert len(FakeRubika.instances[0].sent) == 1



def test_group_prompt_uses_shared_memory_only(monkeypatch):
    _patch(monkeypatch)
    FakeRubika.chat_type = "Group"
    settings = _settings()
    update = _update("group-1", "نانو سلام", chat_type="Group")

    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 1
    assert len(FakeMemories.shared_reads) == 1
    assert FakeMemories.private_reads == []
    system_prompt = FakeOpenRouter.conversations[0][0]["content"]
    assert "SHARED_CPP_INTEREST" in system_prompt
    assert "PRIVATE_ONLY_SECRET_FACT" not in system_prompt


def test_group_reply_to_bot_activates_when_smart_mode_is_off(monkeypatch):
    _patch(monkeypatch)
    FakeRubika.chat_type = "Group"
    FakeMessages.assistant_reply = True
    settings = _settings()
    update = _update(
        "group-reply-1", "این رو توضیح بده", chat_type="Group",
        reply_to_message_id="assistant-message-1",
    )

    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 1
    assert len(FakeMessages.promoted) == 1


def test_unaddressed_group_message_is_ignored_when_smart_mode_is_off(monkeypatch):
    _patch(monkeypatch)
    FakeRubika.chat_type = "Group"
    settings = _settings()
    update = _update("group-ignore-1", "سلام دوستان", chat_type="Group")

    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 0
    assert len(FakeMessages.claim_calls) == 1
    assert FakeMessages.claim_calls[0]["role"] == "system"
    assert FakeMessages.promoted == []



def test_group_reply_to_person_is_ignored_even_with_smart_mode_off(monkeypatch):
    _patch(monkeypatch)
    FakeRubika.chat_type = "Group"
    FakeMessages.reply_context = {
        "user_id": "original-sender",
        "role": "system",
        "content": '{"_nano_group_context": 1, "text": "این کد چرا خطا می‌دهد؟", "sender_id": "original-sender", "file": null}',
    }
    settings = _settings()
    update = _update(
        "group-person-reply-1", "مشکلش رو پیدا کن", chat_type="Group",
        reply_to_message_id="original-message-1",
    )

    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 0
    assert FakeMessages.promoted == []
    assert FakeRubika.instances[0].sent == []
def test_group_reply_to_another_member_is_ignored(monkeypatch):
    _patch(monkeypatch)
    FakeRubika.chat_type = "Group"
    FakeMessages.reply_context = {
        "user_id": "original-sender",
        "role": "system",
        "content": '{"_nano_group_context": 1, "text": "لود نمیشه", "sender_id": "original-sender", "file": null}',
    }
    settings = _settings()
    update = _update(
        "group-human-reply-1", "این مشکل رو داری؟", chat_type="Group",
        reply_to_message_id="original-message-1",
    )

    asyncio.run(main._handle_new_message(update, settings))

    assert FakeOpenRouter.calls == 0
    assert FakeMessages.promoted == []
    assert FakeRubika.instances[0].sent == []

