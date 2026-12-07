"""Document processing service - extract text from various file types."""

import logging
from pathlib import Path

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Extracts text from supported document formats."""

    SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown"}

    @classmethod
    def is_supported(cls, filename: str) -> bool:
        """Check if file type is supported."""
        ext = Path(filename).suffix.lower()
        return ext in cls.SUPPORTED_EXTENSIONS

    @classmethod
    def extract_text(cls, file_path: Path) -> str:
        """Extract text from a file based on its extension."""
        ext = file_path.suffix.lower()

        if ext == ".pdf":
            return cls._extract_pdf(file_path)
        elif ext in {".txt", ".md", ".markdown"}:
            return cls._extract_text_file(file_path)
        else:
            raise ValueError(f"Unsupported file type: {ext}")

    @classmethod
    def _extract_pdf(cls, file_path: Path) -> str:
        """Extract text from PDF."""
        try:
            import PyPDF2

            texts = []
            with open(file_path, "rb") as f:
                reader = PyPDF2.PdfReader(f)
                for page_num, page in enumerate(reader.pages):
                    text = page.extract_text()
                    if text:
                        texts.append(text)
            result = "\n\n".join(texts)
            logger.info(
                f"Extracted {len(result)} chars from PDF: {file_path.name}"
            )
            return result
        except ImportError:
            raise ImportError(
                "PyPDF2 not installed. Run: pip install PyPDF2"
            )
        except Exception as e:
            logger.error(f"Failed to extract PDF {file_path}: {e}")
            raise

    @classmethod
    def _extract_text_file(cls, file_path: Path) -> str:
        """Extract text from plain text or markdown."""
        encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
        for encoding in encodings:
            try:
                with open(file_path, "r", encoding=encoding) as f:
                    content = f.read()
                logger.info(
                    f"Read {len(content)} chars from {file_path.name} "
                    f"(encoding: {encoding})"
                )
                return content
            except UnicodeDecodeError:
                continue
        raise ValueError(
            f"Could not decode {file_path.name} with any supported encoding"
        )


def extract_text(file_path: Path) -> str:
    """Convenience function to extract text."""
    return DocumentProcessor.extract_text(file_path)