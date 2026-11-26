
from chains.image_analysis_chain import analyze_product_image
from services.ali1688_search import collect_1688_results


def main():

    # Step 1: Get product image
    image_input = input(
        "Enter product image path or URL: "
    ).strip().strip('"')

    # Step 2: Analyze product image
    print("\nAnalyzing product image...")

    result = analyze_product_image(image_input)

    print("\n===== Product Analysis =====")

    print("Product Type:", result.product_type)
    print("Description:", result.visual_description)
    print("Search Query:", result.search_query)

    # Step 3: Define search query
    search_query = result.search_query

    # Step 4: Collect 1688 products
    print("\nSearching on 1688...")
    print("\nCollecting 1688 product results...")

    products = collect_1688_results(
        search_query=search_query,
        max_results=10
    )

    # Step 5: Display collected products
    print("\n===== 1688 Product Results =====")

    if not products:

        print("No valid products collected.")

        print(
            "\nPlease check the 1688 page, "
            "login status, or CAPTCHA."
        )

        return

    for index, product in enumerate(products, 1):

        print(f"\nProduct {index}")

        print("Title:", product.get("title", ""))
        print("Price:", product.get("price", ""))
        print("Supplier:", product.get("supplier", ""))
        print("Image:", product.get("image", ""))
        print("URL:", product.get("url", ""))

    print("\n===== COLLECTION COMPLETED =====")

    print("Total products:", len(products))


if __name__ == "__main__":
    main()
