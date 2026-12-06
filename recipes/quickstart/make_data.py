"""Write the quickstart's input file, ``inputs.nc``, beside ``config.toml``.

The file is committed, so that the quickstart can download it rather than
generate it: one cell, two years from 2020, every variable SPLASH reads, from
viresco's synthetic-data generator. Regenerating it is deterministic. Rerun this
when SPLASH's inputs change, and commit the result.
"""

from pathlib import Path

from catena import load_config

from viresco.testing.data_gen import generate_synthetic_data

CONFIG = Path(__file__).parent / "config.toml"


def write_inputs(config_path: Path = CONFIG) -> list[Path]:
    """Write every input file ``config_path`` reads, returning their paths."""
    config = load_config(config_path)
    generate_synthetic_data(config=config, grid=(1, 1), n_days=730, seed=42)
    return [Path(spec.path) for spec in config.input_specs.values()]


if __name__ == "__main__":
    for path in write_inputs():
        print(path)
