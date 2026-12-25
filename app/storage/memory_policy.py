import re


_REMEMBER_PREFIX = re.compile(
    r"^\s*(?:یادت\s+(?:باشه|بمونه|نگه\s+دار)|"
    r"به\s+خاطر\s+بسپار|فراموش\s+نکن|این(?:\s+رو|\s+را)?\s+یادت\s+باشه)"
    r"\s*[:،-]?\s*(.+?)\s*$",
    re.IGNORECASE,
)

_SENSITIVE = re.compile(
    r"(رمز|پسورد|password|token|secret|شماره\s*تلفن|آدرس\s*خانه|"
    r"کد\s*ملی|اطلاعات\s*بانکی|بیماری|دارو|تشخیص\s*پزشکی|"
    r"سلامت|مذهب|دین|گرایش\s*سیاسی|عضویت\s*سیاسی|"
    r"گرایش\s*جنسی|رابطه\s*جنسی)",
    re.IGNORECASE,
)

_SAFE_INTEREST = re.compile(
    r"(دوست\s+دارم|علاقه\s+به|علاقه(?:‌مند)?\s*(?:دارم|هستم)|مورد\s+علاقه|"
    r"ترجیح\s+می\s+دم|ترجیحم|خوشم\s+میاد|عاشق)",
    re.IGNORECASE,
)
_SAFE_TOPIC = re.compile(
    r"(برنامه.?نویسی|زبان|سی[‌\s-]*پلاس[‌\s-]*پلاس|سی\s*\+\s*\+|c\s*\+\s*\+|"
    r"پایتون|python|جاوا|java|ماینکرفت|minecraft|بازی|"
    r"عکاسی|موسیقی|کتاب|فیلم|ورزش|رنگ)",
    re.IGNORECASE,
)


def extract_remember_request(text: str) -> str | None:
    match = _REMEMBER_PREFIX.match(text or "")
    if not match:
        return None
    memory = match.group(1).strip()
    return memory[:500] or None


def is_group_safe_memory(memory: str) -> bool:
    value = (memory or "").strip()
    if not value or _SENSITIVE.search(value):
        return False

    # A simple self-identification such as "من مهبد‌ام" is a shareable
    # profile fact, but arbitrary personal statements are not.
    if re.fullmatch(r"من\s+[\u0600-\u06FF]{2,24}(?:\s*(?:م|ام)|\s+هستم)", value):
        return True
    if re.fullmatch(r"(?:اسمم|نامم)\s+(?:[\u0600-\u06FF]{2,24})", value):
        return True

    return bool(_SAFE_INTEREST.search(value) and _SAFE_TOPIC.search(value))
