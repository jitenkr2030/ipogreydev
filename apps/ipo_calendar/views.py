"""IPO Calendar views (spec §6)."""
import calendar
from datetime import date, timedelta
from collections import defaultdict

from django.shortcuts import render, get_object_or_404
from django.http import HttpRequest, HttpResponse, HttpResponseBadRequest

from apps.ipos.models import IPO, IPOEvent


def calendar_view(request: HttpRequest) -> HttpResponse:
    """Monthly calendar with IPO events."""
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
    except ValueError:
        year, month = today.year, today.month

    ipo_type = request.GET.get("ipo_type", "")

    ipos_qs = IPO.objects.filter(
        open_date__year=year, open_date__month=month,
    )
    if ipo_type in {"mainboard", "sme"}:
        ipos_qs = ipos_qs.filter(ipo_type=ipo_type)
    ipos_qs = ipos_qs.select_related("company")

    # Build events by date for open/close/allotment/listing
    events = defaultdict(list)
    for ipo in ipos_qs:
        for kind, dt in [
            ("open", ipo.open_date),
            ("close", ipo.close_date),
            ("allotment", ipo.allotment_date),
            ("listing", ipo.listing_date),
            ("refund", ipo.refund_date),
            ("demat", ipo.demat_credit_date),
        ]:
            if dt and dt.year == year and dt.month == month:
                events[dt.day].append({"ipo": ipo, "kind": kind, "date": dt})

    cal = calendar.Calendar(firstweekday=0)  # Monday
    weeks = []
    for week in cal.monthdays2calendar(year, month):
        weeks.append([
            {
                "day": day,
                "events": events.get(day, []) if day else [],
                "in_month": day != 0,
            }
            for day, _ in week
        ])

    month_name = calendar.month_name[month]
    prev_month = (month - 1) if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = (month + 1) if month < 12 else 1
    next_year = year if month < 12 else year + 1

    return render(request, "calendar/calendar.html", {
        "year": year,
        "month": month,
        "month_name": month_name,
        "weeks": weeks,
        "ipo_type": ipo_type,
        "prev_month": prev_month,
        "prev_year": prev_year,
        "next_month": next_month,
        "next_year": next_year,
        "today": today,
    })


def calendar_list(request: HttpRequest) -> HttpResponse:
    """List of all upcoming & recent events."""
    today = date.today()
    upcoming = IPO.objects.filter(
        open_date__gte=today,
    ).order_by("open_date").select_related("company")[:30]
    ongoing = IPO.objects.filter(
        open_date__lte=today, close_date__gte=today,
    ).order_by("close_date").select_related("company")
    recent_listings = IPO.objects.filter(
        listing_date__isnull=False,
        listing_date__gte=today.replace(day=1),
    ).order_by("listing_date").select_related("company")
    return render(request, "calendar/list.html", {
        "upcoming": upcoming,
        "ongoing": ongoing,
        "recent_listings": recent_listings,
    })


# ---------------------------------------------------------------------------
# Google Calendar / .ics export (spec §6)
# ---------------------------------------------------------------------------

def _format_ics_date(d):
    """Format date as YYYYMMDD for ICS DTSTART."""
    return d.strftime("%Y%m%d")


def _escape_ics(text):
    """Escape text per ICS spec."""
    if not text:
        return ""
    return (
        str(text)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def ics_export(request: HttpRequest, slug: str = None) -> HttpResponse:
    """Generate .ics calendar file for IPO events.

    - If slug provided, export events for that specific IPO.
    - Otherwise export all upcoming IPO events (next 90 days).
    """
    today = date.today()
    horizon = today + timedelta(days=90)

    if slug:
        ipo = get_object_or_404(IPO, slug=slug)
        ipos = [ipo]
        filename = f"ipogrey_{slug}.ics"
    else:
        ipos = list(IPO.objects.filter(
            open_date__isnull=False,
            open_date__gte=today,
            open_date__lte=horizon,
        ).select_related("company"))
        filename = "ipogrey_calendar.ics"

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//IPOGrey//IPO Calendar//EN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:IPOGrey Calendar",
        "X-WR-TIMEZONE:Asia/Kolkata",
    ]

    event_count = 0
    for ipo in ipos:
        # Each significant date becomes a VEVENT
        event_defs = [
            ("open", ipo.open_date, f"IPO Opens: {ipo.name}",
             f"Price band: {ipo.price_band_display}\nLot: {ipo.lot_size}\nMin investment: Rs.{ipo.minimum_investment:,.0f}"),
            ("close", ipo.close_date, f"IPO Closes: {ipo.name}",
             f"Last day to apply.\nPrice band: {ipo.price_band_display}"),
            ("allotment", ipo.allotment_date, f"Allotment: {ipo.name}",
             f"Registrar: {ipo.registrar or 'TBA'}"),
            ("listing", ipo.listing_date, f"Listing: {ipo.name}",
             f"Exchange: {ipo.get_exchange_display()}\nIssue price: {ipo.price_band_display}"),
        ]
        for ev_type, ev_date, summary, desc in event_defs:
            if not ev_date or ev_date < today - timedelta(days=365):
                continue
            uid = f"ipogrey-{ipo.id}-{ev_type}@ipogrey.in"
            dtstart = _format_ics_date(ev_date)
            dtend = _format_ics_date(ev_date + timedelta(days=1))
            lines.extend([
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{dtstart}T100000Z",
                f"DTSTART;VALUE=DATE:{dtstart}",
                f"DTEND;VALUE=DATE:{dtend}",
                f"SUMMARY:{_escape_ics(summary)}",
                f"DESCRIPTION:{_escape_ics(desc)}",
                f"URL:https://ipogrey.in/ipos/{ipo.slug}/",
                "STATUS:CONFIRMED",
                "BEGIN:VALARM",
                "TRIGGER:-PT1440M",  # 24 hours before
                "ACTION:DISPLAY",
                f"DESCRIPTION:{_escape_ics(summary)}",
                "END:VALARM",
                "END:VEVENT",
            ])
            event_count += 1

    lines.append("END:VCALENDAR")

    response = HttpResponse("\r\n".join(lines), content_type="text/calendar")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


def google_calendar_link(request: HttpRequest, slug: str) -> HttpResponse:
    """Generate a Google Calendar add-event URL for a single IPO event."""
    from django.shortcuts import redirect
    ipo = get_object_or_404(IPO, slug=slug)
    ev_type = request.GET.get("type", "open")
    date_map = {
        "open": (ipo.open_date, f"IPO Opens: {ipo.name}", f"Price band: {ipo.price_band_display}\nLot: {ipo.lot_size}"),
        "close": (ipo.close_date, f"IPO Closes: {ipo.name}", f"Last day to apply. Price band: {ipo.price_band_display}"),
        "allotment": (ipo.allotment_date, f"Allotment: {ipo.name}", f"Registrar: {ipo.registrar or 'TBA'}"),
        "listing": (ipo.listing_date, f"Listing: {ipo.name}", f"Exchange: {ipo.get_exchange_display()}"),
    }
    if ev_type not in date_map:
        return HttpResponseBadRequest("Invalid event type")
    ev_date, summary, desc = date_map[ev_type]
    if not ev_date:
        return HttpResponseBadRequest("No date set for this event")
    from urllib.parse import urlencode
    params = urlencode({
        "action": "TEMPLATE",
        "text": summary,
        "dates": f"{ev_date.strftime('%Y%m%d')}/{(ev_date + timedelta(days=1)).strftime('%Y%m%d')}",
        "details": desc,
        "location": "BSE/NSE India",
    })
    return redirect(f"https://calendar.google.com/calendar/render?{params}")
