import json
import os

def create_dataset():
    # Load questions
    with open("data/debug_questions_v2.json", "r") as f:
        questions = json.load(f)

    # Load gabarito
    with open("data/gabarito.json", "r") as f:
        gabarito = json.load(f)

    dataset = []

    # Iterate 1 to 63
    for i in range(1, 64):
        key = str(i)
        q_text = questions.get(key, "")
        answer = gabarito.get(key, "")

        # We can clean q_text a bit more if needed (remove excess newlines)
        # Also remove the "PROVA..." footer if it leaked in.
        # But our extractor tried to handle that.

        entry = {
            "id": i,
            "question": q_text,
            "answer_key": answer
        }
        dataset.append(entry)

    # Save output
    os.makedirs("output", exist_ok=True)
    with open("output/enem_2005.json", "w", encoding='utf-8') as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

    print(f"Created dataset with {len(dataset)} entries at output/enem_2005.json")

if __name__ == "__main__":
    create_dataset()
