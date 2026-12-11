from io import StringIO
from bs4 import BeautifulSoup
import pandas as pd

with open("data_raw/t1.html", "r", encoding="utf-8", errors="ignore") as f:
    soup = BeautifulSoup(f.read(), "html.parser")

tables = pd.read_html(StringIO(str(soup)))
print(f"Found {len(tables)} tables!\n")

for i, df in enumerate(tables):
    text_dump = df.to_string()
    if any(k in text_dump for k in ["Tender ID", "Bidder Name", "Awarded Value", "Committee"]):
        print(f"--- Table {i} ---")
        print(df.dropna(how="all").to_string(index=False))
        print()
