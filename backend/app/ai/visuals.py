import json
from pydantic import BaseModel, Field
from typing import List, Optional

class ChartData(BaseModel):
    title: str
    type: str = Field(description="One of: 'bar', 'line', 'pie', 'area'")
    labels: List[str]
    datasets: List[dict] = Field(description="List of datasets, each with 'label' and 'data' (list of numbers)")
    description: str

class VisualizationRequest(BaseModel):
    should_visualize: bool
    chart: Optional[ChartData] = None

def get_visualization_prompt_addition():
    return """
    If the user asks for a visualization, chart, or graph, or if the data is best presented visually, you MUST include a JSON object at the END of your response (after all text) enclosed in ```json_viz ... ``` blocks.
    
    The schema for the JSON is:
    {
        "title": "Chart Title",
        "type": "bar" | "line" | "pie" | "area",
        "labels": ["Label1", "Label2", ...],
        "datasets": [
            {
                "label": "Series Name",
                "data": [10, 20, ...]
            }
        ],
        "description": "Short description of what this chart shows."
    }
    """

def extract_visualization(text: str) -> tuple[str, Optional[dict]]:
    """
    Extracts the JSON visualization block from the text.
    Returns (clean_text, chart_data_dict).
    """
    if "```json_viz" not in text:
        return text, None
        
    try:
        parts = text.split("```json_viz")
        clean_text = parts[0].strip()
        json_part = parts[1].split("```")[0].strip()
        
        chart_data = json.loads(json_part)
        return clean_text, chart_data
    except Exception:
        # Fallback if parsing fails
        return text, None
