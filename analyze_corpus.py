from datasets import load_dataset
from collections import Counter, defaultdict


# =========================================================
# LOAD DATASETS
# =========================================================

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


# =========================================================
# 1. DOCUMENT ID INTEGRITY
# =========================================================

print("\n" + "=" * 70)
print("1. DOCUMENT ID INTEGRITY")
print("=" * 70)

doc_id_counts = Counter(
    doc["doc_id"]
    for doc in documents
)

duplicates = {
    doc_id: count
    for doc_id, count in doc_id_counts.items()
    if count > 1
}

print("Total document rows:", len(documents))
print("Unique document IDs:", len(doc_id_counts))
print("Duplicate IDs:", len(duplicates))

if duplicates:
    print("\nDuplicate document IDs:")

    for doc_id, count in duplicates.items():
        print(f"{doc_id} -> {count}")


# =========================================================
# 2. BUILD GROUND-TRUTH DOCUMENT IDS
# =========================================================

ground_truth_ids = set()

for q in questions:

    for doc_id in q["expected_doc_ids"]:
        ground_truth_ids.add(doc_id)


print("\n" + "=" * 70)
print("2. GROUND TRUTH COVERAGE")
print("=" * 70)

print(
    "Unique expected document IDs:",
    len(ground_truth_ids)
)

existing_ids = set(doc_id_counts.keys())

missing_ids = ground_truth_ids - existing_ids

print(
    "Expected IDs missing from document dataset:",
    len(missing_ids)
)

if missing_ids:

    print("\nMissing IDs:")

    for doc_id in list(missing_ids)[:20]:
        print(doc_id)


# =========================================================
# 3. CHECK DUPLICATES AGAINST GROUND TRUTH
# =========================================================

print("\n" + "=" * 70)
print("3. DUPLICATE DOCUMENT DETAILS")
print("=" * 70)

if not duplicates:

    print("No duplicate document IDs found.")

else:

    for doc_id in duplicates:

        print("\nDOC ID:", doc_id)

        matching_docs = [
            doc
            for doc in documents
            if doc["doc_id"] == doc_id
        ]

        for i, doc in enumerate(matching_docs, 1):

            print(f"\n--- COPY {i} ---")
            print("Source:", doc["source_type"])
            print("Title :", doc["title"])
            print(
                "Content length:",
                len(doc["content"] or "")
            )

        if doc_id in ground_truth_ids:
            print("\n*** THIS DUPLICATE IS IN GROUND TRUTH ***")


# =========================================================
# 4. DEDUPLICATED DOCUMENT LOOKUP
# =========================================================

docs_by_id = {}

for doc in documents:

    # Last copy wins if duplicate exists.
    # We only care about one canonical document per ID.
    docs_by_id[doc["doc_id"]] = doc


ground_truth_docs = [
    docs_by_id[doc_id]
    for doc_id in ground_truth_ids
    if doc_id in docs_by_id
]


print("\n" + "=" * 70)
print("4. FINAL GROUND TRUTH CORPUS")
print("=" * 70)

print(
    "Ground truth documents after deduplication:",
    len(ground_truth_docs)
)


# =========================================================
# 5. SOURCE DISTRIBUTION
# =========================================================

print("\n" + "=" * 70)
print("5. SOURCE DISTRIBUTION")
print("=" * 70)

source_counts = Counter(
    doc["source_type"]
    for doc in ground_truth_docs
)

for source, count in source_counts.most_common():

    print(
        f"{source:20} {count}"
    )


# =========================================================
# 6. DOCUMENT LENGTH BY SOURCE
# =========================================================

print("\n" + "=" * 70)
print("6. DOCUMENT LENGTH BY SOURCE")
print("=" * 70)

lengths_by_source = defaultdict(list)

for doc in ground_truth_docs:

    content = doc["content"] or ""

    word_count = len(content.split())

    lengths_by_source[
        doc["source_type"]
    ].append(word_count)


for source, lengths in sorted(
    lengths_by_source.items()
):

    lengths.sort()

    count = len(lengths)

    average = sum(lengths) / count

    median = lengths[count // 2]

    minimum = lengths[0]

    maximum = lengths[-1]

    print(
        f"{source:20}"
        f"count={count:4} "
        f"avg={average:8.0f} "
        f"median={median:7} "
        f"min={minimum:6} "
        f"max={maximum:7}"
    )


# =========================================================
# 7. QUESTION COVERAGE BY SOURCE
# =========================================================

print("\n" + "=" * 70)
print("7. QUESTION COVERAGE BY SOURCE")
print("=" * 70)

question_source_counts = Counter()

for q in questions:

    for source in q["source_types"]:

        question_source_counts[source] += 1


for source, count in question_source_counts.most_common():

    print(
        f"{source:20} {count}"
    )


# =========================================================
# 8. QUESTION TYPE DISTRIBUTION
# =========================================================

print("\n" + "=" * 70)
print("8. QUESTION TYPE DISTRIBUTION")
print("=" * 70)

question_type_counts = Counter(
    q["question_type"]
    for q in questions
)

for question_type, count in (
    question_type_counts.most_common()
):

    print(
        f"{question_type:25} {count}"
    )


# =========================================================
# 9. QUESTION TYPE -> SOURCE
# =========================================================

print("\n" + "=" * 70)
print("9. QUESTION TYPE -> SOURCE")
print("=" * 70)

type_source = defaultdict(Counter)

for q in questions:

    question_type = q["question_type"]

    for source in q["source_types"]:

        type_source[
            question_type
        ][source] += 1


for question_type in sorted(type_source):

    print(f"\n{question_type}")

    for source, count in (
        type_source[question_type].most_common()
    ):

        print(
            f"   {source:18} {count}"
        )


# =========================================================
# 10. SOURCES PER QUESTION
# =========================================================

print("\n" + "=" * 70)
print("10. SOURCES PER QUESTION")
print("=" * 70)

source_count_per_question = Counter(
    len(q["source_types"])
    for q in questions
)

for count, number in sorted(
    source_count_per_question.items()
):

    print(
        f"{count} source(s): {number} questions"
    )


# =========================================================
# 11. DOCUMENTS PER QUESTION
# =========================================================

print("\n" + "=" * 70)
print("11. DOCUMENTS PER QUESTION")
print("=" * 70)

doc_count_per_question = Counter(
    len(q["expected_doc_ids"])
    for q in questions
)

for count, number in sorted(
    doc_count_per_question.items()
):

    print(
        f"{count} document(s): {number} questions"
    )


# =========================================================
# 12. SOURCE COMBINATIONS
# =========================================================

print("\n" + "=" * 70)
print("12. SOURCE COMBINATIONS")
print("=" * 70)

source_combinations = Counter(
    tuple(sorted(set(q["source_types"])))
    for q in questions
)

for combination, count in (
    source_combinations.most_common()
):

    print(
        f"{count:3}  {combination}"
    )

