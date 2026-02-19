import re
import psycopg2
import os
import json
from openai import OpenAI

DB_PARAMS = {
    "dbname": "help_doc_db",
    "user": "postgres",
    "password": "123456",
    "host": "localhost",
    "port": 5432
}

EMBED_MODEL = "text-embedding-3-large"
INPUT_MD = "C:/Users/Nare/Desktop/work/data/help_doc_updated.md"
MAX_CHUNK_SIZE = 2000

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

with open(INPUT_MD, "r", encoding="utf-8") as f:
    full_text = f.read()

sections = []
intro_match = re.match(r'^(.*?)(?=^#)', full_text, re.S | re.M)
if intro_match:
    intro_content = intro_match.group(1).strip()
    if intro_content:
        sections.append(("Intro", intro_content))

pattern = re.compile(r'(#{1,2}\s.*?)(?=(?:\n#{1,2}\s)|\Z)', re.DOTALL)
for match in pattern.findall(full_text):
    lines = match.strip().splitlines()
    heading = lines[0].lstrip("#").strip()
    content = "\n".join(lines[1:]).strip()
    if content:
        sections.append((heading, content))

print(f"📄 Total raw sections: {len(sections)}")

def split_into_chunks(text, max_size=MAX_CHUNK_SIZE):
    chunks = []
    current = []
    sentences = re.split(r'(:)', text)
    for i in range(0, len(sentences), 2):
        part = sentences[i].strip()
        if i + 1 < len(sentences):
            part += sentences[i + 1]
        if not part:
            continue
        if sum(len(x) for x in current) + len(part) <= max_size:
            current.append(part)
        else:
            if current:
                chunks.append(" ".join(current).strip())
            current = [part]
    if current:
        chunks.append(" ".join(current).strip())
    return chunks

conn = psycopg2.connect(**DB_PARAMS)
cursor = conn.cursor()

cursor.execute("""
DROP TABLE IF EXISTS help_chunks
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS help_chunks (
    id SERIAL PRIMARY KEY,
    heading TEXT,
    content TEXT,
    images JSONB,
    embedding JSONB
)
""")
conn.commit()

image_pattern = re.compile(r'!\[[^\]]*\]\((.*?)\)')

chunk_count = 0
for heading, content in sections:
    chunks = split_into_chunks(content, MAX_CHUNK_SIZE)
    for chunk in chunks:
        found_images = image_pattern.findall(chunk)
        html_images = []
        for img in found_images:
            img = img.strip().strip('"').strip("'")
            img_name = os.path.basename(img)
            html_path = ('/images/' + str(img_name.replace("\\", "/")))
            html_images.append(html_path)

        if not chunk.strip():
            continue

        try:
            text_for_embedding = f"{heading}\n{chunk}"
            response = client.embeddings.create(model=EMBED_MODEL, input=text_for_embedding)
            emb = response.data[0].embedding

            cursor.execute(
                "INSERT INTO help_chunks (heading, content, images, embedding) VALUES (%s, %s, %s, %s)",
                (heading, chunk, json.dumps(html_images, ensure_ascii=False), json.dumps(emb))
            )
            chunk_count += 1
        except Exception as e:
            print(f"⚠️ Failed to embed chunk '{heading}': {e}")

conn.commit()
cursor.close()
conn.close()
print(f"✅ PostgreSQL database updated with {chunk_count} chunks containing headers + text + HTML-ready image paths!")
