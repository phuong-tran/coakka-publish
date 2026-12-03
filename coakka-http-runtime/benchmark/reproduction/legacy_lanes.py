"""Describe the framework lanes carried forward from the prior HTTP campaigns."""

import argparse
import json
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlparse

from release_controls import sha, write_json
from release_lanes import files
from run import require


def framework(argv, observed=None, *, extra=None, warmup=5, shutdown=True,
              env=None, exit_codes=None):
    return {
        "argv": [str(arg) for arg in argv],
        "exe_sha256": sha(argv[0]),
        "native": {},
        "required_loaded_files": observed or {},
        "file_inputs": extra or {},
        "warmup_seconds": warmup,
        "expected_startup": [],
        "shutdown_marker": "benchmark-shutdown=pass" if shutdown else None,
        "env": env or {},
        "exit_codes": exit_codes or [0],
    }


def js_lanes(stage, node, bun):
    source = stage / "server.mjs"
    result = {}
    for engine, names in (("node", ("express", "fastify")), ("bun", ("elysia", "hono"))):
        executable = node if engine == "node" else bun
        for name in names:
            loaded = files(source)
            resolver = ["--input-type=module", "-e"] if engine == "node" else ["--eval"]
            code = f"console.log(import.meta.resolve({json.dumps(name)}))"
            location = subprocess.check_output([executable, *resolver, code], cwd=stage, text=True).strip()
            url = urlparse(location)
            require(url.scheme == "file", f"framework {name} did not resolve to a file")
            path = Path(unquote(url.path)).resolve(strict=True)
            require(path.is_relative_to(stage / "node_modules"), f"framework {name} escaped its package tree")
            loaded.update(files(path))
            result[f"{engine}-{name}"] = framework(
                [executable, source, name, "{port}"],
                loaded,
                extra=files(stage / "package-lock.json"),
            )
    direct = stage / "bun-direct.mjs"
    result["bun-direct"] = framework([bun, direct, "{port}"], files(direct))
    return result


def python_lanes(stage):
    python = stage / "venv/bin/python"
    site, = (stage / "venv/lib").glob("python*/site-packages")
    return {
        f"python-{name}": framework(
            [python, "-B", "-u", "-m", "uvicorn", f"server:{name}_app", "--app-dir",
             stage, "--host", "127.0.0.1", "--port", "{port}", "--workers", "2",
             "--loop", "uvloop", "--http", "httptools", "--no-access-log"],
            files(stage / "server.py", site / name / "__init__.py", site / "uvicorn/__init__.py"),
            shutdown=False,
            exit_codes=[0, 143],
        )
        for name in ("fastapi", "starlette")
    }


def jvm_lanes(stage, java):
    java_classes = stage / "classes/java/main"
    kotlin_classes = stage / "classes/kotlin/main"
    temp = stage / "runtime"
    temp.mkdir(exist_ok=True)
    configuration = (
        ("kotlin-jetty", "jetty", "JettyServer", "org.eclipse.jetty.server.Server", "jetty-server-12.1.13.jar"),
        ("kotlin-undertow", "undertow", "UndertowServerKt", "io.undertow.Undertow", "undertow-core-2.3.26.Final.jar"),
        ("kotlin-vertx", "vertx", "VertxServerKt", "io.vertx.ext.web.Router", "vertx-web-4.5.34.jar"),
        ("kotlin-webflux", "webflux", "WebfluxServerKt", "org.springframework.web.reactive.DispatcherHandler", "spring-webflux-6.2.19.jar"),
        ("kotlin-mvc-tomcat", "mvc", "MvcServerKt", "org.springframework.web.servlet.DispatcherServlet", "spring-webmvc-6.2.19.jar"),
        ("jvm-tomcat-direct", "tomcat", "TomcatServletServer", "org.apache.catalina.startup.Tomcat", "tomcat-embed-core-10.1.50.jar"),
    )
    lanes = {}
    for name, lane, server, framework_class, jar in configuration:
        deps = stage / "deps" / lane
        application = kotlin_classes if server.endswith("Kt") else java_classes
        classpath = f"{java_classes}:{kotlin_classes}:{deps}/*"
        lanes[name] = framework(
            [java, "-XX:ActiveProcessorCount=2", f"-Djava.io.tmpdir={temp}", "-cp", classpath,
             "benchmark.frameworks.Launch", f"benchmark.frameworks.{server}", framework_class, "{port}"],
            files(application / "benchmark/frameworks" / f"{server}.class", deps / jar),
            extra=files(*sorted(deps.glob("*.jar"))),
            warmup=30,
            exit_codes=[0, 143],
        )
    return lanes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path)
    parser.add_argument("group", choices=("go", "js", "python", "jvm"))
    parser.add_argument("engine", nargs="*", type=Path)
    args = parser.parse_args()
    stage = args.stage.resolve(strict=True)
    if args.group == "go":
        lanes = {
            f"go-{name}": framework([stage / f"{name}-server", name, "{port}"],
                                    env={"GOMAXPROCS": "2"})
            for name in ("chi", "gin")
        }
    elif args.group == "js":
        lanes = js_lanes(stage, *args.engine)
    elif args.group == "python":
        lanes = python_lanes(stage)
    else:
        lanes = jvm_lanes(stage, *args.engine)
    write_json(stage / "lanes.json", lanes)


if __name__ == "__main__":
    main()
