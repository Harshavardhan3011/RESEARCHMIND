"""PaperPage ORM model."""

from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


class PaperPage(Base):
    """Extracted text for a single, one-based PDF page."""

    __tablename__ = "paper_pages"
    __table_args__ = (
        UniqueConstraint("paper_id", "page_number", name="uq_paper_page_number"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    paper_id: Mapped[str] = mapped_column(
        ForeignKey("papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    page_number: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    paper: Mapped["Paper"] = relationship(back_populates="pages")  # noqa: F821

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<PaperPage {self.paper_id} p{self.page_number}>"