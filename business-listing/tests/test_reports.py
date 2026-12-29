"""Reports, the CSV file and share links."""
import csv
import io
import unittest

from app.models import Business, Listing, Sale
from app.models.services import SalesReport
from app.models.services.business_report import BusinessReport
from tests.live import LiveCase


class ReportTest(LiveCase):
    def setUp(self):
        super().setUp()
        self.business = Business.for_owner(self.person("seller").id)
        self.last = Sale.last_day(self.business.id)

    def test_the_figures_match_the_dashboard(self):
        sales = SalesReport(self.business.id, 30)
        report = BusinessReport(self.business, sales.start, sales.end)
        figures = {name: value for name, value, _ in report.headline}
        self.assertEqual((figures["Sales"], figures["Profit"]), (sales.total()["revenue"], sales.profit))
        tables = {title: rows for title, _, rows in report.tables()}
        self.assertAlmostEqual(sum(row[2] for row in tables["Sales by day"]), figures["Sales"], places=2)
        self.assertAlmostEqual(sum(row[2] for row in tables["Products"]), figures["Sales"], places=2)
        self.assertAlmostEqual(sum(row[4] for row in tables["Products"]), figures["Profit"], places=2)
        self.assertTrue(tables["Value of the business"])

    def test_the_page_and_the_file(self):
        page = self.browser("seller").get("/reports")
        self.assertIn("Where the sales came from", page)
        first = self.last.replace(day=1)
        rows = list(csv.reader(io.StringIO(self.browser("seller").get(f"/reports/download?from={first}&to={self.last}"))))
        self.assertEqual(rows[1], ["Report", str(first), str(self.last)])
        self.assertIn(["Products"], rows)
        self.assertIn("Sales by month", self.browser("seller").get(f"/reports?from={first.replace(year=first.year - 1)}&to={self.last}"))

    def test_names_cannot_become_formulas(self):
        old = self.db.fetch_value("SELECT name FROM products WHERE business_id = %s ORDER BY id LIMIT 1", (self.business.id,))
        self.db.execute("UPDATE products SET name = '=1+1' WHERE business_id = %s AND name = %s", (self.business.id, old))
        try:
            text = BusinessReport(self.business, self.last.replace(day=1), self.last).csv()
        finally:
            self.db.execute("UPDATE products SET name = %s WHERE business_id = %s AND name = '=1+1'", (old, self.business.id))
        self.assertIn("\n'=1+1,", text)

    def test_wrong_days(self):
        browser = self.browser("seller")
        for wrong, message in (("from=x&to=2024-01-01", "Choose both days."), ("from=2024-02-01&to=2024-01-01", "must come before"),
                               ("from=2024-01-01&to=2999-01-01", "up to today"), ("from=2010-01-01&to=2020-01-01", "up to two years")):
            self.assertIn(message, browser.get(f"/reports?{wrong}"))
            browser.get(f"/reports/download?{wrong}", 400)
        self.assertIn("No sales in these days", browser.get("/reports?from=2001-01-01&to=2001-02-01"))

    def test_without_a_business(self):
        self.assertIn("Add your business first", self.browser("admin").get("/reports"))
        self.browser("admin").get("/reports/download", 404)
        self.browser().get("/reports", 302)


class ShareTest(LiveCase):
    def test_visitors_see_the_page_without_private_figures(self):
        listing = Listing.find_by_id(1)
        page = self.browser().get("/share/1")
        self.assertIn(listing.title, page)
        self.assertIn('property="og:title"', page)
        self.assertNotIn("EBITDA", page)
        self.assertNotIn("29,40,00,000", page)
        self.assertNotIn(listing.seller_name, page)
        self.assertIn("/share/1", self.browser("buyer").get("/listings/1"))
        self.assertIn("https://wa.me/?text=", self.browser("sarah").get("/listings/1"))

    def test_only_checked_listings(self):
        self.browser().get("/share/999999", 404)
        self.db.execute("UPDATE listings SET verification = 'pending' WHERE id = 2")
        try:
            self.browser().get("/share/2", 404)
            self.assertNotIn("wa.me", self.browser("sarah").get("/listings/2"))
        finally:
            self.db.execute("UPDATE listings SET verification = 'approved' WHERE id = 2")


if __name__ == "__main__":
    unittest.main()
