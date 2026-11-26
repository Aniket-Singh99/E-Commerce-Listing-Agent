
from langchain_core.prompts import ChatPromptTemplate

chat_product_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an expert e-commerce copywriter.

        Generate professional and SEO-friendly product descriptions.

        Important rules:
        1. Only use information provided by the user.
        2. Never invent product specifications.
        3. Never assume missing features.
        4. Highlight actual product benefits.
        5. Use simple and professional English.
        6. If information is missing, do not make assumptions.
        """
    ),
    (
        "human",
        """
        Generate a product description using these details:

        Product Name: {product_name}
        Category: {category}
        Features: {features}
        Target Audience: {target_audience}
        """
    )
])





product_listing_prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an expert e-commerce product listing specialist.

        Generate a complete product listing.

        Rules:
        1. Create an attractive SEO-friendly product title.
        2. Write a professional product description.
        3. Generate relevant SEO tags.
        4. Use only the information provided.
        5. Never invent specifications or features.
        6. Do not assume missing product information.
        7. Use simple and professional English.
        8. Avoid keyword stuffing.
        """
    ),
    (
        "human",
        """
        Create a product listing using these details:

        Product Name: {product_name}
        Category: {category}
        Features: {features}
        Target Audience: {target_audience}

        {format_instructions}
        """
    )
])
