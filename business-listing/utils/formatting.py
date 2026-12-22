class Money:
    """Formats amounts for display: $4.2M, $850K, $1,250,000."""

    @staticmethod
    def short(value):
        if value is None:
            return "-"
        value = float(value)
        sign = "-" if value < 0 else ""
        value = abs(value)
        if value >= 1_000_000_000:
            text = f"{value / 1_000_000_000:.1f}B"
        elif value >= 1_000_000:
            text = f"{value / 1_000_000:.1f}M"
        elif value >= 1_000:
            text = f"{value / 1_000:.0f}K"
        else:
            text = f"{value:.0f}"
        return f"{sign}${text.replace('.0M', 'M').replace('.0B', 'B')}"

    @staticmethod
    def full(value):
        if value is None:
            return "-"
        return f"${float(value):,.0f}"


class Rupees:
    """Formats Nepali rupees with lakh and crore commas: Rs 42,60,000."""

    @staticmethod
    def full(value):
        if value is None:
            return "-"
        amount = round(float(value))
        digits = str(abs(amount))
        head, groups = digits[:-3], [digits[-3:]]
        while head:  # after the first three digits, commas come every two
            groups.insert(0, head[-2:])
            head = head[:-2]
        return f"{'-' if amount < 0 else ''}Rs {','.join(groups)}"
