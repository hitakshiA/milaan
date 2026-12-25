"""The words of this trade in the other languages of India. English, Hindi and Marathi are in glossary.py.

A question in Tamil or Punjabi must find a line in an English agreement. So each known word is given its plain English word, and the question is then handled as if it had been asked in English.
These languages hang their endings on the word (தரை, தரையின்), so a known word also counts when only an ending follows it.
"""
from __future__ import annotations
import re, unicodedata
from .glossary import DIGITS, ONE, SUFFIX

WORDS = {
    "Bengali": "rate:দর রেট মূল্য দাম হার|quantity:পরিমাণ|amount:টাকা অর্থ রাশি|total:মোট সর্বমোট|date:তারিখ কবে|weight:ওজন|length:দৈর্ঘ্য|breadth:প্রস্থ চওড়া|depth:গভীরতা উচ্চতা|number:নম্বর সংখ্যা|cement:সিমেন্ট|concrete:কংক্রিট|steel:ইস্পাত স্টিল রড|tile:টাইলস টাইল|floor:মেঝে ফ্লোরিং|paint:রং রঙ পেইন্ট|window:জানালা|door:দরজা|bricks:ইট|sand:বালি|plaster:প্লাস্টার|pipe:পাইপ|road:রাস্তা সড়ক|wall:দেওয়াল দেয়াল|roof:ছাদ|excavation:খনন|water:জল পানি|drain:নর্দমা ড্রেন|glass:কাচ কাঁচ|wood:কাঠ|bill:বিল|invoice:চালান ইনভয়েস|receipt:রসিদ|agreement:চুক্তি|contractor:ঠিকাদার|work:কাজ|item:আইটেম দফা|paid:প্রদেয় পরিশোধ|tax:ট্যাক্স|deposit:জামানত|name:নাম|page:পাতা পৃষ্ঠা|test:পরীক্ষা|report:প্রতিবেদন রিপোর্ট|book:মাপবই পুস্তক|lorry:ট্রাক লরি|freight:ভাড়া|insurance:বীমা|diesel:ডিজেল|measured:মাপা মাপ|highest:সর্বোচ্চ|lowest:সর্বনিম্ন|average:গড়|who:কে কার|how much:কত কতটা|how many:কতগুলি কতগুলো কয়টি কয়টা",
    "Assamese": "rate:দৰ ৰেট|quantity:পৰিমাণ|amount:টকা ধন|total:মুঠ|date:তাৰিখ কেতিয়া|depth:গভীৰতা|length:দৈৰ্ঘ্য|breadth:প্ৰস্থ|number:নম্বৰ|cement:চিমেণ্ট|concrete:কংক্ৰিট|steel:তীখা ষ্টীল|tile:টাইলছ|floor:মজিয়া|paint:ৰং|window:খিৰিকী|door:দুৱাৰ|bricks:ইটা|plaster:প্লাষ্টাৰ|road:ৰাস্তা|wall:দেৱাল বেৰ|water:পানী|glass:আইনা|receipt:ৰচিদ|contractor:ঠিকাদাৰ|work:কাম|paid:পৰিশোধ|test:পৰীক্ষা|report:প্ৰতিবেদন|lorry:ট্ৰাক|diesel:ডিজেল|measured:জোখা|highest:সৰ্বোচ্চ|lowest:সৰ্বনিম্ন|average:গড়|how much:কিমান|how many:কেইটা কেইখন",
    "Tamil": "rate:விலை விகிதம் ரேட்|quantity:அளவு|amount:தொகை பணம் ரூபாய்|total:மொத்தம் மொத்த|date:தேதி எப்போது|weight:எடை|length:நீளம்|breadth:அகலம்|depth:ஆழம் உயரம் தடிமன்|number:எண்|cement:சிமெண்ட் சிமென்ட்|concrete:கான்கிரீட்|steel:எஃகு ஸ்டீல் கம்பி|tile:டைல்ஸ் டைல்|floor:தரை தளம்|paint:பெயிண்ட் வண்ணம் பெயிண்டிங்|window:ஜன்னல்|door:கதவு|bricks:செங்கல்|sand:மணல்|plaster:பிளாஸ்டர் பூச்சு|pipe:குழாய் பைப்|road:சாலை|wall:சுவர்|roof:கூரை|excavation:தோண்டுதல் அகழ்வு|water:தண்ணீர் நீர்|drain:வடிகால்|glass:கண்ணாடி|wood:மரம்|bill:பில்|invoice:விலைப்பட்டியல்|receipt:ரசீது|agreement:ஒப்பந்தம்|contractor:ஒப்பந்ததாரர் ஒப்பந்தக்காரர்|work:வேலை பணி|item:உருப்படி|paid:செலுத்த|tax:வரி|deposit:வைப்புத்தொகை|name:பெயர்|page:பக்கம்|test:சோதனை பரிசோதனை|report:அறிக்கை|book:புத்தகம்|lorry:லாரி|freight:சரக்கு|insurance:காப்பீடு|diesel:டீசல்|measured:அளக்கப்பட்ட அளக்கப்பட்டது அளந்த|highest:அதிகபட்ச|lowest:குறைந்தபட்ச|average:சராசரி|who:யார் யாருடைய|how much:எவ்வளவு|how many:எத்தனை",
    "Telugu": "rate:రేటు ధర|quantity:పరిమాణం|amount:డబ్బు రూపాయలు సొమ్ము|total:మొత్తం|date:తేదీ ఎప్పుడు|weight:బరువు|length:పొడవు|breadth:వెడల్పు|depth:లోతు ఎత్తు మందం|number:సంఖ్య నంబర్|cement:సిమెంట్|concrete:కాంక్రీట్ కాంక్రీటు|steel:ఉక్కు స్టీల్|tile:టైల్స్ టైల్|floor:ఫ్లోరింగ్ నేల|paint:పెయింట్ పెయింటింగ్ రంగు|window:కిటికీ|door:తలుపు|bricks:ఇటుక|sand:ఇసుక|plaster:ప్లాస్టర్ ప్లాస్టరింగ్|pipe:పైపు పైప్|road:రోడ్డు రహదారి|wall:గోడ|roof:పైకప్పు|excavation:తవ్వకం|water:నీరు నీళ్ళు|drain:కాలువ|glass:గాజు|wood:కలప చెక్క|bill:బిల్లు|invoice:ఇన్వాయిస్|receipt:రసీదు|agreement:ఒప్పందం|contractor:కాంట్రాక్టర్ గుత్తేదారు|work:పని|item:అంశం ఐటెం|paid:చెల్లించాల్సిన చెల్లింపు|tax:పన్ను|deposit:డిపాజిట్|name:పేరు|page:పేజీ|test:పరీక్ష|report:నివేదిక రిపోర్ట్|book:పుస్తకం|lorry:లారీ|freight:రవాణా|insurance:బీమా|diesel:డీజిల్|measured:కొలిచిన కొలిచారు కొలత|highest:అత్యధిక గరిష్ట|lowest:అత్యల్ప కనిష్ట|average:సగటు|who:ఎవరు ఎవరి|how much:ఎంత|how many:ఎన్ని",
    "Gujarati": "rate:દર ભાવ રેટ|quantity:જથ્થો માત્રા|amount:રકમ રૂપિયા પૈસા|total:કુલ|date:તારીખ ક્યારે|weight:વજન|length:લંબાઈ|breadth:પહોળાઈ|depth:ઊંડાઈ ઊંચાઈ જાડાઈ|number:નંબર સંખ્યા ક્રમાંક|cement:સિમેન્ટ|concrete:કોંક્રિટ કોંક્રીટ|steel:સ્ટીલ સળિયા|tile:ટાઇલ્સ ટાઇલ ટાઈલ્સ ટાઈલ|floor:ફ્લોરિંગ ફરસ ભોંયતળિયું|paint:રંગ રંગકામ પેઇન્ટ|window:બારી|door:દરવાજો દરવાજા|bricks:ઈંટ|sand:રેતી|plaster:પ્લાસ્ટર|pipe:પાઇપ|road:રસ્તો રોડ|wall:દીવાલ દિવાલ|roof:છત|excavation:ખોદકામ|water:પાણી|drain:ગટર|glass:કાચ|wood:લાકડું|bill:બિલ|invoice:ઇન્વોઇસ ભરતિયું|receipt:રસીદ પાવતી|agreement:કરાર|contractor:કોન્ટ્રાક્ટર ઠેકેદાર|work:કામ|item:આઇટમ બાબત|paid:ચૂકવવાની ચૂકવણી|tax:ટેક્સ|deposit:ડિપોઝિટ|name:નામ|page:પાનું પાના પૃષ્ઠ|test:પરીક્ષણ|report:અહેવાલ રિપોર્ટ|book:પુસ્તક|lorry:ટ્રક|freight:ભાડું નૂર|insurance:વીમો|diesel:ડીઝલ|measured:માપેલ માપ માપવામાં માપ્યું|highest:મહત્તમ|lowest:ન્યૂનતમ|average:સરેરાશ|who:કોણ કોણે કોનું|how much:કેટલો કેટલી કેટલું|how many:કેટલા",
    "Kannada": "rate:ದರ ಬೆಲೆ ರೇಟ್|quantity:ಪ್ರಮಾಣ|amount:ಮೊತ್ತ ಹಣ ರೂಪಾಯಿ|total:ಒಟ್ಟು|date:ದಿನಾಂಕ ಯಾವಾಗ|weight:ತೂಕ|length:ಉದ್ದ|breadth:ಅಗಲ|depth:ಆಳ ಎತ್ತರ ದಪ್ಪ|number:ಸಂಖ್ಯೆ ನಂಬರ್|cement:ಸಿಮೆಂಟ್|concrete:ಕಾಂಕ್ರೀಟ್|steel:ಉಕ್ಕು ಸ್ಟೀಲ್ ಕಬ್ಬಿಣ|tile:ಟೈಲ್ಸ್ ಟೈಲ್|floor:ನೆಲ ನೆಲಹಾಸು|paint:ಬಣ್ಣ ಪೇಂಟ್|window:ಕಿಟಕಿ|door:ಬಾಗಿಲು|bricks:ಇಟ್ಟಿಗೆ|sand:ಮರಳು|plaster:ಪ್ಲಾಸ್ಟರ್|pipe:ಪೈಪ್|road:ರಸ್ತೆ|wall:ಗೋಡೆ|roof:ಛಾವಣಿ|excavation:ಅಗೆತ ಉತ್ಖನನ|water:ನೀರು|drain:ಚರಂಡಿ|glass:ಗಾಜು|wood:ಮರ|bill:ಬಿಲ್ ಬಿಲ್ಲು|invoice:ಸರಕುಪಟ್ಟಿ|receipt:ರಸೀದಿ|agreement:ಒಪ್ಪಂದ|contractor:ಗುತ್ತಿಗೆದಾರ ಕಂಟ್ರಾಕ್ಟರ್|work:ಕೆಲಸ ಕಾಮಗಾರಿ|item:ಐಟಂ ಬಾಬ್ತು|paid:ಪಾವತಿ ಪಾವತಿಸಬೇಕಾದ|tax:ತೆರಿಗೆ|deposit:ಠೇವಣಿ|name:ಹೆಸರು|page:ಪುಟ|test:ಪರೀಕ್ಷೆ|report:ವರದಿ|book:ಪುಸ್ತಕ|lorry:ಲಾರಿ|freight:ಸಾಗಣೆ|insurance:ವಿಮೆ|diesel:ಡೀಸೆಲ್|measured:ಅಳತೆ ಅಳೆದ ಅಳೆಯಲಾಗಿದೆ|highest:ಗರಿಷ್ಠ|lowest:ಕನಿಷ್ಠ|average:ಸರಾಸರಿ|who:ಯಾರು ಯಾರ|how much:ಎಷ್ಟು",
    "Malayalam": "rate:നിരക്ക് വില റേറ്റ്|quantity:അളവ്|amount:തുക രൂപ പണം|total:ആകെ മൊത്തം|date:തീയതി എപ്പോൾ|weight:ഭാരം തൂക്കം|length:നീളം|breadth:വീതി|depth:ആഴം ഉയരം കനം|number:നമ്പർ എണ്ണം|cement:സിമന്റ്|concrete:കോൺക്രീറ്റ്|steel:സ്റ്റീൽ ഉരുക്ക് കമ്പി|tile:ടൈൽസ് ടൈൽ|floor:തറ തറയുടെ തറയിൽ ഫ്ലോറിംഗ്|paint:പെയിന്റ് പെയിന്റിംഗ്|window:ജനൽ ജനാല|door:വാതിൽ|bricks:ഇഷ്ടിക|sand:മണൽ|plaster:പ്ലാസ്റ്റർ പ്ലാസ്റ്ററിംഗ്|pipe:പൈപ്പ്|road:റോഡ്|wall:ചുമർ ഭിത്തി മതിൽ|roof:മേൽക്കൂര|excavation:കുഴിക്കൽ ഖനനം|water:വെള്ളം|drain:ഓട|glass:ഗ്ലാസ് ചില്ല്|wood:മരം തടി|bill:ബിൽ ബില്ല്|invoice:ഇൻവോയ്സ്|receipt:രസീത്|agreement:കരാർ|contractor:കരാറുകാരൻ കരാറുകാര കോൺട്രാക്ടർ|work:ജോലി പണി|item:ഇനം ഐറ്റം|paid:നൽകേണ്ട അടയ്ക്കേണ്ട|tax:നികുതി|deposit:നിക്ഷേപം|name:പേര്|page:പേജ്|test:പരിശോധന ടെസ്റ്റ്|report:റിപ്പോർട്ട്|book:പുസ്തകം|lorry:ലോറി|freight:ചരക്ക്|insurance:ഇൻഷുറൻസ്|diesel:ഡീസൽ|measured:അളന്ന അളന്നത്|highest:പരമാവധി|lowest:കുറഞ്ഞ|average:ശരാശരി|who:ആര് ആരാണ് ആരുടെ|how much:എത്ര എത്രയാണ്",
    "Punjabi": "rate:ਰੇਟ ਦਰ ਭਾਅ ਕੀਮਤ|quantity:ਮਾਤਰਾ|amount:ਰਕਮ ਰੁਪਏ ਪੈਸੇ|total:ਕੁੱਲ ਕੁਲ|date:ਤਾਰੀਖ ਮਿਤੀ ਕਦੋਂ|weight:ਭਾਰ ਵਜ਼ਨ|length:ਲੰਬਾਈ|breadth:ਚੌੜਾਈ|depth:ਡੂੰਘਾਈ ਉਚਾਈ ਮੋਟਾਈ|number:ਨੰਬਰ ਗਿਣਤੀ|cement:ਸੀਮਿੰਟ ਸੀਮੈਂਟ|concrete:ਕੰਕਰੀਟ|steel:ਸਟੀਲ ਸਰੀਆ|tile:ਟਾਈਲਾਂ ਟਾਈਲ ਟਾਇਲ|floor:ਫਰਸ਼|paint:ਰੰਗ ਪੇਂਟ|window:ਖਿੜਕੀ ਖਿੜਕੀਆਂ ਬਾਰੀ|door:ਦਰਵਾਜ਼ਾ ਦਰਵਾਜ਼ੇ ਦਰਵਾਜ਼ਿਆਂ|bricks:ਇੱਟ ਇੱਟਾਂ|sand:ਰੇਤ|plaster:ਪਲਸਤਰ|pipe:ਪਾਈਪ|road:ਸੜਕ|wall:ਕੰਧ ਦੀਵਾਰ|roof:ਛੱਤ|excavation:ਖੁਦਾਈ|water:ਪਾਣੀ|drain:ਨਾਲੀ|glass:ਕੱਚ ਸ਼ੀਸ਼ਾ|wood:ਲੱਕੜ|bill:ਬਿੱਲ|invoice:ਇਨਵੌਇਸ|receipt:ਰਸੀਦ|agreement:ਇਕਰਾਰਨਾਮਾ ਸਮਝੌਤਾ|contractor:ਠੇਕੇਦਾਰ|work:ਕੰਮ|item:ਆਈਟਮ ਮਦ|paid:ਭੁਗਤਾਨ ਅਦਾਇਗੀ|tax:ਟੈਕਸ|deposit:ਜਮ੍ਹਾਂ|name:ਨਾਮ ਨਾਂ|page:ਪੰਨਾ ਸਫ਼ਾ|test:ਟੈਸਟ ਜਾਂਚ|report:ਰਿਪੋਰਟ|book:ਕਿਤਾਬ|lorry:ਟਰੱਕ|freight:ਭਾੜਾ|insurance:ਬੀਮਾ|diesel:ਡੀਜ਼ਲ|measured:ਮਾਪਿਆ ਮਾਪੀ ਮਾਪ|highest:ਸਰਵਉੱਚ|average:ਔਸਤ|who:ਕੌਣ ਕਿਸਨੇ ਕਿਸਦਾ|how much:ਕਿੰਨਾ ਕਿੰਨੀ|how many:ਕਿੰਨੇ ਕਿੰਨੀਆਂ",
    "Urdu": "rate:ریٹ نرخ قیمت بھاؤ|quantity:مقدار|amount:رقم روپے پیسے|total:کل مجموعی|date:تاریخ کب|weight:وزن|length:لمبائی|breadth:چوڑائی|depth:گہرائی اونچائی موٹائی|number:نمبر تعداد|cement:سیمنٹ|concrete:کنکریٹ|steel:اسٹیل سریا|tile:ٹائلز ٹائل ٹائلوں|floor:فرش|paint:رنگ پینٹ|window:کھڑکی کھڑکیاں کھڑکیوں|door:دروازہ دروازے دروازوں|bricks:اینٹ اینٹیں اینٹوں|sand:ریت|plaster:پلستر پلاسٹر|pipe:پائپ|road:سڑک|wall:دیوار|roof:چھت|excavation:کھدائی|water:پانی|drain:نالی|glass:شیشہ شیشے|wood:لکڑی|bill:بل|invoice:انوائس|receipt:رسید|agreement:معاہدہ معاہدے|contractor:ٹھیکیدار|work:کام|item:آئٹم مد|paid:ادائیگی ادا|tax:ٹیکس|deposit:ضمانت|name:نام|page:صفحہ صفحے|test:ٹیسٹ جانچ|report:رپورٹ|book:کتاب|lorry:ٹرک|freight:کرایہ|insurance:بیمہ|diesel:ڈیزل|measured:پیمائش ناپا ناپی ناپے|average:اوسط|who:کون کس|how much:کتنا کتنی|how many:کتنے",
    "Odia": "rate:ଦର ମୂଲ୍ୟ ରେଟ|quantity:ପରିମାଣ|amount:ଟଙ୍କା ରାଶି|total:ମୋଟ|date:ତାରିଖ କେବେ|weight:ଓଜନ|length:ଲମ୍ବ ଦୈର୍ଘ୍ୟ|breadth:ପ୍ରସ୍ଥ ଓସାର|depth:ଗଭୀରତା ଉଚ୍ଚତା|number:ନମ୍ବର ସଂଖ୍ୟା|cement:ସିମେଣ୍ଟ|concrete:କଂକ୍ରିଟ|steel:ଇସ୍ପାତ ଷ୍ଟିଲ ଛଡ|tile:ଟାଇଲ୍ ଟାଇଲ ଟାଇଲ୍ସ|floor:ଚଟାଣ|paint:ରଙ୍ଗ|window:ଝରକା|door:କବାଟ|bricks:ଇଟା|sand:ବାଲି|plaster:ପ୍ଲାଷ୍ଟର|pipe:ପାଇପ|road:ରାସ୍ତା ସଡ଼କ|wall:କାନ୍ଥ|roof:ଛାତ|excavation:ଖନନ|water:ପାଣି|drain:ନାଳ ଡ୍ରେନ|glass:କାଚ|wood:କାଠ|bill:ବିଲ|receipt:ରସିଦ|agreement:ଚୁକ୍ତି|contractor:ଠିକାଦାର|work:କାମ|item:ଆଇଟମ ଦଫା|paid:ଦେୟ|tax:ଟିକସ|deposit:ଜମା|name:ନାମ|page:ପୃଷ୍ଠା|test:ପରୀକ୍ଷା|report:ରିପୋର୍ଟ|book:ପୁସ୍ତକ ବହି|lorry:ଟ୍ରକ|freight:ଭଡ଼ା|insurance:ବୀମା|diesel:ଡିଜେଲ|measured:ମାପ ମପାଯାଇଛି ମପା|highest:ସର୍ବାଧିକ|average:ହାରାହାରି|who:କିଏ କାହାର|how much:କେତେ|how many:କେତୋଟି",
    "Nepali": "rate:मूल्य|amount:रुपैयाँ|total:जम्मा|date:मिति कहिले|weight:तौल|length:लम्बाइ|breadth:चौडाइ|depth:गहिराइ उचाइ मोटाइ|number:नम्बर|cement:सिमेन्ट|steel:स्टिल डन्डी|tile:टायल|floor:भुइँ भुइँको|window:झ्याल|door:ढोका|bricks:इँटा|sand:बालुवा|wall:भित्ता पर्खाल|agreement:सम्झौता|excavation:खन्ने|paid:भुक्तानी|deposit:धरौटी|report:प्रतिवेदन|measured:नापियो नापिएको|who:कसले कसको|how much:कति",
}
PLAIN = {unicodedata.normalize("NFC", w): e for L in WORDS.values() for part in L.split("|") for e, _, ws in [part.partition(":")] for w in ws.split()}
STOP = set("কি কী হল হয় আছে জন্য এই এবং என்ன என்பது இந்த ஆகும் உள்ளது ఏమిటి ఏది ఉంది ఈ શું છે છો આ અને માટે ಏನು ಇದೆ ಈ ಮತ್ತು എന്താണ് എന്ത് ആണ് ഈ ਕੀ ਹੈ ਹਨ ਦਾ ਦੀ ਦੇ ਦੀਆਂ ਇਸ ਲਈ ਨੂੰ ਵਿੱਚ ਅਤੇ کیا ہے ہیں کا کی کے اس کو میں اور سے پر لیے କଣ କ'ଣ ଅଟେ ଏହି ପାଇଁ".split())      # small words that ask or join
PHRASES = {"highest": "સૌથી વધુ|સૌથી વધારે|ਸਭ ਤੋਂ ਵੱਧ|ਸਭ ਤੋਂ ਜ਼ਿਆਦਾ|سب سے زیادہ|सबैभन्दा बढी|सबैभन्दा धेरै|ಅತಿ ಹೆಚ್ಚು|ಅತ್ಯಂತ ಹೆಚ್ಚು|সবচেয়ে বেশি|সকলোতকৈ বেছি|ഏറ്റവും കൂടുതൽ|ഏറ്റവും ഉയർന്ന|மிக அதிக|அதிக பட்ச|ସବୁଠାରୁ ଅଧିକ|అన్నింటికంటే ఎక్కువ",
           "lowest": "સૌથી ઓછા|સૌથી ઓછો|સૌથી ઓછું|ਸਭ ਤੋਂ ਘੱਟ|سب سے کم|सबैभन्दा कम|ಅತಿ ಕಡಿಮೆ|সবচেয়ে কম|সকলোতকৈ কম|ഏറ്റവും കുറഞ്ഞ|மிகக் குறைந்த|ସବୁଠାରୁ କମ୍|అన్నింటికంటే తక్కువ"}
PHRASE = [(re.compile(unicodedata.normalize("NFC", f"(?:{v})\\S*")), f" {k} ") for k, v in PHRASES.items()]
MANY = re.compile("ಗಳ|ങ്ങ|കള|கள|ుల|లు|లో|ాల|ਆਂ|ੀਆਂ|ਿਆਂ")          # signs of "more than one": what follows them may be long
NEPALI = re.compile(r"(?<![\u0900-\u097f])(?:कति|छ|छन्|हो|हुन्|थियो|भएको|कहिले|कसले|कुन|मिति|सम्झौता\w*)(?![\u0900-\u097f])")
ENDS = set("র ের টি টা তে এর ৰ ত নો ની ના નું માં ન ಲ್ಲಿ ದ ନ ର ରେ યો ਂ یں وں ల్ల லை யின் யுள்ள".split())
ASK = {**{w: "more than" for w in "বেশি বেছি அதிகமான ఎక్కువ વધુ વધારે ಹೆಚ್ಚು കൂടുതൽ ਵੱਧ ਜ਼ਿਆਦਾ زیادہ ଅଧିକ बढी".split()}, **{w: "less than" for w in "কম குறைவான తక్కువ ઓછા ಕಡಿಮೆ കുറവ് ਘੱਟ کم କମ୍".split()}, **{w: "which" for w in "কোন কোনটি எந்த ఏ કયા કઈ ಯಾವ ഏത് ਕਿਹੜਾ ਕਿਹੜੀ ਕਿਹੜੇ کونسا کونسی کونسے କେଉଁ".split()}}
OWN = re.compile(r"[\u0600-\u06ff\u0980-\u0d7f]")            # scripts other than Latin and Devanagari

PLAIN |= {unicodedata.normalize("NFC", w): e for w, e in ASK.items()}

CHILLU = str.maketrans("ൽർൻൾൺ", "ലരനളണ")                       # Malayalam: ഡീസൽ, but ഡീസലിന്റെ


def _bare(w: str) -> str:
    """Without the sign that falls away before an ending: ஒப்பந்தம் -> ஒப்பந்த, సిమెంట్ -> సిమెంట."""
    w = re.sub("ம்$", "", w).translate(CHILLU)
    while len(w) > 3 and unicodedata.category(w[-1]) in ("Mn", "Mc"):
        w = w[:-1]
    return w


STEM = {b: e for w, e in reversed(PLAIN.items()) if OWN.search(w) for b in (_bare(w), re.sub("ര$", "റ", _bare(w))) if len(b) > 2} | {w: e for w, e in PLAIN.items() if OWN.search(w)}


def clean(t: str) -> str:
    """One way to write each letter, and Latin digits."""
    return unicodedata.normalize("NFC", t).replace("\u200c", "").replace("\u200d", "").translate(DIGITS)


def english(w: str) -> str | None:
    """The plain English word for a word of these languages, with or without an ending, or nothing."""
    if w in PLAIN:
        return PLAIN[w]
    if not OWN.search(w):
        return PLAIN.get(SUFFIX.sub("", w))
    for n in range(len(w), 1, -1):
        rest = w[n:]
        if (e := STEM.get(w[:n])) and (n > 3 and len(rest) <= 7 or n == 3 and len(rest) <= 4 or n > 2 and MANY.match(rest) or rest in ENDS):
            return e
    return None


def other(q: str) -> bool:
    """Is this in one of these languages? Nepali shares its letters with Hindi and Marathi, so its small words tell."""
    return bool(OWN.search(q) or NEPALI.search(q))


def plain(q: str) -> str:
    """The question in plain English words, as far as they are known. Figures and codes stay."""
    out = []; q = clean(q)
    for p, e in PHRASE:
        q = p.sub(e, q)
    for w in re.findall(r"[^\s?!,;:।؟،]+", q):
        m = re.match(r"[\x21-\x7e]*\d[\x21-\x7e]*", w)          # "0417-এর": the number, without its ending
        out.append(w if w.isascii() else m[0].rstrip("-") if m else " ".join(english(x) or ONE.get(x) or ONE.get(SUFFIX.sub("", x)) or "" for x in w.split("-")))
    t = " ".join(x for x in out if x); return re.sub(r"how much (?=(?:item|page|paper|row|bill|invoice|receipt|report|test|book)\b)", "how many ", t).strip()       # many languages have one word for both
