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
    "sms_not_configured": {
        "gu": (
            "રીઅલ SMS OTP માટે Render માં SMS_PROVIDER અને SMS_API_KEY સેટ કરો,"
            " અથવા Google / પાસવર્ડથી લૉગિન કરો."
        ),
        "hi": (
            "असली SMS OTP के लिए Render में SMS_PROVIDER और SMS_API_KEY सेट करें,"
            " या Google / पासवर्ड से लॉगिन करें।"
        ),
        "en": (
            "Configure SMS_PROVIDER and SMS_API_KEY on Render for real SMS OTP,"
            " or sign in with Google or Password."
        ),
    },
    "sms_delivery_failed": {
        "gu": "આ મોબાઇલ નંબર પર SMS OTP મોકલી શકાયો નથી",
        "hi": "इस मोबाइल नंबर पर SMS OTP भेजा नहीं जा सका",
        "en": "Could not send SMS OTP to this mobile number",
    },
    "account_exists": {
        "gu": "આ મોબાઇલ નંબર અથવા ઇમેઇલ પહેલેથી નોંધાયેલ છે",
        "hi": "यह मोबाइल नंबर या ईमेल पहले से पंजीकृत है",
        "en": "An account with this mobile number or email already exists",
    },
    "invalid_credentials": {
        "gu": "મોબાઇલ/ઇમેઇલ અથવા પાસવર્ડ ખોટો છે",
        "hi": "मोबाइल/ईमेल या पासवर्ड गलत है",
        "en": "Invalid mobile/email or password",
    },
    "invalid_otp": {
        "gu": "OTP ખોટો છે અથવા સમય સમાપ્ત થઈ ગયો છે",
        "hi": "OTP गलत है या समाप्त हो गया है",
        "en": "OTP is invalid or expired",
    },
    "farm_not_found": {
        "gu": "ફાર્મ મળ્યું નથી અથવા તમારી પાસે પરવાનગી નથી",
        "hi": "फ़ार्म नहीं मिला या आपके पास अनुमति नहीं है",
        "en": "Farm not found or access denied",
    },
    "last_farm_protected": {
        "gu": "ઓછામાં ઓછું એક સક્રિય ફાર્મ રાખવું જરૂરી છે",
        "hi": "कम से कम एक सक्रिय फ़ार्म रखना आवश्यक है",
        "en": "At least one active farm must remain",
    },
    "plan_limit_reached": {
        "gu": "તમારા વર્તમાન પ્લાનની મર્યાદા પૂર્ણ થઈ ગઈ છે",
        "hi": "आपके वर्तमान प्लान की सीमा पूरी हो गई है",
        "en": "Subscription plan limit reached",
    },
    "duplicate_ear_tag": {
        "gu": "આ ફાર્મમાં આ કાન ટેગ નંબર પહેલેથી અસ્તિત્વમાં છે",
        "hi": "इस फ़ार्म में यह ईयर टैग नंबर पहले से मौजूद है",
        "en": "An animal with this ear tag already exists in the farm",
    },
    "duplicate_animal_code": {
        "gu": "આ ફાર્મમાં આ પશુ કોડ પહેલેથી અસ્તિત્વમાં છે",
        "hi": "इस फ़ार्म में यह पशु कोड पहले से मौजूद है",
        "en": "An animal with this animal code already exists in the farm",
    },
    "invalid_image": {
        "gu": "માત્ર માન્ય JPG, PNG અથવા WEBP ફોટો (મહત્તમ 5 MB) અપલોડ કરો",
        "hi": "केवल मान्य JPG, PNG या WEBP फ़ोटो (अधिकतम 5 MB) अपलोड करें",
        "en": "Please upload a valid JPG, PNG, or WEBP image (max 5 MB)",
    },
    "duplicate_milk_session": {
        "gu": "આ પશુ માટે આ તારીખ અને સેશનની દૂધની નોંધ પહેલેથી છે; કૃપા કરીને તેમાં ફેરફાર કરો",
        "hi": "इस पशु के लिए इस तारीख और सत्र की दूध प्रविष्टि पहले से मौजूद है; कृपया उसे संपादित करें",
        "en": "Milk record for this animal, date, and session already exists; please edit it instead",
    },
    "invalid_payment_allocation": {
        "gu": "ચુકવણીની રકમ બાકી બિલ કરતા વધારે હોઈ શકે નહીં",
        "hi": "भुगतान राशि बकाया बिल से अधिक नहीं हो सकती",
        "en": "Payment amount cannot exceed the remaining balance on this sale",
    },
    "customer_mismatch": {
        "gu": "પસંદ કરેલ વેચાણ આ ગ્રાહકનું નથી",
        "hi": "चयनित बिक्री इस ग्राहक की नहीं है",
        "en": "Selected milk sale does not belong to this customer",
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
