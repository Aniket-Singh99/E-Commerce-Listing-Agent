
from models.llm import get_llm
from prompts.product_prompts import chat_product_prompt
from langchain_core.output_parsers import StrOutputParser
from schemas.product_schema import ProductListing
from prompts.product_prompts import product_listing_prompt
from langchain_core.output_parsers import PydanticOutputParser



def get_product_chain():

    llm = get_llm()

    parser = StrOutputParser()

    product_chain = chat_product_prompt | llm | parser

    return product_chain


def get_product_listing_chain():

    llm = get_llm()

    parser = PydanticOutputParser(
        pydantic_object=ProductListing
    )

    prompt = product_listing_prompt.partial(
        format_instructions=parser.get_format_instructions()
    )

    product_listing_chain = prompt | llm | parser

    return product_listing_chain

