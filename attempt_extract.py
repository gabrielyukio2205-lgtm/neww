import pdfplumber
import re
import json

def extract_questions(filepath, gabarito):
    questions = []

    # Pre-load gabarito just to know how many questions we expect (63)
    # But we will rely on finding numbers 1 to 63.

    with pdfplumber.open(filepath) as pdf:
        all_text_pages = []
        for i, page in enumerate(pdf.pages[2:], start=3):
            text = page.extract_text()
            if text:
                all_text_pages.append(text)

    full_text = "\n".join(all_text_pages)
    lines = full_text.split('\n')

    current_question_num = 1
    current_question_text = []

    # Regex to find lines that start with the question number strictly.
    # Pattern seen: "1", "2", "63" on its own line or "1\nText"
    # But we iterate line by line.

    extracted_questions = {}

    # Buffer for text that might belong to the next question or is shared text
    buffer_text = []

    # We iterate and look for the start of the "next" question.
    # Everything before that belongs to the "current" question (or shared text).

    # Wait, simple split by number might fail if numbers appear in text.
    # But question numbers usually are at start of line.
    # Let's try to match `^<NUM>$` or `^<NUM>\s` where NUM is the expected next question number.

    current_text_block = []

    iterator = iter(lines)

    # Skip initial headers until we find question 1
    found_q1 = False

    for line in lines:
        stripped = line.strip()

        # Check if this line is the start of the current expected question number
        # We look for "1", "2", etc.
        # Strict check: exact match or number followed by space?
        # In the dump: "1" is on its own line.

        is_new_question = False

        # Check for strictly the number
        if stripped == str(current_question_num):
            is_new_question = True
        # Check for number at start of line (riskier)
        # But looking at dump, "4" and "7" were followed by text on next line?
        # Let's check dump again.
        # "1" (newline) "A definição..."
        # "4" (newline) "Leia as..."
        # So "4" is also on its own line in the extract_text output likely?
        # Wait, earlier dump output:
        # "1"
        # "A definição..."
        # So it seems numbers are indeed on their own lines or at least extract_text puts them so.

        if is_new_question:
            # If we were building a question, save it.
            if current_question_num > 1:
                prev_num = current_question_num - 1
                extracted_questions[prev_num] = "\n".join(current_text_block).strip()

            # Start new block
            current_text_block = [] # Don't include the number itself in the question text? Or do we?
            # Usually we don't need the number in the text for fine-tuning, but context is good.
            # Let's include it or just the text. The user wants pairs.
            # I will exclude the number from the text to be cleaner.

            current_question_num += 1
            found_q1 = True
            continue

        if not found_q1:
            # We are in the preamble (shared text for Q1 and Q2)
            # "As questões 1 e 2 referem-se ao poema."
            # We should probably capture this.
            # But simple approach: Just attach preamble to Q1?
            # Or keep a "global context" buffer?
            # Let's attach everything before Q1 to Q1 for now,
            # OR better: if we detect "As questões X e Y referem-se...", we handle it.
            # For now, let's just ignore preamble or append it to the first question found.
            if "As questões" in line and "referem-se" in line:
                 current_text_block.append(line)
            # Also the poem title and content
            if found_q1 == False and "PARTE OBJETIVA" not in line and "ANTES DE MARCAR" not in line:
                 current_text_block.append(line)
        else:
            # We are inside a question block
            # Ignore headers
            if stripped in ["ENEM 2005", "PROVA 1 - AMARELA"]:
                continue
            # Ignore page numbers (assuming they are small numbers but we are looking for specific question number so it won't conflict unless page number == expected question number)
            # But page number 3 is on page 3. Question 1 is on page 3.
            # If page number is "4" and we are looking for question "4", we might match the page number!
            # We need to distinguish.
            # Page numbers are usually at the bottom. Questions flow text.
            # But pdfplumber output order depends on layout.
            # Let's assume the question number 4 comes before the text of question 4.
            # If we see "4" and then text, it's question.
            # If we see text and then "4" at the end of page, it's page number.
            # This is hard to distinguish without layout analysis.

            current_text_block.append(line)

    # Save the last question
    if current_question_num > 1:
        prev_num = current_question_num - 1
        extracted_questions[prev_num] = "\n".join(current_text_block).strip()

    return extracted_questions

if __name__ == "__main__":
    filepath = "data/ENEM_2005_PROVA1_AMARELA.pdf"
    questions = extract_questions(filepath, None)

    # Save debug output
    with open("data/debug_questions.json", "w") as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)

    print(f"Extracted {len(questions)} questions.")
