from neo4j import GraphDatabase

URI = "neo4j://localhost:7687"
AUTH = ("neo4j", "andrewmason")


def create_data():

    with GraphDatabase.driver(URI, auth=AUTH) as driver:
        summary = driver.execute_query(
            """
            CREATE (a:Task {name: $name})
            CREATE (b:Task {name: $friendName})
            CREATE (a)-[r:TYPE]->(b)
            """,
            name="Woodworking",
            friendName="CNC",
            database_="neo4j",
        ).summary
        print(
            "Created {nodes_created} nodes in {time} ms.".format(
                nodes_created=summary.counters.nodes_created,
                time=summary.result_available_after,
            )
        )

create_data()

# so I create the node and the edge (node Task, edge Relates)
