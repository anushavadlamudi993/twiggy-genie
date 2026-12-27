# Upload Twiggy Genie to GitHub (Windows-friendly)

1. Extract `twiggy-genie.zip` into a folder named `twiggy-genie`.
2. Open https://github.com and sign in.
3. Click the **+** icon (top-right) → **New repository**.
4. Repository name: `twiggy-genie`.
5. Description: `AI food ordering assistant with MCP, commerce API and safety guardrails`.
6. Select **Public**. Do not initialize with a README (the project already contains one).
7. Click **Create repository**.
8. On the new repository page choose **uploading an existing file**.
9. Open the extracted `twiggy-genie` folder on your computer. Select the project files and folders (`app`, `data`, `scripts`, `tests`, `README.md`, `ARCHITECTURE.md`, `requirements.txt`, `Dockerfile`, etc.) and drag them into the GitHub upload area. Do not upload `.venv`, `twiggy.db`, or `__pycache__` folders if they exist; `.gitignore` already excludes them for Git users.
10. Wait for all files to finish uploading. In the commit box enter `Initial Twiggy Genie implementation` and click **Commit changes**.
11. Check the repository root. You should see `app/`, `data/`, `scripts/`, `tests/`, `README.md`, `ARCHITECTURE.md`, `Dockerfile` and `requirements.txt`.

## Recommended Git method (if Git is installed)

Open PowerShell in the extracted project folder and run:

```powershell
git init
git add .
git commit -m "Initial Twiggy Genie implementation"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/twiggy-genie.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. If Git asks you to authenticate, finish the browser sign-in flow.

## Deploy after upload

For Render: create a new Blueprint deployment from the GitHub repository and select `render.yaml`. The blueprint uses the included Dockerfile and a persistent disk for SQLite. After deployment, open the service URL and check `/health`; then test the app homepage and `/docs`. Run the evaluation script against the deployment by setting `TWIGGY_URL` in your terminal.
