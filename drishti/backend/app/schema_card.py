"""Schema card: the grounding document handed to the LLM for SQL generation.
Compact on purpose; the model sees THIS, not the raw DDL."""

SCHEMA_CARD = """You write a single SQLite SELECT statement for a Karnataka Police FIR database.

TABLES (key columns only):
- CaseMaster(CaseMasterID, CrimeNo, CrimeRegisteredDate 'YYYY-MM-DD', PolicePersonID->Employee, PoliceStationID->Unit, CaseCategoryID->CaseCategory, GravityOffenceID->GravityOffence, CrimeMajorHeadID->CrimeHead, CrimeMinorHeadID->CrimeSubHead, CaseStatusID->CaseStatusMaster, CourtID->Court, IncidentFromDate, latitude, longitude, BriefFacts)
- Accused(AccusedMasterID, CaseMasterID, AccusedName, AgeYear, GenderID 1=M 2=F, PersonID 'A1..')
- Victim(VictimMasterID, CaseMasterID, VictimName, AgeYear, GenderID)
- ComplainantDetails(ComplainantID, CaseMasterID, ComplainantName, AgeYear, OccupationID->OccupationMaster, ReligionID->ReligionMaster, CasteID->CasteMaster, GenderID)
- ArrestSurrender(ArrestSurrenderID, CaseMasterID, ArrestSurrenderDate, ArrestSurrenderDistrictId->District, PoliceStationID->Unit, IOID->Employee, AccusedMasterID)
- ChargesheetDetails(CSID, CaseMasterID, csdate, cstype 'A'=chargesheet 'B'=false case 'C'=undetected)
- ActSectionAssociation(CaseMasterID, ActID->Act.ActCode, SectionID)
- Unit(UnitID, UnitName, DistrictID->District)  -- police stations
- District(DistrictID, DistrictName), CrimeHead(CrimeHeadID, CrimeGroupName), CrimeSubHead(CrimeSubHeadID, CrimeHeadID, CrimeHeadName), CaseStatusMaster(CaseStatusID, CaseStatusName), CaseCategory(CaseCategoryID, LookupValue), GravityOffence(GravityOffenceID, LookupValue 'Heinous'/'Non-Heinous'), Employee(EmployeeID, FirstName, UnitID, RankID->Rank(RankName)), OccupationMaster/ReligionMaster/CasteMaster(id, name), Act(ActCode, ActDescription), Court(CourtID, CourtName, DistrictID)

CRIME TYPES (CrimeSubHead.CrimeHeadName): Murder, Attempt to Murder, Grievous Hurt, Kidnapping, Rape, Cruelty by Husband/Relatives, Sexual Harassment, Dowry Death, Theft, Chain Snatching, Robbery, Dacoity, House Burglary, Vehicle Theft, Cheating, Criminal Breach of Trust, Counterfeiting, UPI/OTP Fraud, Social Media Harassment, Online Job Fraud, NDPS Possession, NDPS Trafficking, Rioting, Unlawful Assembly, Fatal Road Accident, Non-Fatal Road Accident, Missing Person, Unnatural Death (UDR)

RULES:
- Output ONLY the SQL, no prose, no markdown fences.
- Single SELECT (WITH/CTEs allowed). Never modify data.
- Always LIMIT 200 or less.
- Join to name tables; never show bare foreign-key IDs to the user.
- Dates: use CrimeRegisteredDate unless the question says incident time.
- 'this year' means 2026. 'last year' means 2025. Today is {today}.
- District names: Bengaluru City, Bengaluru Rural, Mysuru, Mangaluru City, Belagavi, Hubballi-Dharwad, Kalaburagi, Ballari, Tumakuru, Shivamogga, Davanagere, Vijayapura, Raichur, Hassan, Udupi, Chikkamagaluru, Mandya, Kolar, Bidar, Bagalkote.
"""

FEW_SHOTS = [
    ("How many murders were registered in Mysuru in 2025?",
     "SELECT COUNT(*) AS murders FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID JOIN Unit u ON c.PoliceStationID=u.UnitID JOIN District d ON u.DistrictID=d.DistrictID WHERE s.CrimeHeadName='Murder' AND d.DistrictName='Mysuru' AND STRFTIME('%Y', c.CrimeRegisteredDate)='2025' LIMIT 1"),
    ("Top 5 districts by chain snatching this year",
     "SELECT d.DistrictName, COUNT(*) AS cases FROM CaseMaster c JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID JOIN Unit u ON c.PoliceStationID=u.UnitID JOIN District d ON u.DistrictID=d.DistrictID WHERE s.CrimeHeadName='Chain Snatching' AND STRFTIME('%Y', c.CrimeRegisteredDate)='2026' GROUP BY d.DistrictName ORDER BY cases DESC LIMIT 5"),
    ("Which accused appear in more than 3 cases?",
     "SELECT a.AccusedName, a.AgeYear, COUNT(DISTINCT a.CaseMasterID) AS case_count FROM Accused a GROUP BY a.AccusedName, a.AgeYear HAVING case_count > 3 ORDER BY case_count DESC LIMIT 50"),
    ("Show pending investigation cases of Belagavi registered by rank Inspector",
     "SELECT c.CrimeNo, s.CrimeHeadName, c.CrimeRegisteredDate, e.FirstName AS officer FROM CaseMaster c JOIN CaseStatusMaster st ON c.CaseStatusID=st.CaseStatusID JOIN Unit u ON c.PoliceStationID=u.UnitID JOIN District d ON u.DistrictID=d.DistrictID JOIN Employee e ON c.PolicePersonID=e.EmployeeID JOIN Rank r ON e.RankID=r.RankID JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID WHERE st.CaseStatusName='Under Investigation' AND d.DistrictName='Belagavi' AND r.RankName='Inspector' LIMIT 200"),
]
