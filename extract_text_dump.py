import pdfplumber
import re

def extract_text_dump(filepath):
    full_text = []
    with pdfplumber.open(filepath) as pdf:
        # Start from page 3 (index 2)
        for i, page in enumerate(pdf.pages[2:], start=3):
            text = page.extract_text()
            if not text:
                continue

            lines = text.split('\n')
            cleaned_lines = []
            for line in lines:
                # Basic cleaning of headers/footers
                if line.strip() in ["ENEM 2005", "PROVA 1 - AMARELA"]:
                    continue
                # Remove page numbers? Usually solitary numbers at bottom
                if re.match(r'^\d+$', line.strip()):
                    # Be careful not to remove question numbers.
                    # Question numbers usually appear at the top or are followed by text,
                    # while page numbers are usually at the bottom center.
                    # But in the inspection, question numbers like "1", "4", "7" appeared as standalone lines too.
                    # Let's keep them for now and handle in logic.
                    pass

                cleaned_lines.append(line)

            full_text.append("\n".join(cleaned_lines))

    return "\n".join(full_text)

if __name__ == "__main__":
    filepath = "data/ENEM_2005_PROVA1_AMARELA.pdf"
    text = extract_text_dump(filepath)
    with open("data/raw_text_dump.txt", "w") as f:
        f.write(text)
