# CoAkka on PyPI

[CoAkka Portal](https://coakka.io)

For new CoAkka Runtime Python projects, install `coakka-runtime-python==3.3.1`.
Existing applications can upgrade in place with `coakka-v2-connector==3.3.1`.
Both names use the `coakka_v2_connector` import.
[Upgrade and migration guide](../../docs/coakka-runtime/releases/2026-12-02-pypi-python-runtime-3.3.1.md#install-or-upgrade) ·
[Python transport configuration](../../docs/coakka-runtime/reference/python-configuration.md)

For Runtime and HTTP Runtime, use GIL-enabled CPython 3.11 or later. The first-run guides show how to create a virtual environment and run the sample.

<!-- package-catalog -->

### CoAkka Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Python | [`python -m pip install coakka-runtime-python==3.3.1`](https://pypi.org/project/coakka-runtime-python/3.3.1/) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/python/registry-basic) |
| Python (existing install name) | [`python -m pip install coakka-v2-connector==3.3.1`](https://pypi.org/project/coakka-v2-connector/3.3.1/) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/python/registry-basic) |

### CoAkka HTTP Runtime

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Python | [`python -m pip install coakka-http-runtime-python==2.3.1`](https://pypi.org/project/coakka-http-runtime-python/2.3.1/) | [Run the sample](https://github.com/phuong-tran/coakka-samples/blob/main/coakka-http-runtime/protocol-listeners/README.md#python) |

### CoAkka Logger

| Host | Install or dependency coordinate | First run |
| --- | --- | --- |
| Python | [`python -m pip install coakka-logger==1.2.2`](https://pypi.org/project/coakka-logger/1.2.2/) | [Run the sample](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-logger/python/basic) |

<!-- /package-catalog -->

[Current packages across all channels](../../docs/common/current-packages.md)
 · [Runtime release and platform evidence](../../docs/coakka-runtime/releases/2026-12-02-pypi-python-runtime-3.3.1.md)
 · [Machine-readable package record](current.json)

For earlier versions and migration instructions, use the
[Runtime changelog](../../docs/coakka-runtime/CHANGELOG.md).
