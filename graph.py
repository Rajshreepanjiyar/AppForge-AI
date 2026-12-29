import os
from dotenv import load_dotenv
from groq import BadRequestError
from tools import (
    read_file,
    write_file,
    list_files,
    get_current_directory,
    init_project_root,
    safe_path_for_project,
)
from preview import start_preview
from langchain.agents import create_agent
from langchain_groq import ChatGroq
from langgraph.errors import GraphRecursionError
from langgraph.graph import StateGraph
from langgraph.constants import END
# from langchain_openai import ChatOpenAI
from prompts import *

from states import *
load_dotenv()
#api_key = os.getenv("EXPLABS_API_KEY")
llm = ChatGroq(model="openai/gpt-oss-120b", max_retries=6)

def planner_agent(state: dict) -> dict:
    user_prompt = state["user_prompt"]
    resp = llm.with_structured_output(Plan, method="json_schema").invoke(
        planner_prompt(user_prompt)
    )
    if resp is None:
        raise ValueError("Planner did not return a valid response.")
    return {"plan": resp}

def architect_agent(state: dict) -> dict:
    plan: Plan = state["plan"]
    resp = llm.with_structured_output(TaskPlan, method="json_schema").invoke(
        architect_prompt(plan.model_dump_json())
    )
    if resp is None:
        raise ValueError("Architect did not return a valid response.")
    return {"tasks": resp}

def coder_agent(state: dict) -> dict:
    """LangGraph tool-using coder agent."""

    # Initialize the generated project directory
    init_project_root()

    # Get existing coder state or initialize a new one
    coder_state: CoderState = state.get("coder_state")

    # initializes the Coder Agent's state when it is running for the first time
    if coder_state is None:
        coder_state = CoderState(
            task_plan=state["tasks"],
            current_step_idx=0
        )

    # Get all implementation steps
    steps = coder_state.task_plan.implementation_steps

    # Check whether all tasks have been completed
    if coder_state.current_step_idx >= len(steps):
        start_preview()

        return {
            "coder_state": coder_state,
            "status": "DONE"
        }

    # Get the current implementation task
    current_task = steps[coder_state.current_step_idx]

    # Read existing file content only if it exists
    existing_content = read_file.run(current_task.filepath)
    existing_section = f"\nExisting content:\n{existing_content}\n" if existing_content else ""
    html_context = ""
    if current_task.filepath != "index.html":
        html_content = read_file.run("index.html")
        if html_content:
            html_context = f"\nReference index.html:\n{html_content}\n"

    # Prepare system and user prompts
    system_prompt = coder_system_prompt()

    project_files = ", ".join(t.filepath for t in steps)
    user_prompt = (
        f"Task: {current_task.task_description}\n"
        f"File: {current_task.filepath}\n"
        f"Project files: {project_files}\n"
        f"{existing_section}"
        f"{html_context}"
        "Match all filenames, element IDs, tags, and data attributes exactly.\n"
        "Use write_file(path, content) to save the complete file."
    )

    # Define tools available to the Coder Agent
    coder_tools = [
        read_file,
        write_file,
        list_files,
        get_current_directory
    ]

    # Create the tool-using agent
    coder_agent_executor = create_agent(
        model=llm,
        tools=coder_tools,
        system_prompt=system_prompt
    )

    # Execute the Coder Agent (retry once if it returns without writing the file)
    target_path = safe_path_for_project(current_task.filepath)
    messages = [{"role": "user", "content": user_prompt}]
    for attempt in range(3):
        executor = coder_agent_executor if attempt == 0 else create_agent(
            model=llm,
            tools=[write_file],
            system_prompt=system_prompt,
        )
        try:
            executor.invoke(
                {"messages": messages},
                config={"recursion_limit": 10},
            )
        except (GraphRecursionError, BadRequestError):
            pass
        if target_path.exists() and target_path.stat().st_size > 0:
            break
        messages = [
            {
                "role": "user",
                "content": (
                    f"{user_prompt}\n\n"
                    f"IMPORTANT: Do not call list_files or read_file again. "
                    f"Call write_file('{current_task.filepath}', content) now."
                ),
            }
        ]
    else:
        raise RuntimeError(f"Coder agent failed to write '{current_task.filepath}'.")

    # Move to the next implementation task
    coder_state.current_step_idx += 1

    return {
        "coder_state": coder_state
    }

graph = StateGraph(dict)
graph.add_node("planner", planner_agent)
graph.add_node("architect", architect_agent)
graph.add_node("coder", coder_agent)

graph.add_edge("planner", "architect")
graph.add_edge("architect", "coder")
graph.add_conditional_edges(
    "coder",
    lambda s: "END" if s.get("status") == "DONE" else "coder",
    {"END": END, "coder": "coder"}
)
graph.set_entry_point("planner")
agent = graph.compile()

if __name__ == "__main__":
    user_prompt = input("Enter your application idea: ")

    init_project_root(clear=True)

    result = agent.invoke(
        {"user_prompt": user_prompt},
        {"recursion_limit": 100}
    )

    print("Final State:", result)



