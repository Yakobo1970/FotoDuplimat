from i18n import tr


def format_bytes(num_bytes) -> str:
    if not num_bytes:
        return "0 B"
    value = float(num_bytes)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def format_duration(seconds) -> str:
    if seconds is None or seconds != seconds or seconds < 0 or seconds == float("inf"):
        return tr("unbekannt")
    if seconds < 60:
        return tr("{n} Sek.", n=int(round(seconds)))
    minutes = seconds / 60
    if minutes < 60:
        return tr("{n} Min.", n=f"{minutes:.1f}")
    hours = minutes / 60
    return tr("{n} Std.", n=f"{hours:.1f}")
