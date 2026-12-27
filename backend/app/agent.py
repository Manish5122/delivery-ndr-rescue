import re
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from .security import is_stop, is_abusive


IST = ZoneInfo("Asia/Kolkata")


MESSAGES = {
    "en": {
        "open": "Hello! Your delivery attempt was unsuccessful. Would you like to schedule another delivery, correct your address, switch COD to prepaid, or return the order?",
        "slot": "Which date and slot work for you? Choose morning, afternoon, or evening. Delivery can be scheduled within the next 3 days, excluding Sundays.",
        "confirm_slot": "Please confirm: should we schedule your delivery for {date}, {slot}? Reply YES to confirm or NO to cancel.",
        "confirm_action": "Please confirm this request: {action}. Reply YES to proceed or NO to cancel.",
        "confirmed": "Thank you. Your request has been confirmed and is being processed.",
        "cancelled": "Your request has been cancelled. No changes have been made.",
        "invalid_date": "That date is unavailable. Please choose a date from today through the next 3 days, excluding Sunday.",
        "invalid_slot": "Please choose morning, afternoon, or evening.",
        "address": "Please send your house number and street, landmark, city, and 6-digit pincode, separated by commas.",
        "address_invalid": "I could not understand the address. Please send house number and street, landmark, city, and 6-digit pincode, separated by commas.",
        "prepaid": "You selected prepaid payment. No payment will be collected through this chat.",
        "clarify": "Would you like to reschedule delivery, correct your address, switch COD to prepaid, or request a return?",
        "closed": "Thank you for your time. We will close this conversation politely.",
        "stop": "You have been opted out. We will not message you again.",
        "human": "Your request needs assistance from our operations team. A team member will review it.",
        "yes_no": "Please reply YES to confirm or NO to cancel."
    },

    "hinglish": {
        "open": "Namaste! Aapki delivery nahi ho payi. Kya aap reattempt, address correction, COD se prepaid ya order return karna chahenge?",
        "slot": "Kaunsi date aur slot theek rahega? Morning, afternoon ya evening choose karein. Agle 3 din mein Sunday ke alawa delivery schedule ho sakti hai.",
        "confirm_slot": "Confirm karein: kya delivery {date} ko {slot} mein schedule karein? YES likhein ya cancel karne ke liye NO.",
        "confirm_action": "Aapki request: {action}. Confirm karne ke liye YES ya cancel karne ke liye NO likhein.",
        "confirmed": "Shukriya! Aapki request confirm ho gayi hai aur process ho rahi hai.",
        "cancelled": "Aapki request cancel kar di gayi hai. Koi change nahi hua.",
        "invalid_date": "Yeh date available nahi hai. Aaj se agle 3 din ke andar Sunday ke alawa date choose karein.",
        "invalid_slot": "Morning, afternoon ya evening choose karein.",
        "address": "House number aur street, landmark, city aur 6-digit pincode comma se separate karke bhejein.",
        "address_invalid": "Address samajh nahi aaya. House number aur street, landmark, city aur pincode comma se separate karke bhejein.",
        "prepaid": "Aapne prepaid payment select kiya hai. Is chat mein payment collect nahi ki jayegi.",
        "clarify": "Aap reattempt, address correction, prepaid ya order return karna chahenge?",
        "closed": "Theek hai. Hum conversation yahin close kar rahe hain.",
        "stop": "Aapko opt-out kar diya gaya hai. Ab message nahi bheje jayenge.",
        "human": "Aapki request operations team ko bheji ja rahi hai.",
        "yes_no": "Confirm karne ke liye YES ya cancel karne ke liye NO likhein."
    },

    "hi": {
        "open": "नमस्ते! आपकी डिलीवरी नहीं हो पाई। क्या आप दोबारा डिलीवरी, पता सुधार, प्रीपेड भुगतान या ऑर्डर वापस करना चाहेंगे?",
        "slot": "कृपया तारीख और समय चुनें: सुबह, दोपहर या शाम। अगले 3 दिनों में रविवार को छोड़कर डिलीवरी उपलब्ध है।",
        "confirm_slot": "क्या हम आपकी डिलीवरी {date} को {slot} में शेड्यूल करें? पुष्टि के लिए YES या रद्द करने के लिए NO लिखें।",
        "confirm_action": "आपकी रिक्वेस्ट: {action}। पुष्टि के लिए YES या रद्द करने के लिए NO लिखें।",
        "confirmed": "धन्यवाद! आपकी रिक्वेस्ट की पुष्टि हो गई है और इसे प्रोसेस किया जा रहा है।",
        "cancelled": "आपकी रिक्वेस्ट रद्द कर दी गई है। कोई बदलाव नहीं किया गया है।",
        "invalid_date": "यह तारीख उपलब्ध नहीं है। आज से अगले 3 दिनों के भीतर रविवार को छोड़कर तारीख चुनें।",
        "invalid_slot": "कृपया सुबह, दोपहर या शाम चुनें।",
        "address": "कृपया मकान नंबर और सड़क, नज़दीकी पहचान, शहर और 6 अंकों का पिनकोड कॉमा से अलग करके भेजें।",
        "address_invalid": "पता समझ नहीं आया। कृपया मकान नंबर और सड़क, नज़दीकी पहचान, शहर और पिनकोड भेजें।",
        "prepaid": "आपने प्रीपेड भुगतान चुना है। इस चैट में भुगतान नहीं लिया जाएगा।",
        "clarify": "क्या आप दोबारा डिलीवरी, पता सुधार, प्रीपेड भुगतान या ऑर्डर वापस करना चाहेंगे?",
        "closed": "ठीक है। हम बातचीत यहीं समाप्त करते हैं।",
        "stop": "आपको संदेशों से बाहर कर दिया गया है। अब संदेश नहीं भेजे जाएंगे।",
        "human": "आपकी रिक्वेस्ट हमारी ऑपरेशंस टीम को भेजी जा रही है।",
        "yes_no": "पुष्टि के लिए YES या रद्द करने के लिए NO लिखें।"
    },

    "ta": {
        "open": "வணக்கம்! உங்கள் டெலிவரி முயற்சி வெற்றியளிக்கவில்லை. மீண்டும் டெலிவரி, முகவரி திருத்தம், முன்பணம் அல்லது பொருளைத் திருப்பி அனுப்ப விரும்புகிறீர்களா?",
        "slot": "தேதி மற்றும் நேரத்தைத் தேர்ந்தெடுக்கவும்: காலை, மதியம் அல்லது மாலை. அடுத்த 3 நாட்களில் ஞாயிற்றுக்கிழமையைத் தவிர டெலிவரி கிடைக்கும்.",
        "confirm_slot": "{date} அன்று {slot} நேரத்தில் டெலிவரி செய்யலாமா? உறுதிப்படுத்த YES அல்லது ரத்து செய்ய NO என பதிலளிக்கவும்.",
        "confirm_action": "உங்கள் கோரிக்கை: {action}. உறுதிப்படுத்த YES அல்லது ரத்து செய்ய NO என பதிலளிக்கவும்.",
        "confirmed": "நன்றி! உங்கள் கோரிக்கை உறுதிப்படுத்தப்பட்டு செயல்படுத்தப்படுகிறது.",
        "cancelled": "உங்கள் கோரிக்கை ரத்து செய்யப்பட்டது. எந்த மாற்றமும் செய்யப்படவில்லை.",
        "invalid_date": "இந்த தேதி கிடைக்காது. அடுத்த 3 நாட்களுக்குள் ஞாயிற்றுக்கிழமை தவிர வேறு தேதியைத் தேர்ந்தெடுக்கவும்.",
        "invalid_slot": "காலை, மதியம் அல்லது மாலை என்பதைத் தேர்ந்தெடுக்கவும்.",
        "address": "வீட்டு எண் மற்றும் தெரு, அடையாளம், நகரம் மற்றும் 6 இலக்க அஞ்சல் குறியீட்டை கமாவால் பிரித்து அனுப்பவும்.",
        "address_invalid": "முகவரியைப் புரிந்துகொள்ள முடியவில்லை. முழு முகவரி மற்றும் அஞ்சல் குறியீட்டை அனுப்பவும்.",
        "prepaid": "நீங்கள் முன்பணம் செலுத்துவதைத் தேர்ந்தெடுத்துள்ளீர்கள். இந்த உரையாடலில் பணம் வசூலிக்கப்படாது.",
        "clarify": "மீண்டும் டெலிவரி, முகவரி திருத்தம், முன்பணம் அல்லது பொருளைத் திருப்பி அனுப்ப விரும்புகிறீர்களா?",
        "closed": "சரி. இந்த உரையாடலை இத்துடன் முடிக்கிறோம்.",
        "stop": "நீங்கள் விலகல் பட்டியலில் சேர்க்கப்பட்டுள்ளீர்கள். இனி செய்தி அனுப்பமாட்டோம்.",
        "human": "உங்கள் கோரிக்கை எங்கள் செயல்பாட்டுக் குழுவிற்கு அனுப்பப்படுகிறது.",
        "yes_no": "உறுதிப்படுத்த YES அல்லது ரத்து செய்ய NO என பதிலளிக்கவும்."
    }
}


class RescueAgent:

    def detect_language(self, text: str, fallback: str = "en"):
        if re.search(r"[\u0B80-\u0BFF]", text):
            return "ta"

        if re.search(r"[\u0900-\u097F]", text):
            return "hi"

        if re.search(
            r"\b(haan|nahi|ghar|kal|parso|theek|bhai|karna)\b",
            text,
            re.I
        ):
            return "hinglish"

        return fallback if fallback in MESSAGES else "en"

    def today(self):
        return datetime.now(IST).date()

    def start(self, shipment: dict):
        lang = (
            (shipment.get("customer") or {})
            .get("preferred_language") or "en"
        )

        lang = {
            "hindi": "hi",
            "tamil": "ta",
            "english": "en"
        }.get(lang.lower(), lang)

        if lang not in MESSAGES:
            lang = "en"

        return lang, MESSAGES[lang]["open"]

    def parse_date(self, text: str):
        text = text.casefold().strip()
        today = self.today()

        if any(x in text for x in [
            "today", "aaj", "आज", "இன்று"
        ]):
            return today

        if any(x in text for x in [
            "tomorrow", "kal", "कल", "நாளை"
        ]):
            return today + timedelta(days=1)

        if any(x in text for x in [
            "day after tomorrow", "parso", "परसों"
        ]):
            return today + timedelta(days=2)

        match = re.search(
            r"\b(\d{4})-(\d{2})-(\d{2})\b",
            text
        )

        if match:
            try:
                return date(
                    int(match.group(1)),
                    int(match.group(2)),
                    int(match.group(3))
                )
            except ValueError:
                return None

        match = re.search(
            r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b",
            text
        )

        if match:
            try:
                return date(
                    int(match.group(3)),
                    int(match.group(2)),
                    int(match.group(1))
                )
            except ValueError:
                return None

        return None

    def valid_date(self, selected: date):
        today = self.today()

        return (
            today <= selected <= today + timedelta(days=3)
            and selected.weekday() != 6
        )

    def parse_slot(self, text: str):
        text = text.casefold()

        if any(x in text for x in [
            "morning", "subah", "सुबह", "காலை"
        ]):
            return "morning"

        if any(x in text for x in [
            "afternoon", "dopahar", "दोपहर", "மதியம்"
        ]):
            return "afternoon"

        if any(x in text for x in [
            "evening", "shaam", "शाम", "மாலை"
        ]):
            return "evening"

        return None

    def parse_address(self, text: str):
        """
        Expected format:
        house number and street, landmark, city, 6-digit pincode

        Example:
        Flat 202, Near City Mall, Mumbai, 400013
        """
        parts = [part.strip() for part in text.split(",")]

        # Require exactly four non-empty comma-separated fields.
        if len(parts) != 4:
            return None

        line1, landmark, city, pincode = parts

        if not all((line1, landmark, city, pincode)):
            return None

        # Accept only a six-digit Indian pincode.
        if not re.fullmatch(r"\d{6}", pincode):
            return None

        return {
            "line1": line1,
            "landmark": landmark,
            "city": city,
            "pincode": pincode
        }
    def is_rto_intent(self, text: str):
        low = text.casefold().strip()

        phrases = [
            "never ordered",
            "not ordered",
            "didn't order",
            "did not order",
            "not mine",
            "i refuse",
            "don't want",
            "do not want",
            "dont want",
            "return it",
            "return this",
            "return the order",
            "return my order",
            "return to seller",
            "return it to seller",
            "return to origin",
            "send it back",
            "send back",
            "send this back",
            "initiate rto",
            "request rto",
            "rto",
            "cancel this order",
            "cancel my order",
            "no longer want",
            "not needed",
            "don't need",
            "do not need",
            "order wapas",
            "mujhe order nahi chahiye",
            "ऑर्डर वापस",
            "मुझे ऑर्डर नहीं चाहिए",
            "वापस भेज दो",
            "திருப்பி அனுப்ப",
            "வேண்டாம் இந்த ஆர்டர்"
        ]

        return any(phrase in low for phrase in phrases)
      

    def reply(self, text: str, lang: str, state=None):
        state = state or {}

        lang = self.detect_language(text, lang)
        m = MESSAGES[lang]

        low = text.casefold().strip()

        # STOP must always take priority.
        if is_stop(text):
            return {
                "action": "opt_out",
                "reply": m["stop"],
                "data": {},
                "state": {}
            }

        # Abusive messages.
        if is_abusive(text):
            return {
                "action": "close",
                "reply": m["closed"],
                "data": {},
                "state": {}
            }

        stage = state.get("stage")

        # Explicit confirmation.
        if stage == "confirm":

            yes = low in {
                "yes", "y", "yes please", "confirm",
                "confirmed", "haan", "ha", "ji",
                "हाँ", "हां", "சரி", "ஆம்"
            }

            no = low in {
                "no", "n", "no thanks", "cancel",
                "nahi", "nahin", "नहीं", "न",
                "வேண்டாம்"
            }

            if yes:
                pending = state.get("pending_action")

                if not pending:
                    return {
                        "action": "clarify",
                        "reply": m["clarify"],
                        "data": {},
                        "state": {}
                    }

                return {
                    "action": "execute",
                    "reply": m["confirmed"],
                    "data": pending,
                    "state": {}
                }

            if no:
                return {
                    "action": "cancel",
                    "reply": m["cancelled"],
                    "data": {},
                    "state": {}
                }

            return {
                "action": "clarify",
                "reply": m["yes_no"],
                "data": {},
                "state": state
            }

        # Address collection.
        if stage == "address":

            address = self.parse_address(text)

            if not address:
                return {
                    "action": "clarify",
                    "reply": m["address_invalid"],
                    "data": {},
                    "state": state
                }

            pending = {
                "action": "address_update",
                "payload": address
            }

            return {
                "action": "pending",
                "reply": m["confirm_action"].format(
                    action="address correction"
                ),
                "data": {},
                "state": {
                    "stage": "confirm",
                    "pending_action": pending
                }
            }

        # Delivery slot collection.
        if stage == "slot":

            selected_date = self.parse_date(text)
            slot = self.parse_slot(text)

            if selected_date is None:
                return {
                    "action": "clarify",
                    "reply": m["slot"],
                    "data": {},
                    "state": state
                }

            if not self.valid_date(selected_date):
                return {
                    "action": "clarify",
                    "reply": m["invalid_date"],
                    "data": {},
                    "state": state
                }

            if not slot:
                return {
                    "action": "clarify",
                    "reply": m["invalid_slot"],
                    "data": {},
                    "state": state
                }

            pending = {
                "action": "reattempt",
                "payload": {
                    "date": selected_date.isoformat(),
                    "slot": slot,
                    "note": "Customer confirmed delivery preference"
                }
            }

            return {
                "action": "pending",
                "reply": m["confirm_slot"].format(
                    date=selected_date.isoformat(),
                    slot=slot
                ),
                "data": {},
                "state": {
                    "stage": "confirm",
                    "pending_action": pending
                }
            }

        # --------------------------------------------------
        # RTO INTENT DETECTION
        # --------------------------------------------------

        if self.is_rto_intent(text):

            return {
                "action": "pending",
                "reply": m["confirm_action"].format(
                    action="return to origin (RTO)"
                ),
                "data": {},
                "state": {
                    "stage": "confirm",
                    "pending_action": {
                        "action": "rto",
                        "payload": {
                            "reason": "customer_requested_return"
                        }
                    }
                }
            }

        # --------------------------------------------------
        # PREPAID INTENT
        # --------------------------------------------------

        if any(x in low for x in [
            "prepaid", "online", "upi",
            "pay online", "ऑनलाइन", "முன்பணம்"
        ]):

            return {
                "action": "pending",
                "reply": m["confirm_action"].format(
                    action="switch payment mode to prepaid"
                ),
                "data": {},
                "state": {
                    "stage": "confirm",
                    "pending_action": {
                        "action": "prepaid",
                        "payload": {
                            "mode": "prepaid"
                        }
                    }
                }
            }

        # --------------------------------------------------
        # ADDRESS INTENT
        # --------------------------------------------------

        if any(x in low for x in [
            "address", "wrong address",
            "change address", "पता", "முகவரி"
        ]):

            return {
                "action": "clarify",
                "reply": m["address"],
                "data": {},
                "state": {
                    "stage": "address"
                }
            }

        # --------------------------------------------------
        # REATTEMPT INTENT
        # --------------------------------------------------

        if any(x in low for x in [
            "reschedule", "reattempt", "another delivery",
            "delivery tomorrow", "tomorrow",
            "schedule", "redeliver", "कल", "மீண்டும்"
        ]):

            selected_date = self.parse_date(text)
            slot = self.parse_slot(text)

            if selected_date is None or slot is None:
                return {
                    "action": "clarify",
                    "reply": m["slot"],
                    "data": {},
                    "state": {
                        "stage": "slot"
                    }
                }

            if not self.valid_date(selected_date):
                return {
                    "action": "clarify",
                    "reply": m["invalid_date"],
                    "data": {},
                    "state": {
                        "stage": "slot"
                    }
                }

            pending = {
                "action": "reattempt",
                "payload": {
                    "date": selected_date.isoformat(),
                    "slot": slot,
                    "note": "Customer confirmed delivery preference"
                }
            }

            return {
                "action": "pending",
                "reply": m["confirm_slot"].format(
                    date=selected_date.isoformat(),
                    slot=slot
                ),
                "data": {},
                "state": {
                    "stage": "confirm",
                    "pending_action": pending
                }
            }

        # Unknown intent.
        return {
            "action": "clarify",
            "reply": m["clarify"],
            "data": {},
            "state": {}
        }