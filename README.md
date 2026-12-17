# Student Task Manager -- DevOps Automation

A beginner-friendly **Flask + SQLite** web application built to demonstrate a complete local **DevOps workflow** on macOS: version control with Git and GitHub, automated testing with `pytest`, containerization with Docker and Docker Compose, CI/CD automation with Jenkins LTS, and service verification via `/health` and logs.

---

## 1. Project Purpose

Students can create tasks, mark them as completed or pending, and delete them. Tasks are stored in a local **SQLite** database so they persist across application and container restarts.

The main goal of this project is to demonstrate how code changes flow automatically from a developer's laptop through automated testing, container building, and local deployment:

1. Edit application code locally.
2. Commit and push changes to GitHub.
3. Jenkins checks out the code, creates an isolated Python environment, and runs `pytest`.
4. If tests pass, Jenkins builds the Docker image.
5. Jenkins updates the running container via Docker Compose (preserving the SQLite volume).
6. Jenkins verifies the `/health` endpoint responds with HTTP 200.

---

## 2. Architecture

```mermaid
flowchart TD
    Dev["Developer (macOS)"] -->|"git push"| GitHub["GitHub Repository"]
    GitHub -->|"SCM Poll / Manual Trigger"| Jenkins["Jenkins LTS Pipeline"]
    Jenkins -->|"1. Checkout"| Src["Source Code"]
    Src -->|"2. Install & Test"| Pytest["pytest (temp SQLite DB)"]
    Pytest -->|"Pass"| Build["3. docker build"]
    Build -->|"4. docker compose up -d --build"| Container["Docker Container (Gunicorn + Flask)"]
    Container <-->|"Persistent Named Volume"| Volume["SQLite DB (/app/data/tasks.db)"]
    Browser["Browser (http://localhost:5000)"] --> Container
    Jenkins -->|"5. Verify GET /health"| Container
```

---

## 3. Technology Stack & Roles

| Technology | Role |
|---|---|
| **Python 3** | Application programming language |
| **Flask** | Lightweight web framework serving the UI and `/health` endpoint |
| **HTML & CSS** | Clean, responsive single-page task dashboard |
| **SQLite** | File-based relational database stored in a persistent Docker volume |
| **Gunicorn** | Production WSGI server used inside the Docker container |
| **pytest** | Automated test runner using an isolated temporary SQLite database |
| **Git & GitHub** | Version control and remote source hosting |
| **Docker & Docker Compose** | Multi-architecture container packaging (`arm64` & `amd64`) and local orchestration |
| **Jenkins LTS** | CI/CD server executing the stages defined in `Jenkinsfile` |

---

## 4. Project Structure

```text
Student_task_Manager/
├── app/
│   ├── __init__.py          # Flask app factory, logging, and error handlers
│   ├── database.py          # Parameterized SQLite helpers and health check
│   ├── routes.py            # Web routes (/, /tasks, toggle, delete, /health)
│   ├── templates/
│   │   └── index.html       # Student task dashboard UI
│   └── static/
│       └── style.css        # Responsive dashboard styling
├── tests/
│   ├── conftest.py          # Isolated temp SQLite fixtures
│   └── test_tasks.py        # Functional and persistence tests
├── .dockerignore            # Files excluded from Docker build context
├── .gitignore               # Files excluded from Git (.venv, data/, *.db, .env)
├── Dockerfile               # Multi-arch Python 3.12-slim + Gunicorn image
├── docker-compose.yml       # Local container setup with named volume & healthcheck
├── Jenkinsfile              # Declarative CI/CD pipeline
├── requirements.txt         # Python dependencies (Flask, gunicorn, pytest)
├── run.py                   # Local development entry point
└── README.md                # Setup, DevOps workflow, and troubleshooting guide
```

---

## 5. macOS Prerequisites

Check your Mac architecture and installed tools in **Terminal**:

```bash
sw_vers
uname -m
```

- `arm64` means **Apple Silicon** (M1/M2/M3/M4/M5). Homebrew installs to `/opt/homebrew/bin`.
- `x86_64` means **Intel Mac**. Homebrew installs to `/usr/local/bin`.

Check required tools:

```bash
python3 --version
git --version
brew --version
docker --version
docker compose version
```

If anything is missing:

1. **Homebrew** (package manager for macOS): install from [brew.sh](https://brew.sh/).
2. **Python & Git**:
   ```bash
   brew install python git
   ```
3. **Docker Desktop for Mac**: download the installer matching your Mac chip (**Apple Silicon** or **Intel**) from [docker.com/products/docker-desktop](https://www.docker.com/products/docker-desktop/), launch Docker Desktop, and wait until the engine shows as running.

---

## 6. Run the Flask App Locally

1. **Create a virtual environment** (keeps project packages isolated from macOS system Python):
   ```bash
   python3 -m venv .venv
   ```
2. **Activate the virtual environment**:
   ```bash
   source .venv/bin/activate
   ```
3. **Install dependencies**:
   ```bash
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
4. **Start the local development server**:
   ```bash
   python run.py
   ```
5. Open your browser to `http://127.0.0.1:5000`.
6. Stop the server anytime with `Ctrl + C`.

---

## 7. Run Automated Tests

Tests use `pytest` and a temporary directory (`tmp_path`), so they never modify your real `data/tasks.db` file:

```bash
source .venv/bin/activate
pytest -q
```

If any test fails, `pytest` returns a non-zero exit code, which stops the Jenkins pipeline before building or deploying Docker images.

---

## 8. Git & GitHub Setup

Initialize Git and push your project to a new empty GitHub repository:

```bash
git init
git add .
git commit -m "Initial Student Task Manager application"
git branch -M main
git remote add origin YOUR_GITHUB_REPOSITORY_URL
git push -u origin main
```

> **Security tip:** Never commit `.env`, `.venv/`, `data/`, `*.db`, passwords, or personal access tokens. `.gitignore` already excludes local databases and virtual environments.

---

## 9. Docker & Docker Compose Guide

### Image vs. Container
- A **Docker image** (`student-task-manager:local`) is a read-only blueprint built from `Dockerfile` containing Python 3.12, Gunicorn, and the Flask app.
- A **Docker container** (`student-task-manager`) is a running instance of that image.
- A **named volume** (`task_data`) stores `/app/data/tasks.db` outside the container lifecycle so tasks survive container restarts and replacements.

### Common Commands

Build and start the container in the background:
```bash
docker compose up -d --build
```
- `-d` runs the container in detached mode (in the background).
- `--build` rebuilds the image first if code or `Dockerfile` changed.

Open the containerized app at `http://localhost:5000`.

Check running containers and health status:
```bash
docker ps
```

View container logs:
```bash
docker compose logs -f
```
Press `Ctrl + C` to exit the log stream.

Stop and remove the container **without deleting saved tasks**:
```bash
docker compose down
```
*(Because `task_data` is a named volume, `docker compose down` keeps your SQLite tasks intact. Only `docker compose down -v` deletes volumes.)*

---

## 10. Jenkins LTS Setup on macOS

### Install Java & Jenkins LTS

Follow the [official Jenkins macOS installation guide](https://www.jenkins.io/doc/book/installing/macos/):

```bash
brew install openjdk@21
brew install jenkins-lts
brew services start jenkins-lts
```

> **Note:** Check `brew info jenkins-lts` to confirm the currently supported Java version if Homebrew suggests a newer LTS JDK.

Open Jenkins in your browser:
```text
http://localhost:8080
```

Unlock Jenkins using the initial admin password shown in Terminal (or at `~/.jenkins/secrets/initialAdminPassword`), install the **Suggested Plugins** (including Git and Pipeline), and create your admin user.

### Verify Jenkins Can Access Docker & Python

When Jenkins runs as a macOS background service (`brew services`), it does **not** automatically inherit the `PATH` from your interactive Terminal.

The `Jenkinsfile` explicitly adds common macOS paths:
```groovy
'PATH+MAC_TOOLS' = '/opt/homebrew/bin:/usr/local/bin:/Applications/Docker.app/Contents/Resources/bin'
```
- `/opt/homebrew/bin` covers Homebrew tools on Apple Silicon (`arm64`).
- `/usr/local/bin` covers Homebrew tools on Intel (`x86_64`).
- `/Applications/Docker.app/Contents/Resources/bin` covers Docker Desktop CLI tools.

To verify Jenkins can reach Docker Desktop, check a test pipeline step running `docker version` and `docker compose version` while Docker Desktop is running.

### Create the Pipeline Job

1. In Jenkins, click **New Item** -> enter `student-task-manager` -> select **Pipeline** -> click **OK**.
2. Under **Build Triggers**, for a local laptop behind a router/NAT:
   - Leave GitHub webhooks disabled unless you expose localhost with a secure tunnel, and instead trigger builds manually (**Build Now**) or enable **Poll SCM** (e.g., `H/5 * * * *` to check GitHub every 5 minutes).
3. Under **Pipeline**:
   - **Definition**: `Pipeline script from SCM`
   - **SCM**: `Git`
   - **Repository URL**: your GitHub repository URL
   - **Branch Specifier**: `*/main`
   - **Script Path**: `Jenkinsfile`
4. Click **Save**, then **Build Now**.

> **Important if running Jenkins inside Docker:** If you run Jenkins itself inside a Docker container instead of natively via Homebrew, `http://localhost:5000/health` inside the Jenkins container points to the Jenkins container itself, not your Mac host. Override `APP_HEALTH_URL` to `http://host.docker.internal:5000/health` in that setup.

---

## 11. Monitoring & Verification

Check the JSON health endpoint:
```bash
curl -fsS http://localhost:5000/health
```
Expected response:
```json
{"database":"connected","status":"healthy"}
```

Check container status and recent logs:
```bash
docker ps
docker compose logs --tail=100
```

### Understanding Log & Check Types

- **Application logs:** Messages emitted by Python's `logging` module (e.g., task creation, validation warnings, database initialization).
- **Container logs:** Everything written to `stdout`/`stderr` by Gunicorn and Flask inside the container, viewed with `docker compose logs`.
- **Jenkins build logs:** Output of each CI/CD stage (`Checkout`, `Install and Test`, `Build Docker Image`, `Deploy Locally`, `Verify Deployment`) in the Jenkins **Console Output** view.
- **Health checks:** Active probes (`GET /health`) used by Docker Compose and Jenkins to verify the app is responding and connected to SQLite.

---

## 12. Troubleshooting

- **`docker: command not found` inside Jenkins:**
  Ensure Docker Desktop is running and `/Applications/Docker.app/Contents/Resources/bin` (plus `/opt/homebrew/bin` or `/usr/local/bin`) is in `PATH`.
- **Cannot connect to the Docker daemon:**
  Launch **Docker Desktop** from `/Applications/Docker.app` and wait for the whale icon in the menu bar to stop animating.
- **Port `5000` already in use (`ControlCenter` / AirPlay Receiver):**
  On macOS, **AirPlay Receiver** (`ControlCenter`) listens on port `5000` by default. Either disable **AirPlay Receiver** in *System Settings -> General -> AirDrop & Handoff*, stop any running `python run.py` process, or override the host port temporarily with `APP_PORT=5050 docker compose up -d` (and visit `http://localhost:5050`).
- **Empty task test or health check fails in Jenkins:**
  Inspect the **Console Output** for the failed stage. Jenkins automatically stops before `Build Docker Image` and `Deploy Locally` if `pytest -q` fails.
- **Tasks disappeared after running `python run.py` vs Docker:**
  Local `python run.py` stores tasks in `./data/tasks.db`, whereas Docker Compose stores tasks in the isolated `task_data` named volume (`/app/data/tasks.db`).
