"""The four tools the agents can call. All data comes from the JSON files in data/."""

import json
from pathlib import Path

from agents import function_tool

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def _load(name: str) -> list[dict]:
    return json.loads((DATA_DIR / name).read_text())


def _find(rows: list[dict], row_id: str) -> dict | None:
    wanted = row_id.strip().upper()
    return next((row for row in rows if row["id"] == wanted), None)


@function_tool
def search_flights(origin: str, destination: str, date: str) -> str:
    """Search flights for one route on one date.

    Args:
        origin: Three-letter departure airport code, e.g. EWR.
        destination: Three-letter arrival airport code, e.g. LIS.
        date: Travel date as YYYY-MM-DD.
    """
    origin, destination = origin.strip().upper(), destination.strip().upper()
    on_route = [
        f for f in _load("flights.json")
        if f["origin"] == origin and f["destination"] == destination
    ]
    matches = [f for f in on_route if f["date"] == date.strip()]
    if matches:
        return json.dumps(matches)
    if on_route:
        dates = sorted({f["date"] for f in on_route})
        return (
            f"No flights from {origin} to {destination} on {date}. "
            f"Dates with flights on this route: {', '.join(dates)}."
        )
    return f"No flights from {origin} to {destination}."


@function_tool
def get_fare_rules(flight_id: str) -> str:
    """Get the change fee and refund terms for one flight.

    Args:
        flight_id: The flight id, e.g. WF-101.
    """
    flight = _find(_load("flights.json"), flight_id)
    if flight is None:
        return f"No flight with id {flight_id}."
    return json.dumps({"flight_id": flight["id"], **flight["fare_rules"]})


@function_tool
def get_booking(booking_id: str) -> str:
    """Look up an existing booking.

    Args:
        booking_id: The booking id, e.g. WL-1001.
    """
    booking = _find(_load("bookings.json"), booking_id)
    if booking is None:
        return f"No booking with id {booking_id}."
    flight = _find(_load("flights.json"), booking["flight_id"])
    return json.dumps({**booking, "flight": flight})


@function_tool
def rebook_flight(booking_id: str, new_flight_id: str) -> str:
    """Move a booking to a different flight. Call only after the customer confirms.

    Args:
        booking_id: The booking to change, e.g. WL-1001.
        new_flight_id: The flight to move it to, e.g. WF-103.
    """
    booking = _find(_load("bookings.json"), booking_id)
    if booking is None:
        return f"No booking with id {booking_id}."
    flight = _find(_load("flights.json"), new_flight_id)
    if flight is None:
        return f"No flight with id {new_flight_id}."
    # Demo only: nothing is written to disk, so bookings.json never changes.
    return (
        f"Confirmed: booking {booking['id']} for {booking['passenger']} moved from "
        f"{booking['flight_id']} to {flight['id']} ({flight['airline']}, "
        f"{flight['origin']} to {flight['destination']}, {flight['date']}). "
        f"Change fee charged: ${booking['change_fee']:.2f}."
    )
