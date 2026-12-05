    
import gradio as gr
import json
import re
import os
from google import genai

# ------------------------------------------
# CONFIGURATION
# ------------------------------------------

MODEL = "gemini-3.5-flash-lite"

THEOLOGIANS = [
    "Augustine",
    "John Calvin",
    "Matthew Henry",
    "Charles Spurgeon",
    "John Chrysostom",
    "F.F. Bruce",
    "N.T. Wright",
]

gemini_client = None


def get_client():
    global gemini_client

    if gemini_client is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY was not found.")
        gemini_client = genai.Client(api_key=api_key)

    return gemini_client


def ask_gemini(prompt):
    client = get_client()
    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
    )
    return response.text


def extract_json(response_text):
    cleaned = response_text.strip()
    cleaned = re.sub(r"^```json\s*", "", cleaned)
    cleaned = re.sub(r"^```\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            return json.loads(cleaned[start:end + 1])
        raise ValueError("The AI did not return valid structured commentary.")


# ------------------------------------------
# MAIN BIBLE COMMENTARY
# ------------------------------------------

def generate_commentary(verse):
    if not verse or not verse.strip():
        message = "Please enter a Bible passage first."
        return (message,) * 7

    prompt = f"""
You are a careful Bible study assistant.

Prepare a detailed but understandable Bible study of:
{verse}

Return ONLY a valid JSON object with these exact keys:

{{
  "general_commentary": "",
  "biblical_context": "",
  "historical_context": "",
  "greek_word_study": "",
  "hebrew_word_study": "",
  "cross_references": "",
  "practical_application": ""
}}

INSTRUCTIONS:

1. GENERAL COMMENTARY:
Explain the meaning of the passage carefully and clearly.
Consider the surrounding verses and the author's message.

2. BIBLICAL CONTEXT:
Explain what happens before and after this passage.
Explain how it fits into the book and the wider biblical message.

3. HISTORICAL CONTEXT:
Discuss the relevant historical setting, audience, culture,
customs, and circumstances. Do not invent historical facts.

4. GREEK WORD STUDY:
Identify important Greek words when relevant, especially for
New Testament passages. Include the original Greek spelling,
transliteration, meaning, and significance in context.
Do not invent Greek words or claim a word appears in the
original text when it does not.

5. HEBREW WORD STUDY:
Identify important Hebrew words when relevant, especially for
Old Testament passages. Include the original Hebrew spelling,
transliteration, meaning, and significance in context.
Do not invent Hebrew words or claim a word appears in the
original text when it does not.

If Greek or Hebrew is not relevant to the passage, explain
why rather than forcing a word study.

6. CROSS REFERENCES:
Give relevant Bible references and briefly explain how
each connects to the passage. Verify that references are
relevant. Do not invent Bible references.

7. PRACTICAL APPLICATION:
Give thoughtful, realistic applications for a Christian
reader today. Distinguish the passage's original meaning
from modern application.

Be biblically responsible. Distinguish established facts
from interpretation. Do not fabricate quotations, sources,
historical details, or original-language definitions.

Use clear headings and readable Markdown inside each JSON value.
"""

    try:
        result = extract_json(ask_gemini(prompt))
        keys = [
            "general_commentary",
            "biblical_context",
            "historical_context",
            "greek_word_study",
            "hebrew_word_study",
            "cross_references",
            "practical_application",
        ]
        return tuple(
            result.get(key, "The commentary for this section was not returned.")
            for key in keys
        )
    except Exception as error:
        message = (
            "### Unable to generate commentary\n\n"
            f"{str(error)}\n\n"
            "Check that your Gemini API key is available and that "
            "your API quota has not been exceeded."
        )
        return (message,) * 7


# ------------------------------------------
# THEOLOGIAN COMMENTARY
# ------------------------------------------

def view_theologian_commentary(verse, theologian):
    if not verse or not verse.strip():
        return "Please enter a Bible passage first."

    if not theologian:
        return "Choose a theologian to view their perspective."

    prompt = f"""
You are assisting with historical Christian theological research.

Passage: {verse}
Theologian: {theologian}

Explain how this theologian has understood or might be understood
to interpret this passage, based on their documented writings
and established theological positions.

Requirements:
- Focus on this specific Bible passage.
- Explain the theologian's interpretation in clear language.
- Identify relevant themes in their theology.
- Where possible, name a published work and relevant section
  that supports the interpretation.
- Never invent book titles, page numbers, quotations, or citations.
- Do not present an AI-generated paraphrase as a direct quotation.
- Clearly say when a specific interpretation or source cannot
  be verified.
- Distinguish the theologian's documented position from
  a reasonable inference about their position.
- Do not imply that all theologians agree.

Finish with a short section titled "Study Considerations"
explaining what readers should keep in mind when evaluating
this interpretation.
"""

    try:
        return ask_gemini(prompt)
    except Exception as error:
        return (
            "### Unable to generate theologian commentary\n\n"
            f"{str(error)}"
        )


# ------------------------------------------
# PERSONAL NOTES
# ------------------------------------------

def display_saved_notes(notes):
    if not notes:
        return "You have not saved any notes yet."

    output = "## My Saved Notes\n\n"
    for number, note in enumerate(reversed(notes), 1):
        output += f"### Note {number}: {note['verse']}\n"
        output += f"**My Personal Revelation:**\n\n{note['revelation']}\n\n"
        output += f"**My Study Notes:**\n\n{note['study_notes']}\n\n"
        output += "---\n\n"

    return output


def save_personal_note(verse, revelation, study_notes, saved_notes):
    if not verse or not verse.strip():
        return saved_notes or [], "Please enter a Bible passage before saving."

    revelation = revelation or ""
    study_notes = study_notes or ""

    if not revelation.strip() and not study_notes.strip():
        return saved_notes or [], "Write a personal reflection or study note first."

    updated_notes = list(saved_notes or [])
    updated_notes.append({
        "verse": verse.strip(),
        "revelation": revelation.strip() or "No personal reflection added.",
        "study_notes": study_notes.strip() or "No additional study notes.",
    })

    return updated_notes, display_saved_notes(updated_notes)


# ------------------------------------------
# COMMUNITY COMMENTS AND RATINGS
# ------------------------------------------

def display_reviews(reviews):
    if not reviews:
        return "No community comments yet. Be the first to contribute."

    output = "## Community Comments\n\n"
    for review in reversed(reviews):
        stars = "⭐" * review["rating"]
        output += f"**Passage:** {review['verse']}\n\n"
        output += f"**Rating:** {stars}\n\n"
        output += f"{review['comment']}\n\n"
        output += "---\n\n"

    return output


def submit_review(verse, rating, comment, reviews):
    if not verse or not verse.strip():
        return reviews or [], "Please enter a Bible passage first."

    if not comment or not comment.strip():
        return reviews or [], "Please write a comment before submitting."

    updated_reviews = list(reviews or [])
    updated_reviews.append({
        "verse": verse.strip(),
        "rating": int(rating),
        "comment": comment.strip(),
    })

    return updated_reviews, display_reviews(updated_reviews)


# ------------------------------------------
# SIDEBAR NAVIGATION
# ------------------------------------------

STUDY_SECTIONS = [
    "General Commentary",
    "Biblical Context",
    "Historical Context",
    "Greek Word Study",
    "Hebrew Word Study",
    "Cross-References",
    "Practical Application",
    "Theologians",
]


def show_section(section):
    return [
        gr.update(visible=section == "General Commentary"),
        gr.update(visible=section == "Biblical Context"),
        gr.update(visible=section == "Historical Context"),
        gr.update(visible=section == "Greek Word Study"),
        gr.update(visible=section == "Hebrew Word Study"),
        gr.update(visible=section == "Cross-References"),
        gr.update(visible=section == "Practical Application"),
        gr.update(visible=section == "Theologians"),
    ]


# ------------------------------------------
# NAVY, BLACK AND GOLD INTERFACE
# ------------------------------------------

CUSTOM_CSS = """
:root {
    --navy: #071426;
    --navy-light: #10233d;
    --black: #05080f;
    --gold: #d6ad55;
    --gold-light: #f0d28b;
    --soft-white: #f3f1eb;
    --muted: #b9c2d0;
}

body, .gradio-container {
    background: linear-gradient(135deg, #05080f 0%, #071426 58%, #0b1930 100%) !important;
    color: var(--soft-white) !important;
}

.gradio-container {
    max-width: 1500px !important;
}

#app-header {
    border: 1px solid rgba(214, 173, 85, 0.35);
    border-radius: 18px;
    padding: 24px 28px;
    background: linear-gradient(110deg, #0b1930, #05080f);
    margin-bottom: 18px;
}

#app-header h1 {
    color: var(--gold-light) !important;
    letter-spacing: 0.4px;
}

#app-header p, .muted-text {
    color: var(--muted) !important;
}

#passage-area, #sidebar, #study-panel, #notes-area, #community-area {
    background: rgba(8, 19, 36, 0.92) !important;
    border: 1px solid rgba(214, 173, 85, 0.25) !important;
    border-radius: 16px !important;
    padding: 18px !important;
}

#sidebar {
    min-width: 220px;
}

#sidebar label, #sidebar span {
    color: var(--soft-white) !important;
}

#sidebar input:checked + span {
    color: var(--gold-light) !important;
}

.gradio-container button.primary {
    background: linear-gradient(90deg, #b88b36, #e0bd70) !important;
    color: #111827 !important;
    border: none !important;
    font-weight: 700 !important;
}

.gradio-container button {
    border-color: rgba(214, 173, 85, 0.55) !important;
}

.gradio-container input, .gradio-container textarea,
.gradio-container select {
    background: #0b1728 !important;
    color: #f3f1eb !important;
    border-color: rgba(214, 173, 85, 0.35) !important;
}

.gradio-container h2, .gradio-container h3 {
    color: var(--gold-light) !important;
}

#study-panel, #notes-area, #community-area {
    color: var(--soft-white) !important;
}

footer {
    display: none !important;
}
"""


with gr.Blocks(
    title="Bible Commentary & Study",
    theme=gr.themes.Soft(
        primary_hue="amber",
        secondary_hue="slate",
        neutral_hue="slate",
    ),
    css=CUSTOM_CSS,
) as app:

    gr.Markdown(
        """
        # Bible Commentary & Study
        Explore Scripture through biblical commentary, historical background,
        original-language studies, and practical application.
        """,
        elem_id="app-header",
    )

    gr.Markdown("### Enter a Bible Passage")

    with gr.Row(elem_id="passage-area"):
        passage = gr.Textbox(
            label="Bible Passage",
            placeholder="Example: John 1:1-5",
            scale=4,
        )
        generate_button = gr.Button(
            "Generate Commentary",
            variant="primary",
            scale=1,
        )

    gr.Markdown(
        "Generate your Bible study first. Then use the navigation menu to explore each section.",
        elem_classes=["muted-text"],
    )

    # Main study workspace: sidebar on the left, selected section on the right.
    with gr.Row(equal_height=False):
        with gr.Column(scale=1, min_width=220, elem_id="sidebar"):
            gr.Markdown("### STUDY MENU")
            section_nav = gr.Radio(
                choices=STUDY_SECTIONS,
                value="General Commentary",
                label="Select a section",
                interactive=True,
            )

        with gr.Column(scale=4, elem_id="study-panel"):

            with gr.Column(visible=True) as general_panel:
                gr.Markdown("## General Commentary")
                general_output = gr.Markdown(
                    "Enter a Bible passage above and select **Generate Commentary**."
                )

            with gr.Column(visible=False) as biblical_panel:
                gr.Markdown("## Biblical Context")
                biblical_output = gr.Markdown(
                    "Your biblical context will appear here after generation."
                )

            with gr.Column(visible=False) as historical_panel:
                gr.Markdown("## Historical Context")
                historical_output = gr.Markdown(
                    "Your historical context will appear here after generation."
                )

            with gr.Column(visible=False) as greek_panel:
                gr.Markdown("## Greek Word Study")
                greek_output = gr.Markdown(
                    "Your Greek word study will appear here after generation."
                )

            with gr.Column(visible=False) as hebrew_panel:
                gr.Markdown("## Hebrew Word Study")
                hebrew_output = gr.Markdown(
                    "Your Hebrew word study will appear here after generation."
                )

            with gr.Column(visible=False) as crossref_panel:
                gr.Markdown("## Scripture Cross-References")
                crossref_output = gr.Markdown(
                    "Your cross-references will appear here after generation."
                )

            with gr.Column(visible=False) as application_panel:
                gr.Markdown("## Practical Application")
                application_output = gr.Markdown(
                    "Your practical application will appear here after generation."
                )

            with gr.Column(visible=False) as theologian_panel:
                gr.Markdown("## Explore Theologians' Commentaries")
                gr.Markdown(
                    "Choose a theologian to explore their perspective on the passage."
                )
                theologian_choice = gr.Dropdown(
                    choices=THEOLOGIANS,
                    label="Choose a Theologian",
                    value=None,
                    interactive=True,
                )
                theologian_button = gr.Button(
                    "View This Theologian's Commentary",
                    variant="primary",
                )
                theologian_output = gr.Markdown()

    section_panels = [
        general_panel,
        biblical_panel,
        historical_panel,
        greek_panel,
        hebrew_panel,
        crossref_panel,
        application_panel,
        theologian_panel,
    ]

    section_nav.change(
        fn=show_section,
        inputs=section_nav,
        outputs=section_panels,
    )

    generate_button.click(
        fn=generate_commentary,
        inputs=passage,
        outputs=[
            general_output,
            biblical_output,
            historical_output,
            greek_output,
            hebrew_output,
            crossref_output,
            application_output,
        ],
    )

    theologian_button.click(
        fn=view_theologian_commentary,
        inputs=[passage, theologian_choice],
        outputs=theologian_output,
    )

    # These two areas stay on the page below the study workspace.
    gr.Markdown("---")
    gr.Markdown("## My Personal Revelation & Study Notes")

    with gr.Column(elem_id="notes-area"):
        gr.Markdown(
            "Record your personal reflections, questions, and what you are learning."
        )
        saved_notes_state = gr.State([])

        revelation = gr.Textbox(
            label="My Personal Revelation",
            placeholder="Write your personal reflections here...",
            lines=4,
        )
        study_notes = gr.Textbox(
            label="My Study Notes",
            placeholder="Write additional observations, questions, and notes...",
            lines=5,
        )
        save_notes_button = gr.Button("Save My Notes", variant="primary")
        notes_status = gr.Markdown()
        saved_notes_output = gr.Markdown("Your saved notes will appear here.")

        save_notes_button.click(
            fn=save_personal_note,
            inputs=[passage, revelation, study_notes, saved_notes_state],
            outputs=[saved_notes_state, saved_notes_output],
        )

    gr.Markdown("---")
    gr.Markdown("## Community Comments & Ratings")

    with gr.Column(elem_id="community-area"):
        reviews_state = gr.State([])

        rating = gr.Slider(
            minimum=1,
            maximum=5,
            step=1,
            value=5,
            label="Rate This Bible Study (1–5 Stars)",
        )
        community_comment = gr.Textbox(
            label="Your Comment",
            placeholder="Share your thoughts about this Bible passage...",
            lines=4,
        )
        submit_review_button = gr.Button(
            "Submit Comment & Rating",
            variant="primary",
        )
        community_output = gr.Markdown(
            "No community comments yet. Be the first to contribute."
        )

        submit_review_button.click(
            fn=submit_review,
            inputs=[passage, rating, community_comment, reviews_state],
            outputs=[reviews_state, community_output],
        )

    gr.Markdown(
        """
        ---
        **About this study tool**

        AI-generated Bible commentary is a study aid. Readers should compare
        interpretations with Scripture and consult reliable biblical resources.

        **Note:** In this version, personal notes and community comments are held
        in the active app session. They are not yet permanently saved to user
        accounts or a database.
        """
    )


# ------------------------------------------
# LAUNCH WEBSITE
# ------------------------------------------

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 10000)),
)
