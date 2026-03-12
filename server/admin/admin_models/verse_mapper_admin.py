from sqladmin import ModelView
from starlette.requests import Request
from starlette.responses import RedirectResponse
from typing import List
from wtforms import IntegerField
from wtforms.validators import Optional
from fastapi import HTTPException

from server.book.models.book import VerseMapper
from server.core.postgres.setup_db import async_session
from server.core.celery.tasks import map_verses_and_save, map_verses_with_simple_strongs, create_morphological_mapping_task
from sqladmin import action


class VerseMapperAdmin(ModelView, model=VerseMapper):
    name = "VerseMapper"
    name_plural = "VerseMappers"
    icon = "fa-solid fa-arrow-right-arrow-left"

    can_create = True
    can_edit = True
    can_delete = True

    column_list = [
        "id",
        "from_verse_id",
        "from_verse_text",
        "to_verse_id", 
        "to_verse_text",
        "json_mapping",
        "created_at",
    ]
    column_details_list = [
        "id",
        "from_verse_id",
        "to_verse_id",
        "from_verse_text",
        "to_verse_text",
        "json_mapping",
        "interlinear_link",
        "created_at",
        "updated_on",
    ]
    column_searchable_list = [
        "id",
        "from_verse_id",
        "to_verse_id",
        "created_at",
    ]

    column_default_sort = ("id", True)

    # Form configuration
    form_include_pk = False  # Don't include ID in create form (auto-increment)
    form_excluded_columns = ["created_at", "updated_on"]
    
    # Configure form fields
    form_ajax_refs = {
        "from_verse": {
            "fields": ["id", "name", "text"],
            "page_size": 20,
        },
        "to_verse": {
            "fields": ["id", "name", "text"],
            "page_size": 20,
        }
    }
    
    # Configure form widgets
    form_widget_args = {
        "id": {
            "readonly": True,
            "disabled": True
        },
        "from_verse_id": {
            "placeholder": "Enter verse ID manually or select from dropdown",
            "title": "You can enter verse ID manually or select from the dropdown"
        },
        "to_verse_id": {
            "placeholder": "Enter verse ID manually or select from dropdown", 
            "title": "You can enter verse ID manually or select from the dropdown"
        }
    }
    
    # Add custom form fields for manual ID input
    form_extra_fields = {
        "from_verse_id_manual": IntegerField(
            "From Verse ID (Manual)",
            validators=[Optional()],
            description="Enter verse ID manually if not selecting from dropdown"
        ),
        "to_verse_id_manual": IntegerField(
            "To Verse ID (Manual)", 
            validators=[Optional()],
            description="Enter verse ID manually if not selecting from dropdown"
        )
    }

    async def get_model_list(self, request: Request) -> List[VerseMapper]:
        """Override to load related objects"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async with async_session() as session:
            stmt = (
                select(VerseMapper)
                .options(
                    selectinload(VerseMapper.from_verse),
                    selectinload(VerseMapper.to_verse)
                )
                .order_by(VerseMapper.id.desc())
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_model_detail(self, request: Request, pk: int) -> VerseMapper:
        """Override to load related objects for detail view"""
        from sqlalchemy import select
        from sqlalchemy.orm import selectinload
        
        async with async_session() as session:
            stmt = (
                select(VerseMapper)
                .where(VerseMapper.id == pk)
                .options(
                    selectinload(VerseMapper.from_verse),
                    selectinload(VerseMapper.to_verse)
                )
            )
            result = await session.execute(stmt)
            return result.scalars().first()

    @action(
        name="run_simple_strongs_mapping",
        label="AI Mapping",
        confirmation_message="Are you sure you want to run simple Strong's mapping for selected VerseMapper(s)? This will use OpenAI API to map Strong's numbers to target text positions."
    )
    def run_simple_strongs_mapping(self, request: Request):
        """Run simple Strong's mapping task for selected VerseMapper(s)"""
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            pks = [int(pk) for pk in pks if pk]
            for pk in pks:
                map_verses_with_simple_strongs.delay(pk)

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    @action(
        name="run_morphological_mapping",
        label="Morpho Mapping",
        confirmation_message="Are you sure you want to run morphological mapping for selected VerseMapper(s)? This will create json_mapping based on from_verse.json_data morphology and map words by strong_id to to_verse.json_data."
    )
    def run_morphological_mapping(self, request: Request):
        """Run morphological mapping task for selected VerseMapper(s)"""
        pks = request.query_params.get("pks", "").split(",")
        if pks:
            pks = [int(pk) for pk in pks if pk]
            for pk in pks:
                create_morphological_mapping_task.delay(pk)

        referer = request.headers.get("Referer")
        if referer:
            return RedirectResponse(referer)
        return RedirectResponse(request.url_for("admin:list", identity=self.identity))

    def is_visible(self, request: Request) -> bool:
        return True

    def is_accessible(self, request: Request) -> bool:
        return True
    
    async def insert_model(self, request: Request, data: dict) -> VerseMapper:
        """Override to handle manual ID input"""
        # Handle manual ID input
        if data.get("from_verse_id_manual"):
            data["from_verse_id"] = data.pop("from_verse_id_manual")
        if data.get("to_verse_id_manual"):
            data["to_verse_id"] = data.pop("to_verse_id_manual")
        
        # Remove extra fields
        data.pop("from_verse_id_manual", None)
        data.pop("to_verse_id_manual", None)
        
        return await super().insert_model(request, data)
    
    async def update_model(self, request: Request, pk: int, data: dict) -> VerseMapper:
        """Override to handle manual ID input"""
        # Handle manual ID input
        if data.get("from_verse_id_manual"):
            data["from_verse_id"] = data.pop("from_verse_id_manual")
        if data.get("to_verse_id_manual"):
            data["to_verse_id"] = data.pop("to_verse_id_manual")
        
        # Remove extra fields
        data.pop("from_verse_id_manual", None)
        data.pop("to_verse_id_manual", None)
        
        return await super().update_model(request, pk, data)
    
    def edit_form(self, obj=None):
        """Override to include ID field in edit form as read-only"""
        form = super().edit_form(obj)
        if obj and hasattr(form, 'id'):
            form.id.data = obj.id
        return form
    
    def interlinear_link(self, obj):
        """Create link to interlinear view"""
        if obj and obj.id:
            return f'<a href="/admin/interlinear/{obj.id}" target="_blank" class="btn btn-sm btn-info">View Interlinear</a>'
        return ""
    
    interlinear_link.short_description = "Interlinear View"
    interlinear_link.allow_tags = True
    
    async def details(self, request: Request, pk: int):
        """Override details view to add interlinear button"""
        from fastapi.responses import HTMLResponse
        from fastapi.templating import Jinja2Templates
        
        # Get the model instance
        model = await self.get_model_detail(request, pk)
        if not model:
            raise HTTPException(status_code=404, detail="Not found")
        
        # Get the base details HTML
        response = await super().details(request, pk)
        
        # If it's an HTMLResponse, we can modify it
        if isinstance(response, HTMLResponse):
            # Add interlinear button to the response
            interlinear_button = f'''
            <div style="margin: 20px 0; text-align: center;">
                <a href="/admin/interlinear/{pk}" target="_blank" class="btn btn-primary btn-lg">
                    <i class="fa fa-eye"></i> View Interlinear
                </a>
            </div>
            '''
            
            # Insert the button into the HTML
            html_content = response.body.decode('utf-8')
            # Find a good place to insert the button (after the main content)
            if '<div class="container">' in html_content:
                html_content = html_content.replace(
                    '<div class="container">',
                    f'{interlinear_button}<div class="container">'
                )
            
            return HTMLResponse(content=html_content, status_code=response.status_code)
        
        return response
