# Whole-population values by region from the DHS Program API (published survey tables, no microdata),
# for the countries whose map compares a displaced group with the whole country.
# Writes build/dhs_regional.json. Region outlines: build/bounds/<ISO>.geojson (geoBoundaries gbOpen).
import json, os, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
IND = {"6.1.1": "WS_SRCE_P_BAS", "6.2.1": "WS_TLET_P_BAS", "7.1.1": "HC_ELEC_P_ELC"}
WHAT = {"6.1.1": "people with basic drinking water", "6.2.1": "people with basic sanitation", "7.1.1": "people with electricity at home"}
# country: (DHS code, survey id, sdg codes, region level: "top" = regions, "sub" = rows starting with "..", alias DHS label -> outline name)
C = {
 "RWA": ("RW", "RW2025DHS", ["6.1.1", "6.2.1", "7.1.1"], "top", {"Kigali": "City of Kigali", "South": "Southern Province", "West": "Western Province", "North": "Northern Province", "East": "Eastern Province"}),
 "KEN": ("KE", "KE2022DHS", ["6.1.1", "6.2.1", "7.1.1"], "sub", {"Elgeyo Marakwet": "Elgeyo-Marakwet", "Tharaka-Nithi": "Tharaka", "Trans-Nzoia": "Trans Nzoia", "Nairobi": "Nairobi"}),
 "COD": ("CD", "CD2023DHS", ["7.1.1"], "sub", {"Equateur (>= 2015)": "Equateur", "Kasai-Oriental (>= 2015)": "Kasaï-Oriental", "Kasai-Central": "Kasaï-Central", "Kasai": "Kasaï", "Mai-Ndombe": "Maï-Ndombe",
         "Haut-Lomani": "Haut-Lomami", "Lomani": "Lomami", "Tanganyka": "Tanganyika", "Nord-Kivu": "Nord-Kivu", "Sud-Kivu": "Sud-Kivu", "Kinshasa": "Kinshasa", "Maniema": "Maniema", "Bas-Congo": "Kongo-Central"}),
 "MWI": ("MW", "MW2024DHS", ["6.1.1", "6.2.1"], "top", {"Northern": "Northern Region", "Central": "Central Region", "Southern": "Southern Region"}),
 "NGA": ("NG", None, ["7.1.1"], "sub", {"FCT Abuja": "Federal Capital Territory"}),
}
out = {}
for iso, (cc, sid, codes, lvl, alias) in C.items():
    u = "https://api.dhsprogram.com/rest/dhs/data?" + urllib.parse.urlencode({"countryIds": cc, "indicatorIds": ",".join(IND[c] for c in codes), "breakdown": "subnational", "surveyYearStart": 2015, "f": "json", "perpage": 5000})
    rows = [x for x in json.load(urllib.request.urlopen(u, timeout=180))["Data"] if not x["ByVariableLabel"]]; time.sleep(.5)
    sid = sid or max(x["SurveyId"] for x in rows if x["SurveyId"].endswith("DHS"))
    rows = [x for x in rows if x["SurveyId"] == sid]
    nat = "https://api.dhsprogram.com/rest/dhs/data?" + urllib.parse.urlencode({"surveyIds": sid, "indicatorIds": ",".join(IND[c] for c in codes), "breakdown": "national", "f": "json"})
    natv = {x["IndicatorId"]: x["Value"] for x in json.load(urllib.request.urlopen(nat, timeout=180))["Data"] if not x["ByVariableLabel"]}
    sv = rows[0]
    o = {"survey": sv["SurveyId"], "year": str(sv["SurveyYearLabel"] if "SurveyYearLabel" in sv else sv["SurveyYear"]), "ind": {}}
    for c in codes:
        vals = {}
        for x in rows:
            if x["IndicatorId"] != IND[c]: continue
            lab = x["CharacteristicLabel"]; sub = lab.startswith("..")
            if (lvl == "sub") != sub and not (lvl == "sub" and lab in alias): continue
            k = lab.lstrip("."); vals[alias.get(k, k)] = round(x["Value"])
        o["ind"][c] = {"what": WHAT[c], "dhs": IND[c], "nat": round(natv.get(IND[c], 0)), "vals": vals}
    out[iso] = o; print(iso, sid, {c: len(v["vals"]) for c, v in o["ind"].items()})
json.dump(out, open(os.path.join(HERE, "dhs_regional.json"), "w"), indent=1, ensure_ascii=False)
