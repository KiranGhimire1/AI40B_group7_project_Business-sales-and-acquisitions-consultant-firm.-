from calendar import Calendar, month_name
from datetime import date, timedelta

from flask import abort, flash, g, redirect, request, url_for

from app.controllers.base_controller import BaseController
from app.models import Consultant, Meeting, Notification, Payment, User
from app.models.utils.clock import nepal_now
from app.models.utils.validators import Validator


class CalendarController(BaseController):
    """Meetings: plan, invite, answer, move and cancel. The rules come from Sahil's calendar module."""

    WEEKS = Calendar(firstweekday=6)  # the week starts on Sunday in Nepal
    VIEWS = {"month": "Month", "week": "Week", "day": "Day"}

    # ---------- looking ----------
    def index(self):
        today = nepal_now().date()
        try:
            day = date.fromisoformat(request.args.get("date", ""))
        except ValueError:
            day = today
        if not 2000 <= day.year <= 2100:
            day = today
        view = request.args.get("view") if request.args.get("view") in self.VIEWS else "month"
        days, before, after = self._range(view, day)
        meetings = Meeting.between(g.user.id, days[0], days[-1])
        by_day = {one: [m for m in meetings if m.start_at.date() <= one and m.end_at > self._midnight(one)] for one in days}
        return self._render("calendar/index.html", view=view, views=self.VIEWS, day=day, today=today, days=days,
                            by_day=by_day, meetings=meetings, before=before, after=after, month=month_name[day.month])

    @staticmethod
    def _midnight(day):
        return nepal_now().replace(year=day.year, month=day.month, day=day.day, hour=0, minute=0, second=0)

    def _range(self, view, day):
        """(the days to show, a day in the page before, a day in the page after)"""
        if view == "month":
            first = day.replace(day=1)
            return (list(self.WEEKS.itermonthdates(day.year, day.month)), first - timedelta(days=1),
                    (first + timedelta(days=32)).replace(day=1))
        length = 7 if view == "week" else 1
        first = day - timedelta(days=(day.weekday() + 1) % 7) if view == "week" else day
        return [first + timedelta(days=n) for n in range(length)], day - timedelta(days=length), day + timedelta(days=length)

    # ---------- planning ----------
    @staticmethod
    def _contacts():
        """Who can be picked from the list, and the consultant whose page the person came from."""
        contacts, number = Meeting.contacts(g.user.id), request.values.get("consultant", "")
        consultant = Consultant.find_public(int(number)) if number.isdecimal() and len(number) < 10 else None
        if consultant and consultant.id != g.user.id:
            contacts[consultant.id] = consultant.full_name
            return contacts, consultant.id
        return contacts, None

    def _form(self, form, errors, status=200):
        contacts, consultant = self._contacts()
        if consultant and request.method == "GET":
            form["people"].add(consultant)
        return self._render("calendar/new.html", form=form, errors=errors, contacts=contacts, consultant=consultant,
                            lengths=Meeting.LENGTHS, reminders=Meeting.REMINDERS), status

    def new(self):
        start = (nepal_now() + timedelta(days=1)).replace(hour=11, minute=0)
        return self._form({"start": start.isoformat(timespec="minutes"), "minutes": 60, "remind": 60, "people": set()}, {})

    def create(self):
        self._verify_csrf()
        form = request.form.to_dict()
        start, errors = Validator.meeting(form, Meeting.LENGTHS, Meeting.REMINDERS, nepal_now())
        contacts, _ = self._contacts()
        people = {int(value) for value in request.form.getlist("people") if value.isdecimal()} & contacts.keys()
        form["people"] = set(people)
        for email in {part.strip() for part in form.get("emails", "").split(",") if part.strip()}:
            user = User.find_by_email(email)
            if user is None or not user.is_active:
                errors["emails"] = "One of these addresses has no account here."
            elif user.id != g.user.id:
                people.add(user.id)
        if len(people) > Meeting.MAX_PEOPLE:
            errors["emails"] = "You can invite up to 10 people."
        if errors:
            return self._form(form, errors, 400)
        meeting = Meeting.plan(g.user.id, form["title"].strip(), form.get("place", "").strip(),
                               form.get("notes", "").strip(), start, int(form["minutes"]), int(form["remind"]), people)
        self._tell(meeting, people, "You are invited to a meeting")
        flash("The meeting is in your calendar.", "success")
        return redirect(url_for("calendar.show", meeting_id=meeting.id))

    # ---------- one meeting ----------
    @staticmethod
    def _load(meeting_id, owner_only=False):
        meeting = Meeting.find_for(meeting_id, g.user.id)
        if meeting is None:
            abort(404)
        if owner_only and meeting.owner_id != g.user.id:
            abort(403)
        return meeting

    @staticmethod
    def _tell(meeting, people, message):
        for user_id in people:
            Notification.send(user_id, "meeting", message, url_for("calendar.show", meeting_id=meeting.id),
                              f"{meeting.title}, {meeting.start_at:%d %b %Y %H:%M}")

    def _show(self, meeting, form, errors, status=200):
        is_owner = meeting.owner_id == g.user.id
        bills = [(bill, Payment.paid_for(bill)) for bill in Payment.meeting_bills(meeting)] if is_owner else []
        return self._render("calendar/show.html", meeting=meeting, people=meeting.people(), form=form, errors=errors,
                            lengths=Meeting.LENGTHS, is_owner=is_owner, bills=bills), status

    def show(self, meeting_id):
        meeting = self._load(meeting_id)
        return self._show(meeting, {"start": meeting.start_at.isoformat(timespec="minutes"), "minutes": meeting.minutes}, {})

    def _still_on(self, meeting):
        if meeting.is_cancelled or meeting.is_over:
            abort(400, "This meeting is over or was cancelled.")

    def answer(self, meeting_id):
        self._verify_csrf()
        meeting = self._load(meeting_id)
        self._still_on(meeting)
        answer = request.form.get("answer")
        if answer not in ("yes", "no") or meeting.owner_id == g.user.id:
            abort(400, "Choose yes or no.")
        meeting.answer_as(g.user.id, answer)
        Notification.send(meeting.owner_id, "meeting", "Somebody is coming to your meeting" if answer == "yes"
                          else "Somebody cannot come to your meeting", url_for("calendar.show", meeting_id=meeting.id),
                          f"{g.user.full_name}: {meeting.title}")
        flash("Your answer was sent.", "success")
        return redirect(url_for("calendar.show", meeting_id=meeting.id))

    def move(self, meeting_id):
        self._verify_csrf()
        meeting = self._load(meeting_id, owner_only=True)
        self._still_on(meeting)
        form = request.form.to_dict()
        start, errors = Validator.meeting_time(form, Meeting.LENGTHS, nepal_now())
        if errors:
            return self._show(meeting, form, errors, 400)
        meeting.move(start, int(form["minutes"]))
        meeting = self._load(meeting_id)
        self._tell(meeting, meeting.others(g.user.id), "A meeting has a new time")
        flash("The meeting was moved, and everybody was asked again.", "success")
        return redirect(url_for("calendar.show", meeting_id=meeting.id))

    def cancel(self, meeting_id):
        self._verify_csrf()
        meeting = self._load(meeting_id, owner_only=True)
        self._still_on(meeting)
        meeting.cancel()
        self._tell(meeting, meeting.others(g.user.id), "A meeting was cancelled")
        flash("The meeting was cancelled.", "success")
        return redirect(url_for("calendar.show", meeting_id=meeting.id))
