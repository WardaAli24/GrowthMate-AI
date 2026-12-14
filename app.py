
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq
import re

# Load local .env variables
load_dotenv()

# Get credentials from local .env first
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

# Override with Streamlit Cloud secrets when available
try:
    GROQ_API_KEY = st.secrets["GROQ_API_KEY"]
    GROQ_MODEL = st.secrets.get("GROQ_MODEL", GROQ_MODEL)
except (FileNotFoundError, KeyError):
    pass

# Validate API key
if not GROQ_API_KEY:
    st.error("Groq API key is missing. Check your .env or Streamlit Secrets.")
    st.stop()

# Connect to Groq
client = Groq(api_key=GROQ_API_KEY)




def validate_growth_plan(plan):
    """Check that all six months have meaningful content."""

    sections = {}

    for month in range(1, 7):
        pattern = rf"(?im)^##\s*MONTH\s+{month}\s*$"
        matches = list(re.finditer(pattern, plan))

        if matches:
            sections[month] = matches[0].end()

    # All six headings must exist
    if len(sections) != 6:
        return False, "One or more monthly sections are missing."

    # Extract and check the content of each month
    for month in range(1, 7):
        start = sections[month]

        next_month = month + 1

        if next_month <= 6:
            end = sections[next_month] - len(
                f"## MONTH {next_month}"
            )
        else:
            end = len(plan)

        content = plan[start:end].strip()

        # Each month must contain meaningful content
        if len(content) < 150:
            return False, f"Month {month} has insufficient content."

    return True, "Complete six-month roadmap."


def generate_growth_plan(profile):

    prompt = f"""
    You are GrowthMate AI, an expert personal and professional
    growth coach.

    Generate a COMPLETE SIX-MONTH growth roadmap.

    USER PROFILE:
    Name: {profile['name']}
    Current Role: {profile['role']}
    Experience: {profile['experience']}
    Professional Interests: {profile['career_interest']}
    Personal Interests: {profile['personal_interest']}
    Available Time Per Week: {profile['available_time']}

    STRICT REQUIREMENT:

    You MUST generate EXACTLY SIX complete monthly sections.

    Use these exact headings, each on a separate line:

    ## MONTH 1
    ## MONTH 2
    ## MONTH 3
    ## MONTH 4
    ## MONTH 5
    ## MONTH 6

    NEVER skip a month.
    NEVER combine two months.
    NEVER stop after Month 4 or Month 5.

    FOR EACH MONTH, INCLUDE:

    1. Monthly Theme
    2. 2-3 Professional Goals
    3. 1-2 Personal Development Goals
    4. Specific Action Items
    5. Measurable Milestones
    6. Expected Outcomes
    7. Estimated Time Commitment

    ROADMAP PROGRESSION:

    Month 1: Foundation and identifying skill gaps.
    Month 2: Developing essential skills.
    Month 3: Practical application.
    Month 4: Advanced learning and improvement.
    Month 5: Projects and measurable achievements.
    Month 6: Completion, evaluation and next steps.

    Make goals SMART:
    Specific, Measurable, Achievable, Relevant and Time-bound.

    Respect the user's available time.
    Make each month realistic and progressively challenging.

    FORMATTING:
    - Clear headings and subheadings.
    - Use bullet points, NOT tables.
    - Keep explanations practical.
    - Separate professional and personal goals.
    - Give sufficient detail for every month.

    Before responding, verify that all six months are
    complete and included.

    Return the complete roadmap.
    """

    for attempt in range(2):

        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are GrowthMate AI. "
                        "You must follow all roadmap requirements. "
                        "Never omit a requested month."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.4
        )

        growth_plan = response.choices[0].message.content or ""

        is_valid, message = validate_growth_plan(growth_plan)

        if is_valid:
            return growth_plan

        # If incomplete, ask Groq to regenerate the entire roadmap
        prompt = f"""
    Your previous response was incomplete.

    Validation issue: {message}

    Regenerate the ENTIRE six-month roadmap from the beginning.

    You MUST include all these exact headings:

    ## MONTH 1
    ## MONTH 2
    ## MONTH 3
    ## MONTH 4
    ## MONTH 5
    ## MONTH 6

    Every month must have:
    - Monthly theme
    - Professional goals
    - Personal development goals
    - Action items
    - Measurable milestones
    - Expected outcomes
    - Estimated time commitment

    Do not return only the missing months.
    Return the complete roadmap from Month 1 through Month 6.

    User profile:
    {profile}
    """

        raise ValueError(
            "GrowthMate AI could not generate a complete six-month "
            "roadmap after two attempts. Please try generating again."
        )
