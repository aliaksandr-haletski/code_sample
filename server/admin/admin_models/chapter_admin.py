from sqladmin import ModelView
from sqladmin.filters import ForeignKeyFilter
from starlette.requests import Request
from sqladmin import action
from starlette.responses import RedirectResponse
from server.core.celery.tasks import enhance_verse_with_strongs_task
from server.book.models.book import Chapter, Book, Verse
from server.core.postgres.setup_db import sync_session


class ChapterAdmin(ModelView, model=Chapter):
    name = "Chapter"
    name_plural = "Chapters"
    icon = "fa-solid fa-list-ol"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        Chapter.id,
        Chapter.name,
        Chapter.order,
        "book",
        Chapter.created_at,
    ]
    column_searchable_list = [
        Chapter.id,
        Chapter.name,
        Chapter.created_at,
    ]

    column_filters = [
        ForeignKeyFilter(
            Chapter.book_id,
            foreign_display_field="name",
            foreign_model=Book,
            title="Book"
        ),
    ]

    can_filter = True

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True

    @action(
        name="enhance_with_strongs",
        label="Enhance with Strong's Numbers",
        confirmation_message="Are you sure you want to launch enhancement for all verses in this chapter? This will trigger analysis using OpenAI API for every verse."
    )
    async def enhance_with_strongs(self, request):
        """
        Action to enhance all verses in the selected chapter using Strong's numbers (OpenAI API)
        """
        pks = request.query_params.get("pks")
        if not pks:
            return RedirectResponse(
                url=request.url_for("admin:list", identity="chapter"),
                status_code=400
            )
        try:
            chapter_ids = [int(ch_id) for ch_id in pks.split(",") if ch_id.strip().isdigit()]
        except ValueError:
            return RedirectResponse(
                url=request.url_for("admin:list", identity="chapter"),
                status_code=400
            )
        tasks_started = 0
        verses_total = 0
        with sync_session() as session:
            for chapter_id in chapter_ids:
                chapter = session.get(Chapter, chapter_id)
                if chapter and hasattr(chapter, "verses") and chapter.verses:
                    for verse in chapter.verses:
                        enhance_verse_with_strongs_task.delay(verse.id)
                        tasks_started += 1
                    verses_total += len(chapter.verses)

        referer = request.headers.get("Referer")
        msg = f"Started {tasks_started} tasks for {verses_total} verses."
        if referer:
            separator = "&" if "?" in referer else "?"
            redirect_url = f"{referer}{separator}enhanced={tasks_started}"
            return RedirectResponse(redirect_url)
        else:
            redirect_url = str(request.url_for("admin:list", identity="chapter")) + f"?enhanced={tasks_started}"
            return RedirectResponse(
                url=redirect_url,
                status_code=303
            )

