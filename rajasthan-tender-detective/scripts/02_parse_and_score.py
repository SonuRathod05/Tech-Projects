import os
import re
import glob
from io import StringIO
import pandas as pd
import numpy as np
import networkx as nx
from bs4 import BeautifulSoup
from rapidfuzz import process, fuzz

HTML_DIR = "data_raw/html"
OUT_DIR = "data_clean"
os.makedirs(OUT_DIR, exist_ok=True)

def clean_company_name(name):
    if not isinstance(name, str):
        return "UNKNOWN"
    s = name.upper().strip()
    s = re.sub(r"\b(M/S|MS|PVT|PRIVATE|LTD|LIMITED|CO|COMPANY|ENTERPRISES|CONSTRUCTION|CONST)\b\.?", "", s)
    s = re.sub(r"[^A-Z0-9\s]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s if s else name.upper().strip()

def parse_money(val):
    if pd.isna(val):
        return np.nan
    s = re.sub(r"[^\d.]", "", str(val))
    try:
        v = float(s) if s else np.nan
        return v if (pd.notna(v) and v > 100) else np.nan
    except ValueError:
        return np.nan

def parse_html_file(filepath):
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        soup = BeautifulSoup(f.read(), "html.parser")

    tables = pd.read_html(StringIO(str(soup)))

    tender_info = {
        "tender_id": os.path.basename(filepath).replace(".html", ""),
        "org_chain": "",
        "ref_no": "",
        "title": "",
        "chairperson": "",
        "contract_date": "",
        "awarded_value": np.nan,
        "completion_days": np.nan,
        "winner_name": ""
    }

    for df in tables:
        if df.shape[1] >= 2 and df.shape[0] <= 12:
            for _, row in df.iterrows():
                k = str(row.iloc[0]).strip().rstrip(":").strip()
                v = str(row.iloc[1]).strip()
                if "Organisation Chain" in k or "Organization Chain" in k:
                    tender_info["org_chain"] = v
                elif "Tender ID" in k:
                    tender_info["tender_id"] = v
                elif "Tender Ref No" in k:
                    tender_info["ref_no"] = v
                elif "Tender Title" in k:
                    tender_info["title"] = v
                elif "Committee Chairperson" in k and "Name" in k:
                    tender_info["chairperson"] = v
                elif "Contract Date" in k:
                    tender_info["contract_date"] = v
                elif "Total Contract Value" in k:
                    tender_info["awarded_value"] = parse_money(v)
                elif "Work Completion Period" in k:
                    tender_info["completion_days"] = parse_money(v)

    bids = []
    fin_quotes = {}

    for df in tables:
        flat = df.astype(str).values.flatten()
        joined = " ".join(str(x) for x in flat)

        # Financial Evaluation Bid List
        if "Financial Evaluation Bid List" in joined and "Bidder Name" in joined:
            for _, row in df.iterrows():
                vals = [str(x).strip() for x in row.dropna().tolist()]
                # Skip header rows
                if any(h in vals for h in ["Bidder Name", "Financial Evaluation Bid List"]):
                    continue
                # Find bidder name (first alphabetic string > 2 chars that isn't L1/L2)
                name_candidates = [v for v in vals if re.search(r"[A-Za-z]{3,}", v) and not re.match(r"^L\d+$", v)]
                money_candidates = [parse_money(v) for v in vals if parse_money(v) and parse_money(v) > 10000]
                if name_candidates and money_candidates:
                    fin_quotes[name_candidates[0]] = money_candidates[-1]

        # Bids List (All applicants + Status)
        elif "Bids List" in joined and "Bidder Name" in joined and "Financial" not in joined and "Awarded" not in joined:
            for _, row in df.iterrows():
                vals = [str(x).strip() for x in row.dropna().tolist()]
                if len(vals) >= 5 and vals[0].isdigit():
                    bids.append({
                        "tender_id": tender_info["tender_id"],
                        "bid_number": vals[1],
                        "raw_bidder_name": vals[2],
                        "submitted_date": vals[3],
                        "status": vals[4],
                        "rank": vals[5] if len(vals) > 5 else ""
                    })

        # Awarded Bids List
        elif "Awarded Bids List" in joined and "Awarded Value" in joined:
            for _, row in df.iterrows():
                vals = [str(x).strip() for x in row.dropna().tolist()]
                if any(h in vals for h in ["Bidder Name", "Awarded Bids List"]):
                    continue
                name_candidates = [v for v in vals if re.search(r"[A-Za-z]{3,}", v) and v != "INR"]
                money_candidates = [parse_money(v) for v in vals if parse_money(v) and parse_money(v) > 10000]
                if name_candidates:
                    tender_info["winner_name"] = name_candidates[0]
                if money_candidates and pd.isna(tender_info["awarded_value"]):
                    tender_info["awarded_value"] = money_candidates[-1]

    for b in bids:
        b["quoted_value"] = fin_quotes.get(b["raw_bidder_name"], np.nan)
        # Fallback winner from Bids List if Awarded table didn't populate
        if not tender_info["winner_name"] and "Accepted-AOC" in str(b["status"]):
            tender_info["winner_name"] = b["raw_bidder_name"]

    return tender_info, bids

print("1. Parsing all HTML tender files...")
all_tenders, all_bids = [], []
for fp in sorted(glob.glob(os.path.join(HTML_DIR, "*.html"))):
    t_info, b_list = parse_html_file(fp)
    all_tenders.append(t_info)
    all_bids.extend(b_list)

df_tenders = pd.DataFrame(all_tenders)
df_bids = pd.DataFrame(all_bids)

print("2. Normalizing contractor names with RapidFuzz...")
unique_names = df_bids["raw_bidder_name"].dropna().unique().tolist()
canonical_map, canon_list = {}, []
for name in unique_names:
    cleaned = clean_company_name(name)
    if not canon_list:
        canon_list.append(cleaned)
        canonical_map[name] = cleaned
    else:
        match, score, _ = process.extractOne(cleaned, canon_list, scorer=fuzz.token_sort_ratio)
        if score >= 88:
            canonical_map[name] = match
        else:
            canon_list.append(cleaned)
            canonical_map[name] = cleaned

df_bids["bidder_clean"] = df_bids["raw_bidder_name"].map(canonical_map)
df_tenders["winner_clean"] = df_tenders["winner_name"].map(canonical_map).fillna(df_tenders["winner_name"])

print("3. Building Contractor Co-Bidding Graph...")
G = nx.Graph()
for tid, bidders in df_bids.groupby("tender_id")["bidder_clean"].apply(list).items():
    unique_b = list(set(bidders))
    for i in range(len(unique_b)):
        for j in range(i + 1, len(unique_b)):
            u, v = unique_b[i], unique_b[j]
            if G.has_edge(u, v):
                G[u][v]["weight"] += 1
            else:
                G.add_edge(u, v, weight=1)

pd.DataFrame([{"source": u, "target": v, "co_bids": d["weight"]} for u, v, d in G.edges(data=True)]).to_csv(
    os.path.join(OUT_DIR, "cartel_edges.csv"), index=False
)

print("4. Scoring Corruption Risk Index (CRI)...")
df_tenders["nit_base"] = df_tenders["ref_no"].astype(str).str.replace(r"\(\d+\)$", "", regex=True).str.strip()
nit_counts = df_tenders["nit_base"].value_counts().to_dict()

scored_rows = []
for _, t in df_tenders.iterrows():
    tid = t["tender_id"]
    t_bids = df_bids[df_bids["tender_id"] == tid]
    total_bidders = len(t_bids)
    qualified_bidders = t_bids["status"].str.contains("Accepted", case=False, na=False).sum()
    reasons = []

    val = t["awarded_value"] if pd.notna(t["awarded_value"]) else 0
    if total_bidders == 1 and val >= 500000:
        s_single = 100
        reasons.append(f"Single bidder on ₹{val/100000:.1f}L contract")
    elif total_bidders == 1:
        s_single = 75
        reasons.append("Single bidder")
    elif total_bidders == 2:
        s_single = 35
    else:
        s_single = 0

    if total_bidders >= 3 and qualified_bidders == 1:
        s_knockout = 100
        reasons.append(f"{total_bidders-1} of {total_bidders} bidders disqualified")
    elif total_bidders >= 2 and qualified_bidders < total_bidders:
        s_knockout = round(((total_bidders - qualified_bidders) / total_bidders) * 100)
        if s_knockout >= 50:
            reasons.append(f"High rejection rate ({qualified_bidders}/{total_bidders} passed)")
    else:
        s_knockout = 0

    quotes = sorted(t_bids["quoted_value"].dropna().tolist())
    s_spread = 0
    if len(quotes) >= 2 and quotes[0] > 0:
        spread_pct = ((quotes[1] - quotes[0]) / quotes[0]) * 100
        if spread_pct <= 1.5:
            s_spread = 90
            reasons.append(f"Tight L1-L2 bid gap ({spread_pct:.2f}%)")
        elif spread_pct <= 3.0:
            s_spread = 50
            reasons.append(f"Narrow L1-L2 bid gap ({spread_pct:.2f}%)")

    cluster_size = nit_counts.get(t["nit_base"], 1)
    if cluster_size >= 3 and t["nit_base"] != "":
        s_split = min(100, cluster_size * 25)
        reasons.append(f"Part of {cluster_size}-tender NIT cluster ({t['nit_base']})")
    else:
        s_split = 0

    b_list = t_bids["bidder_clean"].dropna().unique().tolist()
    max_co_bids = 1
    for i in range(len(b_list)):
        for j in range(i + 1, len(b_list)):
            if G.has_edge(b_list[i], b_list[j]):
                max_co_bids = max(max_co_bids, G[b_list[i]][b_list[j]]["weight"])
    if max_co_bids >= 3:
        s_cartel = min(100, max_co_bids * 25)
        reasons.append(f"Bidders repeatedly co-bid ({max_co_bids}x together)")
    else:
        s_cartel = 0

    cri = round(0.30 * s_single + 0.20 * s_knockout + 0.20 * s_spread + 0.15 * s_split + 0.15 * s_cartel, 1)

    row_out = t.to_dict()
    row_out["total_bidders"] = total_bidders
    row_out["qualified_bidders"] = qualified_bidders
    row_out["cri_score"] = cri
    row_out["red_flags"] = " | ".join(reasons) if reasons else "No major anomalies"
    scored_rows.append(row_out)

df_scored = pd.DataFrame(scored_rows).sort_values("cri_score", ascending=False)
df_tenders.to_csv(os.path.join(OUT_DIR, "tenders.csv"), index=False)
df_bids.to_csv(os.path.join(OUT_DIR, "bids.csv"), index=False)
df_scored.to_csv(os.path.join(OUT_DIR, "flagged_tenders.csv"), index=False)

print("\n================ TOP 10 HIGHEST-RISK RAJASTHAN TENDERS ================")
cols = ["tender_id", "cri_score", "awarded_value", "total_bidders", "winner_clean", "red_flags"]
print(df_scored[cols].head(10).to_string(index=False))
