# directed acyclic graph generator

# imports
from graphlib import TopologicalSorter
from pathlib import Path

from graphviz import Digraph #pyright: ignore


def _preds(src) -> list[str]:
    # normalize source shapes into hashable predecessor node names
    if isinstance(src, str):
        return [src]
    if isinstance(src, list):
        return src  # e.g. SMA: ["close"]
    if isinstance(src, dict):
        return list(src.values())  # e.g. ATR: {"high": "high", ...}
    raise TypeError(f"unsupported source type: {type(src)}")


def generate_dag(data: dict, out_path: str | None = None) -> list:
    # TopologicalSorter: add(node, *predecessors) means node depends on preds
    ts = TopologicalSorter()
    # collect (pred -> node) edges for both ordering and the visual
    edges: list[tuple[str, str]] = []
    # role -> node names for Graphviz cluster boxes
    groups: dict[str, set[str]] = {
        "data": set(),
        "features": set(),
        "signal": set(),
        "trading": set(),
        "financials": set(),
    }

    # features: each feature depends on its params.source (str | list | dict)
    # keys are feature names (object map, not array)
    for name, f in data["features"].items():
        preds = _preds(f["params"]["source"])
        ts.add(name, *preds)
        groups["features"].add(name)
        for p in preds:
            edges.append((p, name))
            groups["data"].add(p)  # OHLC / column sources land in data cluster

    # signal depends on feature_1 / feature_2
    sig = data["signal"]
    f1, f2 = sig["params"]["feature_1"], sig["params"]["feature_2"]
    ts.add(sig["name"], f1, f2)
    groups["signal"].add(sig["name"])
    edges.append((f1, sig["name"]))
    edges.append((f2, sig["name"]))

    # trading legs that reference a feature source
    for leg in ("stop_loss", "take_profit"):
        t = data["trading"][leg]
        groups["trading"].add(leg)

        if t["type"] == "atr_multiplier":
            ts.add(leg, t["source"])
            edges.append((t["source"], leg))
        else:
            ts.add(leg)

    # financials depend on spread column
    fin = data["trading"]["financials"]
    ts.add("financials", fin["spread_column"])
    groups["trading"].add("financials")
    groups["data"].add(fin["spread_column"])
    edges.append((fin["spread_column"], "financials"))

    # columns only: drop names that belong to a later pipeline role
    non_data = groups["features"] | groups["signal"] | groups["trading"] | groups["financials"]
    groups["data"] -= non_data

    # static_order() yields a valid linear execution order
    order = list(ts.static_order())

    # optional PNG with Graphviz cluster boxes per role
    if out_path is not None:
        _render_dag(edges, groups, out_path)

    return {
        "order": order,
        "groups": groups,
        "edges": edges,
    }


def _render_dag(
    edges: list[tuple[str, str]],
    groups: dict[str, set[str]],
    out_path: str,
) -> None:
    path = Path(out_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    g = Digraph("pipeline", format="png")
    g.attr(
        rankdir="LR", 
        splines="ortho", 
        bgcolor="white",
        fontname="Arial",
        fontsize="10",
        nodesep="0.3",
        ranksep="1.2",
        pad="0.4",
        dpi="250"
    )
    g.attr(
        "node", 
        shape="box", 
        style="rounded,filled", 
        fillcolor="#cfe8ff", 
        fontsize="10",
        fontname="Arial",
    )
    g.attr(
        "edge", 
        color="#555555",
        fontname="Arial",
        fontsize="10",
    )

    # one cluster box per non-empty role group
    for role, nodes in groups.items():
        if not nodes:
            continue
        with g.subgraph(name=f"cluster_{role}") as c:
            c.attr(label=role, style="rounded", color="#888888", fontsize="12")
            for n in sorted(nodes):
                c.node(n)

    # dependency edges: pred -> dependent
    for pred, node in edges:
        g.edge(pred, node)

    # render writes stem.png; strip suffix so path matches out_path
    g.render(filename=path.with_suffix("").as_posix(), cleanup=True)
