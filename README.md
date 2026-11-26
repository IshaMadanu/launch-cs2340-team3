# Launch

Launch is a Django job board and application tracker built by Team 3, Section C, for Georgia Tech’s CS 2340 course. Candidates can find jobs and manage their applications, while recruiters can publish openings and search for candidates.

## Features

| Candidates | Recruiters |
| --- | --- |
| Browse job listings and get recommendations based on profile skills. | Create, edit, and delete job postings with details such as salary, location, work type, and visa information. |
| Save openings in a job cart and apply with a note. | Search candidate profiles, save candidate searches, and review applications from the recruiter dashboard. |
| Track application statuses on the application board and explore openings on a map. | Explore candidate locations on a map. |

The app also includes an inbox for direct messages and notifications for new candidate matches from saved searches.

## Tech stack

Python, Django 5.0, SQLite, Django templates, HTML, CSS, JavaScript, and Google Maps.

## Run locally

Use Python 3.10 or newer for Django 5.0.

```bash
git clone https://github.com/IshaMadanu/launch-cs2340-team3.git
cd launch-cs2340-team3
python -m venv .venv
```

Activate the virtual environment for your shell.

| Shell | Command |
| --- | --- |
| macOS or Linux | `source .venv/bin/activate` |
| Windows PowerShell | `.\.venv\Scripts\Activate.ps1` |

Install the dependencies, apply migrations, and start the development server.

```bash
python -m pip install "Django~=5.0.0" Pillow python-dotenv
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

### Configure maps

To use the maps and address lookup, create a `.env` file in the repository root and supply keys for the Maps JavaScript API and the Geocoding API.

```dotenv
GOOGLE_MAPS_API_KEY=your_maps_javascript_api_key
GOOGLE_MAPS_GEOCODING_API_KEY=your_geocoding_api_key
```

### Try the app

1. Sign up as a recruiter and publish a job with a location and required skills.
2. Sign up as a candidate and add matching skills to your profile.
3. Find the opening, add it to your job cart, and submit an application with a note.
4. Open the candidate application board to view the application. Switch to the recruiter account to review it from the dashboard.

## Project structure

| Directory | Purpose |
| --- | --- |
| [`accounts/`](accounts/) | Sign-up, login, account roles, and profiles |
| [`jobs/`](jobs/) | Job listings, applications, search, maps, and notifications |
| [`inbox/`](inbox/) | Direct messages and conversations |
| [`emailer/`](emailer/) | Email functionality |
| [`home/`](home/) | Home page |
| [`launch/`](launch/) | Django settings, root URL configuration, and shared assets |
