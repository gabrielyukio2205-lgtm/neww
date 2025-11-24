import pdfplumber
import re
import json

def extract_questions(filepath):
    extracted_questions = {}
    current_question_num = 1
    current_text_block = []

    # We will try to match lines that look like the start of a question.
    # We expect numbers 1 to 63.

    with pdfplumber.open(filepath) as pdf:
        all_text_pages = []
        for i, page in enumerate(pdf.pages[2:], start=3):
            text = page.extract_text()
            if text:
                all_text_pages.append(text)

    full_text = "\n".join(all_text_pages)
    lines = full_text.split('\n')

    # Buffer for potential preamble (e.g., "As questões 1 e 2 referem-se...")
    preamble_buffer = []

    iterator = iter(lines)

    # Skip headers/footers in a more robust way maybe?
    # For now, just string matching.

    for line in lines:
        stripped = line.strip()

        # Skip headers
        if stripped in ["ENEM 2005", "PROVA 1 - AMARELA"] or re.match(r"^PROVA.*AMARELA.*$", stripped):
            continue

        # Check if line is exactly the current expected question number
        # OR if line starts with the number followed by space or newline logic.
        # Based on dump, "50" appeared in graphs (axis labels). But the question "50" line is:
        # "50 CCrreettáácceeoo..." -> Wait, that looks like "50 Cretáceo..." - mixed text?
        # Actually line 804 in dump is: "50 CCrreettáácceeoo ssuuppeerriioorr..."
        # This seems like the header for Question 50, but the text is scrambled or OCR is weird.
        # But wait, looking at line 788: "49" is on its own line.
        # Then question text.
        # Then "PROVA..." footer.
        # Then line 804 starts with "50 ...".

        # It seems the number "50" is there at start of line 804.
        # So we can detect "Starts with <NUM>"

        is_new_question = False

        # Regex: Start of line, number, then end of line OR space.
        # But we need to be careful about "50%" inside text.
        # So we check if the number is exactly `current_question_num`.

        # Regex: ^(NUM)(\s.*)?$
        match = re.match(r'^(\d+)(\s.*)?$', stripped)
        if match:
            num = int(match.group(1))
            if num == current_question_num:
                is_new_question = True
            # Special handling for Q50 if it's messy
            # If we see "50 ..." and we are looking for 50, take it.

        if is_new_question:
            # Save previous question
            if current_question_num > 1:
                prev_num = current_question_num - 1
                question_text = "\n".join(current_text_block).strip()
                extracted_questions[prev_num] = question_text

            # Start new block
            current_text_block = []

            # If there is text after the number on the same line, add it.
            # (e.g. "50 CCrreettáácceeoo...")
            rest_of_line = match.group(2)
            if rest_of_line:
                current_text_block.append(rest_of_line.strip())

            current_question_num += 1
        else:
            # Add to current block, but skip if it looks like page number or unrelated numbers
            # Check if line is just a number but NOT the current_question_num
            # (likely page number or graph axis)
            if re.match(r'^\d+$', stripped):
                # If it's not the question number we want, ignore it?
                # Be careful. "100" in a graph axis.
                pass
                # Actually, adding "50" (axis label) to question 49 text is fine,
                # but we don't want to confuse it with Question 50 start.
                # Since we already checked `is_new_question` above, we are safe here.
                current_text_block.append(line)
            else:
                 current_text_block.append(line)

    # Save last question
    if current_question_num > 1:
        prev_num = current_question_num - 1
        question_text = "\n".join(current_text_block).strip()
        extracted_questions[prev_num] = question_text

    return extracted_questions

if __name__ == "__main__":
    filepath = "data/ENEM_2005_PROVA1_AMARELA.pdf"
    questions = extract_questions(filepath)

    with open("data/debug_questions_v2.json", "w") as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)

    print(f"Extracted {len(questions)} questions.")
