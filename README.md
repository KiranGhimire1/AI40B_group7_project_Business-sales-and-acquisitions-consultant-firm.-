# Bizznalatics: Group 7 final app

**The final app for this project is in the [`business-listing`](business-listing) folder.**

You need Python 3.10+ and MySQL 8.0 running. On Windows, run this in the main folder of the project:

```powershell
.\run.bat
```

`python app.py` does the same, and so does **F5** in VS Code.

Then open http://127.0.0.1:5000 and log in with `jonathan@bizznalatics.com` / `Demo@1234`.
The first run asks for your MySQL root password, creates the database with demo data and offers the AI models.

The [app README](business-listing/README.md) explains the structure, security and manual setup.

**Do you see a white and blue "Bizanalytics" page?** That is the team's first version, so your copy is an old one.
Stop it with Ctrl+C, get the newest copy from GitHub and start it again.

---

## What is in each folder

| Folder | What it is |
|---|---|
| [`business-listing`](business-listing) | **The final app** |
| [`bizz-analytics`](bizz-analytics) | Calendar and meetings, secure documents, listings, admin |
| [`bizz-analytics-mvc`](bizz-analytics-mvc) | Consultants, reviews, support tickets, watchlist, valuation, analytics |
| [`sprint4`](sprint4) | Due diligence, buyer matching, quality tests |
| [`sprint5`](sprint5) | Sprint 5 work |
| main folder | The first version: search, deals and messaging. [How to start it](OLD-APP.md) |

Every app keeps to its own folder. **Please put new work in the folder of its app**, not in a second `app` folder,
so that branches do not clash again.
