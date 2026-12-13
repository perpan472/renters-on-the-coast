"""Rebuild the 2011 ACS North Carolina geography file from a browser-printed PDF.

Census's server rejects automated requests for g20115nc.csv, so this file was
printed from g20115nc.txt in Safari. The script parses that PDF, writes
manual_downloads/g20115nc.csv in the layout the notebook's Section 4 reads, and
refuses to write anything unless block groups add up to Census's own 2011 tract totals.

Run from the Coastal_renters folder after the notebook has downloaded the 2011
tract-level population (Section 2):
    python manual_downloads/build_g20115nc_from_pdf.py
"""
import glob
import io
import re
import zipfile
from pathlib import Path

import pandas as pd
import pypdf
import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "manual_downloads" / "g20115nc.csv"
SEQ_URL = (
    "https://www2.census.gov/acs2011_5yr/summaryfile/2007-2011_ACSSF_By_State_By_Sequence_Table_Subset/"
    "NorthCarolina/Tracts_Block_Groups_Only/20115nc0003000.zip"
)
TRACT_TOTALS = ROOT / "US_lowlying_tract_tenure/acs_raw_population/acs_population_tract_2011_all_states.csv"
POP_COL = 129  # same B01003 position the notebook uses for 2011

# ---- 1. Parse: each record is an "ACSSF NC..." line, then a GEOID further on
pdf_path = glob.glob(str(ROOT / "*g20115nc.txt.pdf"))[0]
text = "\n".join((p.extract_text() or "") for p in pypdf.PdfReader(pdf_path).pages)

header = re.compile(r"^ACSSF NC(\d{3})([0-9A-Z]{2})(\d{7})(.*)$", re.M)
matches = list(header.finditer(text))
geoid_re = re.compile(r"\b(\d{3})([0-9A-Z]{2})US([0-9A-Z]+)\b")

records = []
for m, nxt in zip(matches, matches[1:] + [None]):
    block = text[m.end(3): nxt.start() if nxt else len(text)]
    g = geoid_re.search(block)
    records.append({
        "SUMLEVEL": m.group(1),
        "COMPONENT": m.group(2),
        "LOGRECNO": m.group(3),
        "line": m.group(0),
        "geo_sumlevel": g.group(1) if g else None,
        "geo_digits": g.group(3) if g else None,
    })
rec = pd.DataFrame(records)
print("records parsed:", len(rec))

# ---- 2. Internal consistency
assert rec["LOGRECNO"].is_unique, "duplicate LOGRECNO"
numbers = rec["LOGRECNO"].astype(int)
assert numbers.min() == 1 and numbers.max() == len(rec), (
    f"LOGRECNO not contiguous: {numbers.min()}..{numbers.max()} for {len(rec)} records"
)
assert (rec["SUMLEVEL"] == rec["geo_sumlevel"]).all(), "summary level disagrees with GEOID"

bg = rec[(rec["SUMLEVEL"] == "150") & (rec["COMPONENT"] == "00")].copy()
assert bg["geo_digits"].str.len().eq(12).all(), "block group GEOID is not 12 digits"
assert bg["geo_digits"].is_unique, "duplicate block group GEOID"
assert bg["geo_digits"].str[:2].eq("37").all(), "non-NC block group"
bg["state"] = bg["geo_digits"].str[:2]
bg["county"] = bg["geo_digits"].str[2:5]
bg["tract"] = bg["geo_digits"].str[5:11]
bg["block_group"] = bg["geo_digits"].str[11]

# Fixed-width positions on the record's first line must agree with the GEOID (1-indexed: STATE 26-27, COUNTY 28-30, TRACT 41-46, BLKGRP 47)
fixed = bg["line"].str[25:27] + bg["line"].str[27:30] + bg["line"].str[40:46] + bg["line"].str[46:47]
assert (fixed == bg["geo_digits"]).all(), f"fixed-width fields disagree with GEOID in {(fixed != bg['geo_digits']).sum()} records"
print("block groups:", len(bg), "| tracts:", bg["geo_digits"].str[:11].nunique(), "| counties:", bg["county"].nunique())

# ---- 3. External check: block groups must sum to Census's own tract totals
response = requests.get(SEQ_URL, timeout=180)
response.raise_for_status()
with zipfile.ZipFile(io.BytesIO(response.content)) as z:
    name = [n for n in z.namelist() if Path(n).name.lower().startswith("e")][0]
    est = pd.read_csv(z.open(name), header=None, usecols=[5, POP_COL], dtype=str)
est.columns = ["LOGRECNO", "pop"]
est["pop"] = pd.to_numeric(est["pop"], errors="coerce")

joined = bg.merge(est, on="LOGRECNO", how="left", validate="one_to_one")
assert joined["pop"].notna().all(), f"{joined['pop'].isna().sum()} block groups have no estimate"
summed = joined.groupby(joined["geo_digits"].str[:11])["pop"].sum()

truth = pd.read_csv(TRACT_TOTALS, dtype={"tract_GEOID": str})
truth["tract_GEOID"] = truth["tract_GEOID"].str.zfill(11)
truth = truth[truth["tract_GEOID"].str[:2] == "37"].set_index("tract_GEOID")["total_population"]

both = pd.concat([summed.rename("bg_sum"), truth.rename("tract")], axis=1)
print("tracts in PDF only:", both["tract"].isna().sum(), "| tracts in Census totals only:", both["bg_sum"].isna().sum())
both = both.dropna()
exact = (both["bg_sum"] == both["tract"]).mean()
print(f"tracts compared: {len(both)} | exact match: {exact:.2%} | NC total, BG sum {both['bg_sum'].sum():,.0f} vs tract {both['tract'].sum():,.0f}")
assert len(both) == len(truth) and exact == 1.0, "block groups do not reproduce Census tract totals; not writing the file"

# ---- 4. Write in the layout Section 4 reads (header=None, columns 2, 4, 9, 10, 13, 14)
out = pd.DataFrame({
    0: "ACSSF", 1: "NC", 2: "150", 3: "00", 4: bg["LOGRECNO"].values,
    5: "", 6: "", 7: "", 8: "",
    9: bg["state"].values, 10: bg["county"].values, 11: "", 12: "",
    13: bg["tract"].values, 14: bg["block_group"].values,
})
OUT.parent.mkdir(exist_ok=True)
out.to_csv(OUT, header=False, index=False)
print("wrote", OUT, "rows:", len(out))
