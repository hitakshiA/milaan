"""The words of this trade in English, Hindi and Marathi, also typed in English letters. One plain English word: all the ways people say it.

Used wherever words are compared: search, the matching of items between papers, and the rules. An agreement in Marathi and a test report in English must meet.
"""
import re

DIGITS = str.maketrans({chr(zero + i): str(i) for zero in (0x966, 0x9e6, 0xa66, 0xae6, 0xb66, 0xbe6, 0xc66, 0xce6, 0xd66, 0x660, 0x6f0) for i in range(10)})      # every Indian script and Urdu. What is written stays in the read itself; this is for comparing
UNITS = {"घमी": "cum", "घनमी": "cum", "घनमीटर": "cum", "चौमी": "sqm", "चौरसमीटर": "sqm", "वर्गमीटर": "sqm", "वमी": "sqm", "मी": "m", "मीटर": "m", "रमी": "m", "किलो": "kg", "किग्रा": "kg", "टन": "mt", "मेटन": "mt", "नग": "nos", "संख्या": "nos", "गोणी": "bag", "गोण्या": "bag", "बोरी": "bag", "पोती": "bag", "फेरी": "trip"}

SAME: dict[str, str] = {                                      # one plain English word: all the ways people say it
    "rate": "rates price भाव दर रेट bhav dar", "quantity": "qty quantities मात्रा परिमाण matra pariman kitna kitni kitne kiti कितना कितनी कितने किती", "amount": "amt value money rupees rs रक्कम रकम राशि रुपये रुपए पैसे पैसा rakkam rashi paisa paise rupaye",
    "total": "sum एकूण कुल योग बेरीज ekun kul", "date": "when day दिनांक तारीख तिथि कब केव्हा कधी dinank tarikh kab kevha kadhi", "weight": "tonne tonnes ton tons mt वजन भार vajan wajan", "length": "लांबी लंबाई lambi lambai", "breadth": "width रुंदी चौड़ाई rundi chaudai",
    "depth": "height thickness deep उंची खोली गहराई ऊंचाई ऊँचाई जाडी मोटाई unchi kholi gehrai", "number": "no nos numbers क्रमांक क्र संख्या नंबर नग kramank sankhya", "pipe": "pipes पाईप पाइप", "cement": "सीमेंट सिमेंट", "concrete": "काँक्रीट कंक्रीट काँक्रिट cc pcc rcc", "steel": "rebar tmt reinforcement सळई सरिया स्टील लोखंड salai sariya",
    "excavation": "excavated digging dug earthwork खोदाई खोदकाम खुदाई उत्खनन khodai khodkam khudai", "shuttering": "formwork centering शटरिंग", "sand": "वाळू रेत बालू valu ret", "slab": "slabs स्लॅब स्लैब", "cover": "झाकण ढक्कन dhakkan", "drain": "gutter नाली गटार नाला nali gatar", "road": "street lane रस्ता सड़क rasta sadak", "wall": "walls भिंत दीवार bhint deewar",
    "valve": "valves व्हॉल्व वाल्व", "refilling": "backfilling filling refill भरणी भराई bharai bharni", "water": "पाणी पानी pani", "agreement": "contract tender करार करारनामा अनुबंध karar anubandh", "bill": "bills देयक बिल deyak", "invoice": "invoices बीजक इनवॉइस bijak", "receipt": "receipts lr पावती बिल्टी रसीद pavti bilti rasid",
    "test": "tests tested testing चाचणी परीक्षण जांच जाँच chachni parikshan jaanch janch", "report": "certificate अहवाल रिपोर्ट प्रमाणपत्र ahwal", "book": "mb मोजमाप पुस्तक पुस्तिका mojmap", "page": "sheet पान पृष्ठ pan", "item": "बाब मद bab mad", "contractor": "ठेकेदार कंत्राटदार thekedar", "supplier": "seller vendor पुरवठादार विक्रेता", "lorry": "truck vehicle गाडी गाड़ी ट्रक वाहन gadi",
    "freight": "transport transporter carriage भाडे भाड़ा वाहतूक किराया bhada bhade", "strength": "ताकद मजबूती सामर्थ्य", "cube": "cubes क्यूब घन", "paid": "payable pay देय भुगतान payment", "deposit": "ठेव जमा", "tax": "gst cgst sgst igst vat taxes कर जीएसटी आईजीएसटी", "deducted": "deduct less deduction वजा कटौती kapat", "work": "काम kaam kam", "site": "जागा साइट", "certified": "प्रमाणित",
    "signed": "signature सही हस्ताक्षर", "carried": "forward पुढे", "last": "previous मागील पिछला पिछले pichla magil", "slump": "", "yield": "", "tensile": "", "elongation": "", "bricks": "brick विटा ईंट", "kerb": "curb", "paver": "pavers", "stones": "stone दगड पत्थर", "limit": "most maximum कमाल अधिकतम",
    "tile": "tiles टाइल टाईल टाइल्स टाईल्स टाइलें टाइलों लादी", "paint": "painting रंग रंगकाम पेंट rang", "plaster": "प्लास्टर गिलावा", "bitumen": "asphalt tar डांबर डामर damar", "glass": "काच काँच", "door": "doors दरवाजा दरवाज़ा दरवाजे दरवाज़े दरवाज darwaja darwaza darvaja", "window": "windows खिड़की खिड़कियाँ खिडकी खिडक्या khidki khidkiyan khidkya", "name": "नाम नाव naam nav", "roof": "छत छप्पर chhat", "floor": "flooring फर्श फरशी जमीन farsh farshi", "sample": "नमूना", "aggregate": "aggregates खडी गिट्टी khadi gitti", "wood": "timber लाकूड लकड़ी lakdi", "masonry": "brickwork चिनाई बांधकाम", "insurance": "insured insurer विमा बीमा vima bima", "penalty": "fine दंड जुर्माना dand jurmana", "driver": "चालक ड्रायव्हर ड्राइवर chalak",
    "phone": "mobile telephone फोन मोबाईल मोबाइल", "diesel": "fuel petrol डिझेल डीज़ल", "bags": "bag बोरी गोणी गोण्या पोती bori goni", "pressure": "दाब दबाव dab dabav", "percent": "percentage % टक्के टक्का प्रतिशत takke pratishat", "months": "month महिने महिन्यांत महीने mahine",
}
ONE = {w: k for k, v in SAME.items() for w in v.split()} | {k: k for k in SAME}
SUFFIX = re.compile(r"(च्या|मध्ये|साठी|वरील|पासून|पर्यंत|ची|चा|चे|ला|ने|वर|को|का|की|के|मा|लाई|हरू|ांची|ांचा|ांचे|ों)$")


def english(w: str) -> str | None:
    """The plain English word for one word of the trade, or nothing."""
    return ONE.get(w) or ONE.get(SUFFIX.sub("", w))
