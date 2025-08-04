import streamlit as st
import requests
import time
import csv
from bs4 import BeautifulSoup
import pandas as pd

# ---------------------- UI Inputs ----------------------

st.title("🏆 Physician Nominee Evaluator")
st.markdown("Use this tool to evaluate and rank medical professionals for awards based on public web presence.")

# Award categories and specialties
award_categories = {
    "Educator": "Honors clinicians shaping generations through teaching and mentorship.",
    "Innovator": "Spotlights doctors reshaping medicine through tech, media, or methodology.",
    "Community Builder": "Recognizes those who build trust and connection across physicians or patients.",
    "Physician (Doctor’s Doctor)": "Honors quiet clinical excellence—trusted, referred to, and revered.",
    "Storyteller": "Celebrates physicians using narrative to shape empathy and understanding."
}

specialties = [
    "Internal Medicine", "Family Medicine", "Pediatrics", "Neurology", "Neurosurgery",
    "Dermatology", "Psychiatry", "Emergency Medicine", "Anesthesiology", "Radiology",
    "Obstetrics and Gynecology", "Cardiology", "Endocrinology", "Oncology", "Nephrology",
    "Gastroenterology", "Pulmonology", "Hematology", "Infectious Diseases", "Ophthalmology",
    "Orthopedic Surgery", "General Surgery", "Plastic Surgery", "ENT (Otolaryngology)",
    "Rheumatology", "Geriatrics", "Pathology", "Urology"
]

SERP_API_KEY = st.text_input("🔑 Enter your SerpAPI Key", type="password")

selected_award = st.selectbox("🏅 Select an Award Category", list(award_categories.keys()))
st.markdown(f"**Award description:** {award_categories[selected_award]}")

selected_specialty = None
if selected_award in ["Innovator", "Physician (Doctor’s Doctor)"]:
    selected_specialty = st.selectbox("🩺 Select a Medical Specialty", specialties)

names_input = st.text_area("👤 Enter Nominee Names (one per line)")
names = [n.strip() for n in names_input.strip().splitlines() if n.strip()]

# ---------------------- SerpAPI and Scraping Functions ----------------------

SERP_SEARCH_URL = "https://serpapi.com/search"

def google_search(query, num_results=10):
    params = {
        "engine": "google",
        "q": query,
        "api_key": SERP_API_KEY,
        "num": num_results
    }
    try:
        response = requests.get(SERP_SEARCH_URL, params=params)
        data = response.json()
        return [res["link"] for res in data.get("organic_results", [])]
    except Exception as e:
        st.warning(f"Search error: {e}")
        return []

def scrape_text(url):
    try:
        resp = requests.get(url, timeout=10)
        soup = BeautifulSoup(resp.text, "html.parser")
        return soup.get_text(separator=" ").lower()
    except:
        return ""

# ---------------------- Evaluation Logic ----------------------

def evaluate(names, signals, query_format):
    rows = []
    progress = st.progress(0)
    for i, name in enumerate(names):
        st.write(f"🔍 Scanning: {name}")
        query = query_format(name)
        urls = google_search(query, num_results=10)
        total_score = 0
        found = set()
        supporting_urls = []

        for url in urls:
            text = scrape_text(url)
            for keyword, pts in signals.items():
                if keyword.lower() in text and keyword not in found:
                    total_score += pts
                    found.add(keyword)
                    supporting_urls.append(url)
            time.sleep(1)

        rows.append((name, total_score, ", ".join(found), "; ".join(supporting_urls)))
        progress.progress((i + 1) / len(names))
    return rows

def get_signals_and_query():
    if selected_award == "Educator":
        signals = {
            "Residency Program Director": 5, "Outstanding Teacher Award": 4,
            "Medical Educator of the Year": 4, "Curriculum": 3, "Board Review": 3,
            "CME speaker": 2, "Grand Rounds": 2, "Mentorship": 2, "Teaching evaluations": 1
        }
        return signals, lambda name: f'"{name}" medical education'

    elif selected_award == "Innovator":
        signals = {
            "patent": 5, "start-up": 4, "founder": 4, "biotech": 3, "medical device": 3,
            "AI in medicine": 3, "health technology": 3, "innovation award": 2,
            "digital health": 2, "new technique": 1, "first in class": 1
        }
        return signals, lambda name: f'"{name}" {selected_specialty} innovation'

    elif selected_award == "Community Builder":
        signals = {
            "Community outreach": 5, "Health equity": 5, "Diversity and inclusion": 4,
            "Patient advocacy": 4, "Free clinic": 3, "Medical mission": 3,
            "Public health initiative": 3, "Peer mentoring": 2, "Support group facilitator": 2,
            "Town hall": 1, "Local radio": 1, "Podcast host": 1
        }
        return signals, lambda name: f'"{name}" community health outreach advocacy'

    elif selected_award == "Physician (Doctor’s Doctor)":
        signals = {
            "Top Doctor": 5, "Fellowship Director": 4, "Chief of Service": 4,
            "Head of Department": 4, "Physician referrals": 3, "MDs refer to": 3,
            "Outstanding Clinical Service Award": 3, "Surgical volume leader": 2,
            "Vitals award": 2, "Healthgrades 5-star": 2, "Clinical outcomes leader": 2,
            "Benchmark outcomes": 2, "Highly trusted": 1, "Sought-after opinion": 1
        }
        return signals, lambda name: f'"{name}" {selected_specialty} top doctor outcomes clinical excellence'

    elif selected_award == "Storyteller":
        signals = {
            "Author of": 5, "TEDx speaker": 5, "TED speaker": 5, "Narrative medicine": 4,
            "Podcast host": 4, "Narrative essay award": 4, "Writing fellowship": 3,
            "Substack author": 3, "Published op-ed": 3, "The Moth": 3, "Advocacy writing": 2,
            "Medical storytelling": 2, "Narrative speaker": 2, "CME on empathy": 2,
            "Book deal": 2, "Reflective essay": 1, "Patient story": 1,
            "Storytelling on social media": 1
        }
        return signals, lambda name: f'"{name}" storytelling medicine narrative podcast op-ed blog'

    return {}, lambda name: name

# ---------------------- Run & Display ----------------------

if st.button("🚀 Run Evaluation") and SERP_API_KEY and names:
    signals, query_fn = get_signals_and_query()
    results = evaluate(names, signals, query_fn)
    df = pd.DataFrame(results, columns=["Name", "Score", "Signals Found", "Supporting URLs"])
    st.success("✅ Evaluation complete!")
    st.dataframe(df.sort_values(by="Score", ascending=False))

    csv = df.to_csv(index=False).encode("utf-8")
    st.download_button("📥 Download Results as CSV", csv, file_name=f"{selected_award.lower().replace(' ', '_')}_rankings.csv")
