import requests
import streamlit as st
from config import ACTORS, NODES, DIFFICULTY, get_api_headers

st.set_page_config(page_title="Student Grades Blockchain", page_icon="🔗", layout="wide")
st.title("🔗 Student Grades — Blockchain DApp")
st.caption("Educational demo • Streamlit + Python • Proof of Work")
st.warning("Demo only: actor selection is not real authentication. Use fictional grades only; do not enter real student information.")

def api_get(node, path, **kwargs):
    return requests.get(NODES[node] + path, headers=get_api_headers(), timeout=8, **kwargs)

def api_post(node, path, **kwargs):
    return requests.post(NODES[node] + path, headers=get_api_headers(), timeout=15, **kwargs)

def parse_json_response(response):
    try:
        return response.json()
    except ValueError as exc:
        snippet = response.text.strip()[:300]
        raise RuntimeError(f"HTTP {response.status_code} from node (non-JSON response): {snippet or 'empty body'}") from exc

def response_error_message(response, default="Request failed"):
    try:
        data = response.json()
        if isinstance(data, dict) and data.get("error"):
            return data["error"]
    except ValueError:
        pass
    snippet = response.text.strip()[:300]
    return f"HTTP {response.status_code}: {snippet}" if snippet else f"{default} (HTTP {response.status_code})"

with st.sidebar:
    st.header("Actor login")
    actor_name = st.selectbox("Choose a demo actor", list(ACTORS.keys()))
    actor = ACTORS[actor_name]
    st.info(f"Role: **{actor['role'].title()}**")
    st.caption(f"Connected node: {actor['node']}")

page = st.sidebar.radio("Navigation", [
    "My dashboard", "Blockchain explorer", "Network & availability",
    "Security demonstrations", "About"
])

def show_connection(node):
    try:
        data = requests.get(NODES[node] + "/health", timeout=8).json()
        st.success(f"{node}: online · chain height {data['height']}")
        return True
    except requests.RequestException:
        st.error(f"{node}: offline or not deployed")
        return False

if page == "My dashboard":
    st.subheader(f"{actor_name.title()} dashboard")
    online = show_connection(actor["node"])
    if not online:
        st.warning("Check that this node has been deployed and its public URL is configured in NODE_URLS.")
    elif actor["role"] == "teacher":
        st.markdown("### Publish a grade")
        with st.form("publish_grade"):
            student = st.selectbox("Student", ["S001", "S002"])
            course = st.text_input("Course", placeholder="e.g. Blockchain")
            grade = st.number_input("Grade / 20", min_value=0.0, max_value=20.0, step=0.25)
            submitted = st.form_submit_button("Mine and publish")
        if submitted:
            try:
                result = api_post("teacher", "/publish", json={"student_id": student, "course": course, "grade": grade})
                if result.ok:
                    payload = parse_json_response(result)
                    st.success(payload["message"])
                    st.json(payload["block"])
                else:
                    st.error(response_error_message(result, "Publication failed"))
            except (requests.RequestException, RuntimeError) as exc:
                st.error(str(exc))
    else:
        try:
            response = api_get(actor["node"], "/grades", params={"actor": actor_name})
            response.raise_for_status()
            grades = parse_json_response(response)["grades"]
            if actor["role"] == "dean":
                st.markdown("### Published grade records (values hidden)")
                st.caption("The dean can see student/course publication metadata, but not grade values.")
            else:
                st.markdown("### Authorized grades")
            if grades:
                st.dataframe(grades, use_container_width=True, hide_index=True)
            else:
                st.info("No grades are available for this actor yet.")
        except (requests.RequestException, RuntimeError) as exc:
            st.error(f"Could not load grades: {exc}")

elif page == "Blockchain explorer":
    st.subheader("Blockchain explorer")
    st.caption("Every node stores the replicated ledger. Grade values appear here as Fernet ciphertext, not readable marks. Use the authorized dashboard to view permitted grades.")
    node = st.selectbox("Select node", list(NODES))
    if show_connection(node):
        try:
            data = parse_json_response(api_get(node, "/chain"))
            st.write(f"Blocks: **{data['length']}** · PoW difficulty: **{DIFFICULTY}**")
            st.success("This node's local copy of the shared blockchain is available below.")
            for block in reversed(data["chain"]):
                with st.expander(f"Block #{block['index']} · {block['hash'][:18]}…"):
                    st.json(block)
        except (requests.RequestException, RuntimeError) as exc:
            st.error(str(exc))

elif page == "Network & availability":
    st.subheader("Five independent online nodes")
    cols = st.columns(5)
    for col, node in zip(cols, NODES):
        with col:
            show_connection(node)
    st.markdown("### Synchronize all available nodes")
    if st.button("Ask every node to synchronize"):
        results = {}
        for node in NODES:
            try:
                response = api_post(node, "/sync")
                results[node] = parse_json_response(response)
            except (requests.RequestException, RuntimeError, ValueError) as exc:
                results[node] = {"error": str(exc)}
        st.json(results)
    st.write("Each node runs as a separate Railway service and stores its own chain on its own persistent volume.")

elif page == "Security demonstrations":
    st.subheader("Three pillars of information security")
    tab1, tab2, tab3 = st.tabs(["Confidentiality", "Integrity", "Availability"])
    with tab1:
        st.markdown("**Expected behavior:** registrar and the matching student can read a grade; dean sees metadata only; another student sees no record.")
        node = st.selectbox("Node to query", list(NODES), key="conf_node")
        actor_to_test = st.selectbox("Actor view", list(ACTORS), key="conf_actor")
        if st.button("Show authorized view"):
            try:
                response = api_get(node, "/grades", params={"actor": actor_to_test})
                response.raise_for_status()
                st.json(parse_json_response(response))
            except (requests.RequestException, RuntimeError) as exc:
                st.error(str(exc))
        st.caption("Grade values are encrypted in the ledger with Fernet. The shared key and demo actor selector are not production identity/key management.")
    with tab2:
        st.markdown("**Expected behavior:** changing stored transaction data causes chain validation to fail.")
        node = st.selectbox("Node to tamper with", list(NODES), key="int_node")
        if st.button("Apply local tampering (demo only)"):
            try:
                response = api_post(node, "/tamper", json={"block_index": 1})
                st.json(parse_json_response(response))
            except (requests.RequestException, RuntimeError) as exc:
                st.error(str(exc))
        if st.button("Check selected node chain"):
            try:
                data = parse_json_response(api_get(node, "/chain"))
                result = parse_json_response(api_post(node, "/sync"))
                st.json({"sync_validation": result, "chain_length": data["length"]})
            except (requests.RequestException, RuntimeError) as exc:
                st.error(str(exc))
        st.warning("This deliberately changes the selected node's local chain. Use fictional data only.")
    with tab3:
        st.markdown("**Expected behavior:** stop one node service; the others should continue responding. Restart it and synchronize it.")
        node = st.selectbox("Node to synchronize", list(NODES), key="avail_node")
        if st.button("Synchronize selected node"):
            try:
                response = api_post(node, "/sync")
                st.json(parse_json_response(response))
            except (requests.RequestException, RuntimeError) as exc:
                st.error(str(exc))

elif page == "About":
    st.subheader("Project scope")
    st.markdown("""
    - Five independent nodes: teacher, two students, registrar and dean.
    - Teacher publishes one grade per student/course.
    - Proof of Work with difficulty 4.
    - Longest valid chain synchronization.
    - Role-based demonstration views.
    - Fernet encryption for grade values and SHA-256 block hashes.
    - Each online node stores its own chain on a persistent volume.
    """)
    st.info("This is an educational prototype. The actor selector is not real authentication; do not use real student records or treat this as a production-grade system.")
