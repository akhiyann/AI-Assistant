import psycopg2
import json
import numpy as np
from openai import OpenAI

client = OpenAI()

DB_PARAMS = {
    "dbname": "help_doc_db",
    "user": "postgres",
    "password": "123456",
    "host": "localhost",
    "port": 5432
}

EMBED_MODEL = "text-embedding-3-large"
CHAT_MODEL = "gpt-4.1-mini"
TOP_N = 10
MAX_HISTORY = 5

# -----------------------
# Language detection & translation
# -----------------------
def detect_and_translate_to_armenian(text: str) -> dict:
    """
    Detect language of input text (English/Russian/Armenian).
    If not Armenian, translate to Armenian.
    Returns dict: {detected_language, armenian_text}
    """
    resp = client.responses.create(
        model=CHAT_MODEL,
        input=[
            {"role": "system", "content": (
                 "Detect the input language among English, Russian, Armenian. "
                 "If not Armenian, translate to Armenian. "
                 "Return strictly JSON with fields: detected_language, armenian_text."
             )},
            {"role": "user", "content": text}
        ]
    )
    raw = resp.output[0].content[0].text
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        clean = raw.strip()
        if clean.startswith("```json"):
            clean = clean[len("```json"):].rstrip("```").strip()
        return json.loads(clean)


def translate_from_armenian(text: str, target_language: str) -> str:
    """
    Translate Armenian text back to target language.
    Returns text in the target language.
    """
    language = target_language.strip().lower()
    if language in ["armenian", "hy", "հայերեն"]:
        return text
    resp = client.responses.create(
        model=CHAT_MODEL,
        input=[
            {"role": "system", "content": f"Translate the following Armenian text into {target_language}. Return only the translation."},
            {"role": "user", "content": text}
        ],
        temperature=0
    )
    return resp.output[0].content[0].text.strip()


# -----------------------
# Embeddings & similarity
# -----------------------
def cosine_similarity(vec1, vec2):
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))


def retrieve_top_chunks(query, top_n=TOP_N):
    """
    Retrieve top N most similar help chunks from DB using embeddings.
    Returns list of tuples: (similarity_score, heading, content, images)
    """
    try:
        response = client.embeddings.create(model=EMBED_MODEL, input=query)
        query_emb = np.array(response.data[0].embedding)

        conn = psycopg2.connect(**DB_PARAMS)
        cursor = conn.cursor()
        cursor.execute("SELECT heading, content, embedding, images FROM help_chunks")
        rows = cursor.fetchall()
        cursor.close()
        conn.close()

        scored = []
        for heading, content, embedding_data, images in rows:
            emb = np.array(embedding_data) if isinstance(embedding_data, list) else np.array(embedding_data)
            imgs = images if images else []
            sim = cosine_similarity(query_emb, emb)
            scored.append((sim, heading, content, imgs))

        scored.sort(reverse=True, key=lambda x: x[0])
        return scored[:top_n]

    except Exception as e:
        print("⚠️ Error retrieving chunks:", str(e))
        return []


# -----------------------
# GPT Answer Generation
# -----------------------
def generate_answer(chat_history, query, retrieved_chunks):
    """
    Generate GPT answer in Armenian based on:
    - chat_history: list of dicts [{"role": "user"/"assistant", "content": "..."}]
    - retrieved_chunks: list of top help document chunks
    """
    try:
        context_text = "\n\n".join([
            f"📄 [{heading}]\n{content}" + (f"\n🖼️ Related images: {', '.join(images)}" if images else "")
            for _, heading, content, images in retrieved_chunks
        ])

        # keep last MAX_HISTORY messages
        chat_history = chat_history[-MAX_HISTORY:]

        messages = [
            {"role": "system",
             "content": (
                 "🤖 You are a helpful assistant that answers user questions based on a help documentation. "
                 "Use the provided sections as your knowledge base. "
                 "If a section includes related images, mention and describe them in your answer using the file paths. "
                 "Provide clear, concise, and complete answers in Armenian."
                 "When you don't fully have the right answer, just ask the user to contact our 'զանգերի կենտրոն՛․ "
             )}
        ]
        messages.extend(chat_history)
        messages.append({
            "role": "user",
            "content": f"❓ User question (Armenian): {query}\n\nRelevant documentation sections:\n{context_text}"
        })

        response = client.responses.create(
            model=CHAT_MODEL,
            input=messages,
            temperature=0.2
        )
        return response.output[0].content[0].text.strip()

    except Exception as e:
        return f"⚠️ Error generating answer: {str(e)}"
