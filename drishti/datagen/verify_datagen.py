#!/usr/bin/env python3
"""Numbered checks that the generated dataset is coherent AND that the planted
patterns are rediscoverable. The generator is a generator; this is its checker.

Usage: python verify_datagen.py [--config config.yaml]
"""
import argparse, json, os, re, sqlite3, sys
import yaml

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "config.yaml"))
    args = ap.parse_args()
    cfg = yaml.safe_load(open(args.config))
    out_dir = os.path.join(os.path.dirname(os.path.abspath(args.config)), cfg["output_dir"])
    db = os.path.join(out_dir, f"drishti-{cfg['run_id']}.db")
    truth = json.load(open(os.path.join(out_dir, f"ground_truth-{cfg['run_id']}.json")))
    con = sqlite3.connect(db)
    q = lambda s, *p: con.execute(s, p).fetchall()
    checks, fails = [], 0

    def check(n, name, ok, detail=""):
        nonlocal fails
        status = "PASS" if ok else "FAIL"
        if not ok:
            fails += 1
        checks.append(f"[{n:02d}] {status}  {name}  {detail}")

    n_cases = q("SELECT COUNT(*) FROM CaseMaster")[0][0]
    check(1, "case volume matches config", n_cases == cfg["volumes"]["cases"], f"({n_cases})")

    bad_fmt = q("SELECT COUNT(*) FROM CaseMaster WHERE LENGTH(CrimeNo) != 18")[0][0]
    dupes = q("SELECT COUNT(*) FROM (SELECT CrimeNo FROM CaseMaster GROUP BY CrimeNo HAVING COUNT(*)>1)")[0][0]
    check(2, "CrimeNo 18-digit format + unique", bad_fmt == 0 and dupes == 0, f"(bad={bad_fmt}, dupes={dupes})")

    caseno_bad = q("SELECT COUNT(*) FROM CaseMaster WHERE CaseNo != SUBSTR(CrimeNo, -9)")[0][0]
    check(3, "CaseNo = last 9 of CrimeNo", caseno_bad == 0)

    orphans = q("""SELECT COUNT(*) FROM CaseMaster c
                   LEFT JOIN Unit u ON c.PoliceStationID=u.UnitID
                   LEFT JOIN Employee e ON c.PolicePersonID=e.EmployeeID
                   LEFT JOIN CrimeSubHead s ON c.CrimeMinorHeadID=s.CrimeSubHeadID
                   WHERE u.UnitID IS NULL OR e.EmployeeID IS NULL OR s.CrimeSubHeadID IS NULL""")[0][0]
    check(4, "FK integrity (station, IO, subhead)", orphans == 0, f"(orphans={orphans})")

    # 5: hotspot rediscovery — planted cell vs same-crime rate in rest of the district's stations
    all_ok = True
    details = []
    for hs in truth["planted"]["hotspots"]:
        uids = [hs["district_id"] * 100 + s for s in hs["station_serials"]]
        w0, w1 = hs["window"]
        in_cell = q(f"""SELECT COUNT(*) FROM CaseMaster WHERE CrimeMinorHeadID=? AND
                        PoliceStationID IN ({','.join(map(str,uids))}) AND CrimeRegisteredDate BETWEEN ? AND ?""",
                    hs["crime_subhead"], str(w0), str(w1))[0][0]
        other = q("""SELECT COUNT(*), COUNT(DISTINCT PoliceStationID) FROM CaseMaster c JOIN Unit u ON c.PoliceStationID=u.UnitID
                     WHERE c.CrimeMinorHeadID=? AND u.DistrictID=? AND c.PoliceStationID NOT IN ({})
                     AND CrimeRegisteredDate BETWEEN ? AND ?""".format(','.join(map(str, uids))),
                  hs["crime_subhead"], hs["district_id"], str(w0), str(w1))[0]
        per_station_cell = in_cell / len(uids)
        per_station_other = (other[0] / other[1]) if other[1] else 0.0
        ratio = per_station_cell / per_station_other if per_station_other else float("inf")
        ok = ratio >= 2.0
        all_ok &= ok
        details.append(f"{hs['id']}:{ratio:.1f}x")
    check(5, "planted hotspots >=2x per-station baseline", all_ok, f"({', '.join(details)})")

    # 6: offender ring — kingpin case count + co-occurrence component
    ring = truth["expected"][truth["planted"]["offender_ring"]["id"]]
    kp_cases = q("SELECT COUNT(DISTINCT CaseMasterID) FROM Accused WHERE AccusedName=?", ring["kingpin"])[0][0]
    pair_rows = q("""SELECT COUNT(*) FROM Accused a JOIN Accused b
                     ON a.CaseMasterID=b.CaseMasterID AND a.AccusedName < b.AccusedName
                     WHERE a.AccusedName IN ({0}) AND b.AccusedName IN ({0})""".format(
        ",".join("?" * len(ring["members"]))), *(ring["members"] * 2))[0][0]
    check(6, "ring: kingpin >=8 cases, member co-occurrence dense", kp_cases >= 8 and pair_rows >= 30,
          f"(kingpin={kp_cases}, pairs={pair_rows})")

    # 7: seasonal wave
    rows = q("""SELECT CAST(STRFTIME('%m', CrimeRegisteredDate) AS INT), COUNT(*) FROM CaseMaster
                WHERE CrimeMinorHeadID=? GROUP BY 1""", truth["planted"]["seasonal"]["crime_subhead"])
    by_m = dict(rows)
    fest = sum(by_m.get(m, 0) for m in truth["planted"]["seasonal"]["months"]) / 3
    rest = sum(v for k, v in by_m.items() if k not in truth["planted"]["seasonal"]["months"]) / 9
    check(7, "festival-months burglary >=1.4x rest", rest > 0 and fest / rest >= 1.4, f"({fest/rest:.2f}x)")

    cs_bad = q("""SELECT COUNT(*) FROM CaseMaster c LEFT JOIN ChargesheetDetails d ON c.CaseMasterID=d.CaseMasterID
                  WHERE c.CaseStatusID IN (2,5,6) AND (d.cstype IS NULL OR d.cstype != 'A')""")[0][0]
    check(8, "chargesheet consistency for disposed statuses", cs_bad == 0, f"(bad={cs_bad})")

    geo_bad = q("SELECT COUNT(*) FROM CaseMaster WHERE latitude NOT BETWEEN 11.5 AND 18.5 OR longitude NOT BETWEEN 74.0 AND 78.6")[0][0]
    check(9, "lat/long inside Karnataka bounds", geo_bad == 0, f"(bad={geo_bad})")

    date_bad = q("SELECT COUNT(*) FROM CaseMaster WHERE CrimeRegisteredDate < ? OR CrimeRegisteredDate > ?",
                 str(cfg["date_start"]), str((__import__('datetime').date.fromisoformat(str(cfg["date_end"])) .__add__(__import__('datetime').timedelta(days=5)))))[0][0]
    check(10, "registration dates inside configured window(+5d)", date_bad == 0, f"(bad={date_bad})")

    age_bad = q("SELECT COUNT(*) FROM Accused WHERE AgeYear NOT BETWEEN 12 AND 90")[0][0]
    check(11, "accused ages sane", age_bad == 0)

    legacy_bad = q("""SELECT COUNT(*) FROM CaseMaster c JOIN ActSectionAssociation a ON c.CaseMasterID=a.CaseMasterID
                      WHERE c.CrimeRegisteredDate < '2024-07-01' AND a.ActID='BNS'""")[0][0]
    check(12, "no BNS sections on pre-Jul-2024 cases", legacy_bad == 0, f"(bad={legacy_bad})")

    repeat = q("""SELECT COUNT(*) FROM (SELECT AccusedName FROM Accused GROUP BY AccusedName
                  HAVING COUNT(DISTINCT CaseMasterID) >= 3)""")[0][0]
    check(13, "repeat offenders exist (>=3 cases)", repeat >= 10, f"({repeat} persons)")

    print("\n".join(checks))
    print(f"\n{13 - fails}/13 checks passed")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
