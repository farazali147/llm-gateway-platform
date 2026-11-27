from datasets import load_dataset
from collections import Counter

ds = load_dataset(
    "onyx-dot-app/EnterpriseRAG-Bench",
    "questions"
)

questions = ds["test"]

from collections import Counter

# ============================================
# 1. QUESTION TYPE DISTRIBUTION
# ============================================

print("\n========================================")
print("QUESTION TYPES")
print("========================================")

question_types = Counter(
    row["question_type"]
    for row in questions
)

for question_type, count in question_types.most_common():
    print(f"{question_type:25} {count}")


# ============================================
# 2. SOURCE TYPE DISTRIBUTION
# ============================================

print("\n========================================")
print("SOURCE TYPES")
print("========================================")

source_types = Counter(
    source
    for row in questions
    for source in row["source_types"]
)

for source, count in source_types.most_common():
    print(f"{source:25} {count}")


# ============================================
# 3. SOURCE COMBINATIONS
# ============================================

print("\n========================================")
print("SOURCE COMBINATIONS")
print("========================================")

combinations = Counter(
    tuple(sorted(row["source_types"]))
    for row in questions
)

for combo, count in combinations.most_common(20):
    print(f"{count:3}  {combo}")


# ============================================
# 4. UNIQUE DOCUMENTS REFERENCED
# ============================================

print("\n========================================")
print("DOCUMENT COVERAGE")
print("========================================")

unique_docs = set()

for row in questions:
    for doc_id in row["expected_doc_ids"]:
        unique_docs.add(doc_id)

print("Unique expected documents:", len(unique_docs))


# ============================================
# 5. DOCUMENTS PER QUESTION
# ============================================

print("\n========================================")
print("DOCUMENTS PER QUESTION")
print("========================================")

docs_per_question = Counter(
    len(row["expected_doc_ids"])
    for row in questions
)

for num_docs, count in sorted(docs_per_question.items()):
    print(f"{num_docs} document(s): {count} questions")

print("\n========================================")
print("PROJECT RELATED QUESTIONS")
print("========================================")

for row in questions:
    if row["question_type"] == "project_related":
        print("\nID:", row["question_id"])
        print("QUESTION:", row["question"])
        print("SOURCES:", row["source_types"])
        print("DOCS:", row["expected_doc_ids"])