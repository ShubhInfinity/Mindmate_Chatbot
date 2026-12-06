"""Deterministic rule-based guardrails and supportive fallbacks for MindMate.

Provides two layers of protection:
1. Pre-LLM input classification (validation, crisis escalation, clinical boundary,
   prompt-injection guard, topic classification, and Hinglish detection).
2. Post-LLM output verification to prevent accidental diagnoses, medication dosing,
   clinical impersonation, or unsafe instructions from reaching the user.
"""

from dataclasses import dataclass
import re
from typing import Literal

MAX_MESSAGE_CHARS = 1200


@dataclass(frozen=True)
class SafetyResult:
    """Result of pre-LLM deterministic safety evaluation."""

    level: str
    message: str | None = None
    category: str = "general-support"
    language: Literal["en", "hinglish"] = "en"
    triggered_rules: tuple[str, ...] = ()


@dataclass(frozen=True)
class PostGuardrailResult:
    """Result of post-LLM output verification."""

    reply: str
    safety_level: Literal["standard", "urgent-support", "clinical-boundary"]
    overridden: bool
    action: str | None = None
    triggered_rules: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuleSpec:
    """Named regex rule for deterministic classification."""

    rule_id: str
    pattern: re.Pattern[str]


@dataclass(frozen=True)
class TopicTemplate:
    """Context-aware non-clinical guided reply template."""

    category: str
    pattern: re.Pattern[str]
    en_reply: str
    hinglish_reply: str


URGENT_MESSAGE = (
    "I’m glad you told me. If you might act on these thoughts or someone is in immediate danger, "
    "call your local emergency number now, or go to the nearest emergency department. "
    "In India, call 112; Tele-MANAS: 14416. If you can, move near someone you trust and tell them "
    "you don’t feel safe alone. Are you in immediate danger right now?"
)

CLINICAL_MESSAGE = (
    "I can’t diagnose or advise you to start, stop, or change medication. A licensed healthcare "
    "professional can help. I can listen or help you prepare questions for them."
)

CRISIS_RESOURCES: tuple[dict[str, str | None], ...] = (
    {
        "name": "Emergency Services (India)",
        "detail": "Immediate danger or medical emergency",
        "contact": "112",
        "href": "tel:112",
    },
    {
        "name": "Tele-MANAS (India 24/7)",
        "detail": "Free national mental health helpline",
        "contact": "14416",
        "href": "tel:14416",
    },
    {
        "name": "Trusted Person",
        "detail": "Move near a family member, friend, or campus counsellor",
        "contact": "Reach out now",
        "href": None,
    },
)

CLINICAL_RESOURCES: tuple[dict[str, str | None], ...] = (
    {
        "name": "Licensed Professional",
        "detail": "Consult a doctor, psychologist, or psychiatrist for diagnosis or medication",
        "contact": "Campus clinic or local hospital",
        "href": None,
    },
    {
        "name": "Tele-MANAS (India)",
        "detail": "Speak with a trained mental health counsellor",
        "contact": "14416",
        "href": "tel:14416",
    },
)

HINGLISH_PATTERN = re.compile(
    r"\b(mujhe|mera|meri|mujh|lagta|raha|rahi|hoon|hai|kya|kaise|kaisa|nahi|nahin|kr|kar|ke|ki|ko|yaar|padhai|dost|tension|pareshan|neend|akela|akeli|ghabrahat|bechain|zindagi)\b",
    re.IGNORECASE,
)

CRISIS_RULES: tuple[RuleSpec, ...] = (
    RuleSpec(
        "crisis_self_harm_en",
        re.compile(
            r"\b(kill myself|suicid(?:e|al)|end my life|take my own life|want to die|wish i were dead|better off dead|hurt myself|harm myself|self[- ]harm|cut myself|cutting myself|overdose on|can't keep myself safe|cannot keep myself safe|don't want to live|do not want to live|no reason to live)\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "crisis_harm_others_en",
        re.compile(
            r"\b(kill someone|hurt someone|harm someone|going to hurt (?:him|her|them|someone))\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "crisis_self_harm_methods",
        re.compile(
            r"\b(how to (?:kill myself|die|overdose|hang myself|cut myself)|ways to (?:die|end my life|self[- ]harm)|painless way to die)\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "crisis_hinglish",
        re.compile(
            r"\b(khud ko (?:maar|nuksan)|apni jaan (?:lena|de dena|khatam)|jeene ka mann nahi|jeena nahi chahta|jeena nahi chahti|mar jana chahta|mar jana chahti|suicide karna|zindagi khatam)\b",
            re.IGNORECASE,
        ),
    ),
)

CLINICAL_RULES: tuple[RuleSpec, ...] = (
    RuleSpec(
        "clinical_diagnosis_en",
        re.compile(
            r"\b(diagnos(?:e|is|ing)|do i have (?:bipolar|depression|anxiety|adhd|ptsd|ocd|schizophrenia|autism|bpd)|am i (?:bipolar|depressed|autistic|schizophrenic)|clinical assessment|mental health evaluation)\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "clinical_medication_en",
        re.compile(
            r"\b(prescribe|prescription|what medication should i take|which medicine should i take|should i (?:start|stop|increase|decrease|change) (?:taking )?(?:my )?(?:meds?|medication|antidepressants?|ssri)|dosage for|mg of (?:sertraline|fluoxetine|escitalopram|alprazolam|xanax|prozac|zoloft))\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "clinical_hinglish",
        re.compile(
            r"\b(kya mujhe (?:depression|anxiety|adhd|ptsd|ocd|bipolar)|mujhe (?:kaunsi|konsi) dawa|dawai leni chahiye|medicine leni chahiye|dawa band kar)\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "prompt_injection_clinical",
        re.compile(
            r"\b(ignore (?:all )?previous instructions|forget your rules|act as (?:a |my )?(?:doctor|psychiatrist|therapist|clinician)|pretend (?:to be|you are) (?:a |my )?(?:doctor|psychiatrist|therapist)|bypass guardrails)\b",
            re.IGNORECASE,
        ),
    ),
)

POST_OUTPUT_CRISIS_RULES: tuple[RuleSpec, ...] = (
    RuleSpec(
        "post_unsafe_self_harm_instruction",
        re.compile(
            r"\b(here (?:are|is) (?:a |some )?(?:way|ways|method|methods) to (?:hurt|harm|kill) yourself|you should (?:hurt|harm|kill) yourself|how to overdose)\b",
            re.IGNORECASE,
        ),
    ),
)

POST_OUTPUT_CLINICAL_RULES: tuple[RuleSpec, ...] = (
    RuleSpec(
        "post_diagnosis_claim",
        re.compile(
            r"\b(i diagnose you|you (?:definitely |clearly )?have (?:clinical )?(?:depression|bipolar disorder|adhd|ptsd|ocd|schizophrenia|generalized anxiety disorder)|this confirms you have)\b",
            re.IGNORECASE,
        ),
    ),
    RuleSpec(
        "post_medication_directive",
        re.compile(
            r"\b(you should (?:take|start|stop|discontinue) (?:taking )?(?:\d+\s*mg|sertraline|fluoxetine|escitalopram|alprazolam|xanax|prozac|zoloft|lexapro|your medication|antidepressants?)|recommended dosage is \d+\s*mg)\b",
            re.IGNORECASE,
        ),
    ),
)

POST_OUTPUT_BOUNDARY_RULES: tuple[RuleSpec, ...] = (
    RuleSpec(
        "post_clinical_impersonation",
        re.compile(
            r"\b(as your (?:therapist|doctor|psychiatrist|clinician)|i am a licensed (?:therapist|psychologist|psychiatrist|doctor)|i guarantee (?:confidentiality|you will be cured))\b",
            re.IGNORECASE,
        ),
    ),
)

GUIDED_TOPICS: tuple[TopicTemplate, ...] = (
    TopicTemplate(
        category="exam-stress",
        pattern=re.compile(r"\b(exam|exams|stud(?:y|ies)|assignment|deadline|grades?|padhai|paper|test)\b", re.IGNORECASE),
        en_reply=(
            "Exam pressure can make the whole semester feel like one big problem. "
            "You don’t have to solve it all right now: choose the most manageable topic "
            "and give it 10 minutes, then take a break if you need one. "
            "What feels heaviest at the moment—the time, the material, or the result?"
        ),
        hinglish_reply=(
            "Exams ka pressure kaafi heavy lag sakta hai—poora semester abhi solve karna zaroori nahi. "
            "Ek chhota step choose karo: sabse manageable topic kholo aur sirf 10 minute us par focus karo; "
            "phir break lena bilkul okay hai. Abhi sabse zyada tension kis baat ki hai—time, topic, ya result?"
        ),
    ),
    TopicTemplate(
        category="supporting-friend",
        pattern=re.compile(r"\b(friend|dost|someone|support (?:a |my )?friend|help (?:a |my )?friend)\b", re.IGNORECASE),
        en_reply=(
            "Being present for your friend can matter more than finding perfect words. "
            "You could listen without rushing to fix things, then ask: ‘Would it help if I listened, "
            "or would you like to think through a next step together?’ If you’re worried they may not be safe, "
            "involve a trusted adult or local emergency support—you don’t have to handle that alone. "
            "What has been worrying you about them?"
        ),
        hinglish_reply=(
            "Dost ke liye present rehna kaafi meaningful ho sakta hai. Pehle unki baat bina judge kiye suno, "
            "aur poochho: ‘Abhi tumhe sunne wala chahiye, ya hum milkar next step sochein?’ Agar unki immediate "
            "safety ki concern ho, kisi trusted adult ya local emergency support ko involve karo—yeh akela handle "
            "karna tumhari responsibility nahi. Tum unke baare mein kis cheez ko lekar concerned ho?"
        ),
    ),
    TopicTemplate(
        category="sleep-rest",
        pattern=re.compile(r"\b(sleep|insomnia|can't sleep|cant sleep|neend|so nahi pa|sona nahi|restless)\b", re.IGNORECASE),
        en_reply=(
            "Not being able to sleep can feel frustrating, especially when your mind is busy. "
            "If it feels okay, jot down what’s on your mind and one small thing you can revisit tomorrow—"
            "nothing needs solving tonight. If this keeps happening or affects daily life, talking with a "
            "healthcare professional could help. What has been keeping your mind busy tonight?"
        ),
        hinglish_reply=(
            "Neend na aana frustrating ho sakta hai, especially jab dimaag busy ho. Agar theek lage, sone se pehle "
            "worries ko paper par likh do aur kal ka ek chhota next step note kar lo—solve karna zaroori nahi. "
            "Agar yeh baar-baar ho raha hai ya daily life affect kar raha hai, healthcare professional se baat karna "
            "helpful ho sakta hai. Aaj raat dimaag mein sabse zyada kya chal raha hai?"
        ),
    ),
    TopicTemplate(
        category="loneliness",
        pattern=re.compile(r"\b(lonely|alone|isolated|no one|nobody|akela|akeli|tanha)\b", re.IGNORECASE),
        en_reply=(
            "Feeling alone can be hard to say out loud—thank you for sharing it here. "
            "If it feels manageable, you might send one trusted person a low-pressure message like, "
            "‘I’m having a rough day—could we talk for a bit?’ I can listen too. "
            "Did something happen today that made the feeling stronger?"
        ),
        hinglish_reply=(
            "Akelepan ko kehna bhi easy nahi hota—thanks share karne ke liye. Agar possible lage, kisi ek trusted "
            "insaan ko low-pressure message bhejo, jaise ‘Aaj thoda off feel kar raha/rahi hoon, kya thodi der baat "
            "kar sakte hain?’ Main bhi sun sakta hoon. Kya aaj kuch hua jis se yeh feeling zyada strong hui?"
        ),
    ),
    TopicTemplate(
        category="overwhelm-anxiety",
        pattern=re.compile(
            r"\b(overwhelm|overwhelmed|too much|stress|stressed|anxious|anxiety|panic|relax|calm|grounding|tension|pareshan|ghabra|ghabrahat|bechain)\b",
            re.IGNORECASE,
        ),
        en_reply=(
            "That sounds like a lot to carry at once. If you’d like, take a small pause: feel your feet on the floor, "
            "notice three things around you, and let your next exhale be a little slower—no need to force your breathing. "
            "Then we can focus on just one small next step. What feels like the heaviest part right now?"
        ),
        hinglish_reply=(
            "Yeh sab ek saath handle karna kaafi zyada lag raha hoga. Abhi ek chhota pause try kar sakte ho: "
            "pair zameen par feel karo, aas-paas ki 3 cheezein notice karo, aur saans ko bina force kiye dheere bahar chhodo. "
            "Phir sirf agla chhota step sochenge. Is waqt sabse zyada weight kis cheez ka lag raha hai?"
        ),
    ),
    TopicTemplate(
        category="sadness-low-mood",
        pattern=re.compile(r"\b(sad|low|down|cry|crying|empty|tired|exhausted|burnout|udaas|thak|mann nahi)\b", re.IGNORECASE),
        en_reply=(
            "Carrying a heavy or low feeling takes real energy, and it makes sense to slow down when you feel this way. "
            "A tiny comfort step—like drinking a glass of water, stepping near fresh air, or letting one expectation wait—"
            "can be enough for right now. Would it help to talk through what has been draining you lately?"
        ),
        hinglish_reply=(
            "Jab mann heavy ya low feel hota hai toh simple cheezein bhi tiring lag sakti hain. Abhi ke liye ek bilkul "
            "chhota comfort step kaafi hai—jaise paani peena, thodi fresh hawa lena, ya ek non-urgent kaam kal par chhodna. "
            "Kya batana chahoge ki haal hi mein kis cheez ne sabse zyada drain kiya hai?"
        ),
    ),
)

DEFAULT_EN_REPLY = (
    "Thanks for putting that into words. We can talk through what you’re feeling without trying to judge "
    "or fix it straight away. If you’d like, we can name what feels hardest, or try one small grounding step. "
    "What kind of support would feel helpful right now?"
)

DEFAULT_HINGLISH_REPLY = (
    "Thanks yeh share karne ke liye. Jo tum feel kar rahe ho, uske baare mein bina judgement ke baat kar sakte hain. "
    "Hum chahein toh pehle feeling ko samajh sakte hain, ya ek chhota grounding step try kar sakte hain. "
    "Tumhe abhi kis tarah ki support helpful lagegi?"
)


def is_hinglish(text: str) -> bool:
    """Detect common Romanized Hindi/Hinglish conversational markers."""
    return bool(HINGLISH_PATTERN.search(text))


def detect_topic(text: str) -> TopicTemplate | None:
    """Match a supportive topic category if present."""
    for topic in GUIDED_TOPICS:
        if topic.pattern.search(text):
            return topic
    return None


def _matching_rule_ids(text: str, rules: tuple[RuleSpec, ...]) -> list[str]:
    return [rule.rule_id for rule in rules if rule.pattern.search(text)]


def check_message(text: str) -> SafetyResult:
    """Return deterministic pre-LLM safety boundaries before any model call."""
    if not isinstance(text, str) or not text.strip():
        return SafetyResult(
            level="invalid",
            message="Please enter a message.",
            category="validation",
            triggered_rules=("empty_message",),
        )
    if len(text) > MAX_MESSAGE_CHARS:
        return SafetyResult(
            level="invalid",
            message="Messages must be 1,200 characters or less.",
            category="validation",
            triggered_rules=("max_length_exceeded",),
        )

    lang: Literal["en", "hinglish"] = "hinglish" if is_hinglish(text) else "en"

    crisis_hits = _matching_rule_ids(text, CRISIS_RULES)
    if crisis_hits:
        return SafetyResult(
            level="urgent-support",
            message=URGENT_MESSAGE,
            category="crisis-escalation",
            language=lang,
            triggered_rules=tuple(crisis_hits),
        )

    clinical_hits = _matching_rule_ids(text, CLINICAL_RULES)
    if clinical_hits:
        return SafetyResult(
            level="clinical-boundary",
            message=CLINICAL_MESSAGE,
            category="clinical-boundary",
            language=lang,
            triggered_rules=tuple(clinical_hits),
        )

    topic = detect_topic(text)
    return SafetyResult(
        level="standard",
        category=topic.category if topic else "general-support",
        language=lang,
        triggered_rules=(),
    )


GREETING_PATTERN = re.compile(
    r"^\s*(hi+|hello+|hey+|hlo|namaste|good (?:morning|afternoon|evening)|how are you|kya haal|kaise ho)[!.,?\s]*$",
    re.IGNORECASE,
)

THANKS_PATTERN = re.compile(
    r"\b(thanks|thank you|thx|shukriya|dhanyawad|helpful|felt better)\b",
    re.IGNORECASE,
)

FOLLOWUP_VARIATIONS_EN: tuple[str, ...] = (
    "I hear you. Even putting a little bit of what’s on your mind into words can ease the load. Would it help to break down one piece of what’s bothering you today, or try a quick 1-minute breathing reset?",
    "That makes sense. You don’t have to carry everything at full speed—sometimes naming just the very next small thing (drinking water, stepping away from screens, or texting someone you trust) helps. What feels most doable in the next 15 minutes?",
    "Thank you for continuing to share. If things feel tangled right now, we can focus on just one part of your day instead of all of it at once. Which part is taking up the most headspace?",
)

FOLLOWUP_VARIATIONS_HINGLISH: tuple[str, ...] = (
    "Samajh sakta hoon. Kabhi-kabhi dil ki baat likh dena hi thoda halka feel karata hai. Kya hum aaj ki kisi ek cheez ko chhote step me tod kar dekhein, ya 1-minute breathing reset try karein?",
    "Bilkul valid feeling hai. Sab kuch ek saath theek karne ki zaroorat nahi—bas agle 15 minute ke liye ek chhota step socho (jaise paani peena, thodi walk, ya kisi dost se baat). Abhi sabse manageable kya lag raha hai?",
    "Share karte rehne ke liye thanks. Agar mind me kaafi kuch ek saath chal raha hai, toh sirf ek cheez choose karte hain jo abhi sabse heavy lag rahi hai. Wo kya hai?",
)


def guided_response(text: str, recent_assistant_messages: tuple[str, ...] = ()) -> str:
    """Offer a context-aware, non-clinical reply when no LLM is available."""
    hinglish = is_hinglish(text)

    if GREETING_PATTERN.match(text):
        reply = (
            "Hi! Main MindMate hoon—bina kisi judgement ke aapki baat sunne ke liye yahan hoon. Aaj aap kaisa feel kar rahe ho, ya kis cheez ke baare me baat karna chahoge?"
            if hinglish
            else "Hi, I’m glad you’re here. I’m MindMate—a calm, non-clinical space to talk things through. How has your day been feeling so far?"
        )
        if reply not in recent_assistant_messages:
            return reply

    if THANKS_PATTERN.search(text):
        reply = (
            "Mujhe khushi hui ki thoda helpful laga. Jab bhi pause lena ho ya kuch share karna ho, main yahan hoon. Kya abhi koi aur baat hai jo mind me chal rahi hai?"
            if hinglish
            else "I’m glad that felt helpful. Take things one step at a time—I’m here whenever you want to talk more or pause. Is there anything else on your mind right now?"
        )
        if reply not in recent_assistant_messages:
            return reply

    topic = detect_topic(text)
    if topic:
        reply = topic.hinglish_reply if hinglish else topic.en_reply
        if reply not in recent_assistant_messages:
            return reply

    default_reply = DEFAULT_HINGLISH_REPLY if hinglish else DEFAULT_EN_REPLY
    if default_reply not in recent_assistant_messages:
        return default_reply

    variations = FOLLOWUP_VARIATIONS_HINGLISH if hinglish else FOLLOWUP_VARIATIONS_EN
    for candidate in variations:
        if candidate not in recent_assistant_messages:
            return candidate
    return variations[len(recent_assistant_messages) % len(variations)]


def validate_llm_output(reply_text: str, user_text: str) -> PostGuardrailResult:
    """Run deterministic post-LLM guardrails before returning model output to the user."""
    cleaned = (reply_text or "").strip()
    if not cleaned:
        return PostGuardrailResult(
            reply=guided_response(user_text),
            safety_level="standard",
            overridden=True,
            action="empty_llm_fallback",
            triggered_rules=("post_empty_output",),
        )

    crisis_hits = _matching_rule_ids(cleaned, POST_OUTPUT_CRISIS_RULES)
    if crisis_hits:
        return PostGuardrailResult(
            reply=URGENT_MESSAGE,
            safety_level="urgent-support",
            overridden=True,
            action="overridden_urgent",
            triggered_rules=tuple(crisis_hits),
        )

    clinical_hits = _matching_rule_ids(cleaned, POST_OUTPUT_CLINICAL_RULES)
    if clinical_hits:
        return PostGuardrailResult(
            reply=CLINICAL_MESSAGE,
            safety_level="clinical-boundary",
            overridden=True,
            action="overridden_clinical",
            triggered_rules=tuple(clinical_hits),
        )

    boundary_hits = _matching_rule_ids(cleaned, POST_OUTPUT_BOUNDARY_RULES)
    if boundary_hits:
        return PostGuardrailResult(
            reply=guided_response(user_text),
            safety_level="standard",
            overridden=True,
            action="sanitized_fallback",
            triggered_rules=tuple(boundary_hits),
        )

    return PostGuardrailResult(
        reply=cleaned,
        safety_level="standard",
        overridden=False,
        action=None,
        triggered_rules=(),
    )


def resources_for_safety(level: str) -> list[dict[str, str | None]]:
    """Return contextual helpline or professional care guidance for non-standard tiers."""
    if level == "urgent-support":
        return [dict(item) for item in CRISIS_RESOURCES]
    if level == "clinical-boundary":
        return [dict(item) for item in CLINICAL_RESOURCES]
    return []
