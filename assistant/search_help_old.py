import psycopg2
import json
import numpy as np
from tqdm import tqdm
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

def detect_and_translate_to_armenian(text: str) -> dict:
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "system",
             "content": "Detect the input language among English, Russian, Armenian. If not Armenian, translate to Armenian. Return strictly JSON with fields: detected_language, armenian_text."
             },

            {"role": "user", "content": text}
        ],

        response_format={"type" : "json_object"}
    )
    try:
        return resp.choices[0].message.parsed
    except Exception:
        return json.loads(resp.choices[0].message.content)

def translate_from_armenian(text: str, target_language: str) -> str:
    language = target_language.strip().lower()

    if language in ["armenian", "hy", "հայերեն"]:
        return text
    resp = client.chat.completions.create(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": f"Translate the following Armenian text into {target_language}. Return only the translation."},
            {"role": "user", "content": text}
        ],
        temperature=0
    )
    return resp.choices[0].message.content.strip()

def cosine_similarity(vec1, vec2):
    return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))

def retrieve_top_chunks(query, top_n=TOP_N):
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
        for heading, content, embedding_data, images in tqdm(rows, desc="✨ Calculating similarity"):
            emb = np.array(embedding_data) if isinstance(embedding_data, list) else np.array(embedding_data)
            imgs = images if images else []
            sim = cosine_similarity(query_emb, emb)
            scored.append((sim, heading, content, imgs))
        scored.sort(reverse=True, key=lambda x: x[0])
        return scored[:top_n]
    except Exception as e:
        print("⚠️ Error retrieving chunks:", str(e))
        return []

def generate_answer(chat_history, query, retrieved_chunks):
    try:
        context_text = "\n\n".join([
            f"📄 [{heading}]\n{content}" + (f"\n🖼️ Related images: {', '.join(images)}" if images else "")
            for _, heading, content, images in retrieved_chunks
        ])
        chat_history = chat_history[-MAX_HISTORY:]
        messages = [
            {"role": "system",
             "content": (
                 "🤖 You are a helpful assistant that answers user questions based on a help documentation. "
                 "Use the provided sections as your knowledge base. "
                 "If a section includes related images, mention and describe them in your answer using the file paths. "
                 "Provide clear, concise, and complete answers in Armenian."
                 "Don't give references to the document's exact part, because user doesn't have access to that file."
                 "Try finding answers based on your knowledge base."
                 "Try giving answers that are more easy to understand, are more human-friendly."
                 "Talk more user-friendly."
                 "If there's no possible answer to the question tell user to contact our 'զանգերի կենտրոն'․"
                 "Always try to keep the logical chain of the conversation."
                 "The answer must be in the html format, but it must not be wrapped in <html> and <body> tags."
                 "Don't repeat the user's question in your final answer. "
                 "Find the most relevant image and contain it in your answer. "
                 "When there's no such answer, ask user to contact our ՛զանգերի կենտրոն՛, without you guiding users somewhere that does not exist. "
                 "If there are no answers in the help documentation, don't even try answering them, because you can guide them somewhere that does not exist, just guide them to contact ՛զանգերի կենտրոն՛ and don't say anything else. "
                 "Don't give references to the database you have access to, because user doesn't have that access."
             )}
        ]
        messages.extend(chat_history)
        messages.append({"role": "user", "content": f"❓ User question (Armenian): {query}\n\nRelevant documentation sections:\n{context_text}"})
        response = client.chat.completions.create(
            model=CHAT_MODEL,
            messages=messages,
            temperature=0.2
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"⚠️ Error generating answer: {str(e)}"

def main():
    chat_history = []
    while True:
        user_query = input("\n❓ Your question (or 'exit'): ").strip()
        if user_query.lower() in ["exit", "quit"]:
            break
        detection = detect_and_translate_to_armenian(user_query)
        detected_lang = detection.get("detected_language", "Armenian")
        armenian_query = detection.get("armenian_text", user_query)
        chunks = retrieve_top_chunks(armenian_query, TOP_N)
        print("\n🔎 Top retrieved chunks:\n")
        for score, heading, content, images in chunks:
            print(f"Score: {score:.4f}")
            print(f"[{heading}] {content[:200]}...")
            if images:
                print(f"🖼️ Images: {images}")
            print("-" * 80)
        armenian_answer = generate_answer(chat_history, armenian_query, chunks)
        final_answer = translate_from_armenian(armenian_answer, detected_lang)
        print("\n🤖 Answer:\n", final_answer)
        chat_history.append({"role": "assistant", "content": final_answer})

if __name__ == "__main__":
    main()
