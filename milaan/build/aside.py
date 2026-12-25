"""Pages that look like a bank or identity paper and were not read."""
from ..types import Page, Paper, PaperKind


def aside(project_id: str, pages: list[Page]) -> tuple[list[Page], list[Paper]]:
    """-> the pages that were read, and one paper that holds the others."""
    shut = [p.id for p in pages if p.quality == "private"]
    return [p for p in pages if p.id not in shut], [Paper(id=f"{min(shut)}.p", project_id=project_id, kind=PaperKind.OTHER, title="Set aside, not read", page_ids=shut, page_numbers=[None] * len(shut))] if shut else []
