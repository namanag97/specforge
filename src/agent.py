"""Spec Generation Agent using LangGraph."""

from typing import TypedDict, Annotated, List, Dict, Optional
from operator import add
from pathlib import Path

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite import SqliteSaver

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from src.config import settings, BASE_DIR
from src.layers import get_layer_order, get_layer_info
from src.session import SessionManager
from src.audit import AuditLogger
from src.spec_output import format_spec, save_spec

console = Console()


# Load system prompt
def load_system_prompt() -> str:
    """Load system prompt from file."""
    system_prompt_path = BASE_DIR / "system_prompt.md"
    with open(system_prompt_path, "r") as f:
        return f.read()


# Define agent state
class SpecState(TypedDict):
    """State for spec generation workflow."""
    session_id: str
    idea: str
    user_id: str
    current_layer: str
    confidence: float
    layer_outputs: Dict[str, str]
    probe_results: Annotated[List[Dict], add]
    all_context: str
    conversation_history: Annotated[List, add]
    refinement_count: int
    risks: Annotated[List[str], add]
    completed: bool


# Initialize LLM (GLM via OpenAI-compatible API)
def get_llm():
    """Get configured LLM instance."""
    return ChatOpenAI(
        model=settings.glm_model,
        openai_api_key=settings.glm_api_key,
        openai_api_base=settings.glm_base_url,
        temperature=0.7,
        max_retries=settings.glm_max_retries,
        request_timeout=settings.glm_timeout
    )


# Node functions
def elaborate_layer(state: SpecState) -> SpecState:
    """Elaborate current layer."""
    console.print(f"\n[bold blue]{'='*60}[/bold blue]")
    console.print(f"[bold blue]Elaborating: {state['current_layer']}[/bold blue]")
    console.print(f"[bold blue]{'='*60}[/bold blue]\n")

    layer_info = get_layer_info(state["current_layer"])
    system_prompt = load_system_prompt()

    prompt = f"""You are now working on the {layer_info['name']}.

Original Idea: {state['idea']}

Previous Context:
{state['all_context']}

Focus Areas for this layer:
{chr(10).join(f"- {area}" for area in layer_info['focus_areas'])}

Please elaborate this layer by addressing each focus area. Be specific and concrete.
If you need to make assumptions, state them clearly.

Output your response in a structured format following this template:
{layer_info['output_template']}
"""

    llm = get_llm()
    messages = [
        SystemMessage(content=system_prompt),
        *state.get("conversation_history", []),
        HumanMessage(content=prompt)
    ]

    with console.status(f"[bold green]Elaborating {layer_info['name']}..."):
        response = llm.invoke(messages)

    content = response.content

    console.print(Panel(
        Markdown(content),
        title=f"{layer_info['name']} Output",
        border_style="green"
    ))

    # Update state
    state["layer_outputs"][state["current_layer"]] = content
    state["conversation_history"].append(HumanMessage(content=prompt))
    state["conversation_history"].append(AIMessage(content=content))
    state["all_context"] += f"\n\n## {layer_info['name']}\n{content}\n"

    # Log to audit
    auditor = AuditLogger(session_id=state["session_id"], user_id=state["user_id"])
    auditor.log_layer_start(state["current_layer"])

    # Save to database
    with SessionManager() as sm:
        sm.save_layer_output(
            session_id=state["session_id"],
            layer_name=state["current_layer"],
            content=content,
            confidence=state["confidence"],
            version=1
        )

    return state


def run_probes(state: SpecState) -> SpecState:
    """Run probes on current layer."""
    console.print(f"\n[bold yellow]Running probes for {state['current_layer']}...[/bold yellow]\n")

    from src.probes import run_probes as execute_probes

    auditor = AuditLogger(session_id=state["session_id"], user_id=state["user_id"])

    layer_content = state["layer_outputs"][state["current_layer"]]

    probe_results, confidence_delta = execute_probes(
        state["current_layer"],
        layer_content,
        state["idea"],
        state["all_context"],
        auditor
    )

    # Update confidence
    state["confidence"] += confidence_delta

    # Display probe results
    for i, probe_result in enumerate(probe_results, 1):
        probe = probe_result["probe"]
        result = probe_result["result"]

        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        color = "green" if result["passed"] else "red"

        console.print(f"[{color}]{status}[/{color}] Probe {i}: {probe['question']}")
        console.print(f"  → {result['reasoning']}\n")

        # Save to database
        with SessionManager() as sm:
            sm.save_probe_result(
                session_id=state["session_id"],
                layer_name=state["current_layer"],
                question=probe["question"],
                rationale=probe.get("rationale", ""),
                passed=result["passed"],
                reasoning=result["reasoning"],
                concerns=result.get("concerns", []),
                confidence_delta=settings.probe_pass_boost if result["passed"] else settings.probe_fail_penalty
            )

        # Collect risks
        if not result["passed"] and "concerns" in result:
            state["risks"].extend(result.get("concerns", []))

    state["probe_results"].extend(probe_results)

    console.print(f"[bold]Confidence: {state['confidence']:.2f}[/bold]\n")

    # Log completion
    auditor.log_layer_complete(state["current_layer"], state["confidence"])

    return state


def should_refine(state: SpecState) -> str:
    """Decide if layer needs refinement."""
    if state["confidence"] >= settings.min_confidence_to_proceed:
        return "next_layer"

    if state["refinement_count"] >= settings.max_refinements:
        console.print(f"[yellow]Max refinements reached, proceeding with confidence {state['confidence']:.2f}[/yellow]\n")
        return "next_layer"

    return "refine"


def refine_layer(state: SpecState) -> SpecState:
    """Refine current layer based on failed probes."""
    console.print(f"[yellow]Refining {state['current_layer']}...[/yellow]\n")

    state["refinement_count"] += 1

    # Get failed probes
    failed_probes = [p for p in state["probe_results"][-3:] if not p["result"]["passed"]]

    concerns = []
    for probe_result in failed_probes:
        concerns.extend(probe_result["result"].get("concerns", []))

    layer_info = get_layer_info(state["current_layer"])
    layer_content = state["layer_outputs"][state["current_layer"]]

    refinement_prompt = f"""The {layer_info['name']} needs refinement based on probe results.

Current Content:
{layer_content}

Issues Found:
{chr(10).join(f"- {concern}" for concern in concerns)}

Please refine this layer to address these concerns. Be specific about how you're addressing each issue.
"""

    llm = get_llm()
    messages = [
        *state["conversation_history"],
        HumanMessage(content=refinement_prompt)
    ]

    with console.status(f"[bold yellow]Refining {layer_info['name']}..."):
        response = llm.invoke(messages)

    content = response.content

    console.print(Panel(
        Markdown(content),
        title=f"{layer_info['name']} (Refined)",
        border_style="yellow"
    ))

    # Update state
    state["layer_outputs"][state["current_layer"]] = content
    state["conversation_history"].append(HumanMessage(content=refinement_prompt))
    state["conversation_history"].append(AIMessage(content=content))

    # Re-run probes after refinement
    state = run_probes(state)

    return state


def next_layer(state: SpecState) -> SpecState:
    """Move to next layer."""
    layer_order = get_layer_order()
    current_idx = layer_order.index(state["current_layer"])

    if current_idx < len(layer_order) - 1:
        state["current_layer"] = layer_order[current_idx + 1]
        state["refinement_count"] = 0
    else:
        state["completed"] = True

    # Update session confidence
    with SessionManager() as sm:
        sm.update_session_confidence(state["session_id"], state["confidence"])

    return state


def should_continue(state: SpecState) -> str:
    """Decide if we should continue to next layer or end."""
    if state["completed"]:
        return "finalize"
    return "elaborate"


def finalize_spec(state: SpecState) -> SpecState:
    """Finalize and save the specification."""
    console.print("\n[bold green]Finalizing specification...[/bold green]\n")

    # Generate spec
    spec = format_spec(
        state["idea"],
        state["layer_outputs"],
        state["probe_results"],
        state["confidence"],
        list(set(state["risks"])),
        state["session_id"]
    )

    # Save spec
    file_path = save_spec(spec, session_id=state["session_id"])

    # Mark session as complete
    with SessionManager() as sm:
        sm.complete_session(state["session_id"], state["confidence"])

    auditor = AuditLogger(session_id=state["session_id"], user_id=state["user_id"])
    auditor.log_session_complete(state["confidence"])

    console.print(Panel.fit(
        f"[bold green]✅ Specification Complete![/bold green]\n\n"
        f"Confidence: {state['confidence']:.2f}\n"
        f"Saved to: {file_path}\n"
        f"Session ID: {state['session_id']}\n\n"
        f"{'✅ Ready for implementation!' if state['confidence'] >= 0.7 else '⚠️ Consider refinement before implementation'}",
        border_style="green"
    ))

    # Display spec
    console.print("\n[bold]Generated Specification:[/bold]\n")
    console.print(Markdown(spec))

    return state


# Build workflow graph
def build_workflow():
    """Build LangGraph workflow."""
    workflow = StateGraph(SpecState)

    # Add nodes
    workflow.add_node("elaborate", elaborate_layer)
    workflow.add_node("run_probes", run_probes)
    workflow.add_node("refine", refine_layer)
    workflow.add_node("next_layer", next_layer)
    workflow.add_node("finalize", finalize_spec)

    # Define edges
    workflow.set_entry_point("elaborate")

    workflow.add_edge("elaborate", "run_probes")
    workflow.add_conditional_edges(
        "run_probes",
        should_refine,
        {
            "refine": "refine",
            "next_layer": "next_layer"
        }
    )
    workflow.add_edge("refine", "run_probes")  # Re-run probes after refinement

    workflow.add_conditional_edges(
        "next_layer",
        should_continue,
        {
            "elaborate": "elaborate",
            "finalize": "finalize"
        }
    )

    workflow.add_edge("finalize", END)

    return workflow


def generate_spec(
    idea: str,
    output_file: Optional[str] = None,
    user_id: str = "cli"
) -> str:
    """
    Generate a spec from an idea using LangGraph workflow.

    Args:
        idea: User's idea
        output_file: Optional output filename
        user_id: User identifier for audit

    Returns:
        Session ID
    """
    # Create session
    with SessionManager() as sm:
        session_id = sm.create_session(idea, user_id=user_id)

    # Initial state
    initial_state = SpecState(
        session_id=session_id,
        idea=idea,
        user_id=user_id,
        current_layer="business",
        confidence=0.5,
        layer_outputs={},
        probe_results=[],
        all_context=f"Original Idea: {idea}\n\n",
        conversation_history=[],
        refinement_count=0,
        risks=[],
        completed=False
    )

    # Build and compile workflow with checkpointing
    workflow = build_workflow()

    # Use SQLite checkpointer for resumability
    checkpointer = SqliteSaver.from_conn_string(str(settings.get_db_path()))
    app = workflow.compile(checkpointer=checkpointer)

    # Run workflow
    try:
        config = {"configurable": {"thread_id": session_id}}
        final_state = app.invoke(initial_state, config)

        return final_state["session_id"]

    except Exception as e:
        console.print(f"\n[red]Error during generation: {e}[/red]")
        with SessionManager() as sm:
            sm.fail_session(session_id, str(e))
        raise


def continue_generation(session_state: Dict, user_id: str = "cli") -> str:
    """
    Continue a paused generation session.

    Args:
        session_state: State from resumed session
        user_id: User identifier

    Returns:
        Session ID
    """
    # Reconstruct state from session
    completed_layers = session_state["completed_layers"]
    layer_order = get_layer_order()

    # Find next layer
    if len(completed_layers) < len(layer_order):
        current_layer = layer_order[len(completed_layers)]
    else:
        console.print("[yellow]Session already complete[/yellow]")
        return session_state["session_id"]

    state = SpecState(
        session_id=session_state["session_id"],
        idea=session_state["idea"],
        user_id=user_id,
        current_layer=current_layer,
        confidence=session_state["confidence"],
        layer_outputs=session_state["layer_outputs"],
        probe_results=session_state["probe_history"],
        all_context="".join(session_state["layer_outputs"].values()),
        conversation_history=[],
        refinement_count=0,
        risks=[],
        completed=False
    )

    # Continue workflow
    workflow = build_workflow()
    checkpointer = SqliteSaver.from_conn_string(str(settings.get_db_path()))
    app = workflow.compile(checkpointer=checkpointer)

    config = {"configurable": {"thread_id": state["session_id"]}}
    final_state = app.invoke(state, config)

    return final_state["session_id"]
