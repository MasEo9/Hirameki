from typing import Dict, List
from neo4j import Driver
from app.schemas.graph import GraphLink, GraphNode, GraphResponse


def get_graph_data(driver: Driver) -> GraphResponse:
    """Return nodes and relationships structured for force-directed graph visualizers."""
    query = """
    MATCH (n)
    OPTIONAL MATCH (n)-[r]->(m)
    RETURN n, labels(n) as labels, r, type(r) as rel_type, m, labels(m) as m_labels
    """

    nodes_dict: Dict[str, GraphNode] = {}
    links: List[GraphLink] = []

    with driver.session() as session:
        results = session.run(query)
        for record in results:
            n = record["n"]
            labels = record["labels"] or []
            label = labels[0] if labels else "Unknown"

            # Identify node ID and metadata
            if label == "Idea":
                node_id = f"idea:{n.get('id', str(n.element_id))}"
                node_name = n.get("content", "Untitled Idea")
                subtext = n.get("status", "backlog").replace("_", " ").title()
            elif label == "Project":
                node_id = f"project:{n.get('name')}"
                node_name = n.get("name", "Untitled Project")
                subtext = "Project"
            elif label == "Area":
                node_id = f"area:{n.get('name')}"
                node_name = n.get("name", "Untitled Area")
                subtext = "Area"
            elif label == "Tag":
                node_id = f"tag:{n.get('name')}"
                node_name = f"#{n.get('name', 'tag')}"
                subtext = "Tag"
            elif label == "Task":
                node_id = f"task:{n.get('id', str(n.element_id))}"
                node_name = n.get("title") or n.get("name") or "Task"
                subtext = n.get("status", "todo").replace("_", " ").title()
            elif label == "Entry":
                node_id = f"entry:{n.get('id', str(n.element_id))}"
                node_name = n.get("content", "Log Entry")
                subtext = "Evolution Log"
            else:
                node_id = f"node:{str(n.element_id)}"
                node_name = n.get("name") or n.get("content") or str(n.element_id)
                subtext = label

            if node_id not in nodes_dict:
                nodes_dict[node_id] = GraphNode(
                    id=node_id,
                    label=label,
                    name=node_name,
                    subtext=subtext,
                    properties=dict(n),
                )

            # Relationships
            r = record["r"]
            m = record["m"]
            if r is not None and m is not None:
                m_labels = record["m_labels"] or []
                m_label = m_labels[0] if m_labels else "Unknown"

                if m_label == "Idea":
                    target_id = f"idea:{m.get('id', str(m.element_id))}"
                elif m_label == "Project":
                    target_id = f"project:{m.get('name')}"
                elif m_label == "Area":
                    target_id = f"area:{m.get('name')}"
                elif m_label == "Tag":
                    target_id = f"tag:{m.get('name')}"
                elif m_label == "Task":
                    target_id = f"task:{m.get('id', str(m.element_id))}"
                elif m_label == "Entry":
                    target_id = f"entry:{m.get('id', str(m.element_id))}"
                else:
                    target_id = f"node:{str(m.element_id)}"

                rel_type = record["rel_type"] or "RELATED_TO"
                link_id = f"{node_id}->{rel_type}->{target_id}"

                links.append(
                    GraphLink(
                        id=link_id,
                        source=node_id,
                        target=target_id,
                        type=rel_type,
                        label=rel_type.replace("_", " ").title(),
                    )
                )

    # Deduplicate links
    unique_links: List[GraphLink] = []
    seen_links = set()
    for link in links:
        if link.id not in seen_links:
            seen_links.add(link.id)
            unique_links.append(link)

    return GraphResponse(
        nodes=list(nodes_dict.values()),
        links=unique_links,
    )
