from app.models.record import Record


class Consultant(Record):
    """The public profile of a consultant, with the average of the reviews."""

    TABLE = "consultant_profiles"
    SKILLS = {"sale": "Selling a business", "valuation": "Valuation", "tax": "Tax and VAT", "legal": "Legal",
              "diligence": "Due diligence", "finance": "Loans and finance"}
    # Hidden reviews count for nothing. The id is the id of the user.
    SELECT = ("SELECT c.*, u.id, u.full_name, u.company, "
              "(SELECT AVG(stars) FROM consultant_reviews r WHERE r.consultant_id = u.id AND r.is_hidden = 0) AS stars, "
              "(SELECT COUNT(*) FROM consultant_reviews r WHERE r.consultant_id = u.id AND r.is_hidden = 0) AS reviews "
              "FROM consultant_profiles c JOIN users u ON u.id = c.user_id ")
    PUBLIC = "c.is_visible = 1 AND u.is_active = 1 AND u.role = 'consultant'"

    @property
    def skill_keys(self):
        return set(self.skills if isinstance(self.skills, (set, frozenset)) else filter(None, self.skills.split(",")))

    @property
    def skill_labels(self):
        return [label for key, label in self.SKILLS.items() if key in self.skill_keys]

    @property
    def initials(self):
        return "".join(part[0] for part in self.full_name.split()[:2]).upper()

    @classmethod
    def directory(cls, skill=""):
        """Best reviewed first."""
        where, params = (" AND FIND_IN_SET(%s, c.skills)", (skill,)) if skill in cls.SKILLS else ("", ())
        return cls._all(cls.SELECT + f"WHERE {cls.PUBLIC}{where} ORDER BY stars DESC, reviews DESC, u.full_name", params)

    @classmethod
    def find_public(cls, user_id):
        return cls._one(cls.SELECT + f"WHERE u.id = %s AND {cls.PUBLIC}", (user_id,))

    @classmethod
    def own(cls, user_id):
        """Also when it is hidden."""
        return cls._one(cls.SELECT + "WHERE u.id = %s", (user_id,))

    @classmethod
    def save(cls, user_id, skills, data):
        cls._db().execute(
            "INSERT INTO consultant_profiles (user_id, headline, about, skills, location, languages, years, rate, is_visible) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) AS new ON DUPLICATE KEY UPDATE headline=new.headline, "
            "about=new.about, skills=new.skills, location=new.location, languages=new.languages, years=new.years, "
            "rate=new.rate, is_visible=new.is_visible",
            (user_id, data["headline"].strip(), data["about"].strip(), ",".join(sorted(skills)), data["location"].strip(),
             data.get("languages", "").strip(), int(data["years"]), float(data["rate"].replace(",", "")),
             data.get("is_visible") == "1"))
