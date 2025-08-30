import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader  # CORRECTED IMPORT
import os
import requests

# --- API Key Handling ---
import streamlit as st
import google.generativeai as genai
from pypdf import PdfReader

# --- DIRECT API KEY SETTING ---
GEMINI_API_KEY = " "  # <-- PUT YOUR KEY HERE

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.0-flash')

# ... rest of your code ...

st.set_page_config(page_title="AI Study Assistant", page_icon="📚", layout="wide")
st.sidebar.image("https://img.icons8.com/color/96/000000/artificial-intelligence.png", width=80)
st.sidebar.title("StudyMate AI")
st.sidebar.markdown("""
- Upload a PDF 📄
- Ask questions 🤔
- Get summaries 📝
- Generate quizzes 🧩
- Search the web 🌐
""")

st.markdown("""
<h1 style='text-align: center; color: #4F8BF9;'>📚 StudyMate: Your AI Study Companion</h1>
""", unsafe_allow_html=True)

uploaded_file = st.file_uploader("Choose a PDF file", type=["pdf"], help="Upload your notes or textbook.")
pdf_text = ""
if uploaded_file:
    pdf_reader = PdfReader(uploaded_file) # CORRECTED USAGE
    for page in pdf_reader.pages:
        pdf_text += page.extract_text() or ''
    st.success("PDF uploaded and processed!")
    st.markdown(f"<span style='color:green'>Extracted {len(pdf_text.split())} words from PDF.</span>", unsafe_allow_html=True)

# Limit the context sent to Gemini to avoid token overflow (e.g., 8000 characters)
MAX_CONTEXT_CHARS = 8000
short_pdf_text = pdf_text[:MAX_CONTEXT_CHARS]

# --- Tabs ---
tabs = st.tabs(["Ask Questions 🤔", "Web Search 🌐", "Quiz 🧩", "Summary 📝"])

# --- Q&A Tab ---
with tabs[0]:
    st.subheader("Ask questions about your PDF")
    if not model:
        st.error("Please enter a valid Gemini API key in the sidebar to use this feature.")
    elif pdf_text:
        question = st.text_input("Type your question here:", key="qa")
        if st.button("Get Answer", key="qa_btn"):
            with st.spinner("Thinking..."):
                prompt = f"Based on the following text, answer the question: {short_pdf_text}\n\nQuestion: {question}"
                try:
                    response = model.generate_content(prompt)
                    st.markdown(
                        f"""
                        <div style='background: #fff3e0; border-radius: 10px; border: 2px solid #ff7043; padding: 1rem; margin: 1rem 0; color: #333;'>
                        <strong>Answer:</strong><br>{response.text}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                except Exception as e:
                    st.error(f"Gemini API error: {e}")
    else:
        st.info("Please upload a PDF to enable Q&A.")

# --- Web Search Tab ---
with tabs[1]:
    st.subheader("Search the web for answers")
    query = st.text_input("Enter your search query:", key="web")
    if st.button("Search", key="web_btn"):
        with st.spinner("Searching with Gemini..."):
            if not model:
                st.error("Please enter a valid Gemini API key in the sidebar to use this feature.")
            elif query:
                try:
                    prompt = f"Answer the following question as if you are searching the web and provide a concise, factual answer. If relevant, include recent information: {query}"
                    response = model.generate_content(prompt)
                    st.markdown(
                        f"""
                        <div style='background: #fff3e0; border-radius: 10px; border: 2px solid #ff7043; padding: 1rem; margin: 1rem 0; color: #333;'>
                        <strong>Result:</strong><br>{response.text}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                except Exception as e:
                    st.error(f"Gemini API error: {e}")
            else:
                st.info("Please enter a search query.")
# --- Quiz Tab ---
with tabs[2]:
    st.subheader("Quiz based on your PDF")
    if not model:
        st.error("Please enter a valid Gemini API key in the sidebar to use this feature.")
    elif pdf_text:
        num_questions = st.number_input("How many questions do you want?", min_value=1, max_value=10, value=5, step=1, key="num_questions")
        if st.button("Generate Quiz", key="quiz_btn"):
            with st.spinner("Generating quiz..."):
                prompt = f"""Generate a {num_questions}-question multiple-choice quiz based on the following text. 
                For each question, provide 4 options labeled a, b, c, d with full text descriptions.
                Return the quiz in this exact JSON format:
                [
                    {{
                        "question": "Your question here?",
                        "options": [
                            "a. First option text",
                            "b. Second option text", 
                            "c. Third option text",
                            "d. Fourth option text"
                        ],
                        "correct_answer": "a. First option text"
                    }}
                ]
                Text: {short_pdf_text}"""
                try:
                    response = model.generate_content(prompt)
                    import json
                    # Try to extract JSON from the response
                    try:
                        start = response.text.find('[')
                        end = response.text.rfind(']') + 1
                        quiz_json = response.text[start:end]
                        quiz = json.loads(quiz_json)
                        st.session_state.quiz = quiz
                        st.session_state.quiz_submitted = False
                        st.session_state.quiz_answers = {}
                    except Exception as e:
                        st.error(f"Could not parse quiz. Try again. Error: {e}")
                        st.session_state.quiz = []
                except Exception as e:
                    st.error(f"Gemini API error: {e}")
        # Display quiz if available
        if 'quiz' in st.session_state and st.session_state.quiz:
            quiz = st.session_state.quiz
            with st.form("quiz_form"):
                for i, q in enumerate(quiz):
                    st.markdown(f"<div style='margin-bottom:0.5rem;'><strong>Q{i+1}: {q['question']}</strong></div>", unsafe_allow_html=True)
                    # Ensure options is a list
                    options = q['options']
                    if isinstance(options, str):
                        # Try to split by common separators
                        if ';' in options:
                            options = [opt.strip() for opt in options.split(';') if opt.strip()]
                        elif ',' in options:
                            options = [opt.strip() for opt in options.split(',') if opt.strip()]
                        else:
                            options = [options]
                    selected = st.radio(
                        "Select your answer:",
                        options,
                        key=f"quiz_option_{i}",
                        index=None,
                        format_func=lambda x: x,
                        horizontal=False
                    )
                    st.session_state.quiz_answers[i] = selected
                submitted = st.form_submit_button("Submit Quiz")
                if submitted:
                    st.session_state.quiz_submitted = True
            # Show results if submitted
            if st.session_state.quiz_submitted:
                for i, q in enumerate(quiz):
                    user_ans = st.session_state.quiz_answers.get(i)
                    correct_ans = q['correct_answer']
                    if user_ans == correct_ans:
                        st.markdown(f"<div style='background:#d4edda; border-radius:8px; border:2px solid #28a745; padding:0.5rem; margin-bottom:0.5rem; color:#155724;'><strong>Q{i+1}: ✅ Correct!</strong><br>Your answer: {user_ans}</div>", unsafe_allow_html=True)
                    else:
                        st.markdown(f"<div style='background:#f8d7da; border-radius:8px; border:2px solid #dc3545; padding:0.5rem; margin-bottom:0.5rem; color:#721c24;'><strong>Q{i+1}: ❌ Incorrect</strong><br>Your answer: {user_ans}<br>Correct answer: {correct_ans}</div>", unsafe_allow_html=True)
    else:
        st.info("Please upload a PDF to generate a quiz.")

# --- Summary Tab ---
with tabs[3]:
    st.subheader("Summary of your PDF")
    summary_type = st.selectbox("Summary Type", ["Short Summary", "Detailed Summary", "Key Points", "Executive Summary"], key="summary_type")
    if not model:
        st.error("Please enter a valid Gemini API key in the sidebar to use this feature.")
    elif pdf_text:
        if st.button("Summarize", key="summary_btn"):
            with st.spinner("Summarizing..."):
                prompt = f"Provide a {summary_type.lower()} for the following text: {short_pdf_text}"
                try:
                    response = model.generate_content(prompt)
                    st.markdown(
                        f"""
                        <div style='background: #fff3e0; border-radius: 10px; border: 2px solid #ff7043; padding: 1rem; margin: 1rem 0; color: #333;'>
                        <strong>Summary:</strong><br>{response.text}
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                except Exception as e:
                    st.error(f"Gemini API error: {e}")
    else:
        st.info("Please upload a PDF to get a summary.")

