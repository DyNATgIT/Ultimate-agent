"""
Image generation tool (placeholder - requires API key for real generation)
"""
import os
from typing import Any, Dict
from .base import Tool, ToolResult


class ImageGenTool(Tool):
    """Generate images from text descriptions"""
    
    def __init__(self, workspace_dir: str = None):
        self.workspace_dir = workspace_dir or os.path.expanduser("~/agent-workspace")
    
    @property
    def name(self) -> str:
        return "generate_image"
    
    @property
    def description(self) -> str:
        return """Generate an image from a text description.
Returns the path to the generated image file.
Note: Requires an API key for DALL-E, Stable Diffusion, or similar service.
Without an API key, this will return a placeholder."""
    
    @property
    def parameters(self) -> Dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "prompt": {
                    "type": "string",
                    "description": "Text description of the image to generate"
                },
                "filename": {
                    "type": "string",
                    "description": "Output filename (default: generated_image.png)",
                    "default": "generated_image.png"
                }
            },
            "required": ["prompt"]
        }
    
    async def execute(self, prompt: str, filename: str = "generated_image.png", **kwargs) -> ToolResult:
        # Check for API keys
        openai_key = os.getenv("OPENAI_API_KEY")
        
        if openai_key:
            return await self._generate_with_openai(prompt, filename, openai_key)
        
        # No API key - return placeholder instructions
        return ToolResult(
            success=True,
            output=f"""Image generation requires an API key. To enable:

1. For DALL-E (OpenAI):
   export OPENAI_API_KEY="your-key-here"

2. For Stable Diffusion (local):
   Install: pip install diffusers torch
   Then use the local generation script.

Your prompt was: "{prompt}"
""",
            metadata={"requires_api_key": True}
        )
    
    async def _generate_with_openai(self, prompt: str, filename: str, api_key: str) -> ToolResult:
        try:
            import httpx
            from pathlib import Path
            
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    "https://api.openai.com/v1/images/generations",
                    json={
                        "model": "dall-e-3",
                        "prompt": prompt,
                        "n": 1,
                        "size": "1024x1024"
                    },
                    headers={"Authorization": f"Bearer {api_key}"}
                )
                data = response.json()
                
                if "data" in data and len(data["data"]) > 0:
                    image_url = data["data"][0]["url"]
                    
                    # Download image
                    img_response = await client.get(image_url)
                    
                    # Save to workspace
                    file_path = Path(self.workspace_dir) / filename
                    file_path.write_bytes(img_response.content)
                    
                    return ToolResult(
                        success=True,
                        output=f"Image generated and saved to {filename}",
                        metadata={"path": str(file_path)}
                    )
                else:
                    return ToolResult(
                        success=False,
                        output="",
                        error=f"API error: {data.get('error', {}).get('message', 'Unknown error')}"
                    )
                    
        except Exception as e:
            return ToolResult(
                success=False,
                output="",
                error=f"Failed to generate image: {str(e)}"
            )
