from flask import Flask, make_response, request
import json, re
from nltk.corpus import stopwords, wordnet
import nltk
from sqlalchemy import create_engine, text
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

# --- AI governance controls (Lab 7) ---
from app.assistant import handle_request
from app.audit_logger import AuditLogger

audit_logger = AuditLogger("audit.log")

# ngrok.exe http -host-header=rewrite localhost:5000
stop_words = set(stopwords.words("english"))
stop_words.update([
    "don't", "didn't", "doesn't", "can't", "couldn't", "could've", "i'm",
    "i've", "isn't", "there's", "wasn't", "wouldn't", "a", "also"
])


app = Flask(__name__)


unidentified = {
    "interest": {
        "keywords": [
            "long", "time", "getting back", "interest rate", "rate of interest", "percentage", "percentage rate"
        ],
        "questions": [
            "How long does it take for getting my interest?", "When do mutual funds pay interest?", "When will I get my interest?"
        ],
        "answers": [
            "Typically, six months is too short a period to judge a scheme and its returns. Ideally, investors should give the fund manager three to five years",
            "Generally, funds that generate dividends or interest must make distributions to shareholders atleast once a year.",
            "Mututal funds are not deposits and they do not pay interest. Mutual funds invest in securities and generate capital appreciation"
        ]
    },
    "amount": {
        "keywords": ["maximum limit", "highest", "minimum amount", "maximum amount", "maximum", "investment", "capital", "average", "average amount"],
        "questions": ["How much is the maximum amount to invest?", "What is the minimum amount?", "What is the average fee for mutual funds"],
        "answers": [
            "There is no limit to the maximum amount, you can invest in a mutual fund",
            "You can start investing in SIP (Systematic Investment Plan) with a minimum amount of 500 Rupees only.",
            "The expense ratio varies from fund to fund but it's typically composed of the following fees: Hiring Cost (0.5%) and Assets (2%)"
        ]
    },
    "safety": {
        "keywords": ["safe", "safety", "security", "secure", "protected", "protection", "under protection", "defence", "safeness"],
        "questions": ["Is it safe?", "Are mutual fund protected"],
        "answers": [
            "We invest money with the primary objective of making positive returns through them. Though mutual fund is considered as a safe way of investing for return, the underlying fact is that none of the mutual funds are safe though all mutual funds are safe.",
            "No, mutual funds generally aren't covered by the Securities Investor Protection Corporation unless they are held in a brokerage account. But don't panic: The funds are subject to very strict regulations that protect your money."
        ]
    },
}


def penn_to_wn(tag):
    """ Convert between a Penn Treebank tag to a simplified Wordnet tag """
    if tag.startswith('N'):
        return 'n'
    if tag.startswith('V'):
        return 'v'
    if tag.startswith('J'):
        return 'a'
    if tag.startswith('R'):
        return 'r'
    return None


def tagged_to_synset(word, tag):
    wn_tag = penn_to_wn(tag)
    if wn_tag is None:
        return None
    try:
        return wordnet.synsets(word, wn_tag)[0]
    except Exception:
        return None


def insert_to_db(qt, q, a):
    # GOVERNANCE FIX: parameterized query (no SQL injection); q is already PII-masked
    con = create_engine("mysql+pymysql://root:@127.0.0.1:3306/cb")
    with con.begin() as conn:
        conn.execute(
            text("insert into `legionzbot` (`query`, `addressed`, `query_type`) values (:q, :a, :qt)"),
            {"q": q, "a": a, "qt": qt},
        )


def get_query_type_by_sentiment(text_value):
    sentiment_analyzer = SentimentIntensityAnalyzer()
    score = sentiment_analyzer.polarity_scores(text_value)
    compound_score = score['compound']

    if compound_score < -0.3:
        return "Complaint"
    if -0.3 <= compound_score <= 0.4:
        return "Feedback"
    return "Query"


def sentence_similarity(sentence1, sentence2):
    """ compute the sentence similarity using Wordnet """
    sentence1 = nltk.pos_tag(nltk.word_tokenize(sentence1))
    sentence2 = nltk.pos_tag(nltk.word_tokenize(sentence2))

    synsets1 = [tagged_to_synset(*tagged_word) for tagged_word in sentence1]
    synsets2 = [tagged_to_synset(*tagged_word) for tagged_word in sentence2]

    synsets1 = [ss for ss in synsets1 if ss]
    synsets2 = [ss for ss in synsets2 if ss]

    score, count = 0.0, 0

    for synset in synsets1:
        sims = [synset.path_similarity(ss) for ss in synsets2]
        sims = [s for s in sims if s is not None]
        if sims:
            score += max(sims)
            count += 1

    return score / count if count else 0.0


def lookup(terms, query):
    enhanced = [l.name() for term in terms for syn in wordnet.synsets(term) for l in syn.lemmas()]

    for category in unidentified:
        if set(enhanced).intersection(unidentified[category]["keywords"]):
            mx = -1
            answer = unidentified[category]["answers"][0]
            # GOVERNANCE FIX: was category["questions"] (TypeError)
            for index, question in enumerate(unidentified[category]["questions"]):
                score = sentence_similarity(query, question)
                if score > mx:
                    mx = score
                    answer = unidentified[category]["answers"][index]
            return answer

    query_type = get_query_type_by_sentiment(query)
    insert_to_db(query_type, query, 'N')
    return "Sorry!  I'm a Chatbot for mutual funds.\n I'm still learning."


def clean(text_value):
    return ' '.join(
        i for i in re.sub(r"(@[A-Za-z0-9]+)|([^0-9A-Za-z \t]) |(\w+:\/\/\S+)", " ", text_value).split()
        if i not in stop_words and len(i) >= 3
    )


def process(arg):
    query_result = arg.get('queryResult')
    intent_object = query_result.get('intent')

    if intent_object.get("isFallback"):
        clean_query = clean(text_value=query_result.get('queryText'))
        pos_tags = nltk.pos_tag(nltk.word_tokenize(clean_query))

        key_terms = list()

        for i in pos_tags:
            if i[1].startswith('JJ') or i[1].startswith('NN') or i[1].startswith('VB'):
                key_terms.append(i[0])

        return lookup(key_terms, clean_query)


@app.route('/post', methods=['POST'])
def parser():
    params = request.get_json(silent=True, force=True) or {}
    # GOVERNANCE FIX: raw request is no longer printed (it may contain PII)
    user_text = params.get('queryResult', {}).get('queryText', '')

    def ai_logic(masked_text):
        # only masked text is passed on to the chatbot logic / DB
        params['queryResult']['queryText'] = masked_text
        return process(params)

    result = handle_request(user_text, audit_logger, ai=ai_logic)

    response = make_response(json.dumps({"fulfillmentText": result["response"], "source": "MHSSCOE"}))
    response.headers['Content-Type'] = 'application/json'
    return response


if __name__ == '__main__':
    app.run(debug=True)
