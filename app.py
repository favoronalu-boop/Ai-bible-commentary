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
    "N.T. Wright"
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
        contents=prompt
    )

    return response.text


def extract_json(response_text):
    """Extract JSON even if the model adds Markdown fences."""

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
            "practical_application"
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
# OPTIONAL THEOLOGIAN COMMENTARY
# ------------------------------------------

def view_theologian_commentary(verse, theologian):

    if not verse or not verse.strip():
        return "Please enter and generate a Bible passage first."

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
        return saved_notes, "Please enter a Bible passage before saving."

    if not revelation.strip() and not study_notes.strip():
        return saved_notes, "Write a personal reflection or study note first."

    updated_notes = list(saved_notes or [])

    updated_notes.append({
        "verse": verse.strip(),
        "revelation": revelation.strip() or "No personal reflection added.",
        "study_notes": study_notes.strip() or "No additional study notes."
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
        return reviews, "Please enter a Bible passage first."

    if not comment or not comment.strip():
        return reviews, "Please write a comment before submitting."

    updated_reviews = list(reviews or [])

    updated_reviews.append({
        "verse": verse.strip(),
        "rating": int(rating),
        "comment": comment.strip()
    })

    return updated_reviews, display_reviews(updated_reviews)


# ------------------------------------------
# WEBSITE INTERFACE
# ------------------------------------------


def show_section(section):
    sections = [
        "General Commentary",
        "Biblical Context",
        "Historical Context",
        "Greek Word Study",
        "Hebrew Word Study",
        "Cross-References",
        "Practical Application",
        "Theologians",
        "My Study Notes",
        "Community"
    ]

    return tuple(
        gr.update(visible=(section == name))
        for name in sections
    )


with gr.Blocks(title="Bible Commentary and Study") as app:

    gr.Markdown(
        """
        # Bible Commentary & Study

        Explore Scripture through biblical commentary, historical
        background, original-language studies, and practical application.
        """
    )

    gr.Markdown("## Enter a Bible Passage")

    with gr.Row():
        passage = gr.Textbox(
            label="Bible Passage",
            placeholder="Example: John 1:1-5",
            scale=4
        )

        generate_button = gr.Button(
            "Generate Commentary",
            variant="primary",
            scale=1
        )

    gr.Markdown(
        "Generate your Bible study first. Then use the menu below "
        "to explore each section individually."
    )

    with gr.Row():

        # LEFT SIDEBAR
        with gr.Column(scale=1, min_width=200):

            gr.Markdown("## Study Menu")

            section_menu = gr.Radio(
                choices=[
                    "General Commentary",
                    "Biblical Context",
                    "Historical Context",
                    "Greek Word Study",
                    "Hebrew Word Study",
                    "Cross-References",
                    "Practical Application",
                    "Theologians",
                    "My Study Notes",
                    "Community"
                ],
                value="General Commentary",
                label="Choose a section",
                interactive=True
            )

        # MAIN CONTENT AREA
        with gr.Column(scale=4):

            with gr.Column(visible=True) as general_panel:
                gr.Markdown("## General Commentary")
                general_output = gr.Markdown(
                    "Your general commentary will appear here."
                )

            with gr.Column(visible=False) as biblical_panel:
                gr.Markdown("## Biblical Context")
                biblical_output = gr.Markdown(
                    "Your biblical context will appear here."
                )

            with gr.Column(visible=False) as historical_panel:
                gr.Markdown("## Historical Context")
                historical_output = gr.Markdown(
                    "Your historical context will appear here."
                )

            with gr.Column(visible=False) as greek_panel:
                gr.Markdown("## Greek Word Study")
                greek_output = gr.Markdown(
                    "Your Greek word study will appear here."
                )

            with gr.Column(visible=False) as hebrew_panel:
                gr.Markdown("## Hebrew Word Study")
                hebrew_output = gr.Markdown(
                    "Your Hebrew word study will appear here."
                )

            with gr.Column(visible=False) as crossref_panel:
                gr.Markdown("## Scripture Cross-References")
                crossref_output = gr.Markdown(
                    "Your cross-references will appear here."
                )

            with gr.Column(visible=False) as application_panel:
                gr.Markdown("## Practical Application")
                application_output = gr.Markdown(
                    "Your practical application will appear here."
                )

            with gr.Column(visible=False) as theologian_panel:

                gr.Markdown("## Explore Theologians' Commentaries")

                gr.Markdown(
                    "Choose a theologian to explore their perspective "
                    "on the passage you entered above."
                )

                theologian_choice = gr.Dropdown(
                    choices=THEOLOGIANS,
                    label="Choose a Theologian",
                    value=None,
                    interactive=True
                )

                theologian_button = gr.Button(
                    "View This Theologian's Commentary",
                    variant="primary"
                )

                theologian_output = gr.Markdown()

                theologian_button.click(
                    fn=view_theologian_commentary,
                    inputs=[passage, theologian_choice],
                    outputs=[theologian_output]
                )

            with gr.Column(visible=False) as notes_panel:

                gr.Markdown("## My Personal Revelation & Study Notes")

                gr.Markdown(
                    "Record your personal reflections and what you "
                    "are learning from your Bible study."
                )

                saved_notes_state = gr.State([])

                revelation = gr.Textbox(
                    label="My Personal Revelation",
                    placeholder="Write your personal reflections here...",
                    lines=4
                )

                study_notes = gr.Textbox(
                    label="My Study Notes",
                    placeholder="Write additional observations, questions, and notes...",
                    lines=5
                )

                save_notes_button = gr.Button(
                    "Save My Notes",
                    variant="primary"
                )

                saved_notes_output = gr.Markdown(
                    "Your saved notes will appear here."
                )

                save_notes_button.click(
                    fn=save_personal_note,
                    inputs=[
                        passage,
                        revelation,
                        study_notes,
                        saved_notes_state
                    ],
                    outputs=[
                        saved_notes_state,
                        saved_notes_output
                    ]
                )

            with gr.Column(visible=False) as community_panel:

                gr.Markdown("## Community Comments & Ratings")

                reviews_state = gr.State([])

                rating = gr.Slider(
                    minimum=1,
                    maximum=5,
                    step=1,
                    value=5,
                    label="Rate This Bible Study (1–5 Stars)"
                )

                community_comment = gr.Textbox(
                    label="Your Comment",
                    placeholder="Share your thoughts about this Bible passage...",
                    lines=4
                )

                submit_review_button = gr.Button(
                    "Submit Comment & Rating",
                    variant="primary"
                )

                community_output = gr.Markdown(
                    "No community comments yet. Be the first to contribute."
                )

                submit_review_button.click(
                    fn=submit_review,
                    inputs=[
                        passage,
                        rating,
                        community_comment,
                        reviews_state
                    ],
                    outputs=[
                        reviews_state,
                        community_output
                    ]
                )

    # SIDEBAR NAVIGATION
    section_menu.change(
        fn=show_section,
        inputs=section_menu,
        outputs=[
            general_panel,
            biblical_panel,
            historical_panel,
            greek_panel,
            hebrew_panel,
            crossref_panel,
            application_panel,
            theologian_panel,
            notes_panel,
            community_panel
        ]
    )

    # GENERATE ALL COMMENTARY
    generate_button.click(
        fn=generate_commentary,
        inputs=[passage],
        outputs=[
            general_output,
            biblical_output,
            historical_output,
            greek_output,
            hebrew_output,
            crossref_output,
            application_output
        ]
    )

    gr.Markdown(
        """
        ---

        **About this study tool**

        AI-generated Bible commentary is a study aid. Readers should
        compare interpretations with Scripture and consult reliable
        biblical resources.

        Personal notes and community contributions in this prototype
        are stored only for the active app session. They are not yet
        permanently saved to user accounts or a database.
        """
    )


# ------------------------------------------
# LAUNCH WEBSITE
# ------------------------------------------

app.launch(
    server_name="0.0.0.0",
    server_port=int(os.environ.get("PORT", 10000))
)
