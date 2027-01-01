"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    PRICE      the one-time price in US dollars
    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the payment unlocks (shown on the offer); keep each line short
    CAPS       fair-use limits for lifetime buyers per month (none here: nothing in the app has a cost per use)
"""
PRICE = 39
APP_NAME = "Dealcraft"
FREE = ["All eight programs, drills, exams and certificates", "Labs, case files, the Library, Pitch Clinic and Deal Day",
        "Two Deal Table deals, two hands each, and a buyer for your own numbers", "Your own deal: the planner for a real negotiation",
        "The Deal Desk: ten open deals, proposals, follow-ups, contract check, reviews, day rate"]
PAID = ["178 recordings: the course read aloud, 7 hours",
        "Four more Deal Table opponents: software, distribution, buying and construction",
        "A second hand at each of them, with other interests behind it", "Room for 30 open deals on the Deal Desk instead of ten"]
CAPS = {}
FREE_CAPS = {}
