from datasets import load_dataset
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re


# ============================================================
# CONFIG
# ============================================================

TARGET_TOTAL = 3000

# We always keep every benchmark ground-truth document.
# The remaining slots are filled with related documents.
RELATED_TARGET = TARGET_TOTAL

OUTPUT_DIR = Path("data/enterprise_corpus")

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ============================================================
# TEXT NORMALIZATION
# ============================================================

STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "what", "when", "where", "which", "will", "would",
    "should", "could", "have", "has", "had", "are", "was",
    "were", "been", "being", "into", "onto", "about",
    "after", "before", "during", "under", "over", "than",
    "then", "their", "there", "these", "those", "they",
    "them", "our", "your", "you", "we", "who", "how",
    "why", "does", "did", "not", "but", "can", "may",
    "must", "all", "any", "each", "per", "via", "use",
    "using", "used", "new", "default", "true", "false",
    "one", "two", "three", "also", "only", "more", "most",
    "some", "such", "very", "other", "both", "between",
    "within", "through", "following", "based"
}


def normalize_text(text):
    text = text or ""

    text = text.lower()

    # Preserve useful technical identifiers:
    # 429, p95, v1.21, sup-1842, etc.
    tokens = re.findall(
        r"[a-zA-Z0-9][a-zA-Z0-9_.:/+-]{1,}",
        text
    )

    result = []

    for token in tokens:

        token = token.strip(".,:;()[]{}\"'")

        if len(token) < 3:
            continue

        if token in STOPWORDS:
            continue

        result.append(token)

    return result


# ============================================================
# LOAD DATA
# ============================================================

print("=" * 70)
print("LOADING ENTERPRISERAG-BENCH")
print("=" * 70)

print("\nLoading questions...")

questions = load_dataset(
    "onyx-dot-app/EnterpriseRAG-Bench",
    "questions"
)["test"]

print("Questions loaded:", len(questions))

print("\nLoading documents...")

documents = load_dataset(
    "onyx-dot-app/EnterpriseRAG-Bench",
    "documents"
)["test"]

print("Document rows loaded:", len(documents))


# ============================================================
# BUILD UNIQUE DOCUMENT LOOKUP
# ============================================================

print("\n" + "=" * 70)
print("BUILDING DOCUMENT INDEX")
print("=" * 70)

docs_by_id = {}

duplicate_ids = []

for doc in documents:

    doc_id = doc["doc_id"]

    if doc_id in docs_by_id:
        duplicate_ids.append(doc_id)

        # Keep first copy.
        continue

    docs_by_id[doc_id] = doc


print("Unique documents:", len(docs_by_id))
print("Duplicate IDs encountered:", len(set(duplicate_ids)))


# ============================================================
# FIND GROUND-TRUTH DOCUMENTS
# ============================================================

print("\n" + "=" * 70)
print("BUILDING GROUND-TRUTH CORPUS")
print("=" * 70)

ground_truth_ids = set()

for question in questions:

    for doc_id in question["expected_doc_ids"]:

        ground_truth_ids.add(doc_id)


print(
    "Unique benchmark ground-truth IDs:",
    len(ground_truth_ids)
)


missing_ground_truth = [
    doc_id
    for doc_id in ground_truth_ids
    if doc_id not in docs_by_id
]


if missing_ground_truth:

    print(
        "\nERROR: Missing ground-truth documents:",
        len(missing_ground_truth)
    )

    for doc_id in missing_ground_truth[:20]:
        print(doc_id)

    raise RuntimeError(
        "Cannot continue because benchmark ground-truth "
        "documents are missing."
    )


ground_truth_docs = [
    docs_by_id[doc_id]
    for doc_id in ground_truth_ids
]


print(
    "Ground-truth documents successfully loaded:",
    len(ground_truth_docs)
)


# ============================================================
# SOURCE DISTRIBUTION OF GROUND TRUTH
# ============================================================

ground_truth_sources = Counter(
    doc["source_type"]
    for doc in ground_truth_docs
)

print("\nGround-truth source distribution:")

for source, count in ground_truth_sources.most_common():

    print(
        f"  {source:20} {count}"
    )


# ============================================================
# BUILD TERM DOCUMENT FREQUENCY
#
# We scan the entire 512K corpus.
#
# Why?
# Because a word appearing in 300K documents is not useful.
# A distinctive term appearing in 20 documents is useful.
# ============================================================

print("\n" + "=" * 70)
print("CALCULATING TERM RARITY")
print("=" * 70)

document_frequency = Counter()

total_unique_docs = len(docs_by_id)

for index, doc in enumerate(docs_by_id.values(), 1):

    tokens = set(
        normalize_text(
            (doc["title"] or "") + " " +
            (doc["content"] or "")
        )
    )

    for token in tokens:

        document_frequency[token] += 1

    if index % 50000 == 0:

        print(
            f"Processed {index:,} / "
            f"{total_unique_docs:,} documents..."
        )


print("Term rarity calculation complete.")


# ============================================================
# BUILD GROUND-TRUTH VOCABULARY
# ============================================================

print("\n" + "=" * 70)
print("BUILDING GROUND-TRUTH VOCABULARY")
print("=" * 70)

ground_truth_token_counts = Counter()

ground_truth_title_tokens = Counter()

ground_truth_source_types = set()

for doc in ground_truth_docs:

    ground_truth_source_types.add(
        doc["source_type"]
    )

    content_tokens = normalize_text(
        doc["content"]
    )

    title_tokens = normalize_text(
        doc["title"]
    )

    ground_truth_token_counts.update(
        content_tokens
    )

    ground_truth_title_tokens.update(
        title_tokens
    )


# ============================================================
# SELECT IMPORTANT TERMS
# ============================================================

def rarity_score(token):

    df = document_frequency.get(
        token,
        0
    )

    if df == 0:
        return 0.0

    return math.log(
        (total_unique_docs + 1)
        / (df + 1)
    )


# Terms that occur repeatedly in ground truth
# AND are relatively rare globally.
important_terms = {}

for token, frequency in ground_truth_token_counts.items():

    rarity = rarity_score(token)

    if rarity <= 0:
        continue

    # Frequency matters, but rarity matters more.
    score = (
        math.log1p(frequency)
        * rarity
    )

    important_terms[token] = score


# Keep the strongest terms.
important_terms = dict(
    sorted(
        important_terms.items(),
        key=lambda x: x[1],
        reverse=True
    )[:3000]
)


print(
    "Important vocabulary size:",
    len(important_terms)
)


print("\nTop 50 important terms:")

for token, score in list(
    important_terms.items()
)[:50]:

    print(
        f"  {token:30} {score:.3f}"
    )


# ============================================================
# CREATE INVERTED INDEX
#
# token -> document IDs
#
# This prevents us from comparing every candidate against
# every ground-truth document.
# ============================================================

print("\n" + "=" * 70)
print("BUILDING INVERTED INDEX")
print("=" * 70)

inverted_index = defaultdict(set)

for index, doc in enumerate(
    docs_by_id.values(),
    1
):

    doc_id = doc["doc_id"]

    tokens = set(
        normalize_text(
            (doc["title"] or "") + " " +
            (doc["content"] or "")
        )
    )

    relevant_tokens = (
        tokens
        & set(important_terms.keys())
    )

    for token in relevant_tokens:

        inverted_index[token].add(
            doc_id
        )

    if index % 50000 == 0:

        print(
            f"Indexed {index:,} / "
            f"{total_unique_docs:,}"
        )


print("Inverted index complete.")


# ============================================================
# BUILD GROUND-TRUTH TERM SET
# ============================================================

ground_truth_term_set = set(
    important_terms.keys()
)


# ============================================================
# CANDIDATE GENERATION
# ============================================================

print("\n" + "=" * 70)
print("GENERATING RELATED DOCUMENT CANDIDATES")
print("=" * 70)

candidate_ids = set()

for token in ground_truth_term_set:

    candidate_ids.update(
        inverted_index.get(
            token,
            set()
        )
    )


# Remove ground truth itself.
candidate_ids -= ground_truth_ids


print(
    "Related candidates found:",
    len(candidate_ids)
)


# ============================================================
# SCORE CANDIDATE DOCUMENTS
# ============================================================

print("\n" + "=" * 70)
print("SCORING RELATED DOCUMENTS")
print("=" * 70)


def calculate_score(doc):

    title = doc["title"] or ""

    content = doc["content"] or ""

    all_text = (
        title + " " + content
    )

    tokens = set(
        normalize_text(all_text)
    )

    title_tokens = set(
        normalize_text(title)
    )

    matching_terms = (
        tokens
        & ground_truth_term_set
    )

    if not matching_terms:
        return 0.0, 0, 0, 0


    # --------------------------------------------------------
    # 1. RARE TERM RELEVANCE
    # --------------------------------------------------------

    rarity_score_total = sum(
        important_terms[token]
        for token in matching_terms
    )


    # --------------------------------------------------------
    # 2. TITLE MATCH BONUS
    # --------------------------------------------------------

    title_matches = (
        title_tokens
        & ground_truth_term_set
    )

    title_bonus = (
        sum(
            important_terms[token]
            for token in title_matches
        )
        * 3.0
    )


    # --------------------------------------------------------
    # 3. CROSS-SOURCE BONUS
    # --------------------------------------------------------

    source = doc["source_type"]

    if source in ground_truth_source_types:

        source_bonus = 1.0

    else:

        source_bonus = 0.5


    # --------------------------------------------------------
    # 4. MATCH COUNT
    # --------------------------------------------------------

    match_count = len(
        matching_terms
    )

    match_bonus = math.log1p(
        match_count
    )


    final_score = (
        rarity_score_total
        + title_bonus
        + match_bonus
        + source_bonus
    )


    return (
        final_score,
        match_count,
        len(title_matches),
        rarity_score_total
    )


scored_candidates = []

for index, doc_id in enumerate(
    candidate_ids,
    1
):

    doc = docs_by_id[doc_id]

    (
        score,
        match_count,
        title_match_count,
        rarity_total
    ) = calculate_score(doc)


    if score <= 0:
        continue


    scored_candidates.append({

        "doc_id": doc_id,

        "score": score,

        "match_count": match_count,

        "title_match_count":
            title_match_count,

        "rarity_score":
            rarity_total,

        "source_type":
            doc["source_type"],

        "title":
            doc["title"]

    })


print(
    "Scored candidates:",
    len(scored_candidates)
)


# ============================================================
# SORT BY RELEVANCE
# ============================================================

scored_candidates.sort(
    key=lambda x: x["score"],
    reverse=True
)


# ============================================================
# SOURCE-AWARE SELECTION
#
# We don't want all 2,278 related documents to come from
# Confluence simply because it has the strongest lexical
# overlap.
#
# First select a high-quality pool, then maintain diversity.
# ============================================================

related_slots = (
    TARGET_TOTAL
    - len(ground_truth_docs)
)

print(
    "\nRelated document slots:",
    related_slots
)


# ------------------------------------------------------------
# Desired distribution
#
# Start from benchmark ground-truth distribution.
# Give every source some representation if available.
# ------------------------------------------------------------

all_source_counts = Counter(
    doc["source_type"]
    for doc in documents
)

ground_truth_total = len(
    ground_truth_docs
)


desired_source_counts = {}

for source, gt_count in (
    ground_truth_sources.items()
):

    proportion = (
        gt_count
        / ground_truth_total
    )

    desired_source_counts[source] = (
        round(
            proportion
            * TARGET_TOTAL
        )
    )


# Make sure all nine source types can appear
# if they have documents available.

for source in all_source_counts:

    if source not in desired_source_counts:

        desired_source_counts[source] = 1


# ============================================================
# SELECT RELATED DOCUMENTS
# ============================================================

selected_related = []

selected_related_ids = set()

# First pass:
# Select top documents while trying to fill source quotas.

for source in desired_source_counts:

    quota = desired_source_counts[source]

    # Ground truth already occupies some of this quota.
    existing = ground_truth_sources.get(
        source,
        0
    )

    additional_needed = max(
        0,
        quota - existing
    )

    if additional_needed == 0:
        continue


    source_candidates = [
        item
        for item in scored_candidates
        if item["source_type"] == source
        and item["doc_id"]
        not in selected_related_ids
    ]


    for item in source_candidates[
        :additional_needed
    ]:

        selected_related.append(
            item
        )

        selected_related_ids.add(
            item["doc_id"]
        )


# Second pass:
# Fill remaining slots purely by relevance.

remaining_slots = (
    related_slots
    - len(selected_related)
)


if remaining_slots > 0:

    for item in scored_candidates:

        if remaining_slots <= 0:
            break

        doc_id = item["doc_id"]

        if doc_id in selected_related_ids:
            continue

        selected_related.append(
            item
        )

        selected_related_ids.add(
            doc_id
        )

        remaining_slots -= 1


# ============================================================
# FINAL CORPUS
# ============================================================

selected_related = selected_related[
    :related_slots
]


selected_related_ids = {
    item["doc_id"]
    for item in selected_related
}


final_ids = (
    ground_truth_ids
    | selected_related_ids
)


final_docs = []

for doc_id in final_ids:

    doc = docs_by_id[doc_id]

    final_docs.append(
        doc
    )


# Stable ordering.
final_docs.sort(
    key=lambda d: (
        d["source_type"],
        d["title"] or "",
        d["doc_id"]
    )
)


# ============================================================
# ADD SELECTION METADATA
# ============================================================

related_lookup = {
    item["doc_id"]: item
    for item in selected_related
}


output_documents = []

for doc in final_docs:

    doc_id = doc["doc_id"]

    if doc_id in ground_truth_ids:

        selection_type = (
            "ground_truth"
        )

        relevance_score = None

    else:

        selection_type = (
            "related"
        )

        relevance_score = (
            related_lookup[doc_id]["score"]
        )


    output_documents.append({

        "doc_id":
            doc["doc_id"],

        "source_type":
            doc["source_type"],

        "title":
            doc["title"],

        "content":
            doc["content"],

        "selection_type":
            selection_type,

        "relevance_score":
            relevance_score

    })


# ============================================================
# WRITE JSONL
# ============================================================

documents_path = (
    OUTPUT_DIR
    / "documents.jsonl"
)


with open(
    documents_path,
    "w",
    encoding="utf-8"
) as f:

    for doc in output_documents:

        f.write(
            json.dumps(
                doc,
                ensure_ascii=False
            )
            + "\n"
        )


# ============================================================
# SOURCE DISTRIBUTION
# ============================================================

final_source_counts = Counter(
    doc["source_type"]
    for doc in output_documents
)


# ============================================================
# SELECTION DISTRIBUTION
# ============================================================

selection_counts = Counter(
    doc["selection_type"]
    for doc in output_documents
)


# ============================================================
# WRITE METADATA
# ============================================================

metadata = {

    "dataset":
        "onyx-dot-app/EnterpriseRAG-Bench",

    "target_total":
        TARGET_TOTAL,

    "actual_total":
        len(output_documents),

    "benchmark_questions":
        len(questions),

    "ground_truth_documents":
        len(ground_truth_ids),

    "related_documents":
        len(selected_related),

    "missing_ground_truth":
        len(missing_ground_truth),

    "duplicate_document_ids":
        len(set(duplicate_ids)),

    "selection_method":
        "ground-truth documents plus relevance-ranked related documents",

    "selection_signals": [

        "rare term overlap",

        "title overlap",

        "cross-source diversity",

        "ground-truth vocabulary relevance"

    ],

    "source_distribution": dict(
        final_source_counts
    ),

    "selection_distribution": dict(
        selection_counts
    )

}


metadata_path = (
    OUTPUT_DIR
    / "metadata.json"
)


with open(
    metadata_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        metadata,
        f,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# WRITE SELECTION REPORT
# ============================================================

report = {

    "top_related_documents": (
        selected_related[:100]
    ),

    "all_selected_related_documents": (
        selected_related
    )

}


report_path = (
    OUTPUT_DIR
    / "selection_report.json"
)


with open(
    report_path,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        report,
        f,
        indent=2,
        ensure_ascii=False
    )


# ============================================================
# FINAL OUTPUT
# ============================================================

print("\n" + "=" * 70)
print("FINAL CORPUS")
print("=" * 70)

print(
    "Ground-truth documents:",
    len(ground_truth_ids)
)

print(
    "Related documents:",
    len(selected_related)
)

print(
    "TOTAL DOCUMENTS:",
    len(output_documents)
)

print("\nSelection distribution:")

for key, value in selection_counts.items():

    print(
        f"  {key:20} {value}"
    )


print("\nSource distribution:")

for source, count in (
    final_source_counts.most_common()
):

    print(
        f"  {source:20} {count}"
    )


print("\nFiles created:")

print(
    "  ",
    documents_path
)

print(
    "  ",
    metadata_path
)

print(
    "  ",
    report_path
)


print("\n" + "=" * 70)
print("TOP 30 RELATED DOCUMENTS")
print("=" * 70)

for i, item in enumerate(
    selected_related[:30],
    1
):

    print(
        f"\n{i}. "
        f"[{item['score']:.2f}] "
        f"{item['source_type']} "
        f"| {item['title']}"
    )

    print(
        f"   ID: {item['doc_id']}"
    )

    print(
        f"   Matching terms: "
        f"{item['match_count']}"
    )

    print(
        f"   Title matches: "
        f"{item['title_match_count']}"
    )


print("\nDone.")