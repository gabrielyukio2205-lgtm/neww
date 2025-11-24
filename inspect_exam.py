import pdfplumber

def inspect_exam_pages(filepath, pages):
    print(f"--- Inspecting {filepath} ---")
    with pdfplumber.open(filepath) as pdf:
        for i in pages:
            if i < len(pdf.pages):
                print(f"Page {i+1} text content:")
                text = pdf.pages[i].extract_text()
                print(text[:1000] if text else "No text found")
                print("-" * 20)

inspect_exam_pages("data/ENEM_2005_PROVA1_AMARELA.pdf", [2, 3, 4])
