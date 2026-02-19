from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import search_help
from store_data import (
    get_or_create_user,
    store_chat,
    store_feedback,
    get_last_chats_with_messages,
)

engine = create_engine("postgresql://postgres:123456@localhost:5432/help_doc_db")
SessionLocal = sessionmaker(bind=engine)


def chat_loop(username: str):
    session = SessionLocal()
    user = get_or_create_user(session, username)
    print(f"💬 Chat started for {username}. Type 'exit' to quit.\n")

    conversation = []

    while True:
        user_question = input("You: ").strip()
        if user_question.lower() in ["exit", "quit"]:
            if conversation:
                chat_id = store_chat(session, user.user_id, conversation)
                print(f"💾 Chat saved with chat_id={chat_id}\n")

                feedback = input("Leave feedback for this chat (or press Enter to skip): ")
                if feedback:
                    store_feedback(session, user.user_id, chat_id, feedback)
                    print("✅ Feedback saved.\n")
            break

        detection = search_help.detect_and_translate_to_armenian(user_question)
        detected_lang = detection.get("detected_language", "Armenian")
        armenian_question = detection.get("armenian_text", user_question)

        memory_chats = get_last_chats_with_messages(session, user.user_id, limit=5)
        memory_messages = []
        for chat in memory_chats:
            for pair in chat.messages:
                memory_messages.append({"role": "user", "content": pair["user"]})
                memory_messages.append({"role": "assistant", "content": pair["assistant"]})

        chunks = search_help.retrieve_top_chunks(armenian_question)
        armenian_answer = search_help.generate_answer(memory_messages, armenian_question, chunks)
        final_answer = search_help.translate_from_armenian(armenian_answer, detected_lang)

        conversation.append({"user": user_question, "assistant": final_answer})

        print(f"\nAssistant: {final_answer}\n")

        feedback = input("Leave feedback (or press Enter to skip): ").strip()
        if feedback:
            print("ℹ️ Feedback will be stored after you end the chat.\n")

    session.close()


if __name__ == "__main__":
    username = input("👤 Enter your username: ").strip()
    chat_loop(username)
