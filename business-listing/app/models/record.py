from app.models.base_model import BaseModel


class Record(BaseModel):
    """A model whose fields are simply the columns of its row, read as attributes and never written directly."""

    def __init__(self, row):
        super().__init__(row["id"])
        self.__row = dict(row)

    def __getattr__(self, name):
        # Only called when the object has no such attribute. Private names are never columns.
        if name.startswith("_") or name not in self.__row:
            raise AttributeError(f"{type(self).__name__} has no {name}")
        return self.__row[name]

    @classmethod
    def from_row(cls, row):
        return cls(row)

    def to_dict(self):
        return dict(self.__row)

    @classmethod
    def _all(cls, sql, params=()):
        return [cls.from_row(row) for row in cls._db().fetch_all(sql, params)]

    @classmethod
    def _one(cls, sql, params=()):
        row = cls._db().fetch_one(sql, params)
        return cls.from_row(row) if row else None
