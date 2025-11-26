import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import requests

from app.core.generator import service
from app.core.config import SCENES

logger = logging.getLogger(__name__)
router = APIRouter()
COMFY_HOST = "http://127.0.0.1:8189"


class GenerateRequest(BaseModel):
    scene_id: str = Field(
        ...,
        example="nova_pc",
        description=f"Scene ID from scenes.yaml. Available scenes: {', '.join(SCENES.keys())}"
    )
    mood: str = Field(
        ...,
        example="chill",
        description="Mood for the scene (available moods depend on the selected scene)"
    )
    aspect_ratio: str = Field(
        default="1:1",
        example="1:1",
        description="Aspect ratio for the generated images"
    )
    num_images: int = Field(
        default=1,
        ge=1,
        le=4,
        example=1,
        description="Number of images to generate (1-4)"
    )


@router.post("/")
def generate_images(req: GenerateRequest):
    logger.info(f"Received generate request: scene_id={req.scene_id}, mood={req.mood}, num_images={req.num_images}")
    
    # Validate scene_id exists
    if req.scene_id not in SCENES:
        available_scenes = ', '.join(SCENES.keys())
        logger.warning(f"Invalid scene_id: {req.scene_id}")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scene_id '{req.scene_id}'. Available scenes: {available_scenes}"
        )
    
    # Validate mood exists for the selected scene
    scene_moods = SCENES[req.scene_id].get('moods', {})
    if req.mood not in scene_moods:
        available_moods = ', '.join(scene_moods.keys())
        logger.warning(f"Invalid mood '{req.mood}' for scene '{req.scene_id}'")
        raise HTTPException(
            status_code=400,
            detail=f"Invalid mood '{req.mood}' for scene '{req.scene_id}'. Available moods: {available_moods}"
        )
    
    try:
        logger.info("Starting image generation...")
        result = service.generate(
            scene_id=req.scene_id,
            mood=req.mood,
            aspect_ratio=req.aspect_ratio,
            num_images=req.num_images,
        )
        logger.info(f"Successfully generated {len(result.get('images', []))} images")
        return result
    except KeyError as e:
        logger.error(f"KeyError in generation: {str(e)}")
        raise HTTPException(
            status_code=404,
            detail=f"Invalid scene_id or mood: {str(e)}. Check your YAML configs for valid values."
        )
    except Exception as e:
        logger.exception(f"Unexpected error during generation: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Image generation failed: {str(e)}"
        )


@router.delete("/cancel")
def cancel_generation():
    """Cancel the current ComfyUI generation"""
    try:
        logger.info("Attempting to cancel current generation...")
        # Interrupt the current execution in ComfyUI
        resp = requests.post(f"{COMFY_HOST}/interrupt", timeout=5)
        
        if resp.status_code == 200:
            logger.info("Generation cancelled successfully")
            return {"status": "cancelled", "message": "Current generation has been cancelled"}
        else:
            logger.warning(f"Cancel request returned status {resp.status_code}")
            return {"status": "warning", "message": f"Cancel request sent but got status {resp.status_code}"}
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to cancel generation: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to cancel generation: {str(e)}"
        )


@router.get("/queue")
def get_queue_status():
    """Get the current ComfyUI queue status"""
    try:
        resp = requests.get(f"{COMFY_HOST}/queue", timeout=5)
        if resp.status_code == 200:
            return resp.json()
        else:
            raise HTTPException(status_code=resp.status_code, detail="Failed to get queue status")
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to get queue status: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get queue status: {str(e)}"
        )
