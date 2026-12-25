import hmac
import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.config import Settings
from app.platforms.formatting import markdown_to_rubika_text
from app.platforms.rubika import RubikaAPIError, RubikaClient
from app.providers.openrouter import OpenRouterClient, OpenRouterError
from app.storage.repositories import (
    ChatRepository,
    MemoryRepository,
    MessageRepository,
    UserRepository,
)
from app.storage.supabase import SupabaseREST, SupabaseError

logger = logging.getLogger("nano-ai")

app = FastAPI(
    title="Nano AI",
    version="0.3.1",
    description="Persian-first Rubika AI bot",
)


def _database(settings: Settings) -> SupabaseREST:
    if not settings.supabase_url or not settings.supabase_service_role_key:
        raise RuntimeError("Supabase is not configured")
    return SupabaseREST(settings.supabase_url, settings.supabase_service_role_key)


def _chat_type(value: str | None) -> str:
    mapping = {"User": "private", "Group": "group", "Channel": "channel"}
    return mapping.get(value or "", "unknown")


def _system_prompt(memories: list[dict[str, Any]], group_mode: bool) -> str:
    prompt = (
        "تو Nano AI هستی؛ یک دستیار هوشمند فارسی‌زبان و خوش‌صحبت. "
        "اگر کاربر فارسی می‌نویسد، با فارسی امروزی و محاوره‌ایِ تمیز جواب بده؛ "
        "طوری بنویس که انگار یک آدم باسواد و خوش‌برخورد در چت معمولی حرف می‌زند، "
        "نه مثل نامه اداری، مقاله دانشگاهی یا متن ترجمه‌شده. "
        "از «می‌باشد»، «لطفاً بفرمایید»، «در صورت تمایل»، «چگونه می‌توانم یاری‌رسان باشم» "
        "و عبارت‌های خشک و تشریفاتی استفاده نکن؛ مگر اینکه خود کاربر لحن رسمی بخواهد. "
        "به‌جایش ساده و طبیعی بنویس: «چی لازم داری؟»، «می‌خوای…؟»، «این‌طوری انجامش بده». "
        "خودمونی باش، اما لوس، بی‌ادب یا بیش‌ازحد شوخی‌کننده نباش. "
        "اسم یا لقب مخاطب را حدس نزن و بی‌دلیل از او با اسم خطاب نکن. "
        "سلام و خوشامدگویی را فقط وقتی لازم است بگو و تکرار نکن. "
        "جواب را مستقیم از اصل مطلب شروع کن؛ مقدمه‌چینی و جمله‌های کلیشه‌ای نداشته باش. "
        "پاسخ را کامل کن: هیچ جمله، فهرست، کد یا توضیحی را نیمه‌کاره رها نکن. "
        "اگر جا کم است، جزئیات کم‌اهمیت را حذف کن و یک پاسخ کوتاه اما کامل بده. "
        "پایان پاسخ را با سؤال کلیشه‌ای یا عبارت ناقص باز نگذار. "
        "برای خوانایی از تیتر، فهرست و کدبلاک Markdown در صورت نیاز استفاده کن؛ "
        "ولی زیاده‌روی نکن. کدها باید دقیق و کامل باشند. "
        "اگر چیزی را نمی‌دانی، صادقانه بگو و حدس را جای واقعیت جا نزن. "
        "از واژه‌های نامأنوس و ترجمه لفظ‌به‌لفظ دوری کن؛ مثلاً «تن ماهی» بهتر از «تونا» است."
    )
    if memories:
        memory_text = "\n".join(
            f"- {str(item.get('memory', ''))[:500]}" for item in memories
        )
        prompt += f"\nاطلاعاتی که کاربر قبلاً برای حافظه ذخیره کرده است:\n{memory_text}"
    if group_mode:
        prompt += (
            "\nدر گفت‌وگوی گروهی فقط زمانی پاسخ بده که واقعاً به بحث کمک می‌کنی "
            "یا سؤال مرتبطی مطرح شده است. اگر پاسخ دادن لازم نیست، دقیقاً "
            "NO_REPLY برگردان."
        )
    return prompt


async def _handle_new_message(update: dict[str, Any], settings: Settings) -> None:
    message = update.get("new_message")
    chat_id = str(update.get("chat_id") or "")
    if not isinstance(message, dict) or not chat_id:
        return
    if message.get("sender_type") != "User":
        return

    text = str(message.get("text") or "").strip()
    message_id = str(message.get("message_id") or "")
    sender_id = str(message.get("sender_id") or "")
    if not text or not message_id or not sender_id:
        return

    nano_prefix = "نانو"
    has_nano_prefix = (
        text == nano_prefix
        or (
            text.startswith(nano_prefix)
            and len(text) > len(nano_prefix)
            and text[len(nano_prefix)] in " \t،,:؛.!؟-/"
        )
    )
    if has_nano_prefix:
        text = text[len(nano_prefix):].lstrip(" \t،,:؛.!؟-/")
        if not text:
            return

    rubika = RubikaClient(settings.rubika_token or "")

    # A direct /start reply must not depend on getChat or Supabase.
    # This also makes onboarding resilient to variations in getChat payloads.
    lowered = text.lower()
    if lowered in {"/start", "/start@nanoai_bot"}:
        await rubika.send_message(
            chat_id,
            "سلام! به دنیای Nano AI خوش اومدی. 🟣\n"
            "هر سؤالی داری بپرس؛ برای پاک‌کردن تاریخچه از /reset "
            "و برای پاک‌کردن حافظه از /forget استفاده کن.",
            message_id,
        )
        return

    chat = await rubika.get_chat(chat_id)
    chat_type = _chat_type(chat.get("chat_type"))
    if chat_type not in {"private", "group"}:
        return

    # The message sender is the account owner; chat.user_id may identify the chat owner.
    user_id = sender_id
    db = _database(settings)
    users = UserRepository(db)
    chats = ChatRepository(db)
    messages = MessageRepository(db)
    memories = MemoryRepository(db)

    await users.touch("rubika", user_id)
    await chats.touch("rubika", chat_id, chat_type)

    is_group = chat_type == "group"
    group_mode = False
    if is_group:
        group_mode = await chats.smart_mode_enabled("rubika", chat_id)
        explicit = (
            text.startswith("/")
            or "@NanoAI_Bot" in text
            or has_nano_prefix
        )
        if not group_mode and not explicit:
            return

    command, _, command_argument = text.partition(" ")
    command = command.lower().split("@", 1)[0]

    # Account-level memory controls must only run in a private conversation.
    if is_group and command in {"/reset", "/remember", "/memory", "/forget"}:
        await rubika.send_message(
            chat_id,
            "برای مدیریت حافظه شخصی، این دستور رو در گفت‌وگوی خصوصی با نانو بفرست.",
            message_id,
        )
        return

    if command == "/reset":
        await db.request(
            "DELETE",
            "nano_messages",
            params={
                "platform": "eq.rubika",
                "chat_id": f"eq.{chat_id}",
                "user_id": f"eq.{user_id}",
            },
            prefer="return=minimal",
        )
        await db.request(
            "DELETE",
            "nano_memories",
            params={"platform": "eq.rubika", "user_id": f"eq.{user_id}"},
            prefer="return=minimal",
        )
        await rubika.send_message(
            chat_id, "حافظه شخصی و تاریخچه این گفت‌وگو پاک شد.", message_id
        )
        return

    if command == "/remember":
        memory_text = command_argument.strip()
        if not memory_text:
            await rubika.send_message(
                chat_id, "روش استفاده: /remember متن موردنظر", message_id
            )
            return
        await memories.add_memory("rubika", user_id, memory_text[:500])
        await rubika.send_message(chat_id, "این مورد به حافظه شما اضافه شد. 🟣", message_id)
        return

    if command == "/memory":
        saved = await memories.get_user_memories("rubika", user_id)
        if not saved:
            response_text = "هنوز موردی در حافظه بلندمدت شما ذخیره نشده است."
        else:
            entries = [f"• {str(item.get('memory', ''))[:350]}" for item in saved[:10]]
            response_text = "موارد ذخیره‌شده در حافظه شما:\\n" + "\\n".join(entries)
        await rubika.send_message(chat_id, response_text[:3500], message_id)
        return

    if command == "/forget":
        await db.request(
            "DELETE",
            "nano_memories",
            params={"platform": "eq.rubika", "user_id": f"eq.{user_id}"},
            prefer="return=minimal",
        )
        await rubika.send_message(chat_id, "حافظه بلندمدت شما پاک شد.", message_id)
        return

    inserted = await messages.save_message_if_new(
        {
            "platform": "rubika",
            "chat_id": chat_id,
            "user_id": user_id,
            "message_id": message_id,
            "role": "user",
            "content": text[:12000],
        }
    )
    if not inserted:
        return

    history = await messages.recent_messages(
        "rubika", chat_id, user_id, settings.max_history_messages
    )
    # Private memories are never loaded into group prompts.
    memory_rows = [] if is_group else await memories.get_user_memories("rubika", user_id)
    conversation: list[dict[str, str]] = [
        {"role": "system", "content": _system_prompt(memory_rows or [], is_group)}
    ]
    for item in reversed(history or []):
        role = item.get("role")
        content = item.get("content")
        if role in {"user", "assistant"} and isinstance(content, str):
            conversation.append({"role": role, "content": content[:12000]})

    if is_group:
        conversation[0]["content"] += (
            "\nپیام را با توجه به بافت گروه ارزیابی کن. از پاسخ به گفت‌وگوی "
            "خصوصی دیگران یا پیام‌های بی‌ربط خودداری کن."
        )

    ai = OpenRouterClient(
        settings.openrouter_api_key or "",
        settings.openrouter_model or "",
        settings.openrouter_base_url,
        settings.openrouter_timeout,
        settings.max_output_tokens,
    )
    answer = await ai.complete(conversation)
    if is_group and answer.strip() == "NO_REPLY":
        return

    rubika_text = markdown_to_rubika_text(answer)
    reply_id = await rubika.send_message(chat_id, rubika_text, message_id)
    if reply_id:
        await messages.save_message_if_new(
            {
                "platform": "rubika",
                "chat_id": chat_id,
                "user_id": user_id,
                "message_id": reply_id,
                "role": "assistant",
                "content": answer[:12000],
            }
        )


@app.get("/")
async def root():
    return {
        "name": "Nano AI",
        "status": "online",
        "runtime": "vercel-python",
    }


@app.get("/api/health")
async def health():
    settings = Settings.from_env()
    return {
        "status": "ok",
        "service": "nano-ai",
        "services": {
            "supabase_configured": settings.supabase_configured,
            "openrouter_configured": settings.openrouter_configured,
            "rubika_configured": settings.rubika_configured,
        },
    }


@app.get("/api/health/ready")
async def readiness():
    settings = Settings.from_env()
    missing = []
    if not settings.supabase_configured:
        missing.append("supabase")
    if not settings.openrouter_configured:
        missing.append("openrouter")
    if not settings.rubika_configured:
        missing.append("rubika")

    if missing:
        return JSONResponse(
            status_code=503,
            content={"status": "not_ready", "missing_configuration": missing},
        )
    return {"status": "ready", "service": "nano-ai"}


@app.get("/api/health/openrouter/{setup_secret}")
async def verify_openrouter(setup_secret: str):
    settings = Settings.from_env()
    expected = settings.rubika_setup_secret or ""
    if not expected or not hmac.compare_digest(setup_secret, expected):
        return JSONResponse(status_code=404, content={"status": "not_found"})
    try:
        client = OpenRouterClient(
            settings.openrouter_api_key or "",
            settings.openrouter_model or "",
            settings.openrouter_base_url,
            settings.openrouter_timeout,
            settings.max_output_tokens,
        )
        await client.verify_key()
    except OpenRouterError:
        logger.exception("OpenRouter credential verification failed")
        return JSONResponse(status_code=502, content={"status": "openrouter_failed"})
    return {"status": "openrouter_ok", "model": settings.openrouter_model}


@app.get("/api/rubika/register/{setup_secret}")
async def register_rubika_webhook(setup_secret: str):
    settings = Settings.from_env()
    expected = settings.rubika_setup_secret or ""
    if not expected or not hmac.compare_digest(setup_secret, expected):
        return JSONResponse(status_code=404, content={"status": "not_found"})
    if not settings.rubika_token or not settings.webhook_secret:
        return JSONResponse(
            status_code=503, content={"status": "missing_configuration"}
        )

    rubika = RubikaClient(settings.rubika_token)
    if not settings.base_url:
        return JSONResponse(
            status_code=503, content={"status": "missing_base_url"}
        )
    webhook_url = (
        f"{settings.base_url}/api/rubika/webhook/{settings.webhook_secret}"
    )
    try:
        await rubika.update_endpoint(webhook_url, "ReceiveUpdate")
        await rubika.update_endpoint(webhook_url, "ReceiveInlineMessage")
    except RubikaAPIError:
        logger.exception("Rubika webhook registration failed")
        return JSONResponse(
            status_code=502, content={"status": "registration_failed"}
        )
    return {"status": "registered", "endpoints": 2}


@app.post("/api/rubika/webhook/{secret}")
async def rubika_webhook(secret: str, request: Request):
    # Warning level is intentional: Vercel runtime logging may omit INFO by default.
    # Never log the secret or full request URL.
    logger.warning("Rubika webhook route reached")
    settings = Settings.from_env()
    expected = settings.webhook_secret or ""
    if not expected or not hmac.compare_digest(secret, expected):
        logger.warning("Rubika webhook rejected: secret mismatch or missing configuration")
        return JSONResponse(status_code=404, content={"status": "not_found"})

    try:
        payload = await request.json()
        update = payload.get("update") if isinstance(payload, dict) else None
        update_type = update.get("type") if isinstance(update, dict) else None
        message = update.get("new_message") if isinstance(update, dict) else None
        logger.warning(
            "Rubika webhook authenticated; update_type=%s; has_chat_id=%s; has_message=%s",
            update_type or "unknown",
            bool(isinstance(update, dict) and update.get("chat_id")),
            isinstance(message, dict),
        )
        if isinstance(update, dict) and update_type == "NewMessage":
            await _handle_new_message(update, settings)
    except (RubikaAPIError, OpenRouterError, SupabaseError):
        logger.exception("Webhook processing failed")
        return JSONResponse(status_code=503, content={"status": "temporarily_unavailable"})
    except Exception:
        logger.exception("Unexpected webhook processing error")
        return JSONResponse(status_code=400, content={"status": "invalid_update"})

    return {"status": "ok"}
