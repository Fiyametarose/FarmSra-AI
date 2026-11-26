"""Lightweight intent routing and literal reporting of authorized saved facts."""
import re
from django.utils.translation import gettext, override
from weather.presentation import observation_label
from django.utils import timezone


def translated(language, en, sw, am):
    return {"en": en, "sw": sw, "am": am}.get(language, en)


def recorded_time(value, language, zone=None):
    return observation_label(value,zone or timezone.get_current_timezone_name(),language) or str(value or '')


def fact_intents(question, expert_names=()):
    text = question.casefold()
    rules = {
        "prediction": r"(?:my (?:diagnosis|result|prediction)|diagnosis result|disease.*predict|(?:what is|show|saved) (?:the |my |preliminary |ai |model )*prediction|matokeo|uchunguzi wangu|ውጤቴ|የምርመራ|ውጤት)",
        "confidence": r"(?:confidence|confidence score|uhakika|asilimia|እርግጠኝነት|መተማመን)",
        "symptoms": r"(?:symptoms.*(?:report|record|save)|(?:my|saved|reported) symptoms|dalili|ምልክቶች)",
        "advisory": r"(?:advisory|(?:saved|my|existing) (?:advice|guidance)|mwongozo|ushauri uliohifadhiwa|የግብርና ምክር)",
        "expert": r"(?:(?:expert|mtaalamu|ባለሙያ).*(?:say|said|reply|replie|response|message|give|review|findings|recommend|alisema|alijibu|ujumbe|maoni|ምን|መልስ|መልእክት|ምክር)|expert assessment|expert recommendations)",
        "assignment": r"(?:who.*expert|assigned expert|expert.*assigned|mtaalamu.*(?:nani|aliyepangiwa)|nani.*mtaalamu|የተመደበ.*ባለሙያ|ባለሙያ.*ማን)",
        "formal_review": r"(?:formal.*review|review.*submit|tathmini rasmi|መደበኛ.*ግምገማ)",
        "consultation": r"(?:(?:consultation|request).*(?:status|state|complete|revok)|hali.*(?:mashauriano|ombi)|የምክክር.*ሁኔታ)",
        "followups": r"(?:(?:follow.up|observation).*(?:history|saved|report|recorded)|(?:my|show|previous|saved|recorded) follow.up|ufuatiliaji|ክትትል)",
        "weather": r"(?:weather|hali ya hewa|የአየር ሁኔታ)",
        "crop": r"(?:my farm|which farm|registered crop|shamba langu|zao langu|የእርሻዬ|የሰብሌ)",
    }
    intents = [name for name, pattern in rules.items() if re.search(pattern, text)]
    if any(name and re.search(r'\b'+re.escape(name.casefold())+r'\b',text) for name in expert_names):
        if re.search(r'say|said|reply|response|message|advice|alisema|alijibu|ምን|መልስ',text) and 'expert' not in intents:
            intents.append('expert')
    if 'formal_review' in intents and not re.search(r'reply|response|message|ujumbe|መልስ|መልእክት',text):
        intents = [name for name in intents if name != 'expert']
    return intents


def asks_for_knowledge(question, intents):
    if not intents:
        return True
    return bool(re.search(
        r"\b(?:why|prevent|prevention|treat|treatment|research|manage|management|should i do|do next)\b"
        r"|kwa nini|kuzuia|kutibu|nifanye|ለምን|መከላከል|ማከም|ምን ማድረግ",
        question.casefold(),
    ))


def saved_fact_answer(context, intents, language):
    t = lambda en, sw, am: translated(language, en, sw, am)
    if context is None:
        return t("Select a diagnosis in Conversation so I can report its saved information.",
                 "Chagua uchunguzi kwenye Mazungumzo ili nikuonyeshe taarifa zake zilizohifadhiwa.",
                 "የተቀመጠውን መረጃ ለማየት በውይይት ምርመራ ይምረጡ።")
    missing = t("Not recorded.", "Haijahifadhiwa.", "አልተመዘገበም።")
    parts = [t("Saved case", "Uchunguzi uliohifadhiwa", "የተቀመጠ ምርመራ") + ": " + context["case_reference"]]
    if "prediction" in intents:
        parts.append(t("Preliminary AI prediction", "Makadirio ya awali ya AI", "የAI ቅድመ ግምት") + ": " +
                     (context["predicted_class"] or missing))
        parts.append(t("This is not an expert-confirmed diagnosis; model confidence is not disease severity.",
                       "Huu si uchunguzi uliothibitishwa na mtaalamu; uhakika wa modeli si ukali wa ugonjwa.",
                       "ይህ በባለሙያ የተረጋገጠ ምርመራ አይደለም፤ የሞዴሉ እርግጠኝነት የበሽታ ክብደት አይደለም።"))
    if "confidence" in intents or "prediction" in intents:
        percent = context.get("confidence_percent")
        parts.append(t("Saved model confidence", "Uhakika wa modeli uliohifadhiwa", "የተቀመጠ የሞዴል እርግጠኝነት") +
                     ": " + (missing if percent is None else f"{percent:g}%"))
    if "symptoms" in intents:
        parts.append(t("Your recorded symptoms", "Dalili ulizoripoti", "የተመዘገቡ ምልክቶችዎ") + ": " +
                     (context["symptoms"] or missing))
        if context.get('symptoms_translated'):
            parts.append(t('Translated from the original English text.','Imetafsiriwa kutoka maandishi asili ya Kiingereza.','ከመጀመሪያው የእንግሊዝኛ ጽሑፍ የተተረጎመ።'))
    if "crop" in intents:
        crop = context.get("registered_crop")
        parts.append(t("Crop species", "Aina ya zao", "የሰብል ዓይነት") + ": " + context["crop"])
        if crop:
            parts.append(t("Registered crop", "Zao lililosajiliwa", "የተመዘገበ ሰብል") + ": " + crop["name"])
            if crop["farm"]:
                parts.append(t("Registered farm", "Shamba lililosajiliwa", "የተመዘገበ እርሻ") + ": " + str(crop["farm"]["name"] or missing))
        parts.append(t("Recorded growing location", "Eneo la kilimo lililohifadhiwa", "የተመዘገበ የማብቀያ ቦታ") +
                     ": " + (context.get("case_location") or missing))
    if "advisory" in intents:
        advisory = context["advisory"]
        parts.append(t("Latest advisory status", "Hali ya mwongozo wa karibuni", "የቅርብ ምክር ሁኔታ") +
                     ": " + status_label(context["latest_advisory_status"], language))
        if advisory:
            parts.append(t("Saved advisory version", "Toleo la mwongozo lililohifadhiwa", "የተቀመጠ የምክር ስሪት") +
                         f": {advisory['version']} ({advisory['language']}).")
            parts.append(t("Recorded advisory text (original language)", "Maandishi ya mwongozo yaliyohifadhiwa (lugha asili)",
                           "የተቀመጠ የምክር ጽሑፍ (በመጀመሪያው ቋንቋ)") + ":\n" +
                         (advisory["content"] or "\n".join(str(v) for v in advisory["sections"].values()) or missing))
        else:
            parts.append(missing)
    consultation = context.get('consultation',{'status':'missing','expert':None,'formal_review':False})
    if 'assignment' in intents:
        parts.append(t('Assigned expert','Mtaalamu aliyepangiwa','የተመደበው ባለሙያ')+': '+(consultation['expert'] or missing))
    if any(intent in intents for intent in ('consultation','assignment','expert','formal_review')):
        parts.append(t('Consultation status','Hali ya mashauriano','የምክክር ሁኔታ')+': '+status_label(consultation['status'],language))
    if 'expert' in intents:
        messages = context.get('expert_messages',[])
        if messages:
            message = messages[0]
            parts.append(t('Latest recorded expert reply','Jibu la karibuni la mtaalamu lililohifadhiwa','የተመዘገበው የቅርብ ጊዜ የባለሙያ መልስ')+
                         ': '+message['author']+' — '+message['sent_at'])
            parts.append(message['text'])
            if message['translated']:
                parts.append(t('Translated from the original English message.','Imetafsiriwa kutoka ujumbe asili wa Kiingereza.','ከመጀመሪያው የእንግሊዝኛ መልእክት የተተረጎመ።'))
            parts.append(t('This is an expert-authored consultation reply, separate from AI-generated guidance.',
                          'Hili ni jibu la mashauriano lililoandikwa na mtaalamu, tofauti na mwongozo wa AI.',
                          'ይህ በባለሙያ የተጻፈ የምክክር መልስ ነው፤ ከAI ምክር የተለየ ነው።'))
        else:
            parts.append(t('No accessible expert reply is recorded for this diagnosis.',
                           'Hakuna jibu la mtaalamu linaloweza kufikiwa lililohifadhiwa kwa uchunguzi huu.',
                           'ለዚህ ምርመራ ሊታይ የሚችል የባለሙያ መልስ አልተመዘገበም።'))
    if 'formal_review' in intents or ('expert' in intents and not context.get('expert_messages')):
        parts.append(t("Saved expert assessment (separate from the AI prediction)",
                       "Tathmini ya mtaalamu iliyohifadhiwa (tofauti na makadirio ya AI)",
                       "የተቀመጠ የባለሙያ ግምገማ (ከAI ግምት የተለየ)") + ":")
        for review in context["expert_reviews"]:
            parts.append(status_label(review["outcome"], language) + " — " + recorded_time(review["submitted_at"],language))
            parts.append(review["findings"])
            if review["next_steps"]:
                parts.append(t("Recorded next steps", "Hatua zinazofuata zilizohifadhiwa", "የተመዘገቡ ቀጣይ እርምጃዎች") + ": " + review["next_steps"])
            if review.get('display_translated'):
                parts.append(t('Translated from the original English text.','Imetafsiriwa kutoka maandishi asili ya Kiingereza.','ከመጀመሪያው የእንግሊዝኛ ጽሑፍ የተተረጎመ።'))
        if not context["expert_reviews"]:
            parts.append(t("No accessible expert review is recorded for this case.",
                           "Hakuna tathmini ya mtaalamu inayoweza kufikiwa kwa uchunguzi huu.",
                           "ለዚህ ምርመራ ሊታይ የሚችል የባለሙያ ግምገማ አልተመዘገበም።"))
    elif 'expert' in intents:
        parts.append(t('Formal expert review submitted.' if consultation['formal_review'] else 'No formal expert review has been submitted for this case.',
                       'Tathmini rasmi ya mtaalamu imewasilishwa.' if consultation['formal_review'] else 'Hakuna tathmini rasmi ya mtaalamu iliyowasilishwa kwa uchunguzi huu.',
                       'መደበኛ የባለሙያ ግምገማ ቀርቧል።' if consultation['formal_review'] else 'ለዚህ ምርመራ መደበኛ የባለሙያ ግምገማ አልቀረበም።'))
    if "followups" in intents:
        parts.append(t("Recorded follow-up observations", "Maangalizi ya ufuatiliaji yaliyohifadhiwa", "የተመዘገቡ የክትትል ምልከታዎች") + ":")
        for item in context["follow_ups"]:
            parts.append(recorded_time(item["observed_at"],language) + " — " + status_label(item["crop_condition"], language))
            parts.extend(v for v in (item["symptoms"], item["notes"], item["actions_taken"]) if v)
            if item.get('display_translated'):
                parts.append(t('Translated from the original English text.','Imetafsiriwa kutoka maandishi asili ya Kiingereza.','ከመጀመሪያው የእንግሊዝኛ ጽሑፍ የተተረጎመ።'))
        if not context["follow_ups"]:
            parts.append(missing)
    if "weather" in intents:
        weather = context["weather"]
        if weather:
            parts.append(t("Saved weather observation, not live current conditions", "Hali ya hewa iliyohifadhiwa, si hali ya sasa moja kwa moja",
                           "የተቀመጠ የአየር ሁኔታ ምልከታ፣ የአሁኑ ቀጥታ መረጃ አይደለም") +
                         ": " + recorded_time(weather["observed_at"],language,weather.get('timezone','UTC')) + " — " + (weather["location"] or missing))
            for key, label, unit in (
                ("temperature", t("Temperature", "Joto", "የሙቀት መጠን"), "°C"),
                ("humidity", t("Humidity", "Unyevunyevu", "እርጥበት"), "%"),
                ("precipitation", t("Precipitation", "Mvua", "ዝናብ"), " mm"),
            ):
                value = weather.get(key)
                parts.append(label + ": " + (missing if value is None else str(value) + unit))
            if weather.get("condition"):
                with override(language):
                    condition = gettext(weather["condition"])
                parts.append(t("Recorded conditions", "Hali iliyohifadhiwa", "የተቀመጠ ሁኔታ") + ": " + condition)
            if weather.get("location_precision") != "farm":
                parts.append(t("Approximate weather location; not an exact farm measurement.",
                               "Eneo la hali ya hewa ni la makadirio; si kipimo halisi shambani.",
                               "የአየር ሁኔታው ቦታ ግምታዊ ነው፤ ትክክለኛ የእርሻ ልኬት አይደለም።"))
        elif context["weather_location_mismatch"]:
            parts.append(t("Saved weather belongs to another location and cannot describe this growing location.",
                           "Hali ya hewa iliyohifadhiwa ni ya eneo jingine na haiwezi kuelezea eneo hili.",
                           "የተቀመጠው የአየር ሁኔታ የሌላ ቦታ ስለሆነ ለዚህ ቦታ አይጠቀምም።"))
        else:
            parts.append(t("Weather is unavailable: no matching saved observation or usable growing coordinates.",
                           "Hali ya hewa haipatikani: hakuna taarifa inayolingana au viwianishi vinavyotumika.",
                           "የአየር ሁኔታ አይገኝም፤ ተዛማጅ የተቀመጠ ምልከታ ወይም ተገቢ መጋጠሚያ የለም።"))
    return "\n".join(parts)


def status_label(value, language):
    labels = {
        'requested':('Awaiting assignment','Inasubiri kupangiwa mtaalamu','ባለሙያ እስኪመደብ በመጠባበቅ ላይ'),
        'assigned':('Expert assigned','Mtaalamu amepangiwa','ባለሙያ ተመድቧል'),
        'reviewed':('Review completed','Tathmini imekamilika','ግምገማ ተጠናቋል'),
        'revoked':('Consent revoked','Idhini imeondolewa','ፈቃድ ተሽሯል'),
        "pending": ("Pending", "Inasubiri", "በመጠባበቅ ላይ"),
        "running": ("Processing", "Inachakatwa", "እየተሰራ ነው"),
        "succeeded": ("Available", "Inapatikana", "ይገኛል"),
        "failed": ("Unavailable", "Haipatikani", "አይገኝም"),
        "missing": ("Not recorded", "Haijahifadhiwa", "አልተመዘገበም"),
        "improving": ("Improving", "Linaimarika", "እየተሻሻለ ነው"),
        "unchanged": ("No change", "Hakuna mabadiliko", "ለውጥ የለም"),
        "worsening": ("Getting worse", "Linazidi kudhoofika", "እየባሰ ነው"),
        "agrees": ("Agrees with AI prediction", "Anakubaliana na makadirio ya AI", "ከAI ግምት ጋር ይስማማል"),
        "alternative": ("Alternative assessment", "Tathmini mbadala", "አማራጭ ግምገማ"),
        "inconclusive": ("Inconclusive", "Haijatoa hitimisho", "የመጨረሻ ውሳኔ አልተሰጠም"),
        "more_info_needed": ("More information needed", "Taarifa zaidi zinahitajika", "ተጨማሪ መረጃ ያስፈልጋል"),
    }
    return translated(language, *labels[value]) if value in labels else str(value)
