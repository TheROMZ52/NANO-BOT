import asyncio

from app.storage.repositories import MessageRepository


class FakeDatabase:
    def __init__(self, insert_result=None):
        self.insert_result = insert_result
        self.calls = []

    async def request(self, method, table, **kwargs):
        self.calls.append((method, table, kwargs))
        if method == "POST":
            return self.insert_result
        return None


def test_claim_uses_atomic_insert_and_ignores_duplicate():
    db = FakeDatabase(insert_result=[])
    repo = MessageRepository(db)

    claimed = asyncio.run(
        repo.save_message_if_new(
            {
                "platform": "rubika",
                "chat_id": "chat-1",
                "user_id": "user-1",
                "message_id": "message-1",
                "role": "system",
                "content": "[incoming event claimed]",
            }
        )
    )

    assert claimed is False
    method, table, kwargs = db.calls[0]
    assert method == "POST"
    assert table == "nano_messages"
    assert kwargs["params"] == {
        "on_conflict": "platform,chat_id,message_id"
    }
    assert kwargs["prefer"] == "resolution=ignore-duplicates,return=representation"


def test_claim_returns_true_for_new_message():
    db = FakeDatabase(insert_result=[{"id": 10}])
    repo = MessageRepository(db)

    claimed = asyncio.run(
        repo.save_message_if_new(
            {
                "platform": "rubika",
                "chat_id": "chat-1",
                "user_id": "user-1",
                "message_id": "message-2",
                "role": "system",
                "content": "[incoming event claimed]",
            }
        )
    )

    assert claimed is True


def test_promote_claimed_message_to_user_history():
    db = FakeDatabase()
    repo = MessageRepository(db)

    asyncio.run(
        repo.promote_incoming_message(
            "rubika", "chat-1", "user-1", "message-3", "سلام نانو"
        )
    )

    method, table, kwargs = db.calls[0]
    assert method == "PATCH"
    assert table == "nano_messages"
    assert kwargs["params"] == {
        "platform": "eq.rubika",
        "chat_id": "eq.chat-1",
        "user_id": "eq.user-1",
        "message_id": "eq.message-3",
        "role": "eq.system",
    }
    assert kwargs["payload"] == {"role": "user", "content": "سلام نانو"}
    assert kwargs["prefer"] == "return=minimal"



def test_claim_inbox_event_uses_database_rpc():
    class FakeRPCDatabase:
        def __init__(self):
            self.calls = []

        async def rpc(self, function_name, payload):
            self.calls.append((function_name, payload))
            return True

    db = FakeRPCDatabase()
    repo = MessageRepository(db)
    claimed = asyncio.run(
        repo.claim_inbox_event(
            "rubika", "chat-1", "message-4", "user-1",
            {"update_type": "NewMessage"},
        )
    )

    assert claimed is True
    assert db.calls == [(
        "nano_claim_inbox_event",
        {
            "p_platform": "rubika",
            "p_chat_id": "chat-1",
            "p_message_id": "message-4",
            "p_user_id": "user-1",
            "p_payload": {"update_type": "NewMessage"},
        },
    )]


def test_inbox_failure_error_code_is_bounded():
    class FakeRPCDatabase:
        def __init__(self):
            self.calls = []

        async def rpc(self, function_name, payload):
            self.calls.append((function_name, payload))
            return None

    db = FakeRPCDatabase()
    repo = MessageRepository(db)
    asyncio.run(
        repo.fail_inbox_event("rubika", "chat-1", "message-5", "x" * 200)
    )

    name, payload = db.calls[0]
    assert name == "nano_fail_inbox_event"
    assert len(payload["p_error_code"]) == 80
