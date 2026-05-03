"""TrekAndRides MCP Server — plan treks and outdoor adventures.

Tools for creating treks, managing itineraries, tracking budgets,
packing lists, weather forecasts, and trek suggestions.
"""

import json
import uuid
from enum import StrEnum
from pathlib import Path
from datetime import datetime

import requests
from mcp.server.fastmcp import FastMCP


# -- Enums & Constants -------------------------------------------------------


class Difficulty(StrEnum):
    EASY = "easy"
    MODERATE = "moderate"
    HARD = "hard"
    EXTREME = "extreme"


class ExpenseCategory(StrEnum):
    TRANSPORT = "transport"
    GEAR = "gear"
    FOOD = "food"
    PERMITS = "permits"
    GUIDE = "guide"
    ACCOMMODATION = "accommodation"
    OTHER = "other"


VALID_DIFFICULTIES = [d.value for d in Difficulty]
VALID_CATEGORIES = [c.value for c in ExpenseCategory]

SEPARATOR_HEAVY = "=" * 50
SEPARATOR_LIGHT = "-" * 30

TREK_NOT_FOUND = "Trek '{}' not found. Use list_treks to see available treks."

mcp = FastMCP("TrekAndRides")

DATA_FILE = Path(__file__).parent / "treks.json"
TREK_DB_FILE = Path(__file__).parent / "trek_database.json"

_http = requests.Session()


# -- Helpers -----------------------------------------------------------------


def _validate_date(value: str) -> str:
    """Validate that *value* is in YYYY-MM-DD format and return it unchanged."""
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return value
    except ValueError:
        raise ValueError(f"Invalid date '{value}'. Use YYYY-MM-DD format.")


def _validate_date_range(start: str, end: str) -> None:
    """Raise ValueError if *end* is before *start*."""
    s = datetime.strptime(start, "%Y-%m-%d")
    e = datetime.strptime(end, "%Y-%m-%d")
    if e < s:
        raise ValueError(f"End date {end} is before start date {start}.")


def load_treks() -> dict[str, dict]:
    """Load all saved treks from the JSON data file."""
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text())
    return {}


def save_treks(treks: dict[str, dict]) -> None:
    """Persist the treks dictionary to the JSON data file."""
    DATA_FILE.write_text(json.dumps(treks, indent=2))


def _get_trek_or_error(trek_id: str) -> tuple[dict, dict | None, str | None]:
    """Load treks and return (all_treks, trek, error_message)."""
    treks = load_treks()
    if trek_id not in treks:
        return treks, None, TREK_NOT_FOUND.format(trek_id)
    return treks, treks[trek_id], None


def _format_activity(activity: dict) -> str:
    """Format a single activity dict into a human-readable line."""
    line = f"{activity['day']} {activity['time']} — {activity['title']} @ {activity['location']}"
    if activity.get("elevation"):
        line += f" [{activity['elevation']}]"
    if activity.get("notes"):
        line += f" ({activity['notes']})"
    return line


def load_trek_database() -> list[dict]:
    """Load the curated trek suggestion database."""
    if TREK_DB_FILE.exists():
        return json.loads(TREK_DB_FILE.read_text())
    return []


# -- Trek CRUD ---------------------------------------------------------------


@mcp.tool()
def create_trek(
    name: str,
    destination: str,
    start_date: str,
    end_date: str,
    difficulty: str = "moderate",
    altitude: str = "",
    budget: float | None = None,
) -> str:
    """Create a new trek with a name, destination, travel dates (YYYY-MM-DD format), difficulty (easy/moderate/hard/extreme), peak altitude, and optional budget"""
    try:
        start_date = _validate_date(start_date)
        end_date = _validate_date(end_date)
        _validate_date_range(start_date, end_date)
    except ValueError as exc:
        return str(exc)

    difficulty = difficulty.lower()
    if difficulty not in VALID_DIFFICULTIES:
        return (
            f"Invalid difficulty '{difficulty}'. "
            f"Choose from: {', '.join(VALID_DIFFICULTIES)}."
        )

    if budget is None:
        budget = 0.0
    if budget < 0:
        return "Budget cannot be negative."

    treks = load_treks()

    trek_id = str(uuid.uuid4())[:8]
    while trek_id in treks:
        trek_id = str(uuid.uuid4())[:8]

    treks[trek_id] = {
        "name": name,
        "destination": destination,
        "start_date": start_date,
        "end_date": end_date,
        "difficulty": difficulty,
        "altitude": altitude,
        "budget": budget,
        "activities": [],
        "expenses": [],
        "packing_list": [],
    }
    save_treks(treks)
    return (
        f"Trek '{name}' to {destination} created! ID: {trek_id} | "
        f"Difficulty: {difficulty} | Altitude: {altitude or 'N/A'} | Budget: INR {budget:.2f}"
    )


@mcp.tool()
def list_treks() -> str:
    """List all saved treks with IDs, destinations, dates, and difficulty levels"""
    treks = load_treks()
    if not treks:
        return "No treks found. Create one with create_trek!"
    lines = []
    for trek_id, trek in treks.items():
        lines.append(
            f"[{trek_id}] {trek['name']} — {trek['destination']} "
            f"({trek['start_date']} to {trek['end_date']}) "
            f"[{trek.get('difficulty', 'moderate')}]"
        )
    return "\n".join(lines)


@mcp.tool()
def view_trek(trek_id: str) -> str:
    """View full details of a specific trek by its ID"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    lines = [
        f"Trek: {trek['name']}",
        SEPARATOR_HEAVY,
        f"Destination : {trek['destination']}",
        f"Dates       : {trek['start_date']} to {trek['end_date']}",
        f"Difficulty  : {trek.get('difficulty', 'moderate')}",
        f"Altitude    : {trek.get('altitude') or 'N/A'}",
        f"Budget      : INR {trek.get('budget', 0.0):.2f}",
        "",
    ]
    # Activities
    activities = trek.get("activities", [])
    if activities:
        lines.append("Itinerary")
        lines.append(SEPARATOR_LIGHT)
        sorted_acts = sorted(activities, key=lambda act: (act["day"], act["time"]))
        for activity in sorted_acts:
            lines.append(f"  {_format_activity(activity)}")
        lines.append("")
    # Expenses
    expenses = trek.get("expenses", [])
    if expenses:
        lines.append("Expenses")
        lines.append(SEPARATOR_LIGHT)
        for expense in expenses:
            lines.append(f"  [{expense['category']}] {expense['description']}: INR {expense['amount']:.2f}")
        lines.append("")
    # Packing list
    packing_list = trek.get("packing_list", [])
    if packing_list:
        lines.append("Packing List")
        lines.append(SEPARATOR_LIGHT)
        for entry in packing_list:
            icon = "+" if entry["packed"] else "-"
            lines.append(f"  [{icon}] {entry['item']}")
        lines.append("")
    return "\n".join(lines)


@mcp.tool()
def add_activity(
    trek_id: str,
    day: str,
    time: str,
    title: str,
    location: str,
    notes: str = "",
    elevation: str = "",
) -> str:
    """Add an activity or waypoint to a trek's itinerary. Day format: YYYY-MM-DD, time format: HH:MM (24-hour)"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    trek["activities"].append({
        "day": day,
        "time": time,
        "title": title,
        "location": location,
        "notes": notes,
        "elevation": elevation,
    })
    save_treks(treks)
    elev_info = f" at {elevation}" if elevation else ""
    return f"Activity '{title}' added on {day} at {time} in {location}{elev_info}."


@mcp.tool()
def view_itinerary(trek_id: str, day: str = "") -> str:
    """View the itinerary for a trek, optionally filtered by a specific day (YYYY-MM-DD)"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    activities = trek.get("activities", [])
    if day:
        activities = [activity for activity in activities if activity["day"] == day]
    if not activities:
        return "No activities planned yet."
    activities.sort(key=lambda act: (act["day"], act["time"]))
    lines = [_format_activity(activity) for activity in activities]
    return "\n".join(lines)


# -- Budget Tracker -------------------------------------------------------


@mcp.tool()
def add_expense(trek_id: str, category: str, description: str, amount: float) -> str:
    """Add an expense to a trek. Categories: transport, gear, food, permits, guide, accommodation, other"""
    category = category.lower()
    if category not in VALID_CATEGORIES:
        return (
            f"Invalid category '{category}'. "
            f"Choose from: {', '.join(VALID_CATEGORIES)}."
        )
    if amount <= 0:
        return "Expense amount must be greater than zero."

    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    trek.setdefault("expenses", []).append({
        "category": category,
        "description": description,
        "amount": amount,
    })
    save_treks(treks)
    return f"Expense added: {description} — INR {amount:.2f} [{category}]"


@mcp.tool()
def view_budget(trek_id: str) -> str:
    """View the budget summary for a trek with totals by category (transport, gear, food, permits, guide, accommodation, other)"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    expenses = trek.get("expenses", [])
    total_budget = trek.get("budget", 0.0)
    if not expenses and total_budget <= 0:
        return "No expenses recorded yet."

    # Define the canonical category order for treks
    category_order = [c.value for c in ExpenseCategory]
    categories: dict[str, list[dict]] = {}
    for expense in expenses:
        categories.setdefault(expense["category"], []).append(expense)

    lines = [f"Budget Summary for '{trek['name']}'", SEPARATOR_HEAVY]
    if total_budget > 0:
        lines.append(f"Total Budget: INR {total_budget:.2f}")
        lines.append("")
    grand_total = 0.0
    # Show categories in canonical order, then any extras
    ordered_cats = [cat for cat in category_order if cat in categories]
    ordered_cats += [cat for cat in categories if cat not in category_order]
    for cat in ordered_cats:
        items = categories[cat]
        lines.append(f"\n{cat.upper()}")
        lines.append(SEPARATOR_LIGHT)
        subtotal = 0.0
        for item in items:
            lines.append(f"  {item['description']}: INR {item['amount']:.2f}")
            subtotal += item["amount"]
        lines.append(f"  Subtotal: INR {subtotal:.2f}")
        grand_total += subtotal
    lines.append("\n" + SEPARATOR_HEAVY)
    lines.append(f"GRAND TOTAL: INR {grand_total:.2f}")
    if total_budget > 0:
        remaining = total_budget - grand_total
        lines.append(f"REMAINING BUDGET: INR {remaining:.2f}")
    return "\n".join(lines)


# -- Packing List ----------------------------------------------------------


@mcp.tool()
def add_packing_item(trek_id: str, item: str) -> str:
    """Add a gear item to the packing list for a trek (e.g., trekking poles, headlamp, rain shell)"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    packing_list = trek.setdefault("packing_list", [])
    for entry in packing_list:
        if entry["item"].lower() == item.lower():
            return f"'{item}' is already on the packing list."
    packing_list.append({"item": item, "packed": False})
    save_treks(treks)
    return f"Added '{item}' to the packing list."


@mcp.tool()
def toggle_packed(trek_id: str, item: str) -> str:
    """Toggle a gear item's packed status in the packing list"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    packing_list = trek.get("packing_list", [])
    for entry in packing_list:
        if entry["item"].lower() == item.lower():
            entry["packed"] = not entry["packed"]
            save_treks(treks)
            status = "packed" if entry["packed"] else "unpacked"
            return f"'{entry['item']}' is now marked as {status}."
    return f"Item '{item}' not found in the packing list."


@mcp.tool()
def view_packing_list(trek_id: str) -> str:
    """View the packing list for a trek showing packed and unpacked gear items"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    packing_list = trek.get("packing_list", [])
    if not packing_list:
        return "Packing list is empty."
    lines = [f"Packing List for '{trek['name']}'", SEPARATOR_HEAVY]
    packed_count = 0
    for entry in packing_list:
        icon = "+" if entry["packed"] else "-"
        lines.append(f"  [{icon}] {entry['item']}")
        if entry["packed"]:
            packed_count += 1
    lines.append(f"\n{packed_count}/{len(packing_list)} items packed")
    return "\n".join(lines)


# -- Prompt Template: Auto-Plan a Trek ------------------------------------


@mcp.prompt()
def plan_my_trek(
    destination: str,
    start_date: str,
    end_date: str,
    budget: float,
    difficulty: str = "moderate",
) -> str:
    """Generate a complete trek plan with day-by-day itinerary, budget, and packing list"""
    return f"""I need you to plan a complete trek for me. Here are the details:
- Destination: {destination}
- Dates: {start_date} to {end_date}
- Total Budget: INR {budget}
- Difficulty: {difficulty}

IMPORTANT: If I haven't decided on a specific trek yet, or if I say something vague like "somewhere near Manali" or "an easy trek", use the suggest_treks tool first to recommend options based on my preferences (location, difficulty, duration, or month). Once I pick a trek, or if I already know exactly which trek I want, proceed with the full plan below.

Please do the following:
1. First, create the trek using the create_trek tool with these details, budget, and difficulty set to "{difficulty}".
2. Then, generate a day-by-day trekking itinerary with realistic waypoints and camps for {destination}. Add each activity using the add_activity tool. Include trail segments, river crossings, campsites, acclimatization stops, and summit attempts where appropriate. Specify elevation at each waypoint using the elevation parameter. Include altitude and terrain info in the notes.
3. Next, create a realistic budget breakdown that fits within INR {budget}. Add each expense using the add_expense tool. Include transport to/from the trailhead, trekking gear rentals, food and provisions, permits and entry fees, guide/porter costs, and accommodation (lodges or camping).
4. Finally, generate a trek-appropriate packing list for {destination} during those dates at {difficulty} difficulty. Add each item using the add_packing_item tool. Include trekking essentials like boots, trekking poles, rain gear, layered clothing, first-aid kit, headlamp, water purification, and any altitude-specific gear.

After planning everything, show me the complete plan using view_trek."""


# -- Trek Suggestion Database -----------------------------------------------


@mcp.tool()
def suggest_treks(
    near: str = "",
    difficulty: str = "",
    max_days: int = 0,
    month: str = "",
) -> str:
    """Suggest treks based on location, difficulty, duration, or best time to visit. Use this when someone asks for trek recommendations."""
    all_treks = load_trek_database()
    if not all_treks:
        return "Trek database not found. Please ensure trek_database.json exists."

    results = all_treks

    if near:
        near_lower = near.lower()
        results = [
            trek for trek in results
            if near_lower in trek["region"].lower() or near_lower in trek["nearest_city"].lower()
        ]

    if difficulty:
        diff_lower = difficulty.lower()
        results = [trek for trek in results if trek["difficulty"] == diff_lower]

    if max_days > 0:
        results = [trek for trek in results if trek["duration_days"] <= max_days]

    if month:
        month_title = month.strip().title()
        results = [trek for trek in results if month_title in trek["best_months"]]

    if not results:
        return "No treks found matching your criteria. Try broadening your filters."

    # Cap at 10 results
    results = results[:10]

    lines = [f"Found {len(results)} trek(s) matching your criteria:\n"]
    for index, trek in enumerate(results, 1):
        lines.append(f"{index}. {trek['name']}")
        lines.append(f"   Region      : {trek['region']}")
        lines.append(f"   Nearest City: {trek['nearest_city']}")
        lines.append(f"   Difficulty  : {trek['difficulty']}")
        lines.append(f"   Altitude    : {trek['altitude']}")
        lines.append(f"   Duration    : {trek['duration_days']} day(s)")
        lines.append(f"   Best Months : {', '.join(trek['best_months'])}")
        lines.append(f"   Est. Cost   : INR {trek['estimated_cost_inr']}")
        lines.append(f"   Highlights  : {trek['highlights']}")
        lines.append(f"   Type        : {trek['type']}")
        lines.append("")

    return "\n".join(lines)


@mcp.tool()
def trek_details(trek_name: str) -> str:
    """Get detailed information about a specific trek from the database"""
    all_treks = load_trek_database()
    if not all_treks:
        return "Trek database not found. Please ensure trek_database.json exists."

    name_lower = trek_name.lower()

    # Try exact match first, then partial match
    match = None
    partial_matches = []
    for trek in all_treks:
        if trek["name"].lower() == name_lower:
            match = trek
            break
        if name_lower in trek["name"].lower():
            partial_matches.append(trek)

    if not match and partial_matches:
        match = partial_matches[0]

    if not match:
        # Suggest similar names
        all_names = [trek["name"] for trek in all_treks]
        suggestions = [
            name for name in all_names
            if any(word in name.lower() for word in name_lower.split())
        ]
        if suggestions:
            return (
                f"Trek '{trek_name}' not found. Did you mean one of these?\n"
                + "\n".join(f"  - {suggestion}" for suggestion in suggestions)
            )
        return (
            f"Trek '{trek_name}' not found. Available treks:\n"
            + "\n".join(f"  - {name}" for name in all_names)
        )

    lines = [
        SEPARATOR_HEAVY,
        f"  {match['name']}",
        SEPARATOR_HEAVY,
        "",
        f"  Region         : {match['region']}",
        f"  Nearest City   : {match['nearest_city']}",
        f"  Difficulty     : {match['difficulty'].upper()}",
        f"  Altitude       : {match['altitude']}",
        f"  Duration       : {match['duration_days']} day(s)",
        f"  Type           : {match['type']}",
        f"  Estimated Cost : INR {match['estimated_cost_inr']}",
        "",
        f"  Best Months    : {', '.join(match['best_months'])}",
        "",
        f"  Highlights:",
        f"  {match['highlights']}",
        SEPARATOR_HEAVY,
    ]
    return "\n".join(lines)


# -- Weather ----------------------------------------------------------------


WMO_WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    80: "Slight rain showers", 81: "Moderate rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with slight hail", 99: "Thunderstorm with heavy hail",
}


def _geocode(location: str) -> tuple[float, float, str] | None:
    """Resolve a location name to (latitude, longitude, resolved_name) or None."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {"name": location, "count": 1, "language": "en"}
    try:
        resp = _http.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        if "results" not in data or len(data["results"]) == 0:
            return None
        hit = data["results"][0]
        parts = [hit["name"], hit.get("admin1", ""), hit["country"]]
        resolved = ", ".join(part for part in parts if part)
        return (hit["latitude"], hit["longitude"], resolved)
    except requests.RequestException:
        return None


def _fetch_weather(location: str) -> str:
    """Fetch a 7-day weather forecast for the given location name."""
    geo = _geocode(location)
    if geo is None:
        return f"Could not find location: {location}"

    lat, lon, resolved_name = geo
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat, "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code",
        "timezone": "auto",
    }
    try:
        resp = _http.get(url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return f"Failed to fetch weather data: {exc}"

    daily = data.get("daily", {})
    dates = daily.get("time", [])
    t_max = daily.get("temperature_2m_max", [])
    t_min = daily.get("temperature_2m_min", [])
    precip = daily.get("precipitation_sum", [])
    codes = daily.get("weather_code", [])

    lines = [f"7-Day Weather Forecast for {resolved_name}", SEPARATOR_HEAVY]
    for date, low, high, rain, code in zip(dates, t_min, t_max, precip, codes):
        condition = WMO_WEATHER_CODES.get(code, f"Unknown ({code})")
        lines.append(f"  {date}: {low}C / {high}C | Precip: {rain}mm | {condition}")

    return "\n".join(lines)


@mcp.tool()
def check_weather(trek_id: str) -> str:
    """Check the 7-day weather forecast for a trek's destination"""
    treks, trek, error = _get_trek_or_error(trek_id)
    if error:
        return error
    assert trek is not None
    return _fetch_weather(trek["destination"])


@mcp.tool()
def check_weather_for_location(location: str) -> str:
    """Check the 7-day weather forecast for any location. Useful when deciding where to trek."""
    return _fetch_weather(location)


if __name__ == "__main__":
    mcp.run()
