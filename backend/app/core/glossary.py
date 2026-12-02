"""
Centralized multilingual terminology glossary for Saral.

Protects critical educational / eligibility terminology (especially the
postgraduate-vs-undergraduate distinction) across all 12 supported languages.

Each language maps a concept key to a list of acceptable surface forms. The
forms are used to (a) detect a concept in the source, (b) restore a protected
placeholder with the correct target-language term, and (c) validate that the
translation kept the right term.

Verification status:
    Only English is marked ``verified`` (it is the source language and the
    terms are unambiguous). Every other language entry is ``unverified`` and
    MUST be reviewed by a qualified language reviewer before the glossary is
    treated as authoritative. Keyword matching is not a substitute for native
    semantic review.
"""

from typing import Dict, List

# Concept keys -----------------------------------------------------------------
PG_DEGREE = "PG_DEGREE"
UG_DEGREE = "UG_DEGREE"
FIRST_PG_DEGREE = "FIRST_PG_DEGREE"
PG_PROGRAMME = "PG_PROGRAMME"
RECOGNIZED_PG_PROGRAMME = "RECOGNIZED_PG_PROGRAMME"
ELIGIBLE = "ELIGIBLE"
NOT_ELIGIBLE = "NOT_ELIGIBLE"
REGULAR = "REGULAR"
FULL_TIME = "FULL_TIME"
OPEN = "OPEN"
DISTANCE = "DISTANCE"
CORRESPONDENCE = "CORRESPONDENCE"
PRIVATE = "PRIVATE"
PART_TIME = "PART_TIME"
INTEGRATED = "INTEGRATED"
PG_COMPONENT = "PG_COMPONENT"
UGC = "UGC"
SPECIFICATION = "SPECIFICATION"
NOTIFICATION_2014 = "NOTIFICATION_2014"

# Languages whose entries have been reviewed by a qualified reviewer.
VERIFIED_LANGUAGES = {"en"}

# The five study modes that must remain excluded when the source excludes them.
EXCLUDED_MODE_KEYS = [OPEN, DISTANCE, CORRESPONDENCE, PRIVATE, PART_TIME]

# Concept keys whose surface forms are protected with placeholders during
# translation. These are the terms most often corrupted by NLLB (PG/UG).
PROTECT_KEYS = [PG_DEGREE, UG_DEGREE, FIRST_PG_DEGREE, PG_PROGRAMME,
                RECOGNIZED_PG_PROGRAMME, PG_COMPONENT]

# Concept keys that count as "postgraduate" / "undergraduate" for the
# PG-vs-UG distinction.
PG_KEYS = [PG_DEGREE, FIRST_PG_DEGREE, PG_PROGRAMME, RECOGNIZED_PG_PROGRAMME,
           PG_COMPONENT]
UG_KEYS = [UG_DEGREE]


GLOSSARY: Dict[str, Dict[str, List[str]]] = {
    "en": {
        PG_DEGREE: ["postgraduate degree", "post-graduate degree", "post graduate degree"],
        UG_DEGREE: ["undergraduate degree", "bachelor's degree", "bachelor degree", "undergraduate"],
        FIRST_PG_DEGREE: ["first postgraduate degree", "first post-graduate degree"],
        PG_PROGRAMME: ["postgraduate programme", "postgraduate program", "post-graduate programme"],
        RECOGNIZED_PG_PROGRAMME: ["recognised postgraduate programme", "recognized postgraduate programme"],
        ELIGIBLE: ["eligible"],
        NOT_ELIGIBLE: ["not eligible", "ineligible"],
        REGULAR: ["regular"],
        FULL_TIME: ["full-time", "full time"],
        OPEN: ["open", "online"],
        DISTANCE: ["distance"],
        CORRESPONDENCE: ["correspondence", "mail"],
        PRIVATE: ["private", "privately"],
        PART_TIME: ["part-time", "part time"],
        INTEGRATED: ["integrated"],
        PG_COMPONENT: ["postgraduate component", "post-graduate component"],
        UGC: ["UGC", "University Grants Commission"],
        SPECIFICATION: ["Specification of Degrees"],
        NOTIFICATION_2014: ["2014"],
    },
    "hi": {
        PG_DEGREE: ["स्नातकोत्तर डिग्री", "स्नातकोत्तर डिगरी", "स्नातकोत्तर"],
        UG_DEGREE: ["स्नातक डिग्री", "स्नातक की डिग्री", "स्नातक"],
        FIRST_PG_DEGREE: ["प्रथम स्नातकोत्तर डिग्री"],
        PG_PROGRAMME: ["स्नातकोत्तर डिग्री कार्यक्रम", "स्नातकोत्तर कार्यक्रम", "स्नातकोत्तर पाठ्यक्रम"],
        RECOGNIZED_PG_PROGRAMME: ["मान्यता प्राप्त स्नातकोत्तर डिग्री कार्यक्रम"],
        ELIGIBLE: ["पात्र"],
        NOT_ELIGIBLE: ["पात्र नहीं", "अपात्र", "योग्य नहीं"],
        REGULAR: ["नियमित", "सामान्य"],
        FULL_TIME: ["पूर्णकालिक", "पूर्ण समय", "full-time", "full time"],
        OPEN: ["खुले", "खुली", "खुला", "open", "ऑनलाइन"],
        DISTANCE: ["दूरी", "दूरस्थ", "distance"],
        CORRESPONDENCE: ["पत्राचार", "correspondence", "मेल"],
        PRIVATE: ["निजी", "प्राइवेट", "private"],
        PART_TIME: ["अंशकालिक", "पार्ट टाइम", "पार्ट-टाइम", "part-time", "part time"],
        INTEGRATED: ["एकीकृत"],
        PG_COMPONENT: ["स्नातकोत्तर घटक"],
        UGC: ["यूजीसी", "विश्वविद्यालय अनुदान आयोग", "यू.जी.सी.", "यू जी सी", "UGC"],
        SPECIFICATION: ["डिग्री अधिसूचना", "डिग्री विनिर्देश"],
        NOTIFICATION_2014: ["2014"],
    },
    "mr": {
        PG_DEGREE: ["पदव्युत्तर पदवी"],
        UG_DEGREE: ["पदव्यपूर्व पदवी", "पदवी"],
        FIRST_PG_DEGREE: ["पहिली पदव्युत्तर पदवी"],
        PG_PROGRAMME: ["पदव्युत्तर अभ्यासक्रम"],
        RECOGNIZED_PG_PROGRAMME: ["मान्यताप्राप्त पदव्युत्तर पदवी अभ्यासक्रम"],
        ELIGIBLE: ["पात्र"],
        NOT_ELIGIBLE: ["पात्र नाहीत", "अपात्र"],
        REGULAR: ["नियमित"],
        FULL_TIME: ["पूर्णवेळ", "full-time", "full time"],
        OPEN: ["खुले", "open"],
        DISTANCE: ["अंतर", "दूरस्थ", "distance"],
        CORRESPONDENCE: ["पत्राचार", "correspondence"],
        PRIVATE: ["खासगी", "खाजगी", "private"],
        PART_TIME: ["अर्धवेळ", "part-time", "part time"],
        INTEGRATED: ["एकात्मिक"],
        PG_COMPONENT: ["पदव्युत्तर घटक"],
        UGC: ["यूजीसी", "UGC"],
        SPECIFICATION: ["स्पेसिफिकेशन ऑफ डिग्री", "अभ्यासक्रमांची संज्ञा"],
        NOTIFICATION_2014: ["2014"],
    },
    "bn": {
        PG_DEGREE: ["স্নাতকোত্তর ডিগ্রী", "স্নাতকোত্তর ডিগ্রি"],
        UG_DEGREE: ["স্নাতক ডিগ্রী", "স্নাতক ডিগ্রি", "স্নাতক"],
        FIRST_PG_DEGREE: ["প্রথম স্নাতকোত্তর ডিগ্রী"],
        PG_PROGRAMME: ["স্নাতকোত্তর ডিগ্রি প্রোগ্রাম"],
        RECOGNIZED_PG_PROGRAMME: ["স্বীকৃত স্নাতকোত্তর ডিগ্রি প্রোগ্রাম"],
        ELIGIBLE: ["যোগ্য"],
        NOT_ELIGIBLE: ["যোগ্য নয়", "যোগ্য নন"],
        REGULAR: ["নিয়মিত"],
        FULL_TIME: ["পূর্ণকালীন", "full-time", "full time"],
        OPEN: ["খোলা", "open", "অনলাইন"],
        DISTANCE: ["দূরত্ব", "দূরবর্তী", "distance"],
        CORRESPONDENCE: ["চিঠিপত্র", "correspondence", "মেইল"],
        PRIVATE: ["ব্যক্তিগত", "private"],
        PART_TIME: ["আংশিককালীন", "পার্ট টাইম", "part-time", "part time"],
        INTEGRATED: ["সমন্বিত"],
        PG_COMPONENT: ["স্নাতকোত্তর অংশ"],
        UGC: ["ইউজিসি", "UGC"],
        SPECIFICATION: ["ডিগ্রি বিজ্ঞপ্তি"],
        NOTIFICATION_2014: ["২০১৪", "2014"],
    },
    "gu": {
        PG_DEGREE: ["અનુસ્નાતક ડિગ્રી", "પોસ્ટ ગ્રેજ્યુએટ ડિગ્રી"],
        UG_DEGREE: ["સ્નાતક ડિગ્રી", "ગ્રેજ્યુએટ ડિગ્રી", "સ્નાતક"],
        FIRST_PG_DEGREE: ["પ્રથમ અનુસ્નાતક ડિગ્રી"],
        PG_PROGRAMME: ["અનુસ્નાતક ડિગ્રી પ્રોગ્રામ"],
        RECOGNIZED_PG_PROGRAMME: ["માન્યતા પ્રાપ્ત અનુસ્નાતક ડિગ્રી પ્રોગ્રામ્સ"],
        ELIGIBLE: ["પાત્ર"],
        NOT_ELIGIBLE: ["પાત્ર નથી"],
        REGULAR: ["નિયમિત"],
        FULL_TIME: ["પૂર્ણ-સમય", "full-time", "full time"],
        OPEN: ["ખુલ્લા", "open", "ઑનલાઇન"],
        DISTANCE: ["અંતર", "distance"],
        CORRESPONDENCE: ["પત્રવ્યવહાર", "correspondence", "મેઇલ"],
        PRIVATE: ["ખાનગી", "private"],
        PART_TIME: ["પાર્ટ-ટાઇમ", "પાર્ટ ટાઇમ", "part-time", "part time"],
        INTEGRATED: ["સંકલિત"],
        PG_COMPONENT: ["અનુસ્નાતક ઘટક"],
        UGC: ["યુજીસી", "UGC"],
        SPECIFICATION: ["સ્પષ્ટીકરણ ઓફ ડિગ્રી"],
        NOTIFICATION_2014: ["2014"],
    },
    "pa": {
        PG_DEGREE: [
            "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ", "ਪੋਸਟਗ੍ਰੈਜੁਏਟ ਦੀ ਡਿਗਰੀ",
            "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਦੀ ਡਿਗਰੀ", "ਪੋਸਟਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ",
            "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ", "ਪੋਸਟ ਗ੍ਰੈਜੁਏਟ ਡਿਗਰੀ",
            "ਪੀ.ਜੀ. ਡਿਗਰੀ", "ਪੀਜੀ ਡਿਗਰੀ", "ਪੀ ਜੀ ਡਿਗਰੀ",
        ],
        UG_DEGREE: [
            "ਅੰਡਰ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ", "ਬੈਚਲਰ ਡਿਗਰੀ",
            "ਅੰਡਰ ਗ੍ਰੈਜੁਏਟ ਡਿਗਰੀ", "ਅੰਡਰਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ",
            "ਯੂ.ਜੀ. ਡਿਗਰੀ", "ਯੂਜੀ ਡਿਗਰੀ", "ਯੂ ਜੀ ਡਿਗਰੀ",
        ],
        FIRST_PG_DEGREE: [
            "ਪਹਿਲੇ ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ", "ਪਹਿਲੀ ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ",
        ],
        PG_PROGRAMME: [
            "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ ਪ੍ਰੋਗਰਾਮ", "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਪ੍ਰੋਗਰਾਮ",
            "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਕੋਰਸ", "ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਦਾ ਕੋਰਸ",
        ],
        RECOGNIZED_PG_PROGRAMME: [
            "ਮਾਨਤਾ ਪ੍ਰਾਪਤ ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਡਿਗਰੀ ਪ੍ਰੋਗਰਾਮਾਂ",
            "ਮਾਨਤਾ ਪ੍ਰਾਪਤ ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਪ੍ਰੋਗਰਾਮ",
        ],
        ELIGIBLE: ["ਯੋਗ"],
        NOT_ELIGIBLE: ["ਯੋਗ ਨਹੀਂ"],
        REGULAR: ["ਨਿਯਮਤ"],
        FULL_TIME: ["ਪੂਰੇ ਸਮੇਂ", "full-time", "full time"],
        OPEN: ["ਖੁੱਲ੍ਹੇ", "open", "ਆਨਲਾਈਨ"],
        DISTANCE: ["ਦੂਰੀ", "ਡਿਸਟੈਂਸ", "distance"],
        CORRESPONDENCE: ["ਪੱਤਰ ਵਿਹਾਰ", "correspondence", "ਮੇਲ"],
        PRIVATE: ["ਪ੍ਰਾਈਵੇਟ", "private"],
        PART_TIME: ["ਪਾਰਟ-ਟਾਈਮ", "ਪਾਰਟ ਟਾਈਮ", "part-time", "part time"],
        INTEGRATED: ["ਏਕੀਕ੍ਰਿਤ"],
        PG_COMPONENT: ["ਪੋਸਟ ਗ੍ਰੈਜੂਏਟ ਹਿੱਸਾ"],
        UGC: ["ਯੂਜੀਸੀ", "UGC"],
        SPECIFICATION: ["ਡਿਗਰੀਆਂ ਦੀ ਸੂਚਨਾ"],
        NOTIFICATION_2014: ["2014"],
    },
    "or": {
        PG_DEGREE: ["ସ୍ନାତକୋତ୍ତର ଡିଗ୍ରୀ"],
        UG_DEGREE: ["ସ୍ନାତକ ଡିଗ୍ରୀ", "ସ୍ନାତକ"],
        FIRST_PG_DEGREE: ["ପ୍ରଥମ ସ୍ନାତକୋତ୍ତର ଡିଗ୍ରୀ"],
        PG_PROGRAMME: ["ସ୍ନାତକୋତ୍ତର ପାଠ୍ୟକ୍ରମ"],
        RECOGNIZED_PG_PROGRAMME: ["ମାନ୍ୟତାପ୍ରାପ୍ତ ସ୍ନାତକୋତ୍ତର ପାଠ୍ୟକ୍ରମ"],
        ELIGIBLE: ["ଯୋଗ୍ୟ"],
        NOT_ELIGIBLE: ["ଯୋଗ୍ୟ ନୁହଁନ୍ତି"],
        REGULAR: ["ନିୟମିତ"],
        FULL_TIME: ["ପୂର୍ଣ୍ଣକାଳୀନ", "full-time", "full time"],
        OPEN: ["ଖୋଲା", "open", "ଅନଲାଇନ୍"],
        DISTANCE: ["ଦୂରତା", "ଦୂର", "distance"],
        CORRESPONDENCE: ["ଚିଠି ଲେଖା", "correspondence", "ମେଲ୍"],
        PRIVATE: ["ଘରୋଇ", "ବ୍ୟକ୍ତିଗତ", "private"],
        PART_TIME: ["ପାର୍ଟ-ଟାଇମ୍", "ପାର୍ଟ ଟାଇମ", "part-time", "part time"],
        INTEGRATED: ["ସମନ୍ୱିତ"],
        PG_COMPONENT: ["ସ୍ନାତକୋତ୍ତର ଉପାଦାନ"],
        UGC: ["ୟୁଜିସି", "UGC"],
        SPECIFICATION: ["ଡିଗ୍ରୀ ବିଜ୍ଞାପ୍ତି"],
        NOTIFICATION_2014: ["୨୦୧୪", "2014"],
    },
    "ta": {
        PG_DEGREE: ["முதுகலை பட்டம்"],
        UG_DEGREE: ["முதுநிலை பட்டம்", "இளங்கலை பட்டம்"],
        FIRST_PG_DEGREE: ["முதல் முதுகலை பட்டம்"],
        PG_PROGRAMME: ["முதுகலை பட்டப்படிப்பு"],
        RECOGNIZED_PG_PROGRAMME: ["அங்கீகரிக்கப்பட்ட முதுகலை பட்டப்படிப்புகள்"],
        ELIGIBLE: ["தகுதியுடையவர்கள்", "தகுதியுடைய"],
        NOT_ELIGIBLE: ["தகுதியற்றவர்கள்"],
        REGULAR: ["நிரந்தர"],
        FULL_TIME: ["முழுநேர", "full-time", "full time"],
        OPEN: ["திறந்த", "open", "ஆன்லைன்"],
        DISTANCE: ["தூர", "தொலைநிலை", "distance"],
        CORRESPONDENCE: ["கடித", "correspondence", "மேல்"],
        PRIVATE: ["தனியார்", "private", "தனியுரிமை"],
        PART_TIME: ["பகுதிநேர", "பார்ட் டைம்", "part-time", "part time"],
        INTEGRATED: ["ஒருங்கிணைந்த"],
        PG_COMPONENT: ["முதுகலைப் பிரிவு"],
        UGC: ["UGC"],
        SPECIFICATION: ["பட்டப்படிப்பு அறிவிப்பு"],
        NOTIFICATION_2014: ["2014"],
    },
    "te": {
        PG_DEGREE: ["పోస్ట్ గ్రాడ్యుయేట్ డిగ్రీ"],
        UG_DEGREE: ["అండర్ గ్రాడ్యుయేట్ డిగ్రీ", "బ్యాచలర్ డిగ్రీ"],
        FIRST_PG_DEGREE: ["మొదటి పోస్ట్ గ్రాడ్యుయేట్ డిగ్రీ"],
        PG_PROGRAMME: ["పోస్ట్ గ్రాడ్యుయేట్ డిగ్రీ ప్రోగ్రామ్"],
        RECOGNIZED_PG_PROGRAMME: ["గుర్తింపు పొందిన పోస్ట్ గ్రాడ్యుయేట్ ప్రోగ్రామ్"],
        ELIGIBLE: ["అర్హులు", "అర్హత"],
        NOT_ELIGIBLE: ["అర్హులు కాదు"],
        REGULAR: ["సాధారణ"],
        FULL_TIME: ["పూర్తి సమయం", "full-time", "full time"],
        OPEN: ["బహిరంగ", "open", "ఆన్లైన్"],
        DISTANCE: ["దూర", "distance"],
        CORRESPONDENCE: ["అక్షరాలా", "correspondence", "మెయిల్"],
        PRIVATE: ["ప్రైవేట్", "private"],
        PART_TIME: ["పార్ట్ టైమ్", "part-time", "part time"],
        INTEGRATED: ["ఇంటిగ్రేటెడ్"],
        PG_COMPONENT: ["పోస్ట్ గ్రాడ్యుయేట్ భాగం"],
        UGC: ["యుజిసి", "UGC"],
        SPECIFICATION: ["స్పెసిఫికేషన్ ఆఫ్ డిగ్రీ"],
        NOTIFICATION_2014: ["2014"],
    },
    "kn": {
        PG_DEGREE: ["ಸ್ನಾತಕೋತ್ತರ ಪದವಿ"],
        UG_DEGREE: ["ಸ್ನಾತಕ ಪದವಿ", "ಪದವಿ"],
        FIRST_PG_DEGREE: ["ಮೊದಲ ಸ್ನಾತಕೋತ್ತರ ಪದವಿ"],
        PG_PROGRAMME: ["ಸ್ನಾತಕೋತ್ತರ ಪದವಿ ಕಾರ್ಯಕ್ರಮ"],
        RECOGNIZED_PG_PROGRAMME: ["ಮಾನ್ಯತೆ ಪಡೆದ ಸ್ನಾತಕೋತ್ತರ ಪದವಿ ಕಾರ್ಯಕ್ರಮ"],
        ELIGIBLE: ["ಅರ್ಹ"],
        NOT_ELIGIBLE: ["ಅರ್ಹರಲ್ಲ", "ಅರ್ಹರಾಗಿರುವುದಿಲ್ಲ"],
        REGULAR: ["ನಿಯಮಿತ"],
        FULL_TIME: ["ಪೂರ್ಣಾವಧಿ", "ಪೂರ್ಣ ಸಮಯ", "full-time", "full time"],
        OPEN: ["ತೆರೆದ", "open", "ಆನ್ಲೈನ್"],
        DISTANCE: ["ದೂರ", "distance"],
        CORRESPONDENCE: ["ಪತ್ರವ್ಯವಹಾರ", "correspondence", "ಮೇಲ್"],
        PRIVATE: ["ಖಾಸಗಿ", "private"],
        PART_TIME: ["ಅರೆಕಾಲಿಕ", "ಪಾರ್ಟ್ ಟೈಮ್", "ಪಾರ್ಟ್-ಟೈಮ್", "part-time", "part time"],
        INTEGRATED: ["ಸಮಗ್ರ"],
        PG_COMPONENT: ["ಸ್ನಾತಕೋತ್ತರ ಘಟಕ"],
        UGC: ["ಯುಜಿಸಿ", "UGC"],
        SPECIFICATION: ["ಡಿಗ್ರಿಗಳ ಸೂಚನೆ"],
        NOTIFICATION_2014: ["2014"],
    },
    "ml": {
        PG_DEGREE: ["ബിരുദാനന്തര ബിരുദം"],
        UG_DEGREE: ["ബിരുദം"],
        FIRST_PG_DEGREE: ["ആദ്യ ബിരുദാനന്തര ബിരുദം"],
        PG_PROGRAMME: ["ബിരുദാനന്തര ബിരുദ പരിപാടി"],
        RECOGNIZED_PG_PROGRAMME: ["അംഗീകൃത ബിരുദാനന്തര ബിരുദ പരിപാടികള്"],
        ELIGIBLE: ["യോഗ്യ"],
        NOT_ELIGIBLE: ["യോഗ്യതയില്ല"],
        REGULAR: ["സ്ഥിരം"],
        FULL_TIME: ["മुऴുവൻ സമയ", "full-time", "full time"],
        OPEN: ["തുറന്ന", "open", "ഓൺലൈൻ"],
        DISTANCE: ["അകലെ", "വിദൂര", "distance"],
        CORRESPONDENCE: ["കത്തിടപാടുകൾ", "correspondence", "മെയിൽ"],
        PRIVATE: ["സ്വകാര്യ", "private"],
        PART_TIME: ["പാർട്ട് ടൈം", "part-time", "part time"],
        INTEGRATED: ["സംയോജിത"],
        PG_COMPONENT: ["ബിരുദാനന്തര ഘടകം"],
        UGC: ["യുജിസി", "UGC"],
        SPECIFICATION: ["സ്പെസിഫിക്കേഷൻ ഓഫ് ഡിഗ്രി"],
        NOTIFICATION_2014: ["2014"],
    },
    "ur": {
        PG_DEGREE: ["پوسٹ گریجویٹ ڈگری", "پوسٹ گریجویشن ڈگری"],
        UG_DEGREE: ["انڈر گریجویٹ ڈگری", "بیچلر ڈگری"],
        FIRST_PG_DEGREE: ["پہلی پوسٹ گریجویٹ ڈگری"],
        PG_PROGRAMME: ["پوسٹ گریجویٹ ڈگری پروگرام"],
        RECOGNIZED_PG_PROGRAMME: ["تسلیم شدہ پوسٹ گریجویٹ ڈگری پروگرام"],
        ELIGIBLE: ["اہل"],
        NOT_ELIGIBLE: ["اہل نہیں"],
        REGULAR: ["باقاعدہ"],
        FULL_TIME: ["کل وقتی"],
        OPEN: ["کھلی", "آن لائن"],
        DISTANCE: ["فاصلہ", "دور دراز"],
        CORRESPONDENCE: ["خط و کتابت", "میل"],
        PRIVATE: ["نجی", "ذاتی"],
        PART_TIME: ["پارٹ ٹائم"],
        INTEGRATED: ["انٹیگریٹڈ"],
        PG_COMPONENT: ["پوسٹ گریجویٹ اجزاء"],
        UGC: ["یو جی سی", "جی سی"],
        SPECIFICATION: ["ڈگری نوٹیفکیشن"],
        NOTIFICATION_2014: ["2014"],
    },
}


def get_variants(lang: str, key: str) -> List[str]:
    """Return the surface forms for a concept in a language (empty if unknown)."""
    return GLOSSARY.get(lang, {}).get(key, [])


def is_verified(lang: str) -> bool:
    """True only for languages reviewed by a qualified language reviewer."""
    return lang in VERIFIED_LANGUAGES


def unverified_languages() -> List[str]:
    """Languages whose glossary entries still need qualified review."""
    return sorted(code for code in GLOSSARY if code not in VERIFIED_LANGUAGES)


def has_all_languages() -> bool:
    """True when the glossary covers all 12 supported languages."""
    from app.core.languages import SUPPORTED_LANGUAGES
    return all(lang["code"] in GLOSSARY for lang in SUPPORTED_LANGUAGES)