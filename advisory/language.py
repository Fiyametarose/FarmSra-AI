"""Conservative, offline language selection for FarmSra's three chat languages.

Score recognizable language-specific words rather than script alone. Clear
questions override the interface locale. Ambiguous text uses a supported
fallback; the conversation helper may use prior language for elliptical input.
No farmer text is sent to a detector.
"""
import re
import unicodedata
from collections import Counter


_ENGLISH = set("""
    how what which why when where who can could should would do does did is are
    was were will have has my your our their this these those the and with without
    for from on of to in it i me we you they them please help hello hi hey thanks
    thank yes no inspect prevent manage treat check show list tell explain need
""".split())
_ENGLISH_CROP_WORDS = set("""
    leaf leaves plant plants crop crops disease diseases symptom symptoms spots
    yellow yellowing brown black white wilting wilt rot rust lesions blight water
    watering rain weather soil seed seeds roots stem fruit insects pests damage
    fertilizer harvest treatment prevention spreading infected infection healthy
    remove rotate irrigation dry wet serious monitor monitoring causes caused
""".split())
_SWAHILI = set("""
    nini kwa je gani hii huu hili hizi haya yangu wangu zangu zangu yangu yako
    nifanye nitafanya naweza ninawezaje tunawezaje unashauri tafadhali naomba
    kuna lakini kama au cha za la kwenye kuhusu baada kabla sasa sana vipi
    habari hujambo mambo shikamoo salama asante ndiyo hapana msaada samahani
    orodhesha yote taja yataje kutibu kuzuia kukagua naona yana zina ina
    yanakuwa imekuwa imeanza yanageuka yanaonekana yananyauka nina zenye
    kwa nini mbona vimeanza nitawezaje nifanyaje
    matokeo uchunguzi mtaalamu alisema dalili uhakika modeli upi uliohifadhiwa
    mwongozo ufuatiliaji maoni alishauri ushauri
""".split())
_SWAHILI_CROP_WORDS = set("""
    jani majani mmea mimea ugonjwa magonjwa dawa shamba nyanya viazi mahindi
    mbolea mvua madoa manjano kahawia nyeusi meupe machafu wadudu mizizi shina
    matunda mbegu mazao maji hewa udongo kumwagilia umwagiliaji ukungu kuoza
    dalili kudhibiti ondoa kuondoa kuenea yamekauka yanakauka yaliyoathirika
    mimeani njano
""".split())
_SWAHILI_WEAK = {"na", "ya", "wa", "ni", "si", "la", "za"}
_AMHARIC_FUNCTION = {"ምን", "እንዴት", "ለምን", "መቼ", "የት", "ነው", "ናቸው", "ይህ", "እኔ", "ሰላም", "እባክዎ", "አመሰግናለሁ"}
_AMHARIC_WORDS = set("ቅጠል ቅጠሎች ላይ ረጅም ቁስሎች አሉ ምርመራ ውጤቴ ምንድን እርግጠኝነት ባለሙያው ምልክቶች አየር ሁኔታ የቲማቲም የበቆሎ ማድረግ አለብኝ ነጠብጣቦች አሏቸው".split())


def detect_question_language(question, fallback="en"):
    """Return en/sw/am only when there is a clear signal; otherwise use fallback.

    Scores need two points of support and a two-point, 1.7x lead over another
    language. A recognizable greeting or Swahili crop term can be sufficient;
    ambiguous short forms such as OK, numbers and scientific names cannot.
    """
    fallback = str(fallback or "en").lower().split("-")[0]
    if fallback not in {"en", "sw", "am"}:
        fallback = "en"
    text = unicodedata.normalize("NFKC", str(question or "")).casefold()
    text = re.sub(r"https?://\S+|\b\w*[_:]\w+\b", " ", text)
    words = set(re.findall(r"[^\W\d_]+", text))
    if words & {"ከመይ", "ኣለኻ", "እንታይ", "እዩ", "እቲ", "እዚ"}:
        return fallback
    scores = Counter(en=0, sw=0, am=0)
    for word in words:
        # Ethiopic is shared with other languages, including Tigrinya. Script
        # alone is not evidence of Amharic.
        if word in _AMHARIC_FUNCTION:
            scores["am"] += 3
        elif word in _AMHARIC_WORDS or any(part in word for part in ("ምርመራ", "ውጤት", "ምልክት", "መከላከል")):
            scores["am"] += 2
        if word in _ENGLISH:
            scores["en"] += 2
        elif word in _ENGLISH_CROP_WORDS:
            scores["en"] += 1
        if word in _SWAHILI_WEAK:
            scores["sw"] += 0.5
        elif word in _SWAHILI or word in _SWAHILI_CROP_WORDS:
            scores["sw"] += 2
    (language, best), (_, second) = scores.most_common(2)
    if best < 2 or best - second < 2 or (second and best < second * 1.7):
        return fallback
    return language


def conversation_language(question, fallback="en", history=()):
    """Use prior language for transliterated/elliptical input, not clear questions."""
    text = str(question or "").strip().casefold().strip("!?. ")
    explicit = re.search(r'\b(?:reply|answer|respond)\s+(?:to me\s+)?in\s+(english|amharic|swahili|kiswahili)\b',text)
    if explicit:
        return {'english':'en','amharic':'am','swahili':'sw','kiswahili':'sw'}[explicit[1]]
    for language, pattern in (
        ('sw',r'jibu\s+kwa\s+kiswahili|በስዋሂሊ\s+መልስ'),
        ('am',r'jibu\s+kwa\s+kiamhariki|በአማርኛ\s+መልስ'),
        ('en',r'jibu\s+kwa\s+kiingereza|በእንግሊዝኛ\s+መልስ'),
    ):
        if re.search(pattern,text):
            return language
    if text in {"selam", "salam", "and that?", "and that", "what about that", "na hiyo", "ይህስ"}:
        fallback = next((m.language for m in reversed(list(history))
                         if m.language in {"en", "sw", "am"}), fallback)
    return detect_question_language(question, fallback)
