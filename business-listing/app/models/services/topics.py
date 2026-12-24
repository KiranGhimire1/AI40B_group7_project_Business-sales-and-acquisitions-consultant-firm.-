"""The kinds of question the assistant can answer. Every figure comes from SalesReport, so an answer always
matches the dashboard and is never made up."""
from abc import ABC, abstractmethod
from datetime import date

from app.models import Sale
from app.models.services.chart import Chart
from app.models.services.question import Question
from app.models.services.stock_advisor import StockAdvisor, best_forecaster
from app.models.utils.formatting import Money


class Topic(ABC):
    """One kind of question. `words` says how strongly each word or phrase points to this topic."""

    words = {}
    next_questions = ()
    any_part = False       # can it answer about one product, channel or payment method?
    right_now = False      # is it about today's stock, whatever period was asked for?

    @classmethod
    def name(cls):
        """The name of this topic in the training questions: "Profit" for ProfitTopic."""
        return cls.__name__.removesuffix("Topic")

    def score(self, question):
        return sum(weight for phrase, weight in self.words.items() if f" {phrase} " in question.text)

    @abstractmethod
    def answer(self, question, report):
        """Returns (sentence, [(label, value), ...])."""

    def chart(self, question, report):
        """The Chart that shows this answer best, or None."""
        return None

    @staticmethod
    def _change(value):
        if value is None:
            return ""
        if abs(value) < 0.5:
            return " That is about the same as the period before."
        return f" That is {'up' if value > 0 else 'down'} {abs(value):g}% on the period before."


class ProfitTopic(Topic):
    any_part = True
    words = {"profit": 5, "profits": 5, "profitable": 5, "earn": 4, "earned": 4, "earning": 4, "earnings": 4,
             "margin": 5, "margins": 5, "net": 2, "make": 1, "made": 1, "making": 1, "money": 1, "loss": 4, "losing money": 4, "lose money": 4, "lost money": 4,
             "did i make": 2, "nafa": 5, "naafa": 5, "munafa": 5}
    next_questions = ("What did I spend?", "Which payment method earns the most?", "What are my profits this year?")

    def answer(self, question, report):
        only = question.filters
        total = report.total(**only)
        if only:
            text = (f"{report.period_name} you made {Money.short(total['profit'])} profit on sales{question.about}. "
                    f"The sales came to {Money.short(total['revenue'])}, and the cost of the goods is already taken off.")
            if set(only.get("channels", ())) & set(Sale.AD_CHANNELS) and len(only) == 1:
                spend = sum(p["spend"] for p in report.ad_platforms if p["key"] in only["channels"])
                text += f" You spent {Money.short(spend)} on those adverts, so {Money.short(total['profit'] - spend)} is left."
            return text + self._change(report.change("profit", **only)), [
                ("Profit before adverts" if "channels" in only else "Profit", Money.short(total["profit"])),
                ("Sales", Money.short(total["revenue"])), ("Units sold", f"{total['units']:,}")]
        profit = report.profit
        word = "profit" if profit >= 0 else "loss"
        margin = profit / total["revenue"] * 100 if total["revenue"] else 0
        return (f"{report.period_name} you made a {word} of {Money.short(abs(profit))}.{self._change(report.profit_change)} "
                "Rent, wages and other running costs are not taken off, because they are not recorded here."), [
            ("Sales", Money.short(total["revenue"])), ("Cost of goods", Money.short(report.cost_of_goods)),
            ("Adverts", Money.short(report.ads["spend"])), ("Profit", Money.short(profit)),
            ("Profit margin", f"{margin:.1f}%")]

    def chart(self, question, report):
        return Chart.sales(report, question.filters)


class RevenueTopic(Topic):
    any_part = True
    words = {"revenue": 5, "revenues": 5, "sales": 3, "sale": 3, "turnover": 5, "income": 4, "received": 3,
             "receive": 3, "collected": 3, "money": 2, "made": 1, "make": 1, "come": 1, "came": 1, "bikri": 5, "how much from": 5, "much came from": 5}
    next_questions = ("What are my profits?", "Where do my sales come from?", "How did customers pay?")

    def answer(self, question, report):
        only = question.filters
        total, whole = report.total(**only), report.total()["revenue"]
        text = (f"{report.period_name} you took {Money.short(total['revenue'])} in sales{question.about}."
                + self._change(report.change("revenue", **only)))
        facts = [("Revenue", Money.short(total["revenue"])), ("Units sold", f"{total['units']:,}"),
                 ("Profit on these goods", Money.short(total["profit"]))]
        if only and whole:
            facts.append(("Share of all sales", f"{total['revenue'] / whole * 100:.0f}%"))
        return text, facts

    def chart(self, question, report):
        return Chart.sales(report, question.filters)


class UnitsTopic(Topic):
    any_part = True
    words = {"how many": 2, "units": 4, "sold": 4, "quantity": 3, "sell": 2}
    next_questions = ("Which products sell the most?", "How much stock is left?")

    def answer(self, question, report):
        only = question.filters
        total = report.total(**only)
        text = f"{report.period_name} you sold {total['units']:,} units{question.about}." + self._change(
            report.change("units", **only))
        facts = [("Units sold", f"{total['units']:,}"), ("Revenue", Money.short(total["revenue"]))]
        facts += [("Left in stock" if len(question.products) == 1 else f"{p.name} left", f"{p.stock:,}")
                  for p in question.products]
        return text, facts

    def chart(self, question, report):
        wanted = {p.id for p in question.products}
        rows = [r for r in report.product_sales if not wanted or r["product"].id in wanted]
        return Chart.bars("Units sold", [(r["product"].name, r["units"], f"{r['units']:,}") for r in rows[:6]])


class CostTopic(Topic):
    words = {"spend": 4, "spent": 4, "cost": 4, "costs": 4, "expense": 5, "expenses": 5, "kharcha": 5}
    next_questions = ("Are my ads working?", "What are my profits?")

    def answer(self, question, report):
        goods, ads = report.cost_of_goods, report.ads["spend"]
        if question.filters.get("channels") and set(question.filters["channels"]) & set(Sale.AD_CHANNELS):
            return (f"{report.period_name} you spent {Money.short(ads)} on adverts.",
                    [(p["name"], Money.short(p["spend"])) for p in report.ad_platforms])
        return (f"{report.period_name} you spent {Money.short(goods + ads)}: {Money.short(goods)} on the goods you "
                f"sold and {Money.short(ads)} on adverts. Rent and wages are not recorded here."), [
            ("Cost of goods", Money.short(goods)), ("Adverts", Money.short(ads))]

    def chart(self, question, report):
        rows = [("Cost of goods", report.cost_of_goods)] if not question.filters.get("channels") else []
        rows += [(p["name"], p["spend"]) for p in report.ad_platforms]
        return Chart.bars("Money spent", [(name, value, Money.short(value)) for name, value in rows])


class PaymentsTopic(Topic):
    words = {"payment": 4, "payments": 4, "pay": 4, "paid": 3, "wallet": 4, "wallets": 4, "method": 2, "methods": 2}
    next_questions = ("How much came from eSewa?", "How much cash did I receive?")

    def answer(self, question, report):
        if question.filters.get("payment"):
            return RevenueTopic().answer(question, report)
        rows = report.payments
        if not rows:
            return "There are no payments in this period.", []
        return (f"{report.period_name} most of your money came by {rows[0]['name']}: {Money.short(rows[0]['revenue'])}, "
                f"which is {rows[0]['share']:.0f}% of sales. It also earned the most profit there, "
                f"{Money.short(rows[0]['profit'])}." if rows[0]["profit"] == max(r["profit"] for r in rows) else
                f"{report.period_name} most of your money came by {rows[0]['name']}: "
                f"{Money.short(rows[0]['revenue'])}, which is {rows[0]['share']:.0f}% of sales."), [
            (r["name"], f"{Money.short(r['revenue'])}, profit {Money.short(r['profit'])}") for r in rows]

    def chart(self, question, report):
        return Chart.bars("Sales by payment method", [(r["name"], r["revenue"], f"{Money.short(r['revenue'])} ({r['share']:.0f}%)")
                                 for r in report.payments])


class ChannelsTopic(Topic):
    words = {"channel": 5, "channels": 5, "source": 4, "sources": 4, "where": 4, "come from": 3, "coming from": 3}
    next_questions = ("How much came from emails?", "Are my ads working?")

    def answer(self, question, report):
        rows = report.channels
        if not rows:
            return "There are no sales in this period.", []
        return (f"{report.period_name} your biggest source of sales was {rows[0]['name']}, "
                f"with {Money.short(rows[0]['revenue'])} or {rows[0]['share']:.0f}% of the total."), [
            (r["name"], f"{Money.short(r['revenue'])} ({r['share']:.0f}%)") for r in rows]

    def chart(self, question, report):
        return Chart.bars("Sales by source", [(r["name"], r["revenue"], f"{Money.short(r['revenue'])} ({r['share']:.0f}%)")
                                 for r in report.channels])


class AdsTopic(Topic):
    words = {"roas": 8, "ad": 3, "ads": 3, "advert": 3, "adverts": 3, "advertising": 3, "advertisement": 3,
             "marketing": 3, "facebook": 2, "google": 2, "tiktok": 2, "platform": 5, "platforms": 5, "campaign": 2, "campaigns": 2, "working": 2,
             "success": 2, "successful": 2, "return": 2}
    next_questions = ("What did I spend on ads?", "Which products are losing money?", "How much came from Facebook?")

    def answer(self, question, report):
        ads, rows = report.ads, report.ad_platforms
        if not rows:
            return "No advert spending is recorded for this period.", []
        text = (f"{report.period_name} every rupee you put into adverts brought back Rs {ads['roas']:g} in sales. "
                f"After paying for the goods, {ads['weeks_won']} of {ads['weeks']} ad weeks made money.")
        if len(rows) > 1:
            text += f" {rows[0]['name']} did best and {rows[-1]['name']} did worst."
        return text, [("Spent", Money.short(ads["spend"])), ("Sales from adverts", Money.short(ads["revenue"])),
                      ("Left after goods and adverts", Money.short(ads["profit"]))] + [
            (p["name"], f"{p['roas']:g}x, {Money.short(p['profit'])} left") for p in rows]

    def chart(self, question, report):
        return Chart.bars("Sales for each rupee of adverts", [
            (p["name"], p["roas"], f"Rs {p['roas']:g}") for p in report.ad_platforms])


class EmailTopic(Topic):
    words = {"email": 3, "emails": 3, "newsletter": 4, "deliverability": 7, "delivery": 3, "delivered": 4, "open": 2,
             "opened": 3, "open rate": 5, "bounce": 5, "bounced": 5, "spam": 4, "inbox": 4}
    next_questions = ("How much revenue came from emails?", "Are my ads working?")

    def answer(self, question, report):
        emails = report.emails
        if not emails["sent"]:
            return "No emails are recorded for this period.", []
        rate = emails["delivery_rate"]
        view = "That is healthy." if rate >= 95 else "Aim for 95% or more. Remove addresses that keep failing."
        return (f"{report.period_name} {rate:g}% of your emails arrived. {view} "
                f"{emails['open_rate']:g}% of those were opened."), [
            ("Sent", f"{emails['sent']:,}"), ("Arrived", f"{emails['delivered']:,}"),
            ("Opened", f"{emails['opened']:,}"), ("Clicked", f"{emails['clicked']:,}"),
            ("Sales from emails", Money.short(report.total(channels=("email",))["revenue"]))]

    def chart(self, question, report):
        emails = report.emails
        return Chart.dials("Emails", [(name, f"{emails[key]:g}%", emails[key]) for name, key in (
            ("Arrived", "delivery_rate"), ("Opened", "open_rate"), ("Clicked", "click_rate"))]) if emails["sent"] else None


class ReviewsTopic(Topic):
    words = {"review": 6, "reviews": 6, "rating": 6, "ratings": 6, "stars": 5, "feedback": 5, "customers say": 5,
             "customers think": 5, "complaints": 5}
    next_questions = ("What are my profits?", "How much did the store sell?")

    def answer(self, question, report):
        reviews = report.reviews
        if not reviews["count"]:
            return "There are no store reviews in this period.", []
        latest = reviews["latest"][0]
        text = f"{report.period_name} customers gave your store {reviews['average']:g} out of 5, from {reviews['count']} reviews."
        if latest.comment:
            text += f" The newest one says: “{latest.comment}”"
        return text, [(f"{stars} star{'s' if stars > 1 else ''}", str(count)) for stars, count in reviews["stars"]]

    def chart(self, question, report):
        return Chart.bars("Store reviews", [(f"{n} star{'s' if n > 1 else ''}", count, str(count))
                                            for n, count in report.reviews["stars"]]) if report.reviews["count"] else None


class StockTopic(Topic):
    right_now = True
    words = {"stock": 4, "inventory": 5, "left": 4, "remaining": 4, "remain": 3, "available": 3, "have": 1}
    next_questions = ("What should I restock?", "Which stock should I reduce?")

    def answer(self, question, report):
        if len(question.products) == 1:
            product = question.products[0]
            item = next(a for a in StockAdvisor([product], report.weekly_units()).advice())
            lasts = (f"At the current pace that lasts about {item['lasts_days']} days." if item["lasts_days"] is not None
                     else "It has not been selling lately.")
            return (f"You have {product.stock:,} units of {product.name} left. {lasts}"), [
                ("Left", f"{product.stock:,}"), ("Selling per day", f"{item['per_day']:.1f}"),
                ("Supplier takes", f"{product.lead_days} days")]
        rows = sorted(question.products or report.products, key=lambda p: p.stock)
        return (f"You have {sum(p.stock for p in rows):,} units left across {len(rows)} products. "
                f"They cost you {Money.short(sum(p.stock_value for p in rows))} to buy."), [(p.name, f"{p.stock:,} left") for p in rows]

    def chart(self, question, report):
        rows = sorted(question.products or report.products, key=lambda p: -p.stock)
        return Chart.bars("Units left", [(p.name, p.stock, f"{p.stock:,}") for p in rows]) if len(rows) > 1 else None


class BestSellersTopic(Topic):
    words = {"best": 4, "top": 5, "most": 3, "popular": 5, "best selling": 5, "selling more": 5, "bestseller": 7,
             "bestsellers": 7, "which product": 4, "which products": 4, "most profit": 5, "product": 1, "products": 1, "sell": 1, "selling": 1, "highest": 3}
    next_questions = ("Which products sell the least?", "What should I restock?")

    def answer(self, question, report):
        rows = report.product_sales[:5]
        if not rows:
            return "Add your products first, then I can rank them.", []
        earner = max(report.product_sales, key=lambda r: r["profit"])
        return (f"{report.period_name} {rows[0]['product'].name} sold the most, {rows[0]['units']:,} units. "
                f"{earner['product'].name} earned the most profit, {Money.short(earner['profit'])}."), [
            (r["product"].name, f"{r['units']:,} sold, {Money.short(r['revenue'])}") for r in rows]

    def chart(self, question, report):
        return Chart.bars("Selling most", [(r["product"].name, r["units"], f"{r['units']:,} sold")
                                           for r in report.product_sales[:5]])


class ProductProfitTopic(Topic):
    """Which products make or lose money, for all sales or only those from adverts."""
    any_part = True
    PRODUCT = {"product", "products", "item", "items"}
    MONEY = {"profit", "profits", "loss", "losses", "lose", "losing", "lost", "margin", "profitable"}
    words = {"each product": 7, "every product": 7, "per product": 9, "by product": 9, "specific product": 7, "specific products": 7,
             "losing money": 4, "lose money": 4, "lost money": 4, "loss": 1}
    next_questions = ("Are my ads working?", "Which products sell the most?", "How can I make more profit?")

    def score(self, question):
        points = super().score(question)
        adverts = bool(set(question.filters.get("channels", ())) & set(Sale.AD_CHANNELS))
        about_money = bool(self.MONEY & question.words)
        if (self.PRODUCT & question.words or question.products) and about_money and (adverts or not {"profit", "profits"} & question.words):
            points += 14  # "which products lose money", "profit on printers from ads"
        return points if self.PRODUCT & question.words or question.products else 0

    @staticmethod
    def rows(question, report):
        wanted = {p.id for p in question.products}
        return [r for r in report.product_profits(question.filters.get("channels")) if not wanted or r["product"].id in wanted]

    def answer(self, question, report):
        rows = self.rows(question, report)
        channels = question.filters.get("channels", ())
        source = f" from {Question.CHANNEL_TEXT[channels[0]]}" if len(channels) == 1 else " from adverts" if channels else ""
        if not rows:
            return f"{report.period_name} there were no sales{source} to work this out from.", []
        losses, worst, best = [r for r in rows if r["profit"] < 0], rows[0], rows[-1]
        if losses:
            loss = f"{worst['product'].name} lost {Money.short(-worst['profit'])} on sales{source}"
            text = (f"{report.period_name} {loss}." + (" The other products made money." if len(rows) > 1 else "") if len(losses) == 1 else
                    f"{report.period_name} {len(losses)} products lost money. {loss}, the most of all.")
        elif len(rows) == 1:
            text = f"{report.period_name} {worst['product'].name} made {Money.short(worst['profit'])} on sales{source}, so there was no loss."
        else:
            text = (f"{report.period_name} no product lost money on sales{source}. {worst['product'].name} made the least, "
                    f"{Money.short(worst['profit'])}, and {best['product'].name} the most, {Money.short(best['profit'])}.")
        if any(r["adverts"] for r in rows):
            text += (" The goods and the adverts are taken off. Advert costs are recorded for each platform, not for each product, "
                     "so I shared them out by sales. Treat this as an estimate.")
        else:
            text += " The cost of the goods is taken off."
        return text, [(r["product"].name, Money.short(r["profit"])) for r in rows] if len(rows) > 1 else [
            ("Sales", Money.short(worst["revenue"])), ("Adverts", Money.short(worst["adverts"])), ("Profit", Money.short(worst["profit"]))]

    def chart(self, question, report):
        rows = self.rows(question, report)
        return Chart.bars("Profit for each product", [(r["product"].name, r["profit"], Money.short(r["profit"])) for r in rows]) if len(rows) > 1 else None


class SlowSellersTopic(Topic):
    words = {"worst": 5, "slow": 5, "slowest": 6, "least": 5, "selling less": 6, "less": 3, "lowest": 4, "poor": 3,
             "not selling": 6, "which product": 4, "which products": 4, "product": 1, "products": 1, "sell": 1, "selling": 1}
    next_questions = ("Which stock should I reduce?", "Which products sell the most?")

    def answer(self, question, report):
        rows = report.product_sales[::-1][:5]
        if not rows:
            return "Add your products first, then I can rank them.", []
        return (f"{report.period_name} {rows[0]['product'].name} sold the least, {rows[0]['units']:,} units, "
                f"and you still have {rows[0]['product'].stock:,} of them."), [
            (r["product"].name, f"{r['units']:,} sold, {r['product'].stock:,} left") for r in rows]

    def chart(self, question, report):
        return Chart.bars("Selling least", [(r["product"].name, r["units"], f"{r['units']:,} sold")
                                            for r in report.product_sales[::-1][:5]])


class RestockTopic(Topic):
    right_now = True
    words = {"restock": 8, "reorder": 8, "refill": 7, "order": 4, "buy": 4, "increase": 5, "more stock": 5,
             "run out": 7, "running out": 7, "running low": 7, "low": 2, "stock up": 6, "stock more": 6, "buy more": 4, "should": 1, "stock": 1}
    next_questions = ("Which stock should I reduce?", "Which products sell the most?")

    def answer(self, question, report):
        products = question.products or report.products
        rows = StockAdvisor(products, report.weekly_units()).only("increase")
        if not rows:
            return f"You do not need to order {question.product_names or 'anything'} right now. There is enough until a new delivery could arrive.", []
        first = rows[0]
        return (f"Order {first['quantity']:,} of {first['product'].name} first. You have {first['product'].stock:,} left, "
                f"which lasts about {first['lasts_days']} days, and the supplier takes {first['product'].lead_days}. "
                f"Waiting could cost about {Money.short(first['amount'])} of profit in the next month."), [
            (a["product"].name, f"order {a['quantity']:,} ({Money.short(a['order_cost'])})") for a in rows]

    def chart(self, question, report):
        rows = StockAdvisor(question.products or report.products, report.weekly_units()).only("increase")
        return Chart.bars("Units to order", [(a["product"].name, a["quantity"], f"{a['quantity']:,} ({Money.short(a['order_cost'])})") for a in rows])


class ReduceTopic(Topic):
    right_now = True
    words = {"reduce": 8, "decrease": 7, "cut": 4, "overstock": 8, "overstocked": 8, "too much": 6, "too many": 6,
             "less stock": 7, "excess": 6, "clear": 3, "stop ordering": 7, "should": 1, "stock": 1}
    next_questions = ("What should I restock?", "Which products sell the least?")

    def answer(self, question, report):
        products = question.products or report.products
        rows = StockAdvisor(products, report.weekly_units()).only("reduce")
        if not rows:
            return "None of that stock is too high for how fast it sells.", []
        first = rows[0]
        lasts = f"enough for about {first['lasts_days']} days" if first["lasts_days"] is not None else "and none are selling"
        return (f"Stop ordering {first['product'].name} for now. You have {first['product'].stock:,}, {lasts}. "
                f"Selling the spare {first['quantity']:,} would free {Money.short(first['amount'])}."), [
            (a["product"].name, f"{a['quantity']:,} too many ({Money.short(a['amount'])})") for a in rows]

    def chart(self, question, report):
        rows = StockAdvisor(question.products or report.products, report.weekly_units()).only("reduce")
        return Chart.bars("Units too many", [(a["product"].name, a["quantity"], f"{a['quantity']:,} ({Money.short(a['amount'])})") for a in rows])


class GrowthTopic(Topic):
    words = {"growth": 6, "growing": 6, "grow": 4, "compare": 4, "compared": 4, "doing": 3, "how is": 1,
             "summary": 6, "overview": 6, "performance": 5, "performing": 4, "business": 1}
    next_questions = ("What are my profits?", "What should I restock?", "Are my ads working?")

    def answer(self, question, report):
        change = report.change("revenue")
        total = report.total()
        return (f"{report.period_name} you sold {Money.short(total['revenue'])} and kept {Money.short(report.profit)} "
                f"after goods and adverts." + self._change(change).replace("That is", "Sales are")), [
            ("Profit", Money.short(report.profit)), ("Units sold", f"{total['units']:,}"),
            ("Return on adverts", f"{report.ads['roas']:g}x")]

    def chart(self, question, report):
        shown = ("Total revenue", "Ad success", "Email delivery rate", "Store reviews")
        return Chart.dials("At a glance", [(d["label"], d["value"], d["fill"]) for d in report.dials() if d["label"] in shown])


class TrendTopic(Topic):
    any_part = True
    words = {"trend": 6, "trends": 6, "chart": 3, "graph": 3, "plot": 3, "over time": 6, "history": 4, "timeline": 5}
    next_questions = ("Why did my profit change?", "What will I sell next month?")

    @staticmethod
    def __day(point):
        day = date.fromisoformat(point["to"])
        return f"{day.day} {day:%b}"

    def answer(self, question, report):
        points = report.timeline_of(question.filters)
        best, worst = (pick(points, key=lambda p: p["revenue"]) for pick in (max, min))
        step = "day" if best["from"] == best["to"] else "week" if len(points) < 13 and report.days < 200 else "month"
        return (f"Here are your sales{question.about} over time. The best {step} ended on {self.__day(best)} with "
                f"{Money.short(best['revenue'])}, and the weakest on {self.__day(worst)} with {Money.short(worst['revenue'])}."
                + self._change(report.change("revenue", **question.filters))), []

    def chart(self, question, report):
        return Chart.sales(report, question.filters)


class CompareTopic(Topic):
    """Puts two or more payment methods, channels or products side by side."""
    next_questions = ("Where do my sales come from?", "How did customers pay?", "Which products sell the most?")
    NAMES = {"revenue": "sales", "profit": "profit", "units": "units sold"}

    @staticmethod
    def __show(value, metric):
        return f"{value:,}" if metric == "units" else Money.short(value)

    def score(self, question):
        return 20 if len(question.sides) > 1 else 0

    def __rows(self, question, report):
        rows = [(name, report.total(**only), report.change(question.metric, **only)) for name, only in question.sides]
        return sorted(rows, key=lambda r: -r[1][question.metric])

    def answer(self, question, report):
        rows, metric = self.__rows(question, report), question.metric
        first, last = rows[0], rows[-1]
        ahead, behind = first[1][metric], last[1][metric]
        text = f"{report.period_name} {first[0]} is ahead on {self.NAMES[metric]}: {self.__show(ahead, metric)}"
        text += f" against {self.__show(behind, metric)} for {last[0]}."
        if behind > 0 and ahead / behind >= 1.1:
            text += f" That is {ahead / behind:.1f} times as much."
        rising = [r for r in rows if r[2] is not None]
        if rising:
            best = max(rising, key=lambda r: r[2])
            if best[2] > 0.5:
                text += f" {best[0]} is growing fastest, up {best[2]:g}% on the period before."
        return text, [(name, f"{Money.short(t['revenue'])} sales, {Money.short(t['profit'])} profit, {t['units']:,} units")
                      for name, t, _ in rows]

    def chart(self, question, report):
        metric = question.metric
        return Chart.bars(self.NAMES[metric].capitalize(), [
            (name, total[metric], self.__show(total[metric], metric)) for name, total, _ in self.__rows(question, report)],
            keep_facts=True)


class ForecastTopic(Topic):
    any_part = True
    right_now = True
    words = {"forecast": 8, "predict": 8, "prediction": 8, "next month": 6, "next week": 6, "next quarter": 6, "next year": 6,
             "future": 6, "will i": 4, "will my": 4, "expect": 4, "coming": 3}
    next_questions = ("What should I restock?", "How can I make more profit?")

    def __forecast(self, question, report):
        ahead = question.weeks_ahead
        past = report.weekly_revenue(question.filters)
        return past, best_forecaster().weeks_ahead(past, ahead)

    def answer(self, question, report):
        past, weeks = self.__forecast(question, report)
        count = len(weeks)
        low, middle, high = (sum(w[key] for w in weeks) for key in ("low", "middle", "high"))
        before = sum(past[-count:])
        text = (f"Over the next {f'{count} weeks' if count > 1 else 'week'} I expect about {Money.short(middle)} in "
                f"sales{question.about}.")
        if high > low:
            text += f" It will probably land between {Money.short(low)} and {Money.short(high)}."
        return text + " This is a prediction from your past sales, so a festival or a new rival could change it.", [
            ("Expected", Money.short(middle)), (f"Last {count} weeks" if count > 1 else "Last week", Money.short(before))]

    def chart(self, question, report):
        past, weeks = self.__forecast(question, report)
        return Chart.forecast(report.end, past[-12:], weeks)


class WhyTopic(Topic):
    words = {"why": 8, "reason": 6, "reasons": 6, "cause": 6, "caused": 6, "because": 4, "explain": 4}
    next_questions = ("How can I make more profit?", "Are my ads working?")

    def answer(self, question, report):
        moves = report.movers
        change = sum(value for _, value in moves)
        up, down = [m for m in moves if m[1] > 0], [m for m in moves if m[1] < 0]
        text = (f"{report.period_name} profit {'rose' if change >= 0 else 'fell'} by {Money.short(abs(change))} "
                "compared with the period before.")
        if up:
            text += f" {up[0][0]} helped most, adding {Money.short(up[0][1])}."
        if down:
            text += f" {down[-1][0]} pulled it down most, by {Money.short(-down[-1][1])}."
        return text + " My records show what changed. They cannot show outside reasons, such as a festival or the weather.", []

    def chart(self, question, report):
        moves = sorted(report.movers, key=lambda m: -abs(m[1]))[:7]
        return Chart.bars("Change in profit", [(name, value, f"{'+' if value > 0 else ''}{Money.short(value)}")
                                               for name, value in sorted(moves, key=lambda m: -m[1])])


class AdviceTopic(Topic):
    right_now = True
    words = {"advice": 7, "advise": 7, "tips": 7, "tip": 6, "suggest": 5, "suggestion": 6, "suggestions": 6, "improve": 6,
             "recommend": 6, "how can i": 5, "increase profit": 7, "increase my profit": 7, "more profit": 5, "more money": 4,
             "what should i do": 7}
    next_questions = ("What should I restock?", "Which stock should I reduce?", "Are my ads working?")

    def answer(self, question, report):
        stock = StockAdvisor(report.products, report.weekly_units())
        steps = []
        for item in stock.only("increase")[:1]:
            steps.append((f"Order {item['quantity']:,} of {item['product'].name}", f"protects {Money.short(item['amount'])} of profit"))
        for item in stock.only("reduce")[:1]:
            steps.append((f"Stop ordering {item['product'].name}", f"{Money.short(item['amount'])} is tied up"))
        ads = report.ad_platforms
        if len(ads) > 1 and ads[0]["roas"] > ads[-1]["roas"]:
            steps.append((f"Move some advert money to {ads[0]['name']}",
                          f"Rs {ads[0]['roas']:g} per rupee, {ads[-1]['name']} Rs {ads[-1]['roas']:g}"))
        emails = report.emails
        if emails["sent"] and emails["delivery_rate"] < 95:
            steps.append(("Remove email addresses that fail", f"{emails['delivery_rate']:g}% arrive now"))
        if not steps:
            return "Nothing needs fixing right now. Stock, adverts and emails all look healthy.", []
        return f"{'These steps' if len(steps) > 1 else 'This step'} would help most, going by your own figures.", steps
