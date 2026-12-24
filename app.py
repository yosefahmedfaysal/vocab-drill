import json
import logging
import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, g, jsonify, render_template, request

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

app = Flask(__name__)
DB = os.getenv('VOCAB_DB', 'vocab_drill.db')

STARTER_WORDS = [
    (
        'serendipity',
        'The occurrence of a happy or useful discovery by chance.',
        'Finding that little bookshop was pure serendipity.',
        'English',
    ),
    (
        'meticulous',
        'Showing great attention to detail; very careful and precise.',
        'She kept meticulous notes during the lecture.',
        'English',
    ),
    (
        'resilient',
        'Able to recover quickly after difficulty or change.',
        'A resilient learner keeps going after mistakes.',
        'English',
    ),
    (
        'épanouir',
        'To flourish, blossom, or develop fully.',
        'Elle veut s’épanouir dans ses études.',
        'French',
    ),
    (
        'nuance',
        'A subtle difference in meaning, feeling, or tone.',
        'There is a nuance between the two expressions.',
        'English',
    ),
]


def db():
    if 'vocab_db' not in g:
        con = sqlite3.connect(DB, timeout=10)
        con.row_factory = sqlite3.Row
        con.execute('''CREATE TABLE IF NOT EXISTS words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL DEFAULT 'local',
            term TEXT NOT NULL,
            meaning TEXT NOT NULL,
            example TEXT DEFAULT '',
            language TEXT DEFAULT 'English',
            interval_days INTEGER DEFAULT 0,
            ease REAL DEFAULT 2.5,
            due_at TEXT,
            reps INTEGER DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        con.execute('''CREATE TABLE IF NOT EXISTS app_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL)''')

        seeded = con.execute(
            "SELECT value FROM app_meta WHERE key='starter_words_seeded'"
        ).fetchone()
        if not seeded:
            has_words = con.execute(
                "SELECT 1 FROM words WHERE user_id='local' LIMIT 1"
            ).fetchone()
            if not has_words:
                due_at = datetime.now(timezone.utc).isoformat()
                con.executemany(
                    '''INSERT INTO words(term, meaning, example, language, due_at)
                       VALUES (?, ?, ?, ?, ?)''',
                    [(*word, due_at) for word in STARTER_WORDS],
                )
            con.execute(
                "INSERT INTO app_meta(key, value) VALUES('starter_words_seeded', 'yes')"
            )
            con.commit()

        g.vocab_db = con
    return g.vocab_db


@app.teardown_appcontext
def close_db(_error=None):
    con = g.pop('vocab_db', None)
    if con is not None:
        con.close()


def json_object():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None
    return data


def text_field(data, name, limit, default=''):
    value = data.get(name, default)
    if value is None:
        return ''
    return str(value).strip()[:limit]


@app.get('/')
def home():
    return render_template('index.html')


@app.get('/api/words')
def get_words():
    con = db()
    rows = con.execute(
        "SELECT * FROM words WHERE user_id='local' ORDER BY id DESC"
    ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.post('/api/words')
def add_word():
    data = json_object()
    if data is None:
        return jsonify(error='Send a valid JSON object.'), 400
    term = text_field(data, 'term', 100)
    meaning = text_field(data, 'meaning', 240)
    example = text_field(data, 'example', 400)
    language = text_field(data, 'language', 40, 'English') or 'English'
    if not term or not meaning:
        return jsonify(error='Word and meaning are required.'), 400
    con = db()
    cur = con.execute(
        '''INSERT INTO words(term, meaning, example, language, due_at)
           VALUES (?, ?, ?, ?, ?)''',
        (term, meaning, example, language, datetime.now(timezone.utc).isoformat()),
    )
    row = con.execute('SELECT * FROM words WHERE id=?', (cur.lastrowid,)).fetchone()
    con.commit()
    return jsonify(dict(row)), 201


@app.patch('/api/words/<int:word_id>/review')
def review_word(word_id):
    data = json_object()
    if data is None:
        return jsonify(error='Send a valid JSON object.'), 400
    try:
        quality = int(data.get('quality'))
    except (TypeError, ValueError):
        return jsonify(error='Quality must be a whole number from 0 to 5.'), 400
    if quality < 0 or quality > 5:
        return jsonify(error='Quality must be a whole number from 0 to 5.'), 400

    con = db()
    row = con.execute(
        "SELECT * FROM words WHERE id=? AND user_id='local'", (word_id,)
    ).fetchone()
    if not row:
        return jsonify(error='Word not found.'), 404
    reps = row['reps']
    interval = row['interval_days']
    ease = row['ease']
    if quality < 3:
        reps = 0
        interval = 1
    else:
        reps += 1
        if reps == 1:
            interval = 1
        elif reps == 2:
            interval = 3
        else:
            interval = max(1, round(max(1, interval) * ease))
        ease = max(1.3, ease + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
    due_at = datetime.now(timezone.utc).timestamp() + interval * 86400
    due_at = datetime.fromtimestamp(due_at, timezone.utc).isoformat()
    con.execute(
        'UPDATE words SET reps=?, interval_days=?, ease=?, due_at=? WHERE id=?',
        (reps, interval, ease, due_at, word_id),
    )
    updated = con.execute('SELECT * FROM words WHERE id=?', (word_id,)).fetchone()
    con.commit()
    return jsonify(dict(updated))


@app.delete('/api/words/<int:word_id>')
def delete_word(word_id):
    con = db()
    cur = con.execute(
        "DELETE FROM words WHERE id=? AND user_id='local'", (word_id,)
    )
    if cur.rowcount == 0:
        return jsonify(error='Word not found.'), 404
    con.commit()
    return jsonify(ok=True)


@app.post('/api/ai/generate')
def ai_generate():
    key = os.getenv('OPENAI_API_KEY')
    if not key:
        return jsonify(
            error='AI generation is not configured. Add OPENAI_API_KEY to your .env file.'
        ), 503
    data = json_object()
    if data is None:
        return jsonify(error='Send a valid JSON object.'), 400
    topic = text_field(data, 'topic', 120) or 'everyday English'
    try:
        from openai import OpenAI

        client = OpenAI(api_key=key, timeout=30, max_retries=1)
        response = client.chat.completions.create(
            model=os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'),
            response_format={'type': 'json_object'},
            messages=[
                {
                    'role': 'system',
                    'content': (
                        'Create exactly 8 useful vocabulary items for language learners. '
                        'Return JSON: {"words":[{"term":"...","meaning":"...",'
                        '"example":"..."}]}. Meanings and examples should be concise.'
                    ),
                },
                {'role': 'user', 'content': f'Create vocabulary for: {topic}'},
            ],
        )
        content = response.choices[0].message.content or '{}'
        generated = json.loads(content).get('words', [])
        words = []
        for item in generated:
            if not isinstance(item, dict):
                continue
            term = text_field(item, 'term', 100)
            meaning = text_field(item, 'meaning', 240)
            if term and meaning:
                words.append(
                    {
                        'term': term,
                        'meaning': meaning,
                        'example': text_field(item, 'example', 400),
                    }
                )
            if len(words) == 8:
                break
        if not words:
            return jsonify(error='The AI response did not contain usable words.'), 502
        return jsonify(words=words)
    except Exception:
        logging.exception('AI vocabulary generation failed')
        return jsonify(error='AI request failed. Check the API settings and try again.'), 502


if __name__ == '__main__':
    app.run(
        host=os.getenv('HOST', '127.0.0.1'),
        port=int(os.getenv('PORT', '5000')),
        debug=False,
    )
