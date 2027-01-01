"""Graph export: GEXF format for Maltego/Gephi visualization.

Identity links + follow events form a graph. Export to GEXF and open in Maltego
or Gephi for network analysis.
"""
from __future__ import annotations
from pathlib import Path
import xml.etree.ElementTree as ET

from db import connect


def export_gexf(db_path: Path, output_path: Path, include_edges: str = "identity") -> None:
    """Export identity and social graph to GEXF.

    Args:
        db_path: path to osint.db
        output_path: where to write .gexf file
        include_edges: "identity" (links only), "social" (follows), or "both"
    """
    conn = connect(db_path)
    try:
        nodes = {}
        edges = []

        # Nodes: all targets
        targets = conn.execute(
            "SELECT id, platform, username, user_id FROM targets"
        ).fetchall()
        for t in targets:
            node_id = f"{t['platform']}:{t['user_id']}"
            nodes[node_id] = {
                "label": f"@{t['username']}",
                "platform": t["platform"],
                "username": t["username"],
            }

        # Edges: identity links
        if include_edges in ("identity", "both"):
            links = conn.execute(
                """SELECT a_platform, a_user_id, b_platform, b_user_id, confidence
                   FROM identity_links"""
            ).fetchall()
            for link in links:
                a = f"{link['a_platform']}:{link['a_user_id']}"
                b = f"{link['b_platform']}:{link['b_user_id']}"
                if a in nodes and b in nodes:
                    edges.append({
                        "source": a,
                        "target": b,
                        "label": "same_account",
                        "weight": link["confidence"] or 0.5,
                        "type": "identity",
                    })

        # Edges: follow graph
        if include_edges in ("social", "both"):
            follows = conn.execute(
                """SELECT f.user_id, f.platform, t.platform as target_platform, t.user_id as target_id
                   FROM follow_events f
                   JOIN targets t ON t.id = f.target_id
                   WHERE f.event = 'follow'"""
            ).fetchall()
            for follow in follows:
                # Only add if both nodes exist
                source = f"{follow['platform']}:{follow['user_id']}"
                target = f"{follow['target_platform']}:{follow['target_id']}"
                if source in nodes and target in nodes:
                    edges.append({
                        "source": source,
                        "target": target,
                        "label": "follows",
                        "weight": 1.0,
                        "type": "follow",
                    })
    finally:
        conn.close()

    # Write GEXF
    _write_gexf(output_path, nodes, edges)


def _write_gexf(path: Path, nodes: dict, edges: list) -> None:
    """Write GEXF XML file."""
    gexf = ET.Element("gexf")
    gexf.set("xmlns", "http://www.gexf.net/1.2draft")
    gexf.set("version", "1.2")

    graph = ET.SubElement(gexf, "graph")
    graph.set("mode", "static")
    graph.set("defaultedgetype", "directed")

    # Attributes
    attrs = ET.SubElement(graph, "attributes")
    attrs.set("class", "node")

    for attr_name in ["platform", "username"]:
        attr = ET.SubElement(attrs, "attribute")
        attr.set("id", attr_name)
        attr.set("title", attr_name)
        attr.set("type", "string")

    # Nodes
    nodes_elem = ET.SubElement(graph, "nodes")
    for node_id, node_data in nodes.items():
        node = ET.SubElement(nodes_elem, "node")
        node.set("id", node_id)
        node.set("label", node_data["label"])

        attvalues = ET.SubElement(node, "attvalues")

        for attr_name in ["platform", "username"]:
            attvalue = ET.SubElement(attvalues, "attvalue")
            attvalue.set("for", attr_name)
            attvalue.set("value", node_data.get(attr_name, ""))

    # Edges
    edges_elem = ET.SubElement(graph, "edges")
    for i, edge in enumerate(edges):
        edge_elem = ET.SubElement(edges_elem, "edge")
        edge_elem.set("id", str(i))
        edge_elem.set("source", edge["source"])
        edge_elem.set("target", edge["target"])
        edge_elem.set("label", edge["label"])
        edge_elem.set("weight", str(edge["weight"]))

        # Store type as attvalue for filtering
        attvalue = ET.SubElement(edge_elem, "attvalue")
        attvalue.set("for", "type")
        attvalue.set("value", edge["type"])

    # Write
    tree = ET.ElementTree(gexf)
    tree.write(str(path), encoding="utf-8", xml_declaration=True)
