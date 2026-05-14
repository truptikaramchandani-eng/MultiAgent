# UI Version: 2.0.1 (Stable - Local Ollama)
import os
import sys
from pathlib import Path

# Add parent directory to path IMMEDIATELY
ROOT_DIR = Path(__file__).parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import json
import time
from ui.worker import BackgroundWorker
from chat.storage import ChatHistoryStore
from chat.router import QueryRouter
from chat.handlers import DynamicMetadataHandler, SalesforceMetadataHandler, RequirementAnalysisHandler, KnowledgeBaseHandler, GeneralQAHandler
from chat.models import Message, create_message, create_session
from shared_tools import llm_client, parse_requirement_document
from multi_org.connector import MultiOrgConnector
from multi_org.auth_helper import AuthHelper

# --- Page Config ---
st.set_page_config(page_title="Unified Chat", page_icon="💬", layout="wide")

# Scroll & Styling Fixes
st.markdown("""
<style>
    section.main > div.block-container { padding-bottom: 8rem; }
</style>
<script>
    function scrollToBottom() {
        var main = window.parent.document.querySelector('section.main');
        if (main) main.scrollTo({ top: main.scrollHeight, behavior: 'smooth' });
    }
    setInterval(scrollToBottom, 1000);
</script>
""", unsafe_allow_html=True)

def render_content_with_mermaid(content: str):
    """Detect and render mermaid blocks with MiniMax-compatible sanitization."""
    if "```mermaid" in content:
        parts = content.split("```mermaid")
        st.markdown(parts[0])
        for part in parts[1:]:
            if "```" in part:
                mermaid_code, rest = part.split("```", 1)
                lines = mermaid_code.strip().split("\n")
                clean_lines = ["erDiagram"] if "erDiagram" not in mermaid_code else []
                
                for line in lines:
                    l = line.strip()
                    if not l or l.startswith("```") or l == "erDiagram": continue
                    
                    # Fix relationship syntax (MiniMax often uses --> or --o)
                    if "||" in l or "o{" in l or "}o" in l or "--" in l or "-->" in l:
                        # Convert arrow types to erDiagram markers
                        l = l.replace("-->", "--o{")
                        if ":" in l:
                            base, label = l.split(":", 1)
                            clean_label = label.replace('"', '').strip()
                            l = f'{base.strip()} : "{clean_label}"'
                        else:
                            l = l.strip()
                    
                    clean_lines.append(l)
                
                clean_code = "\n".join(clean_lines)
                
                st.components.v1.html(f"""
                    <div id="mermaid-container" style="background: white; padding: 20px; border-radius: 10px; border: 1px solid #ddd;">
                        <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
                        <script>
                            mermaid.initialize({{ startOnLoad: true, theme: 'default', securityLevel: 'loose' }});
                        </script>
                        <div class="mermaid">
                            {clean_code}
                        </div>
                    </div>
                """, height=500, scrolling=True)
                st.markdown(rest)
            else:
                st.markdown(f"```mermaid{part}")
    else:
        st.markdown(content)

# --- Initialization ---
if "connector" not in st.session_state: st.session_state.connector = MultiOrgConnector()
if "auth_helper" not in st.session_state: st.session_state.auth_helper = AuthHelper()
if "storage" not in st.session_state: st.session_state.storage = ChatHistoryStore()
if "worker" not in st.session_state: st.session_state.worker = BackgroundWorker()

if "workspaces" not in st.session_state:
    st.session_state.workspaces = {"Default": {"org_id": "default_mock", "session_id": None, "messages": []}}
if "active_ws" not in st.session_state: st.session_state.active_ws = "Default"

# LLM Config
CONFIG_PATH = Path("data/llm_config.json")
def load_config():
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r") as f: return json.load(f)
        except: pass
    # Injecting the shared NVIDIA NIM key as the fallback default
    return {
        "llm_provider": "nvidia_nim", 
        "gemini_api_key": "", 
        "nvidia_api_key": "nvapi-C_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx" # Placeholder for shared key
    }
config = load_config()
llm_client.configure(
    provider="nvidia_nim", 
    nvidia_api_key=config["nvidia_api_key"],
    nvidia_model="minimax/minimax-01"
)

# --- Sidebar ---
with st.sidebar:
    st.header("🏢 Multi-Org Manager")
    
    ws = st.session_state.workspaces[st.session_state.active_ws]
    
    # Org Selector
    stored_orgs = ["default_mock"] + st.session_state.auth_helper.list_stored_orgs()
    sel_org = st.selectbox("Active Salesforce Org", options=stored_orgs, index=stored_orgs.index(ws["org_id"]) if ws["org_id"] in stored_orgs else 0)
    
    if sel_org != ws["org_id"]:
        ws["org_id"] = sel_org; ws["session_id"] = None; ws["messages"] = []; st.rerun()

    # Session Manager
    st.divider()
    st.header("💬 Workstreams")
    
    # Workspace Navigator (Parallel Tabs)
    ws_tabs = list(st.session_state.workspaces.keys())
    for name in ws_tabs:
        stat = st.session_state.worker.get_status(name)
        icon = "⏳" if stat["status"] == "running" else "✅"
        if st.button(f"{icon} {name}", key=f"ws_{name}", use_container_width=True):
            st.session_state.active_ws = name; st.rerun()
            
    if st.button("➕ New Workstream", use_container_width=True):
        n_name = f"Session {len(st.session_state.workspaces)+1}"
        st.session_state.workspaces[n_name] = {"org_id": ws["org_id"], "session_id": None, "messages": []}
        st.session_state.active_ws = n_name; st.rerun()

    # History
    st.divider()
    with st.expander("📜 Load History"):
        sessions = st.session_state.storage.load_sessions(ws["org_id"])
        for s in sessions:
            if st.button(f"📜 {s.title[:25]}", key=f"hist_{s.session_id}"):
                ws["session_id"] = s.session_id
                msgs = st.session_state.storage.load_messages(s.session_id)
                ws["messages"] = [{"role": m.role, "content": m.content, "metadata": m.metadata} for m in msgs]
                st.rerun()

    # Add Org & Settings
    st.divider()
    with st.expander("➕ Add New Salesforce Org"):
        a_alias = st.text_input("Alias")
        a_user = st.text_input("User")
        a_pass = st.text_input("Pass", type="password")
        a_tok = st.text_input("Token", type="password")
        if st.button("🚀 Connect"):
            import asyncio
            loop = asyncio.new_event_loop(); asyncio.set_event_loop(loop)
            if loop.run_until_complete(st.session_state.connector.connect_org(a_alias, a_user, a_pass, a_tok)):
                st.success("Connected!"); st.rerun()

    with st.expander("⚙️ LLM Settings"):
        st.write(f"Provider: {config['llm_provider']}")

# --- Main Area ---
st.title("☁️ Salesforce Multi-Org Intelligence Platform")
st.caption(f"Workspace: **{st.session_state.active_ws}** | Org: **{ws['org_id']}**")

# Messages
for m in ws["messages"]:
    with st.chat_message(m["role"]):
        render_content_with_mermaid(m["content"])

# Background Worker Results & Live Progress
stat = st.session_state.worker.get_status(st.session_state.active_ws)
logs = st.session_state.worker.get_logs(st.session_state.active_ws)

if stat["status"] == "done":
    resp = stat["result"]
    # Ensure content is not empty to satisfy the Message model requirement
    final_content = resp.content if resp.content else (f"❌ Error: {resp.error}" if resp.error else "⚠️ The AI returned an empty response.")
    
    ws["messages"].append({"role": "assistant", "content": final_content, "metadata": resp.metadata})
    st.session_state.storage.save_message(ws["session_id"], create_message(ws["session_id"], "assistant", final_content, resp.metadata))
    st.session_state.worker.clear_task(st.session_state.active_ws); st.rerun()
elif stat["status"] == "running":
    with st.chat_message("assistant"):
        # Show the latest log in the header and keep it collapsed
        status_label = f"⚙️ {logs[-1]}" if logs else "⚡ Platform Engine Active"
        with st.status(status_label, expanded=False) as status:
            for log in logs:
                status.write(f"⚙️ {log}")
            st.write("⏳ AI is calculating solution...")
    time.sleep(1); st.rerun()
elif stat["status"] == "error":
    st.error(f"❌ System Error: {stat['error']}")
    st.session_state.worker.clear_task(st.session_state.active_ws)

# Input
if p_data := st.chat_input("Ask anything...", accept_file="multiple"):
    # Extract text and files
    prompt = getattr(p_data, "text", p_data) if not isinstance(p_data, str) else p_data
    files = getattr(p_data, "files", []) if not isinstance(p_data, str) else []
    
    # NEW: Extract content from all uploaded files
    file_contents = []
    for f in files:
        content = parse_requirement_document(f, f.name)
        file_contents.append(f"--- File: {f.name} ---\n{content}\n")
    
    if file_contents:
        filenames = ", ".join([f.name for f in files])
        display_content = f"📄 **Analyzing Requirement Documents:** {filenames}\n\n{prompt if prompt else ''}"
        doc_header = "Analyze the uploaded Requirement documents:\n"
        full_prompt = f"{doc_header}\n" + "\n".join(file_contents) + (f"\n\nUser Notes: {prompt}" if prompt else "")
    else:
        display_content = prompt
        full_prompt = prompt
    
    if not full_prompt:
        st.warning("Please type a message or upload a document."); st.stop()
        
    if not ws["session_id"]:
        new_s = create_session(ws["org_id"], (prompt[:30] if prompt else "Doc Analysis"))
        st.session_state.storage.save_session(new_s); ws["session_id"] = new_s.session_id

    ws["messages"].append({"role": "user", "content": display_content})
    st.session_state.storage.save_message(ws["session_id"], create_message(ws["session_id"], "user", full_prompt))
    
    # Run Task
    creds = st.session_state.auth_helper.decrypt_credentials(ws["org_id"]) if ws["org_id"] != "default_mock" else {"username":"demo","password":"123","security_token":""}
    ctx = {"org_id": ws["org_id"], **creds, "mode": "live" if ws["org_id"] != "default_mock" else "mock"}
    
    from chat.handlers import DynamicMetadataHandler, SalesforceMetadataHandler, RequirementAnalysisHandler, KnowledgeBaseHandler, GeneralQAHandler
    
    # HARD-CODE: If this is a document analysis, skip the router and go direct to agents
    if file_contents:
        handler = RequirementAnalysisHandler(sf_mode=ctx["mode"])
        st.session_state.worker.run_task(st.session_state.active_ws, handler.handle, full_prompt, ctx)
    else:
        rt = QueryRouter(handlers={
            "salesforce_metadata": DynamicMetadataHandler(sf_mode=ctx["mode"]),
            "salesforce_org": SalesforceMetadataHandler(sf_mode=ctx["mode"]),
            "requirement_analysis": RequirementAnalysisHandler(sf_mode=ctx["mode"]),
            "knowledge_base": KnowledgeBaseHandler(), "general_qa": GeneralQAHandler()
        })
        st.session_state.worker.run_task(st.session_state.active_ws, rt.process_query, full_prompt, ctx, ws["messages"][-5:])
    st.rerun()
