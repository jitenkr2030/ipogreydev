"""
IPOGrey — seed realistic Indian IPO data.

Creates:
- Industries, companies (real Indian issuers)
- Plans, sources, registrar
- Superuser, demo user, demo organisation
- ~18 IPOs (Mainboard + SME) with GMP/Kostak/STS history
- Subscription snapshots, listings, events
- Sample API keys, watchlists, notifications
- Leads, deals, support tickets, contracts
"""
import os
import sys
from datetime import date, timedelta, datetime
from decimal import Decimal
from django.utils import timezone
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

from apps.companies.models import (
    Industry, Company, Promoter, ManagementPersonnel, FinancialRecord, RiskFactor,
)
from apps.ipos.models import IPO, IPOEvent
from apps.grey_market.models import (
    DataSource, GMP, Kostak, SubjectToSauda, DataConflict,
)
from apps.subscriptions.models import SubscriptionRecord
from apps.allotments.models import Registrar, AllotmentInfo
from apps.listings.models import ListingRecord, PostListingPerformance
from apps.billing.models import Plan, Subscription, Invoice
from apps.organizations.models import Organization
from apps.api_platform.models import APIKey, WebhookEndpoint, WidgetConfig
from apps.watchlists.models import Watchlist, WatchlistItem, Notification, NotificationPreference
from apps.crm.models import Lead, Deal, SupportTicket, TicketReply, Contract, Contact
from apps.data_mgmt.models import CollectionJob, ValidationQueue


def D(v):
    return Decimal(str(v))


# ---------------------------------------------------------------------------
# Plans
# ---------------------------------------------------------------------------
PLANS = [
    dict(code="free", name="Free", description="Limited data and API calls for evaluation",
         monthly_price=0, yearly_price=0, api_calls_per_month=100, api_calls_per_day=10,
         history_months=3, widget_count=0, webhook_count=0, whitelabel=False,
         dedicated_feeds=False, sla_tier="standard", is_active=True, sort_order=1),
    dict(code="developer", name="Developer", description="Basic API access for individual developers",
         monthly_price=999, yearly_price=9990, api_calls_per_month=30000, api_calls_per_day=1000,
         history_months=6, widget_count=1, webhook_count=2, whitelabel=False,
         dedicated_feeds=False, sla_tier="standard", is_active=True, is_featured=True, sort_order=2),
    dict(code="startup", name="Startup", description="Higher quotas and history for fintech startups",
         monthly_price=2999, yearly_price=29990, api_calls_per_month=300000, api_calls_per_day=10000,
         history_months=12, widget_count=3, webhook_count=10, whitelabel=False,
         dedicated_feeds=False, sla_tier="standard", is_active=True, sort_order=3),
    dict(code="business", name="Business", description="Advanced data & widgets for research firms",
         monthly_price=9999, yearly_price=99990, api_calls_per_month=3000000, api_calls_per_day=100000,
         history_months=36, widget_count=10, webhook_count=50, whitelabel=True,
         dedicated_feeds=False, sla_tier="priority", is_active=True, sort_order=4),
    dict(code="enterprise", name="Enterprise", description="Dedicated feeds, licensing & integrations",
         monthly_price=49999, yearly_price=499990, api_calls_per_month=99999999, api_calls_per_day=9999999,
         history_months=120, widget_count=100, webhook_count=500, whitelabel=True,
         dedicated_feeds=True, sla_tier="premium", is_active=True, sort_order=5),
]


def seed_plans():
    print("→ Plans")
    for p in PLANS:
        Plan.objects.update_or_create(code=p["code"], defaults=p)


# ---------------------------------------------------------------------------
# Sources
# ---------------------------------------------------------------------------
SOURCES = [
    ("BSE India", "exchange", "https://www.bseindia.com", True, 0.95),
    ("NSE India", "exchange", "https://www.nseindia.com", True, 0.95),
    ("SEBI Filings", "sebi", "https://www.sebi.gov.in", False, 0.99),
    ("Link Intime", "registrar", "https://www.linkintime.co.in", False, 0.92),
    ("Bigshare Services", "registrar", "https://www.bigshareonline.com", False, 0.90),
    ("Kfintech", "registrar", "https://www.kfintech.com", False, 0.91),
    ("IPO Grey Market Source A", "grey_market", "", False, 0.75),
    ("IPO Grey Market Source B", "grey_market", "", False, 0.70),
    ("IPO Central News", "news", "https://www.ipocentral.in", False, 0.78),
    ("Chittorgarh", "news", "https://www.chittorgarh.com", False, 0.82),
    ("Manual Entry — Data Ops", "manual", "", False, 0.65),
    ("Internal Analytics", "api", "", False, 0.85),
]


def seed_sources():
    print("→ Data sources")
    for name, cat, url, licensed, score in SOURCES:
        DataSource.objects.update_or_create(
            name=name,
            defaults={
                "category": cat, "url": url, "is_licensed": licensed,
                "licensing_status": "Active" if licensed else "N/A",
                "reliability_score": D(score),
                "last_successful_collection": timezone.now() - timedelta(hours=2),
                "is_active": True,
            },
        )


# ---------------------------------------------------------------------------
# Industries & Companies
# ---------------------------------------------------------------------------
INDUSTRIES = [
    ("Technology", "IT Services"),
    ("Aerospace & Defence", "Manufacturing"),
    ("Pharmaceuticals", "Healthcare"),
    ("Banking & Finance", "Financial Services"),
    ("Automotive Components", "Manufacturing"),
    ("Renewable Energy", "Power"),
    ("Consumer Electronics", "Consumer Durables"),
    ("Specialty Chemicals", "Chemicals"),
    ("Biotechnology", "Healthcare"),
    ("EdTech", "Education"),
    ("Logistics", "Transportation"),
    ("Food & Beverages", "FMCG"),
]

# (name, industry_idx, sector, sub_sector, city, state, exchange, cin, drhp, business)
COMPANIES = [
    ("Tata Technologies Ltd", 0, "Technology", "Engineering Services", "Pune", "Maharashtra", "BOTH", "U72200MH1995PLC094328", True, "Tata Technologies is a global engineering services company offering product development and digital solutions to automotive, aerospace and industrial machinery manufacturers."),
    ("IdeaForge Technology Ltd", 1, "Aerospace & Defence", "Unmanned Aerial Systems", "Mumbai", "Maharashtra", "BOTH", "U29300MH2007PLC169838", True, "IdeaForge designs and manufactures unmanned aerial vehicles (UAVs) for defence, homeland security and enterprise applications."),
    ("Mankind Pharma Ltd", 2, "Pharmaceuticals", "Formulations", "New Delhi", "Delhi", "BOTH", "U24230DL1995PLC069931", True, "Mankind Pharma is a leading Indian pharmaceutical company focused on formulations across acute and chronic therapeutic segments."),
    ("Yatra Online Ltd", 3, "Travel Technology", "Online Travel", "Gurugram", "Haryana", "BSE", "U63040HR2005PLC149351", True, "Yatra Online is a leading online travel company in India providing flight, hotel, holiday and corporate travel services."),
    ("Cyber Drone Robotics Ltd", 1, "Robotics", "Industrial Automation", "Bengaluru", "Karnataka", "BSE_SME", "U29300KA2018PLC112233", False, "Cyber Drone Robotics manufactures industrial drones for inspection, surveillance and agriculture."),
    ("Senco Gold Ltd", 5, "Jewellery", "Retail", "Kolkata", "West Bengal", "BSE", "U36911WB1994PLC064456", True, "Senco Gold is a jewellery retailer with a chain of showrooms across India specialising in gold and diamond ornaments."),
    ("Rubek Industries Ltd", 7, "Specialty Chemicals", "Performance Chemicals", "Ankleshwar", "Gujarat", "BSE_SME", "U24290GJ2010PLC025678", False, "Rubek Industries manufactures specialty performance chemicals for textiles, paper and water treatment industries."),
    ("RR Kabel Ltd", 6, "Consumer Electronics", "Wires & Cables", "Mumbai", "Maharashtra", "BOTH", "U31300MH1995PLC090660", True, "RR Kabel is a leading manufacturer of wires, cables and electrical products for residential, industrial and infrastructure segments."),
    ("Bank of Maharashtra SME Fintech Ltd", 3, "Financial Services", "SME Lending", "Pune", "Maharashtra", "NSE_EMERGE", "U65199PN2019PLC123456", False, "SME-focused NBFC providing working capital and term loans to small and medium enterprises."),
    ("Inspire Films Ltd", 11, "Media & Entertainment", "Content Production", "Mumbai", "Maharashtra", "BSE_SME", "U92400MH2012PLC234567", False, "Inspire Films produces television content, web series and films for Indian and international OTT platforms."),
    ("Crisil Analytics Ltd", 0, "Technology", "Data Analytics", "Mumbai", "Maharashtra", "BOTH", "U72200MH2007PLC176890", True, "Crisil Analytics provides data analytics, risk research and rating services to financial institutions and corporates."),
    ("Vasa Denticity Ltd", 2, "Healthcare", "Dental Products", "New Delhi", "Delhi", "BSE_SME", "U33100DL2016PLC345678", False, "Vasa Denticity is an online B2B platform for dental products serving dentists across India."),
    ("TVS Supply Chain Solutions Ltd", 10, "Logistics", "3PL Services", "Chennai", "Tamil Nadu", "BOTH", "U63030TN2003PLC052128", True, "TVS Supply Chain Solutions provides integrated logistics and supply chain services across India and global markets."),
    ("Zaggle Prepaid Ocean Services Ltd", 3, "Financial Services", "Fintech SaaS", "Hyderabad", "Telangana", "BSE", "U72900TG2017PLC123890", True, "Zaggle provides prepaid card, expense management and corporate fintech SaaS solutions."),
    ("Ritam ATM Technologies Ltd", 6, "Consumer Electronics", "ATM Manufacturing", "Bengaluru", "Karnataka", "NSE_EMERGE", "U32300KA2015PLC456789", False, "Manufactures ATMs and self-service kiosks for banks and retail businesses."),
    ("Sar Tele Infra Ltd", 0, "Telecom Infrastructure", "Tower Infrastructure", "Pune", "Maharashtra", "NSE_EMERGE", "U64200PN2018PLC567890", False, "Sar Tele Infra installs and operates telecom towers and fibre infrastructure across India."),
]


def seed_industries_and_companies():
    print("→ Industries & companies")
    inds = []
    for name, sector in INDUSTRIES:
        i, _ = Industry.objects.update_or_create(name=name, defaults={"sector": sector})
        inds.append(i)

    for i, (name, ind_idx, sector, sub_sector, city, state, exchange, cin, has_drhp, biz) in enumerate(COMPANIES):
        industry = inds[ind_idx]
        slug = name.lower().replace(" ", "-").replace(".", "").replace(",", "")[:80]
        co, _ = Company.objects.update_or_create(
            name=name,
            defaults={
                "slug": slug,
                "industry": industry,
                "sector": sector,
                "sub_sector": sub_sector,
                "city": city,
                "state": state,
                "exchange": exchange,
                "cin": cin,
                "business_description": biz,
                "incorporation_date": date(2000 + (i % 25), 1 + (i % 12), 1 + (i % 28)),
                "drhp_url": f"https://www.sebi.gov.in/sebi_data/drhp/{slug}.pdf" if has_drhp else "",
                "rhp_url": f"https://www.sebi.gov.in/sebi_data/rhp/{slug}.pdf" if has_drhp else "",
                "competitors": "TCS, Infosys, Wipro" if industry.name == "Technology" else "",
            },
        )
        # Promoter
        Promoter.objects.get_or_create(
            company=co, name=f"Promoter {i+1}",
            defaults={"designation": "Chairman & MD", "holding_percentage": D(35 + (i % 20)),
                      "background": "Founder with 20+ years industry experience"},
        )
        # Management
        ManagementPersonnel.objects.get_or_create(
            company=co, name=f"CFO {i+1}",
            defaults={"designation": "Chief Financial Officer", "age": 45 + i,
                      "qualification": "CA, MBA", "experience_years": 18 + i},
        )
        # Financials — 3 years
        base_rev = 100 + i * 50
        for yr in ["FY2021", "FY2022", "FY2023"]:
            year_off = 2023 - int(yr[-4:])
            FinancialRecord.objects.update_or_create(
                company=co, period=yr,
                defaults={
                    "period_end_date": date(2000 + int(yr[-4:]), 3, 31),
                    "revenue": D(base_rev * (4 - year_off)),
                    "revenue_growth_pct": D(15 - year_off * 2),
                    "ebitda": D(base_rev * (4 - year_off) * 0.20),
                    "ebitda_margin_pct": D(20),
                    "profit_after_tax": D(base_rev * (4 - year_off) * 0.12),
                    "pat_margin_pct": D(12),
                    "total_assets": D(base_rev * 5),
                    "total_liabilities": D(base_rev * 3),
                    "total_debt": D(base_rev * 1.2),
                    "net_worth": D(base_rev * 2),
                    "eps": D(8 + i),
                    "nav": D(80 + i * 5),
                    "pe_ratio": D(20 + i),
                    "roe_pct": D(15 + i),
                    "roce_pct": D(18 + i),
                },
            )
        # Risk factors
        RiskFactor.objects.get_or_create(
            company=co, summary="Dependence on top 10 customers for revenue",
            defaults={"category": "Business", "severity": "high",
                      "description": "Top 10 customers contribute over 50% of revenue."},
        )
        RiskFactor.objects.get_or_create(
            company=co, summary="Regulatory changes affecting industry",
            defaults={"category": "Regulatory", "severity": "medium",
                      "description": "Changes in government policies may impact business operations."},
        )


# ---------------------------------------------------------------------------
# IPOs
# ---------------------------------------------------------------------------
# (company_idx, name, type, status, exchange, price_low, price_high, lot, issue_size_cr, fresh_cr, ofs_cr,
#  open_date_offset, close_offset, allot_offset, refund_offset, demat_offset, listing_offset,
#  listing_price, listing_open, listing_close, listing_high, listing_low, registrar, sector)
IPO_DATA = [
    # Mainboard - listed (past)
    (0, "Tata Technologies", "mainboard", "listed", "BOTH", 475, 500, 30, 3100, 2400, 700,
     -730, -725, -720, -718, -716, -710, 1310, 1287, 1300, 1340, 1280, "Link Intime", "Technology"),
    (1, "IdeaForge Technology", "mainboard", "listed", "BOTH", 638, 672, 22, 567, 250, 317,
     -500, -495, -490, -488, -486, -480, 1120, 1080, 1100, 1175, 1080, "Link Intime", "Aerospace"),
    (2, "Mankind Pharma", "mainboard", "listed", "BOTH", 1026, 1080, 25, 4326, 3800, 526,
     -400, -395, -390, -388, -386, -380, 1304, 1300, 1290, 1304, 1270, "Link Intime", "Pharma"),
    (10, "Crisil Analytics", "mainboard", "listed", "BOTH", 1100, 1150, 12, 850, 600, 250,
     -300, -295, -290, -288, -286, -280, 1450, 1430, 1420, 1475, 1400, "Kfintech", "Technology"),
    (6, "Senco Gold", "mainboard", "listed", "BSE", 301, 317, 45, 405, 250, 155,
     -250, -245, -240, -238, -236, -230, 320, 318, 312, 327, 314, "Kfintech", "Jewellery"),
    (12, "TVS Supply Chain Solutions", "mainboard", "listed", "BOTH", 187, 197, 75, 880, 750, 130,
     -180, -175, -170, -168, -166, -160, 190, 195, 197, 215, 193, "Link Intime", "Logistics"),
    (13, "Zaggle Prepaid Ocean Services", "mainboard", "listed", "BSE", 156, 164, 90, 563, 490, 73,
     -150, -145, -140, -138, -136, -130, 165, 162, 168, 175, 158, "Bigshare Services", "Fintech"),

    # SME - listed
    (4, "Cyber Drone Robotics", "sme", "listed", "BSE_SME", 95, 100, 1200, 35, 35, 0,
     -120, -115, -110, -108, -106, -100, 110, 108, 102, 115, 100, "Bigshare Services", "Robotics"),
    (7, "Rubek Industries", "sme", "listed", "BSE_SME", 50, 55, 2000, 28, 28, 0,
     -100, -95, -90, -88, -86, -80, 60, 58, 62, 70, 55, "Bigshare Services", "Chemicals"),
    (9, "Inspire Films", "sme", "listed", "BSE_SME", 75, 80, 1600, 22, 22, 0,
     -85, -80, -75, -73, -71, -65, 88, 85, 90, 95, 82, "Bigshare Services", "Media"),
    (11, "Vasa Denticity", "sme", "listed", "BSE_SME", 130, 138, 1000, 24, 24, 0,
     -70, -65, -60, -58, -56, -50, 180, 175, 195, 215, 170, "Bigshare Services", "Healthcare"),

    # Mainboard - currently open
    (5, "RR Kabel", "mainboard", "open", "BOTH", 995, 1045, 14, 775, 600, 175,
     -2, 1, 6, 8, 10, 14, None, None, None, None, None, "Kfintech", "Wires & Cables"),
    (8, "Bank of Maharashtra SME Fintech", "mainboard", "open", "BOTH", 24, 26, 600, 460, 400, 60,
     -1, 2, 7, 9, 11, 15, None, None, None, None, None, "Link Intime", "Financial Services"),

    # Mainboard - upcoming
    (14, "Ritam ATM Technologies", "mainboard", "upcoming", "BOTH", 85, 90, 165, 350, 350, 0,
     5, 9, 14, 16, 18, 22, None, None, None, None, None, "Bigshare Services", "Consumer Electronics"),

    # SME - open
    (15, "Sar Tele Infra", "sme", "open", "NSE_EMERGE", 55, 60, 2000, 45, 45, 0,
     -1, 2, 7, 9, 11, 15, None, None, None, None, None, "Bigshare Services", "Telecom Infra"),

    # SME - upcoming
    (3, "Yatra Online", "sme", "upcoming", "BSE", 142, 150, 94, 75, 60, 15,
     8, 12, 17, 19, 21, 25, None, None, None, None, None, "Bigshare Services", "Travel Tech"),

    # Withdrawn + Postponed
    (4, "Cyber Drone Robotics (Withdrawn Series)", "sme", "withdrawn", "BSE_SME", 100, 110, 1100, 40, 40, 0,
     -10, -8, None, None, None, None, None, None, None, None, None, "Bigshare Services", "Robotics"),
    (7, "Rubek Industries (Postponed)", "sme", "postponed", "BSE_SME", 60, 65, 1800, 32, 32, 0,
     -5, -3, None, None, None, None, None, None, None, None, None, "Bigshare Services", "Chemicals"),
]


def seed_ipos():
    print("→ IPOs, events, GMP history, subscription, listings")
    today = date.today()
    sources = list(DataSource.objects.all())
    src_grey_a = DataSource.objects.filter(name="IPO Grey Market Source A").first()
    src_grey_b = DataSource.objects.filter(name="IPO Grey Market Source B").first()
    src_linkintime = DataSource.objects.filter(name="Link Intime").first()
    src_bigshare = DataSource.objects.filter(name="Bigshare Services").first()

    for i, (c_idx, name, ipo_type, status, exchange, p_lo, p_hi, lot, isz, fresh, ofs,
            open_off, close_off, allot_off, refund_off, demat_off, list_off,
            lp, lpo, lc, lh, ll, registrar_name, sector) in enumerate(IPO_DATA):
        company = Company.objects.get(name=COMPANIES[c_idx][0])
        slug = name.lower().replace(" ", "-").replace(".", "").replace("(", "").replace(")", "")[:80]
        ipo, created = IPO.objects.update_or_create(
            name=name,
            defaults={
                "slug": slug,
                "ipo_type": ipo_type,
                "status": status,
                "company": company,
                "industry": company.industry.name if company.industry else sector,
                "sector": sector,
                "price_band_low": D(p_lo),
                "price_band_high": D(p_hi),
                "face_value": D(10),
                "issue_size": D(isz * 1e7),  # convert Cr to absolute
                "fresh_issue": D(fresh * 1e7),
                "offer_for_sale": D(ofs * 1e7),
                "lot_size": lot,
                "minimum_investment": D(lot * p_hi),
                "open_date": today + timedelta(days=open_off) if open_off is not None else None,
                "close_date": today + timedelta(days=close_off) if close_off is not None else None,
                "allotment_date": today + timedelta(days=allot_off) if allot_off is not None else None,
                "refund_date": today + timedelta(days=refund_off) if refund_off is not None else None,
                "demat_credit_date": today + timedelta(days=demat_off) if demat_off is not None else None,
                "listing_date": today + timedelta(days=list_off) if list_off is not None else None,
                "exchange": exchange,
                "registrar": registrar_name,
                "registrar_website": f"https://www.{registrar_name.lower().replace(' ', '')}.co.in",
                "drhp_url": company.drhp_url,
                "rhp_url": company.rhp_url,
                "lead_managers": "ICICI Securities, Axis Capital" if ipo_type == "mainboard" else "Hem Securities",
                "listing_price": D(lp) if lp else None,
                "listing_open_price": D(lpo) if lpo else None,
                "listing_close_price": D(lc) if lc else None,
                "listing_high": D(lh) if lh else None,
                "listing_low": D(ll) if ll else None,
                "is_featured": i < 5,
                "views_count": 1000 + i * 137,
                "objects_of_issue": f"The net proceeds from the fresh issue will be utilised for capital expenditure, working capital requirements and general corporate purposes.",
                "brief_description": company.business_description[:200],
            },
        )

        # Events
        for ev_type, off in [
            ("open", open_off), ("close", close_off), ("allotment", allot_off),
            ("refund", refund_off), ("demat_credit", demat_off), ("listing", list_off),
        ]:
            if off is not None:
                IPOEvent.objects.get_or_create(
                    ipo=ipo, event_type=ev_type,
                    defaults={"event_date": today + timedelta(days=off)},
                )

        # GMP history — 7 data points spread over the IPO period
        # Use open_off to figure out observation start
        if open_off is not None:
            obs_start_off = open_off - 7
            prev_val = None
            # Use a fixed base date for determinism across runs
            base_date = timezone.now().replace(hour=10, minute=0, second=0, microsecond=0)
            for k in range(7):
                ts = base_date - timedelta(days=(6 - k))
                if k == 0:
                    val = D(int(p_hi * 0.05))  # 5% premium on day 1
                else:
                    # Trend toward listing price
                    if lp:
                        target = (lp - p_hi) * (k / 6)
                        val = D(int(target))
                    else:
                        # For non-listed IPOs, simulate rising/falling
                        val = D(int(p_hi * (0.05 + k * 0.01)))
                src = src_grey_a if k % 2 == 0 else src_grey_b
                GMP.objects.update_or_create(
                    ipo=ipo, observed_at=ts,
                    defaults={
                        "value": val, "source": src,
                        "source_name": src.name if src else "manual",
                        "previous_value": prev_val,
                        "verification_status": "auto_verified" if k > 1 else "manually_verified",
                        "confidence": D(0.6 + k * 0.05),
                    },
                )
                prev_val = val

            # Kostak & STS — 4 points each
            for k in range(4):
                ts = base_date - timedelta(days=(3 - k), hours=1)
                Kostak.objects.update_or_create(
                    ipo=ipo, observed_at=ts,
                    defaults={
                        "value": D(int(p_hi * 0.05 * (k + 1) / 4 * lot / 10)),
                        "source": src_grey_a,
                        "source_name": src_grey_a.name if src_grey_a else "",
                        "confidence": D(0.65),
                    },
                )
                SubjectToSauda.objects.update_or_create(
                    ipo=ipo, observed_at=ts,
                    defaults={
                        "value": D(int(p_hi * 0.04 * (k + 1) / 4 * lot / 12)),
                        "source": src_grey_b,
                        "source_name": src_grey_b.name if src_grey_b else "",
                        "confidence": D(0.6),
                    },
                )

        # Subscription — 5 snapshots (1, 2, 3, 5, final)
        if status in ("open", "closed", "listed"):
            base_sub = 0.5 + (i % 5)
            sub_base = timezone.now().replace(hour=11, minute=0, second=0, microsecond=0)
            for k, mul in enumerate([0.1, 0.3, 0.6, 0.9, 1.0]):
                final = k == 4
                SubscriptionRecord.objects.update_or_create(
                    ipo=ipo, as_of=sub_base - timedelta(days=(4 - k)),
                    defaults={
                        "overall": D(base_sub * mul * (3 + (i % 4))),
                        "retail": D(base_sub * mul * (2 + (i % 3))),
                        "qib": D(base_sub * mul * (5 + (i % 7))),
                        "nii": D(base_sub * mul * (3 + (i % 5))),
                        "employee": D(mul * 0.5),
                        "shareholder": D(mul * 1.2),
                        "total_applications": int(50000 * base_sub * mul),
                        "total_shares_bid": int(5000000 * base_sub * mul),
                        "total_amount_bid": D(5000000 * base_sub * mul * p_hi),
                        "source": "BSE/NSE" if ipo_type == "mainboard" else "BSE SME",
                        "is_final": final,
                    },
                )

        # Listing record for listed IPOs
        if status == "listed" and lp:
            issue_price = p_hi
            gain = (lp - issue_price) / issue_price * 100
            gain_close = (lc - issue_price) / issue_price * 100
            ListingRecord.objects.update_or_create(
                ipo=ipo,
                defaults={
                    "issue_price": D(issue_price),
                    "listing_price": D(lp),
                    "opening_price": D(lpo),
                    "closing_price": D(lc),
                    "day_high": D(lh),
                    "day_low": D(ll),
                    "listing_gain": D(gain),
                    "listing_gain_close": D(gain_close),
                    "exchange": exchange,
                    "listed_on": today + timedelta(days=list_off) if list_off is not None else None,
                },
            )
            # Post-listing performance
            for period, days, ret in [
                ("1d", 1, gain), ("1w", 7, gain * 1.1), ("1m", 30, gain * 1.3),
                ("3m", 90, gain * 1.5), ("6m", 180, gain * 1.8), ("1y", 365, gain * 2.0),
            ]:
                PostListingPerformance.objects.update_or_create(
                    ipo=ipo, period=period,
                    defaults={
                        "price": D(lp * (1 + ret / 100)),
                        "return_pct": D(ret),
                        "as_of": today + timedelta(days=days - list_off),
                    },
                )

        # Allotment info for closed/listed
        if status in ("closed", "listed") and allot_off is not None:
            reg = None
            if registrar_name == "Link Intime": reg = src_linkintime
            elif registrar_name == "Bigshare Services": reg = src_bigshare
            AllotmentInfo.objects.update_or_create(
                ipo=ipo,
                defaults={
                    "registrar": Registrar.objects.filter(name=registrar_name).first(),
                    "allotment_date": today + timedelta(days=allot_off),
                    "finalization_date": today + timedelta(days=allot_off - 1),
                    "total_applications": 200000 + i * 5000,
                    "total_shares_offered": 5000000 + i * 100000,
                    "total_shares_allotted": 5000000 + i * 100000,
                    "retail_applications": 150000 + i * 4000,
                    "retail_allotted": 50000 + i * 1000,
                    "retail_allotment_probability": D(35 + (i % 20)),
                    "refund_initiation_date": today + timedelta(days=refund_off) if refund_off else None,
                    "demat_credit_date": today + timedelta(days=demat_off) if demat_off else None,
                    "allotment_status_url": f"https://www.{registrar_name.lower().replace(' ', '')}.co.in/IPO/status",
                },
            )


# ---------------------------------------------------------------------------
# Registrars
# ---------------------------------------------------------------------------
def seed_registrars():
    print("→ Registrars")
    for name, website in [
        ("Link Intime", "https://www.linkintime.co.in"),
        ("Bigshare Services", "https://www.bigshareonline.com"),
        ("Kfintech", "https://www.kfintech.com"),
        ("MAS Services", "https://www.masserv.com"),
        ("Skyline Financial Services", "https://www.skylinerta.com"),
    ]:
        Registrar.objects.update_or_create(
            name=name,
            defaults={
                "website": website,
                "pan_status_url": f"{website}/ipo/pan-status",
                "application_status_url": f"{website}/ipo/application-status",
                "phone": "+91 22 6000 0000",
                "email": f"info@{name.lower().replace(' ', '')}.com",
            },
        )


# ---------------------------------------------------------------------------
# Users & organisations
# ---------------------------------------------------------------------------
def seed_users_and_orgs():
    print("→ Users, organisations")

    # Superuser
    if not User.objects.filter(email="admin@ipogrey.in").exists():
        admin = User.objects.create_superuser(
            email="admin@ipogrey.in",
            password="ipogrey123",
            first_name="IPOGrey",
            last_name="Admin",
            role="super_admin",
            phone="+91 98XXX 00001",
            city="Bengaluru",
        )
        admin.is_staff = True
        admin.is_superuser = True
        admin.save()

    # Demo investor
    investor, _ = User.objects.get_or_create(
        email="investor@demo.in",
        defaults={
            "first_name": "Demo", "last_name": "Investor",
            "role": "user", "phone": "+91 98XXX 00002", "city": "Mumbai",
            "is_active": True,
        },
    )
    investor.set_password("demo123")
    investor.save()

    # Demo developer
    dev, _ = User.objects.get_or_create(
        email="developer@demo.in",
        defaults={
            "first_name": "Demo", "last_name": "Developer",
            "role": "developer", "phone": "+91 98XXX 00003", "city": "Bengaluru",
            "is_active": True,
        },
    )
    dev.set_password("demo123")
    dev.save()
    dev.plan = Plan.objects.get(code="developer")
    dev.save()

    # Demo sales manager
    sales, _ = User.objects.get_or_create(
        email="sales@ipogrey.in",
        defaults={
            "first_name": "Sales", "last_name": "Manager",
            "role": "sales_manager", "phone": "+91 98XXX 00004", "city": "Mumbai",
            "is_active": True, "is_staff": True,
        },
    )
    sales.set_password("sales123")
    sales.save()

    # Demo enterprise admin + organisation
    org, _ = Organization.objects.get_or_create(
        name="Zerodha Technologies Pvt Ltd",
        defaults={
            "legal_name": "Zerodha Technologies Private Limited",
            "type": "fintech",
            "website": "https://zerodha.com",
            "industry": "Fintech",
            "city": "Bengaluru",
            "state": "Karnataka",
            "gstin": "29AAACZ4995Q1ZJ",
            "pan": "AAACZ4995Q",
            "is_active": True,
            "is_whitelabel": True,
            "whitelabel_brand_name": "Zerodha IPO",
            "whitelabel_primary_color": "#3878ff",
            "plan": Plan.objects.get(code="business"),
            "sla_tier": "priority",
        },
    )
    ent_admin, _ = User.objects.get_or_create(
        email="admin@zerodha.com",
        defaults={
            "first_name": "Zerodha", "last_name": "Admin",
            "role": "enterprise_admin", "phone": "+91 98XXX 00005",
            "city": "Bengaluru", "organisation": org,
            "is_active": True,
        },
    )
    ent_admin.set_password("demo123")
    ent_admin.save()

    return {"admin": admin, "investor": investor, "developer": dev, "sales": sales, "ent_admin": ent_admin, "org": org}


# ---------------------------------------------------------------------------
# Demo data: API keys, watchlists, notifications, CRM, etc.
# ---------------------------------------------------------------------------
def seed_demo_data(users):
    print("→ Demo: API keys, watchlists, notifications, CRM")
    dev = users["developer"]
    inv = users["investor"]
    sales = users["sales"]
    org = users["org"]

    # API key for developer
    if not APIKey.objects.filter(user=dev).exists():
        raw, h = APIKey.generate_key()
        APIKey.objects.create(
            user=dev, name="Production Key",
            key_hash=h, last_four=raw[-4:],
            daily_quota=1000, monthly_quota=30000,
            ip_whitelist="",
        )
        print(f"   Developer API key (save once): {raw}")

    # Watchlist for investor
    wl, _ = Watchlist.objects.get_or_create(
        user=inv, name="My Top IPOs",
        defaults={"description": "IPOs I'm tracking for investment", "color": "#10b981", "is_default": True},
    )
    # Add first 5 listed IPOs
    for ipo in IPO.objects.filter(status="listed")[:5]:
        WatchlistItem.objects.get_or_create(
            watchlist=wl, ipo=ipo,
            defaults={"notes": "Watching for next investment cycle"},
        )

    # Notifications for investor
    notif_types = [
        ("ipo_open", "IPO Open Alert", "RR Kabel IPO is now open for subscription.", "open"),
        ("gmp_change", "GMP Movement", "Tata Technologies GMP moved +₹15 in the last hour.", "listed"),
        ("allotment", "Allotment Update", "Mankind Pharma allotment is finalized. Check status.", "listed"),
        ("listing", "Listing Reminder", "IdeaForge Technology is listing tomorrow on BSE & NSE.", "listed"),
        ("sub_milestone", "Subscription Milestone", "RR Kabel crossed 5x overall subscription today.", "open"),
    ]
    for ntype, title, msg, ipo_status in notif_types:
        ipo = IPO.objects.filter(status=ipo_status).first()
        Notification.objects.get_or_create(
            user=inv, type=ntype, title=title,
            defaults={
                "message": msg,
                "ipo": ipo,
                "channel": "in_app",
                "is_read": False,
            },
        )

    # Webhook for developer
    WebhookEndpoint.objects.get_or_create(
        user=dev, url="https://example.com/webhooks/ipogrey",
        defaults={
            "event_types": "gmp.change,ipo.open,ipo.close,listing.update",
            "is_active": True,
            "secret": "whsec_demo_secret_123",
        },
    )

    # Widget for developer
    if not WidgetConfig.objects.filter(user=dev).exists():
        WidgetConfig.objects.create(
            user=dev, name="Demo GMP Widget",
            widget_type="latest_gmp",
            brand_name="My Fintech App",
            primary_color="#1f2937",
            accent_color="#10b981",
            theme="light", width=320, height=240,
            refresh_seconds=300,
        )

    # CRM leads
    leads_data = [
        ("Rajesh Kumar", "Groww", "rajesh@groww.in", "Website", "new", "Business plan", 120000),
        ("Priya Sharma", "Smallcase", "priya@smallcase.com", "Demo Request", "demo", "Enterprise", 500000),
        ("Amit Patel", "Dhan", "amit@dhan.co", "API Signup", "qualified", "Startup", 36000),
        ("Sneha Reddy", "Jainam", "sneha@jainam.in", "Referral", "proposal", "Startup", 36000),
        ("Vikram Singh", "Marwadi", "vikram@marwadi.com", "Outbound", "negotiation", "Enterprise", 600000),
        ("Anjali Mehta", "5paisa", "anjali@5paisa.com", "Event", "qualified", "Business", 120000),
        ("Rohit Gupta", "Angel One", "rohit@angelone.in", "Demo Request", "won", "Enterprise", 600000),
        ("Neha Jain", "IIFL", "neha@iifl.com", "Outbound", "lost", "Business", 0),
    ]
    for name, company, email, source, stage, interest, value in leads_data:
        Lead.objects.get_or_create(
            email=email,
            defaults={
                "name": name, "company": company,
                "source": source.lower().replace(" ", "_"),
                "stage": stage.lower().replace(" ", "_"),
                "interest": interest,
                "est_value": D(value),
                "assigned_to": sales,
                "city": "Mumbai",
            },
        )

    # Deals
    for lead in Lead.objects.filter(stage__in=["demo", "proposal", "negotiation", "won"]):
        Deal.objects.get_or_create(
            name=f"{lead.company} - {lead.interest}",
            defaults={
                "lead": lead, "value": lead.est_value,
                "stage": "closed_won" if lead.stage == "won" else lead.stage,
                "assigned_to": sales,
            },
        )

    # Support tickets
    if not SupportTicket.objects.exists():
        SupportTicket.objects.create(
            user=inv, subject="API key not working",
            body="My API key is returning 401 errors. Please help.",
            priority="high", status="open",
        )
        SupportTicket.objects.create(
            user=dev, subject="Request to increase daily quota",
            body="I need 5000 daily calls for my production app.",
            priority="normal", status="in_progress",
        )
        SupportTicket.objects.create(
            user=users["ent_admin"], subject="White-label widget styling",
            body="Need help customising widget colors to match our brand.",
            priority="normal", status="resolved",
            assigned_to=sales,
        )

    # Contract
    won_lead = Lead.objects.filter(stage="won").first()
    if won_lead:
        Contract.objects.get_or_create(
            contract_no="IG-CTR-2024-001",
            defaults={
                "deal": Deal.objects.filter(lead=won_lead).first() or Deal.objects.first(),
                "customer_name": won_lead.company,
                "effective_date": date.today() - timedelta(days=30),
                "end_date": date.today() + timedelta(days=335),
                "value": D(600000),
                "terms": "Annual enterprise subscription with dedicated feeds.",
                "signed_by": sales,
            },
        )

    # Collection jobs
    for src_name, dtype, status, recs in [
        ("BSE India", "ipo_master", "success", 12),
        ("IPO Grey Market Source A", "gmp", "success", 56),
        ("IPO Grey Market Source B", "gmp", "success", 48),
        ("Link Intime", "ipo_master", "success", 8),
        ("SEBI Filings", "ipo_master", "success", 5),
        ("IPO Central News", "gmp", "failed", 0),
    ]:
        CollectionJob.objects.create(
            source=src_name, data_type=dtype, status=status,
            records_collected=recs,
            last_run_at=timezone.now() - timedelta(hours=2),
            next_run_at=timezone.now() + timedelta(hours=4),
            started_at=timezone.now() - timedelta(hours=2, minutes=5),
            finished_at=timezone.now() - timedelta(hours=2),
        )

    # Validation queue
    for v_idx, (dtype, target, field, val, issue) in enumerate([
        ("gmp", "1", "value", "550", "Sudden jump from 200 to 550"),
        ("subscription", "3", "overall", "12.5x", "Higher than exchange-published"),
        ("listing_price", "5", "listing_price", "1180", "Conflicts with BSE data"),
    ]):
        ValidationQueue.objects.create(
            data_type=dtype, target_id=target, field_name=field,
            proposed_value=val, existing_value="450" if v_idx == 0 else "",
            issue=issue, source="IPO Grey Market Source B",
            status="pending",
        )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    print("\n=== IPOGrey seed ===\n")
    seed_plans()
    seed_sources()
    seed_registrars()
    seed_industries_and_companies()
    seed_ipos()
    users = seed_users_and_orgs()
    seed_demo_data(users)
    print("\n=== Seed complete ===")
    print("\nLogin credentials:")
    print("  Admin    : admin@ipogrey.in / ipogrey123")
    print("  Investor : investor@demo.in / demo123")
    print("  Developer: developer@demo.in / demo123")
    print("  Sales    : sales@ipogrey.in / sales123")
    print("  Ent Admin: admin@zerodha.com / demo123")
