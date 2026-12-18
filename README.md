# FindIt

**A community-based lost-and-found platform.**

FindIt helps schools, churches, workplaces, neighbourhoods and event organisers report and recover lost belongings. Each community has its own board, keeping reports scoped to that community.

## Project status

Early development — version 0.2.0. This is a development foundation and is not ready for public deployment or real personal information.

## Features

- Community selection with sample spaces
- Separate lost-and-found boards for each community
- Create Lost and Found reports
- Search by item name, description and location
- Filter by report type and category
- Optional JPG, PNG or WEBP photo upload (5 MB maximum)
- Report detail pages
- Reporter email is not displayed publicly
- SQLite database with community-scoped report records

## Technology

- Python 3.10+
- Flask
- SQLite
- HTML and CSS
- Python unittest

## Run locally (Windows)

```powershell
py -m venv .venv
.venv\\Scripts\\activate
python -m pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000. The first run creates the database and three demo communities.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Repository layout

- `app.py` — Flask application and routes
- `templates/` — HTML templates
- `static/` — CSS and upload placeholder
- `tests/` — automated tests
- `docs/` — architecture, roadmap and security notes

## Security notice

Do not deploy this development version publicly or enter real personal contact details. Authentication, community membership checks, private claim handling, moderation, CSRF protection, rate limiting, production secret management and stronger upload validation still need to be implemented and tested.

## License

MIT License. See `LICENSE`.