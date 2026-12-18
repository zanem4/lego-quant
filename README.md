# Lego-Quant

Lego-Quant is a modular quantitative research framework. A declarative JSON specification describes a hypothesis. A deterministic Python engine executes it. The goal is a higher up-front engineering cost in exchange for a much lower cost on the next experiment: assemble existing pieces instead of writing a new backtester.

It is research infrastructure for constructing, testing, evaluating, and falsifying hypotheses. It is not a library of trading strategies. A run that finishes is not evidence of profitability or statistical validity.

The project is in active development. What follows separates implemented behavior, work in progress, and planned work.

## Design

An experiment is a directed acyclic graph. Each node names its inputs. The engine validates the spec, resolves dependencies, orders the nodes, and calls each function with only its upstream results.

| Layer | Role |
| --- | --- |
| Data | Market series and column layout |
| Features | Reusable transforms |
| Signals | Sparse trade directions from features |
| Trading | Entries, stops, and targets |
| Simulation | Parameter grids, costs, and the portfolio loop |
| Evaluation | How a finished simulation is judged |

Validation is two steps. JSON Schema (Draft 2020-12) checks structure. Semantic checks then confirm that names resolve, referenced features exist, stop and target grids match the grouping method, and the declared experiment count is consistent.

Grids are pairwise or Cartesian. Data, features, signals, and entries are meant to be computed once and reused across those simulations.

Correctness, temporal causality, and research integrity come before speed. The composite-candle helper labels a higher-timeframe bar with its open time. That bar's OHLC is not known until the bar closes. Using the open timestamp as if the bar were complete is lookahead.

Hand-written JSON is the only interface that exists now. A Streamlit builder and LLM-assisted specification are planned. Both must emit the same spec and go through the same engine. Assistance stops at the spec. The model does not implement the financial math or control the simulation.

## What runs today

From the repository root:

```bash
python utils/run.py path/to/spec.json
```

`utils/run.py`:

1. Validates the spec against `schemas/`.
2. Runs semantic checks.
3. Creates `output/<signal>_<parameter-values>/`, copies the spec to `data.json`, and writes `dag.png`. If that folder already exists, a numeric suffix is appended.
4. Loads one bar parquet from `bar_data/` whose filename contains the first symbol.
5. Walks the DAG for the nodes that are implemented.

Bricks are imported by name. `features/<function>.py` must define a function of that name. `signals/<name>.py` works the same way. A new brick is a module plus a schema.

Implemented:

- Schema registry and semantic validation.
- DAG construction (`graphlib.TopologicalSorter`) and a Graphviz PNG with nodes grouped by role.
- Dispatch where each node receives only inbound dependencies.
- Features: `sma`, and `atr` with `sma`, `ema`, or `rma` smoothing. EMA and RMA are Numba functions.
- Signal: `crossing`. Crossover is `+1`, crossunder is `-1`, returned as sparse indices plus directions.
- Entries on `open`, `offset` bars after the signal. Direction comes from the signal bar.
- Stop and target units. `relative` samples a feature at the entry bar (for example ATR). `absolute` uses the `values` array as distances.
- Pairwise stacking of those stop and target values into `(stop, target)` rows.

`utils/composite_candle.py` can aggregate M1 bars. `utils/parquet_schema.py` prints parquet schemas. The runner does not call either one.

The walk also schedules nodes that are not implemented (`lifespan`, `financials`, Cartesian grouping). Reaching one of those raises or returns nothing. A spec can pass validation and still stop before any trades exist.

Dependencies are listed in `requirements.txt`: `numpy`, `pandas`, `pyarrow`, `numba`, `jsonschema`, `referencing`, and `graphviz`. The PNG also needs the Graphviz executable on `PATH`. Development has been on Python 3.13.

## Specification

A spec has four required objects: `data`, `features`, `trading`, and `sim_logic`. Unknown properties are rejected.

The column map below is abbreviated. A bar file must also map `volume` and `spread_close`, and typically the bid and ask columns. Schema symbols are `EUR_USD`, `GBP_USD`, `NZD_USD`, `AUD_USD`, and `XAU_USD`.

```json
{
  "data": {
    "filetype": "parquet",
    "type": "bar",
    "symbols": ["EUR_USD"],
    "timeframes": { "style": "independent", "values": [5, 15, 60, 240] },
    "column_name_map": { "time": 0, "open": 1, "high": 2, "low": 3, "close": 4 }
  },
  "features": {
    "fast_sma": { "function": "sma", "params": { "period": 13, "source": "close" } },
    "slow_sma": { "function": "sma", "params": { "period": 34, "source": "close" } },
    "normalizing_atr": {
      "function": "atr",
      "params": {
        "period": 13,
        "smoothing": "rma",
        "source": { "high": "high", "low": "low", "close": "close" }
      }
    }
  },
  "trading": {
    "signal": {
      "name": "crossing",
      "params": { "feature_1": "fast_sma", "feature_2": "slow_sma" }
    },
    "entries": {
      "type": "after_signal",
      "offset": 1,
      "signal_source": "crossing",
      "source": "open",
      "time_source": "time"
    },
    "stop_loss": {
      "type": "relative",
      "source": "normalizing_atr",
      "direction_source": "entry_indices",
      "relative_to": "entries",
      "values": [1.0, 2.0, 3.0]
    },
    "take_profit": {
      "type": "relative",
      "source": "normalizing_atr",
      "direction_source": "entry_indices",
      "relative_to": "entries",
      "values": [1.0, 2.0, 3.0]
    }
  },
  "sim_logic": {
    "lifespan": { "type": "fixed_bars", "values": [5, 10, 15] },
    "financials": {
      "starting_balance": 100000,
      "default_risk_pct": 1.0,
      "round_trip_commission": 5.0,
      "spread_column": "spread_close"
    },
    "stop_target_grouping": {
      "stop_source": "stop_loss",
      "target_source": "take_profit",
      "grouping_method": "pairwise"
    },
    "experiment_grouping": {
      "lifespan_source": "lifespan",
      "stop_target_source": "stop_target_grouping",
      "grouping_method": "cartesian"
    },
    "simultaneous_hits": "stop_first",
    "max_concurrent_trades": 10
  }
}
```

`values` is the grid. `pairwise` zips arrays of equal length. `cartesian` is the full product. With `timeframes.style` set to `independent`, validation multiplies the experiment count by the number of timeframes. That count is not yet used to launch runs.

## In progress

These are in the schema and on the DAG. They do not simulate a portfolio yet.

- Cartesian stop/target grouping, and experiment grouping of that grid with lifespan.
- Lifespan as an executed node (`fixed_bars` or `fixed_time`).
- Financials: starting balance, default risk percent, round-trip commission, spread column.
- `simultaneous_hits` (`stop_first` or `lifespan_first`) and `max_concurrent_trades`.
- Resampling to the spec's timeframes inside the runner.
- Tick parquet loading and CSV loading. The loader that runs today reads a single bar file.
- Chronological portfolio simulation: transaction costs, position size, concurrent positions, capital exposure, and account equity.

## Planned

- Evaluation of finished simulations.
- A Streamlit interface that writes the same JSON the engine already consumes.
- LLM-assisted hypothesis and spec authoring, still validated and executed only by this engine.
- Computing shared upstream nodes once per spec, then reusing them across the enumerated simulations.

## Layout

```
schemas/     JSON Schema for the spec
features/    feature functions
signals/     signal functions
utils/       validation, DAG, data load, runner
bar_data/    local bar parquets
output/      one folder per run (data.json, dag.png)
```
