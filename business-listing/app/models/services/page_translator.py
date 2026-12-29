import html
import json
import re
from functools import cached_property
from pathlib import Path


class PageTranslator:
    """Puts the app's English pages into Nepali.

    The English sentence is the key in static/lang/ne.json, so the templates stay readable and a sentence without a
    translation is simply shown in English. In a key, # stands for a number, an amount or a date;
    "@units" holds the words inside those.
    static/JS/nepali.js follows the same rules for text that JavaScript writes. Text inside translate="no" was
    written by people and stays as it is.
    """

    FILE = Path(__file__).resolve().parents[2] / "static" / "lang" / "ne.json"
    MONTHS = "Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec"
    VALUE = re.compile(r"\d{1,2} (?:%s)\b(?: \d{4})?|(?:%s) \d{4}|(?:Rs )?\d+(?:[.,:]\d+)*(?: (?:L|Cr)\b)?"
                       % (MONTHS, MONTHS))
    UNIT = re.compile(r"[A-Za-z]+")
    PIECE = re.compile(r"(<!--.*?-->|<(script|style|textarea)\b.*?</\2>|<[^>]*>)", re.S)
    ATTRIBUTE = re.compile(r'(\s(?:placeholder|title|aria-label|alt|data-confirm|data-label)=")([^"]+)(")')
    PARTS = re.compile(r"( \| Bizznalatics$|^· | \((?=[^()]*\)$)|(?<=[^()])\)$)")
    VOID = {"input", "img", "br", "hr", "meta", "link", "source", "path", "circle", "rect", "line"}

    @cached_property
    def words(self):
        return json.loads(self.FILE.read_text(encoding="utf-8"))

    def text(self, english):
        """One sentence. Returns it unchanged when there is no translation."""
        key = " ".join(english.split())
        if not key:
            return english
        values = self.VALUE.findall(key)
        pattern = self.VALUE.sub("#", key)
        nepali = self.words.get(key) or self.words.get(pattern) or (None if re.search("[A-Za-z]", pattern) else pattern)
        if not isinstance(nepali, str):
            return self.__in_parts(english)
        for value in values:
            nepali = nepali.replace("#", self.UNIT.sub(lambda m: self.words["@units"].get(m[0], m[0]), value), 1)
        before, after = re.match(r"\s*", english)[0], re.search(r"\s*$", english)[0]
        return before + nepali + after

    def __in_parts(self, english):
        """A name we keep, with words of ours around it: "Desk Phone (5 left)" or "Payments | Bizznalatics"."""
        parts = self.PARTS.split(english)
        if len(parts) == 1:
            return english
        return "".join(part if i % 2 else self.text(part) for i, part in enumerate(parts))

    def __escaped(self, english):
        return html.escape(self.text(html.unescape(english)))

    def page(self, source):
        """A whole HTML page: the text between the tags and the attributes that people can read."""
        out, last, skip, depth = [], 0, None, 0
        for piece in self.PIECE.finditer(source):
            words = source[last:piece.start()]
            out.append(words if skip or not words.strip() else self.__escaped(words))
            tag, last = piece[0], piece.end()
            name = re.match(r"</?([a-zA-Z0-9]+)", tag)
            name = name and name[1].lower()
            if skip:
                if name == skip:
                    depth += -1 if tag.startswith("</") else 1
                    skip = skip if depth else None
            elif name and 'translate="no"' in tag and name not in self.VOID and not piece[2]:
                skip, depth = name, 1
            elif name and piece[2] not in ("script", "style"):
                start = tag.index(">")  # what somebody typed into a textarea stays
                tag = self.ATTRIBUTE.sub(lambda m: m[1] + self.__escaped(m[2]) + m[3], tag[:start]) + tag[start:]
            out.append(tag)
        return "".join(out) + source[last:]
