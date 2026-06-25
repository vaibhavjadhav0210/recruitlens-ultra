# app.py
"""
RecruitLens Ultra - Premium Streamlit Demo UI
India.Runs Hackathon | Data & AI Challenge: Intelligent Candidate Discovery
Team: V4Vin
"""

import json
import sys
from io import BytesIO
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from modules.aggregator import WEIGHTS
from modules.behavioral_scorer import compute_behavioral_score
from modules.career_scorer import compute_career_score
from modules.education_scorer import compute_education_score
from modules.experience_scorer import compute_experience_score
from modules.honeypot import check_honeypot
from modules.location_scorer import compute_location_score
from modules.nl_search import apply_nl_filters, parse_nl_query
from modules.reasoner import generate_reasoning
from modules.semantic_scorer import build_tfidf_scorer
from modules.skill_gap import analyze_skill_gap
from modules.skill_scorer import compute_skill_score


st.set_page_config(
    page_title="RecruitLens Ultra - V4Vin",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize session state keys safely.
for _key in ["ranked", "ranked_upload", "meta", "meta_upload", "all_candidates", "uploaded_candidates"]:
    if _key not in st.session_state:
        st.session_state[_key] = None

st.markdown(
    """
    <style>
        .stApp {
            background: linear-gradient(135deg, #0a0a0f 0%, #0d1117 100%);
        }
        h1, h2, h3 {
            color: #e2e8f0 !important;
            letter-spacing: 0;
        }
        .rl-subtitle {
            color: #94a3b8;
            font-size: 1rem;
            margin-top: -0.7rem;
        }
        .score-pill {
            display: inline-block;
            min-width: 72px;
            padding: 3px 8px;
            border-radius: 7px;
            background: #111827;
            border: 1px solid #374151;
            color: #e5e7eb;
            text-align: center;
            font-weight: 700;
        }
        .small-muted {
            color: #94a3b8;
            font-size: 0.9rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def candidate_sort_id(candidate_id: str) -> int:
    try:
        return int(candidate_id.split("_", 1)[1])
    except (IndexError, ValueError, AttributeError):
        return 10**12


def sort_ranked_for_export(ranked: list[dict]) -> list[dict]:
    """Sort by the score precision used in CSV so validator tie-breaks pass."""
    return sorted(
        ranked,
        key=lambda r: (
            -round(float(r["score"]), 4),
            candidate_sort_id(r["candidate"]["candidate_id"]),
        ),
    )


def build_submission_frame(ranked: list[dict]) -> pd.DataFrame:
    rows = []
    for i, result in enumerate(sort_ranked_for_export(ranked)[:100], start=1):
        candidate = result["candidate"]
        rounded_score = round(float(result["score"]), 4)
        rows.append(
            {
                "candidate_id": candidate["candidate_id"],
                "rank": i,
                "score": f"{rounded_score:.4f}",
                "reasoning": generate_reasoning(
                    candidate,
                    rounded_score,
                    result["scores"],
                    i,
                ),
            }
        )
    return pd.DataFrame(rows, columns=["candidate_id", "rank", "score", "reasoning"])


def dataframe_to_xlsx(df: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="submission")
    return buffer.getvalue()


def parse_uploaded_candidates(uploaded_file) -> list[dict]:
    content = uploaded_file.read().decode("utf-8")
    if uploaded_file.name.endswith(".jsonl"):
        return [json.loads(line) for line in content.splitlines() if line.strip()]
    data = json.loads(content)
    return [data] if isinstance(data, dict) else data


def load_sample_candidates() -> list[dict] | None:
    for path in (Path("sample_candidates.json"), Path("hf_space/sample_candidates.json")):
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    return None


def score_candidate(candidate: dict, semantic_scores: dict, weights: dict) -> dict:
    cid = candidate["candidate_id"]
    scores = {
        "skill": compute_skill_score(candidate),
        "semantic": semantic_scores.get(cid, 0.0),
        "behavioral": compute_behavioral_score(candidate),
        "career": compute_career_score(candidate),
        "experience": compute_experience_score(candidate),
        "location": compute_location_score(candidate),
        "education": compute_education_score(candidate),
    }
    final = sum(weights[k] * scores[k] for k in weights)
    return {"candidate": candidate, "score": final, "scores": scores, "cid": cid}


def run_pipeline(candidates_data: list[dict], weights: dict, filters: dict) -> tuple[list[dict], dict]:
    filtered = []
    for candidate in candidates_data:
        profile = candidate.get("profile", {})
        signals = candidate.get("redrob_signals", {})
        if profile.get("years_of_experience", 0) < filters["min_yoe"]:
            continue
        if signals.get("notice_period_days", 60) > filters["max_notice"]:
            continue
        if filters["only_otw"] and not signals.get("open_to_work_flag", False):
            continue
        if filters["only_india"] and profile.get("country", "").lower() not in ("india", ""):
            continue
        filtered.append(candidate)

    nl_filters = {}
    if filters["nl_query"].strip():
        nl_filters = parse_nl_query(filters["nl_query"])
        filtered = apply_nl_filters(filtered, nl_filters)

    if not filtered:
        return [], {
            "filtered": 0,
            "honeypots": 0,
            "nl_filters": nl_filters,
            "input": len(candidates_data),
        }

    semantic_scores = build_tfidf_scorer(filtered)
    scored = []
    honeypot_count = 0

    for candidate in filtered:
        is_honeypot, _ = check_honeypot(candidate)
        if is_honeypot:
            honeypot_count += 1
            continue
        scored.append(score_candidate(candidate, semantic_scores, weights))

    scored = sort_ranked_for_export(scored)
    return scored, {
        "filtered": len(filtered),
        "honeypots": honeypot_count,
        "nl_filters": nl_filters,
        "input": len(candidates_data),
    }


def show_downloads(ranked: list[dict], key_prefix: str) -> None:
    df = build_submission_frame(ranked)
    col_csv, col_xlsx = st.columns(2)
    with col_csv:
        st.download_button(
            "Download submission.csv",
            df.to_csv(index=False),
            file_name="submission.csv",
            mime="text/csv",
            use_container_width=True,
            key=f"{key_prefix}_csv",
        )
    with col_xlsx:
        try:
            xlsx_bytes = dataframe_to_xlsx(df)
            st.download_button(
                "Download submission.xlsx",
                xlsx_bytes,
                file_name="submission.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
                key=f"{key_prefix}_xlsx",
            )
        except ImportError:
            st.caption("Install openpyxl to enable XLSX export.")


def show_signal_bars(scores: dict) -> None:
    st.markdown("**Signal Breakdown**")
    for name, value in scores.items():
        pct = max(0, min(100, int(value * 100)))
        color = "#22c55e" if value >= 0.7 else "#3b82f6" if value >= 0.4 else "#6b7280"
        st.markdown(
            f"""
            <div style="margin: 6px 0;">
                <span style="width: 96px; display: inline-block; color: #94a3b8;">{name}</span>
                <span style="display: inline-block; width: 150px; height: 8px; background: #1f2937; border-radius: 4px;">
                    <span style="display: block; width: {pct}%; height: 8px; background: {color}; border-radius: 4px;"></span>
                </span>
                <span style="color: #e5e7eb; margin-left: 8px;">{value:.2f}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )


def show_candidate_cards(ranked: list[dict], limit: int = 10) -> None:
    medals = {0: "1", 1: "2", 2: "3"}
    for i, result in enumerate(ranked[:limit]):
        candidate = result["candidate"]
        profile = candidate.get("profile", {})
        signals = candidate.get("redrob_signals", {})
        scores = result["scores"]
        rank_label = medals.get(i, str(i + 1))
        reasoning = generate_reasoning(candidate, result["score"], scores, i + 1)

        title = profile.get("current_title", "?")
        name = profile.get("anonymized_name", "?")
        with st.expander(f"#{rank_label} {title} - {name} | Score: {result['score']:.4f}"):
            left, right = st.columns([3, 2])
            with left:
                st.markdown(f"**Company:** {profile.get('current_company', '?')} ({profile.get('current_company_size', '?')})")
                st.markdown(f"**Experience:** {profile.get('years_of_experience', '?')} years")
                st.markdown(f"**Location:** {profile.get('location', '?')}, {profile.get('country', '?')}")
                st.markdown(f"**Notice Period:** {signals.get('notice_period_days', '?')} days")
                st.markdown(f"**Open to Work:** {'Yes' if signals.get('open_to_work_flag') else 'No'}")
                st.markdown(f"**GitHub Score:** {signals.get('github_activity_score', 'N/A')}/100")
                st.markdown(f"**Response Rate:** {signals.get('recruiter_response_rate', 0):.0%}")
                st.markdown(f"**AI Reasoning:** {reasoning}")

                skills = [
                    s.get("name", "")
                    for s in candidate.get("skills", [])
                    if s.get("proficiency") in ("advanced", "expert")
                ][:10]
                if skills:
                    st.markdown("**Top Skills:** " + " ".join(f"`{skill}`" for skill in skills))

                show_signal_bars(scores)

            with right:
                categories = list(scores.keys())
                values = [scores[k] for k in categories] + [scores[categories[0]]]
                radar_categories = categories + [categories[0]]
                fig = go.Figure(
                    go.Scatterpolar(
                        r=values,
                        theta=radar_categories,
                        fill="toself",
                        line_color="#7c3aed",
                        fillcolor="rgba(124, 58, 237, 0.2)",
                    )
                )
                fig.update_layout(
                    polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
                    showlegend=False,
                    height=260,
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#94a3b8",
                    margin=dict(l=20, r=20, t=20, b=20),
                )
                st.plotly_chart(fig, use_container_width=True)


def active_ranked() -> list[dict] | None:
    return st.session_state.get("ranked", None) or st.session_state.get("ranked_upload", None)


col_logo, col_title = st.columns([1, 7])
with col_logo:
    st.markdown("# 🎯")
with col_title:
    st.markdown("# RecruitLens Ultra")
    st.markdown(
        '<div class="rl-subtitle">AI-powered candidate discovery | India.Runs Hackathon | Team V4Vin</div>',
        unsafe_allow_html=True,
    )
st.divider()


st.sidebar.markdown("## Signal Weights")
st.sidebar.caption("Customize ranking priorities. Values are auto-normalized.")

custom_weights = {
    "skill": st.sidebar.slider("Skills Match", 0.0, 1.0, float(WEIGHTS["skill"]), 0.05),
    "semantic": st.sidebar.slider("Semantic Fit", 0.0, 1.0, float(WEIGHTS["semantic"]), 0.05),
    "behavioral": st.sidebar.slider("Behavioral Signals", 0.0, 1.0, float(WEIGHTS["behavioral"]), 0.05),
    "career": st.sidebar.slider("Career Quality", 0.0, 1.0, float(WEIGHTS["career"]), 0.05),
    "experience": st.sidebar.slider("Experience Fit", 0.0, 1.0, float(WEIGHTS["experience"]), 0.05),
    "location": st.sidebar.slider("Location", 0.0, 1.0, float(WEIGHTS["location"]), 0.05),
    "education": st.sidebar.slider("Education", 0.0, 1.0, float(WEIGHTS["education"]), 0.05),
}

weight_total = sum(custom_weights.values())
if weight_total > 0:
    custom_weights = {k: v / weight_total for k, v in custom_weights.items()}
st.sidebar.caption(f"Raw total: {weight_total:.2f}")

st.sidebar.divider()
st.sidebar.markdown("## Filters")
filters = {
    "min_yoe": st.sidebar.slider("Min Years Experience", 0, 20, 0),
    "max_notice": st.sidebar.slider("Max Notice Period (days)", 0, 180, 180),
    "only_otw": st.sidebar.checkbox("Only Open to Work", False),
    "only_india": st.sidebar.checkbox("Only India-based", False),
    "nl_query": "",
}

st.sidebar.divider()
st.sidebar.markdown("## Natural Language Search")
filters["nl_query"] = st.sidebar.text_input(
    "Query",
    placeholder="senior Python devs in Noida with 5+ years",
)


tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "Top Rankings",
        "Upload & Rank",
        "Score Breakdown",
        "Skill Gap Analysis",
        "Bias Audit",
        "How It Works",
    ]
)


with tab1:
    st.markdown("### Rank Candidates Against the Senior AI Engineer JD")
    sample_candidates = load_sample_candidates()

    if sample_candidates:
        st.success(f"Pre-loaded {len(sample_candidates)} sample candidates.")
        if st.session_state.get("all_candidates", None) is None:
            st.session_state["all_candidates"] = sample_candidates
        if st.button("Rank Sample Candidates", type="primary", use_container_width=True):
            with st.spinner("Running RecruitLens Ultra pipeline..."):
                ranked, meta = run_pipeline(sample_candidates, custom_weights, filters)
            if ranked:
                st.session_state["ranked"] = ranked
                st.session_state["meta"] = meta
                st.session_state["all_candidates"] = sample_candidates
            else:
                st.warning("No candidates matched the current filters.")
    else:
        st.info("Upload candidates in the Upload & Rank tab, or add sample_candidates.json.")

    ranked = st.session_state.get("ranked", None)
    if ranked:
        meta = st.session_state.get("meta", None) or {}
        if meta.get("nl_filters"):
            st.info(f"NL Search applied: {meta['nl_filters']} -> {meta.get('filtered', 0)} matches before honeypot removal")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Candidates Ranked", len(ranked))
        m2.metric("Top Score", f"{ranked[0]['score']:.4f}")
        m3.metric("Honeypots Excluded", meta.get("honeypots", 0))
        m4.metric("Avg Top-10 Score", f"{sum(r['score'] for r in ranked[:10]) / min(len(ranked), 10):.4f}")

        scores_list = [r["score"] for r in ranked[:50]]
        fig = go.Figure(
            go.Bar(
                x=list(range(1, len(scores_list) + 1)),
                y=scores_list,
                marker_color=[
                    "#7c3aed" if i < 3 else "#3b82f6" if i < 10 else "#1e40af"
                    for i in range(len(scores_list))
                ],
            )
        )
        fig.update_layout(
            title="Score Distribution - Top 50",
            xaxis_title="Rank",
            yaxis_title="Score",
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
            height=320,
        )
        st.plotly_chart(fig, use_container_width=True)

        show_n = st.selectbox("Show top candidates", [5, 10, 25, 50, 100], index=1)
        show_candidate_cards(ranked, show_n)
        st.divider()
        show_downloads(ranked, "sample")


with tab2:
    st.markdown("### Upload Your Own Candidate File")
    st.info("Upload JSON or JSONL candidate data following the Redrob schema.")

    uploaded = st.file_uploader("Choose candidate file", type=["json", "jsonl"])
    if uploaded:
        try:
            uploaded_candidates = parse_uploaded_candidates(uploaded)
            st.session_state["uploaded_candidates"] = uploaded_candidates
            st.session_state["all_candidates"] = uploaded_candidates
            st.success(f"Loaded {len(uploaded_candidates)} candidates from {uploaded.name}.")
        except Exception as exc:
            st.error(f"Error loading file: {exc}")

    if st.session_state.get("uploaded_candidates", None) is not None:
        if st.button("Rank Uploaded Candidates", type="primary"):
            with st.spinner("Ranking uploaded candidates..."):
                ranked_upload, meta_upload = run_pipeline(
                    st.session_state.get("uploaded_candidates", None),
                    custom_weights,
                    filters,
                )
            if ranked_upload:
                st.session_state["ranked_upload"] = ranked_upload
                st.session_state["meta_upload"] = meta_upload
                st.success(f"Done. Honeypots excluded: {meta_upload.get('honeypots', 0)}.")
            else:
                st.warning("No candidates matched the current filters.")

    ranked_upload = st.session_state.get("ranked_upload", None)
    if ranked_upload:
        meta_upload = st.session_state.get("meta_upload", None) or {}
        if meta_upload.get("nl_filters"):
            st.info(f"NL Search applied: {meta_upload['nl_filters']} -> {meta_upload.get('filtered', 0)} matches before honeypot removal")
        show_candidate_cards(ranked_upload, 10)
        st.divider()
        show_downloads(ranked_upload, "upload")


with tab3:
    st.markdown("### Weight & Score Analysis")
    fig_weights = px.pie(
        values=list(custom_weights.values()),
        names=list(custom_weights.keys()),
        title="Current Signal Weights",
        color_discrete_sequence=px.colors.sequential.Purples_r,
    )
    fig_weights.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#94a3b8")
    st.plotly_chart(fig_weights, use_container_width=True)

    ranked_any = active_ranked()
    if ranked_any and len(ranked_any) >= 2:
        compare_n = min(10, len(ranked_any))
        top_avg = {
            k: sum(r["scores"].get(k, 0) for r in ranked_any[:compare_n]) / compare_n
            for k in WEIGHTS
        }
        bottom_avg = {
            k: sum(r["scores"].get(k, 0) for r in ranked_any[-compare_n:]) / compare_n
            for k in WEIGHTS
        }
        fig_compare = go.Figure()
        fig_compare.add_trace(
            go.Bar(name=f"Top {compare_n}", x=list(WEIGHTS.keys()), y=list(top_avg.values()), marker_color="#7c3aed")
        )
        fig_compare.add_trace(
            go.Bar(name=f"Bottom {compare_n}", x=list(WEIGHTS.keys()), y=list(bottom_avg.values()), marker_color="#374151")
        )
        fig_compare.update_layout(
            title="Top vs Bottom - Signal Scores",
            barmode="group",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
        )
        st.plotly_chart(fig_compare, use_container_width=True)
    else:
        st.info("Run ranking first to see score breakdowns.")


with tab4:
    st.markdown("### Skill Gap Analysis")
    st.markdown("What skills does the candidate pool have compared with the JD?")

    all_candidates = st.session_state.get("all_candidates", None)
    if all_candidates:
        gap = analyze_skill_gap(all_candidates)
        st.caption(f"Candidates analyzed: {gap['total_candidates_analyzed']}")

        coverage_rows = [
            {
                "Skill": skill,
                "Coverage %": data["coverage_pct"],
                "Advanced %": data["advanced_pct"],
                "Status": "Gap" if data["coverage_pct"] < 20 else "Low" if data["coverage_pct"] < 50 else "Good",
            }
            for skill, data in gap["required_coverage"].items()
        ]
        df_coverage = pd.DataFrame(coverage_rows).sort_values("Coverage %")
        st.dataframe(df_coverage, use_container_width=True, hide_index=True)

        if gap["critical_gaps"]:
            st.error("Critical skill gaps: " + ", ".join(gap["critical_gaps"]))

        st.markdown("#### Top 20 Skills in Candidate Pool")
        skills_df = pd.DataFrame(gap["top_skills_in_pool"], columns=["Skill", "Candidate Count"])
        fig_skills = px.bar(
            skills_df,
            x="Candidate Count",
            y="Skill",
            orientation="h",
            title="Most Common Skills in Pool",
            color="Candidate Count",
            color_continuous_scale="Purples",
        )
        fig_skills.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
            height=520,
        )
        st.plotly_chart(fig_skills, use_container_width=True)
    else:
        st.info("Upload or rank candidates first to see skill gap analysis.")


with tab5:
    st.markdown("### Bias Audit Dashboard")
    st.markdown("Distribution analysis for the top-ranked candidates.")

    ranked_any = active_ranked()
    if ranked_any:
        top_n = ranked_any[:50]
        locations = [r["candidate"].get("profile", {}).get("country", "Unknown") or "Unknown" for r in top_n]
        loc_counts = pd.Series(locations).value_counts().reset_index()
        loc_counts.columns = ["Country", "Count"]
        fig_loc = px.pie(
            loc_counts,
            values="Count",
            names="Country",
            title="Top 50 - Country Distribution",
            color_discrete_sequence=px.colors.sequential.Purples_r,
        )
        fig_loc.update_layout(paper_bgcolor="rgba(0,0,0,0)", font_color="#94a3b8")

        yoe_values = [r["candidate"].get("profile", {}).get("years_of_experience", 0) for r in top_n]
        fig_yoe = px.histogram(
            x=yoe_values,
            nbins=10,
            title="Top 50 - Experience Distribution",
            labels={"x": "Years of Experience", "y": "Count"},
            color_discrete_sequence=["#7c3aed"],
        )
        fig_yoe.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
        )

        consulting = {"tcs", "infosys", "wipro", "accenture", "cognizant", "capgemini", "hcl", "tech mahindra"}
        company_types = []
        for result in top_n:
            company = result["candidate"].get("profile", {}).get("current_company", "").lower()
            company_types.append("Consulting" if any(c in company for c in consulting) else "Product/Startup")
        type_counts = pd.Series(company_types).value_counts().reset_index()
        type_counts.columns = ["Type", "Count"]
        fig_company = px.bar(
            type_counts,
            x="Type",
            y="Count",
            title="Top 50 - Company Type",
            color_discrete_sequence=["#7c3aed", "#3b82f6"],
        )
        fig_company.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
        )

        col_audit_1, col_audit_2 = st.columns(2)
        with col_audit_1:
            st.plotly_chart(fig_loc, use_container_width=True)
        with col_audit_2:
            st.plotly_chart(fig_yoe, use_container_width=True)
        st.plotly_chart(fig_company, use_container_width=True)

        corr_data = pd.DataFrame(
            {
                "Years Experience": yoe_values,
                "Score": [r["score"] for r in top_n],
                "Company": [r["candidate"].get("profile", {}).get("current_company", "?") for r in top_n],
            }
        )
        fig_scatter = px.scatter(
            corr_data,
            x="Years Experience",
            y="Score",
            hover_name="Company",
            title="Experience vs Score - Top 50",
            color="Score",
            color_continuous_scale="Purples",
        )
        fig_scatter.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="#94a3b8",
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    else:
        st.info("Run ranking first to see bias audit.")


with tab6:
    st.markdown("### RecruitLens Ultra Architecture")
    st.markdown(
        """
        **RecruitLens Ultra** is a 7-signal candidate ranking engine for the
        Senior AI Engineer JD. It combines deterministic profile scoring,
        honeypot filtering, TF-IDF semantic fit, recruiter behavior signals,
        and concise explainability.
        """
    )
    st.code(
        """
candidates.jsonl
  -> honeypot detection
  -> skill, semantic, behavioral, career, experience, location, education scoring
  -> weighted aggregation
  -> deterministic top-100 ranking
  -> reasoning generation
  -> submission.csv
        """,
        language="text",
    )

    features = [
        ("Trust multiplier", "Skills are weighted by endorsements, duration, proficiency, and assessments."),
        ("Honeypot detection", "Impossible timelines, suspicious skills, and ghost profiles are filtered."),
        ("Behavioral gating", "Candidates who are active and reachable get appropriate lift."),
        ("Career quality", "Product-company and growth signals are rewarded; consulting-only backgrounds are penalized."),
        ("Natural language search", "Queries such as 'senior Python devs in Noida with 5+ years' become filters."),
        ("Skill gap analysis", "Shows missing JD-critical skills across the loaded talent pool."),
        ("Bias audit", "Displays location, experience, and company-type distributions among top candidates."),
    ]
    for name, description in features:
        st.markdown(f"**{name}:** {description}")

    st.markdown("#### Submission Format Sample")
    sample_df = pd.DataFrame(
        {
            "candidate_id": ["CAND_0071974", "CAND_0081846", "CAND_0018499"],
            "rank": [1, 2, 3],
            "score": ["0.8623", "0.8309", "0.8028"],
            "reasoning": [
                "Senior AI Engineer at Netflix (7.8yr); skills: LoRA, Weaviate, PEFT; experience in JD sweet-spot.",
                "Lead AI Engineer at Razorpay (6.7yr); skills: Information Retrieval, LlamaIndex, pgvector.",
                "Senior Machine Learning Engineer at Zomato (7.2yr); skills: Weaviate, Recommendation Systems, Pinecone.",
            ],
        }
    )
    st.dataframe(sample_df, use_container_width=True, hide_index=True)
