import os
from typing import List, Dict, Optional
from groq import Groq

GROQ_MODEL = "llama-3.3-70b-versatile"


def get_groq_client() -> Groq:
    return Groq(api_key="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")


def generate_chat_completion(messages: List[Dict[str, str]], temperature: float = 0.2) -> str:
    client = get_groq_client()
    completion = client.chat.completions.create(
        messages=messages,
        model=GROQ_MODEL,
        temperature=temperature,
    )
    return completion.choices[0].message.content


def summarize_text(document_text: str, max_words: int = 160) -> str:
    system_msg = {
        "role": "system",
        "content": (
            "You are an expert document summarizer. Create a precise, faithful, "
            "concise summary in bullet points. Preserve key facts, numbers, and names. "
            "Avoid speculation. Keep it under the requested length."
        ),
    }
    user_msg = {
        "role": "user",
        "content": (
            f"Summarize the following document in under {max_words} words using clear bullets:\n\n" \
            f"---\n{document_text}\n---"
        ),
    }
    return generate_chat_completion([system_msg, user_msg])


def answer_question_over_text(document_text: str, question: str, chat_history: Optional[List[Dict[str, str]]] = None) -> str:
    base_system = {
        "role": "system",
        "content": (
            "You are a helpful assistant that answers questions strictly based on the provided document. "
            "If the answer is not in the document, say you don't know. Quote relevant snippets when helpful."
        ),
    }

    doc_context = {
        "role": "system",
        "content": f"Document context follows between the lines.\n---\n{document_text}\n---",
    }

    messages: List[Dict[str, str]] = [base_system, doc_context]
    if chat_history:
        messages.extend(chat_history)
    messages.append({"role": "user", "content": question})

    return generate_chat_completion(messages, temperature=0.1)


__all__ = [
    "summarize_text",
    "answer_question_over_text",
]