# Student Grades Blockchain DApp — Railway Edition

Educational prototype built with Python, Flask, Streamlit, Fernet encryption, SHA-256 hashes and Proof of Work.

> Important: the actor selector is a demonstration switch, not real authentication. Use fictional sample grades only. Do not publish real student records or rely on this prototype for real academic decisions.

## A. Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Copy `.env.example` to `.env`.
5. Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

6. Generate a long API token:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

7. Put both values in `.env` as `FERNET_KEY` and `API_TOKEN`.
8. Start all five local nodes:

```bash
python run_nodes.py
```

9. In a second terminal:

```bash
streamlit run app.py
```

Local node URLs default to ports 5001–5005.

## B. Deploy to Railway

The same GitHub repository is deployed as six Railway services:
- `teacher-node`
- `student1-node`
- `student2-node`
- `registrar-node`
- `dean-node`
- `streamlit-app`

### 1. Put the project on GitHub

Extract this folder, create a GitHub repository, and upload/commit all project files. Do not upload `.env` or any generated secrets.

### 2. Create a Railway project and five node services

1. Sign in to Railway and create a new project.
2. Add a service from your GitHub repository.
3. Repeat until you have five node services, all using the same repository.
4. Rename the services as listed above.

For each node service, open **Settings → Deploy → Custom Start Command** and set the matching command:

| Railway service | `NODE_NAME` variable | Start command |
|---|---|---|
| teacher-node | `teacher` | `gunicorn --bind 0.0.0.0:$PORT 'node:create_app()'` |
| student1-node | `student1` | `gunicorn --bind 0.0.0.0:$PORT 'node:create_app()'` |
| student2-node | `student2` | `gunicorn --bind 0.0.0.0:$PORT 'node:create_app()'` |
| registrar-node | `registrar` | `gunicorn --bind 0.0.0.0:$PORT 'node:create_app()'` |
| dean-node | `dean` | `gunicorn --bind 0.0.0.0:$PORT 'node:create_app()'` |

The command is the same; `NODE_NAME` tells each service which actor/node it represents.

### 3. Add persistent storage to every node

For each of the five node services:

1. Open the service canvas/settings and add a Volume.
2. Set its mount path to `/app/data`.
3. Add the service variable `DATA_DIR=/app/data`.

Each node must have its **own** volume. Do not attach one shared volume to multiple nodes. Railway volumes keep files persistent across deployments; without a volume, the container filesystem is ephemeral.

### 4. Generate a public domain for each node

For each node service, open **Settings → Networking → Public Networking** and generate a domain. Copy the complete HTTPS URL for each service.

You should end up with five URLs, one for each node.

### 5. Configure shared variables

Generate one Fernet key and one API token locally using the commands in section A. Use the same values on all six services.

Set these variables on **each of the five node services**:

```text
NODE_NAME=the matching node name
DATA_DIR=/app/data
FERNET_KEY=your generated Fernet key
API_TOKEN=your generated long random token
NODE_URLS={"teacher":"https://TEACHER-DOMAIN","student1":"https://STUDENT1-DOMAIN","student2":"https://STUDENT2-DOMAIN","registrar":"https://REGISTRAR-DOMAIN","dean":"https://DEAN-DOMAIN"}
```

Replace every placeholder with the exact domain Railway generated. `NODE_URLS` must be valid JSON on one line, with double quotes around keys and values.

Set the same `FERNET_KEY`, `API_TOKEN`, and `NODE_URLS` on the Streamlit service too. Railway shared variables can reduce duplication, but make sure the variables are available to every service.

After setting variables, deploy/redeploy the five node services so they load the final configuration.

### 6. Create the Streamlit service

1. Add another service from the same GitHub repository.
2. Rename it `streamlit-app`.
3. Set its custom start command:

```bash
streamlit run app.py --server.address 0.0.0.0 --server.port $PORT --server.headless true
```

4. Set `FERNET_KEY`, `API_TOKEN`, and `NODE_URLS` on this service.
5. Generate a public domain for the Streamlit service.

Open that Streamlit domain to use the DApp.

## C. Test the online network

1. Open the Streamlit public URL.
2. Check that all five nodes show as online.
3. Select teacher and publish a fictional grade.
4. Open **Network & availability** and synchronize all nodes.
5. Select student1 and confirm the S001 record is visible.
6. Select student2 and confirm the S001 record is not visible.
7. Select registrar and confirm the grade is visible.
8. Select dean and confirm only metadata is visible.

## D. Troubleshooting

- **401 Unauthorized:** `API_TOKEN` differs between Streamlit and one or more nodes. Make it identical and redeploy.
- **Node offline:** check the service deployment logs, generated domain, and `NODE_URLS` JSON.
- **Node starts but loses its chain after redeploy:** verify that the service has its own volume mounted at `/app/data` and `DATA_DIR=/app/data`.
- **Invalid Fernet key:** make sure the same complete generated key is set as `FERNET_KEY` on every service.
- **Peer sync errors:** verify that all five URLs are correct HTTPS URLs and that every node has the same `NODE_URLS` and `API_TOKEN`.

## E. Security and architecture limitations

This is a classroom demonstration, not a production blockchain:
- The actor selector is not authentication. Anyone who can use the public app can choose a demo actor.
- The shared API token protects the demo API from unauthenticated direct calls, but it does not establish individual student/teacher identities.
- A shared Fernet key is simplified key management.
- The prototype uses a longest-valid-chain rule and does not implement a full distributed consensus protocol.
- Public node domains are used for straightforward deployment; use fictional data only.
- Do not place secrets in GitHub, source code, screenshots or public issue reports.
