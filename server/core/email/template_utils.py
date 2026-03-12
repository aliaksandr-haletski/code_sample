import os
from pathlib import Path
from jinja2 import Template


def render_template(template_name: str, context: dict) -> tuple[str, str]:
    """
    Render both text and HTML templates for email
    
    Args:
        template_name: Name of the template (without extension)
        context: Dictionary with template variables
    
    Returns:
        Tuple of (text_content, html_content)
    """
    templates_dir = Path(__file__).parent / "templates"
    
    # Read text template
    text_template_path = templates_dir / f"{template_name}.txt"
    with open(text_template_path, 'r', encoding='utf-8') as f:
        text_template = Template(f.read())
    
    # Read HTML template
    html_template_path = templates_dir / f"{template_name}.html"
    with open(html_template_path, 'r', encoding='utf-8') as f:
        html_template = Template(f.read())
    
    # Render both templates
    text_content = text_template.render(context)
    html_content = html_template.render(context)
    
    return text_content, html_content
