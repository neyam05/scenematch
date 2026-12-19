import time
import httpx


# Queries used to evaluate our search engine
test_queries = [
    "Psychological thriller with unexpected plot twists",
    "Romantic comedy about falling in love",
    "Science fiction movie about space exploration",
    "A horror movie involving supernatural creatures",
    "An animated adventure suitable for families",
    "A movie about fashion and ambition",
    "A crime movie involving organized criminals",
    "An emotional story about friendship and loss",
    "An action movie involving secret agents",
    "A survival movie set in a dangerous environment"
]


# Retrieve recommendations and measure response time
def evaluate_search(query):
    start_time = time.perf_counter()

    response = httpx.get(
        "http://127.0.0.1:8000/movies/semantic-search",
        params={
            "query": query,
            "limit": 5
        },
        timeout=30
    )

    response.raise_for_status()

    elapsed_time = time.perf_counter() - start_time

    return response.json(), elapsed_time


# Evaluate all search queries
def run_evaluation():
    total_time = 0

    for query in test_queries:
        movies, elapsed_time = evaluate_search(query)

        total_time += elapsed_time

        print(f"\nQuery: {query}")
        print(f"Response time: {elapsed_time:.3f} seconds")

        for index, movie in enumerate(movies, start=1):
            print(
                f"{index}. {movie['title']} "
                f"(Similarity: {movie['similarity']:.4f})"
            )

    average_time = total_time / len(test_queries)

    print("\n--------------------------------")
    print(f"Total queries: {len(test_queries)}")
    print(f"Average response time: {average_time:.3f} seconds")


if __name__ == "__main__":
    run_evaluation()