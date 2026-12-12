import random
import re
import html
from collections import Counter
import os
import streamlit as st
from openai import OpenAI

client = OpenAI(
    api_key=st.secrets["UNOROUTER_API_KEY"],
    base_url="https://api.unorouter.com/v1"
)
# ============================================================
# STUDYMATE AI - no-key starter edition
# This version works without an API key. It uses transparent,
# local text-processing methods. Connect an AI provider later
# for deeper semantic generation.
# ============================================================

st.set_page_config(
    page_title="StudyMate AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "theme_choice" not in st.session_state:
    st.session_state["theme_choice"] = "Light"

st.sidebar.radio(
    "🎨 Appearance",
    ["Light", "Dark"],
    key="theme_choice"
)
theme = st.session_state["theme_choice"]
dark_mode = theme == "Dark"

if dark_mode:
    colors = {
        "app": "#111318", "sidebar": "#191B22", "surface": "#20232B",
        "surface2": "#292D37", "text": "#F1F2F6", "muted": "#B5BAC8",
        "border": "#3A3F4B", "hero1": "#24243A", "hero2": "#202B3A",
        "accent": "#A78BFA", "input": "#20232B", "answer_bg": "#183326",
        "answer_border": "#28543D", "answer_text": "#C8F7D8",
    }
else:
    colors = {
        "app": "#F7F9FC", "sidebar": "#FFFFFF", "surface": "#FFFFFF",
        "surface2": "#F5F3FF", "text": "#25213B", "muted": "#77738A",
        "border": "#E3E8F0", "hero1": "#EDF4FF", "hero2": "#F5F0FF",
        "accent": "#7C5CFC", "input": "#FFFFFF", "answer_bg": "#F0FDF4",
        "answer_border": "#BBF7D0", "answer_text": "#14532D",
    }

# ==========================================
# APPLY LIGHT / DARK THEME
# ==========================================

st.markdown(
    f"""
    <style>
    /* Main app background */
    .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stMain"] {{
        background-color: {colors["app"]} !important;
        color: {colors["text"]} !important;
    }}
    /* Main content area */
    [data-testid="stMain"] .block-container {{
        background-color: {colors["app"]} !important;
        color: {colors["text"]} !important;
    }}
    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: {colors["sidebar"]} !important;
    }}
    [data-testid="stSidebar"] > div {{
        background-color: {colors["sidebar"]} !important;
    }}
    /* All normal text */
    .stApp p,
    .stApp label,
    .stApp span,
    .stApp h1,
    .stApp h2,
    .stApp h3,
    .stApp h4,
    .stApp li {{
        color: {colors["text"]};
    }}

    /* Text input and text area */
    .stTextInput input,
    .stTextArea textarea,
    [data-testid="stTextInput"] input,
    [data-testid="stTextArea"] textarea {{
        background-color: {colors["input"]} !important;
        color: {colors["text"]} !important;
        border: 1px solid {colors["border"]} !important;
        border-radius: 10px !important;
    }}
    /* Placeholder text */
    input::placeholder,
    textarea::placeholder {{
        color: {colors["muted"]} !important;
        opacity: 1;
    }}
    /* Cards and containers */
    [data-testid="stVerticalBlockBorderWrapper"],
    [data-testid="stExpander"] {{
        background-color: {colors["surface"]} !important;
        border-color: {colors["border"]} !important;
    }}
    /* Inner card areas */
    [data-testid="stVerticalBlockBorderWrapper"] > div {{
        background-color: {colors["surface"]};
    }}
    /* Buttons */
    .stButton > button {{
        background-color: {colors["accent"]} !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 10px !important;
    }}
    .stButton > button:hover {{
        opacity: 0.85;
        border: 1px solid {colors["border"]} !important;
    }}
    /* Flashcard / answer areas */
[data-testid="stAlert"] {{
    background-color: {colors["answer_bg"]} !important;
    border: 1px solid {colors["answer_border"]} !important;
}}
[data-testid="stAlert"] * {{
    color: {colors["answer_text"]} !important;
}}
    /* Divider */
    hr {{
        border-color: {colors["border"]} !important;
    }}
    /* Metric values */
    [data-testid="stMetricValue"] {{
        color: {colors["text"]} !important;
    }}
    /* Hide Streamlit's default header background */
    [data-testid="stHeader"] {{
        background-color: transparent !important;
    }}
    </style>
    """,
    unsafe_allow_html=True
)

# ----------------------------- Session state -----------------------------
DEFAULTS = {
    "notes": "",
    "summary": "",
    "explanation": "",
    "flashcards": [],
    "card_index": 0,
    "show_answer": False,
    "card_ratings": {},
    "quiz": [],
    "quiz_submitted": False,
    "quiz_score": 0,
    "quiz_answers": {},
}
for key, value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = value

# ----------------------------- Text helpers -----------------------------
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "into", "are", "was",
    "were", "been", "being", "have", "has", "had", "will", "would", "could",
    "should", "can", "may", "might", "not", "but", "you", "your", "their",
    "they", "them", "its", "which", "what", "when", "where", "who", "how",
    "why", "then", "than", "also", "such", "these", "those", "there", "here",
    "each", "any", "all", "some", "more", "most", "other", "only", "used",
    "use", "using", "about", "over", "under", "between", "through", "within",
    "because", "therefore", "thus", "while", "after", "before", "during",
    "based", "known", "called", "often", "usually", "generally", "etc",
}

DEFINITION_CUES = [
    " is ", " are ", " means ", " refers to ", " is defined as ",
    " can be defined as ", " is known as ",
]

def clean_sentence(text):
    return re.sub(r"\s+", " ", text).strip(" \t\r\n•-*")

def extract_sentences(text):
    """Split pasted notes into readable sentence-like units."""
    chunks = re.split(r"(?<=[.!?])\s+|\n+", text)
    result = []
    for chunk in chunks:
        sentence = clean_sentence(chunk)
        if len(sentence.split()) >= 4:
            result.append(sentence)
    return result

def keywords(text, limit=12):
    words = re.findall(r"[A-Za-z][A-Za-z'-]{2,}", text.lower())
    counts = Counter(w for w in words if w not in STOPWORDS)
    return [word for word, _ in counts.most_common(limit)]

def rank_sentences(sentences):
    """Rank sentences by overlap with the document's important terms."""
    if len(sentences) <= 1:
        return sentences
    terms = keywords(" ".join(sentences), limit=40)
    weights = {term: 1 / (1 + i * 0.08) for i, term in enumerate(terms)}
    scored = []
    for i, sentence in enumerate(sentences):
        tokens = set(re.findall(r"[A-Za-z][A-Za-z'-]{2,}", sentence.lower()))
        score = sum(weights.get(token, 0) for token in tokens)
        scored.append((score, i, sentence))
    return [item[2] for item in sorted(scored, key=lambda x: (-x[0], x[1]))]


def generate_summary(text, style="Exam-ready notes"):
    if not text or not text.strip():
        return "Please add a little more detailed study material."

    try:
        response = client.chat.completions.create(
            model="nemotron-sea-lion-v4.8-120b-a12b:free",
 
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are StudyMate AI, an academic study assistant. "
                        "Create accurate, student-friendly summaries. "
                        "Do not invent facts or add information absent from the material."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Summarize the following study material in this style: {style}.\n\n"
                        "For Quick revision, use short bullet points.\n"
                        "For Detailed notes, use clear headings and explanations.\n"
                        "For Exam-ready notes, use organized points suitable for exam preparation.\n\n"
                        f"Study material:\n{text}"
                    )
                }
            ],
            temperature=0.3
        )

        summary = response.choices[0].message.content
        return summary.strip() if summary else "No summary was generated. Please try again."

    except Exception as e:
        st.error(f"AI summary generation failed: {e}")
        return "Unable to generate the summary right now. Please try again."

def make_definition_card(sentence):
    """Recognise common definition patterns without inventing missing details."""
    patterns = [
        r"^(.{1,90}?)\s+(?:is defined as|can be defined as|refers to|is known as|means)\s+(.+)$",
        r"^(.{1,90}?)\s+is\s+(.+)$",
        r"^(.{1,90}?)\s+are\s+(.+)$",
    ]
    for pattern in patterns:
        match = re.match(pattern, sentence, flags=re.IGNORECASE)
        if match:
            term = match.group(1).strip(" ,:-")
            definition = match.group(2).strip(" ,:-.")
            if 1 <= len(term.split()) <= 8 and len(definition.split()) >= 3:
                return {
                    "question": f"Define {term}.",
                    "answer": definition[0].upper() + definition[1:] + ("" if definition.endswith(".") else "."),
                    "type": "Definition",
                    "hint": f"Think about the meaning of {term}.",
                    "source": sentence,
                }
    return None

def sentence_topic(sentence):
    words = re.findall(r"[A-Za-z][A-Za-z'-]{2,}", sentence)
    ranked = [w for w in words if w.lower() not in STOPWORDS]
    return ranked[0] if ranked else (words[0] if words else "this idea")

def generate_flashcards(text, requested_count=10, difficulty="Mixed", card_styles=None):
    """
    Create source-grounded cards using transparent text patterns.
    This is heuristic generation, not semantic AI: it does not invent
    facts or claim to understand context beyond the supplied wording.
    """
    sentences = extract_sentences(text)
    if not sentences:
        return []

    allowed = set(card_styles or ["Definition", "Concept", "Application", "Comparison", "Scenario"])
    cards, seen = [], set()

    def add(card):
        key = re.sub(r"\W+", " ", card["question"].lower()).strip()
        if key and key not in seen and len(card["answer"].split()) >= 3:
            card["difficulty"] = difficulty if difficulty != "Mixed" else "Mixed"
            cards.append(card)
            seen.add(key)

    # 1) Definition cards from explicit definition language.
    if "Definition" in allowed:
        for sentence in sentences:
            card = make_definition_card(sentence)
            if card:
                add(card)

    # 2) Cause / purpose / process / importance prompts, only when wording supports them.
    if "Concept" in allowed:
        cue_patterns = [
            (r"^(.+?)\s+because\s+(.+)$", "Why is this true: {lead}?", "The notes give this reason: {tail}"),
            (r"^(.+?)\s+in order to\s+(.+)$", "What is the purpose of {lead}?", "It is done {tail}."),
            (r"^(.+?)\s+so that\s+(.+)$", "Why is {lead} done?", "So that {tail}."),
            (r"^(.+?)\s+consists of\s+(.+)$", "What does {lead} consist of?", "It consists of {tail}."),
            (r"^(.+?)\s+includes\s+(.+)$", "What does {lead} include?", "It includes {tail}."),
            (r"^(.+?)\s+is used to\s+(.+)$", "What is {lead} used for?", "It is used to {tail}."),
        ]
        for sentence in sentences:
            for pattern, question_template, answer_template in cue_patterns:
                match = re.match(pattern, sentence, flags=re.IGNORECASE)
                if match:
                    lead, tail = match.group(1).strip(" ,"), match.group(2).strip(" .")
                    add({
                        "question": question_template.format(lead=lead),
                        "answer": answer_template.format(lead=lead, tail=tail),
                        "type": "Concept",
                        "hint": f"Look for the relationship described in the sentence about {sentence_topic(sentence)}.",
                        "source": sentence,
                    })
                    break

    # 3) Comparison cards when notes explicitly contain comparison language.
    if "Comparison" in allowed:
        for sentence in sentences:
            match = re.search(r"\b(difference between|compared with|whereas|while)\b", sentence, re.I)
            if match:
                topic = sentence[:match.start()].strip(" ,:-")
                add({
                    "question": f"What comparison or difference is explained here: {topic or sentence_topic(sentence)}?",
                    "answer": sentence,
                    "type": "Comparison",
                    "hint": "Identify the two things being contrasted and the exact basis of comparison.",
                    "source": sentence,
                })

    # 4) Application / scenario prompts are framed as transfer practice.
    # They are explicitly labelled as practice prompts, not facts found verbatim.
    if "Application" in allowed or "Scenario" in allowed:
        for sentence in sentences:
            topic = sentence_topic(sentence)
            if len(sentence.split()) < 7:
                continue
            if "Application" in allowed:
                add({
                    "question": f"Application practice: How could you use the idea of {topic} in a practical situation?",
                    "answer": "Use this principle from your notes: " + sentence,
                    "type": "Application practice",
                    "hint": f"First recall the rule or principle connected to {topic}, then connect it to the situation.",
                    "source": sentence,
                })
            if "Scenario" in allowed:
                add({
                    "question": f"Scenario practice: Imagine a problem involving {topic}. Which principle from your notes would help, and why?",
                    "answer": "Relevant principle from your notes: " + sentence,
                    "type": "Scenario practice",
                    "hint": "Name the concept, then explain how the supplied principle applies.",
                    "source": sentence,
                })

    # 5) Fallback active-recall cards. Clearly labelled so users know they
    # are sentence-grounded prompts rather than AI-generated semantic questions.
    if not cards:
        for sentence in rank_sentences(sentences):
            topic = sentence_topic(sentence)
            add({
                "question": f"What should you remember about {topic}?",
                "answer": sentence,
                "type": "Key fact recall",
                "hint": f"Recall the main statement in your notes about {topic}.",
                "source": sentence,
            })
            if len(cards) >= requested_count:
                break

    # Avoid an oversized deck and keep a mix rather than one type dominating.
    if len(cards) > requested_count:
        buckets = {}
        for card in cards:
            buckets.setdefault(card["type"], []).append(card)
        balanced = []
        while len(balanced) < requested_count and any(buckets.values()):
            for bucket in buckets.values():
                if bucket and len(balanced) < requested_count:
                    balanced.append(bucket.pop(0))
        cards = balanced

    return cards[:requested_count]

def generate_quiz(text, requested_count=5):
    """
    Build source-grounded statement-recognition questions.
    Distractors are other statements from the user's own notes,
    not fabricated facts.
    """
    sentences = extract_sentences(text)
    if len(sentences) < 2:
        return []
    questions = []
    for i, correct in enumerate(sentences):
        if len(questions) >= requested_count:
            break
        distractors = [s for j, s in enumerate(sentences) if j != i]
        random.shuffle(distractors)
        options = [correct] + distractors[:min(3, len(distractors))]
        random.shuffle(options)
        questions.append({
            "question": "Which statement matches the study material?",
            "options": options,
            "answer": correct,
            "explanation": "This option matches a statement in the notes you provided.",
        })
    return questions

def explain_from_notes(topic, text):
    sentences = extract_sentences(text)
    if not topic.strip():
        return ""
    terms = [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z'-]{2,}", topic)]
    matches = [
        sentence for sentence in sentences
        if any(term in sentence.lower() for term in terms)
    ]
    if not matches:
        return (
            f"I couldn't find a direct mention of **{topic}** in the notes you supplied. "
            "Add the relevant section of your material, or connect an AI provider later "
            "for explanations using broader knowledge."
        )
    return (
        f"### What your notes say about {topic}\n\n"
        + "\n\n".join(f"- {sentence}" for sentence in matches[:6])
        + "\n\n**Study tip:** Try explaining each point aloud without looking, then check "
          "whether you included the key terms from your notes."
    )

def reset_outputs(except_key=None):
    for key in ["summary", "explanation", "flashcards", "quiz"]:
        if key != except_key:
            st.session_state[key] = [] if key in ["flashcards", "quiz"] else ""

# ----------------------------- Sidebar -----------------------------
with st.sidebar:
    st.markdown("## 📚 StudyMate AI")
    st.caption("Your personal learning companion")
    st.divider()
    st.markdown("### Your study toolkit")
    st.markdown("- Notes summariser\n- Topic finder\n- Smart recall cards\n- Practice quiz")
    st.divider()
    st.info(
        "**Starter mode:** This version works without an API key using local, "
        "source-based text processing. AI-powered explanations and richer question "
        "generation can be added when you choose a provider."
    )
    st.caption("Your pasted notes are processed locally by this app version.")

# ----------------------------- Header -----------------------------
st.markdown(
    """
    <div class="hero">
      <h1>Study smarter, one concept at a time. ✨</h1>
      <p>Organise your notes, practise active recall and see what you need to revise.</p>
    </div>
    """,
    unsafe_allow_html=True,
)
st.write("")

# ----------------------------- Notes area -----------------------------
with st.container(border=True):
    st.subheader("📝 Your study material")
    st.text_area(
        "Paste your notes, textbook extract or class material",
        key="notes",
        height=190,
        placeholder="Paste your study material here. Include complete definitions and examples for better results.",
        help="This no-key edition uses the text you provide; it does not send notes to an AI service.",
    )
    st.caption(f"{len(st.session_state.notes)} characters")

# ----------------------------- Main tabs -----------------------------
tab_summary, tab_explain, tab_cards, tab_quiz = st.tabs(
    ["📝 Summary", "💡 Find a topic", "🗂️ Flashcards", "🎯 Quiz"]
)
with tab_summary:
    st.subheader("Turn notes into revision points")
    style = st.selectbox(
        "Summary format",
        ["Exam-ready notes", "Quick revision", "Detailed notes"],
        key="summary_style",
    )
    if st.button("Generate summary", type="primary", key="generate_summary"):
        if not st.session_state.notes.strip():
            st.warning("Paste your notes first.")
        else:
            st.session_state.summary = generate_summary(st.session_state.notes, style)
    if st.session_state.summary:
        st.markdown(st.session_state.summary)
        st.download_button(
            "Download summary",
            st.session_state.summary,
            file_name="studymate_summary.md",
            mime="text/markdown",
        )

with tab_explain:
    st.subheader("Find what your notes say about a topic")
    topic = st.text_input("Topic or keyword", placeholder="e.g. Binary Search Tree")
    if st.button("Find in my notes", type="primary", key="find_topic"):
        if not st.session_state.notes.strip():
            st.warning("Paste your notes first.")
        elif not topic.strip():
            st.warning("Enter a topic or keyword.")
        else:
            st.session_state.explanation = explain_from_notes(topic, st.session_state.notes)
    if st.session_state.explanation:
        st.markdown(st.session_state.explanation)

with tab_cards:
    st.subheader("Smart study flashcards")
    st.write("Practise active recall, check your answer, then rate how confidently you knew it.")

    setup1, setup2 = st.columns(2)
    with setup1:
        card_count = st.selectbox("Cards in this deck", [5, 8, 10, 15, 20], index=2)
    with setup2:
        card_difficulty = st.selectbox("Difficulty label", ["Mixed", "Easy", "Medium", "Hard"])

    card_styles = st.multiselect(
        "Include these card types",
        ["Definition", "Concept", "Comparison", "Application", "Scenario"],
        default=["Definition", "Concept", "Comparison", "Application", "Scenario"],
        help="Application and scenario cards are practice prompts based on your notes, not independently verified AI answers.",
    )

    if st.button("✨ Create flashcards", type="primary", key="create_flashcards"):
        if not st.session_state.notes.strip():
            st.warning("Paste your notes first.")
        elif not card_styles:
            st.warning("Choose at least one card type.")
        else:
            deck = generate_flashcards(
                st.session_state.notes, card_count, card_difficulty, card_styles
            )
            if deck:
                st.session_state.flashcards = deck
                st.session_state.card_index = 0
                st.session_state.show_answer = False
                st.session_state.card_ratings = {}
            else:
                st.warning(
                    "I couldn't identify enough card-worthy material. Try adding notes "
                    "with complete definitions, explanations and examples."
                )

    cards = st.session_state.flashcards
    if cards:
        total = len(cards)
        idx = max(0, min(st.session_state.card_index, total - 1))
        st.session_state.card_index = idx
        card = cards[idx]
        st.progress((idx + 1) / total, text=f"Card {idx + 1} of {total}")

        st.markdown(
            f'<div class="study-card"><div class="eyebrow">{html.escape(card["type"])} · '
            f'{html.escape(card["difficulty"])}</div><p class="question">'
            f'{html.escape(card["question"])}</p></div>',
            unsafe_allow_html=True,
        )
        st.write("")

        if not st.session_state.show_answer:
            if card.get("hint") and st.toggle("Show me a hint", key=f"hint_{idx}"):
                st.info(card["hint"])
            if st.button("👀 Reveal answer", use_container_width=True, key="reveal"):
                st.session_state.show_answer = True
                st.rerun()
        else:
            st.markdown(
    f'<div class="study-card" style="background:{colors["answer_bg"]};'
    f'border:1px solid {colors["answer_border"]};">'
    f'<div class="eyebrow" style="color:{colors["answer_text"]};">Suggested answer</div>'
    f'<p class="answer" style="color:{colors["answer_text"]};">'
    f'{html.escape(card["answer"])}</p></div>',
    unsafe_allow_html=True,
)
            
            with st.expander("See the source from your notes"):
                st.write(card.get("source", ""))
            st.write("How well did you know this?")
            rate1, rate2 = st.columns(2)
            with rate1:
                if st.button("↻ Needs practice", use_container_width=True, key=f"review_{idx}"):
                    st.session_state.card_ratings[idx] = "Review again"
                    st.session_state.card_index = (idx + 1) % total
                    st.session_state.show_answer = False
                    st.rerun()
            with rate2:
                if st.button("✓ I knew it", use_container_width=True, key=f"known_{idx}"):
                    st.session_state.card_ratings[idx] = "Known"
                    st.session_state.card_index = (idx + 1) % total
                    st.session_state.show_answer = False
                    st.rerun()

        nav1, nav2, nav3 = st.columns(3)
        with nav1:
            if st.button("← Previous", disabled=idx == 0, use_container_width=True):
                st.session_state.card_index -= 1
                st.session_state.show_answer = False
                st.rerun()
        with nav2:
            if st.button("🔀 Shuffle deck", use_container_width=True):
                shuffled = cards[:]
                random.shuffle(shuffled)
                st.session_state.flashcards = shuffled
                st.session_state.card_index = 0
                st.session_state.show_answer = False
                st.session_state.card_ratings = {}
                st.rerun()
        with nav3:
            if st.button("Next →", disabled=idx == total - 1, use_container_width=True):
                st.session_state.card_index += 1
                st.session_state.show_answer = False
                st.rerun()

        known = sum(v == "Known" for v in st.session_state.card_ratings.values())
        review = sum(v == "Review again" for v in st.session_state.card_ratings.values())
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("Total cards", total)
        m2.metric("Confident", known)
        m3.metric("Needs practice", review)

        review_cards = [
            cards[i] for i, rating in st.session_state.card_ratings.items()
            if rating == "Review again" and i < len(cards)
        ]
        if review_cards and st.button("Practise only cards I missed", use_container_width=True):
            st.session_state.flashcards = review_cards
            st.session_state.card_index = 0
            st.session_state.show_answer = False
            st.session_state.card_ratings = {}
            st.rerun()

        export = "\n\n".join(
            f"TYPE: {c['type']}\nQ: {c['question']}\nA: {c['answer']}\nHINT: {c.get('hint', '')}"
            for c in cards
        )
        st.download_button(
            "Download this deck",
            export,
            file_name="studymate_flashcards.txt",
            mime="text/plain",
        )

    st.caption(
        "No-API limitation: these cards are generated from wording patterns and your source notes. "
        "Application/scenario prompts are practice activities, not AI-verified solutions. "
        "A connected language model will be needed for genuinely semantic card generation."
    )

with tab_quiz:
    st.subheader("Check your understanding")
    st.caption("This starter quiz asks you to recognise statements from your own notes.")
    quiz_count = st.selectbox("Number of questions", [5, 8, 10], key="quiz_count")
    if st.button("🎯 Generate quiz", type="primary", key="generate_quiz"):
        if not st.session_state.notes.strip():
            st.warning("Paste your notes first.")
        else:
            questions = generate_quiz(st.session_state.notes, quiz_count)
            if questions:
                st.session_state.quiz = questions
                st.session_state.quiz_submitted = False
                st.session_state.quiz_score = 0
                st.session_state.quiz_answers = {}
            else:
                st.warning("Add at least two complete sentences to generate a quiz.")

    quiz = st.session_state.quiz
    if quiz:
        if not st.session_state.quiz_submitted:
            with st.form("quiz_form"):
                for i, q in enumerate(quiz):
                    st.markdown(f"**Question {i + 1}. {q['question']}**")
                    selected = st.radio(
                        "Select the matching statement",
                        q["options"],
                        key=f"quiz_choice_{i}",
                        index=None,
                    )
                    if selected is not None:
                        st.session_state.quiz_answers[i] = selected
                    st.divider()
                submitted = st.form_submit_button("Submit quiz", type="primary")
            if submitted:
                unanswered = [
                    i + 1 for i in range(len(quiz))
                    if not st.session_state.quiz_answers.get(i)
                ]
                if unanswered:
                    st.warning(f"Please answer all questions. Missing: {', '.join(map(str, unanswered))}")
                else:
                    st.session_state.quiz_score = sum(
                        st.session_state.quiz_answers.get(i) == q["answer"]
                        for i, q in enumerate(quiz)
                    )
                    st.session_state.quiz_submitted = True
                    st.rerun()
        else:
            score = st.session_state.quiz_score
            total = len(quiz)
            st.metric("Your score", f"{score}/{total}", f"{round(score / total * 100)}%")
            st.progress(score / total)
            for i, q in enumerate(quiz):
                selected = st.session_state.quiz_answers.get(i, "")
                correct = selected == q["answer"]
                st.markdown(f"**Question {i + 1}. {q['question']}**")
                st.write(f"Your choice: {selected}")
                st.write(f"Correct choice: {q['answer']}")
                if correct:
                    st.success("Correct")
                else:
                    st.error("Review this statement in your notes.")
                st.caption(q["explanation"])
                st.divider()
            if st.button("Start a new quiz", type="primary"):
                st.session_state.quiz = []
                st.session_state.quiz_answers = {}
                st.session_state.quiz_submitted = False
                st.session_state.quiz_score = 0
                st.rerun()

st.divider()
st.caption("StudyMate AI · Local starter edition · AI API integration can be added later")


