---
title: Installation
icon: lucide/download
---

# Installation

- Python 3.13 or later.
- viresco is not on PyPI; install it from GitHub:

    ```sh
    uv add git+https://github.com/SatTerC/viresco
    ```

- That installs `main`. Pin a release by appending its tag: `git+https://github.com/SatTerC/viresco@v0.8.0`.
- It brings in catena, whose `catena` command runs every pipeline; viresco has no command of its own.
- `catena graph` also needs the Graphviz binaries: `sudo apt install graphviz`, or `brew install graphviz`.

Check it worked:

```sh
catena --version
python -c "import viresco; print(viresco.__version__)"
```

Working on viresco itself? See [Development setup](../contributing/setup.md).
