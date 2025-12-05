# backend/agent/agent.py

from google.adk.agents import LlmAgent
from . import prompt
from constants import AGENT_NAME, AGENT_DESCRIPTION, AGENT_MODEL

from .tools import (
    fetch_all_products,
    list_by_category,
    list_by_condition,
    is_product_available,
    apply_discount,
    remove_product,
    count_products_by_brand,
    count_total_available_and_refurbished,
    average_discount_across_all,
    most_recent_product,
    list_expired_warranty,
    brand_with_most_refurbished,
    add_supplier,
    link_product_to_supplier,
    count_products_per_supplier,
    top_supplier_by_category,
)

root_agent = LlmAgent(
    name=AGENT_NAME,
    model=AGENT_MODEL,
    description=AGENT_DESCRIPTION,
    instruction=prompt.ROOT_AGENT_PROMPT,
    tools=[
        fetch_all_products,
        list_by_category,
        list_by_condition,
        is_product_available,
        apply_discount,
        remove_product,
        count_products_by_brand,
        count_total_available_and_refurbished,
        average_discount_across_all,
        most_recent_product,
        list_expired_warranty,
        brand_with_most_refurbished,
        add_supplier,
        link_product_to_supplier,
        count_products_per_supplier,      # ✅ make sure this is here
        top_supplier_by_category,         # ✅ and this too
    ],
)
