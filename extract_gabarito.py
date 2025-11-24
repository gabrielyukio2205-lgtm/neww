import pdfplumber
import json
import re

def extract_gabarito(filepath):
    gabarito = {}
    with pdfplumber.open(filepath) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if not text:
                continue

            # The format is line by line: "Number Answer"
            # Example: "1 B"
            lines = text.split('\n')
            for line in lines:
                # Regex to match "Number Letter" (e.g., "1 B", "63 A")
                match = re.match(r'^(\d+)\s+([A-E])$', line.strip())
                if match:
                    q_num = int(match.group(1))
                    answer = match.group(2)
                    gabarito[q_num] = answer
    return gabarito

if __name__ == "__main__":
    filepath = "data/ENEM_2005_GAB1_AMARELA.pdf"
    gabarito = extract_gabarito(filepath)
    print(f"Extracted {len(gabarito)} answers.")

    with open("data/gabarito.json", "w") as f:
        json.dump(gabarito, f, indent=2)
