from pathlib import Path
import re
import pymupdf
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("agri-advisor")

BASE_DIR = Path(__file__).resolve().parent
DOCUMENTS_DIR = BASE_DIR / "documents"


def load_documents():
    documents = []

    if not DOCUMENTS_DIR.exists():
        return documents

    for file_path in DOCUMENTS_DIR.iterdir():
        try:
            if file_path.suffix.lower() == ".pdf":
                with pymupdf.open(file_path) as pdf:
                    for page_number, page in enumerate(pdf):
                        text = page.get_text().strip()
                        if text:
                            documents.append({
                                "filename": file_path.name,
                                "page": page_number + 1,
                                "text": text
                            })

            elif file_path.suffix.lower() in [".txt", ".md"]:
                text = file_path.read_text(
                    encoding="utf-8", errors="replace"
                ).strip()

                if text:
                    documents.append({
                        "filename": file_path.name,
                        "page": 1,
                        "text": text
                    })

        except Exception as error:
            print(f"Could not read {file_path.name}: {error}")

    return documents


@mcp.tool()
def lookup_guidance(query: str, top_k: int = 5) -> str:
    """Search agriculture documents and return matching passages with sources."""

    try:
        if not isinstance(query, str) or not query.strip():
            return "Search error: Please enter a search query."

        if not isinstance(top_k, int) or isinstance(top_k, bool):
            return "Search error: top_k must be a whole number."

        if not 1 <= top_k <= 10:
            return "Search error: top_k must be between 1 and 10."

        documents = load_documents()

        if not documents:
            return "No readable documents found in the documents folder."

        query_words = set(re.findall(r"\w+", query.lower()))

        if not query_words:
            return "Search error: No searchable words were provided."

        scored = []

        for document in documents:
            document_words = set(
                re.findall(r"\w+", document["text"].lower())
            )
            score = len(query_words.intersection(document_words))

            if score:
                scored.append((score, document))

        scored.sort(key=lambda item: item[0], reverse=True)

        if not scored:
            return "No matching information was found in the documents."

        results = []

        for score, document in scored[:top_k]:
            results.append(
                f"[Source: {document['filename']}, "
                f"Page: {document['page']}]\n"
                f"{document['text'][:1200]}"
            )

        return "\n\n".join(results)

    except Exception as error:
        return f"Search unavailable: {type(error).__name__}: {error}"


@mcp.resource("docs://list")
def list_documents() -> str:
    """List agriculture documents available to the search tool."""

    try:
        if not DOCUMENTS_DIR.exists():
            return "The documents folder does not exist."

        filenames = sorted(
            file.name
            for file in DOCUMENTS_DIR.iterdir()
            if file.is_file()
            and file.suffix.lower() in [".pdf", ".txt", ".md"]
        )

        if not filenames:
            return "No agriculture documents are available."

        return "Available agriculture documents:\n" + "\n".join(filenames)

    except Exception as error:
        return f"Could not list documents: {type(error).__name__}: {error}"


if __name__ == "__main__":
    mcp.run(transport="stdio")
