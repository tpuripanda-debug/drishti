#!/usr/bin/env python3
"""Drishti synthetic FIR dataset generator.

Fills the full KSP ER schema (schema-only event: no real data exists or is used)
and PLANTS known patterns recorded in ground_truth.json so the analytics layer
can be scored honestly against them. Deterministic per config seed.

Usage: python generate.py [--config config.yaml] [--cases N]
"""
import argparse, json, os, random, sqlite3, sys
from datetime import datetime, timedelta, date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yaml
from gazetteer import (DISTRICTS, STATION_SUFFIXES, KANNADA_MALE_NAMES, KANNADA_FEMALE_NAMES,
                       SURNAMES, RELIGIONS, RELIGION_WEIGHTS, CASTES, CASTE_WEIGHTS,
                       OCCUPATIONS, OCCUPATION_WEIGHTS, CRIME_TAXONOMY, LEGACY_MAP, ACTS,
                       CASE_CATEGORIES, CASE_STATUSES, GRAVITY, RANKS, DESIGNATIONS,
                       UNIT_TYPES, BRIEF_FACT_TEMPLATES, LOCALITIES, ITEMS, VEHICLES)

BNS_CUTOVER = date(2024, 7, 1)

DDL = """
CREATE TABLE State (StateID INTEGER PRIMARY KEY, StateName TEXT, NationalityID INTEGER, Active INTEGER);
CREATE TABLE District (DistrictID INTEGER PRIMARY KEY, DistrictName TEXT, StateID INTEGER, Active INTEGER);
CREATE TABLE UnitType (UnitTypeID INTEGER PRIMARY KEY, UnitTypeName TEXT, CityDistState TEXT, Hierarchy INTEGER, Active INTEGER);
CREATE TABLE Unit (UnitID INTEGER PRIMARY KEY, UnitName TEXT, TypeID INTEGER, ParentUnit INTEGER, NationalityID INTEGER, StateID INTEGER, DistrictID INTEGER, Active INTEGER);
CREATE TABLE Rank (RankID INTEGER PRIMARY KEY, RankName TEXT, Hierarchy INTEGER, Active INTEGER);
CREATE TABLE Designation (DesignationID INTEGER PRIMARY KEY, DesignationName TEXT, Active INTEGER, SortOrder INTEGER);
CREATE TABLE Employee (EmployeeID INTEGER PRIMARY KEY, DistrictID INTEGER, UnitID INTEGER, RankID INTEGER, DesignationID INTEGER, KGID TEXT, FirstName TEXT, EmployeeDOB TEXT, GenderID INTEGER, BloodGroupID INTEGER, PhysicallyChallenged INTEGER, AppointmentDate TEXT);
CREATE TABLE Court (CourtID INTEGER PRIMARY KEY, CourtName TEXT, DistrictID INTEGER, StateID INTEGER, Active INTEGER);
CREATE TABLE Act (ActCode TEXT PRIMARY KEY, ActDescription TEXT, ShortName TEXT, Active INTEGER);
CREATE TABLE Section (ActCode TEXT, SectionCode TEXT, SectionDescription TEXT, Active INTEGER);
CREATE TABLE CrimeHead (CrimeHeadID INTEGER PRIMARY KEY, CrimeGroupName TEXT, Active INTEGER);
CREATE TABLE CrimeSubHead (CrimeSubHeadID INTEGER PRIMARY KEY, CrimeHeadID INTEGER, CrimeHeadName TEXT, SeqID INTEGER);
CREATE TABLE CrimeHeadActSection (CrimeHeadID INTEGER, ActCode TEXT, SectionCode TEXT);
CREATE TABLE CaseCategory (CaseCategoryID INTEGER PRIMARY KEY, LookupValue TEXT);
CREATE TABLE GravityOffence (GravityOffenceID INTEGER PRIMARY KEY, LookupValue TEXT);
CREATE TABLE CaseStatusMaster (CaseStatusID INTEGER PRIMARY KEY, CaseStatusName TEXT);
CREATE TABLE CasteMaster (caste_master_id INTEGER PRIMARY KEY, caste_master_name TEXT);
CREATE TABLE ReligionMaster (ReligionID INTEGER PRIMARY KEY, ReligionName TEXT);
CREATE TABLE OccupationMaster (OccupationID INTEGER PRIMARY KEY, OccupationName TEXT);
CREATE TABLE CaseMaster (CaseMasterID INTEGER PRIMARY KEY, CrimeNo TEXT, CaseNo TEXT, CrimeRegisteredDate TEXT,
  PolicePersonID INTEGER, PoliceStationID INTEGER, CaseCategoryID INTEGER, GravityOffenceID INTEGER,
  CrimeMajorHeadID INTEGER, CrimeMinorHeadID INTEGER, CaseStatusID INTEGER, CourtID INTEGER,
  IncidentFromDate TEXT, IncidentToDate TEXT, InfoReceivedPSDate TEXT, latitude REAL, longitude REAL, BriefFacts TEXT);
CREATE TABLE ComplainantDetails (ComplainantID INTEGER PRIMARY KEY, CaseMasterID INTEGER, ComplainantName TEXT, AgeYear INTEGER, OccupationID INTEGER, ReligionID INTEGER, CasteID INTEGER, GenderID INTEGER);
CREATE TABLE Victim (VictimMasterID INTEGER PRIMARY KEY, CaseMasterID INTEGER, VictimName TEXT, AgeYear INTEGER, GenderID INTEGER, VictimPolice TEXT);
CREATE TABLE Accused (AccusedMasterID INTEGER PRIMARY KEY, CaseMasterID INTEGER, AccusedName TEXT, AgeYear INTEGER, GenderID INTEGER, PersonID TEXT);
CREATE TABLE ActSectionAssociation (CaseMasterID INTEGER, ActID TEXT, SectionID TEXT, ActOrderID INTEGER, SectionOrderID INTEGER);
CREATE TABLE ArrestSurrender (ArrestSurrenderID INTEGER PRIMARY KEY, CaseMasterID INTEGER, ArrestSurrenderTypeID INTEGER, ArrestSurrenderDate TEXT, ArrestSurrenderStateId INTEGER, ArrestSurrenderDistrictId INTEGER, PoliceStationID INTEGER, IOID INTEGER, CourtID INTEGER, AccusedMasterID INTEGER, IsAccused INTEGER, IsComplainantAccused INTEGER);
CREATE TABLE ChargesheetDetails (CSID INTEGER PRIMARY KEY, CaseMasterID INTEGER, csdate TEXT, cstype TEXT, PolicePersonID INTEGER);
CREATE INDEX idx_case_dist ON CaseMaster(PoliceStationID, CrimeRegisteredDate);
CREATE INDEX idx_case_sub ON CaseMaster(CrimeMinorHeadID);
CREATE INDEX idx_acc_case ON Accused(CaseMasterID);
CREATE INDEX idx_acc_name ON Accused(AccusedName);
"""


def d(s):
    return datetime.strptime(str(s), "%Y-%m-%d").date()


class Gen:
    def __init__(self, cfg):
        self.cfg = cfg
        self.rng = random.Random(cfg["seed"])
        self.start, self.end = d(cfg["date_start"]), d(cfg["date_end"])
        self.units = []            # (UnitID, name, district_id, serial, lat, lon)
        self.station_by_key = {}   # (district_id, serial) -> UnitID
        self.employees_by_unit = {}
        self.courts_by_district = {}
        self.serials = {}          # (station, category, year) -> serial
        self.subheads = []         # flat taxonomy rows
        self.head_of = {}
        self.persons = []
        self.repeat_pool = []
        self.ring_members = []
        self.rows = {t: [] for t in ["CaseMaster", "ComplainantDetails", "Victim", "Accused",
                                     "ActSectionAssociation", "ArrestSurrender", "ChargesheetDetails"]}
        self.case_id = 0
        self.truth = {"planted": cfg["planted"], "expected": {}}

    # ---------- reference data ----------
    def build_reference(self, cur):
        cur.execute("INSERT INTO State VALUES (29,'Karnataka',1,1)")
        for tid, name, cds, hier in [(t[0], t[1], t[2], t[3]) for t in UNIT_TYPES]:
            cur.execute("INSERT INTO UnitType VALUES (?,?,?,?,1)", (tid, name, cds, hier))
        for rid, name, hier in RANKS:
            cur.execute("INSERT INTO Rank VALUES (?,?,?,1)", (rid, name, hier))
        for did_, name in DESIGNATIONS:
            cur.execute("INSERT INTO Designation VALUES (?,?,1,?)", (did_, name, did_))
        for code, desc, short in ACTS:
            cur.execute("INSERT INTO Act VALUES (?,?,?,1)", (code, desc, short))
        for cid, name in CASE_CATEGORIES:
            cur.execute("INSERT INTO CaseCategory VALUES (?,?)", (cid, name))
        for sid, name in CASE_STATUSES:
            cur.execute("INSERT INTO CaseStatusMaster VALUES (?,?)", (sid, name))
        for gid, name in GRAVITY:
            cur.execute("INSERT INTO GravityOffence VALUES (?,?)", (gid, name))
        for cid, name in CASTES:
            cur.execute("INSERT INTO CasteMaster VALUES (?,?)", (cid, name))
        for rid, name in RELIGIONS:
            cur.execute("INSERT INTO ReligionMaster VALUES (?,?)", (rid, name))
        for oid, name in OCCUPATIONS:
            cur.execute("INSERT INTO OccupationMaster VALUES (?,?)", (oid, name))

        emp_id, court_id = 1000, 100
        for did_, dname, lat, lon in DISTRICTS:
            cur.execute("INSERT INTO District VALUES (?,?,29,1)", (did_, dname))
            self.courts_by_district[did_] = []
            for cname in [f"{dname} District & Sessions Court", f"{dname} JMFC Court"]:
                court_id += 1
                cur.execute("INSERT INTO Court VALUES (?,?,?,29,1)", (court_id, cname, did_))
                self.courts_by_district[did_].append(court_id)
            n_st = 10 if did_ != 4401 else len(STATION_SUFFIXES)
            serials = list(range(1, n_st + 1))
            if did_ == 4404:
                serials.append(20)  # Port Area PS, used by planted NDPS hotspot
            for s in serials:
                uid = did_ * 100 + s
                sname = f"{dname} {'Port Area PS' if s == 20 else STATION_SUFFIXES[(s - 1) % len(STATION_SUFFIXES)]}"
                jlat = lat + self.rng.uniform(-0.12, 0.12)
                jlon = lon + self.rng.uniform(-0.12, 0.12)
                cur.execute("INSERT INTO Unit VALUES (?,?,1,NULL,1,29,?,1)", (uid, sname, did_))
                self.units.append((uid, sname, did_, s, jlat, jlon))
                self.station_by_key[(did_, s)] = uid
                emps = []
                for i in range(self.cfg["volumes"]["employees_per_station"]):
                    emp_id += 1
                    rank = self.rng.choices([4, 5, 6, 7, 8], weights=[1, 2, 2, 3, 4])[0]
                    desig = 1 if i == 0 else (2 if i < 5 else self.rng.choice([3, 4]))
                    name = self.rng.choice(KANNADA_MALE_NAMES + KANNADA_FEMALE_NAMES)
                    dob = date(1970 + self.rng.randint(0, 28), self.rng.randint(1, 12), self.rng.randint(1, 28))
                    appt = dob + timedelta(days=365 * self.rng.randint(21, 30))
                    cur.execute("INSERT INTO Employee VALUES (?,?,?,?,?,?,?,?,?,?,0,?)",
                                (emp_id, did_, uid, rank, desig, f"KGID{emp_id}", name,
                                 dob.isoformat(), self.rng.choices([1, 2], weights=[8, 2])[0],
                                 self.rng.randint(1, 8), appt.isoformat()))
                    emps.append(emp_id)
                self.employees_by_unit[uid] = emps

        for (hid, hname), subs in CRIME_TAXONOMY.items():
            cur.execute("INSERT INTO CrimeHead VALUES (?,?,1)", (hid, hname))
            for seq, (sid, sname, act, sec, grav, w) in enumerate(subs, 1):
                cur.execute("INSERT INTO CrimeSubHead VALUES (?,?,?,?)", (sid, hid, sname, seq))
                cur.execute("INSERT INTO CrimeHeadActSection VALUES (?,?,?)", (hid, act, sec))
                cur.execute("INSERT INTO Section VALUES (?,?,?,1)", (act, sec, sname))
                self.subheads.append((sid, sname, act, sec, grav, w, hid))
                self.head_of[sid] = hid
        for bns_sec, (lact, lsec) in LEGACY_MAP.items():
            cur.execute("INSERT INTO Section VALUES (?,?,?,1)", (lact, lsec, f"Legacy equivalent of BNS {bns_sec}"))

        # person pool; first `repeat_offender_pool` + ring are stable identities
        v = self.cfg["volumes"]
        for i in range(v["person_pool"]):
            male = self.rng.random() < 0.55
            first = self.rng.choice(KANNADA_MALE_NAMES if male else KANNADA_FEMALE_NAMES)
            name = f"{first} {self.rng.choice(SURNAMES)}"
            self.persons.append((name, 1 if male else 2, self.rng.randint(18, 65)))
        self.repeat_pool = [self.persons[i] for i in range(v["repeat_offender_pool"])]
        ring_cfg = self.cfg["planted"]["offender_ring"]
        self.ring_members = [self.persons[v["repeat_offender_pool"] + i] for i in range(ring_cfg["size"])]

    # ---------- helpers ----------
    def pick_date(self, subhead):
        cfg = self.cfg["planted"]["seasonal"]
        span = (self.end - self.start).days
        for _ in range(200):
            dt = self.start + timedelta(days=self.rng.randint(0, span))
            if subhead == cfg["crime_subhead"] and dt.month not in cfg["months"]:
                # rejection-sample: keep non-festival dates with p = 1/multiplier,
                # which makes festival months ~multiplier x the rest
                if self.rng.random() > 1 / cfg["multiplier"]:
                    continue
            return dt
        return dt

    def crime_no(self, cat, did_, serial, year):
        key = (did_ * 100 + serial, cat, year)
        self.serials[key] = self.serials.get(key, 0) + 1
        return f"{cat}{did_:04d}{serial:04d}{year:04d}{self.serials[key]:05d}"

    def status_for(self, reg_date):
        age_days = (self.end - reg_date).days
        if age_days < 90:
            return self.rng.choices([1, 2], weights=[85, 15])[0]
        if age_days < 365:
            return self.rng.choices([1, 2, 3, 4], weights=[40, 40, 5, 15])[0]
        return self.rng.choices([1, 2, 3, 4, 5, 6, 7], weights=[10, 35, 6, 24, 12, 10, 3])[0]

    def brief(self, sid, sname, dist_name, comp, io_name, dt):
        t = BRIEF_FACT_TEMPLATES.get(sid, BRIEF_FACT_TEMPLATES["default"])
        return t.format(
            comp=comp, dist=dist_name, crime=sname, date=dt.strftime("%d-%m-%Y"),
            locality=self.rng.choice(LOCALITIES), io=io_name,
            item=self.rng.choice(ITEMS), value=self.rng.randrange(5, 500) * 1000,
            weight=self.rng.randint(10, 60), time=f"{self.rng.randint(6, 22):02d}:{self.rng.randint(0, 59):02d}",
            vehicle=self.rng.choice(VEHICLES), reg=f"KA{self.rng.randint(1, 60):02d}{'ABCDEFGH'[self.rng.randint(0, 7)]}{'ABCDEFGH'[self.rng.randint(0, 7)]}{self.rng.randint(1000, 9999)}",
            qty=self.rng.randint(20, 900),
            extra=self.rng.choice(["Scene of crime inspected.", "CCTV footage being collected.",
                                   "Dog squad and FSL visited the spot.", "Nearby witnesses examined.",
                                   "Accused absconding.", ""]))

    def person_for_accused(self):
        r = self.rng.random()
        if r < 0.06:
            return self.rng.choice(self.repeat_pool)
        return self.rng.choice(self.persons)

    # ---------- case emission ----------
    def emit_case(self, dt, did_, serial, sub, hour=None, latlon=None, accused_people=None):
        sid, sname, act, sec, grav, w, hid = sub
        self.case_id += 1
        cid = self.case_id
        uid = self.station_by_key[(did_, serial)]
        dname = next(x[1] for x in DISTRICTS if x[0] == did_)
        ulat, ulon = next((u[4], u[5]) for u in self.units if u[0] == uid)
        cat = 3 if sid == 902 else (4 if sid in (701, 702) and self.rng.random() < 0.3 else (8 if self.rng.random() < 0.01 else 1))
        year = dt.year
        crime_no = self.crime_no(cat, did_, serial, year)
        h = hour if hour is not None else self.rng.choices(range(24), weights=[2,1,1,1,1,1,2,3,4,5,5,5,5,5,5,5,6,7,8,8,7,6,4,3])[0]
        inc_from = datetime(dt.year, dt.month, dt.day, h, self.rng.randint(0, 59))
        inc_to = inc_from + timedelta(hours=self.rng.randint(0, 8))
        info = inc_to + timedelta(hours=self.rng.randint(1, 48))
        reg_date = info.date()
        if latlon:
            lat, lon = latlon
        else:
            lat, lon = ulat + self.rng.uniform(-0.05, 0.05), ulon + self.rng.uniform(-0.05, 0.05)
        status = self.status_for(reg_date)
        io = self.rng.choice(self.employees_by_unit[uid])
        court = self.rng.choice(self.courts_by_district[did_])
        use_legacy = reg_date < BNS_CUTOVER and act == "BNS"
        a_act, a_sec = (LEGACY_MAP.get(sec, (act, sec)) if use_legacy else (act, sec))

        comp_p = self.rng.choice(self.persons)
        comp_name = comp_p[0]
        self.rows["CaseMaster"].append((cid, crime_no, crime_no[-9:], reg_date.isoformat(), io, uid, cat,
                                        1 if grav == "Heinous" else 2, hid, sid, status, court,
                                        inc_from.isoformat(sep=" "), inc_to.isoformat(sep=" "),
                                        info.isoformat(sep=" "), round(lat, 6), round(lon, 6),
                                        self.brief(sid, sname, dname, comp_name, "IO", dt)))
        self.rows["ComplainantDetails"].append((None, cid, comp_name,
                                                max(18, min(80, int(self.rng.gauss(38, 12)))),
                                                self.rng.choices([o[0] for o in OCCUPATIONS], weights=OCCUPATION_WEIGHTS)[0],
                                                self.rng.choices([r[0] for r in RELIGIONS], weights=RELIGION_WEIGHTS)[0],
                                                self.rng.choices([c[0] for c in CASTES], weights=CASTE_WEIGHTS)[0],
                                                comp_p[1]))
        # victims
        n_vic = 1 if sid in (101, 102, 103, 201, 202, 203, 204, 302, 801, 802, 901, 902) else self.rng.choices([0, 1, 2], weights=[5, 4, 1])[0]
        for _ in range(n_vic):
            vp = self.rng.choice(self.persons)
            g = 2 if sid in (201, 202, 203, 204, 302) else vp[1]
            self.rows["Victim"].append((None, cid, vp[0] if self.rng.random() > 0.3 else comp_name,
                                        max(7, min(85, int(self.rng.gauss(35, 14)))), g, "0"))
        # accused
        if accused_people is None:
            known = self.rng.random() < (0.85 if sid in (202, 85, 103, 701) else 0.55)
            n_acc = self.rng.choices([1, 2, 3], weights=[6, 3, 1])[0] if known else 0
            accused_people = [self.person_for_accused() for _ in range(n_acc)]
        for i, ap in enumerate(accused_people, 1):
            self.rows["Accused"].append((None, cid, ap[0], ap[2], ap[1], f"A{i}"))
            if self.rng.random() < 0.45:
                self.rows["ArrestSurrender"].append((None, cid, self.rng.choices([1, 2], weights=[8, 2])[0],
                                                     (reg_date + timedelta(days=self.rng.randint(0, 120))).isoformat(),
                                                     29, did_, uid, io, court, None, 1 if i == 1 else 0, 0))
        # sections
        self.rows["ActSectionAssociation"].append((cid, a_act, a_sec, 1, 1))
        if len(accused_people) > 1:
            common = ("BNS", "3(5)") if not use_legacy and a_act == "BNS" else ("IPC", "34")
            self.rows["ActSectionAssociation"].append((cid, common[0], common[1], 2, 2))
        # chargesheet
        if status in (2, 5, 6):
            self.rows["ChargesheetDetails"].append((None, cid, (reg_date + timedelta(days=self.rng.randint(60, 300))).isoformat(), "A", io))
        elif status == 3:
            self.rows["ChargesheetDetails"].append((None, cid, (reg_date + timedelta(days=self.rng.randint(60, 300))).isoformat(), "B", io))
        elif status == 4:
            self.rows["ChargesheetDetails"].append((None, cid, (reg_date + timedelta(days=self.rng.randint(90, 400))).isoformat(), "C", io))
        return cid

    # ---------- main generation ----------
    def generate(self, cur, n_cases):
        dist_ids = [x[0] for x in DISTRICTS]
        dist_weights = [10 if i == 0 else (3 if i < 6 else 1.5) for i in range(len(DISTRICTS))]
        sub_w = [s[5] for s in self.subheads]

        planted = self.cfg["planted"]
        hotspot_extra = {"hs_snatching_blr": 180, "hs_ndps_mlr": 60, "hs_vehicle_bgv": 120}
        ring = planted["offender_ring"]
        n_base = n_cases - sum(hotspot_extra.values()) - ring["total_cases"]

        for _ in range(n_base):
            sub = self.rng.choices(self.subheads, weights=sub_w)[0]
            did_ = self.rng.choices(dist_ids, weights=dist_weights)[0]
            n_st = 10 if did_ != 4401 else len(STATION_SUFFIXES)
            serial = self.rng.randint(1, n_st)
            dt = self.pick_date(sub[0])
            self.emit_case(dt, did_, serial, sub)

        # planted hotspots
        for hs in planted["hotspots"]:
            sub = next(s for s in self.subheads if s[0] == hs["crime_subhead"])
            w0, w1 = d(hs["window"][0]), d(hs["window"][1])
            hlo, hhi = hs["hour_band"]
            uid0 = self.station_by_key[(hs["district_id"], hs["station_serials"][0])]
            base = next((u[4], u[5]) for u in self.units if u[0] == uid0)
            for _ in range(hotspot_extra[hs["id"]]):
                dt = w0 + timedelta(days=self.rng.randint(0, (w1 - w0).days))
                serial = self.rng.choice(hs["station_serials"])
                hour = self.rng.randint(hlo, hhi) if hlo <= hhi else (self.rng.randint(hlo, 23) if self.rng.random() < 0.6 else self.rng.randint(0, hhi))
                latlon = (base[0] + self.rng.uniform(-0.012, 0.012), base[1] + self.rng.uniform(-0.012, 0.012))
                self.emit_case(dt, hs["district_id"], serial, sub, hour=hour, latlon=latlon)
            self.truth["expected"][hs["id"]] = {"extra_cases": hotspot_extra[hs["id"]], "crime_subhead": hs["crime_subhead"]}

        # planted offender ring
        sub = next(s for s in self.subheads if s[0] == ring["crime_subhead"])
        w0, w1 = d(ring["window"][0]), d(ring["window"][1])
        kingpin = self.ring_members[0]
        ring_case_ids = []
        for i in range(ring["total_cases"]):
            dt = w0 + timedelta(days=self.rng.randint(0, (w1 - w0).days))
            did_ = self.rng.choice(ring["districts"])
            n_st = 10 if did_ != 4401 else len(STATION_SUFFIXES)
            serial = self.rng.randint(1, n_st)
            crew = [kingpin] if i < ring["kingpin_cases"] else []
            others = [m for m in self.ring_members[1:] if m not in crew]
            crew += self.rng.sample(others, self.rng.randint(2, 4))
            ring_case_ids.append(self.emit_case(dt, did_, serial, sub, accused_people=crew))
        self.truth["expected"][ring["id"]] = {
            "kingpin": kingpin[0], "members": [m[0] for m in self.ring_members],
            "case_ids": ring_case_ids, "total_cases": ring["total_cases"]}
        self.truth["expected"][planted["seasonal"]["id"]] = {"months": planted["seasonal"]["months"]}

        # bulk insert
        ins = {
            "CaseMaster": "INSERT INTO CaseMaster VALUES (" + ",".join(["?"] * 18) + ")",
            "ComplainantDetails": "INSERT INTO ComplainantDetails VALUES (?,?,?,?,?,?,?,?)",
            "Victim": "INSERT INTO Victim VALUES (?,?,?,?,?,?)",
            "Accused": "INSERT INTO Accused VALUES (?,?,?,?,?,?)",
            "ActSectionAssociation": "INSERT INTO ActSectionAssociation VALUES (?,?,?,?,?)",
            "ArrestSurrender": "INSERT INTO ArrestSurrender VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            "ChargesheetDetails": "INSERT INTO ChargesheetDetails VALUES (?,?,?,?,?)",
        }
        for t, rows in self.rows.items():
            cur.executemany(ins[t], rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "config.yaml"))
    ap.add_argument("--cases", type=int, default=None)
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    n_cases = args.cases or cfg["volumes"]["cases"]

    out_dir = os.path.join(os.path.dirname(os.path.abspath(args.config)), cfg["output_dir"])
    os.makedirs(out_dir, exist_ok=True)
    db_path = os.path.join(out_dir, f"drishti-{cfg['run_id']}.db")
    if os.path.exists(db_path):
        os.rename(db_path, db_path + ".bak")  # never destroy a previous run

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.executescript(DDL)
    g = Gen(cfg)
    g.build_reference(cur)
    g.generate(cur, n_cases)
    con.commit()

    truth_path = os.path.join(out_dir, f"ground_truth-{cfg['run_id']}.json")
    json.dump(g.truth, open(truth_path, "w"), indent=2, default=str)

    for t in ["CaseMaster", "Accused", "Victim", "ComplainantDetails", "ArrestSurrender", "ChargesheetDetails", "Unit", "Employee"]:
        print(f"{t:22s} {cur.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:>8}")
    print(f"\ndb:    {db_path}\ntruth: {truth_path}")
    con.close()


if __name__ == "__main__":
    main()
