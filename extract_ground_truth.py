from datasets import load_dataset

print("Loading datasets...")

questions = load_dataset(
    "onyx-dot-app/EnterpriseRAG-Bench",
    "questions"
)["test"]

documents = load_dataset(
    "onyx-dot-app/EnterpriseRAG-Bench",
    "documents"
)["test"]

print("Datasets loaded.")

# -----------------------------------------
# Collect all referenced document IDs
# -----------------------------------------

ground_truth_ids = set()

for q in questions:
    for doc in q["expected_doc_ids"]:
        ground_truth_ids.add(doc)

print(f"\nUnique Ground Truth Documents: {len(ground_truth_ids)}")

# -----------------------------------------
# Extract only those documents
# -----------------------------------------

ground_truth_docs = [
    doc
    for doc in documents
    if doc["doc_id"] in ground_truth_ids
]

print(f"Extracted Documents: {len(ground_truth_docs)}")

# -----------------------------------------
# Source distribution
# -----------------------------------------

from collections import Counter

source_counter = Counter(
    doc["source_type"]
    for doc in ground_truth_docs
)

print("\n========== SOURCE DISTRIBUTION ==========\n")

for source, count in source_counter.most_common():
    print(f"{source:20} {count}")

# -----------------------------------------
# Show first 5 docs
# -----------------------------------------

print("\n========== SAMPLE DOCUMENTS ==========\n")

for doc in ground_truth_docs[:5]:

    print("=" * 80)
    print("SOURCE :", doc["source_type"])
    print("TITLE  :", doc["title"])
    print("DOC ID :", doc["doc_id"])
    print()

    content = doc["content"]

    print(content[:1200])

    print("\n")