import logging
from sqladmin import ModelView, action
from starlette.requests import Request
from starlette.responses import RedirectResponse
from sqlalchemy.orm import selectinload
from typing import List, Any
from sqlalchemy import select

from server.book.models.book import BookMapper, Book
from server.core.postgres.setup_db import async_session
from server.core.celery.tasks import generate_all_verse_mappings

logger = logging.getLogger(__name__)


class BookMapperAdmin(ModelView, model=BookMapper):
    name = "BookMapper"
    name_plural = "BookMappers"
    icon = "fa-solid fa-book-open"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        "id",
        "from_book_id",
        "to_book_id", 
        "created_at",
    ]
    column_details_list = [
        "id",
        "from_book_id",
        "to_book_id",
        "created_at",
        "updated_on",
    ]
    column_searchable_list = [
        "id",
        "from_book_id",
        "to_book_id",
        "created_at",
    ]

    column_default_sort = ("id", True)

    async def _validate_book_mapping(self, from_book_id: int, to_book_id: int, exclude_id: int = None) -> None:  # type: ignore
        """Validate book mapping rules"""
        async with async_session() as session:
            # Check if books exist
            from_book = await session.get(Book, from_book_id)
            to_book = await session.get(Book, to_book_id)
            
            if not from_book:
                raise ValueError(f"From book with id {from_book_id} not found")
            if not to_book:
                raise ValueError(f"To book with id {to_book_id} not found")
            
            # Check if books have empty codes
            if from_book.code is None or from_book.code == "":  # type: ignore
                raise ValueError(f"From book with id {from_book_id} has empty code")
            if to_book.code is None or to_book.code == "":  # type: ignore
                raise ValueError(f"To book with id {to_book_id} has empty code")
            
            # Check if books have different codes
            if from_book.code != to_book.code:  # type: ignore
                raise ValueError(f"Cannot create mapping between books with different codes: {from_book.code} and {to_book.code}")
            
            # Check if mapping already exists
            stmt = select(BookMapper).where(
                BookMapper.from_book_id == from_book_id,
                BookMapper.to_book_id == to_book_id
            )
            if exclude_id is not None:
                stmt = stmt.where(BookMapper.id != exclude_id)
            
            existing_mapping = await session.execute(stmt)
            if existing_mapping.scalars().first():
                raise ValueError("Mapping between these books already exists")

    async def insert_model(self, request: Request, data: dict) -> BookMapper:
        """Override to add validation before creating"""
        try:
            print(f"data: {data}")
            from_book_id_raw = data.get("from_book")
            to_book_id_raw = data.get("to_book")
            
            if from_book_id_raw is None or to_book_id_raw is None:
                raise ValueError("Both from_book and to_book are required")
            
            from_book_id = int(from_book_id_raw)
            to_book_id = int(to_book_id_raw)
            
            # Validate the mapping
            await self._validate_book_mapping(from_book_id, to_book_id)
            
            # Proceed with creation
            return await super().insert_model(request, data)
            
        except ValueError as e:
            # Re-raise as a more user-friendly error
            raise ValueError(f"Validation error: {str(e)}")
        except Exception as e:
            raise ValueError(f"Error creating BookMapper: {str(e)}")

    async def update_model(self, request: Request, pk: str, data: dict) -> BookMapper:  # type: ignore
        """Override to add validation before updating"""
        try:
            from_book_id_raw = data.get("from_book")
            to_book_id_raw = data.get("to_book")
            
            if from_book_id_raw is None or to_book_id_raw is None:
                raise ValueError("Both from_book and to_book are required")
            
            from_book_id = int(from_book_id_raw)
            to_book_id = int(to_book_id_raw)
            pk_int = int(pk)
            
            # Validate the mapping (excluding current object)
            await self._validate_book_mapping(from_book_id, to_book_id, exclude_id=pk_int)
            
            # Proceed with update
            return await super().update_model(request, pk, data)
            
        except ValueError as e:
            # Re-raise as a more user-friendly error
            raise ValueError(f"Validation error: {str(e)}")
        except Exception as e:
            raise ValueError(f"Error updating BookMapper: {str(e)}")

    async def get_model_list(self, request: Request) -> List[BookMapper]:
        """Override to load related objects"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async with async_session() as session:
            stmt = (
                select(BookMapper)
                .options(
                    selectinload(BookMapper.from_book),
                    selectinload(BookMapper.to_book)
                )
                .order_by(BookMapper.id.desc())
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_model_detail(self, request: Request, pk: int) -> BookMapper:
        """Override to load related objects for detail view"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async with async_session() as session:
            stmt = (
                select(BookMapper)
                .where(BookMapper.id == pk)
                .options(
                    selectinload(BookMapper.from_book),
                    selectinload(BookMapper.to_book)
                )
            )
            result = await session.execute(stmt)
            return result.scalars().first()

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
    
    @action(
        name="generate_verse_mappings",
        label="Generate Verse Mappings",
        confirmation_message="Generate verse mappings for all chapters in selected book mapper(s)? This will create VerseMapper records in background.",
        add_in_detail=True,
        add_in_list=True,
    )
    async def generate_verse_mappings_action(self, request: Request) -> RedirectResponse:
        """Generate verse mappings for all chapters in the selected book mapper(s)"""
        
        # Get selected IDs from request
        referer = request.headers.get("referer", "")
        
        # Get pks from query params (SQLAdmin sends them in URL)
        pks_param = request.query_params.get("pks", "")
        pks = pks_param.split(",") if pks_param else []
        
        logger.info(f"Generate verse mappings action called with pks: {pks}")
        
        if not pks:
            # Redirect back with error message
            request.session["error"] = "No book mappers selected"
            return RedirectResponse(url=referer, status_code=302)
        
        # Start Celery task for each selected book mapper
        tasks_started = []
        for pk in pks:
            try:
                logger.info(f"Starting task for BookMapper {pk}")
                task = generate_all_verse_mappings.delay(int(pk))
                logger.info(f"Task started: {task.id} for BookMapper {pk}")
                tasks_started.append(f"BookMapper {pk}: {task.id}")
            except Exception as e:
                logger.error(f"Error starting task for BookMapper {pk}: {str(e)}", exc_info=True)
                request.session["error"] = f"Error starting task for BookMapper {pk}: {str(e)}"
                return RedirectResponse(url=referer, status_code=302)
        
        # Success message
        logger.info(f"Successfully started {len(tasks_started)} tasks: {tasks_started}")
        request.session["success"] = f"Started {len(tasks_started)} background task(s) to generate verse mappings"
        return RedirectResponse(url=referer, status_code=302)
 