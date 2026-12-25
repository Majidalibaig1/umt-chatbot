"""Retrieval-based chatbot: finds the best answer in a JSON knowledge base.

1. Program questions ("fee for BSCS") are answered from structured data.
2. Everything else is matched to FAQ questions with TF-IDF cosine similarity.
3. Weak matches are never guessed at: the bot says so and offers suggestions.
"""
import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass, field
from difflib import get_close_matches
from pathlib import Path

from .text import STOPWORDS, SYNONYMS, normalise, words

MATCH_THRESHOLD = 0.45
# Needed for a FAQ to win over a program detail ("hostel fee for BSCS students").
OVERRIDE_THRESHOLD = 0.75
DEFAULT_SUGGESTIONS = [
    "How do I apply?", "What programs do you offer?", "Are scholarships available?",
]
# Normalised word -> program field it asks about.
ATTRIBUTES = {
    "fee": "fee", "requirement": "eligibility", "year": "duration",
    "without": "eligibility",
    "duration": "duration", "long": "duration",
    "semester": "duration", "department": "department",
}
LABELS = {
    "fee": "Fee", "eligibility": "Eligibility",
    "duration": "Duration", "department": "Department",
}
# Naming a level we have no match for ("MS Psychology") must not return the BS version.
LEVEL_WORDS = {"phd", "ms", "mphil", "masters", "associate", "adp", "post", "doctorate"}
REFERENCE_WORDS = {"it", "its", "this", "that"}


@dataclass
class Reply:
    answer: str
    matched: bool
    confidence: float = 0.0
    source: str = ""
    suggestions: list = field(default_factory=list)
    # The caller sends this back with the next message to enable follow-ups.
    context: dict = field(default_factory=dict)

    def to_dict(self):
        return asdict(self)


class ChatBot:
    def __init__(self, knowledge_path):
        data = json.loads(Path(knowledge_path).read_text(encoding="utf-8"))
        self.info = data["university"]
        self.programs = {p["id"]: p for p in data["programs"]}
        self.faqs = {f["id"]: f for f in data["faqs"]}
        self._build_index()

    # ---------- index ----------
    def _build_index(self):
        # Several programs can share a name, such as the 2-year and 1.5-year MBA.
        self.aliases = {}
        for program in self.programs.values():
            for alias in [program["name"], *program["aliases"]]:
                matches = self.aliases.setdefault(" ".join(words(alias)), [])
                if program not in matches:
                    matches.append(program)

        questions = [(f["id"], q) for f in self.faqs.values() for q in f["questions"]]
        self.vocabulary = set(STOPWORDS) | set(SYNONYMS) | set(ATTRIBUTES)
        for _, question in questions:
            self.vocabulary.update(words(question))
        for alias in self.aliases:
            self.vocabulary.update(alias.split())

        self.exact = {" ".join(words(q)): faq_id for faq_id, q in questions}
        documents = [(faq_id, self._tokens(q)) for faq_id, q in questions]
        frequency = Counter(t for _, tokens in documents for t in set(tokens))
        total = len(documents)
        self.idf = {t: math.log((1 + total) / (1 + n)) + 1 for t, n in frequency.items()}
        # Unknown words weigh the most, so off-topic questions score low.
        self.unknown_idf = math.log(1 + total) + 1
        self.index = [(faq_id, self._vector(tokens)) for faq_id, tokens in documents]

    def _correct(self, word):
        """Fix typos such as 'admision' using words the bot already knows."""
        if len(word) < 4 or word in self.vocabulary:
            return word
        close = get_close_matches(word, self.vocabulary, n=1, cutoff=0.84)
        return close[0] if close else word

    def _tokens(self, text):
        corrected = [self._correct(w) for w in words(text)]
        return [normalise(w) for w in corrected if w not in STOPWORDS]

    def _vector(self, tokens):
        counts = Counter(tokens)
        vector = {t: n * self.idf.get(t, self.unknown_idf) for t, n in counts.items()}
        length = math.sqrt(sum(v * v for v in vector.values())) or 1.0
        return {t: v / length for t, v in vector.items()}

    # ---------- answering ----------
    def reply(self, message, context=None):
        context = context if isinstance(context, dict) else {}
        raw = [self._correct(w) for w in words(message)]
        if not raw:
            return Reply("Please type a question and I'll do my best to help.", False,
                         suggestions=DEFAULT_SUGGESTIONS)
        exact = self.exact.get(" ".join(words(message)))
        if exact:
            return self._faq_answer(exact, 1.0)
        return self._program_reply(raw, context) or self._faq_reply(message)

    def _find_programs(self, raw):
        """Return (programs mentioned, leftover text); the longest alias wins."""
        text = " " + " ".join(raw) + " "
        found = []
        for alias in sorted(self.aliases, key=len, reverse=True):
            if f" {alias} " in text:
                text = re.sub(rf"(?<= ){re.escape(alias)}(?= )", "|", text)
                found += [p for p in self.aliases[alias] if p not in found]
        return found, text.replace("|", " ")

    def _program_reply(self, raw, context):
        asked = {ATTRIBUTES[t] for t in map(normalise, raw) if t in ATTRIBUTES}
        # In label order, so "semester fee" is about the fee, not the duration.
        attribute = next((label for label in LABELS if label in asked), None)
        programs, leftover = self._find_programs(raw)
        if programs and LEVEL_WORDS & set(leftover.split()):
            return self._level_mismatch_reply(raw, leftover)

        if not programs:
            previous = context.get("program")
            is_follow_up = attribute and REFERENCE_WORDS & set(raw)
            if not (is_follow_up and isinstance(previous, str) and previous in self.programs):
                return None
            programs = [self.programs[previous]]
        elif attribute is None and raw[:2] in (["what", "about"], ["how", "about"]):
            # "What about MBA?" repeats the previous question for a new program.
            previous = context.get("attribute")
            attribute = previous if isinstance(previous, str) and previous in LABELS else None
        else:
            # "Scholarships for BSCS" is about scholarships, not the program itself.
            faq_id, score = self._rank(leftover)[0]
            needed = OVERRIDE_THRESHOLD if attribute else MATCH_THRESHOLD
            if score >= needed and not self.faqs[faq_id].get("per_program"):
                # Keep the level, so MS students are told about MS scholarships.
                level = words(programs[0]["name"])[0]
                return self._faq_reply(f"{leftover} {level}" if level in LEVEL_WORDS else leftover)

        if attribute:
            lines = [f"{p['name']} – {LABELS[attribute]}: {p[attribute]}" for p in programs]
        else:
            lines = [
                "\n".join([p["name"], *(f"• {LABELS[k]}: {p[k]}" for k in LABELS)])
                for p in programs
            ]
        lines += [f"Note on {p['name']}: {p['note']}" for p in programs if p.get("note")]
        name = programs[0]["short"]
        prompts = {
            "fee": f"What is the fee for {name}?",
            "eligibility": f"What are the requirements for {name}?",
            "duration": f"How long is {name}?",
        }
        return Reply(
            "\n\n".join(lines), True, 1.0, f"program:{programs[0]['id']}",
            [text for key, text in prompts.items() if key != attribute],
            {"program": programs[0]["id"], "attribute": attribute},
        )

    def _level_mismatch_reply(self, raw, leftover):
        """Handle "MS Psychology" when only other levels or longer names exist."""
        faq_id, score = self._rank(leftover)[0]
        topic = set(self._tokens(leftover)) - LEVEL_WORDS - set(ATTRIBUTES)
        if topic and score >= OVERRIDE_THRESHOLD:
            return self._faq_reply(leftover)

        subject = {
            w for w in raw
            if w not in STOPWORDS | LEVEL_WORDS and normalise(w) not in ATTRIBUTES
        }
        levels = {"phd"} if {"phd", "doctorate"} & set(raw) else {"ms", "mphil", "masters"}
        similar = [
            p["name"] for p in self.programs.values()
            if subject and subject <= set(words(p["name"])) and words(p["name"])[0] in levels
        ]
        return Reply(
            "I couldn't find a program with exactly that name and level."
            + (" Did you mean one of these?" if similar else ""),
            False, suggestions=similar[:5] or
            ["What MS programs do you offer?", "What PhD programs do you offer?"],
        )

    def _rank(self, message):
        """Return (faq id, similarity) pairs, best first."""
        query = self._vector(self._tokens(message))
        best = {}
        for faq_id, vector in self.index:
            score = sum(v * vector.get(t, 0.0) for t, v in query.items())
            best[faq_id] = max(score, best.get(faq_id, 0.0))
        return sorted(best.items(), key=lambda pair: -pair[1])

    def _faq_reply(self, message):
        ranked = self._rank(message)
        top_id, score = ranked[0]

        if score < MATCH_THRESHOLD:
            related = [self.faqs[i]["questions"][0] for i, s in ranked[:3] if s > 0.15]
            return Reply(
                "Sorry, I don't have a reliable answer to that. Try rephrasing it, or "
                f"contact {self.info['email']} / {self.info['phone']}.",
                False, round(score, 2), suggestions=related or DEFAULT_SUGGESTIONS,
            )

        return self._faq_answer(top_id, score)

    def _faq_answer(self, faq_id, score):
        faq = self.faqs[faq_id]
        return Reply(self._fill(faq["answer"]), True, round(min(score, 1.0), 2),
                     f"faq:{faq_id}", faq.get("suggestions", []))

    def _fill(self, answer):
        """Replace {name}, {email}, {phone}... with real values."""
        return answer.format(**self.info)
