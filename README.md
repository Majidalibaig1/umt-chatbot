# UMT Information Chatbot

A web chatbot that answers questions about the University of Management and
Technology (UMT), Lahore: admissions, fees for 235 programs, scholarships,
hostels, exams and campus life. It runs locally with Python and Flask, and needs
no API key, model download or database.

> **Unofficial student project.** It is not affiliated with or endorsed by UMT.
> The information was collected from UMT's public website on 25 December 2026
> and will go out of date. Confirm fees, dates and policies with UMT.

## Features

- Understands reworded questions, common synonyms and small typos
- Answers fee, eligibility and duration questions for each program
- Handles follow-ups: "Fee for BSCS?" → "What about MBA?" → "How long is it?"
- Says when it doesn't know instead of guessing, and suggests other questions
- Web page with light and dark themes, a terminal version and a JSON API

## Run it

Requires Python 3.10 or newer.

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. To chat in the terminal instead, run `python cli.py`.

Run the tests with `python -m unittest`.

## Update the data

Edit `data/knowledge.json` and restart the app. No code changes are needed, so
you can also replace it with another university's data. Update `last_checked`
whenever you re-check the facts.

| Section | Contents |
| --- | --- |
| `university` | Name, contacts, address and the date the data was checked |
| `programs` | Name, `short` name, `aliases`, department, fee, duration, eligibility, optional `note` |
| `faqs` | Example `questions`, one `answer`, optional `suggestions` and `source` link |

```json
{
  "id": "parking",
  "questions": ["Is there parking on campus?", "What are the parking timings?"],
  "answer": "Yes, from 7:00 am to 9:30 pm. Questions? Email {email}."
}
```

Answers can use `{name}`, `{email}`, `{phone}`, `{website}`, `{address}` and
any other field in `university`. Set `"per_program": true` on general FAQs whose answer
differs by program, such as fees.

Add more example questions to improve matching. Extra synonyms go in
`chatbot/text.py`.

## How it works

1. The message is split into words, typos are corrected, and synonyms are merged
   (`tuition` → `fee`).
2. If it names a program, the answer comes from that program's data, unless the
   question is clearly about another topic, such as scholarships.
3. Otherwise it is compared with every FAQ question using TF-IDF and cosine
   similarity.
4. If the best score is below `MATCH_THRESHOLD` (0.45), the bot says it doesn't
   know and gives contact details.

This is a retrieval chatbot, not a generative one: it only returns answers
written in the knowledge file. It understands English only.

## Data sources

- [Fee structure](https://admissions.umt.edu.pk/fee.aspx) and
  [admission criteria](https://admissions.umt.edu.pk/Admission-Criteria.aspx)
- [Spring 2027 admission schedule](https://admissions.umt.edu.pk/Admissions-Schedule.aspx)
- [Academic calendar 2026–27](https://www.umt.edu.pk/org/Academic-Calendar/Academic-Calendar-2026-27.aspx)
- UMT's 2026 undergraduate and graduate guides, and the 2025–26 undergraduate
  handbook (linked in the `source` fields of `data/knowledge.json`)

14 programs are missing from UMT's criteria page under the same name, so the bot
says their eligibility isn't listed.

## API

`POST /api/chat`

```json
{"message": "What is the fee for BSCS?", "context": {}}
```

```json
{
  "answer": "BS Computer Science – Fee: PKR 2,290,000 in total (tentative), paid as PKR 143,125 per quarter",
  "matched": true,
  "confidence": 1.0,
  "source": "program:bs-computer-science",
  "suggestions": ["What are the requirements for BSCS?", "How long is BSCS?"],
  "context": {"program": "bs-computer-science", "attribute": "fee"}
}
```

Send the returned `context` with the next message to support follow-ups.
Messages are limited to 500 characters.

## Project structure

```
app.py                Web server and API
cli.py                Terminal chat
chatbot/engine.py     Matching and answers
chatbot/text.py       Tokenising, stop words and synonyms
data/knowledge.json   UMT data
templates/, static/   Web page
tests/                Unit tests
```

`python app.py` uses Flask's development server. For deployment, use a
production WSGI server such as Waitress or Gunicorn (`app:app`).

## License

[MIT](LICENSE)
