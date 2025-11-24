import pdfplumber

def inspect_pdf(filepath):
    print(f"--- Inspecting {filepath} ---")
    with pdfplumber.open(filepath) as pdf:
        for i, page in enumerate(pdf.pages[:2]):  # Check first 2 pages
            print(f"Page {i+1} text content:")
            text = page.extract_text()
            print(text[:500] if text else "No text found")
            print("-" * 20)

inspect_pdf("data/ENEM_2005_PROVA1_AMARELA.pdf")
inspect_pdf("data/ENEM_2005_GAB1_AMARELA.pdf")
