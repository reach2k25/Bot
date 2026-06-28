# Quick Queue Coffee Pre-Order

A modern Flask-based coffee pre-order platform built with HTML, CSS, JavaScript, and SQLite.

## Run locally

> Do not open HTML files directly in Chrome or any browser. This project uses Flask + Jinja templates, so the server must render pages before the browser receives them.
>
> If you open `templates/*.html` with a `file:///` URL, the browser will see Jinja tags like `{% extends %}` and `{% block %}` as plain text and the layout will break.

1. Create a virtual environment:

```bash
python -m venv .venv
```

2. Activate the environment:

```bash
.venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Start the app:

```bash
python wsgi.py
```

5. Open your browser at `http://127.0.0.1:5000`

If you prefer the Flask development server, use:

```bash
python app.py
```

If you want a one-click start on Windows, run `run_server.bat`.

- Sticky navigation with a cart badge and account dropdown
- Auto-scrolling hero slider with animated cards
- Coffee menu with interactive cards and cart integration
- Flask-backed login/register/profile/orders pages
- SQLite database for users, drinks, cart, and orders
- Dark mode toggle and mobile-friendly navigation
- Cart sidebar with instant update, subtotal, tax, and checkout
- Drink detail modal for custom options
