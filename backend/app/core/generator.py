import logging
from pathlib import Path
from typing import List

from app.core.prompt_builder import build_prompt
from app.core.comfy_client import generate_with_comfy

logger = logging.getLogger(__name__)

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "data" / "generated" / "images"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

NEGATIVE_PROMPT_DEFAULT = (
    "low quality, bad anatomy, extra fingers, missing fingers, distorted hands, "
    "blurred, lowres, watermark, text, logo, deformed feet, mangled toes"
)


class ImageService:
    def generate(self, scene_id: str, mood: str, aspect_ratio: str, num_images: int = 4):
        """
        1. Build the full text prompt from your YAML config (scene + room + character + mood).
        2. Send that prompt to ComfyUI via its REST API.
        3. Copy resulting images into Nova's static folder.
        4. Return URLs for the frontend.
        """
        logger.info(f"Building prompt for scene_id={scene_id}, mood={mood}")
        try:
            prompt_result = build_prompt(scene_id, mood)
            logger.info(f"Prompt built successfully: {prompt_result.prompt[:100]}...")
        except KeyError as e:
            logger.error(f"Failed to build prompt - invalid scene_id or mood: {e}")
            raise
        
        # TODO: in future we can adjust resolution from aspect_ratio and bind it into the workflow.
        # For now we just ignore aspect_ratio on the backend side.

        logger.info(f"Sending request to ComfyUI for {num_images} image(s)")
        try:
            comfy_images: List[Path] = generate_with_comfy(
                positive_prompt=prompt_result.prompt,
                negative_prompt=prompt_result.negative_prompt,
                num_images=num_images,
            )
            logger.info(f"ComfyUI returned {len(comfy_images)} image(s)")
        except Exception as e:
            logger.exception(f"ComfyUI generation failed: {e}")
            raise

        static_urls: List[str] = []
        for i, src_path in enumerate(comfy_images):
            if not src_path.exists():
                # Skip missing files, just in case
                continue

            # Copy into our static dir with a clean name
            dest_name = f"nova_{scene_id}_{mood}_{i}.png"
            dest_path = OUTPUT_DIR / dest_name
            dest_path.write_bytes(src_path.read_bytes())

            static_urls.append(f"/static/{dest_path.name}")

        return {
            "prompt": prompt_result.prompt,
            "negative_prompt": prompt_result.negative_prompt,
            "images": static_urls,
        }


service = ImageService()
