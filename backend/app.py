#run the app.py file first
# for frontend use "python -m http.server 8000" in the terminal
#the app will open in the http://localhost:8000/index.html

from flask import Flask, request, jsonify
import requests, re, time
from flask_cors import CORS
import random

app = Flask(__name__)
CORS(app)

BOOK_SOURCES = {
    "Alice": "https://www.gutenberg.org/files/11/11-0.txt",
    "PeterRabbit": "https://www.gutenberg.org/cache/epub/1484/pg1484.txt"
}

# backoff for fetch

def fetch_with_backoff(url):
    delay = 1
    for attempt in range(5):
        try:
            r = requests.get(url, timeout=10)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        time.sleep(delay)
        delay *= 2
    return None



#text Cleaning

def clean_text(raw):
    if not raw:
        return ""

    # remove Gutenberg header and footer
    raw = re.sub(r"(?s).*?(\*\*\* START OF.*?\*\*\*)", "", raw)
    raw = re.sub(r"(?s)(\*\*\* END OF.*?\*\*\*).*", "", raw)

    # remove lines with metadata, tables of contents, chapter titles
    raw = re.sub(r'\[.*?Illustration.*?\]', '', raw)
    raw = re.sub(r'CHAPTER [A-Z0-9]+.*', '', raw)
    raw = re.sub(r'THE PROJECT GUTENBERG.*', '', raw)
    raw = re.sub(r'MILLENNIUM FULCRUM EDITION.*', '', raw)
    raw = re.sub(r'Contents.*', '', raw)

    # remove extra whitespace
    raw = re.sub(r"\s+", " ", raw).strip()

    return raw


# Load book

@app.route("/load_book", methods=["GET"])
def load_book():
    book = request.args.get("book")
    url = BOOK_SOURCES.get(book)

    if not url:
        return jsonify({"error": "Invalid book"}), 400

    raw = fetch_with_backoff(url)
    cleaned = clean_text(raw)
    # Truncate cleaned text to 9,000 characters
    return jsonify({"text": cleaned[:9000]})


# summary

@app.route("/summarize", methods=["POST"])
def summarize():
    text = request.json.get("text", "")

    # truncate to 9000 chars
    text = text[:9000]

    # break into sentences
    sentences = re.split(r'[.!?]', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 0]

    # extract key early sentences for context
    key_points = sentences[:8]
    raw_summary = " ".join(key_points)
    words = raw_summary.split()

    # hard length limit  under 100 words
    limited = " ".join(words[:100])

    # required persona
    final_summary = (
        "Here is a friendly and concise summary written for children:\n\n"
        + limited.strip()
        + "."
    )

    return jsonify({"summary": final_summary})

#creative generation

@app.route("/generate", methods=["POST"])
def generate():
    data = request.json
    text = data.get("text", "")
    prompt = data.get("prompt", "")

    if not text:
        return jsonify({"error": "No text loaded"}), 400


    # extract words from the book text
    words = text.split()

    # filter words
    valid_words = [
        w for w in words
        if len(w) > 4 and w.isalpha()
    ]

    # valid words
    if len(valid_words) < 20:
        style_words = words[:30]
    else:
        # sample words from the book
        style_words = random.sample(valid_words[:800], 30)

    # pick 3 words to mimic the book's vocabulary
    picked_words = random.sample(style_words, 3)

    #  4–5 sentence generation
    # it is very confusing to match with the random word generation
    sentences = [
        f"Here is a small new scene based on your request: {prompt}.",
        f"\nThe characters are still on their way, and they see something that is called '{picked_words[0]}', and that makes them think a bit.",
        f"The environment around them is {random.choice(['calm', 'bright', 'warm'])},  just like in the book.",
        f"They also see '{picked_words[1]}', and it makes the scene feel gentle and familiar.",
        f"At the end a little feeling of '{picked_words[2]}' stays with them just like in the original tale."
    ]

    # return 4–5 sentences
    output = " ".join(sentences[: random.randint(4, 5)])

    return jsonify({"output": output})



if __name__ == "__main__":
    app.run(port=5000, debug=True)
