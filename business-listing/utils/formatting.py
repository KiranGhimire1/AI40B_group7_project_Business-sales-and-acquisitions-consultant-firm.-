import re


class Money:
    """Formats Nepali rupees for display: Rs 42.6 L, Rs 1.9 Cr, Rs 42,60,000."""

    LAKH = 100_000
    CRORE = 10_000_000

    @classmethod
    def short(cls, value):
        """Short form for cards and charts. L is lakh, Cr is crore."""
        if value is None:
            return "-"
        value = float(value)
        amount = abs(value)
        if amount < cls.LAKH:
            return cls.full(value)
        # 99.95 lakh and above would round to "100.0 L", so show it in crore
        if amount >= 99.95 * cls.LAKH:
            text = f"{amount / cls.CRORE:.1f}".removesuffix(".0") + " Cr"
        else:
            text = f"{amount / cls.LAKH:.1f}".removesuffix(".0") + " L"
        return f"{'-' if value < 0 else ''}Rs {text}"

    @staticmethod
    def spoken(text):
        """The amounts in a sentence as they are said: 'Rs 99.3 L' becomes '99.3 lakh rupees'."""
        return re.sub(r"Rs ([\d,.]*\d)(?: (L|Cr)\b)?",
                      lambda m: m[1] + {"L": " lakh", "Cr": " crore", None: ""}[m[2]] + " rupees", text)

    @staticmethod
    def full(value):
        """Every digit, with lakh and crore commas."""
        if value is None:
            return "-"
        amount = round(float(value))
        digits = str(abs(amount))
        head, groups = digits[:-3], [digits[-3:]]
        while head:  # after the last three digits, commas come every two
            groups.insert(0, head[-2:])
            head = head[:-2]
        return f"{'-' if amount < 0 else ''}Rs {','.join(groups)}"
