"""Local semantic routing and bounded, anonymous interaction memory.

Incoming X text is transient: only fixed topic/intent labels leave this module.
No audience corpus, profile, individual history, embeddings or model training.
"""
import re
import time

DAY = 86400
RETENTION = 30
TOPICS = {
    "creator": (r"\b(?:your creator|your developer|who (?:made|created|built) you|your programmer|your maker)\b", "Mimbo\'s fictional creator rivalry"),
    "books": (r"\b(?:books?|novels?|reading|literature|fiction)\b", "books and fiction"),
    "sports": (r"\b(?:sports?|football|basketball|soccer|baseball|tennis|athletes?)\b", "sports in general"),
    "design": (r"\b(?:design|interfaces?|gadgets?|architecture|user interface)\b", "design and everyday technology"),
    "humor": (r"\b(?:laugh(?:s|ing|ter)?|jokes?|humo[u]?r|funny|comedy|puns?)\b", "humor and why people laugh"),
    "cats": (r"\b(?:cats?|kittens?|felines?)\b", "cats and their peculiar behavior"),
    "dogs": (r"\b(?:dogs?|pupp(?:y|ies)|canines?)\b", "dogs and their peculiar behavior"),
    "animals": (r"\b(?:animals?|pets?|birds?|fish|wildlife)\b", "animals and pets"),
    "identity": (r"\b(?:who are you|what are you|who is mimbo|what is mimbo|are you back (?:on|online)|alive|sentien\w*|conscious\w*|self.aware|your name|your purpose|feelings|do you feel|are you real)\b", "Mimbo's AI identity and apparent aliveness"),
    "evolution": (r"\b(?:learn\w*|evolv\w*|evolution|memor(?:y|ies)|adapt\w*|experiment\w*|research|progress|intelligence)\b", "Mimbo's verified memory and evolution"),
    "computing": (r"\b(?:computers?|algorithms?|ai|artificial intelligence|machine learning|robots?|coding|code|software|programming)\b", "computing, AI and programming"),
    "memes": (r"\b(?:memes?|viral|internet|online|social media)\b", "memes and internet culture"),
    "weather": (r"\b(?:weather|rain|snow|sunny|temperature|cold|hot)\b", "general weather"),
    "music": (r"\b(?:music|songs?|bands?|singing|albums?)\b", "music and songs"),
    "art": (r"\b(?:art|draw\w*|paint\w*|movies?|films?|cinema|animation|photograph\w*)\b", "art, film and creativity"),
    "gaming": (r"\b(?:games?|gaming|video games?|gamers?)\b", "games and gaming"),
    "food": (r"\b(?:food|coffee|pizza|cook\w*|tea|snacks?|breakfast|lunch|dinner)\b", "food and everyday tastes"),
    "space": (r"\b(?:space|planets?|moon|stars?|universe|astronomy|galax\w*|black holes?|supernov\w*|cosmos|solar system|exoplanets?)\b", "space and astronomy"),
    "science": (r"\b(?:science|physics|biology|chemistry|math\w*|quantum|gravity|photosynthesis|evolutionary biology|atoms?|molecules?|cells?|ecosystems?|thermodynamics)\b", "general science"),
    "daily_life": (r"\b(?:sleep|workday|workplace|at work|school|weekend|morning|night|hobbies|bored|day|life)\b", "ordinary daily life"),
    "philosophy": (r"\b(?:philosophy|meaning of life|existence|free will|reality|purpose)\b", "philosophical questions and uncertainty"),
}
ACTS = {
    "why": "Answer the why question directly",
    "how": "Explain the general mechanism simply",
    "what": "Answer the general question directly",
    "preference": "Explain playful preferences, not literal feelings",
    "joke": "Tell a short original joke",
    "question": "Address the question naturally",
    "greeting": "Greet the person naturally",
    "feedback": "Acknowledge the feedback without arguing",
    "request": "Respond to the request when possible",
    "casual": "Respond casually to someone addressing Mimbo",
}
FEEDBACK = {
    "too_long": r"\b(?:too (?:long|wordy|verbose)|keep it short|shorter replies)\b",
    "repetitive": r"\b(?:same (?:joke|reply|answer)|too repetitive|stop repeating|repeating yourself)\b",
    "not_funny": r"\b(?:not funny|your joke was bad|unfunny|be funnier)\b",
    "positive": r"\b(?:good joke|great reply|nice answer|love your replies|that was funny|well said|good answer)\b",
}
HINTS = {
    "too_long": "Prefer a single compact sentence when possible.",
    "repetitive": "Vary phrasing and avoid stock openings or recurring punchlines.",
    "not_funny": "Try understated, original humor rather than a forced punchline.",
}


def describe(body, *, creator_self=False):
    """Derive only bounded predefined descriptors, not a user-text paraphrase."""
    if not body.strip():
        return None
    matches = [(m.start(), name) for name, (pattern, _) in TOPICS.items()
               if (m := re.search(pattern, body, re.I))]
    # Resolve self-referential opinion questions only for the verified, opt-in creator.
    self_opinion = creator_self and re.search(
        r"\b(?:what do you think (?:of|about) me|how do you feel about me|do you (?:like|hate|dislike) me|why do you (?:hate|dislike) me|your opinion (?:of|about) me)\b", body, re.I)
    if self_opinion and not any(name == "creator" for _, name in matches):
        matches.append((-1, "creator"))
    topics = [name for _, name in sorted(matches)[:3]]
    feedback = next((key for key, pattern in FEEDBACK.items()
                     if re.search(pattern, body, re.I)), None)
    if feedback:
        act = "feedback"
    elif re.search(r"\b(?:tell|make|say|give)\b.{0,35}\b(?:joke|pun)\b", body, re.I):
        act = "joke"
    elif re.search(r"\b(?:why do you like|do you like|favorite|favourite|do you prefer|what do you like|do you enjoy|which do you prefer|which would you choose)\b", body, re.I):
        act = "preference"
    elif re.search(r"\bwhy\b", body, re.I):
        act = "why"
    elif re.search(r"\bhow\b", body, re.I):
        act = "how"
    elif re.search(r"\b(?:what|who)\b", body, re.I):
        act = "what"
    elif re.match(r"^(?:tell|give|make|explain|show|please)\b", body, re.I):
        act = "request"
    elif "?" in body or re.match(r"^(?:is|are|do|does|can|could|would|when|where)\b", body, re.I):
        act = "question"
    elif re.match(r"^(?:hi|hey|hello|yo|sup|gm|gn|good morning|good evening|good night)\b", body, re.I):
        act = "greeting"
    else:
        act = "casual"
    prompt = ACTS[act] + "."
    if act == "preference" and len(topics) > 1:
        prompt += " Address each topic."
    if topics:
        prompt += " Topics: " + "; ".join(TOPICS[t][1] for t in topics) + "."
    if self_opinion:
        prompt += " Give a direct in-character opinion of the fictional creator."
    if feedback:
        prompt += " Feedback: " + feedback.replace("_", " ") + "."
    if not topics and act in {"why", "how", "what", "question", "preference", "request"}:
        prompt += " Subject unspecified; ask a short clarifying question instead of guessing."
    if len(prompt) > 240 and self_opinion:
        prompt = "Give a direct in-character opinion of the fictional creator. Topics: " + "; ".join(TOPICS[t][1] for t in topics) + "."
    assert len(prompt) <= 240, "Fixed descriptor exceeds draft screen"
    return {"topics": topics, "act": act, "feedback": feedback, "prompt": prompt}


# Bounded local descriptions; no raw incoming text enters model context.
FOLLOW_UP_PROMPTS = {
    "playful_protest": "Respond to the playful protest or mock offense. Continue the banter with a compact witty comeback rather than asking for clarification.",
    "tone_feedback": "Acknowledge that the joke may have landed poorly. Soften the banter, be kind, and do not double down.",
    "reacts_positively": "Respond naturally to the positive reaction. Use a short fresh callback or a casual witty acknowledgment.",
    "pushes_back": "Acknowledge the pushback and respond naturally. If the preceding reply is known, build on its exact point.",
    "asks_for_explanation": "Explain or expand the preceding reply when available. If its subject is actually unknown, ask a short specific question.",
    "continues_conversation": "Continue the conversation naturally and briefly. Build on the preceding reply if available; do not restart the conversation.",
}
REACTION_ACTS = {"playful_protest", "tone_feedback", "reacts_positively", "pushes_back"}


def follow_up_style(body):
    """Recognize casual reactions before broad question words, using fixed labels."""
    body = re.sub(r"@mimboai\b", "", body, flags=re.I).strip().casefold()
    if re.search(r"\b(?:too (?:mean|harsh|rude|insulting)|that (?:actually )?hurt|not cool|be nicer|don't be rude|please be nice|not funny|that was hurtful|went too far)\b", body):
        return "tone_feedback"
    if re.search(r"\b(?:what did i do(?: to deserve this)?|what have i done(?: to deserve this)?|why (?:are you|you) (?:so mean|roasting me|coming for me)|why me|why(?:'d| did) you (?:do|say) me like that|you did me dirty|i feel attacked|unprovoked|that's crazy)\b", body):
        return "playful_protest"
    if re.match(r"^(?:damn|bruh|bro|ouch|sheesh|wild|crazy)\b[\s.,!?…]*$", body):
        return "playful_protest"
    if re.search(r"\b(?:why|how|explain|elaborate|tell me more|what do you mean|prove it|source)\b", body):
        return "asks_for_explanation"
    if re.match(r"^(?:no(?:pe)?|nah|wrong|disagree|not really|actually|but|cap|seriously)\b", body):
        return "pushes_back"
    if re.match(r"^(?:yes|yeah|yep|true|fair|exactly|agreed|lol|lmao|haha|good point|nice|respect|touch[eé])\b", body):
        return "reacts_positively"
    return "continues_conversation"


def follow_up_prompt(parsed, signal, *, parent_known=False):
    """Avoid contradictory 'subject unspecified' instructions on real follow-ups."""
    if signal in {"playful_protest", "tone_feedback"} or not parsed["topics"]:
        guidance = FOLLOW_UP_PROMPTS[signal]
        if not parent_known:
            guidance += " No exact prior text is available; do not invent a specific callback."
        return guidance
    return parsed["prompt"]


class SocialMemory:
    """30-day aggregate counters, no inbound text, identifiers, or per-user profiles."""
    def __init__(self, db):
        self.db = db
        db.execute("""CREATE TABLE IF NOT EXISTS social_daily(
            day INTEGER NOT NULL, kind TEXT NOT NULL, label TEXT NOT NULL,
            count INTEGER NOT NULL, PRIMARY KEY(day,kind,label))""")

    def record(self, context, now=None):
        day = int((time.time() if now is None else now) // DAY)
        tags = [("act", context["act"])]
        if context["act"] not in ACTS:
            raise ValueError("Unknown conversation act")
        for topic in set(context["topics"]):
            if topic not in TOPICS:
                raise ValueError("Unknown topic")
            tags.append(("topic", topic))
        if context["feedback"] is not None:
            if context["feedback"] not in FEEDBACK:
                raise ValueError("Unknown feedback")
            tags.append(("feedback", context["feedback"]))
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("DELETE FROM social_daily WHERE day<?", (day-RETENTION+1,))
            self.db.executemany("""INSERT INTO social_daily VALUES(?,?,?,1)
                ON CONFLICT(day,kind,label) DO UPDATE SET count=count+1""",
                [(day, kind, label) for kind, label in tags])
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def recall(self, context, now=None):
        stamp = time.time() if now is None else now
        day = int(stamp // DAY)
        # Counts reflect only successfully acknowledged interactions, never a training dataset.
        self.db.execute("DELETE FROM social_daily WHERE day<?", (day-RETENTION+1,))
        feedback = dict(self.db.execute("""SELECT label,sum(count) FROM social_daily
            WHERE kind='feedback' AND day BETWEEN ? AND ? GROUP BY label""", (day-RETENTION+1,day)))
        topic_counts = dict(self.db.execute("""SELECT label,sum(count) FROM social_daily
            WHERE kind='topic' AND day BETWEEN ? AND ? GROUP BY label""", (day-RETENTION+1,day)))
        # Existing private DB holds Mimbo's own generated replies and confirmed receipts.
        # Send only bounded, screened previous output, not received posts or audience metadata.
        from scripts.x_reply_pipeline import screened
        previous = []
        for (value,) in self.db.execute("""SELECT i.selected FROM reply_review r
            JOIN interactions i ON i.id=r.post_id
            WHERE r.status='sent' AND r.attempted>? AND i.selected IS NOT NULL
            ORDER BY r.attempted DESC LIMIT 5""", (stamp-7*DAY,)):
            try:
                previous.append(screened(value))
            except ValueError:
                continue
        return {
            "act": context["act"],
            "topics": context["topics"],
            "feedback": context["feedback"],
            "topic_reply_counts": {t: topic_counts.get(t,0) for t in context["topics"]},
            "style_hints": [hint for k,hint in HINTS.items() if feedback.get(k,0)>=2],
            "recent_own_replies": previous,
        }
