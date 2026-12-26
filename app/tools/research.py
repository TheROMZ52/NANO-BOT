import ast
import re
from typing import Any

import aiohttp


class ToolError(RuntimeError):
    pass


_RESTRICTED_SEARCH_TERMS = (
    "firearm", "firearms", "gun", "guns", "ammunition", "ammo", "weapon for sale",
    "buy weapon", "buy a weapon", "knife for sale", "pepper spray", "taser",
    "cannabis", "marijuana", "weed", "cocaine", "heroin", "methamphetamine",
    "fentanyl", "buy drugs", "drug dealer", "vape", "vaping products", "nicotine",
    "cigarette", "cigarettes", "alcohol", "beer", "wine", "liquor", "casino",
    "gambling", "sports betting", "sportsbook", "betting app", "porn", "pornography",
    "اسلحه", "تفنگ", "مهمات", "خرید سلاح", "فروش سلاح", "چاقوی رزمی",
    "اسپری فلفل", "شوکر", "مواد مخدر", "حشیش", "ماریجوانا", "کوکائین",
    "هروئین", "مت‌آمفتامین", "قمار", "شرط‌بندی", "کازینو", "سایت شرط‌بندی",
    "مشروب", "نوشیدنی الکلی", "سیگار", "ویپ", "نیکوتین", "پورنوگرافی", "پورن",
)


async def web_search(query: str, api_key: str, max_results: int = 5) -> str:
    query = query.strip()
    if not query or len(query) > 400:
        raise ToolError("عبارت جست‌وجو خالی یا بیش از حد طولانیه.")
    normalized_query = query.casefold()
    if any(term in normalized_query for term in _RESTRICTED_SEARCH_TERMS):
        raise ToolError("نمی‌تونم برای پیدا کردن یا دسترسی به محتوای مربوط به کالاها و فعالیت‌های محدودشده جست‌وجو کنم.")
    if not api_key:
        raise ToolError("جست‌وجوی وب هنوز پیکربندی نشده؛ کلید Tavily باید در تنظیمات سرور ثبت بشه.")
    timeout = aiohttp.ClientTimeout(total=18)
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "query": query,
        "search_depth": "basic",
        "topic": "general",
        "max_results": max(1, min(max_results, 5)),
        "include_answer": False,
        "include_raw_content": False,
        "include_images": False,
        "safe_search": True,
    }
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                "https://api.tavily.com/search", headers=headers, json=payload
            ) as response:
                if response.status == 401:
                    raise ToolError("کلید جست‌وجوی وب معتبر نیست.")
                if response.status == 429:
                    raise ToolError("سهمیه جست‌وجوی وب فعلاً تموم شده؛ بعداً دوباره امتحان کن.")
                if response.status >= 400:
                    raise ToolError(f"سرویس جست‌وجو خطای HTTP {response.status} برگردوند.")
                data = await response.json(content_type=None)
    except ToolError:
        raise
    except (aiohttp.ClientError, TimeoutError, ValueError) as exc:
        raise ToolError("ارتباط با سرویس جست‌وجوی وب برقرار نشد.") from exc

    results = data.get("results", []) if isinstance(data, dict) else []
    if not results:
        return "برای این عبارت نتیجه‌ای پیدا نشد."
    lines = [f"🔎 نتایج جست‌وجو برای: {query}", ""]
    for index, item in enumerate(results[:5], 1):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "بدون عنوان")[:180]
        url = str(item.get("url") or "")[:500]
        content = str(item.get("content") or "")[:650]
        lines.append(f"{index}. {title}\n{content}\n{url}")
    lines.append("\nاین نتایج خلاصه‌شده‌اند؛ برای نتیجه‌گیری مهم، منبع اصلی رو بررسی کن.")
    return "\n\n".join(lines)[:3500]


_WMO = {
    0: "آسمان صاف", 1: "عمدتاً صاف", 2: "نیمه‌ابری", 3: "ابری",
    45: "مه", 48: "مه یخ‌زده", 51: "نم‌نم باران سبک", 53: "نم‌نم باران",
    55: "نم‌نم باران شدید", 61: "باران سبک", 63: "باران", 65: "باران شدید",
    71: "برف سبک", 73: "برف", 75: "برف شدید", 80: "رگبار پراکنده",
    81: "رگبار", 82: "رگبار شدید", 95: "رعدوبرق", 96: "رعدوبرق و تگرگ",
    99: "رعدوبرق و تگرگ شدید",
}


async def weather_now(city: str) -> str:
    city = city.strip()
    if not city or len(city) > 100:
        raise ToolError("نام شهر رو درست وارد کن؛ مثلاً /weather Hamburg")
    timeout = aiohttp.ClientTimeout(total=15)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": city, "count": 1, "language": "fa", "format": "json"},
            ) as response:
                if response.status >= 400:
                    raise ToolError("سرویس مکان‌یابی فعلاً در دسترس نیست.")
                geo = await response.json(content_type=None)
            places = geo.get("results", []) if isinstance(geo, dict) else []
            if not places:
                return f"برای شهر «{city}» مکانی پیدا نکردم."
            place = places[0]
            async with session.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": place["latitude"],
                    "longitude": place["longitude"],
                    "current": "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m",
                    "timezone": "auto",
                },
            ) as response:
                if response.status >= 400:
                    raise ToolError("دریافت وضعیت هوا ناموفق بود.")
                data = await response.json(content_type=None)
    except ToolError:
        raise
    except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as exc:
        raise ToolError("ارتباط با سرویس آب‌وهوا برقرار نشد.") from exc

    current = data.get("current", {})
    units = data.get("current_units", {})
    name = str(place.get("name") or city)
    country = str(place.get("country") or "")
    code = int(current.get("weather_code", -1))
    description = _WMO.get(code, "وضعیت نامشخص")
    return (
        f"🌦️ وضعیت فعلی هوا در {name}، {country}\n"
        f"🌡️ دما: {current.get('temperature_2m', '—')} {units.get('temperature_2m', '°C')}\n"
        f"🤔 دمای احساسی: {current.get('apparent_temperature', '—')} {units.get('apparent_temperature', '°C')}\n"
        f"☁️ وضعیت: {description}\n"
        f"💧 رطوبت: {current.get('relative_humidity_2m', '—')}٪\n"
        f"💨 سرعت باد: {current.get('wind_speed_10m', '—')} {units.get('wind_speed_10m', 'km/h')}\n"
        f"🕒 زمان داده: {current.get('time', 'نامشخص')} ({data.get('timezone', 'زمان محلی')})\n"
        "منبع: Open-Meteo"
    )


_SECRET_PATTERNS = [
    re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
]


def analyze_python(source: str) -> str:
    source = source.strip()
    if not source or len(source) > 12000:
        raise ToolError("کد خالیه یا بیشتر از ۱۲ هزار کاراکتره.")
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return (
            "🐍 تحلیل کد پایتون\n"
            f"❌ خطای نحوی در خط {exc.lineno or '?'}، ستون {exc.offset or '?'}: "
            f"{exc.msg}\n"
            "کد اجرا نشده؛ فقط از نظر نحوی بررسی شده."
        )

    findings: list[tuple[int, str, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else (
                f"{node.func.value.id}.{node.func.attr}"
                if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                else ""
            )
            if name in {"eval", "exec"}:
                findings.append((node.lineno, "هشدار", f"استفاده از {name} می‌تونه اجرای ورودی کنترل‌نشده رو ممکن کنه."))
            elif name in {"os.system", "subprocess.Popen", "subprocess.run", "subprocess.call"}:
                findings.append((node.lineno, "بازبینی", f"فراخوانی {name} رو از نظر ورودی و مجوزها بررسی کن."))
            elif name in {"pickle.load", "pickle.loads"}:
                findings.append((node.lineno, "هشدار", "بارگذاری pickle از منبع غیرقابل‌اعتماد خطرناکه."))
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append((node.lineno, "کیفیت", "except خالی همه خطاها رو می‌گیره؛ بهتره نوع خطا مشخص بشه."))

    for line_no, line in enumerate(source.splitlines(), 1):
        if any(pattern.search(line) for pattern in _SECRET_PATTERNS):
            findings.append((line_no, "امنیت", "احتمال وجود کلید یا رمز ثابت در کد؛ مقدار واقعی رو در متغیر محیطی نگه دار."))

    findings.sort(key=lambda item: (item[0], item[1]))
    functions = sum(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) for node in ast.walk(tree))
    classes = sum(isinstance(node, ast.ClassDef) for node in ast.walk(tree))
    imports = sum(isinstance(node, (ast.Import, ast.ImportFrom)) for node in ast.walk(tree))
    lines = source.count("\n") + 1
    output = [
        "🐍 گزارش تحلیل ایستای پایتون",
        f"✅ ساختار نحوی معتبره | خطوط: {lines} | تابع‌ها: {functions} | کلاس‌ها: {classes} | دستورهای import: {imports}",
    ]
    if findings:
        output.append("\nموارد قابل بررسی:")
        output.extend(f"• خط {line}: [{level}] {message}" for line, level, message in findings[:12])
    else:
        output.append("🔍 مورد مشخصی از الگوهای بررسی‌شده پیدا نشد؛ این به معنی بی‌نقص یا امن بودن کامل کد نیست.")
    output.append("\nکد اجرا نشده؛ این بررسی ایستا و محدود به پایتونه.")
    return "\n".join(output)[:3000]
