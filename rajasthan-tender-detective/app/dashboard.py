import os
import pandas as pd
import networkx as nx
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Rajasthan Procurement Watchdog (CRI)", layout="wide")

st.title("Rajasthan Public Procurement & Tender Collusion Detector")
st.caption("Statistical Red-Flag & Network Anomaly Scoring grounded in the Rajasthan Transparency in Public Procurement (RTPP) Act, 2012")

df = pd.read_csv("data_clean/flagged_tenders.csv")
df_bids = pd.read_csv("data_clean/bids.csv")
edges_path = "data_clean/cartel_edges.csv"
df_edges = pd.read_csv(edges_path) if os.path.exists(edges_path) else pd.DataFrame()

# Top Metrics
c1, c2, c3, c4 = st.columns(4)
total_val_cr = df["awarded_value"].sum() / 1e7
high_risk = df[df["cri_score"] >= 50]
single_bid = df[df["total_bidders"] == 1]

c1.metric("Tenders Analyzed", len(df))
c2.metric("Total Spend Scanned", f"₹{total_val_cr:.2f} Cr")
c3.metric("High-Risk Tenders (CRI ≥ 50)", len(high_risk))
c4.metric("Single-Bidder Contracts", f"{len(single_bid)} ({len(single_bid)/max(1,len(df))*100:.0f}%)")

st.divider()

# Tabs for Investigation
tab1, tab2, tab3, tab4 = st.tabs([
    "1. High-Risk Tender Leaderboard",
    "2. Cartel Co-Bidding Network",
    "3. Department & Officer Breakdown",
    "4. One-Click Rajasthan RTI Generator"
])

with tab1:
    min_score = st.slider("Filter by Minimum Corruption Risk Index (CRI)", 0, 100, 30)
    filtered = df[df["cri_score"] >= min_score][
        ["tender_id", "cri_score", "awarded_value", "total_bidders", "qualified_bidders", "winner_clean", "chairperson", "red_flags"]
    ]
    st.dataframe(filtered, use_container_width=True, hide_index=True)

    st.subheader("Inspect Individual Tender Bids")
    selected_tid = st.selectbox("Select Tender ID to view all bidders & quotes:", df["tender_id"].tolist())
    t_row = df[df["tender_id"] == selected_tid].iloc[0]
    st.info(f"**Title:** {t_row['title']}  \n**Department:** {t_row['org_chain']}  \n**Flags:** {t_row['red_flags']}")
    st.dataframe(df_bids[df_bids["tender_id"] == selected_tid], use_container_width=True, hide_index=True)

with tab2:
    st.subheader("Contractor Co-Bidding Spiderweb (Cartel Ring Detector)")
    if not df_edges.empty:
        min_cobids = st.slider("Minimum Times Two Companies Bid Together", 2, int(df_edges["co_bids"].max()), 3)
        sub_edges = df_edges[df_edges["co_bids"] >= min_cobids]

        if sub_edges.empty:
            st.warning("Lower the slider to see contractor connections.")
        else:
            G = nx.from_pandas_edgelist(sub_edges, "source", "target", edge_attr="co_bids")
            pos = nx.spring_layout(G, seed=42, k=0.6)

            edge_x, edge_y = [], []
            for u, v in G.edges():
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                edge_x.extend([x0, x1, None])
                edge_y.extend([y0, y1, None])

            edge_trace = go.Scatter(x=edge_x, y=edge_y, line=dict(width=1.5, color="#888"), hoverinfo="none", mode="lines")

            node_x, node_y, node_text = [], [], []
            for node in G.nodes():
                x, y = pos[node]
                node_x.append(x)
                node_y.append(y)
                node_text.append(f"{node} (Connections: {G.degree(node)})")

            node_trace = go.Scatter(
                x=node_x, y=node_y, mode="markers+text", text=list(G.nodes()),
                textposition="top center", hovertext=node_text, hoverinfo="text",
                marker=dict(size=16, color="#d9534f", line=dict(width=2, color="white"))
            )

            fig = go.Figure(data=[edge_trace, node_trace], layout=go.Layout(
                showlegend=False, hovermode="closest", margin=dict(b=20, l=5, r=5, t=20),
                xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                height=550
            ))
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(sub_edges.sort_values("co_bids", ascending=False), use_container_width=True, hide_index=True)

with tab3:
    st.subheader("Average Risk Score by Evaluation Committee Chairperson")
    officer_df = df.groupby("chairperson", dropna=True).agg(
        tenders_handled=("tender_id", "count"),
        avg_cri=("cri_score", "mean"),
        total_awarded_inr=("awarded_value", "sum")
    ).reset_index().sort_values("avg_cri", ascending=False)
    st.dataframe(officer_df, use_container_width=True, hide_index=True)

with tab4:
    st.subheader("Auto-Generate Rajasthan RTI Application (Section 6, RTI Act 2005)")
    rti_tid = st.selectbox("Choose Flagged Tender for RTI Filing:", high_risk["tender_id"].tolist() if not high_risk.empty else df["tender_id"].tolist())
    r = df[df["tender_id"] == rti_tid].iloc[0]

    rti_letter = f"""To,
The Public Information Officer (PIO),
Office of {r['org_chain']},
Government of Rajasthan.

Subject: Application under Section 6(1) of the Right to Information Act, 2005 regarding Tender ID: {r['tender_id']} (Ref: {r['ref_no']})

Sir/Madam,
Please provide certified copies of the following public procurement records under the Rajasthan Transparency in Public Procurement (RTPP) Act, 2012:

1. Complete Comparative Statement of Bids and Technical Evaluation Committee minutes (chaired by {r['chairperson']}) recording the specific statutory reasons for disqualifying competing bidders in Tender ID {r['tender_id']} ("{r['title']}").
2. Justification recorded under Rule 68 of the RTPP Rules, 2013 (where single-bidder / limited-competition acceptance was approved) along with prior administrative approval of the competent authority.
3. Copy of the final Work Order / Award of Contract (AOC) dated {r['contract_date']} awarded to {r['winner_clean']} for INR {r['awarded_value']:,.2f}.

I am enclosing the prescribed RTI application fee of Rs. 10/- via Indian Postal Order / e-Mitra receipt.

Yours faithfully,
[Applicant Name]
[Address & Contact]"""

    st.text_area("Copy & Paste Ready Rajasthan RTI Draft:", rti_letter, height=340)
