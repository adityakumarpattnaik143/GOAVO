# Deploy Reality Check Engine to GitHub

Your local Git repository (`main`) is already initialized and committed, with `.env` and `.venv/` excluded via `.gitignore`.

Because `gh auth status` is not currently logged into GitHub on this machine, complete one of the two options below in PowerShell to push your repository.

---

## Option A: Create & Push in One Flow via GitHub CLI (`gh`)

1. Open PowerShell in `c:\Users\DELL\Downloads\GOAVO` and log in to GitHub:
   ```powershell
   cd c:\Users\DELL\Downloads\GOAVO
   gh auth login
   ```
   Select **GitHub.com** → **HTTPS** → **Login with a web browser** and complete the sign-in prompt.

2. Create the repository on your GitHub account and push `main`:
   ```powershell
   gh repo create reality-check-engine --public --source=. --remote=origin --push
   ```
   *(Use `--private` instead of `--public` if you want a private repository.)*

---

## Option B: Push to an Existing Empty GitHub Repository

1. Create an empty repository on https://github.com/new (do **not** initialize with a README or `.gitignore`).
2. Link it and push `main`:
   ```powershell
   cd c:\Users\DELL\Downloads\GOAVO
   git remote add origin https://github.com/<YOUR_USERNAME>/<YOUR_REPO>.git
   git branch -M main
   git push -u origin main
   ```

---

## Verify After Pushing

- Check `git remote -v` and open your repository URL on GitHub.
- Confirm `.env` is **not** present in the GitHub file list (only `.env.example` should be committed).
