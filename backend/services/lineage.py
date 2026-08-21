import re

from models.schemas import CodeLanguage, LineageEdge, LineageGraph, LineageNode, ReviewFile


def build_lineage_graph(
    files: list[ReviewFile],
    languages: dict[str, CodeLanguage],
) -> LineageGraph:
    nodes: dict[str, LineageNode] = {}
    edges: list[LineageEdge] = []

    for file in files:
        language = languages.get(file.path, CodeLanguage.UNKNOWN)
        file_node_id = f"file:{file.path}"
        nodes[file_node_id] = LineageNode(
            id=file_node_id,
            label=file.path,
            node_type=language.value,
        )

        if language == CodeLanguage.DBT:
            edges.extend(_extract_dbt_dependencies(file, nodes))
        elif language == CodeLanguage.PYTHON:
            edges.extend(_extract_python_dependencies(file, nodes))
        elif language in {CodeLanguage.SQL, CodeLanguage.SNOWFLAKE}:
            edges.extend(_extract_sql_dependencies(file, nodes))

        edges.extend(_extract_dynamic_sql(file, nodes))
        edges.extend(_extract_external_files(file, nodes))
        edges.extend(_extract_scheduler_refs(file, nodes))

    impact_score = min(10.0, len(nodes) * 0.5 + len(edges) * 0.3)
    return LineageGraph(
        nodes=list(nodes.values()),
        edges=edges,
        runtime_impact_score=round(impact_score, 2),
    )


def _extract_dbt_dependencies(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    for match in re.finditer(r"ref\(['\"]([^'\"]+)['\"]\)", file.content):
        target = match.group(1)
        target_id = f"dbt:{target}"
        nodes[target_id] = LineageNode(id=target_id, label=target, node_type="dbt_model")
        edges.append(
            LineageEdge(source=f"file:{file.path}", target=target_id, edge_type="dbt_ref")
        )

    for match in re.finditer(r"source\(['\"]([^'\"]+)['\"],\s*['\"]([^'\"]+)['\"]\)", file.content):
        source_name = f"{match.group(1)}.{match.group(2)}"
        source_id = f"source:{source_name}"
        nodes[source_id] = LineageNode(id=source_id, label=source_name, node_type="dbt_source")
        edges.append(
            LineageEdge(source=source_id, target=f"file:{file.path}", edge_type="dbt_source")
        )

    return edges


def _extract_python_dependencies(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    for match in re.finditer(r"(?:read_csv|read_json|open)\(['\"]([^'\"]+)['\"]\)", file.content):
        external_id = f"file_external:{match.group(1)}"
        nodes[external_id] = LineageNode(
            id=external_id,
            label=match.group(1),
            node_type="external_file",
        )
        edges.append(
            LineageEdge(source=external_id, target=f"file:{file.path}", edge_type="external_file")
        )

    for match in re.finditer(r"(?:requests\.(?:get|post)|httpx\.(?:get|post))\(['\"]([^'\"]+)['\"]\)", file.content):
        api_id = f"api:{match.group(1)}"
        nodes[api_id] = LineageNode(id=api_id, label=match.group(1), node_type="api")
        edges.append(
            LineageEdge(source=f"file:{file.path}", target=api_id, edge_type="api_call")
        )

    return edges


def _extract_sql_dependencies(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    table_pattern = re.compile(
        r"(?i)(?:from|join|into|update)\s+([a-zA-Z0-9_.$\"]+)",
        re.MULTILINE,
    )
    for match in table_pattern.finditer(file.content):
        table = match.group(1).strip('"')
        table_id = f"table:{table.lower()}"
        nodes[table_id] = LineageNode(id=table_id, label=table, node_type="table")
        edges.append(
            LineageEdge(source=table_id, target=f"file:{file.path}", edge_type="data_flow")
        )
    return edges


def _extract_dynamic_sql(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    if re.search(r"f['\"].*(?:select|insert|update|delete)", file.content, re.IGNORECASE):
        dynamic_id = f"dynamic:{file.path}"
        nodes[dynamic_id] = LineageNode(
            id=dynamic_id,
            label=f"Dynamic SQL in {file.path}",
            node_type="dynamic_sql",
        )
        edges.append(
            LineageEdge(source=f"file:{file.path}", target=dynamic_id, edge_type="dynamic_sql")
        )
    return edges


def _extract_external_files(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    for match in re.finditer(r"['\"]([^'\"]+\.(?:csv|json|yaml|yml|parquet))['\"]", file.content, re.IGNORECASE):
        external_id = f"external:{match.group(1)}"
        nodes[external_id] = LineageNode(
            id=external_id,
            label=match.group(1),
            node_type="external_file",
        )
        edges.append(
            LineageEdge(source=external_id, target=f"file:{file.path}", edge_type="external_file")
        )
    return edges


def _extract_scheduler_refs(file: ReviewFile, nodes: dict[str, LineageNode]) -> list[LineageEdge]:
    edges: list[LineageEdge] = []
    for keyword in ("airflow", "cron", "schedule_interval", "dag"):
        if keyword in file.content.lower():
            scheduler_id = f"scheduler:{file.path}"
            nodes[scheduler_id] = LineageNode(
                id=scheduler_id,
                label=f"Scheduler dependency for {file.path}",
                node_type="scheduler",
            )
            edges.append(
                LineageEdge(source=scheduler_id, target=f"file:{file.path}", edge_type="scheduler")
            )
            break
    return edges
