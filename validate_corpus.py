import json
from pathlib import Path
from collections import Counter


# ============================================================
# CONFIG
# ============================================================

CORPUS_DIR = Path("data/enterprise_corpus")

DOCUMENTS_FILE = CORPUS_DIR / "documents.jsonl"
METADATA_FILE = CORPUS_DIR / "metadata.json"


EXPECTED_TOTAL = 3000

EXPECTED_SOURCES = {
    "confluence",
    "jira",
    "slack",
    "github",
    "google_drive",
    "linear",
    "gmail",
    "hubspot",
    "fireflies",
}


# ============================================================
# LOAD DOCUMENTS
# ============================================================

print("=" * 70)
print("LOADING SELECTED CORPUS")
print("=" * 70)

documents = []

with open(
    DOCUMENTS_FILE,
    "r",
    encoding="utf-8"
) as f:

    for line_number, line in enumerate(f, 1):

        line = line.strip()

        if not line:
            continue

        try:

            doc = json.loads(line)

        except json.JSONDecodeError as e:

            raise ValueError(
                f"Invalid JSON at line {line_number}: {e}"
            )

        documents.append(doc)


print(
    "Documents loaded:",
    len(documents)
)


# ============================================================
# BASIC COUNT
# ============================================================

print("\n" + "=" * 70)
print("1. BASIC VALIDATION")
print("=" * 70)

if len(documents) != EXPECTED_TOTAL:

    print(
        f"WARNING: Expected {EXPECTED_TOTAL}, "
        f"found {len(documents)}"
    )

else:

    print("PASS: Exactly 3,000 documents.")


# ============================================================
# REQUIRED FIELDS
# ============================================================

print("\n" + "=" * 70)
print("2. REQUIRED FIELD VALIDATION")
print("=" * 70)

required_fields = {
    "doc_id",
    "source_type",
    "title",
    "content",
    "selection_type",
    "relevance_score",
}

field_errors = []

for index, doc in enumerate(documents, 1):

    missing = (
        required_fields
        - set(doc.keys())
    )

    if missing:

        field_errors.append(
            (index, missing)
        )


if field_errors:

    print(
        "FAIL:",
        len(field_errors),
        "documents have missing fields."
    )

    for error in field_errors[:20]:

        print(error)

else:

    print(
        "PASS: All documents contain required fields."
    )


# ============================================================
# DOCUMENT ID VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("3. DOCUMENT ID VALIDATION")
print("=" * 70)

doc_ids = [
    doc["doc_id"]
    for doc in documents
]

id_counts = Counter(doc_ids)

duplicate_ids = {
    doc_id: count
    for doc_id, count in id_counts.items()
    if count > 1
}

empty_ids = [
    doc["doc_id"]
    for doc in documents
    if not doc["doc_id"]
]


print(
    "Unique document IDs:",
    len(id_counts)
)

print(
    "Duplicate IDs:",
    len(duplicate_ids)
)

print(
    "Empty IDs:",
    len(empty_ids)
)


if duplicate_ids:

    print("\nDuplicate IDs:")

    for doc_id, count in duplicate_ids.items():

        print(
            f"  {doc_id}: {count}"
        )

else:

    print("PASS: No duplicate IDs in selected corpus.")


# ============================================================
# SOURCE VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("4. SOURCE VALIDATION")
print("=" * 70)

source_counts = Counter(
    doc["source_type"]
    for doc in documents
)

print(
    "Sources present:",
    len(source_counts)
)

for source, count in (
    source_counts.most_common()
):

    print(
        f"  {source:20} {count}"
    )


missing_sources = (
    EXPECTED_SOURCES
    - set(source_counts.keys())
)

unexpected_sources = (
    set(source_counts.keys())
    - EXPECTED_SOURCES
)


if missing_sources:

    print(
        "\nWARNING: Missing sources:",
        missing_sources
    )

else:

    print(
        "\nPASS: All 9 expected sources are present."
    )


if unexpected_sources:

    print(
        "WARNING: Unexpected sources:",
        unexpected_sources
    )


# ============================================================
# CONTENT VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("5. CONTENT VALIDATION")
print("=" * 70)

empty_content = []
empty_titles = []

very_short_content = []

for doc in documents:

    content = (
        doc["content"]
        if doc["content"]
        else ""
    )

    title = (
        doc["title"]
        if doc["title"]
        else ""
    )

    if not content.strip():

        empty_content.append(
            doc["doc_id"]
        )

    elif len(content.split()) < 10:

        very_short_content.append(
            doc["doc_id"]
        )


    if not title.strip():

        empty_titles.append(
            doc["doc_id"]
        )


print(
    "Empty content:",
    len(empty_content)
)

print(
    "Very short content (<10 words):",
    len(very_short_content)
)

print(
    "Empty titles:",
    len(empty_titles)
)


# ============================================================
# SELECTION TYPE
# ============================================================

print("\n" + "=" * 70)
print("6. SELECTION TYPE")
print("=" * 70)

selection_counts = Counter(
    doc["selection_type"]
    for doc in documents
)

for selection_type, count in (
    selection_counts.items()
):

    print(
        f"  {selection_type:20} {count}"
    )


# ============================================================
# RELEVANCE SCORE VALIDATION
# ============================================================

print("\n" + "=" * 70)
print("7. RELEVANCE SCORE")
print("=" * 70)

ground_truth_without_score = 0
related_without_score = 0

related_scores = []

for doc in documents:

    selection_type = (
        doc["selection_type"]
    )

    score = doc["relevance_score"]

    if selection_type == "ground_truth":

        if score is not None:

            print(
                "WARNING: Ground-truth document "
                "has relevance score:",
                doc["doc_id"]
            )

    elif selection_type == "related":

        if score is None:

            related_without_score += 1

        else:

            related_scores.append(
                float(score)
            )


print(
    "Related docs without score:",
    related_without_score
)

if related_scores:

    print(
        "Minimum related score:",
        min(related_scores)
    )

    print(
        "Maximum related score:",
        max(related_scores)
    )


# ============================================================
# DOCUMENT SIZE STATISTICS
# ============================================================

print("\n" + "=" * 70)
print("8. DOCUMENT SIZE")
print("=" * 70)

word_counts = []

for doc in documents:

    words = len(
        (doc["content"] or "").split()
    )

    word_counts.append(words)


average_words = (
    sum(word_counts)
    / len(word_counts)
)

print(
    "Average words/document:",
    round(average_words)
)

print(
    "Smallest document:",
    min(word_counts),
    "words"
)

print(
    "Largest document:",
    max(word_counts),
    "words"
)


# ============================================================
# SOURCE × SELECTION TYPE
# ============================================================

print("\n" + "=" * 70)
print("9. SOURCE × SELECTION TYPE")
print("=" * 70)

source_selection = Counter(
    (
        doc["source_type"],
        doc["selection_type"]
    )
    for doc in documents
)

for source in sorted(source_counts):

    ground_truth_count = (
        source_selection[
            (source, "ground_truth")
        ]
    )

    related_count = (
        source_selection[
            (source, "related")
        ]
    )

    print(
        f"{source:20}"
        f"ground_truth={ground_truth_count:4} "
        f"related={related_count:4}"
    )


# ============================================================
# LOAD METADATA
# ============================================================

print("\n" + "=" * 70)
print("10. SELECTION METADATA")
print("=" * 70)

with open(
    METADATA_FILE,
    "r",
    encoding="utf-8"
) as f:

    metadata = json.load(f)


print(
    "Target total:",
    metadata.get("target_total")
)

print(
    "Actual total:",
    metadata.get("actual_total")
)

print(
    "Ground truth:",
    metadata.get("ground_truth_documents")
)

print(
    "Related:",
    metadata.get("related_documents")
)


# ============================================================
# FINAL VERDICT
# ============================================================

print("\n" + "=" * 70)
print("FINAL VALIDATION")
print("=" * 70)

problems = []

if len(documents) != EXPECTED_TOTAL:

    problems.append(
        "Incorrect document count"
    )

if duplicate_ids:

    problems.append(
        "Duplicate document IDs"
    )

if empty_ids:

    problems.append(
        "Empty document IDs"
    )

if empty_content:

    problems.append(
        "Documents with empty content"
    )

if missing_sources:

    problems.append(
        "Missing source types"
    )

if field_errors:

    problems.append(
        "Missing required fields"
    )

if related_without_score:

    problems.append(
        "Related documents without relevance score"
    )


if problems:

    print("CORPUS NEEDS ATTENTION")

    for problem in problems:

        print(
            " -",
            problem
        )

else:

    print("PASS")
    print()
    print(
        "The selected 3,000-document corpus "
        "is structurally valid."
    )