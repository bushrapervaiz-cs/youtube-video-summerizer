# Cell 1: setup and API key
import re
import streamlit as st
from groq import Groq
from youtube_transcript_api import YouTubeTranscriptApi

MODEL = "openai/gpt-oss-120b"
MAX_CHARS = 12000  # keeps requests within Groq's free limit

st.title("🎬 YouTube Video Summarizer")
api_key = st.sidebar.text_input("Enter your Groq API key", type="password")


# Cell 2: helper functions
def get_transcript(url):
    match = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([\w-]{11})", url)
    if not match:
        raise ValueError("That is not a valid YouTube link.")
    available = YouTubeTranscriptApi().list(match.group(1))
    try:
        transcript = available.find_transcript(["en", "ur", "hi"])
    except Exception:
        transcript = next(iter(available))
    return " ".join(line.text for line in transcript.fetch())


def shorten(text):
    if len(text) <= MAX_CHARS:
        return text
    part = MAX_CHARS // 3
    middle = len(text) // 2
    return "\n...\n".join(
        [text[:part], text[middle:middle + part], text[-part:]]
    )


def ask_ai(messages):
    response = Groq(api_key=api_key).chat.completions.create(
        model=MODEL, messages=messages, reasoning_effort="low"
    )
    return response.choices[0].message.content


# Cell 3: input and summary
url = st.text_input("Paste a YouTube link")
pasted = st.text_area("Or paste the transcript here")

if st.button("Summarize"):
    st.session_state.clear()
    if not api_key:
        st.error("Please enter your API key in the sidebar.")
    elif not url and not pasted.strip():
        st.error("Please paste a link or a transcript.")
    else:
        try:
            with st.spinner("Working..."):
                text = shorten(pasted.strip() or get_transcript(url))
                prompt = (
                    "Summarize this video transcript in simple English. "
                    "Use these headings: Summary, Overview, Key Points, "
                    "Conclusion.\n\nTranscript:\n" + text
                )
                summary = ask_ai([{"role": "user", "content": prompt}])
            st.session_state.transcript = text
            st.session_state.summary = summary
            st.session_state.chat = []
        except Exception as error:
            st.error(f"Something went wrong: {error}")
            st.info("If the link fails, paste the transcript instead.")


# Cell 4: follow-up questions
if "summary" in st.session_state:
    st.markdown(st.session_state.summary)
    st.divider()
    st.subheader("Ask about the video")

    for message in st.session_state.chat:
        st.chat_message(message["role"]).markdown(message["content"])

    question = st.chat_input("Type your question")
    if question:
        st.chat_message("user").markdown(question)
        system = (
            "Answer using only this video transcript. If the answer is not "
            "in it, say so.\n\n" + st.session_state.transcript
        )
        new_message = {"role": "user", "content": question}
        try:
            answer = ask_ai(
                [{"role": "system", "content": system}]
                + st.session_state.chat[-4:]
                + [new_message]
            )
            st.chat_message("assistant").markdown(answer)
            st.session_state.chat += [
                new_message,
                {"role": "assistant", "content": answer},
            ]
        except Exception as error:
            st.error(f"Something went wrong: {error}")
