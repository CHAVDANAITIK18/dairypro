from typing import Literal

SupportedLanguage = Literal["gu", "hi", "en"]
SUPPORTED_LANGUAGES: tuple[SupportedLanguage, ...] = ("gu", "hi", "en")

API_MESSAGES: dict[str, dict[SupportedLanguage, str]] = {
    "health_ok": {
        "gu": "ડેરીપ્રો સિસ્ટમ સક્રિય છે",
        "hi": "डेयरीप्रो सिस्टम सक्रिय है",
        "en": "DairyPro system is healthy",
    },
    "unauthorized": {
        "gu": "લૉગિન પ્રમાણીકરણ નિષ્ફળ ગયું છે",
        "hi": "प्रमाणीकरण विफल रहा",
        "en": "Authentication required or invalid credentials",
    },
    "forbidden": {
        "gu": "તમને આ ફાર્મ ડેટા જોવાની પરવાનગી નથી",
        "hi": "आपको इस फ़ार्म डेटा को देखने की अनुमति नहीं है",
        "en": "You do not have permission to access this farm resource",
    },
    "not_found": {
        "gu": "વિનંતી કરેલી માહિતી મળી નથી",
        "hi": "अनुरोधित जानकारी नहीं मिली",
        "en": "Requested resource was not found",
    },
    "integration_not_configured": {
        "gu": "આ બાહ્ય સેવા હજી સુધી કન્ફિગર કરેલી નથી",
        "hi": "यह बाहरी सेवा अभी कॉन्फ़िगर नहीं की गई है",
        "en": "External integration credentials are not configured",
    },
}


def resolve_language(accept_language: str | None, default: SupportedLanguage = "gu") -> SupportedLanguage:
    """Resolve Accept-Language header to gu (default), hi, or en."""
    if not accept_language:
        return default
    for token in accept_language.split(","):
        lang = token.split(";")[0].strip().lower()
        prefix = lang.split("-")[0]
        if prefix in SUPPORTED_LANGUAGES:
            return prefix  # type: ignore[return-value]
    return default


def translate(key: str, lang: SupportedLanguage = "gu") -> str:
    """Return localized message for key, falling back to Gujarati then English."""
    entry = API_MESSAGES.get(key)
    if not entry:
        return key
    return entry.get(lang) or entry.get("gu") or entry["en"]
