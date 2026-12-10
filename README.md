# NotesHub — Student Notes Sharing Web App

NotesHub is a Flask-based web application prototype for sharing study notes and learning resources. Users can create an account, sign in, browse notes, and share files with details such as title, description, and department.

> **Status:** prototype. Review the current code and deployment configuration before exposing this app to the public internet.

## Features visible in the current code

- Flask web application with server-rendered HTML.
- Session-based login protection for authenticated routes.
- Password hashing helpers using Werkzeug.
- SQLite storage for users, notes, and comments.
- Upload handling for selected document, archive, image, and text file types.
- Department and description fields for organising shared notes.

Feature availability and behaviour should be verified against the current routes in `web.py`; this README does not imply a production security audit.

## Tech stack

- Python and Flask
- SQLite
- Werkzeug password utilities
- HTML/CSS with a responsive interface

## Run locally

1. Install Python 3.10 or newer.
2. Clone this repository and enter its directory.
3. Create and activate a virtual environment.
4. Install the dependencies:

   ```bash
   python -m venv .venv
   # Linux/macOS
   source .venv/bin/activate
   # Windows PowerShell: .venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

5. Set a unique secret key in your environment and start the app:

   ```bash
   # Linux/macOS
   export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
   python web.py
   ```

   On Windows PowerShell, set `$env:SECRET_KEY` to a generated random value before running `python web.py`.

Use the local address printed by Flask. If the file does not expose a development entry point in the current branch, follow the entry-point configuration in `Procfile`.

## Release and privacy gate

**Do not publish a release or deploy this repository with its current tracked data until it has been reviewed.** Multiple SQLite database files and files under `uploads/` are committed to the repository. Their contents have not yet been verified as synthetic/demo-only. Check every database row and uploaded document for student records, credentials, contact details, or private material.

The `.gitignore` rules prevent future untracked local data from being added, but they do not remove files already tracked by Git or erase them from history. If any committed file contains private data, remove it from the repository in a reviewed change and assess whether Git history cleanup and credential rotation are required. Keep any needed local data backed up outside the repository first.

## Important security and deployment notes

- **Do not deploy with a default or hard-coded Flask secret.** The current source contains a fallback secret; production deployments must set a strong `SECRET_KEY` through environment configuration.
- Add upload size limits, stricter file validation, CSRF protection, rate limiting, and a production server before public deployment.
- Keep uploaded files and SQLite databases backed up and outside publicly served paths where appropriate.
- Use HTTPS and review access-control rules before handling real user data.

## Contributing and bug reports

Open a GitHub issue with the steps to reproduce the problem, expected behaviour, actual behaviour, and relevant non-sensitive logs. Never include passwords, session cookies, or private student files.

## License

Check the repository's license files before redistributing or deploying this project.
