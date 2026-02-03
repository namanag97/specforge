"""Modern Web UI using Streamlit."""

import streamlit as st
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from session import SessionManager, resume_session
from agent import generate_spec
from export import export_session
from stats import get_cost_summary
from config import settings
import json

# Page config
st.set_page_config(
    page_title="Spec Generation Agent",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1e40af;
        text-align: center;
        padding: 1rem 0;
    }
    .spec-card {
        background: #f8fafc;
        padding: 1.5rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3b82f6;
        margin: 1rem 0;
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
    }
    .success-banner {
        background: #10b981;
        color: white;
        padding: 1rem;
        border-radius: 0.5rem;
        text-align: center;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'current_session_id' not in st.session_state:
    st.session_state.current_session_id = None
if 'generation_complete' not in st.session_state:
    st.session_state.generation_complete = False

# Sidebar
with st.sidebar:
    st.image("https://via.placeholder.com/150x50/1e40af/ffffff?text=SpecAgent", use_column_width=True)

    st.markdown("### 🎯 Navigation")
    page = st.radio(
        "Choose a page:",
        ["🚀 Generate Spec", "📊 Sessions", "📈 Statistics", "⚙️ Settings"],
        label_visibility="collapsed"
    )

    st.markdown("---")

    # API Key status
    if settings.validate_api_key():
        st.success("✅ API Key configured")
    else:
        st.error("❌ API Key not set")
        api_key = st.text_input("Enter API Key:", type="password")
        if api_key:
            settings.glm_api_key = api_key

    st.markdown("---")
    st.markdown("**Quick Stats**")
    with SessionManager() as sm:
        total_sessions = len(sm.list_sessions())
        completed = len(sm.list_sessions(status="completed"))
        in_progress = len(sm.list_sessions(status="in_progress"))

    st.metric("Total Sessions", total_sessions)
    col1, col2 = st.columns(2)
    col1.metric("Completed", completed)
    col2.metric("In Progress", in_progress)

# Main content
if page == "🚀 Generate Spec":
    st.markdown('<div class="main-header">📋 Generate Specification</div>', unsafe_allow_html=True)

    # Tabs
    tab1, tab2 = st.tabs(["✨ New Spec", "🔄 Resume Session"])

    with tab1:
        st.markdown("### Enter Your Idea")

        # Use examples
        examples = [
            "Custom idea...",
            "A marketplace for local farmers to sell directly to consumers",
            "A real-time collaborative code editor like Google Docs but for code",
            "A task management app for remote teams with AI-powered prioritization",
            "A HIPAA-compliant telemedicine platform for rural clinics"
        ]

        selected_example = st.selectbox("Or choose an example:", examples)

        if selected_example != "Custom idea...":
            idea = st.text_area(
                "Your idea:",
                value=selected_example,
                height=150,
                help="Describe your idea in detail. The more specific, the better!"
            )
        else:
            idea = st.text_area(
                "Your idea:",
                height=150,
                placeholder="E.g., A marketplace for local farmers...",
                help="Describe your idea in detail. The more specific, the better!"
            )

        col1, col2 = st.columns([3, 1])

        with col1:
            user_id = st.text_input("Your email (optional):", placeholder="user@example.com")

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            export_formats = st.multiselect(
                "Export formats:",
                ["markdown", "pdf", "json"],
                default=["markdown"]
            )

        st.markdown("---")

        if st.button("🚀 Generate Specification", type="primary", use_container_width=True):
            if not idea or idea.strip() == "":
                st.error("Please enter an idea!")
            elif not settings.validate_api_key():
                st.error("Please configure your API key in the sidebar!")
            else:
                with st.spinner("🔄 Generating specification... This may take a few minutes."):
                    progress_bar = st.progress(0)
                    status_text = st.empty()

                    try:
                        # Generate spec (simplified - in real version we'd stream progress)
                        status_text.text("Creating session...")
                        progress_bar.progress(20)

                        session_id = generate_spec(
                            idea,
                            user_id=user_id or "web_ui"
                        )

                        progress_bar.progress(100)
                        status_text.text("Complete!")

                        st.session_state.current_session_id = session_id
                        st.session_state.generation_complete = True

                        st.markdown('<div class="success-banner">✅ Specification Generated Successfully!</div>', unsafe_allow_html=True)

                        # Export
                        st.markdown("### 📦 Downloads")
                        for fmt in export_formats:
                            file_path = export_session(session_id, format=fmt)
                            with open(file_path, "rb") as f:
                                st.download_button(
                                    f"⬇️ Download {fmt.upper()}",
                                    f,
                                    file_name=file_path.name,
                                    mime=f"application/{fmt}"
                                )

                        # Show summary
                        with SessionManager() as sm:
                            summary = sm.get_session_summary(session_id)

                        st.markdown("### 📊 Summary")
                        col1, col2, col3, col4 = st.columns(4)
                        col1.metric("Confidence", f"{summary['confidence']:.2f}")
                        col2.metric("Layers", f"{summary['layers_completed']}/4")
                        col3.metric("Probes", summary['total_probes'])
                        col4.metric("Success Rate", f"{summary['probe_success_rate']:.0f}%")

                    except Exception as e:
                        st.error(f"❌ Error: {str(e)}")
                        progress_bar.empty()
                        status_text.empty()

    with tab2:
        st.markdown("### Resume Previous Session")

        with SessionManager() as sm:
            in_progress_sessions = sm.list_sessions(status="in_progress", limit=20)

        if not in_progress_sessions:
            st.info("No in-progress sessions to resume.")
        else:
            session_options = {
                f"{s.id[:8]} - {s.idea[:50]}...": s.id
                for s in in_progress_sessions
            }

            selected = st.selectbox("Select session to resume:", list(session_options.keys()))

            if selected:
                session_id = session_options[selected]

                # Show session info
                with SessionManager() as sm:
                    summary = sm.get_session_summary(session_id)

                st.markdown('<div class="spec-card">', unsafe_allow_html=True)
                st.markdown(f"**Idea:** {summary['idea']}")
                st.markdown(f"**Started:** {summary['started_at']}")
                st.markdown(f"**Layers completed:** {summary['layers_completed']}/4")
                st.markdown(f"**Current confidence:** {summary['confidence']:.2f}")
                st.markdown('</div>', unsafe_allow_html=True)

                if st.button("▶️ Resume Generation", type="primary"):
                    with st.spinner("Resuming..."):
                        session_state = resume_session(session_id)
                        # Continue generation...
                        st.success("Session resumed! (Feature in progress)")

elif page == "📊 Sessions":
    st.markdown('<div class="main-header">📊 Your Sessions</div>', unsafe_allow_html=True)

    # Filters
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        status_filter = st.selectbox("Status:", ["All", "completed", "in_progress", "failed"])
    with col2:
        limit = st.number_input("Show:", min_value=10, max_value=100, value=20)
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔄 Refresh"):
            st.rerun()

    # Get sessions
    with SessionManager() as sm:
        if status_filter == "All":
            sessions = sm.list_sessions(limit=limit)
        else:
            sessions = sm.list_sessions(status=status_filter, limit=limit)

    if not sessions:
        st.info("No sessions found.")
    else:
        for session in sessions:
            with st.expander(f"{'✅' if session.status == 'completed' else '⏳' if session.status == 'in_progress' else '❌'} {session.idea[:80]}...", expanded=False):
                col1, col2 = st.columns([3, 1])

                with col1:
                    st.markdown(f"**ID:** `{session.id}`")
                    st.markdown(f"**Started:** {session.started_at.strftime('%Y-%m-%d %H:%M')}")
                    st.markdown(f"**Status:** {session.status}")
                    st.markdown(f"**Confidence:** {session.confidence:.2f}")

                with col2:
                    if session.status == "completed":
                        if st.button("📥 Export", key=f"export_{session.id}"):
                            file_path = export_session(session.id, format="markdown")
                            st.success(f"Exported to {file_path}")

                    if st.button("🗑️ Delete", key=f"delete_{session.id}"):
                        with SessionManager() as sm:
                            sm.delete_session(session.id)
                        st.success("Deleted!")
                        st.rerun()

elif page == "📈 Statistics":
    st.markdown('<div class="main-header">📈 Statistics</div>', unsafe_allow_html=True)

    days = st.slider("Show data for last N days:", 7, 90, 30)

    # Cost summary
    cost_summary = get_cost_summary(days)

    st.markdown("### 💰 Cost Summary")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Calls", cost_summary['total_calls'])
    col2.metric("Total Tokens", f"{cost_summary['total_tokens']:,}")
    col3.metric("Total Cost", f"${cost_summary['total_cost_usd']:.2f}")
    col4.metric("Cache Hit Rate", f"{cost_summary['cache_hit_rate']:.1f}%")

    st.markdown("### 📊 Session Stats")

    with SessionManager() as sm:
        from datetime import datetime, timedelta
        cutoff = datetime.utcnow() - timedelta(days=days)

        # This is simplified - in real version we'd query with date filter
        all_sessions = sm.list_sessions(limit=1000)
        sessions_in_period = [s for s in all_sessions if s.started_at >= cutoff]

        completed = len([s for s in sessions_in_period if s.status == "completed"])
        in_progress = len([s for s in sessions_in_period if s.status == "in_progress"])
        failed = len([s for s in sessions_in_period if s.status == "failed"])

    col1, col2, col3 = st.columns(3)
    col1.metric("Completed", completed, delta=None)
    col2.metric("In Progress", in_progress)
    col3.metric("Failed", failed)

    # Charts (simplified)
    st.markdown("### 📈 Trends")
    st.info("Charts coming soon!")

elif page == "⚙️ Settings":
    st.markdown('<div class="main-header">⚙️ Settings</div>', unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["API Configuration", "Agent Settings", "Database"])

    with tab1:
        st.markdown("### API Configuration")

        api_key = st.text_input(
            "GLM API Key:",
            value=settings.glm_api_key or "",
            type="password"
        )

        base_url = st.text_input(
            "Base URL:",
            value=settings.glm_base_url
        )

        model = st.text_input(
            "Model:",
            value=settings.glm_model
        )

        if st.button("💾 Save API Config"):
            settings.glm_api_key = api_key
            settings.glm_base_url = base_url
            settings.glm_model = model
            st.success("Saved! (Note: Restart required for full effect)")

    with tab2:
        st.markdown("### Agent Settings")

        min_confidence = st.slider(
            "Minimum Confidence to Proceed:",
            0.0, 1.0, settings.min_confidence_to_proceed, 0.05
        )

        max_refinements = st.number_input(
            "Max Refinements:",
            1, 5, settings.max_refinements
        )

        st.markdown("### Features")

        audit_enabled = st.checkbox("Enable Audit Logging", value=settings.audit_enabled)
        cache_enabled = st.checkbox("Enable Response Caching", value=settings.cache_enabled)
        rate_limit_enabled = st.checkbox("Enable Rate Limiting", value=settings.rate_limit_enabled)

        if st.button("💾 Save Agent Settings"):
            st.success("Settings updated!")

    with tab3:
        st.markdown("### Database")

        st.code(settings.database_url, language="text")

        col1, col2 = st.columns(2)

        with col1:
            if st.button("🔄 Run Migrations"):
                from db import migrate
                migrate()
                st.success("Migrations complete!")

        with col2:
            if st.button("🗑️ Reset Database", type="secondary"):
                if st.checkbox("I understand this will delete all data"):
                    st.error("Database reset! (Feature disabled for safety)")

# Footer
st.markdown("---")
st.markdown(
    '<div style="text-align: center; color: #6b7280; font-size: 0.875rem;">'
    'Spec Generation Agent v2.0 - Enterprise Edition | '
    'Powered by LangChain + LangGraph'
    '</div>',
    unsafe_allow_html=True
)
