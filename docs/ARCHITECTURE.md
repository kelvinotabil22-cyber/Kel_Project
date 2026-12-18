# Architecture

FindIt is a small Flask application using server-rendered HTML templates and SQLite.

- `app.py` creates the Flask application, configures the database and defines routes.
- `templates/` contains the HTML pages.
- `static/` contains CSS and uploaded item photos.
- `tests/` contains automated route and behaviour checks.

Each community has a unique slug and database ID. Reports store a `community_id`; community report queries and report detail lookups check that ID. This is data separation in the current prototype, not a complete security boundary. Membership and administrator permissions must be added before public launch.
