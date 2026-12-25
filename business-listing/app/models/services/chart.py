from datetime import timedelta


class Chart:
    """What to draw under an answer. The browser draws it (static/JS/charts.js); this only holds the figures."""

    def __init__(self, kind, title, keep_facts=False, **figures):
        self.__kind = kind
        self.__title = title
        self.__keep_facts = keep_facts
        self.__figures = figures

    def to_dict(self, show=str):
        """show() turns each label into the language of the answer."""
        figures = dict(self.__figures)
        if "items" in figures:
            figures["items"] = [{**i, "label": show(i["label"]), "text": show(i["text"])} for i in figures["items"]]
        if "lines" in figures:
            figures["lines"] = [[key, show(name)] for key, name in figures["lines"]]
        return {"kind": self.__kind, "title": show(self.__title), **figures}

    def without_repeats(self, facts):
        """The facts that the chart does not already show."""
        if self.__keep_facts:
            return facts
        shown = {item["label"] for item in self.__figures.get("items", ())}
        return [fact for fact in facts if fact[0] not in shown]

    # ---------- the kinds ----------
    @classmethod
    def bars(cls, title, rows, keep_facts=False):
        """rows are (label, number, text)."""
        items = [{"label": label, "value": value, "text": text} for label, value, text in rows]
        return cls("bars", title, keep_facts, items=items) if any(i["value"] for i in items) else None

    @classmethod
    def dials(cls, title, rows):
        """rows are (label, text, how much of the circle is filled from 0 to 100)."""
        return cls("dials", title, items=[{"label": label, "text": text, "fill": min(fill, 100)} for label, text, fill in rows])

    @classmethod
    def sales(cls, report, only):
        """Revenue and profit over the period of the report."""
        points = report.timeline_of(only)
        if len(points) < 2 or not any(p["revenue"] for p in points):
            return None
        return cls("line", "Sales over time", points=points,
                   lines=[["revenue", "Revenue"], ["profit", "Profit before adverts"]])

    @classmethod
    def forecast(cls, last_day, past, weeks):
        """The last weeks as they were, then the predicted ones with their likely range."""
        points = []
        for i, week in enumerate([{"revenue": value} for value in past] + weeks):
            end = last_day + timedelta(days=7 * (i - len(past) + 1))
            point = {"from": (end - timedelta(days=6)).isoformat(), "to": end.isoformat()}
            if i < len(past):
                points.append({**point, "revenue": week["revenue"]})
            else:
                points.append({**point, "revenue": week["middle"], "low": week["low"], "high": week["high"], "forecast": True})
        return cls("line", "Sales each week, and what comes next", points=points, lines=[["revenue", "Sales"]])
