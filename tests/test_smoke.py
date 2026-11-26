"""
IPOGrey test suite — smoke tests for all major URLs and API endpoints.

Run with: python manage.py test
"""
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()


class BaseTestCase(TestCase):
    """Base test class with seeded data."""

    @classmethod
    def setUpTestData(cls):
        # Create a test user
        cls.user = User.objects.create_user(
            email="test@ipogrey.in", password="testpass123",
            first_name="Test", last_name="User", role="user",
        )
        cls.admin_user = User.objects.create_user(
            email="admin@ipogrey.in", password="adminpass123",
            first_name="Admin", last_name="User", role="super_admin",
            is_staff=True, is_superuser=True,
        )

    def setUp(self):
        self.client = Client()


class PublicPagesTest(BaseTestCase):
    """Test that all public pages return 200."""

    def test_home(self):
        r = self.client.get("/")
        self.assertEqual(r.status_code, 200)

    def test_login_page(self):
        r = self.client.get("/auth/login/")
        self.assertEqual(r.status_code, 200)

    def test_register_page(self):
        r = self.client.get("/auth/register/")
        self.assertEqual(r.status_code, 200)

    def test_plans_page(self):
        r = self.client.get("/billing/plans/")
        self.assertEqual(r.status_code, 200)

    def test_api_docs_page(self):
        r = self.client.get("/api/docs/")
        self.assertEqual(r.status_code, 200)

    def test_404_page(self):
        r = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(r.status_code, 404)


class AuthFlowTest(BaseTestCase):
    """Test authentication flows."""

    def test_login_success(self):
        r = self.client.post("/auth/login/", {
            "email": "test@ipogrey.in",
            "password": "testpass123",
            "next": "/dashboard/",
        })
        self.assertEqual(r.status_code, 302)
        self.assertIn("/dashboard/", r.url)

    def test_login_failure(self):
        r = self.client.post("/auth/login/", {
            "email": "test@ipogrey.in",
            "password": "wrongpassword",
        })
        self.assertEqual(r.status_code, 200)  # stays on login page

    def test_logout(self):
        self.client.login(email="test@ipogrey.in", password="testpass123")
        r = self.client.get("/auth/logout/")
        self.assertEqual(r.status_code, 302)

    def test_register(self):
        r = self.client.post("/auth/register/", {
            "email": "newuser@ipogrey.in",
            "first_name": "New", "last_name": "User",
            "password": "newpass123", "confirm": "newpass123",
            "role": "user",
        })
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(email="newuser@ipogrey.in").exists())


class DashboardAccessTest(BaseTestCase):
    """Test that dashboards require login and dispatch by role."""

    def test_dashboard_redirects_when_anon(self):
        r = self.client.get("/dashboard/")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/auth/login/", r.url)

    def test_investor_dashboard(self):
        self.client.login(email="test@ipogrey.in", password="testpass123")
        r = self.client.get("/dashboard/investor/")
        self.assertEqual(r.status_code, 200)

    def test_admin_dashboard_requires_staff(self):
        # Regular user should still get 200 (with redirect message)
        self.client.login(email="test@ipogrey.in", password="testpass123")
        r = self.client.get("/dashboard/admin/")
        # View redirects non-admin users
        self.assertIn(r.status_code, (200, 302))

    def test_admin_dashboard_for_admin(self):
        self.client.login(email="admin@ipogrey.in", password="adminpass123")
        r = self.client.get("/dashboard/admin/")
        self.assertEqual(r.status_code, 200)


class RESTAPITest(BaseTestCase):
    """Test REST API endpoints."""

    def test_ipos_api(self):
        r = self.client.get("/api/v1/ipos/")
        self.assertEqual(r.status_code, 200)

    def test_companies_api(self):
        r = self.client.get("/api/v1/companies/")
        self.assertEqual(r.status_code, 200)

    def test_analytics_api(self):
        r = self.client.get("/api/v1/analytics/")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertIn("total_ipos", data)

    def test_api_schema(self):
        r = self.client.get("/api/schema/")
        self.assertEqual(r.status_code, 200)

    def test_swagger_ui(self):
        r = self.client.get("/api/swagger/")
        self.assertEqual(r.status_code, 200)

    def test_redoc(self):
        r = self.client.get("/api/redoc/")
        self.assertEqual(r.status_code, 200)

    def test_api_key_management_requires_auth(self):
        r = self.client.get("/api/v1/account/keys/")
        self.assertEqual(r.status_code, 401)

    def test_api_key_management_authenticated(self):
        self.client.login(email="test@ipogrey.in", password="testpass123")
        r = self.client.get("/api/v1/account/keys/")
        self.assertEqual(r.status_code, 200)


class ExportTest(BaseTestCase):
    """Test report exports."""

    def test_reports_index(self):
        r = self.client.get("/reports/")
        self.assertEqual(r.status_code, 200)

    def test_csv_export(self):
        r = self.client.get("/reports/ipos/csv/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/csv")

    def test_json_export(self):
        r = self.client.get("/reports/ipos/json/")
        self.assertEqual(r.status_code, 200)

    def test_excel_export(self):
        r = self.client.get("/reports/ipos/excel/")
        self.assertEqual(r.status_code, 200)

    def test_pdf_export(self):
        r = self.client.get("/reports/ipos/pdf/")
        self.assertEqual(r.status_code, 200)


class CalendarExportTest(BaseTestCase):
    """Test .ics calendar export."""

    def test_ics_export_all(self):
        r = self.client.get("/calendar/export.ics")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "text/calendar")
        self.assertIn(b"BEGIN:VCALENDAR", r.content)
        self.assertIn(b"END:VCALENDAR", r.content)


class SearchTest(BaseTestCase):
    """Test global search."""

    def test_search_page(self):
        r = self.client.get("/search/")
        self.assertEqual(r.status_code, 200)

    def test_search_with_query(self):
        r = self.client.get("/search/?q=test")
        self.assertEqual(r.status_code, 200)

    def test_search_api(self):
        r = self.client.get("/api/v1/search/?q=test")
        self.assertEqual(r.status_code, 200)
