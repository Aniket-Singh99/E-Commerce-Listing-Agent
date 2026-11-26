
from pydantic import BaseModel, Field


class ProductListing(BaseModel):

    title: str = Field(
        description="SEO-friendly product title"
    )

    description: str = Field(
        description="Professional product description"
    )

    tags: list[str] = Field(
        description="Relevant SEO keywords and product tags"
    )


class ProductImageAnalysis(BaseModel):

    product_type: str = Field(
        description="The type of product visible in the image"
    )

    visual_description: str = Field(
        description="A concise description of the product's appearance"
    )

    visible_color: str = Field(
        description="Colors visibly present on the product"
    )

    material: str = Field(
        description="Material only if it can be visually identified, otherwise unknown"
    )

    distinguishing_features: list[str] = Field(
        description="Visible characteristics that help identify the product"
    )

    visible_text: list[str] = Field(
        description="Text or branding readable in the image"
    )

    search_query: str = Field(
        description="A concise search phrase suitable for finding this product on 1688"
    )

    uncertain_details: list[str] = Field(
        description="Details that cannot be confidently determined from the image"
    )
