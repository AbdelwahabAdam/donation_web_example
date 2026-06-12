"""Donor business logic and sample profiles."""

from decimal import Decimal

from sqlalchemy import func

from donation_system.models import Donation, Donor

PAYMENT_METHODS = [
    "Cash",
    "Bank Transfer",
    "Credit Card",
    "Mobile Wallet",
    "Check",
    "Other",
]

SAMPLE_DONOR_PROFILES = {
    "Ahmed Hassan": {
        "phone": "+20 100 123 4567",
        "email": "ahmed.hassan@email.com",
        "address": "12 Tahrir Street, Downtown",
        "city": "Cairo",
        "preferred_payment_method": "Mobile Wallet",
        "notes": "Regular monthly donor since 2024",
    },
    "Mohamed Ali": {
        "phone": "+20 101 234 5678",
        "email": "mohamed.ali@email.com",
        "address": "45 El-Galaa Street, Dokki",
        "city": "Giza",
        "preferred_payment_method": "Bank Transfer",
        "notes": "Prefers bank transfer for large amounts",
    },
    "Sara Ibrahim": {
        "phone": "+20 102 345 6789",
        "email": "sara.ibrahim@email.com",
        "address": "8 Ahmed Fakhry Street, Nasr City",
        "city": "Cairo",
        "preferred_payment_method": "Credit Card",
        "notes": "Corporate donor contact",
    },
    "Fatima Mahmoud": {
        "phone": "+20 103 456 7890",
        "email": "fatima.m@email.com",
        "address": "22 Port Said Street, Heliopolis",
        "city": "Cairo",
        "preferred_payment_method": "Cash",
        "notes": "",
    },
    "Omar Khalil": {
        "phone": "+20 104 567 8901",
        "email": "omar.khalil@email.com",
        "address": "3 Corniche El-Nil, Maadi",
        "city": "Cairo",
        "preferred_payment_method": "Mobile Wallet",
        "notes": "Donates every Friday",
    },
    "Nour El-Din": {
        "phone": "+20 105 678 9012",
        "email": "nour.eldin@email.com",
        "address": "17 Ramses Street",
        "city": "Cairo",
        "preferred_payment_method": "Bank Transfer",
        "notes": "",
    },
    "Youssef Samir": {
        "phone": "+20 106 789 0123",
        "email": "youssef.samir@email.com",
        "address": "9 El-Horeya Avenue, Alexandria",
        "city": "Alexandria",
        "preferred_payment_method": "Cash",
        "notes": "Visits office in person",
    },
    "Layla Farouk": {
        "phone": "+20 107 890 1234",
        "email": "layla.farouk@email.com",
        "address": "31 Abbas El-Akkad Street, Nasr City",
        "city": "Cairo",
        "preferred_payment_method": "Credit Card",
        "notes": "",
    },
    "Hana Mostafa": {
        "phone": "+20 108 901 2345",
        "email": "hana.mostafa@email.com",
        "address": "6 El-Mokhtalat Street, Zamalek",
        "city": "Cairo",
        "preferred_payment_method": "Mobile Wallet",
        "notes": "Active during Ramadan campaigns",
    },
    "Karim Adel": {
        "phone": "+20 109 012 3456",
        "email": "karim.adel@email.com",
        "address": "14 University Street, Mansoura",
        "city": "Mansoura",
        "preferred_payment_method": "Bank Transfer",
        "notes": "",
    },
    "Mona Said": {
        "phone": "+20 110 123 4567",
        "email": "mona.said@email.com",
        "address": "27 Gameat El-Dowal Street, Mohandessin",
        "city": "Giza",
        "preferred_payment_method": "Cash",
        "notes": "Family donates together",
    },
    "Tarek Nabil": {
        "phone": "+20 111 234 5678",
        "email": "tarek.nabil@email.com",
        "address": "5 Salah Salem Road, Heliopolis",
        "city": "Cairo",
        "preferred_payment_method": "Check",
        "notes": "Issues checks quarterly",
    },
    "Dina Ashraf": {
        "phone": "+20 112 345 6789",
        "email": "dina.ashraf@email.com",
        "address": "19 El-Thawra Street, Tanta",
        "city": "Tanta",
        "preferred_payment_method": "Mobile Wallet",
        "notes": "",
    },
    "Hassan Fouad": {
        "phone": "+20 113 456 7890",
        "email": "hassan.fouad@email.com",
        "address": "2 El-Bahr Street, Port Said",
        "city": "Port Said",
        "preferred_payment_method": "Cash",
        "notes": "",
    },
    "Amira Salah": {
        "phone": "+20 114 567 8901",
        "email": "amira.salah@email.com",
        "address": "40 Othman Ibn Affan Street, Heliopolis",
        "city": "Cairo",
        "preferred_payment_method": "Credit Card",
        "notes": "Requested email receipts",
    },
    "Mahmoud Reda": {
        "phone": "+20 115 678 9012",
        "email": "mahmoud.reda@email.com",
        "address": "11 El-Nasr Road, New Cairo",
        "city": "Cairo",
        "preferred_payment_method": "Bank Transfer",
        "notes": "",
    },
    "Rania Khaled": {
        "phone": "+20 116 789 0123",
        "email": "rania.khaled@email.com",
        "address": "7 El-Saa Square, Assiut",
        "city": "Assiut",
        "preferred_payment_method": "Mobile Wallet",
        "notes": "",
    },
    "Samir Fathy": {
        "phone": "+20 117 890 1234",
        "email": "samir.fathy@email.com",
        "address": "33 El-Gomhoreya Street, Ismailia",
        "city": "Ismailia",
        "preferred_payment_method": "Cash",
        "notes": "Long-standing supporter",
    },
    "Heba Magdy": {
        "phone": "+20 118 901 2345",
        "email": "heba.magdy@email.com",
        "address": "16 El-Maahad El-Dini Street, 6th October",
        "city": "Giza",
        "preferred_payment_method": "Credit Card",
        "notes": "",
    },
    "Khaled Anwar": {
        "phone": "+20 119 012 3456",
        "email": "khaled.anwar@email.com",
        "address": "24 Suez Canal Street, Suez",
        "city": "Suez",
        "preferred_payment_method": "Bank Transfer",
        "notes": "Donates after salary each month",
    },
}


def default_profile_for_name(name):
    slug = name.lower().replace(" ", ".")
    return {
        "phone": "+20 100 000 0000",
        "email": f"{slug}@email.com",
        "address": "Address not provided",
        "city": "Cairo",
        "preferred_payment_method": "Cash",
        "notes": "",
    }


def get_or_create_donor(session, name):
    donor = session.query(Donor).filter_by(name=name).first()
    if donor:
        return donor

    profile = SAMPLE_DONOR_PROFILES.get(name, default_profile_for_name(name))
    donor = Donor(name=name, **profile)
    session.add(donor)
    session.flush()
    return donor


def sync_donor_stats(session, donor):
    stats = (
        session.query(
            func.count(Donation.id),
            func.coalesce(func.sum(Donation.amount), 0),
            func.max(Donation.donation_date),
        )
        .filter(Donation.donor_id == donor.id)
        .one()
    )
    donor.donation_count = stats[0] or 0
    donor.total_donation_amount = Decimal(str(stats[1] or 0))
    donor.last_donation_date = stats[2]


def sync_all_donor_stats(session):
    for donor in session.query(Donor).all():
        sync_donor_stats(session, donor)


def link_donations_to_donors(session):
    """Match existing donations by donor_name and link to donor records."""
    names = (
        session.query(Donation.donor_name)
        .filter(Donation.donor_id.is_(None))
        .distinct()
        .all()
    )
    for (name,) in names:
        donor = get_or_create_donor(session, name)
        session.query(Donation).filter(
            Donation.donor_name == name,
            Donation.donor_id.is_(None),
        ).update({Donation.donor_id: donor.id}, synchronize_session=False)
    sync_all_donor_stats(session)


def search_donors(session, params):
    query = session.query(Donor).filter(Donor.is_active.is_(True))

    name = params.get("name", "").strip()
    if name:
        query = query.filter(Donor.name.ilike(f"%{name}%"))

    city = params.get("city", "").strip()
    if city:
        query = query.filter(Donor.city.ilike(f"%{city}%"))

    phone = params.get("phone", "").strip()
    if phone:
        query = query.filter(Donor.phone.ilike(f"%{phone}%"))

    payment = params.get("preferred_payment_method", "").strip()
    if payment:
        query = query.filter(Donor.preferred_payment_method.ilike(f"%{payment}%"))

    sort = params.get("sort", "name_asc")
    if sort == "total_desc":
        query = query.order_by(Donor.total_donation_amount.desc())
    elif sort == "total_asc":
        query = query.order_by(Donor.total_donation_amount.asc())
    elif sort == "last_donation_desc":
        query = query.order_by(Donor.last_donation_date.desc().nullslast())
    else:
        query = query.order_by(Donor.name.asc())

    return query
