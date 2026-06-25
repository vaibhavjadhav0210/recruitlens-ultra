# app.py
"""
RecruitLens Ultra — Streamlit Demo UI
Deploy on HuggingFace Spaces for the sandbox link requirement.
"""

import streamlit as st
import pandas as pd
import json
import plotly.graph_objects as go
import plotly.express as px
from io import StringIO
import sys
from pathlib import Path

# Add modules to path
sys.path.insert(0, str(Path(__file__).parent))

from modules.honeypot import check_honeypot
from modules.skill_scorer import compute_skill_score
from modules.career_scorer import compute_career_score
from modules.experience_scorer import compute_experience_score
from modules.behavioral_scorer import compute_behavioral_score
from modules.location_scorer import compute_location_score
from modules.education_scorer import compute_education_score
from modules.semantic_scorer import build_tfidf_scorer
from modules.aggregator import compute_final_score, WEIGHTS
from modules.reasoner import generate_reasoning

# =============================================
# PAGE CONFIG
# =============================================
st.set_page_config(
    page_title="RecruitLens Ultra",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============================================
# CUSTOM CSS
# =============================================
st.markdown("""
<style>
    .main { background-color: #0a0a0f; }
    .stApp { background: linear-gradient(135deg, #0a0a0f 0%, #0d1117 100%); }
    .metric-card {
        background: linear-gradient(135deg, #1a1a2e, #16213e);
        border: 1px solid #0f3460;
        border-radius: 12px;
        padding: 16px;
        margin: 8px 0;
    }
    .candidate-card {
        background: linear-gradient(135deg, #0d1117, #161b22);
        border: 1px solid #30363d;
        border-radius: 16px;
        padding: 20px;
        margin: 10px 0;
        transition: all 0.3s ease;
    }
    .candidate-card:hover {
        border-color: #7c3aed;
        box-shadow: 0 0 20px rgba(124, 58, 237, 0.2);
    }
    .rank-badge {
        font-size: 28px;
        font-weight: 900;
        background: linear-gradient(135deg, #7c3aed, #3b82f6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .honeypot-badge {
        background: #7f1d1d;
        color: #fca5a5;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 11px;
    }
    h1 { color: #e2e8f0 !important; }
    h2, h3 { color: #cbd5e1 !important; }
    .stTab { color: #94a3b8; }
</style>
""", unsafe_allow_html=True)

# =============================================
# HEADER
# =============================================
col_logo, col_title = st.columns([1, 5])
with col_logo:
    st.markdown("# 🎯")
with col_title:
    st.markdown("# RecruitLens Ultra")
    st.markdown("*AI-Powered Candidate Discovery | India.Runs Hackathon*")

st.divider()

# =============================================
# SIDEBAR — Weight Sliders
# =============================================
st.sidebar.markdown("## ⚙️ Signal Weights")
st.sidebar.markdown("Drag to customize ranking priorities")

custom_weights = {
    'skill':      st.sidebar.slider("🛠️ Skills Match", 0.0, 1.0, WEIGHTS['skill'], 0.05),
    'semantic':   st.sidebar.slider("🔍 Semantic Fit", 0.0, 1.0, WEIGHTS['semantic'], 0.05),
    'behavioral': st.sidebar.slider("📊 Behavioral Signals", 0.0, 1.0, WEIGHTS['behavioral'], 0.05),
    'career':     st.sidebar.slider("🏢 Career Quality", 0.0, 1.0, WEIGHTS['career'], 0.05),
    'experience': st.sidebar.slider("⏱️ Experience Fit", 0.0, 1.0, WEIGHTS['experience'], 0.05),
    'location':   st.sidebar.slider("📍 Location", 0.0, 1.0, WEIGHTS['location'], 0.05),
    'education':  st.sidebar.slider("🎓 Education", 0.0, 1.0, WEIGHTS['education'], 0.05),
}

weight_total = sum(custom_weights.values())
if weight_total > 0:
    custom_weights = {k: v / weight_total for k, v in custom_weights.items()}
st.sidebar.markdown(f"*Weights auto-normalized. Total: {weight_total:.2f}*")

st.sidebar.divider()
st.sidebar.markdown("## 🔍 Filter Options")
min_yoe = st.sidebar.slider("Min Years of Experience", 0, 20, 0)
max_notice = st.sidebar.slider("Max Notice Period (days)", 0, 180, 180)
only_open_to_work = st.sidebar.checkbox("Only 'Open to Work' candidates", False)
only_indian = st.sidebar.checkbox("Only India-based candidates", False)

# =============================================
# TABS
# =============================================
tab1, tab2, tab3, tab4 = st.tabs([
    "🏆 Top Rankings",
    "📤 Upload & Rank",
    "📊 Score Breakdown",
    "ℹ️ How It Works"
])

# =============================================
# TAB 1: TOP RANKINGS (pre-loaded sample)
# =============================================
with tab1:
    st.markdown("### 🎯 Rank Candidates Against the Senior AI Engineer JD")

    sample_file = Path("sample_candidates.json")
    candidates_data = None

    if sample_file.exists():
        with open(sample_file) as f:
            candidates_data = json.load(f)
        st.success(f"✅ Pre-loaded {len(candidates_data)} sample candidates")
    else:
        st.info("👆 Upload a candidate file in the 'Upload & Rank' tab, or add sample_candidates.json to the app directory.")

    if candidates_data and st.button("🚀 Rank Candidates", type="primary", use_container_width=True):
        with st.spinner("Running RecruitLens Ultra pipeline..."):
            progress = st.progress(0)

            # Filter
            filtered = []
            for c in candidates_data:
                p = c.get('profile', {})
                sig = c.get('redrob_signals', {})
                if p.get('years_of_experience', 0) < min_yoe:
                    continue
                if sig.get('notice_period_days', 60) > max_notice:
                    continue
                if only_open_to_work and not sig.get('open_to_work_flag', False):
                    continue
                if only_indian and p.get('country', '').lower() not in ('india', ''):
                    continue
                filtered.append(c)

            progress.progress(10)

            # Semantic scoring
            semantic_scores = build_tfidf_scorer(filtered)
            progress.progress(40)

            # Score all
            scored = []
            for i, c in enumerate(filtered):
                cid = c['candidate_id']
                is_hp, hp_reason = check_honeypot(c)
                if is_hp:
                    continue

                scores = {
                    'skill':      compute_skill_score(c),
                    'semantic':   semantic_scores.get(cid, 0.0),
                    'behavioral': compute_behavioral_score(c),
                    'career':     compute_career_score(c),
                    'experience': compute_experience_score(c),
                    'location':   compute_location_score(c),
                    'education':  compute_education_score(c),
                }
                # Apply custom weights
                final = sum(custom_weights[k] * scores[k] for k in custom_weights)
                scored.append({'candidate': c, 'score': final, 'scores': scores, 'cid': cid})

            progress.progress(80)

            # Sort and get top results
            scored.sort(key=lambda x: x['score'], reverse=True)
            top_n = scored[:min(100, len(scored))]
            progress.progress(100)

        st.success(f"✅ Ranked {len(filtered)} candidates! Showing top {len(top_n)}")

        # Store in session
        st.session_state['ranked'] = top_n
        st.session_state['cid_map'] = {c['candidate_id']: c for c in filtered}

    # Display ranked results
    if 'ranked' in st.session_state:
        ranked = st.session_state['ranked']

        # Summary metrics
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Candidates Ranked", len(ranked))
        m2.metric("Top Score", f"{ranked[0]['score']:.3f}" if ranked else "N/A")
        m3.metric("Avg Top-10 Score", f"{sum(r['score'] for r in ranked[:10]) / 10:.3f}" if len(ranked) >= 10 else "N/A")
        m4.metric("Score Range", f"{ranked[0]['score']:.3f} – {ranked[-1]['score']:.3f}" if ranked else "N/A")

        # Score distribution chart
        scores_list = [r['score'] for r in ranked[:50]]
        fig = go.Figure(go.Bar(
            x=list(range(1, len(scores_list)+1)),
            y=scores_list,
            marker_color=['#7c3aed' if i < 3 else '#3b82f6' if i < 10 else '#1e40af'
                         for i in range(len(scores_list))],
        ))
        fig.update_layout(
            title="Score Distribution — Top 50",
            xaxis_title="Rank", yaxis_title="Score",
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#94a3b8',
        )
        st.plotly_chart(fig, use_container_width=True)

        # Candidate cards
        st.markdown("### 🏆 Ranked Candidates")
        show_n = st.selectbox("Show top", [10, 25, 50, 100], index=0)

        for i, result in enumerate(ranked[:show_n]):
            c = result['candidate']
            p = c.get('profile', {})
            sig = c.get('redrob_signals', {})
            scores = result['scores']

            medals = {0: "🥇", 1: "🥈", 2: "🥉"}
            medal = medals.get(i, f"#{i+1}")

            reasoning = generate_reasoning(c, result['score'], scores, i+1)

            with st.expander(f"{medal} {p.get('current_title','?')} — {p.get('anonymized_name','?')} | Score: {result['score']:.3f}"):
                col_left, col_right = st.columns([2, 1])

                with col_left:
                    st.markdown(f"**Company:** {p.get('current_company','?')} ({p.get('current_company_size','?')})")
                    st.markdown(f"**Experience:** {p.get('years_of_experience','?')} years")
                    st.markdown(f"**Location:** {p.get('location','?')}, {p.get('country','?')}")
                    st.markdown(f"**Notice Period:** {sig.get('notice_period_days', '?')} days")
                    st.markdown(f"**Open to Work:** {'✅' if sig.get('open_to_work_flag') else '❌'}")
                    st.markdown(f"**GitHub Score:** {sig.get('github_activity_score','N/A')}/100")
                    st.markdown(f"**Response Rate:** {sig.get('recruiter_response_rate', 0):.0%}")
                    st.markdown(f"**🤖 AI Reasoning:** *{reasoning}*")

                    # Skills tags
                    skills_list = [s['name'] for s in c.get('skills', [])
                                  if s.get('proficiency') in ('advanced','expert')][:8]
                    if skills_list:
                        st.markdown("**Top Skills:** " + " · ".join(f"`{s}`" for s in skills_list))

                with col_right:
                    # Radar chart of scores
                    cats = list(scores.keys())
                    vals = [scores[k] for k in cats] + [scores[cats[0]]]
                    cats_display = cats + [cats[0]]

                    fig_radar = go.Figure(go.Scatterpolar(
                        r=vals, theta=cats_display,
                        fill='toself',
                        line_color='#7c3aed',
                        fillcolor='rgba(124, 58, 237, 0.2)',
                    ))
                    fig_radar.update_layout(
                        polar=dict(radialaxis=dict(visible=True, range=[0, 1])),
                        showlegend=False,
                        height=250,
                        paper_bgcolor='rgba(0,0,0,0)',
                        font_color='#94a3b8',
                    )
                    st.plotly_chart(fig_radar, use_container_width=True)

        # Export
        st.divider()
        col_exp1, col_exp2 = st.columns(2)
        with col_exp1:
            export_data = []
            for i, r in enumerate(ranked[:100]):
                c = r['candidate']
                export_data.append({
                    'candidate_id': c['candidate_id'],
                    'rank': i + 1,
                    'score': f"{r['score']:.4f}",
                    'reasoning': generate_reasoning(c, r['score'], r['scores'], i+1)
                })
            df_export = pd.DataFrame(export_data)
            csv_str = df_export.to_csv(index=False)
            st.download_button(
                "📥 Download submission.csv",
                csv_str,
                file_name="submission.csv",
                mime="text/csv",
                use_container_width=True
            )

# =============================================
# TAB 2: UPLOAD & RANK
# =============================================
with tab2:
    st.markdown("### 📤 Upload Your Own Candidate File")
    st.info("Upload a JSON or JSONL file with candidate profiles following the Redrob schema.")

    uploaded = st.file_uploader("Choose candidate file", type=['json', 'jsonl'])
    if uploaded:
        try:
            content = uploaded.read().decode('utf-8')
            if uploaded.name.endswith('.jsonl'):
                candidates_upload = [json.loads(line) for line in content.strip().split('\n') if line.strip()]
            else:
                candidates_upload = json.loads(content)
                if isinstance(candidates_upload, dict):
                    candidates_upload = [candidates_upload]

            st.success(f"✅ Loaded {len(candidates_upload)} candidates from {uploaded.name}")

            if st.button("🚀 Rank Uploaded Candidates", type="primary"):
                with st.spinner("Ranking..."):
                    semantic_scores_up = build_tfidf_scorer(candidates_upload)
                    scored_up = []
                    honeypot_up = 0
                    for c in candidates_upload:
                        cid = c['candidate_id']
                        is_hp, _ = check_honeypot(c)
                        if is_hp:
                            honeypot_up += 1
                            continue
                        scores = {
                            'skill': compute_skill_score(c),
                            'semantic': semantic_scores_up.get(cid, 0.0),
                            'behavioral': compute_behavioral_score(c),
                            'career': compute_career_score(c),
                            'experience': compute_experience_score(c),
                            'location': compute_location_score(c),
                            'education': compute_education_score(c),
                        }
                        final = sum(custom_weights[k] * scores[k] for k in custom_weights)
                        scored_up.append({'candidate': c, 'score': final, 'scores': scores, 'cid': cid})

                    scored_up.sort(key=lambda x: x['score'], reverse=True)
                    top_up = scored_up[:100]

                st.success(f"✅ Ranked! Honeypots excluded: {honeypot_up}")

                result_rows = []
                for i, r in enumerate(top_up):
                    c = r['candidate']
                    result_rows.append({
                        'rank': i+1,
                        'candidate_id': c['candidate_id'],
                        'score': f"{r['score']:.4f}",
                        'title': c.get('profile', {}).get('current_title', ''),
                        'yoe': c.get('profile', {}).get('years_of_experience', ''),
                        'location': c.get('profile', {}).get('location', ''),
                        'reasoning': generate_reasoning(c, r['score'], r['scores'], i+1)
                    })

                df_up = pd.DataFrame(result_rows)
                st.dataframe(df_up, use_container_width=True)

                csv_up = df_up[['candidate_id','rank','score','reasoning']].to_csv(index=False)
                st.download_button("📥 Download submission.csv", csv_up,
                                  file_name="submission.csv", mime="text/csv")
        except Exception as e:
            st.error(f"Error loading file: {e}")

# =============================================
# TAB 3: SCORE BREAKDOWN
# =============================================
with tab3:
    st.markdown("### 📊 Weight & Score Analysis")

    # Show weight breakdown
    fig_weights = px.pie(
        values=list(custom_weights.values()),
        names=list(custom_weights.keys()),
        title="Current Signal Weights",
        color_discrete_sequence=px.colors.sequential.Purples_r
    )
    fig_weights.update_layout(paper_bgcolor='rgba(0,0,0,0)', font_color='#94a3b8')
    st.plotly_chart(fig_weights, use_container_width=True)

    if 'ranked' in st.session_state and st.session_state['ranked']:
        ranked = st.session_state['ranked']
        # Show average scores by signal for top 10 vs bottom 10
        top10_avgs = {k: sum(r['scores'].get(k,0) for r in ranked[:10]) / 10 for k in WEIGHTS}
        bot10_avgs = {k: sum(r['scores'].get(k,0) for r in ranked[-10:]) / 10 for k in WEIGHTS}

        fig_compare = go.Figure()
        fig_compare.add_trace(go.Bar(name='Top 10', x=list(WEIGHTS.keys()),
                                     y=list(top10_avgs.values()), marker_color='#7c3aed'))
        fig_compare.add_trace(go.Bar(name='Bottom 10', x=list(WEIGHTS.keys()),
                                     y=list(bot10_avgs.values()), marker_color='#374151'))
        fig_compare.update_layout(
            title="Top 10 vs Bottom 10 — Average Scores per Signal",
            barmode='group',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94a3b8',
        )
        st.plotly_chart(fig_compare, use_container_width=True)
    else:
        st.info("Run ranking in Tab 1 first to see breakdown analysis.")

# =============================================
# TAB 4: HOW IT WORKS
# =============================================
with tab4:
    st.markdown("### 🧠 RecruitLens Ultra — Architecture")
    st.markdown("""
    **RecruitLens Ultra** is a 7-signal multi-layer candidate ranking engine built for the Redrob Hackathon.

    #### Pipeline:
    ```
    candidates.jsonl (100K profiles)
         │
         ▼
    🛡️  HONEYPOT DETECTION (5 checks)
         │  ← Removes fake/impossible profiles
         ▼
    📊  7-SIGNAL SCORING ENGINE
         ├── 🛠️ Skills Match (30%)    — Trust-multiplied: endorsements + duration + assessment
         ├── 🔍 Semantic Fit (18%)    — TF-IDF similarity to JD
         ├── 📈 Behavioral (18%)      — 23 Redrob signals: availability, engagement, reliability
         ├── 🏢 Career Quality (15%)  — Product co. experience, growth, anti-consulting
         ├── ⏱️ Experience Fit (10%)  — Bell-curve around JD's 5-9yr sweet spot
         ├── 📍 Location (5%)         — Pune/Noida preferred, India-wide acceptable
         └── 🎓 Education (4%)        — Tier 1 institution bonus, relevant field
         │
         ▼
    🔢  WEIGHTED AGGREGATION
         │
         ▼
    ✍️  REASONING GENERATION (per candidate, no hallucination)
         │
         ▼
    📄  submission.csv (Top 100, ranked 1-100)
    ```

    #### Why we beat keyword-only systems:
    - **Trust multiplier** on skills: a skill needs endorsements + duration + assessment score to count
    - **Honeypot detection**: 5 checks catch impossible profiles the JD warns about
    - **Behavioral gating**: great-on-paper but inactive candidates are down-weighted
    - **Career quality**: consulting-only backgrounds penalized as JD explicitly requests
    - **Experience curve**: over-qualified candidates slightly penalized (JD: "if you want stable, this isn't it")
    """)

    st.markdown("#### 📋 Submission Format")
    sample_df = pd.DataFrame({
        'candidate_id': ['CAND_0042871', 'CAND_0019884', 'CAND_0091235'],
        'rank': [1, 2, 3],
        'score': [0.987, 0.973, 0.962],
        'reasoning': [
            'Senior AI Engineer with 7yr; strong embeddings + FAISS skills; actively looking, notice 14 days.',
            '6yr applied ML; shipped vector search at product co; strong GitHub (82/100), India-based.',
            'ML Engineer 8yr; NLP + retrieval background; concern: notice period 120 days.',
        ]
    })
    st.dataframe(sample_df, use_container_width=True)
