"""Static reference data for the synthetic KSP FIR dataset.
Real Karnataka geography, realistic-but-synthetic everything else.
"""

# (DistrictID, name, lat, lon) — real districts, approximate HQ coordinates
DISTRICTS = [
    (4401, "Bengaluru City", 12.9716, 77.5946),
    (4402, "Bengaluru Rural", 13.2846, 77.6211),
    (4403, "Mysuru", 12.2958, 76.6394),
    (4404, "Mangaluru City", 12.9141, 74.8560),
    (4405, "Belagavi", 15.8497, 74.4977),
    (4406, "Hubballi-Dharwad", 15.3647, 75.1240),
    (4407, "Kalaburagi", 17.3297, 76.8343),
    (4408, "Ballari", 15.1394, 76.9214),
    (4409, "Tumakuru", 13.3379, 77.1173),
    (4410, "Shivamogga", 13.9299, 75.5681),
    (4411, "Davanagere", 14.4644, 75.9218),
    (4412, "Vijayapura", 16.8302, 75.7100),
    (4413, "Raichur", 16.2120, 77.3439),
    (4414, "Hassan", 13.0068, 76.0996),
    (4415, "Udupi", 13.3409, 74.7421),
    (4416, "Chikkamagaluru", 13.3161, 75.7720),
    (4417, "Mandya", 12.5218, 76.8951),
    (4418, "Kolar", 13.1357, 78.1326),
    (4419, "Bidar", 17.9104, 77.5199),
    (4420, "Bagalkote", 16.1691, 75.6615),
]

# Station name patterns per district; (unit_serial, name_suffix)
STATION_SUFFIXES = [
    "Town PS", "Rural PS", "Market PS", "North PS", "South PS",
    "East PS", "West PS", "Extension PS", "Traffic PS", "Women PS",
]

KANNADA_MALE_NAMES = [
    "Ravi", "Manjunath", "Suresh", "Nagaraj", "Prakash", "Shivakumar", "Basavaraj",
    "Mahesh", "Umesh", "Ramesh", "Girish", "Harish", "Santosh", "Venkatesh",
    "Chandrashekar", "Lokesh", "Raghavendra", "Anand", "Kiran", "Praveen",
    "Sunil", "Vinod", "Dinesh", "Ganesh", "Krishnamurthy", "Srinivas", "Madhu",
    "Yogesh", "Naveen", "Darshan", "Abhishek", "Karthik", "Rakesh", "Vijay",
    "Mohan", "Gopal", "Shankar", "Siddaraju", "Puttaswamy", "Channabasappa",
    "Mallikarjun", "Veeresh", "Sharanappa", "Hanumantha", "Bheemappa",
    "Imran", "Salman", "Abdul", "Rafiq", "Mustafa", "Anthony", "Joseph", "David",
]
KANNADA_FEMALE_NAMES = [
    "Lakshmi", "Manjula", "Savitha", "Sunitha", "Geetha", "Shobha", "Rekha",
    "Padma", "Suma", "Uma", "Vani", "Kavitha", "Anitha", "Latha", "Radha",
    "Shanthi", "Bhagya", "Nagamma", "Yashoda", "Sarala", "Parvathi", "Ambika",
    "Deepa", "Pooja", "Divya", "Ashwini", "Meghana", "Ramya", "Chaitra",
    "Fathima", "Ayesha", "Nasreen", "Mary", "Stella",
]
SURNAMES = [
    "Gowda", "Reddy", "Shetty", "Rao", "Naik", "Poojary", "Hegde", "Kulkarni",
    "Patil", "Desai", "Achar", "Bhat", "Kamath", "Pai", "Nayak", "Shastri",
    "Swamy", "Murthy", "Setty", "Lingayat", "Kuruba", "Banjara", "Khan",
    "Sheikh", "Sab", "DSouza", "Fernandes", "Pinto",
]

RELIGIONS = [(1, "Hindu"), (2, "Muslim"), (3, "Christian"), (4, "Jain"), (5, "Sikh"), (6, "Buddhist"), (7, "Others")]
RELIGION_WEIGHTS = [0.80, 0.13, 0.04, 0.01, 0.005, 0.005, 0.01]

# Deliberately coarse, neutral buckets (real caste lists are sensitive; analytics only needs categories)
CASTES = [(1, "General"), (2, "OBC"), (3, "SC"), (4, "ST"), (5, "Not Stated")]
CASTE_WEIGHTS = [0.25, 0.40, 0.18, 0.07, 0.10]

OCCUPATIONS = [
    (1, "Farmer"), (2, "Daily Wage Labourer"), (3, "Private Employee"), (4, "Government Employee"),
    (5, "Business"), (6, "Student"), (7, "Homemaker"), (8, "Driver"), (9, "Unemployed"),
    (10, "Retired"), (11, "IT Professional"), (12, "Shopkeeper"), (13, "Security Guard"),
]
OCCUPATION_WEIGHTS = [0.14, 0.16, 0.16, 0.06, 0.10, 0.10, 0.08, 0.06, 0.05, 0.03, 0.04, 0.04, 0.02]

# CrimeHead -> [(CrimeSubHeadID, name, act, section, gravity, base_weight)]
# Acts: BNS (post Jul 2024), IPC retained for older cases via LEGACY_MAP
CRIME_TAXONOMY = {
    (1, "Crimes Against Body"): [
        (101, "Murder", "BNS", "103", "Heinous", 0.008),
        (102, "Attempt to Murder", "BNS", "109", "Heinous", 0.010),
        (103, "Grievous Hurt", "BNS", "117", "Non-Heinous", 0.045),
        (104, "Kidnapping", "BNS", "137", "Heinous", 0.012),
    ],
    (2, "Crimes Against Women"): [
        (201, "Rape", "BNS", "64", "Heinous", 0.010),
        (202, "Cruelty by Husband/Relatives", "BNS", "85", "Non-Heinous", 0.040),
        (203, "Sexual Harassment", "BNS", "75", "Non-Heinous", 0.030),
        (204, "Dowry Death", "BNS", "80", "Heinous", 0.004),
    ],
    (3, "Property Crimes"): [
        (301, "Theft", "BNS", "303", "Non-Heinous", 0.135),
        (302, "Chain Snatching", "BNS", "304", "Non-Heinous", 0.045),
        (303, "Robbery", "BNS", "309", "Heinous", 0.025),
        (304, "Dacoity", "BNS", "310", "Heinous", 0.006),
        (305, "House Burglary", "BNS", "331", "Non-Heinous", 0.075),
        (306, "Vehicle Theft", "BNS", "303", "Non-Heinous", 0.070),
    ],
    (4, "Economic Offences"): [
        (401, "Cheating", "BNS", "318", "Non-Heinous", 0.075),
        (402, "Criminal Breach of Trust", "BNS", "316", "Non-Heinous", 0.020),
        (403, "Counterfeiting", "BNS", "178", "Non-Heinous", 0.004),
    ],
    (5, "Cyber Crimes"): [
        (501, "UPI/OTP Fraud", "IT Act", "66C", "Non-Heinous", 0.075),
        (502, "Social Media Harassment", "IT Act", "66E", "Non-Heinous", 0.020),
        (503, "Online Job Fraud", "IT Act", "66D", "Non-Heinous", 0.025),
    ],
    (6, "Narcotics"): [
        (601, "NDPS Possession", "NDPS Act", "21", "Non-Heinous", 0.030),
        (602, "NDPS Trafficking", "NDPS Act", "23", "Heinous", 0.010),
    ],
    (7, "Public Order"): [
        (701, "Rioting", "BNS", "191", "Non-Heinous", 0.015),
        (702, "Unlawful Assembly", "BNS", "189", "Non-Heinous", 0.015),
    ],
    (8, "Traffic Offences"): [
        (801, "Fatal Road Accident", "BNS", "106", "Non-Heinous", 0.045),
        (802, "Non-Fatal Road Accident", "BNS", "125", "Non-Heinous", 0.075),
    ],
    (9, "Missing Persons / UDR"): [
        (901, "Missing Person", "KP Act", "57", "Non-Heinous", 0.035),
        (902, "Unnatural Death (UDR)", "BNSS", "194", "Non-Heinous", 0.041),
    ],
}

# Older cases (registered before Jul 2024) use IPC equivalents
LEGACY_MAP = {
    "103": ("IPC", "302"), "109": ("IPC", "307"), "117": ("IPC", "325"),
    "137": ("IPC", "363"), "64": ("IPC", "376"), "85": ("IPC", "498A"),
    "75": ("IPC", "354A"), "80": ("IPC", "304B"), "303": ("IPC", "379"),
    "304": ("IPC", "379"), "309": ("IPC", "392"), "310": ("IPC", "395"),
    "331": ("IPC", "457"), "318": ("IPC", "420"), "316": ("IPC", "406"),
    "178": ("IPC", "489A"), "106": ("IPC", "304A"), "125": ("IPC", "338"),
    "191": ("IPC", "147"), "189": ("IPC", "143"), "194": ("CrPC", "174"),
}

ACTS = [
    ("BNS", "Bharatiya Nyaya Sanhita, 2023", "BNS"),
    ("IPC", "Indian Penal Code, 1860", "IPC"),
    ("IT Act", "Information Technology Act, 2000", "IT Act"),
    ("NDPS Act", "Narcotic Drugs and Psychotropic Substances Act, 1985", "NDPS"),
    ("BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", "BNSS"),
    ("CrPC", "Code of Criminal Procedure, 1973", "CrPC"),
    ("KP Act", "Karnataka Police Act, 1963", "KP Act"),
    ("Arms Act", "Arms Act, 1959", "Arms Act"),
    ("MV Act", "Motor Vehicles Act, 1988", "MV Act"),
]

CASE_CATEGORIES = [(1, "FIR"), (3, "UDR"), (4, "PAR"), (8, "Zero FIR")]
CASE_STATUSES = [
    (1, "Under Investigation"), (2, "Charge Sheeted"), (3, "Closed - False Case"),
    (4, "Closed - Undetected"), (5, "Convicted"), (6, "Acquitted"), (7, "Transferred"),
]
GRAVITY = [(1, "Heinous"), (2, "Non-Heinous")]
RANKS = [(1, "DGP", 1), (2, "SP", 2), (3, "DSP", 3), (4, "Inspector", 4), (5, "Sub-Inspector", 5), (6, "ASI", 6), (7, "Head Constable", 7), (8, "Constable", 8)]
DESIGNATIONS = [(1, "SHO"), (2, "Investigating Officer"), (3, "Station Writer"), (4, "Beat Officer")]
UNIT_TYPES = [(1, "Police Station", "City", 3), (2, "Circle Office", "District", 2), (3, "District HQ", "District", 1)]

BRIEF_FACT_TEMPLATES = {
    "default": "Complainant {comp} of {dist} reported an incident of {crime} on {date} near {locality}. {extra} Investigation taken up by {io}.",
    301: "Complainant {comp} reported theft of {item} valued at Rs. {value} from {locality}, {dist} on {date}. {extra} Investigation taken up by {io}.",
    302: "Complainant {comp} reported that unknown persons on a two-wheeler snatched her gold chain weighing {weight} grams near {locality}, {dist} at {time} on {date}. {extra}",
    305: "House of complainant {comp} at {locality}, {dist} was burgled between {date} night. Gold ornaments and cash worth Rs. {value} stolen. {extra}",
    306: "Complainant {comp} reported theft of his {vehicle} bearing registration {reg} parked at {locality}, {dist} on {date}. {extra}",
    501: "Complainant {comp} received a call from unknown number and was induced to share OTP; Rs. {value} debited fraudulently from bank account on {date}. {extra}",
    601: "On credible information, police intercepted accused at {locality}, {dist} and seized {qty} grams of contraband substance on {date}. {extra}",
}

LOCALITIES = [
    "KR Market", "Majestic Bus Stand", "MG Road", "Railway Station Road", "Old Town",
    "Gandhi Nagar", "Industrial Area", "APMC Yard", "Bus Depot", "College Circle",
    "Temple Street", "Fort Road", "Lake Road", "New Extension", "Ring Road Junction",
    "Market Yard", "Hospital Road", "Court Circle", "Jewellers Street", "Port Area",
]

ITEMS = ["gold chain", "mobile phone", "laptop bag", "cash purse", "silver ornaments"]
VEHICLES = ["motorcycle", "scooter", "autorickshaw", "car"]
