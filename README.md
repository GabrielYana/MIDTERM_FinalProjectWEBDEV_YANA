# PrivySpace - Jose Gabriel P Yana WebDev

PrivySpace is our midterm social media website, with a FastAPI backend added for the final project. Gi-keep ra nako ang original HTML, CSS, and JavaScript design. I added registration, login, JWT, and user access checking.

## How to run

1. Open this folder in VS Code or your terminal.
2. Install the needed packages:

```bash
pip install -r requirements.txt
```

3. Start the server:

```bash
uvicorn main:app --reload
```

4. Open **http://127.0.0.1:8000**.

Create an account on the Sign Up page, then log in. Ayaw i-open ang `index.html` directly; start the server first.

## API testing

Open **http://127.0.0.1:8000/docs** to view and test the API.

Check `DOCUMENTATION.md` for a short explanation of authentication, JWT, and authorization.
