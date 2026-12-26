import ast
import operator
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


_ALLOWED_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def calculate(expression: str) -> str:
    if not expression or len(expression) > 160:
        raise ValueError("عبارت محاسباتی خالی یا بیش از حد طولانیه.")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ValueError("فرمول معتبر نیست.") from exc

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINARY:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("توان خیلی بزرگه.")
            value = _ALLOWED_BINARY[type(node.op)](left, right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY:
            value = _ALLOWED_UNARY[type(node.op)](visit(node.operand))
        else:
            raise ValueError("فقط اعداد و عملگرهای پایه مجازند.")
        if abs(value) > 10**100:
            raise ValueError("نتیجه بیش از حد بزرگه.")
        return value

    try:
        result = visit(tree)
    except ZeroDivisionError as exc:
        raise ValueError("تقسیم بر صفر ممکن نیست.") from exc
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return f"{result:,}" if isinstance(result, int) else f"{result:,.10g}"


def local_time(timezone: str = "Europe/Berlin") -> str:
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("منطقه زمانی معتبر نیست؛ مثلاً Europe/Berlin یا Asia/Tehran.") from exc
    return now.strftime("%Y-%m-%d | %H:%M:%S (%Z)")


_LENGTH_TO_M = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "in": 0.0254, "ft": 0.3048, "mi": 1609.344,
}
_MASS_TO_KG = {
    "mg": 0.000001, "g": 0.001, "kg": 1.0, "t": 1000.0,
    "oz": 0.028349523125, "lb": 0.45359237,
}


def convert_units(value: float, source: str, target: str) -> str:
    source, target = source.lower(), target.lower()
    groups = (_LENGTH_TO_M, _MASS_TO_KG)
    for units in groups:
        if source in units and target in units:
            result = value * units[source] / units[target]
            return f"{value:g} {source} = {result:.10g} {target}"
    if source in {"c", "°c"} and target in {"f", "°f"}:
        return f"{value:g} °C = {(value * 9 / 5 + 32):.10g} °F"
    if source in {"f", "°f"} and target in {"c", "°c"}:
        return f"{value:g} °F = {((value - 32) * 5 / 9):.10g} °C"
    raise ValueError("واحدها پشتیبانی نمی‌شن یا از یک دسته نیستند. طول، جرم و دما پشتیبانی می‌شن.")
