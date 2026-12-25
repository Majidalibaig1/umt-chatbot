"""Small text-processing helpers (standard library only)."""
import re

STOPWORDS = set(
    """a an the is are am was were be been do does did can could would should will
    shall may might i you he she we they me my your our their of in on at to for
    from by with and or but if so as any some there here have has had get got
    what which who whom how when why tell please know want need like
    about give show it its this that these those just also much many
    s m re ve ll d t u ur umt university uni student students""".split()
)

# Every word on the left is treated as if the user had typed the word on the right.
SYNONYMS = {
    "tuition": "fee", "cost": "fee", "price": "fee", "charge": "fee",
    "payment": "pay", "submit": "pay",
    "enroll": "admission", "enrol": "admission", "enrollment": "admission",
    "apply": "admission", "application": "admission", "join": "admission",
    "register": "admission",
    "eligibility": "requirement", "eligible": "requirement",
    "criteria": "requirement", "qualification": "requirement", "require": "requirement",
    "course": "program", "degree": "program", "major": "program",
    "programme": "program", "study": "program",
    "accommodation": "hostel", "dorm": "hostel", "dormitory": "hostel",
    "housing": "hostel", "residence": "hostel",
    "financial": "scholarship", "aid": "scholarship", "funding": "scholarship",
    "bus": "transport", "shuttle": "transport", "transportation": "transport",
    "located": "location", "address": "location", "map": "location",
    "phone": "contact", "email": "contact", "call": "contact", "helpline": "contact",
    "deadline": "date", "closing": "date", "last": "date",
    "result": "grade", "gpa": "grade", "cgpa": "grade", "mark": "grade",
    "timing": "hour", "time": "hour", "open": "hour",
    "job": "career", "internship": "career", "placement": "career",
    "foreign": "international", "foreigner": "international", "overseas": "international",
    "society": "club", "wireless": "wifi", "internet": "wifi",
    "hey": "hello", "hi": "hello", "salam": "hello", "thank": "thanks",
    "goodbye": "bye",
}


def stem(word):
    """Strip common plural endings; enough for matching short questions."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def words(text):
    text = text.lower().replace("wi-fi", "wifi").replace("pharm-d", "pharmd")
    text = re.sub(r"\b(ph|m|b)\.\s?(d|phil|com|arch)\b", r"\1\2", text)  # "Ph.D." -> "phd"
    return re.findall(r"[a-z0-9]+", text)


def normalise(word):
    root = stem(word)
    # Synonyms are looked up both ways so "thanks" and "fees" both work.
    return SYNONYMS.get(word, SYNONYMS.get(root, root))
