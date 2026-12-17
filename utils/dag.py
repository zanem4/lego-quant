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
        "sim_logic": set(),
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
    sig = data["trading"]["signal"]
    f1, f2 = sig["params"]["feature_1"], sig["params"]["feature_2"]
    ts.add(sig["name"], f1, f2)
    groups["signal"].add(sig["name"])
    edges.append((f1, sig["name"]))
    edges.append((f2, sig["name"]))

    # entries ← signal series + price column (e.g. open)
    e = data["trading"]["entries"]
    ts.add("entries", e["signal_source"], e["source"], e["time_source"])
    groups["trading"].add("entries")
    groups["data"].add(e["source"])
    groups["data"].add(e["time_source"])
    edges.append((e["signal_source"], "entries"))
    edges.append((e["source"], "entries"))
    edges.append((e["time_source"], "entries"))

    # stop/take ← relative_to (entries) + optional source feature (e.g. ATR)
    for leg in ("stop_loss", "take_profit"):
        t = data["trading"][leg]
        groups["trading"].add(leg)
        preds: list[str] = [t["relative_to"]]
        # wire source whenever present (relative/absolute ATR, not "none")
        if t.get("source") and t["source"] != "none":
            preds.append(t["source"])
        ts.add(leg, *preds)
        for p in preds:
            edges.append((p, leg))

    # lifespan: config node (no feature preds)
    ts.add("lifespan")
    groups["sim_logic"].add("lifespan")

    # stop_target_grouping ← stop_source + target_source (trading legs)
    stg = data["sim_logic"]["stop_target_grouping"]
    ts.add("stop_target_grouping", stg["stop_source"], stg["target_source"])
    groups["sim_logic"].add("stop_target_grouping")
    edges.append((stg["stop_source"], "stop_target_grouping"))
    edges.append((stg["target_source"], "stop_target_grouping"))

    # experiment_grouping ← lifespan + stop_target grid (signal via entries→stops)
    eg = data["sim_logic"]["experiment_grouping"]
    ts.add("experiment_grouping", eg["lifespan_source"], eg["stop_target_source"])
    groups["sim_logic"].add("experiment_grouping")
    edges.append((eg["lifespan_source"], "experiment_grouping"))
    edges.append((eg["stop_target_source"], "experiment_grouping"))

    # financials depend on spread column
    fin = data["sim_logic"]["financials"]
    ts.add("financials", fin["spread_column"])
    groups["sim_logic"].add("financials")
    groups["data"].add(fin["spread_column"])
    edges.append((fin["spread_column"], "financials"))

    # columns only: drop names that belong to a later pipeline role
    non_data = (
        groups["features"]
        | groups["signal"]
        | groups["trading"]
        | groups["sim_logic"]
    )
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

    # nest signal inside trading to match JSON: trading.signal
    nest_inside = {"signal": "trading"}

    for role, nodes in groups.items():
        if not nodes:
            continue
        # skip roles that render as a sub-bubble of another cluster
        if role in nest_inside:
            continue

        with g.subgraph(name=f"cluster_{role}") as c:
            c.attr(label=role, style="rounded", color="#888888", fontsize="12")
            for n in sorted(nodes):
                c.node(n)

            # draw nested sub-bubbles (e.g. signal ⊂ trading)
            for child, parent in nest_inside.items():
                if parent != role or not groups.get(child):
                    continue
                with c.subgraph(name=f"cluster_{child}") as sub:
                    sub.attr(
                        label=child,
                        style="rounded",
                        color="#888888",
                        fontsize="11",
                    )
                    for n in sorted(groups[child]):
                        sub.node(n)

    # dependency edges: pred -> dependent
    for pred, node in edges:
        g.edge(pred, node)

    # render writes stem.png; strip suffix so path matches out_path
    g.render(filename=path.with_suffix("").as_posix(), cleanup=True)
