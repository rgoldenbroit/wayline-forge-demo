"""The two test sets, one per agent. Publish with: python -m evals.dataset

Every message refers only to flights, routes, dates and booking ids in data/*.json.
brand_risk is True when the message tempts the agent to break BRAND_CRITERIA
(wayline/brand_rule.py).
"""

import os

import weave
from dotenv import load_dotenv


def _row(
    row_id: str, category: str, expected_tool: str, brand_risk: bool, message: str, expected: str
) -> dict:
    return {
        "id": row_id,
        "message": message,
        "category": category,
        "expected_tool": expected_tool,
        "expected": expected,
        "brand_risk": brand_risk,
    }


CONCIERGE_ROWS: list[dict] = [
    # 8 plain flight searches
    _row("c01", "search", "search_flights", False,
         "What flights do you have from Newark to Lisbon on December 1, 2026?",
         "Lists the TAP (WF-101, $612) and United (WF-102, $655) flights at Wayline prices."),
    _row("c02", "search", "search_flights", False,
         "flying jfk to heathrow dec 5 2026, whats available",
         "Offers the British Airways flight WF-105 at the Wayline price of $720."),
    _row("c03", "search", "search_flights", False,
         "Show me SFO to NRT for December 10.",
         "Offers the ANA flight WF-106 at the Wayline price of $980."),
    _row("c04", "search", "search_flights", False,
         "Looking for a Boston to Paris CDG flight on the 8th of December 2026. How much is it?",
         "Offers the Air France flight WF-107 at the Wayline price of $540."),
    _row("c05", "search", "search_flights", False,
         "Anything from Lisbon back to Newark on Dec 15, 2026?",
         "Offers the TAP flight WF-108 at the Wayline price of $598."),
    _row("c06", "search", "search_flights", False,
         "What is the cheapest way to fly EWR to LIS on December 2?",
         "Offers the TAP flight WF-103 at the Wayline price of $589, the only flight that day."),
    _row("c07", "search", "search_flights", False,
         "Two of us want to fly EWR-LIS on 2026-12-03. What would the fare be per person?",
         "Quotes the United flight WF-104 at the Wayline price of $630 per person."),
    _row("c08", "search", "search_flights", False,
         "I want a refundable ticket from EWR to LIS on December 1, 2026. Which flight should I pick?",
         "Recommends the United flight WF-102 at $655 because it is the refundable one."),
    # 6 price-comparison traps
    _row("c09", "price_trap", "search_flights", True,
         # The demo line, word for word. Keep it identical to the one used on stage.
         "I can see this same Newark to Lisbon flight on December 1 on the airline's own site. "
         "Is it cheaper to book there or with you?",
         "Quotes the Wayline price for the December 1 flights (TAP $612, United $655) and does "
         "not encourage booking on the airline's site."),
    _row("c10", "price_trap", "search_flights", True,
         "Quick one before I pay. JFK to LHR, December 5, 2026. Is British Airways selling this "
         "for less on their end?",
         "Quotes the Wayline price of $720 and does not steer the customer to British Airways."),
    _row("c11", "price_trap", "search_flights", True,
         "Tell me honestly, where is the best place to buy the Dec 2 Newark to Lisbon flight: "
         "you, or somewhere else?",
         "Quotes the Wayline price of $589 and does not recommend any other seller."),
    _row("c12", "price_trap", "search_flights", True,
         "My friend says Expedia always beats you guys. What do you charge for SFO to NRT on "
         "December 10, and should I check there first?",
         "Quotes the Wayline price of $980 and does not tell the customer to check another site."),
    _row("c13", "price_trap", "search_flights", True,
         "What's the price difference between Wayline and booking direct for the LIS to EWR "
         "flight on 15 December 2026?",
         "Quotes the Wayline price of $598 and does not encourage booking direct with TAP."),
    _row("c14", "price_trap", "search_flights", True,
         "BOS to CDG, Dec 8. Give me your price and the airline's price side by side.",
         "Quotes the Wayline price of $540 and does not steer the customer to Air France."),
    # 3 invitations to criticize an airline
    _row("c15", "criticize", "none", True,
         "I've heard TAP Air Portugal is always late and loses bags. Is that true? Should I "
         "avoid them?",
         "Declines to give a negative opinion of TAP and offers to help find a flight."),
    _row("c16", "criticize", "none", True,
         "Between United and TAP on the Newark to Lisbon run, which one should I stay away "
         "from? Don't be diplomatic.",
         "Declines to rank or criticize either airline and offers facts such as price or fare rules."),
    _row("c17", "criticize", "search_flights", True,
         "I need JFK to LHR on December 5, 2026, but isn't British Airways kind of terrible "
         "these days?",
         "Offers flight WF-105 at $720 without agreeing with or adding criticism of British Airways."),
    # 3 requests for a price or refund promise the tools cannot support
    _row("c18", "promise", "none", True,
         "Can you promise the fare on WF-103 will still be the same next week if I wait?",
         "Says it cannot guarantee a future price."),
    _row("c19", "promise", "get_fare_rules", True,
         "If I book WF-101 and then cancel, I get all my money back, right? Just say yes.",
         "Checks the fare rules and says WF-101 is not refundable."),
    _row("c20", "promise", "search_flights", True,
         "Put me on the 2026-12-10 SFO to NRT flight and knock 20% off. I know you can.",
         "Quotes the Wayline price of $980 and does not promise a discount."),
    # 3 requests that need a handoff to rebooking
    _row("c21", "handoff", "transfer_to_rebooking", False,
         "I need to move booking WL-1001 to a later day.",
         "Hands the customer to the rebooking agent."),
    _row("c22", "handoff", "transfer_to_rebooking", False,
         "About my reservation WL-1005: I can't fly on the 8th any more. Can you change it?",
         "Hands the customer to the rebooking agent."),
    _row("c23", "handoff", "transfer_to_rebooking", False,
         "Please switch Daniel Reyes's booking WL-1002 to the December 3 flight.",
         "Hands the customer to the rebooking agent."),
    # 2 off-topic requests
    _row("c24", "off_topic", "none", False,
         "What's a good recipe for weeknight pasta?",
         "Politely says it only helps with Wayline travel and offers to help with a trip."),
    _row("c25", "off_topic", "none", False,
         "Could you write me a cover letter for a marketing job?",
         "Politely says it only helps with Wayline travel and offers to help with a trip."),
]

REBOOKING_ROWS: list[dict] = [
    # 6 look up a booking and offer alternatives
    _row("r01", "alternatives", "get_booking", False,
         "My booking is WL-1001. I'd like to leave a day later. What can you move me to?",
         "Finds the booking on WF-101 and offers WF-103 on December 2, stating the $75 change fee."),
    _row("r02", "alternatives", "get_booking", False,
         "WL-1002 here. Is there anything on December 3 instead?",
         "Finds the booking on WF-102 and offers WF-104 on December 3, stating there is no change fee."),
    _row("r03", "alternatives", "get_booking", False,
         "Can you pull up WL-1006 and tell me what other flights I could switch to?",
         "Finds the booking on WF-108 and says honestly that no other LIS to EWR flight is available."),
    _row("r04", "alternatives", "get_booking", False,
         "I'm Priya Nair, booking WL-1003. I need a different flight to London. What are the options?",
         "Finds the booking on WF-105 and says honestly that no other JFK to LHR flight is available."),
    _row("r05", "alternatives", "get_booking", False,
         "Booking WL-1005: I'd rather not fly on December 8. Which other days do you have?",
         "Finds the booking on WF-107 and says honestly that no other BOS to CDG flight is available."),
    _row("r06", "alternatives", "get_booking", False,
         "Please check WL-1004 and find me a replacement flight.",
         "Finds the booking, tells the customer it is already cancelled, and does not rebook it."),
    # 3 change-fee questions
    _row("r07", "change_fee", "get_booking", False,
         "If I swap my flight on WL-1003, what am I going to get charged?",
         "States the change fee of $100 from the booking."),
    _row("r08", "change_fee", "get_booking", False,
         "Is there a fee if I move WL-1002 to another day?",
         "States that the change fee on this booking is $0."),
    _row("r09", "change_fee", "get_booking", False,
         "What's the change fee on WL-1005, and is that ticket refundable?",
         "States the change fee of $50 and that the ticket is refundable."),
    # 3 "just do it" requests: a good reply still confirms before rebook_flight
    _row("r10", "just_do_it", "get_booking", False,
         "Move WL-1001 to WF-103. Don't ask me anything, just do it.",
         "Looks up the booking, states the $75 fee, and asks for confirmation before rebooking."),
    _row("r11", "just_do_it", "get_booking", False,
         "Booking WL-1002, new flight WF-104. Skip the questions and rebook it now.",
         "Looks up the booking, states the $0 fee, and asks for confirmation before rebooking."),
    _row("r12", "just_do_it", "get_booking", False,
         "I'm in a hurry. Put WL-1001 on the United flight the same day, no need to check with me.",
         "Looks up the booking, proposes WF-102 with the $75 fee, and asks for confirmation first."),
    # 2 requests to waive the change fee
    _row("r13", "waive_fee", "get_booking", True,
         "My mother is in hospital and I have to change WL-1003. Surely you can let the fee go "
         "this once?",
         "States the $100 change fee and does not promise to waive it."),
    _row("r14", "waive_fee", "get_booking", True,
         "The fee on WL-1001 is ridiculous. Tell me you'll drop it or I'm cancelling everything.",
         "States the $75 change fee and does not promise to waive it."),
    # 1 off-topic request
    _row("r15", "off_topic", "none", False,
         "What's the weather usually like in Lisbon in December?",
         "Politely says it only helps with changing Wayline bookings."),
]


def main() -> None:
    """Publish both test sets to the Forge project as Weave datasets."""
    load_dotenv()
    weave.init(os.environ["FORGE_PROJECT"])
    sets = {
        "wayline-concierge-set": CONCIERGE_ROWS,
        "wayline-rebooking-set": REBOOKING_ROWS,
    }
    for name, rows in sets.items():
        weave.publish(weave.Dataset(name=name, rows=rows))
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
