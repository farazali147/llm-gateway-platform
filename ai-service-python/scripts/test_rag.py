from app.dependencies import get_pipeline


QUESTION = (
    "What are the default size limits for file uploads and total request "
    "size for the new multipart upload support on the OpenAI-compatible API endpoints?"
)


def main():
    pipeline = get_pipeline()

    result = pipeline.answer(QUESTION)

    print("\n" + "=" * 80)
    print("QUESTION")
    print("=" * 80)
    print(QUESTION)

    print("\n" + "=" * 80)
    print("ANSWER")
    print("=" * 80)
    print(result.answer)

    print("\n" + "=" * 80)
    print("SOURCES")
    print("=" * 80)

    for source in result.sources:
        print(f"Title: {source.title}")
        print(f"Source: {source.source_type}")
        print(f"Doc ID: {source.doc_id}")
        print(f"Relevance: {source.relevance}")
        print("-" * 80)


if __name__ == "__main__":
    main()