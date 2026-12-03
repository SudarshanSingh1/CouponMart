"""Idempotent Neon PostgreSQL marketplace catalog seeder and promotional entitlement initializer.

This module populates 126 CouponMart promotional entitlement offers (14 across each of
the 9 existing marketplace departments) linked exclusively to existing categories,
brands, catalog products, and the owner-designated single catalog seller account
(``sudarshankushwaha1435@gmail.com``).

Strict integrity rules enforced:
- Creates ZERO duplicate categories or brands.
- Issues CouponMart-managed internal promotional entitlements (``INTERNAL_ENTITLEMENT`` /
  ``PROMO_ENTITLEMENT``) rather than fabricating external third-party merchant codes.
- Keeps internal entitlement stock strictly separated from merchant CSV voucher stock
  (``REAL`` / ``ENCRYPTED_CODE_VAULT``).
- Leaves historical merchant listings (IDs 10, 11) and unrelated user records untouched.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from decimal import Decimal
from typing import Iterable, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.security import encrypt_coupon_code, hash_coupon_code, mask_coupon_code_hint
from app.models.catalog import Brand, CatalogProduct, Category
from app.models.commerce import Order, OrderItem
from app.models.marketplace import (
    CouponDefinition,
    CouponInventoryItem,
    CouponListing,
    PromoEntitlement,
    SellerProfile,
)
from app.models.user import User
from app.utils.datetime_utils import ensure_utc, utcnow

DEFAULT_DESIGNATED_SHOWCASE_EMAIL = "sudarshankushwaha1435@gmail.com"


@dataclass(frozen=True)
class ShowcaseOfferSpec:
    slug: str
    dept_slug: str
    sub_slug: str
    brand_slug: str
    title: str
    short_description: str
    coupon_type: str
    offer_format: str
    face_value: Decimal
    selling_price: Decimal
    discount_badge_text: str
    expires_in_days: int
    usage_restrictions: str
    min_purchase_amount: Optional[Decimal] = None


def _pct_selling_price(face_value: int, discount_pct: int) -> Decimal:
    """Return an exact two-decimal price matching an integer discount percentage."""
    val = Decimal(face_value) * (Decimal(100 - discount_pct) / Decimal(100))
    return val.quantize(Decimal("0.01"))


# Nine departments x 14 offers = 126 showcase catalog entries spanning every
# subcategory, all 14 approved brands, all 4 coupon_types, and all 11 offer_formats.
def build_showcase_specs() -> list[ShowcaseOfferSpec]:
    # Each department template supplies 14 varied entries using authentic categories/brands
    # without inventing merchant coupon codes or repeating titles/slugs.
    dept_configs: list[dict] = [
        {
            "dept": "electronics-tech",
            "subs": ("mobiles-accessories", "laptops-audio"),
            "entries": [
                (
                    "amazon",
                    "Amazon Smartphone Upgrade Flat Voucher",
                    "Flat savings on smartphone accessories and fast chargers.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1500,
                    15,
                    "Flat ₹225 Off",
                    75,
                ),
                (
                    "flipkart",
                    "Flipkart Big Tech Electronics E-Card",
                    "Fixed-value electronics gift voucher tier for tablets and gadgets.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2000,
                    10,
                    "10% OFF",
                    90,
                ),
                (
                    "amazon",
                    "Amazon Audio & Buds Percentage Deal",
                    "Percentage discount offer on wireless earbuds and speakers.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    2400,
                    25,
                    "25% OFF",
                    45,
                ),
                (
                    "flipkart",
                    "Flipkart Tech Cashback Pass",
                    "Cashback offer for laptop bags and docking hubs.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1200,
                    20,
                    "20% Cashback",
                    30,
                ),
                (
                    "amazon",
                    "Amazon Mobile Cases Two-Pack BOGO Promo",
                    "Buy-one-get-one offer on protective cases and screen guards.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    800,
                    50,
                    "Buy 1 Get 1",
                    60,
                ),
                (
                    "flipkart",
                    "Flipkart Tech Category Weekend Promo",
                    "Category-wide electronics discount on cables and webcams.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    1000,
                    20,
                    "20% Tech Off",
                    110,
                ),
                (
                    "amazon",
                    "Amazon Echo & Smart Devices Brand Promo",
                    "Brand-specific savings on smart home audio hardware.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    3000,
                    15,
                    "15% Brand Deal",
                    120,
                ),
                (
                    "flipkart",
                    "Flipkart Mechanical Keyboard Product Offer",
                    "Product-specific coupon for mechanical keyboards.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    2500,
                    30,
                    "30% Product Off",
                    85,
                ),
                (
                    "amazon",
                    "Amazon Device Protection Plan Service Offer",
                    "Subscription service offer on extended gadget care coverage.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1800,
                    35,
                    "35% Service Off",
                    130,
                ),
                (
                    "flipkart",
                    "Flipkart 48-Hour Laptop Flash Deal",
                    "Limited-period promotional offer for USB-C hubs and sleeves.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    1600,
                    40,
                    "Limited 40% Off",
                    25,
                ),
                (
                    "amazon",
                    "Amazon Festive Tech Value Bundle",
                    "Special promotional voucher for desk setup gear.",
                    "GIFT_CARD",
                    "SPECIAL_PROMOTIONAL",
                    5000,
                    12,
                    "Special 12% Off",
                    150,
                ),
                (
                    "flipkart",
                    "Flipkart Portable SSD Flat Savings Voucher",
                    "Flat discount coupon for external storage drives.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    4000,
                    15,
                    "Flat ₹600 Off",
                    95,
                ),
                (
                    "amazon",
                    "Amazon Noise-Cancelling Headphones Cashback",
                    "Cashback voucher for over-ear Bluetooth headphones.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    3500,
                    20,
                    "20% Cashback",
                    65,
                ),
                (
                    "flipkart",
                    "Flipkart Powerbank Dual-Unit Percentage Offer",
                    "Percentage savings on fast-charging travel powerbanks.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    2000,
                    30,
                    "30% OFF",
                    50,
                ),
            ],
        },
        {
            "dept": "fashion-lifestyle",
            "subs": ("apparel-footwear", "beauty-personal-care"),
            "entries": [
                (
                    "myntra",
                    "Myntra Wardrobe Refresh Flat Voucher",
                    "Flat discount coupon on ethnic and casual apparel.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1200,
                    25,
                    "Flat ₹300 Off",
                    70,
                ),
                (
                    "nykaa",
                    "Nykaa Skincare Regime Percentage Pass",
                    "Percentage discount offer on cleansers and serums.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    1600,
                    25,
                    "25% OFF",
                    55,
                ),
                (
                    "ajio",
                    "AJIO Sneakers & Streetwear Fixed E-Card",
                    "Fixed-value fashion gift voucher for activewear lines.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2500,
                    12,
                    "12% OFF",
                    100,
                ),
                (
                    "myntra",
                    "Myntra Style Club Cashback Pass",
                    "Cashback offer on footwear and seasonal outerwear.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    2000,
                    15,
                    "15% Cashback",
                    80,
                ),
                (
                    "nykaa",
                    "Nykaa Sheet Mask & Lip Care BOGO Offer",
                    "Buy-one-get-one offer for daily personal care.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    900,
                    50,
                    "Buy 1 Get 1",
                    40,
                ),
                (
                    "ajio",
                    "AJIO Apparel & Denim Category Discount",
                    "Category-specific offer on denim and linen shirts.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    1800,
                    30,
                    "30% Fashion Off",
                    115,
                ),
                (
                    "nykaa",
                    "Nykaa Luxe Grooming Brand Offer",
                    "Brand-specific savings on fragrances and hair tools.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    3000,
                    20,
                    "20% Brand Deal",
                    125,
                ),
                (
                    "myntra",
                    "Myntra Running Shoes Product Offer Format",
                    "Product-specific coupon targeting athletic running shoes.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    3200,
                    25,
                    "25% Product Off",
                    85,
                ),
                (
                    "nykaa",
                    "Nykaa Salon Consultation Service Pass",
                    "Service pass offer for beauty styling appointments.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1500,
                    40,
                    "40% Service Off",
                    105,
                ),
                (
                    "ajio",
                    "AJIO Midnight Style Drop Limited Deal",
                    "Limited-period promotional offer for seasonal hoodies and totes.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    1400,
                    35,
                    "Limited 35% Off",
                    22,
                ),
                (
                    "myntra",
                    "Myntra End-of-Season Special Promo",
                    "Special promotional voucher for formal menswear.",
                    "CASHBACK_VOUCHER",
                    "SPECIAL_PROMOTIONAL",
                    4000,
                    15,
                    "Special 15% Off",
                    140,
                ),
                (
                    "nykaa",
                    "Nykaa Hair Serum Fixed-Value Card",
                    "Fixed-value beauty e-card for hair care essentials.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1000,
                    10,
                    "10% OFF",
                    95,
                ),
                (
                    "ajio",
                    "AJIO Athleisure Tracksuit Percentage Offer",
                    "Percentage savings on cotton joggers and training tees.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    2200,
                    30,
                    "30% OFF",
                    62,
                ),
                (
                    "amazon",
                    "Amazon Luggage & Travel Backpack Flat Deal",
                    "Flat discount on cabin trolleys and laptop backpacks.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    2800,
                    20,
                    "Flat ₹560 Off",
                    88,
                ),
            ],
        },
        {
            "dept": "food-dining",
            "subs": ("food-delivery", "restaurants-cafes"),
            "entries": [
                (
                    "zomato",
                    "Zomato Evening Cravings Flat Voucher",
                    "Flat discount offer for dinner food delivery orders.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    500,
                    30,
                    "Flat ₹150 Off",
                    42,
                ),
                (
                    "swiggy",
                    "Swiggy Gourmet Feast Percentage Coupon",
                    "Percentage discount offer on weekend combo meals.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    800,
                    40,
                    "40% OFF",
                    38,
                ),
                (
                    "zomato",
                    "Zomato Dining Out Fixed-Value Gift Card",
                    "Fixed-value dining card for partner restaurants.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1500,
                    12,
                    "12% OFF",
                    90,
                ),
                (
                    "swiggy",
                    "Swiggy One Super Saver Cashback Pass",
                    "Cashback voucher on food delivery and cloud kitchens.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    600,
                    25,
                    "25% Cashback",
                    50,
                ),
                (
                    "zomato",
                    "Zomato Artisan Pizza BOGO Deal",
                    "Buy-one-get-one offer on wood-fired pizza orders.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    700,
                    50,
                    "Buy 1 Get 1",
                    33,
                ),
                (
                    "swiggy",
                    "Swiggy Cafe & Bakery Category Deal",
                    "Category-specific offer on specialty coffee and pastries.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    450,
                    20,
                    "20% Dining Off",
                    72,
                ),
                (
                    "zomato",
                    "Zomato Partner Kitchen Brand Discount",
                    "Brand-specific dining voucher format for multi-city restaurants.",
                    "DISCOUNT_CODE",
                    "BRAND_DISCOUNT",
                    1000,
                    25,
                    "25% Brand Deal",
                    84,
                ),
                (
                    "swiggy",
                    "Swiggy Family Biryani Box Product Offer",
                    "Product-specific meal offer on family-size party packs.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    900,
                    30,
                    "30% Product Off",
                    58,
                ),
                (
                    "zomato",
                    "Zomato Priority Delivery Plan Service Pass",
                    "Subscription service offer for dining perks and waived fees.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    600,
                    50,
                    "50% Plan Off",
                    110,
                ),
                (
                    "swiggy",
                    "Swiggy Match-Day Rush Limited Promo",
                    "Limited-period promotional discount format for live snack hours.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    500,
                    40,
                    "Limited 40% Off",
                    21,
                ),
                (
                    "zomato",
                    "Zomato Weekend Brunch Special Promo",
                    "Special promotional voucher for Sunday brunch tables.",
                    "CASHBACK_VOUCHER",
                    "SPECIAL_PROMOTIONAL",
                    1200,
                    25,
                    "Special 25% Off",
                    96,
                ),
                (
                    "swiggy",
                    "Swiggy Breakfast Tiffin Fixed Voucher",
                    "Fixed-value meal card for morning cafe takeaways.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    400,
                    15,
                    "15% OFF",
                    68,
                ),
                (
                    "zomato",
                    "Zomato Late-Night Dessert Flat Savings",
                    "Flat discount on ice creams and dessert parlors.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    400,
                    25,
                    "Flat ₹100 Off",
                    49,
                ),
                (
                    "swiggy",
                    "Swiggy Office Lunch Combo Percentage Deal",
                    "Percentage discount offer on weekday bowl combos.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    600,
                    35,
                    "35% OFF",
                    64,
                ),
            ],
        },
        {
            "dept": "travel-hospitality",
            "subs": ("flights-hotels", "rides-transit"),
            "entries": [
                (
                    "makemytrip",
                    "MakeMyTrip Domestic Flight Flat Savings",
                    "Flat discount offer on round-trip domestic airfares.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    5000,
                    20,
                    "Flat ₹1,000 Off",
                    95,
                ),
                (
                    "uber",
                    "Uber Airport Shuttle Percentage Voucher",
                    "Percentage discount on scheduled airport cab rides.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    800,
                    25,
                    "25% OFF",
                    60,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Holiday Stay Fixed E-Gift Card",
                    "Fixed-value hotel booking gift voucher for stays.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    4000,
                    15,
                    "15% OFF",
                    120,
                ),
                (
                    "uber",
                    "Uber Intercity Cashback Pass",
                    "Cashback voucher for outstation commuter trips.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1500,
                    20,
                    "20% Cashback",
                    75,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Resort Stay Bonus Night BOGO",
                    "Buy-one-get-one stay credit offer for weekend getaways.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    6000,
                    50,
                    "Buy 1 Get 1",
                    85,
                ),
                (
                    "uber",
                    "Uber Daily Metro & Cab Category Deal",
                    "Category-specific commuter discount on city rides.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    500,
                    30,
                    "30% Transit Off",
                    55,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Boutique Hotels Brand Offer",
                    "Brand-specific hospitality discount on curated stays.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    3500,
                    20,
                    "20% Brand Deal",
                    110,
                ),
                (
                    "uber",
                    "Uber Premier Sedan Ride Product Offer",
                    "Product-specific ride discount for business pickups.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    1000,
                    30,
                    "30% Ride Off",
                    48,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Zero-Convenience Service Pass",
                    "Service fee waiver offer waiving booking fees on rail and bus tickets.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1200,
                    40,
                    "40% Service Off",
                    130,
                ),
                (
                    "uber",
                    "Uber Monsoon Commute Limited Period Deal",
                    "Limited-period promotional ride voucher format during peak hours.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    600,
                    35,
                    "Limited 35% Off",
                    24,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Long-Weekend Special Promo",
                    "Special promotional voucher for heritage hill stays.",
                    "CASHBACK_VOUCHER",
                    "SPECIAL_PROMOTIONAL",
                    4500,
                    20,
                    "Special 20% Off",
                    145,
                ),
                (
                    "uber",
                    "Uber Gift Ride Fixed-Value Card",
                    "Fixed-value transit card for shared family ride credits.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1000,
                    10,
                    "10% OFF",
                    105,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Bus & Sleeper Coach Flat Deal",
                    "Flat discount on overnight intercity sleeper bookings.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1200,
                    25,
                    "Flat ₹300 Off",
                    72,
                ),
                (
                    "uber",
                    "Uber Auto & Bike Pack Percentage Offer",
                    "Percentage savings on short daily last-mile trips.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    400,
                    30,
                    "30% OFF",
                    52,
                ),
            ],
        },
        {
            "dept": "entertainment-ott",
            "subs": ("streaming-plans", "movies-events"),
            "entries": [
                (
                    "bookmyshow",
                    "BookMyShow IMAX Tickets Flat Voucher",
                    "Flat discount offer on weekend multiplex bookings.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    800,
                    25,
                    "Flat ₹200 Off",
                    64,
                ),
                (
                    "netflix",
                    "Netflix Mobile & HD Plan Percentage Deal",
                    "Percentage discount offer on monthly OTT streaming.",
                    "SUBSCRIPTION_CODE",
                    "PERCENTAGE_DISCOUNT",
                    600,
                    30,
                    "30% OFF",
                    82,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Cinema Gift Pass Fixed Value",
                    "Fixed-value entertainment gift card for movie lovers.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1000,
                    15,
                    "15% OFF",
                    112,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Live Comedy Cashback Offer",
                    "Cashback voucher on stand-up and theater tickets.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1200,
                    20,
                    "20% Cashback",
                    74,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Friday Movie BOGO Offer",
                    "Buy-one-get-one ticket offer for weekend premieres.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    900,
                    50,
                    "Buy 1 Get 1",
                    46,
                ),
                (
                    "netflix",
                    "Netflix Family OTT Category Pass",
                    "Category-specific streaming savings format for UHD households.",
                    "SUBSCRIPTION_CODE",
                    "CATEGORY_DISCOUNT",
                    1500,
                    20,
                    "20% OTT Off",
                    102,
                ),
                (
                    "netflix",
                    "Netflix Annual Streaming Brand Pass",
                    "Brand-specific entertainment credit offer for subscribers.",
                    "SUBSCRIPTION_CODE",
                    "BRAND_DISCOUNT",
                    2400,
                    25,
                    "25% Brand Deal",
                    136,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Gourmet Popcorn Product Offer",
                    "Product-specific snack combo voucher with movie seats.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    500,
                    30,
                    "30% Combo Off",
                    54,
                ),
                (
                    "netflix",
                    "Netflix Ad-Free 4K Tier Service Offer",
                    "Subscription service offer for multi-device streaming.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1000,
                    35,
                    "35% Service Off",
                    94,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Concert Early-Bird Limited Deal",
                    "Limited-period promotional offer for music festival passes.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    2000,
                    25,
                    "Limited 25% Off",
                    28,
                ),
                (
                    "netflix",
                    "Netflix Binge Weekend Special Promotional",
                    "Special promotional voucher for annual streaming passes.",
                    "SUBSCRIPTION_CODE",
                    "SPECIAL_PROMOTIONAL",
                    1200,
                    40,
                    "Special 40% Off",
                    122,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Event Pass Fixed Gift Card",
                    "Fixed-value digital card for sports & theater shows.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1500,
                    10,
                    "10% OFF",
                    88,
                ),
                (
                    "bookmyshow",
                    "BookMyShow Indie Film Festival Flat Deal",
                    "Flat discount offer on curated regional film screenings.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    600,
                    25,
                    "Flat ₹150 Off",
                    61,
                ),
                (
                    "netflix",
                    "Netflix Student Streaming Bundle Percentage",
                    "Percentage discount offer for single-screen plans.",
                    "SUBSCRIPTION_CODE",
                    "PERCENTAGE_DISCOUNT",
                    500,
                    20,
                    "20% OFF",
                    79,
                ),
            ],
        },
        {
            "dept": "grocery-essentials",
            "subs": ("quick-commerce", "home-living"),
            "entries": [
                (
                    "bigbasket",
                    "BigBasket Weekly Basket Flat Savings",
                    "Flat discount offer on fresh produce and pantry staples.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1500,
                    20,
                    "Flat ₹300 Off",
                    58,
                ),
                (
                    "swiggy",
                    "Swiggy Instamart 10-Min Percentage Deal",
                    "Percentage discount offer on dairy and snacks.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    600,
                    25,
                    "25% OFF",
                    44,
                ),
                (
                    "bigbasket",
                    "BigBasket Monthly Pantry Fixed E-Voucher",
                    "Fixed-value grocery gift card for households.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2500,
                    12,
                    "12% OFF",
                    108,
                ),
                (
                    "amazon",
                    "Amazon Fresh Pantry Cashback Pass",
                    "Cashback voucher on household cleaners and detergents.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1200,
                    15,
                    "15% Cashback",
                    82,
                ),
                (
                    "bigbasket",
                    "BigBasket Cold-Pressed Oils BOGO Deal",
                    "Buy-one-get-one staple offer on organic pantry bottles.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    800,
                    50,
                    "Buy 1 Get 1",
                    39,
                ),
                (
                    "flipkart",
                    "Flipkart Home & Kitchen Decor Category Deal",
                    "Category-specific offer on cookware and bedsheets.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    1800,
                    30,
                    "30% Home Off",
                    118,
                ),
                (
                    "bigbasket",
                    "BigBasket Organic Staples Brand Promo",
                    "Brand-specific grocery savings on millets and pulses.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    1000,
                    20,
                    "20% Brand Deal",
                    92,
                ),
                (
                    "amazon",
                    "Amazon Air Fryer & Kettle Product Offer",
                    "Product-specific savings on compact kitchen appliances.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    3000,
                    25,
                    "25% Product Off",
                    104,
                ),
                (
                    "bigbasket",
                    "BigBasket Smart Delivery Slot Service Pass",
                    "Service fee waiver offer waiving quick-delivery fees on daily slots.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    500,
                    40,
                    "40% Service Off",
                    126,
                ),
                (
                    "swiggy",
                    "Swiggy Instamart Flash Pantry Limited Deal",
                    "Limited-period promotional discount format for morning essentials.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    700,
                    30,
                    "Limited 30% Off",
                    19,
                ),
                (
                    "amazon",
                    "Amazon Home Organization Special Promo",
                    "Special promotional voucher for storage & organizers.",
                    "CASHBACK_VOUCHER",
                    "SPECIAL_PROMOTIONAL",
                    2000,
                    20,
                    "Special 20% Off",
                    132,
                ),
                (
                    "bigbasket",
                    "BigBasket Gourmet Coffee Fixed E-Card",
                    "Fixed-value e-voucher for artisanal coffee and tea.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1000,
                    15,
                    "15% OFF",
                    77,
                ),
                (
                    "flipkart",
                    "Flipkart LED Lamps & Bedding Flat Deal",
                    "Flat discount offer on warm lighting and cotton linen.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1600,
                    25,
                    "Flat ₹400 Off",
                    99,
                ),
                (
                    "bigbasket",
                    "BigBasket Fruit & Salad Box Percentage Off",
                    "Percentage discount offer on farm-packed greens.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    800,
                    25,
                    "25% OFF",
                    51,
                ),
            ],
        },
        {
            "dept": "education-learning",
            "subs": ("online-courses", "online-courses"),
            "entries": [
                (
                    "udemy",
                    "Udemy Full-Stack Bootcamp Flat Voucher",
                    "Flat discount coupon on software engineering courses.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    3000,
                    40,
                    "Flat ₹1,200 Off",
                    102,
                ),
                (
                    "udemy",
                    "Udemy Cloud Architect Percentage Offer",
                    "Percentage discount on AWS and Kubernetes prep tracks.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    2400,
                    50,
                    "50% OFF",
                    90,
                ),
                (
                    "udemy",
                    "Udemy Learning Credits Fixed E-Voucher",
                    "Fixed-value learning credit for skill certifications.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2000,
                    20,
                    "20% OFF",
                    140,
                ),
                (
                    "amazon",
                    "Amazon Kindle E-Books Cashback Pass",
                    "Cashback voucher on technical manuals and study guides.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    800,
                    25,
                    "25% Cashback",
                    85,
                ),
                (
                    "udemy",
                    "Udemy Two-Course Skill Bundle BOGO Offer",
                    "Buy-one-get-one offer on curated multi-course learning bundles.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    1600,
                    50,
                    "Buy 1 Get 1",
                    72,
                ),
                (
                    "udemy",
                    "Udemy Data Science Category Pass",
                    "Category-specific course discount format for Python and ML.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    2000,
                    35,
                    "35% Course Off",
                    118,
                ),
                (
                    "udemy",
                    "Udemy Creator Labs Brand Discount",
                    "Brand-specific educational offer for career tracks.",
                    "SUBSCRIPTION_CODE",
                    "BRAND_DISCOUNT",
                    2500,
                    30,
                    "30% Brand Deal",
                    128,
                ),
                (
                    "udemy",
                    "Udemy UI/UX Systems Course Offer",
                    "Product-specific course voucher for design systems.",
                    "DISCOUNT_CODE",
                    "PRODUCT_OFFER",
                    1800,
                    40,
                    "40% Course Off",
                    77,
                ),
                (
                    "udemy",
                    "Udemy Pro Monthly Lab Access Service Offer",
                    "Subscription service offer for hands-on coding sandboxes.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1500,
                    30,
                    "30% Plan Off",
                    150,
                ),
                (
                    "udemy",
                    "Udemy Upskill Sprint Limited Period Offer",
                    "Limited-period promotional offer for exam prep.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    1200,
                    50,
                    "Limited 50% Off",
                    26,
                ),
                (
                    "udemy",
                    "Udemy Career Transition Special Promo",
                    "Special promotional voucher for multi-course learners.",
                    "SUBSCRIPTION_CODE",
                    "SPECIAL_PROMOTIONAL",
                    3600,
                    25,
                    "Special 25% Off",
                    136,
                ),
                (
                    "flipkart",
                    "Flipkart Academic Study Desk Fixed E-Card",
                    "Fixed-value e-voucher for student study accessories.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1500,
                    15,
                    "15% OFF",
                    94,
                ),
                (
                    "udemy",
                    "Udemy SQL & Analytics Flat Deal",
                    "Flat discount offer on business analytics workshops.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    2000,
                    45,
                    "Flat ₹900 Off",
                    81,
                ),
                (
                    "udemy",
                    "Udemy Cybersecurity Workshop Percentage Off",
                    "Percentage savings on network security fundamentals.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    2800,
                    40,
                    "40% OFF",
                    68,
                ),
            ],
        },
        {
            "dept": "finance-services",
            "subs": ("utility-bill-pay", "utility-bill-pay"),
            "entries": [
                (
                    "amazon",
                    "Amazon Pay Electricity Bill Flat Saver",
                    "Flat discount offer on monthly utility bill payments.",
                    "CASHBACK_VOUCHER",
                    "FLAT_DISCOUNT",
                    1000,
                    15,
                    "Flat ₹150 Off",
                    66,
                ),
                (
                    "amazon",
                    "Amazon Broadband Recharge Percentage Deal",
                    "Percentage savings on fiber internet bill settlements.",
                    "CASHBACK_VOUCHER",
                    "PERCENTAGE_DISCOUNT",
                    1200,
                    15,
                    "15% OFF",
                    78,
                ),
                (
                    "flipkart",
                    "Flipkart Gift Pay Wallet Fixed Card",
                    "Fixed-value wallet credit voucher for utility top-ups.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2000,
                    10,
                    "10% OFF",
                    125,
                ),
                (
                    "amazon",
                    "Amazon FASTag & Fuel Cashback Pass",
                    "Cashback offer on monthly highway toll & fuel recharges.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1000,
                    20,
                    "20% Cashback",
                    90,
                ),
                (
                    "uber",
                    "Uber Wallet Rider Credits BOGO Deal",
                    "Buy-one-get-one offer on weekday commuter ride passes.",
                    "CASHBACK_VOUCHER",
                    "BOGO_OFFER",
                    600,
                    50,
                    "Buy 1 Get 1",
                    52,
                ),
                (
                    "amazon",
                    "Amazon Prepaid Mobile Recharge Category Deal",
                    "Category-specific offer on 84-day prepaid packs.",
                    "CASHBACK_VOUCHER",
                    "CATEGORY_DISCOUNT",
                    800,
                    15,
                    "15% Bill Off",
                    104,
                ),
                (
                    "amazon",
                    "Amazon Pay Concierge Brand Pass",
                    "Brand-specific financial services reward offer on partner billers.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    2500,
                    12,
                    "12% Brand Deal",
                    116,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Forex & Lounge Service Offer",
                    "Product-specific travel finance voucher for lounges.",
                    "GIFT_CARD",
                    "PRODUCT_OFFER",
                    1500,
                    20,
                    "20% Lounge Off",
                    84,
                ),
                (
                    "amazon",
                    "Amazon Cloud Document Vault Service Pass",
                    "Subscription service offer on annual cloud backups.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    1000,
                    30,
                    "30% Service Off",
                    142,
                ),
                (
                    "flipkart",
                    "Flipkart Bill-Pay Weekend Limited Promo",
                    "Limited-period promotional cashback format on gas & water bills.",
                    "CASHBACK_VOUCHER",
                    "LIMITED_PERIOD",
                    1000,
                    25,
                    "Limited 25% Off",
                    23,
                ),
                (
                    "amazon",
                    "Amazon Annual Prime Utility Special Promo",
                    "Special promotional voucher for recurring payments.",
                    "CASHBACK_VOUCHER",
                    "SPECIAL_PROMOTIONAL",
                    1800,
                    20,
                    "Special 20% Off",
                    134,
                ),
                (
                    "makemytrip",
                    "MakeMyTrip Transit Forex Card Fixed Voucher",
                    "Fixed-value travel forex credit for international trips.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    5000,
                    10,
                    "10% OFF",
                    128,
                ),
                (
                    "amazon",
                    "Amazon DTH Annual Plan Flat Cashback",
                    "Flat savings on yearly DTH cable & fiber renewals.",
                    "CASHBACK_VOUCHER",
                    "FLAT_DISCOUNT",
                    2000,
                    15,
                    "Flat ₹300 Off",
                    91,
                ),
                (
                    "flipkart",
                    "Flipkart Digital Gold Fee Saver Percentage",
                    "Percentage fee-waiver offer on recurring utility autopay.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    1000,
                    20,
                    "20% OFF",
                    73,
                ),
            ],
        },
        {
            "dept": "gaming-digital",
            "subs": ("pc-console-topups", "pc-console-topups"),
            "entries": [
                (
                    "steam",
                    "Steam PC Wallet Flat Discount Voucher",
                    "Flat discount voucher for PC store wallet top-ups.",
                    "GIFT_CARD",
                    "FLAT_DISCOUNT",
                    2000,
                    15,
                    "Flat ₹300 Off",
                    95,
                ),
                (
                    "steam",
                    "Steam Indie Games Bundle Percentage Pass",
                    "Percentage discount offer on curated indie releases.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    1200,
                    30,
                    "30% OFF",
                    70,
                ),
                (
                    "steam",
                    "Steam INR Wallet Top-Up Fixed Card",
                    "Fixed-value digital wallet voucher for PC gamers.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    1000,
                    10,
                    "10% OFF",
                    120,
                ),
                (
                    "amazon",
                    "Amazon Gaming Top-Up Cashback Offer",
                    "Cashback voucher on digital software and store credits.",
                    "CASHBACK_VOUCHER",
                    "CASHBACK_OFFER",
                    1500,
                    20,
                    "20% Cashback",
                    88,
                ),
                (
                    "steam",
                    "Steam Co-Op DLC Two-Pack BOGO Deal",
                    "Buy-one-get-one offer on digital PC game expansion bundles.",
                    "DISCOUNT_CODE",
                    "BOGO_OFFER",
                    1000,
                    50,
                    "Buy 1 Get 1",
                    62,
                ),
                (
                    "flipkart",
                    "Flipkart Gaming Peripherals Category Deal",
                    "Category-specific offer on controllers and mousepads.",
                    "DISCOUNT_CODE",
                    "CATEGORY_DISCOUNT",
                    2500,
                    20,
                    "20% Gaming Off",
                    112,
                ),
                (
                    "steam",
                    "Steam Seasonal Sale Wallet Brand Offer",
                    "Brand-specific gaming wallet discount for PC titles.",
                    "GIFT_CARD",
                    "BRAND_DISCOUNT",
                    3000,
                    15,
                    "15% Brand Deal",
                    130,
                ),
                (
                    "steam",
                    "Steam Cloud Save & Workshop Product Offer",
                    "Product-specific discount on digital game add-ons.",
                    "SUBSCRIPTION_CODE",
                    "PRODUCT_OFFER",
                    800,
                    25,
                    "25% Product Off",
                    83,
                ),
                (
                    "udemy",
                    "Udemy Game Engine C# Unity Service Offer",
                    "Developer training service offer for game programming.",
                    "SUBSCRIPTION_CODE",
                    "SERVICE_OFFER",
                    2000,
                    40,
                    "40% Service Off",
                    145,
                ),
                (
                    "steam",
                    "Steam 72-Hour Flash Quest Limited Deal",
                    "Limited-period promotional voucher on action titles.",
                    "DISCOUNT_CODE",
                    "LIMITED_PERIOD",
                    1600,
                    35,
                    "Limited 35% Off",
                    20,
                ),
                (
                    "steam",
                    "Steam Winter Special Promotional Pass",
                    "Special promotional voucher for collector editions.",
                    "GIFT_CARD",
                    "SPECIAL_PROMOTIONAL",
                    4000,
                    20,
                    "Special 20% Off",
                    138,
                ),
                (
                    "amazon",
                    "Amazon Console Headset Fixed E-Voucher",
                    "Fixed-value hardware gift voucher for console gear.",
                    "GIFT_CARD",
                    "FIXED_VALUE_COUPON",
                    2500,
                    12,
                    "12% OFF",
                    101,
                ),
                (
                    "steam",
                    "Steam Strategy Classics Flat Deal",
                    "Flat discount offer on PC strategy game packs.",
                    "DISCOUNT_CODE",
                    "FLAT_DISCOUNT",
                    1000,
                    25,
                    "Flat ₹250 Off",
                    76,
                ),
                (
                    "flipkart",
                    "Flipkart RGB Mechanical Pad Percentage Deal",
                    "Percentage discount offer on gaming desk setups.",
                    "DISCOUNT_CODE",
                    "PERCENTAGE_DISCOUNT",
                    1500,
                    30,
                    "30% OFF",
                    69,
                ),
            ],
        },
    ]

    specs: list[ShowcaseOfferSpec] = []
    for cfg in dept_configs:
        dept = cfg["dept"]
        sub_a, sub_b = cfg["subs"]
        for idx, row in enumerate(cfg["entries"]):
            (
                brand_slug,
                title,
                short_desc,
                coupon_type,
                offer_format,
                face_val,
                disc_pct,
                badge,
                exp_days,
            ) = row
            sub_slug = sub_a if idx % 2 == 0 else sub_b
            dept_short = dept.split("-", 1)[0]
            slug = f"offer-{dept_short}-{brand_slug}-{idx + 1:02d}"
            min_purchase: Optional[Decimal] = None
            if offer_format in {
                "FLAT_DISCOUNT",
                "PERCENTAGE_DISCOUNT",
                "CASHBACK_OFFER",
                "CATEGORY_DISCOUNT",
                "BRAND_DISCOUNT",
            }:
                tier = max(299, ((int(face_val) * 2) // 100) * 100 - 1)
                min_purchase = Decimal(tier).quantize(Decimal("0.01"))
            restriction_text = (
                "Single-use CouponMart promotional entitlement redeemable in My Coupons "
                "before the expiry date."
            )
            if min_purchase is not None:
                restriction_text += f" Requires minimum qualifying order value of ₹{min_purchase}."
            specs.append(
                ShowcaseOfferSpec(
                    slug=slug,
                    dept_slug=dept,
                    sub_slug=sub_slug,
                    brand_slug=brand_slug,
                    title=title,
                    short_description=short_desc,
                    coupon_type=coupon_type,
                    offer_format=offer_format,
                    face_value=Decimal(face_val).quantize(Decimal("0.01")),
                    selling_price=_pct_selling_price(face_val, disc_pct),
                    discount_badge_text=badge,
                    expires_in_days=exp_days,
                    usage_restrictions=restriction_text,
                    min_purchase_amount=min_purchase,
                )
            )
    return specs


def resolve_designated_showcase_seller(
    db: Session, *, preferred_email: str = DEFAULT_DESIGNATED_SHOWCASE_EMAIL
) -> tuple[User, SellerProfile]:
    """Locate the single owner-designated catalog seller without creating duplicates."""
    user = db.execute(
        select(User).where(User.email == preferred_email.lower())
    ).scalar_one_or_none()
    if user is None:
        raise RuntimeError(f"Designated seller user '{preferred_email}' was not found in database.")
    profile = db.execute(
        select(SellerProfile).where(SellerProfile.user_id == user.id)
    ).scalar_one_or_none()
    if profile is None:
        raise RuntimeError(f"SellerProfile for designated user '{preferred_email}' was not found.")

    # Guarantee at most one seller profile carries is_demo_showcase=True.
    other_showcase_profiles = (
        db.execute(
            select(SellerProfile).where(
                SellerProfile.is_demo_showcase.is_(True),
                SellerProfile.id != profile.id,
            )
        )
        .scalars()
        .all()
    )
    for other in other_showcase_profiles:
        other.is_demo_showcase = False

    if not profile.is_demo_showcase:
        profile.is_demo_showcase = True
        db.flush()

    return user, profile


def _entitlement_terms(brand_name: str, format_label: str) -> str:
    return (
        f"CouponMart Promotional Entitlement Terms for {brand_name} ({format_label}). "
        "Issued directly by CouponMart as a single-use account-bound promotional entitlement "
        "delivered after verified payment and redeemable inside My Coupons."
    )


_ENTITLEMENT_REDEMPTION_INSTRUCTIONS = (
    "After payment verification completes, open My Coupons in your CouponMart dashboard "
    "to reveal your unique CouponMart entitlement credential and click Redeem Entitlement "
    "to generate your redemption receipt."
)


def seed_showcase_offers(
    db: Session,
    *,
    preferred_seller_email: str = DEFAULT_DESIGNATED_SHOWCASE_EMAIL,
    specs: Optional[Iterable[ShowcaseOfferSpec]] = None,
) -> dict[str, int]:
    """Idempotently seed CouponMart promotional entitlement offers into the active database."""
    seller_user, seller_profile = resolve_designated_showcase_seller(
        db, preferred_email=preferred_seller_email
    )
    offer_specs = list(specs) if specs is not None else build_showcase_specs()

    categories_by_slug = {
        c.slug: c
        for c in db.execute(select(Category).where(Category.is_active.is_(True))).scalars().all()
    }
    brands_by_slug = {
        b.slug: b
        for b in db.execute(select(Brand).where(Brand.is_active.is_(True))).scalars().all()
    }
    products_by_brand_id: dict[int, CatalogProduct] = {}
    for prod in (
        db.execute(select(CatalogProduct).where(CatalogProduct.is_active.is_(True))).scalars().all()
    ):
        products_by_brand_id.setdefault(prod.brand_id, prod)

    candidate_slugs: set[str] = set()
    for spec in offer_specs:
        candidate_slugs.add(spec.slug)
        if spec.slug.startswith("offer-"):
            candidate_slugs.add(f"showcase-{spec.slug[len('offer-'):]}")

    existing_by_slug: dict[str, CouponListing] = {}
    for lst in (
        db.execute(select(CouponListing).where(CouponListing.slug.in_(list(candidate_slugs))))
        .scalars()
        .all()
    ):
        existing_by_slug[lst.slug] = lst
        if lst.slug.startswith("showcase-"):
            existing_by_slug.setdefault(f"offer-{lst.slug[len('showcase-'):]}", lst)

    now = utcnow()
    created = 0
    updated = 0

    for idx, spec in enumerate(offer_specs):
        cat = categories_by_slug.get(spec.sub_slug) or categories_by_slug.get(spec.dept_slug)
        brand = brands_by_slug.get(spec.brand_slug)
        if cat is None or brand is None:
            raise RuntimeError(
                f"Missing catalog category ({spec.sub_slug}) or brand ({spec.brand_slug})."
            )
        prod = products_by_brand_id.get(brand.id)
        dept_slot = idx % 14  # 0..13 within each department (14 per dept)

        # Curate distinct discovery sections across all 9 departments (18 trending, 18 featured,
        # 18 newest published_at for New Arrivals, 18 newest updated_at for Recent Deals).
        is_trending = dept_slot in (0, 1)
        is_featured = dept_slot in (2, 3)
        if dept_slot in (4, 5):
            published_at = now - timedelta(minutes=idx + 1)
        else:
            published_at = now - timedelta(days=1 + (idx % 20), hours=dept_slot)

        if dept_slot in (6, 7):
            updated_at = now - timedelta(minutes=idx + 1)
        else:
            updated_at = now - timedelta(hours=12 + idx)

        expires_at = now + timedelta(days=spec.expires_in_days)
        format_label = spec.offer_format.replace("_", " ").title()
        terms = _entitlement_terms(brand.name, format_label)

        existing = existing_by_slug.get(spec.slug)
        if existing is None:
            definition = CouponDefinition(
                brand_id=brand.id,
                category_id=cat.id,
                catalog_product_id=prod.id if prod else None,
                title=spec.title,
                coupon_type=spec.coupon_type,
                face_value=spec.face_value,
                currency="INR",
                discount_label=spec.discount_badge_text,
                standard_terms=terms,
                created_by_user_id=seller_user.id,
                created_at=now,
            )
            db.add(definition)
            db.flush()

            listing = CouponListing(
                slug=spec.slug,
                seller_id=seller_user.id,
                seller_profile_id=seller_profile.id,
                coupon_definition_id=definition.id,
                brand_id=brand.id,
                category_id=cat.id,
                catalog_product_id=prod.id if prod else None,
                title=spec.title,
                short_description=spec.short_description,
                coupon_type=spec.coupon_type,
                offer_format=spec.offer_format,
                face_value=spec.face_value,
                selling_price=spec.selling_price,
                min_purchase_amount=spec.min_purchase_amount,
                discount_badge_text=spec.discount_badge_text,
                currency="INR",
                expires_at=expires_at,
                terms_and_conditions=terms,
                usage_restrictions=spec.usage_restrictions,
                redemption_instructions=_ENTITLEMENT_REDEMPTION_INSTRUCTIONS,
                fulfillment_method="PROMO_ENTITLEMENT",
                is_transferable_declared=False,
                listing_status="ACTIVE",
                is_trending=is_trending,
                is_featured=is_featured,
                is_sample_showcase=True,
                published_at=published_at,
                created_at=published_at,
                updated_at=updated_at,
            )
            db.add(listing)
            created += 1
        else:
            existing.slug = spec.slug
            existing.seller_id = seller_user.id
            existing.seller_profile_id = seller_profile.id
            existing.brand_id = brand.id
            existing.category_id = cat.id
            existing.catalog_product_id = prod.id if prod else None
            existing.title = spec.title
            existing.short_description = spec.short_description
            existing.coupon_type = spec.coupon_type
            existing.offer_format = spec.offer_format
            existing.face_value = spec.face_value
            existing.selling_price = spec.selling_price
            existing.min_purchase_amount = spec.min_purchase_amount
            existing.discount_badge_text = spec.discount_badge_text
            existing.expires_at = expires_at
            existing.terms_and_conditions = terms
            existing.usage_restrictions = spec.usage_restrictions
            existing.redemption_instructions = _ENTITLEMENT_REDEMPTION_INSTRUCTIONS
            existing.fulfillment_method = "PROMO_ENTITLEMENT"
            existing.is_transferable_declared = False
            existing.listing_status = "ACTIVE"
            existing.is_trending = is_trending
            existing.is_featured = is_featured
            existing.is_sample_showcase = True
            existing.published_at = published_at
            existing.updated_at = updated_at
            updated += 1

    db.commit()
    return {"created": created, "updated": updated, "total_specs": len(offer_specs)}


def seed_internal_entitlement_inventory(
    db: Session,
    *,
    preferred_seller_email: str = DEFAULT_DESIGNATED_SHOWCASE_EMAIL,
    units_per_offer: int = 8,
) -> dict[str, int]:
    """Idempotently populate encrypted INTERNAL_ENTITLEMENT units and backfill entitlements."""
    if units_per_offer < 1:
        raise ValueError("units_per_offer must be >= 1.")

    seller_user, _ = resolve_designated_showcase_seller(db, preferred_email=preferred_seller_email)
    listings = (
        db.execute(
            select(CouponListing)
            .options(selectinload(CouponListing.brand))
            .where(
                CouponListing.seller_id == seller_user.id,
                CouponListing.is_sample_showcase.is_(True),
            )
            .order_by(CouponListing.id.asc())
        )
        .scalars()
        .all()
    )

    now = utcnow()
    units_created = 0
    units_recoded = 0
    listings_updated = 0
    entitlements_backfilled = 0

    for listing in listings:
        brand_name = listing.brand.name if listing.brand else "Partner"
        existing_units = (
            db.execute(
                select(CouponInventoryItem)
                .where(
                    CouponInventoryItem.listing_id == listing.id,
                    CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
                )
                .order_by(CouponInventoryItem.id.asc())
            )
            .scalars()
            .all()
        )
        existing_hashes = {item.code_hash for item in existing_units}

        # Normalize untouched legacy CM-DEMO-ONLY-* available codes onto clean CM-ENT-* codes.
        for seq_idx, unit in enumerate(existing_units, start=1):
            if unit.inventory_status != "AVAILABLE":
                continue
            target_code = f"CM-ENT-{listing.id:03d}-U{seq_idx:02d}"
            target_hash = hash_coupon_code(target_code)
            if unit.code_hash != target_hash and target_hash not in existing_hashes:
                existing_hashes.discard(unit.code_hash)
                existing_hashes.add(target_hash)
                unit.code_ciphertext = encrypt_coupon_code(target_code)
                unit.code_hash = target_hash
                unit.code_hint = mask_coupon_code_hint(target_code)
                unit.updated_at = now
                units_recoded += 1

        avail_count = sum(
            1
            for item in existing_units
            if item.inventory_status == "AVAILABLE"
            and (item.expires_at is None or ensure_utc(item.expires_at) > now)
        )

        if ensure_utc(listing.expires_at) <= now:
            listing.expires_at = now + timedelta(days=90)
        listing.fulfillment_method = "PROMO_ENTITLEMENT"
        listing.redemption_instructions = _ENTITLEMENT_REDEMPTION_INSTRUCTIONS
        if not listing.usage_restrictions or any(
            word in listing.usage_restrictions.lower()
            for word in ("demo", "sample", "showcase", "preview")
        ):
            restriction = (
                "Single-use CouponMart promotional entitlement redeemable in My Coupons "
                "before the expiry date."
            )
            if listing.min_purchase_amount is not None:
                restriction += (
                    f" Requires minimum qualifying order value of ₹{listing.min_purchase_amount}."
                )
            listing.usage_restrictions = restriction
        if not listing.terms_and_conditions or any(
            word in listing.terms_and_conditions.lower()
            for word in ("demo", "sample", "showcase", "preview")
        ):
            fmt_label = (listing.offer_format or "FIXED_VALUE_COUPON").replace("_", " ").title()
            listing.terms_and_conditions = _entitlement_terms(brand_name, fmt_label)
        listing.updated_at = now

        total_existing_for_listing = len(existing_units)
        unit_seq = 1
        added_here = 0
        while total_existing_for_listing + added_here < units_per_offer and unit_seq <= 99:
            raw_code = f"CM-ENT-{listing.id:03d}-U{unit_seq:02d}"
            unit_seq += 1
            code_h = hash_coupon_code(raw_code)
            if code_h in existing_hashes:
                continue
            existing_hashes.add(code_h)
            db.add(
                CouponInventoryItem(
                    listing_id=listing.id,
                    code_ciphertext=encrypt_coupon_code(raw_code),
                    code_hash=code_h,
                    code_hint=mask_coupon_code_hint(raw_code),
                    inventory_mode="INTERNAL_ENTITLEMENT",
                    inventory_status="AVAILABLE",
                    expires_at=listing.expires_at,
                    created_at=now,
                    updated_at=now,
                )
            )
            added_here += 1
            units_created += 1

        if avail_count + added_here > 0:
            listing.listing_status = "ACTIVE"
        listings_updated += 1

    db.flush()

    # Backfill PromoEntitlement rows for any pre-existing settled internal entitlement units.
    sold_internal_units = (
        db.execute(
            select(CouponInventoryItem)
            .where(
                CouponInventoryItem.inventory_mode == "INTERNAL_ENTITLEMENT",
                CouponInventoryItem.inventory_status == "SOLD",
                CouponInventoryItem.order_item_id.is_not(None),
            )
            .order_by(CouponInventoryItem.id.asc())
        )
        .scalars()
        .all()
    )
    if sold_internal_units:
        existing_ent_unit_ids = set(
            db.execute(
                select(PromoEntitlement.inventory_item_id).where(
                    PromoEntitlement.inventory_item_id.in_([u.id for u in sold_internal_units])
                )
            )
            .scalars()
            .all()
        )
        listings_by_id = {lst.id: lst for lst in listings}
        for unit in sold_internal_units:
            if unit.id in existing_ent_unit_ids:
                continue
            order_item = db.execute(
                select(OrderItem).where(OrderItem.id == unit.order_item_id)
            ).scalar_one_or_none()
            if order_item is None:
                continue
            order = db.execute(
                select(Order)
                .options(selectinload(Order.payment_records))
                .where(Order.id == order_item.order_id)
            ).scalar_one_or_none()
            if order is None or order.order_status not in ("PAID", "COMPLETED"):
                continue
            if not any(p.payment_status == "CAPTURED" for p in order.payment_records):
                continue
            lst = (
                listings_by_id.get(unit.listing_id)
                or db.execute(
                    select(CouponListing).where(CouponListing.id == unit.listing_id)
                ).scalar_one_or_none()
            )
            if lst is None:
                continue
            db.add(
                PromoEntitlement(
                    entitlement_code_ciphertext=unit.code_ciphertext,
                    entitlement_code_hash=unit.code_hash,
                    code_hint=unit.code_hint,
                    listing_id=lst.id,
                    order_id=order.id,
                    order_item_id=order_item.id,
                    inventory_item_id=unit.id,
                    buyer_id=order.buyer_id,
                    brand_id=lst.brand_id,
                    category_id=lst.category_id,
                    title_snapshot=order_item.listing_title_snapshot[:160],
                    benefit_summary=lst.short_description[:255],
                    min_purchase_amount=lst.min_purchase_amount,
                    entitlement_status="ISSUED",
                    expires_at=ensure_utc(unit.expires_at or lst.expires_at),
                    issued_at=order.paid_at or now,
                )
            )
            entitlements_backfilled += 1

    db.commit()
    return {
        "listings_processed": len(listings),
        "listings_updated": listings_updated,
        "internal_units_created": units_created,
        "internal_units_recoded": units_recoded,
        "entitlements_backfilled": entitlements_backfilled,
    }


if __name__ == "__main__":
    from app.db.session import SessionLocal

    with SessionLocal() as session:
        summary = seed_showcase_offers(session)
        inv_summary = seed_internal_entitlement_inventory(session, units_per_offer=8)
        print("Catalog seeding completed:", summary, "Internal inventory:", inv_summary)
