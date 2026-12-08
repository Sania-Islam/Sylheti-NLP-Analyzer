import re
import io
from datetime import datetime

import pandas as pd
import streamlit as st

# ============================================================
# Sylheti-English NLP Analyzer
# Research prototype: dictionary/rule-based predictions.
# Predictions must be checked by fluent/native Sylheti annotators.
# ============================================================

st.set_page_config(
    page_title="Sylheti NLP Analyzer",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ------------------------- Starter lexicons -------------------------

SYLHETI_WORDS = {
     "ami", "amra", "tui", "tumra", "tomra", "tora",
    "ajke", "aijka", "ajk", "aij",
    "jaimu", "jam", "jamu", "jaiba", "jaibo",
    "khaimu", "khai", "kha", "khamu","khaitam","khaisina",
    "gese", "gesey", "ase", "ache", "asey", "nai",
    "o", "ar", "r", "na", "ki", "kita", "kene",
    "tumare", "amare", "amar", "tumar", "tor", "tar", "oder",
    "bari", "ghor", "bhat", "pani", "amma", "abba",
    "kori", "korbo", "korim", "gesilam", "dekhmu", "dekhbo",
    "dekhi", "dakho", "koi", "kun", "kuno", "manush", "aibay", "kaitam", 
    "bhalo", "valo", "kharap", "onek", "beshi", "kom", "kormu", "kotosmy", "bade",
    "ekhon", "hon", "hune", "aita", "oita", "eita", "eikhane", "aw", "sari", "chari",
    "oikhane", "kintu", "jodi", "tahole", "ken", "karon","dekat", "Amr","dibo", "kaj",
    "soril", "bala", "nay", "ekloge", "baire", "kaimu", "koydin", "bade", "notun", "ekta",
    "or", "borti", "oimu", "ami", "khub", "lagi", "somoy", "korsi", "jaitam", "kaibay", "taratari",
    
}

ENGLISH_WORDS = {
    "shopping", "school", "college", "university", "computer",
    "mobile", "phone", "internet", "facebook", "youtube",
    "beautiful", "good", "bad", "today", "tomorrow", "yesterday",
    "go", "going", "come", "coming", "eat", "eating", "like",
    "love", "study", "class", "friend", "meeting", "movie",
    "movies", "cinema", "book", "game", "video", "music",
    "online", "offline", "market", "office", "work", "teacher",
    "student", "assignment", "project", "research", "data",
    "sentence", "language", "English", "Bangla", "paper",
    "laptop", "desktop", "browser", "website", "application",
    "analyzer", "analysis", "download", "upload", "file",
}

SYLHETI_POS = {
    "pronouns": {"ami", "amra", "tumi", "tumra", "tomra", "tora",
                 "tumare", "amare", "amar", "tumar", "tor", "tar", "oder"},
    "verbs": {"jaimu", "jam", "jamu", "jaiba", "jaibo", "khaimu",
              "khai", "kha", "khamu", "gese", "gesey", "ase", "ache",
              "asey", "kori", "korbo", "korim", "gesilam", "dekhmu",
              "dekhbo", "dekhi", "dakho", "koi"},
    "adverbs": {"ajke", "aijka", "ajk", "aij", "ekhon", "hon", "onek", "beshi"},
    "particles": {"o", "ar", "r", "na", "ki", "kita", "kene", "kintu", "jodi", "tahole"},
    "adjectives": {"bhalo", "valo", "kharap", "kom"},
    "nouns": {"bari", "ghor", "bhat", "pani", "ma", "baba", "manush"},
}

ENGLISH_POS = {
    "pronouns": {"i", "you", "he", "she", "we", "they", "it"},
    "verbs": {"go", "going", "come", "coming", "eat", "eating", "like",
              "love", "study", "work", "download", "upload"},
    "adverbs": {"today", "tomorrow", "yesterday", "online", "offline"},
    "adjectives": {"beautiful", "good", "bad"},
    "nouns": {"shopping", "school", "college", "university", "computer",
              "mobile", "phone", "internet", "facebook", "youtube",
              "friend", "meeting", "movie", "movies", "cinema", "book",
              "game", "video", "music", "market", "office", "teacher",
              "student", "assignment", "project", "research", "data",
              "sentence", "language", "english", "bangla", "paper",
              "laptop", "desktop", "browser", "website", "application",
              "analyzer", "analysis", "file"},
}

LANGUAGES = ["Sylheti", "English", "Unknown", "Punctuation"]
POS_TAGS = ["PRON", "VERB", "NOUN", "ADV", "ADJ", "PART", "DET",
            "ADP", "CONJ", "AUX", "NUM", "PUNCT", "UNKNOWN"]

# ------------------------- Core NLP functions -------------------------

def tokenize(sentence: str):
    """Tokenize Roman-script words (including apostrophes), numbers and punctuation."""
    return re.findall(r"[A-Za-z]+(?:['’][A-Za-z]+)?|\d+(?:[.,]\d+)?|[^\w\s]", str(sentence))


def identify_language(token: str, syl_words=None, eng_words=None):
    syl_words = syl_words or SYLHETI_WORDS
    eng_words = eng_words or ENGLISH_WORDS
    word = token.lower()
    if not word.isalpha():
        return "Punctuation" if re.fullmatch(r"[^\w\s]+", token) else "Unknown"
    if word in syl_words:
        return "Sylheti"
    if word in eng_words:
        return "English"
    return "Unknown"


def identify_pos(token: str, language: str):
    word = token.lower()
    if not word.isalpha():
        return "PUNCT"
    if language == "Sylheti":
        groups = SYLHETI_POS
    elif language == "English":
        groups = ENGLISH_POS
    else:
        return "UNKNOWN"

    for group, words in groups.items():
        if word in words:
            return {
                "pronouns": "PRON", "verbs": "VERB", "adverbs": "ADV",
                "particles": "PART", "adjectives": "ADJ", "nouns": "NOUN"
            }[group]
    return "UNKNOWN"


def analyze_sentence(sentence: str, syl_words=None, eng_words=None):
    tokens = tokenize(sentence)
    rows = []
    for i, token in enumerate(tokens, start=1):
        lang = identify_language(token, syl_words, eng_words)
        rows.append({
            "Position": i,
            "Token": token,
            "Language": lang,
            "POS": identify_pos(token, lang),
        })

    # Count transitions between adjacent known language tokens.
    # Unknown tokens and punctuation are skipped; this is a heuristic.
    boundaries = []
    previous = None
    for row in rows:
        current = row["Language"]
        if current not in {"Sylheti", "English"}:
            continue
        if previous and current != previous["Language"]:
            boundaries.append({
                "From token": previous["Token"],
                "To token": row["Token"],
                "Boundary": f'{previous["Token"]} → {row["Token"]}',
                "Switch": f'{previous["Language"]} → {current}',
            })
        previous = row

    known = {r["Language"] for r in rows if r["Language"] in {"Sylheti", "English"}}
    if len(known) == 2:
        label = "Sylheti-English mixed"
    elif len(known) == 1:
        label = f"{next(iter(known))} monolingual (among recognized tokens)"
    else:
        label = "Unclassified"

    return rows, boundaries, label


def make_lexicon_df():
    entries = ([{"Word": w, "Language": "Sylheti"} for w in sorted(SYLHETI_WORDS)] +
               [{"Word": w, "Language": "English"} for w in sorted(ENGLISH_WORDS)])
    return pd.DataFrame(entries)


def csv_bytes(df):
    return df.to_csv(index=False).encode("utf-8-sig")


# ------------------------- Styling -------------------------

st.markdown("""
<style>
    .block-container {padding-top: 1.7rem; padding-bottom: 2.5rem; max-width: 1450px;}
    [data-testid="stMetric"] {background: linear-gradient(135deg, rgba(34,139,110,.10), rgba(64,120,190,.08)); padding: 14px 16px; border: 1px solid rgba(120,140,160,.20); border-radius: 14px;}
    .hero {padding: 1.35rem 1.5rem; border-radius: 18px; background: linear-gradient(120deg, #123c45, #176b68 60%, #397d91); color: white; margin-bottom: 1rem;}
    .hero p {color: #e4f2f2; margin-bottom: 0;}
    .small-note {font-size: .86rem; color: #7a8794;}
</style>
""", unsafe_allow_html=True)

# ------------------------- Sidebar / navigation -------------------------

with st.sidebar:
    st.markdown("## 🌐 Sylheti NLP")
    st.caption("Research prototype")
    page = st.radio(
        "Navigation",
        ["Overview", "Sentence Analyzer", "Dataset Analyzer", "Lexicon Manager", "About & Limitations"],
        label_visibility="visible",
    )
    st.divider()
    st.caption("Current method")
    st.info("Dictionary + rule-based baseline\n\nNot a trained or validated NLP model.")

st.markdown("""
<div class="hero">
  <h1 style="margin:0;">Sylheti-English NLP Analyzer</h1>
  <p>Explore tokenization, word-level language labels, POS tags and language-switch boundaries.</p>
</div>
""", unsafe_allow_html=True)

# ------------------------- Overview -------------------------

if page == "Overview":
    st.subheader("Research workspace")
    c1, c2, c3 = st.columns(3)
    c1.metric("Starter Sylheti entries", len(SYLHETI_WORDS))
    c2.metric("Starter English entries", len(ENGLISH_WORDS))
    c3.metric("Analysis modules", "4")
    st.markdown("### What you can do")
    cols = st.columns(2)
    with cols[0]:
        st.markdown("**🔎 Sentence analysis**")
        st.write("Enter one Roman-script sentence and inspect its tokens, language labels, POS tags and switch boundaries.")
        st.markdown("**📊 Dataset analysis**")
        st.write("Upload a CSV file, analyze every sentence and export token-level and sentence-level results.")
    with cols[1]:
        st.markdown("**📝 Manual correction**")
        st.write("Review predicted labels and POS tags in an editable table before exporting corrected annotations.")
        st.markdown("**📚 Lexicon manager**")
        st.write("Download the starter lexicon, edit it in a spreadsheet and upload your reviewed vocabulary.")
    st.warning("The starter vocabulary is incomplete. Unknown means 'not found in this small lexicon', not necessarily 'not Sylheti'.")

# ------------------------- Sentence Analyzer -------------------------

elif page == "Sentence Analyzer":
    st.subheader("Single sentence analysis")
    sentence = st.text_area(
        "Enter a Roman-script Sylheti-English sentence",
        value="Ami ajke shopping o jaimu",
        height=100,
        placeholder="Example: Ami ajke shopping o jaimu",
    )
    run = st.button("Analyze sentence", type="primary", use_container_width=False)
    if run:
        if not sentence.strip():
            st.warning("Please enter a sentence.")
        else:
            rows, boundaries, label = analyze_sentence(sentence)
            df = pd.DataFrame(rows)
            st.session_state["last_sentence"] = sentence
            st.session_state["last_sentence_df"] = df
            st.session_state["last_boundaries"] = pd.DataFrame(boundaries)
            st.session_state["last_label"] = label

    if "last_sentence_df" in st.session_state:
        df = st.session_state["last_sentence_df"].copy()
        boundaries_df = st.session_state["last_boundaries"]
        label = st.session_state["last_label"]
        st.markdown(f"**Sentence:** `{st.session_state['last_sentence']}`")
        st.success(f"Sentence classification: {label}")
        counts = df["Language"].value_counts().to_dict()
        total = len(df)
        recognized = counts.get("Sylheti", 0) + counts.get("English", 0)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total tokens", total)
        m2.metric("Sylheti", counts.get("Sylheti", 0))
        m3.metric("English", counts.get("English", 0))
        m4.metric("Unknown", counts.get("Unknown", 0))
        if total:
            st.caption(f"Recognized Sylheti/English tokens: {recognized}/{total}")
        st.markdown("### Token-level analysis")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.markdown("### Code-switch boundaries")
        if not boundaries_df.empty:
            st.dataframe(boundaries_df, use_container_width=True, hide_index=True)
        else:
            st.info("No switch was found between recognized Sylheti and English tokens.")
        chart = df["Language"].value_counts().reindex(
            ["Sylheti", "English", "Unknown", "Punctuation"], fill_value=0
        )
        st.markdown("### Language distribution")
        st.bar_chart(chart)
        st.download_button(
            "⬇ Download token analysis (CSV)",
            data=csv_bytes(df),
            file_name="sylheti_sentence_analysis.csv",
            mime="text/csv",
        )

# ------------------------- Dataset Analyzer -------------------------

elif page == "Dataset Analyzer":
    st.subheader("Batch dataset analysis")
    st.write("Upload a CSV with a column named **Code-switched sentence**. UTF-8 CSV is recommended.")
    uploaded = st.file_uploader("Choose a CSV file", type=["csv"], key="dataset_upload")
    if uploaded is not None:
        try:
            data = pd.read_csv(uploaded)
            st.markdown("#### Dataset preview")
            st.dataframe(data.head(10), use_container_width=True, hide_index=True)
            if "Code-switched sentence" not in data.columns:
                st.error("Required column not found: `Code-switched sentence`.")
            elif st.button("Analyze entire dataset", type="primary"):
                token_rows, sentence_rows, boundary_rows = [], [], []
                progress = st.progress(0)
                total_sentences = len(data)
                for idx, sentence in enumerate(data["Code-switched sentence"].fillna("").astype(str)):
                    rows, boundaries, label = analyze_sentence(sentence)
                    counts = pd.Series([r["Language"] for r in rows]).value_counts().to_dict()
                    sentence_id = data.iloc[idx]["ID"] if "ID" in data.columns else idx + 1
                    sentence_rows.append({
                        "Sentence ID": sentence_id,
                        "Sentence": sentence,
                        "Sentence Label": label,
                        "Token Count": len(rows),
                        "Sylheti Count": counts.get("Sylheti", 0),
                        "English Count": counts.get("English", 0),
                        "Unknown Count": counts.get("Unknown", 0),
                        "Switch Count": len(boundaries),
                    })
                    for row in rows:
                        token_rows.append({
                            "Sentence ID": sentence_id,
                            "Sentence": sentence,
                            **row,
                            "Sentence Label": label,
                        })
                    for boundary in boundaries:
                        boundary_rows.append({"Sentence ID": sentence_id, "Sentence": sentence, **boundary})
                    progress.progress((idx + 1) / max(total_sentences, 1))
                st.session_state["batch_tokens"] = pd.DataFrame(token_rows)
                st.session_state["batch_sentences"] = pd.DataFrame(sentence_rows)
                st.session_state["batch_boundaries"] = pd.DataFrame(boundary_rows)

        except Exception as exc:
            st.error(f"Could not read or analyze this CSV: {exc}")

    if "batch_tokens" in st.session_state:
        token_df = st.session_state["batch_tokens"].copy().reset_index(drop=True)
        sentence_df = st.session_state["batch_sentences"].copy()
        boundary_df = st.session_state["batch_boundaries"].copy()
        st.markdown("### Dataset summary")
        total_s = len(sentence_df)
        total_t = len(token_df)
        syl_total = int((token_df["Language"] == "Sylheti").sum()) if total_t else 0
        eng_total = int((token_df["Language"] == "English").sum()) if total_t else 0
        unk_total = int((token_df["Language"] == "Unknown").sum()) if total_t else 0
        a, b, c, d = st.columns(4)
        a.metric("Sentences", total_s)
        b.metric("Tokens", total_t)
        c.metric("Sylheti tokens", syl_total)
        d.metric("English tokens", eng_total)
        st.caption(f"Unknown tokens: {unk_total} | Detected switches: {len(boundary_df)}")
        st.markdown("### Sentence-level results")
        st.dataframe(sentence_df, use_container_width=True, hide_index=True)
        st.markdown("### Token-level results & manual correction")
        st.write("Edit the Language or POS cells to create a reviewed annotation file.")
        edited = st.data_editor(
            token_df,
            use_container_width=True,
            hide_index=True,
            num_rows="fixed",
            disabled=["Sentence ID", "Sentence", "Position", "Token", "Sentence Label"],
            column_config={
                "Language": st.column_config.SelectboxColumn("Language", options=LANGUAGES, required=True),
                "POS": st.column_config.SelectboxColumn("POS", options=POS_TAGS, required=True),
            },
            key="token_editor_v2",
        )
        st.markdown("### Detected code-switch boundaries")
        if not boundary_df.empty:
            st.dataframe(boundary_df, use_container_width=True, hide_index=True)
        else:
            st.info("No code-switch boundaries detected among recognized words.")
        d1, d2, d3 = st.columns(3)
        d1.download_button("⬇ Token annotations CSV", csv_bytes(edited), "token_annotations.csv", "text/csv")
        d2.download_button("⬇ Sentence summary CSV", csv_bytes(sentence_df), "sentence_summary.csv", "text/csv")
        d3.download_button("⬇ Boundaries CSV", csv_bytes(boundary_df), "switch_boundaries.csv", "text/csv")

# ------------------------- Lexicon Manager -------------------------

elif page == "Lexicon Manager":
    st.subheader("Starter vocabulary")
    st.write("This is a small editable starter list, not a complete dictionary.")
    lex_df = make_lexicon_df()
    st.dataframe(lex_df, use_container_width=True, hide_index=True, height=420)
    st.download_button(
        "⬇ Download lexicon CSV",
        data=csv_bytes(lex_df),
        file_name="sylheti_english_lexicon.csv",
        mime="text/csv",
    )
    st.markdown("### Upload your reviewed lexicon")
    st.write("Prepare a CSV with two columns: `Word` and `Language`. Language must be Sylheti or English.")
    lex_upload = st.file_uploader("Upload lexicon CSV", type=["csv"], key="lexicon_upload")
    if lex_upload is not None:
        try:
            custom = pd.read_csv(lex_upload)
            if not {"Word", "Language"}.issubset(custom.columns):
                st.error("The CSV must contain Word and Language columns.")
            else:
                custom["Word"] = custom["Word"].astype(str).str.strip().str.lower()
                custom["Language"] = custom["Language"].astype(str).str.strip().str.title()
                invalid = custom[~custom["Language"].isin(["Sylheti", "English"])]
                if not invalid.empty:
                    st.error("Only Sylheti and English are accepted in the Language column.")
                else:
                    st.success(f"Loaded {len(custom)} vocabulary entries for this session.")
                    st.dataframe(custom, use_container_width=True, hide_index=True)
                    st.info("To make this lexicon permanent, replace the starter sets in app.py or save the reviewed CSV with your project.")
        except Exception as exc:
            st.error(f"Could not read lexicon: {exc}")

# ------------------------- About -------------------------

elif page == "About & Limitations":
    st.subheader("About this research prototype")
    st.write(
        "The application provides a transparent dictionary/rule-based baseline "
        "for Roman-script Sylheti-English text."
    )
    st.markdown("""
    **Current modules**
    - Tokenization
    - Word-level language identification (Sylheti / English / Unknown)
    - Basic POS tagging
    - Heuristic code-switch boundary detection
    - Dataset upload, batch analysis and CSV export
    - Manual correction of token-level predictions
    """)
    st.warning("""
    **Research limitations**
    - The starter lexicon is incomplete and may miss valid Sylheti spellings.
    - A word marked Unknown is not necessarily non-Sylheti.
    - Romanized Sylheti spelling varies between speakers and writers.
    - POS tags are rule-based guesses and need human verification.
    - Switch boundaries are counted between adjacent recognized language tokens; skipped Unknown tokens may make the displayed boundary non-adjacent in the original sentence.
    - This prototype does not use Qwen or another LLM yet.
    """)
    st.markdown("**Recommended research workflow:** create gold-standard labels with native/fluent Sylheti annotators, freeze the test set, run the same test set through each model, and calculate precision, recall and F1-score.")

st.divider()
st.caption("Sylheti-English NLP Analyzer · Research prototype · Dictionary/rule-based baseline")
