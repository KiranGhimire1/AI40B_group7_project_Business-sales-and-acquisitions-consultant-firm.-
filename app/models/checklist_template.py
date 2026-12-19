"""
============================================================
  OOP Concept: ABSTRACTION & POLYMORPHISM (Checklist Template)
============================================================
  - ChecklistCategory is an ABSTRACT class: every category has
    a name, a description and a list of standard tasks.
  - FinancialCategory, LegalCategory, ... each OVERRIDE items()
    with their own tasks. ChecklistTemplate calls items() on every
    category the same way: this is POLYMORPHISM.
  - Industry specific tasks (a restaurant is not a software
    company) are added on top of the standard ones.
  - Nothing here touches the database: it only describes WHAT
    a buyer should verify.
============================================================
"""

from abc import ABC, abstractmethod


class ChecklistCategory(ABC):
    """One group of verification tasks."""

    name = ""
    description = ""

    @abstractmethod
    def items(self):
        """The standard tasks of this category as (title, description) pairs."""
        pass


class FinancialCategory(ChecklistCategory):
    name = "Financial"
    description = "Confirm the numbers in the listing are real."

    def items(self):
        return [
            ("Financial statements (last 3 years)", "Income statement, balance sheet and cash flow, ideally reviewed by an accountant."),
            ("Monthly profit and loss (last 12 months)", "Look for seasonality and unusual one-off items."),
            ("Bank statements (last 12 months)", "Match deposits to the reported revenue."),
            ("Accounts receivable and payable ageing", "Who owes the business money, and what it owes others."),
            ("Debt and loan schedule", "Every loan, lease and lien that stays with the business."),
            ("Revenue and profit match the listing", "Compare the documents with the valuation shown on the listing."),
        ]


class TaxCategory(ChecklistCategory):
    name = "Tax"
    description = "Make sure there are no tax surprises after the sale."

    def items(self):
        return [
            ("Business tax returns (last 3 years)", "Compare them with the financial statements."),
            ("Sales tax filings", "Confirm they were filed and paid on time."),
            ("Payroll tax filings", "Confirm withholding was filed and paid."),
            ("Outstanding tax liabilities or audits", "Ask for any notices or open audits."),
        ]


class LegalCategory(ChecklistCategory):
    name = "Legal"
    description = "Confirm the business can legally be sold and run."

    def items(self):
        return [
            ("Business registration and good standing", "Certificate of registration and a current standing certificate."),
            ("Ownership and shareholder records", "Who really owns the business and can sign the sale."),
            ("Licences and permits", "Check they can be transferred to a new owner."),
            ("Pending or past litigation", "Lawsuits, claims, disputes and settlements."),
            ("Key contracts review", "Customer, supplier and partner agreements, and any change-of-control clauses."),
            ("Non-disclosure and non-compete agreements", "Confirm what the seller and key staff may do after the sale."),
        ]


class OperationsCategory(ChecklistCategory):
    name = "Operations"
    description = "Understand how the business runs day to day."

    def items(self):
        return [
            ("Lease or property agreement", "Remaining term, rent, renewal options and transfer terms."),
            ("Key supplier dependence", "How much depends on one supplier, and on what terms."),
            ("Equipment and inventory list", "Condition, age and ownership of everything on the list."),
            ("Systems, software and processes", "Documented processes and who can run them without the owner."),
            ("Insurance policies", "Cover, claims history and transferability."),
        ]


class CustomersCategory(ChecklistCategory):
    name = "Customers & Market"
    description = "Check that the revenue will stay after the owner leaves."

    def items(self):
        return [
            ("Customer concentration (top 10 customers)", "Share of revenue that comes from the biggest customers."),
            ("Customer contracts and renewal rates", "How many customers stay, and for how long."),
            ("Sales pipeline and backlog", "Orders and deals already in progress."),
            ("Competitors and market position", "Who else sells the same thing, and how this business compares."),
        ]


class EmployeesCategory(ChecklistCategory):
    name = "Employees"
    description = "Understand the people the business depends on."

    def items(self):
        return [
            ("Organisation chart and key staff", "Who is critical, and will they stay."),
            ("Employment contracts and pay", "Salaries, bonuses, notice periods and benefits."),
            ("Owner dependency", "What the current owner does that someone else must take over."),
            ("Employee claims or disputes", "Any open complaints, claims or unpaid leave."),
        ]


class AssetsCategory(ChecklistCategory):
    name = "Assets & IP"
    description = "Confirm what you actually receive in the sale."

    def items(self):
        return [
            ("Ownership of key assets", "Titles and receipts: is anything leased, financed or owned by the owner personally?"),
            ("Trademarks, domains and intellectual property", "Registered to the company, not to an individual."),
            ("Appraisal of equipment or property", "Independent value of the major physical assets."),
        ]


class ChecklistTemplate:
    """Builds the list of tasks for a new checklist: the standard tasks plus the ones for the industry."""

    # Task lists for specific industries: category -> (title, description). Other industries get the standard tasks only.
    INDUSTRY_ITEMS = {
        "Restaurant": [
            ("Operations", "Health inspection reports", "Recent inspections and how any findings were fixed."),
            ("Legal", "Liquor licence transfer", "Whether the licence can move to a new owner and how long it takes."),
            ("Financial", "Food and labour cost trend", "Cost of food and labour as a share of sales, month by month."),
        ],
        "SaaS": [
            ("Assets & IP", "Source code ownership and repository access", "The company owns the code and no open-source licence is violated."),
            ("Customers & Market", "Recurring revenue and churn report", "Monthly recurring revenue, cancellations and upgrades."),
            ("Operations", "Security audit and uptime history", "Past incidents, backups and the recovery plan."),
        ],
        "Technology": [
            ("Assets & IP", "Source code ownership and repository access", "The company owns the code and no open-source licence is violated."),
            ("Operations", "Security audit and uptime history", "Past incidents, backups and the recovery plan."),
        ],
        "Retail": [
            ("Operations", "Inventory count and ageing", "A physical count, and how much stock is old or slow."),
            ("Operations", "Supplier terms and returns policy", "Payment terms, exclusivity and return rates."),
        ],
        "Healthcare": [
            ("Legal", "Professional licences and credentialing", "Every provider is licensed and can keep practising."),
            ("Legal", "Patient privacy compliance", "How patient records are stored, shared and protected."),
        ],
        "Construction": [
            ("Legal", "Contractor licence and bonding", "Licence class, bonding capacity and insurance."),
            ("Financial", "Work-in-progress schedule", "Jobs underway, billed to date and cost to finish."),
        ],
        "Manufacturing": [
            ("Operations", "Equipment maintenance records", "Maintenance history and remaining life of the machines."),
            ("Legal", "Environmental compliance", "Permits, waste handling and any past violations."),
        ],
        "Professional Services": [
            ("Customers & Market", "Retainer contracts and client retention", "How many clients are on contract, and for how long."),
            ("Operations", "Professional liability insurance", "Cover, claims history and the transfer of tail cover."),
        ],
        "Real Estate": [
            ("Legal", "Property titles and management agreements", "Who owns what, and the terms of every management agreement."),
            ("Financial", "Commission pipeline and rent roll", "Income already booked for the coming months."),
        ],
    }

    def __init__(self):
        """The categories are objects of different classes, kept in one list (polymorphism)."""
        self.categories = [FinancialCategory(), TaxCategory(), LegalCategory(), OperationsCategory(),
                           CustomersCategory(), EmployeesCategory(), AssetsCategory()]

    def category_names(self):
        """The categories in display order."""
        return [category.name for category in self.categories]

    def category_description(self, name):
        for category in self.categories:
            if category.name == name:
                return category.description
        return ""

    def build(self, industry=""):
        """Every task for a new checklist: [{category, title, description, position}, ...]."""
        tasks = []
        for category in self.categories:                       # same call on every category: items()
            for title, description in category.items():
                tasks.append({"category": category.name, "title": title, "description": description})
        for category_name, title, description in self.INDUSTRY_ITEMS.get(industry, []):
            tasks.append({"category": category_name, "title": title, "description": description})

        order = {name: number for number, name in enumerate(self.category_names())}
        tasks.sort(key=lambda task: order[task["category"]])    # stable: industry tasks follow the standard ones
        for position, task in enumerate(tasks, start=1):
            task["position"] = position
        return tasks
