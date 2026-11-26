
import base64
import mimetypes
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import PydanticOutputParser

from models.llm import get_vision_llm
from schemas.product_schema import ProductImageAnalysis


def analyze_product_image(image_path):

    image_path = Path(image_path)

    if not image_path.exists():
        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )

    mime_type, _ = mimetypes.guess_type(str(image_path))

    if mime_type not in [
        "image/jpeg",
        "image/png",
        "image/webp",
        "image/gif"
    ]:
        raise ValueError(
            "Please provide a JPG, PNG, WEBP, or GIF image."
        )

    with open(image_path, "rb") as image_file:
        image_data = base64.b64encode(
            image_file.read()
        ).decode("utf-8")

    image_url = f"data:{mime_type};base64,{image_data}"

    llm = get_vision_llm()

    parser = PydanticOutputParser(
        pydantic_object=ProductImageAnalysis
    )

    system_message = SystemMessage(
        content="""
        You are an e-commerce product image analyst.

        Analyze the product shown in the image.

        Rules:
        1. Identify the visible product type.
        2. Describe only visible characteristics.
        3. Do not invent brand names or specifications.
        4. Do not assume material if it is not visually clear.
        5. Mention uncertainty when details cannot be identified.
        6. Create a concise search query for finding the
           same or a visually similar product on 1688.
        7. Follow the required output format.
        """
    )

    human_message = HumanMessage(
        content=[
            {
                "type": "text",
                "text": (
                    "Analyze this product image and return "
                    "the required structured information.\n\n"
                    + parser.get_format_instructions()
                )
            },
            {
                "type": "image_url",
                "image_url": {
                    "url": image_url
                }
            }
        ]
    )

    response = llm.invoke([
        system_message,
        human_message
    ])

    result = parser.parse(response.content)

    return result
