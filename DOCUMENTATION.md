# PrivySpace - Simple Documentation

## About the project

This is the continuation of our midterm social media app. I kept the original frontend sir amiel and i added FastAPI for the backend. Ang main goal is to show authentication, authorization, and JWT ata base sa txt ge hatag nimo.

## What I added

- **Register and login** – users can create an account and sign in.
- **Password hashing** – passwords are hashed before saving in SQLite.
- **JWT** – after login, the user gets a token that is valid for 60 minutes.
- **Protected actions** – users need a valid token to view the feed, create posts, and like posts.
- **Roles** – normal users can delete their own posts, while admins can delete any post and view the users list.

## Authentication vs. authorization

**Authentication** checks who you are. When a user logs in, the backend checks the email and password. Kung sakto ang details, it gives a JWT.

**Authorization** checks what you are allowed to do. Dili pasabot nga naka-login ka, pwede na nimo buhaton tanan. For example, a normal user cannot open the admin users endpoint.

## How JWT works here

1. User logs in with their email and password.
2. FastAPI checks the details and creates a JWT.
3. The frontend sends that token with protected requests using `Authorization: Bearer <token>`.
4. FastAPI checks the token before allowing access.

## Main API routes

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/api/auth/register` | Create an account |
| `POST` | `/api/auth/login` | Log in and get a JWT |
| `GET` | `/api/auth/me` | Get the logged-in user's details |
| `GET` | `/api/posts` | View posts (login required) |
| `POST` | `/api/posts` | Create a post (login required) |
| `POST` | `/api/posts/{post_id}/like` | Like a post (login required) |
| `DELETE` | `/api/posts/{post_id}` | Delete your own post, or any post as admin |
| `GET` | `/api/admin/users` | View users (admin only) |

New accounts are assigned the `user` role automatically. For admin testing, change an account's role to `admin` in the SQLite database.

## Run and test

Run the app with:

```bash
uvicorn main:app --reload
```

Then open **http://127.0.0.1:8000** for the website or **http://127.0.0.1:8000/docs** to test the API. Sa `/docs`, you can try the login route, copy the JWT, and use the **Authorize** button for protected routes.

