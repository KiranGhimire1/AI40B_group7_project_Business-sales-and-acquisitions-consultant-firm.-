"""What a buyer should check before buying a business. The list is Kiran's from sprint 5, with Nepal's tax terms."""
from abc import ABC, abstractmethod


class ChecklistCategory(ABC):
    """One group of checks. Every kind of business gets items(), some get a few more from EXTRA."""

    name = ""
    EXTRA = {}  # {industry: ((title, hint), ...)}

    @abstractmethod
    def items(self):
        """((title, hint), ...)"""

    def items_for(self, industry):
        return (*self.items(), *self.EXTRA.get(industry, ()))


class Financial(ChecklistCategory):
    name = "Financial"
    EXTRA = {
        "Restaurants & Food": (("Food and labour cost by month", "Both as a share of sales."),),
        "Construction & Trades": (("Work in progress", "Jobs under way, what was billed and what it costs to finish."),),
        "Real Estate": (("Rent roll and commissions", "Income that is already agreed for the coming months."),),
    }

    def items(self):
        return (("Financial statements of the last 3 years", "Profit and loss, balance sheet and cash flow, audited."),
                ("Profit and loss by month, last 12 months", "Look for seasons and unusual one-off amounts."),
                ("Bank statements of the last 12 months", "Compare the deposits with the revenue in the listing."),
                ("Money owed to and by the business", "Who owes how much, and for how long."),
                ("Loans and leases", "Every loan, lease and guarantee that stays with the business."))


class Tax(ChecklistCategory):
    name = "Tax"

    def items(self):
        return (("Income tax returns of the last 3 years", "Compare them with the financial statements."),
                ("VAT returns", "Filed and paid on time."),
                ("Tax clearance certificate", "The latest one from the Inland Revenue Department."),
                ("TDS and social security payments", "Taken from salaries and paid in."),
                ("Open tax claims or audits", "Ask for every letter from the tax office."))


class Legal(ChecklistCategory):
    name = "Legal"
    EXTRA = {
        "Restaurants & Food": (("Licence to sell alcohol", "Can it pass to a new owner, and how long does that take?"),),
        "Healthcare": (("Licences of the medical staff", "Everybody is registered and can go on working."),
                       ("Privacy of patients", "How records are kept, shared and protected.")),
        "Construction & Trades": (("Contractor licence", "Class of the licence, guarantees and insurance."),),
        "Manufacturing": (("Environmental permits", "Waste, emissions and earlier violations."),),
        "Real Estate": (("Land and building papers", "Who owns what, and every management contract."),),
        "Hospitality & Rentals": (("Tourism and hotel licences", "Valid, and possible to pass on."),),
    }

    def items(self):
        return (("Company registration and PAN", "Registration, PAN or VAT certificate and yearly renewal."),
                ("Owners and shares", "Who really owns the business and can sign the sale."),
                ("Licences and permits", "Can they pass to a new owner?"),
                ("Court cases and disputes", "Open and past claims, and how they ended."),
                ("Important contracts", "Customers, suppliers and partners, and what happens when the owner changes."))


class Operations(ChecklistCategory):
    name = "Operations"
    EXTRA = {
        "Restaurants & Food": (("Food safety inspections", "Recent visits and how problems were solved."),),
        "Software & SaaS": (("Security and downtime", "Past incidents, backups and the plan for recovery."),),
        "Technology Services": (("Security and downtime", "Past incidents, backups and the plan for recovery."),),
        "Retail & E-commerce": (("Stock count", "A real count, and how much stock is old or slow."),),
        "Manufacturing": (("Maintenance of the machines", "Service history and how long they will last."),),
        "Professional Services": (("Liability insurance", "What it covers, and claims so far."),),
    }

    def items(self):
        return (("Lease of the building", "How long it runs, the rent, and whether it can pass to you."),
                ("Suppliers the business depends on", "How much comes from one supplier, and on what terms."),
                ("List of equipment and stock", "Age, condition and owner of everything."),
                ("How the work is done", "Written steps, and who can do them without the owner."),
                ("Insurance", "What is covered, claims so far, and whether it can pass on."))


class Customers(ChecklistCategory):
    name = "Customers"
    EXTRA = {
        "Software & SaaS": (("Recurring revenue and cancellations", "Revenue each month, who left and who upgraded."),),
        "Professional Services": (("Clients on contract", "How many, and for how long."),),
    }

    def items(self):
        return (("The 10 biggest customers", "Their share of the revenue."),
                ("Customers who stay", "Contracts, renewals and how many leave."),
                ("Competitors", "Who else sells the same, and how this business compares."))


class Staff(ChecklistCategory):
    name = "Staff"

    def items(self):
        return (("Key people", "Who is hard to replace, and will they stay?"),
                ("Employment contracts and pay", "Salaries, bonuses, notice and leave."),
                ("What the owner does", "Work that somebody else has to take over."),
                ("Complaints from staff", "Open claims, or salary that was not paid."))


class Assets(ChecklistCategory):
    name = "Assets"
    EXTRA = {
        "Software & SaaS": (("Owner of the source code", "The company owns it, and the licences are respected."),),
        "Technology Services": (("Owner of the source code", "The company owns it, and the licences are respected."),),
    }

    def items(self):
        return (("Owner of the main assets", "Is anything leased, or owned by the seller in person?"),
                ("Trademarks, domains and accounts", "In the name of the company, not of a person."))


class ChecklistTemplate:
    """Puts the list for one industry together. It calls items_for() on every category the same way."""

    CATEGORIES = (Financial(), Tax(), Legal(), Operations(), Customers(), Staff(), Assets())

    @classmethod
    def build(cls, industry):
        """[(category, title, hint), ...] in the order they are shown."""
        return [(category.name, title, hint) for category in cls.CATEGORIES
                for title, hint in category.items_for(industry)]
