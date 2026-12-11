import re
import pdfplumber

with pdfplumber.open("data_raw/pdfs/t1.html") as pdf:
    full_text = "\n".join(page.extract_text() for page in pdf.pages)

# Extract key fields using simple patterns
tender_id = re.search(r"Tender ID:\s*\|\s*(\S+)", full_text) or re.search(
    r"Tender ID:\s*(\S+)", full_text
)
org = re.search(r"Organisation Chain:\s*(.+)", full_text)
chair = re.search(r"Committee Chairperson/Co-ordinator Name:\s*(.+)", full_text)
award_val = re.search(r"Total Contract Value:\s*INR\s*([\d,]+)", full_text)

# Extract all tables (Bids List, Financial Bid List, Awarded List)
with pdfplumber.open("data_raw/pdfs/t1.pdf") as pdf:
    tables = []
    for page in pdf.pages:
        tables.extend(page.extract_tables())

print("Tender ID:", tender_id.group(1) if tender_id else "Not found")
print("Organisation:", org.group(1).strip() if org else "Not found")
print("Officer in Charge:", chair.group(1).strip() if chair else "Not found")
print("Awarded Value (INR):", award_val.group(1) if award_val else "Not found")
print("\n--- Extracted Tables ---")
for i, t in enumerate(tables):
    print(f"\nTable {i+1}:")
    for row in t:
        print(row)