#!/usr/bin/env bash

set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
default_scanner="${repo_root}/scripts/scan-public-surface.sh"

fail() {
  echo "[verify-public-surface] $*" >&2
  exit 1
}

require_file() {
  local path="$1"
  if [[ ! -f "${repo_root}/${path}" ]]; then
    fail "missing required file: ${path}"
  fi
}

verify_artifact_license() {
  local license="${repo_root}/LICENSE.md"
  local required

  for required in \
    "# CoAkka Public Artifact License 1.1" \
    "including Artifacts first published before the effective" \
    "use every capability included in an Artifact" \
    "commercial workloads" \
    "SaaS, hosted application, or customer-facing service" \
    "Managed CoAkka Service" \
    "## No Runtime Activation Gate"; do
    grep -Fq "${required}" "${license}" ||
      fail "LICENSE.md is missing required production-use grant: ${required}"
  done

  if grep -Fq -- "- running CoAkka artifacts in production systems" "${license}"; then
    fail "LICENSE.md still reserves ordinary production use"
  fi
}

verify_public_document_links() {
  local leaked_links

  leaked_links="$(
    git -C "${repo_root}" grep -n -F \
      'https://github.com/phuong-tran/coakkaJVMConnector' -- '*.md' || true
  )"
  if [[ -n "${leaked_links}" ]]; then
    printf '%s\n' "${leaked_links}" >&2
    fail "public documentation links to the non-public connector source repository"
  fi
}

verify_sha256_file() {
  local dir="$1"
  local sums="${repo_root}/${dir}/SHA256SUMS"
  if [[ ! -f "${sums}" ]]; then
    echo "[verify-public-surface] missing checksum file: ${dir}/SHA256SUMS" >&2
    exit 1
  fi
  (cd "${repo_root}/${dir}" && shasum -a 256 -c SHA256SUMS >/dev/null)
}

file_digest() {
  local algorithm="$1"
  local path="$2"
  case "${algorithm}" in
    sha256)
      shasum -a 256 "${path}" | awk '{print $1}'
      ;;
    sha1)
      shasum -a 1 "${path}" | awk '{print $1}'
      ;;
    md5)
      if command -v md5sum >/dev/null 2>&1; then
        md5sum "${path}" | awk '{print $1}'
      elif command -v md5 >/dev/null 2>&1; then
        md5 -q "${path}"
      else
        fail "md5sum or md5 is required for Maven md5 sidecars"
      fi
      ;;
    *)
      fail "unsupported digest algorithm: ${algorithm}"
      ;;
  esac
}

verify_digest_sidecar() {
  local algorithm="$1"
  local file="$2"
  local sidecar="${file}.${algorithm}"
  local expected actual
  [[ -f "${sidecar}" ]] || return 0
  expected="$(awk '{print $1}' "${sidecar}")"
  actual="$(file_digest "${algorithm}" "${file}")"
  if [[ "${actual}" != "${expected}" ]]; then
    fail "${algorithm} mismatch for ${file#"${repo_root}"/}"
  fi
}

verify_maven_sidecars() {
  local file
  while IFS= read -r -d '' file; do
    case "${file}" in
      *.md5|*.sha1|*.sha256) continue ;;
    esac
    verify_digest_sidecar sha256 "${file}"
    verify_digest_sidecar sha1 "${file}"
    verify_digest_sidecar md5 "${file}"
  done < <(find "${repo_root}/maven" -type f -print0)
}

public_manifest_path_for_label() {
  local label_to_find="$1"
  local manifest="${repo_root}/artifacts/public-artifacts.tsv"
  local matches=()
  local status label relative_path expected_sha extra

  while IFS=$'\t' read -r status label relative_path expected_sha extra || [[ -n "${status:-}" ]]; do
    [[ -z "${status:-}" || "${status}" == \#* ]] && continue
    if [[ "${status}" == "public" && "${label}" == "${label_to_find}" ]]; then
      matches+=("${relative_path}")
    fi
  done <"${manifest}"

  if [[ "${#matches[@]}" -ne 1 ]]; then
    fail "expected exactly one public manifest row for ${label_to_find}, found ${#matches[@]}"
  fi
  printf '%s\n' "${matches[0]}"
}

verify_current_runtime_native_matrix() {
  python3 - "${repo_root}" <<'PY'
import hashlib
import json
import os
import sys
import tarfile

repo_root, = sys.argv[1:]
supported = [
    "linux-aarch64",
    "linux-x86_64",
    "macos-aarch64",
    "windows-aarch64",
    "windows-x86_64",
]

def fail(message: str) -> None:
    print(f"[verify-public-surface] {message}", file=sys.stderr)
    raise SystemExit(1)

with open(os.path.join(repo_root, "coakka-runtime/native/current.json"), encoding="utf-8") as handle:
    current = json.load(handle)
version = current["version"]
release = current["release"]
archive_name = current["archive"]
if (not release.startswith(version + "+") or "/" in release or "\\" in release
        or archive_name != f"coakka-runtime-native-v2-{version}.tar.gz"):
    fail("unsafe or inconsistent current Native SDK coordinate")
release_dir = os.path.join("coakka-runtime/native/releases", release)
artifact_rel = os.path.join(release_dir, archive_name)
manifest_rel = os.path.join(release_dir, "manifest.json")
with open(os.path.join(repo_root, manifest_rel), encoding="utf-8") as handle:
    manifest = json.load(handle)
if any(manifest.get(key) != current[key] for key in ("version", "release", "archive", "sha256")):
    fail("current Native SDK coordinate differs from the release manifest")

platforms = manifest.get("platforms")
if not isinstance(platforms, list) or not platforms:
    fail("current runtime native manifest requires a non-empty platform matrix")
if platforms != [platform for platform in supported if platform in platforms]:
    fail("current runtime native manifest platform matrix is unsupported or non-canonical")
if os.path.basename(artifact_rel) != manifest.get("archive"):
    fail("current runtime native manifest archive does not match the public artifact row")

package_root = f"{manifest['name']}-{manifest['version']}/native/"
expected_paths = set()
for platform in platforms:
    if platform.startswith("linux-"):
        library = "libcoakka_runtime_v2.so"
    elif platform.startswith("macos-"):
        library = "libcoakka_runtime_v2.dylib"
    else:
        library = "libcoakka_runtime_v2.dll"
    expected_paths.add(f"{package_root}{platform}/{library}")

archive_path = os.path.join(repo_root, artifact_rel)
with open(archive_path, "rb") as source:
    if hashlib.file_digest(source, "sha256").hexdigest() != manifest.get("sha256"):
        fail("current native SDK archive SHA-256 differs from its manifest")
with tarfile.open(archive_path, "r:gz") as archive:
    libraries = [member.name for member in archive if member.isfile() and member.name.startswith(package_root)]
if len(libraries) != len(expected_paths) or set(libraries) != expected_paths:
    fail("current native SDK archive does not contain the declared native matrix")
PY
}

maven_metadata_latest() {
  local metadata="$1"
  sed -n 's:.*<latest>\(.*\)</latest>.*:\1:p' "${repo_root}/${metadata}" |
    sed -n '1p'
}

jar_manifest_attribute() {
  local jar_path="$1"
  local attribute="$2"
  unzip -p "${jar_path}" META-INF/MANIFEST.MF |
    awk -F': ' -v attribute="${attribute}" '
      $1 == attribute {
        gsub(/\r$/, "", $2)
        print $2
        exit
      }
    '
}

pom_runtime_jvm_dependency_version() {
  local pom_path="$1"
  python3 - "${pom_path}" <<'PY'
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()

def local_name(tag):
    return tag.rsplit("}", 1)[-1]

versions = []
for dependency in root.iter():
    if local_name(dependency.tag) != "dependency":
        continue
    values = {
        local_name(child.tag): (child.text or "").strip()
        for child in dependency
    }
    coordinate = (values.get("groupId"), values.get("artifactId"))
    if coordinate in {
        ("coakka.v2", "coakka-jvm-native-runtime-v2"),
        ("io.github.phuong-tran.coakka", "runtime"),
    }:
        versions.append(values.get("version", ""))

if len(versions) == 1 and versions[0]:
    print(versions[0])
PY
}

verify_framework_adapter_runtime_dependency() {
  local label="$1"
  local expected_runtime_version="$2"
  local relative_path jar_path pom_path manifest_version pom_version

  relative_path="$(public_manifest_path_for_label "${label}")"
  jar_path="${repo_root}/${relative_path}"
  pom_path="${jar_path%.jar}.pom"
  [[ -f "${jar_path}" ]] || fail "${label} jar is missing: ${relative_path}"
  [[ -f "${pom_path}" ]] || fail "${label} pom is missing: ${pom_path#"${repo_root}"/}"

  manifest_version="$(jar_manifest_attribute "${jar_path}" "Coakka-Runtime-Jvm-Dependency")"
  if [[ "${manifest_version}" != "${expected_runtime_version}" ]]; then
    fail "${relative_path} declares Coakka-Runtime-Jvm-Dependency=${manifest_version}; expected ${expected_runtime_version}"
  fi

  pom_version="$(pom_runtime_jvm_dependency_version "${pom_path}")"
  if [[ "${pom_version}" != "${expected_runtime_version}" ]]; then
    fail "${pom_path#"${repo_root}"/} depends on runtime JVM ${pom_version}; expected ${expected_runtime_version}"
  fi
}

verify_framework_adapter_dependencies() {
  local runtime_jvm_relative runtime_jvm_latest
  runtime_jvm_relative="$(public_manifest_path_for_label "runtime JVM jar")"
  require_file "${runtime_jvm_relative}"
  runtime_jvm_latest="$(
    jar_manifest_attribute \
      "${repo_root}/${runtime_jvm_relative}" \
      "Coakka-V2-Jvm-Version"
  )"
  [[ -n "${runtime_jvm_latest}" ]] || fail "could not read current runtime JVM version"

  verify_framework_adapter_runtime_dependency "Spring Boot starter Maven jar" "${runtime_jvm_latest}"
  verify_framework_adapter_runtime_dependency "Quarkus extension Maven jar" "${runtime_jvm_latest}"
}

verify_public_artifact_manifest() {
  local manifest="${repo_root}/artifacts/public-artifacts.tsv"
  local line_no=0
  local public_rows=0
  local seen_paths=$'\n'
  local seen_labels=$'\n'
  local status label relative_path expected_sha extra actual_sha
  local addon_release_manifest addon_release_archive
  local sample_release_manifest sample_release_archive

  while IFS=$'\t' read -r status label relative_path expected_sha extra || [[ -n "${status:-}" ]]; do
    line_no=$((line_no + 1))
    [[ -z "${status:-}" || "${status}" == \#* ]] && continue

    if [[ -n "${extra:-}" || -z "${label:-}" || -z "${relative_path:-}" || -z "${expected_sha:-}" ]]; then
      fail "invalid artifacts/public-artifacts.tsv row ${line_no}"
    fi
    if [[ "${status}" != "public" ]]; then
      fail "unsupported artifact status '${status}' in artifacts/public-artifacts.tsv row ${line_no}"
    fi
    if [[ "${relative_path}" == /* || "${relative_path}" == *".."* ]]; then
      fail "unsafe artifact path in manifest row ${line_no}: ${relative_path}"
    fi
    case "${relative_path}" in
      runtime-addons/*/native/releases/*/*|coakka-runtime/addons/*/native/releases/*/*)
        addon_release_manifest="${repo_root}/$(dirname "${relative_path}")/manifest.json"
        if [[ ! -f "${addon_release_manifest}" ]]; then
          fail "runtime addon artifact has no release manifest: ${relative_path}"
        fi
        addon_release_archive="$(python3 - "${addon_release_manifest}" <<'PY'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as handle:
    print(json.load(handle).get("archive", ""))
PY
)"
        if [[ "$(basename "${relative_path}")" != "${addon_release_archive}" ]]; then
          fail "runtime addon public row does not name its manifest archive: ${relative_path}"
        fi
        ;;
      samples/runtime/native/*/releases/*/*|coakka-runtime/demos/*/releases/*/*)
        sample_release_manifest="${repo_root}/$(dirname "${relative_path}")/manifest.json"
        if [[ ! -f "${sample_release_manifest}" ]]; then
          fail "native sample artifact has no release manifest: ${relative_path}"
        fi
        sample_release_archive="$(python3 - "${sample_release_manifest}" "$(basename "${relative_path}")" <<'PY'
import json
import sys

manifest_path, archive_name = sys.argv[1:]
with open(manifest_path, "r", encoding="utf-8") as handle:
    manifest = json.load(handle)

if isinstance(manifest, list) and "/native/rpi-camera/releases/" in manifest_path:
    artifacts, archive_field = manifest, "archive"
elif isinstance(manifest, dict):
    artifacts, archive_field = manifest.get("artifacts", []), "name"
else:
    raise SystemExit(f"Unsupported native sample manifest: {manifest_path}")
if not isinstance(artifacts, list) or not all(isinstance(item, dict) for item in artifacts):
    raise SystemExit(f"Invalid native sample manifest entries: {manifest_path}")
matches = [item for item in artifacts if item.get(archive_field) == archive_name]
print(archive_name if len(matches) == 1 else "")
PY
)"
        if [[ -z "${sample_release_archive}" ]]; then
          fail "native sample public row is not declared exactly once in its release manifest: ${relative_path}"
        fi
        ;;
      logger/*/releases/*|coakka-logger/*/releases/*|runtime/*/releases/*|coakka-runtime/*/releases/*|coakka-runtime/tools/*/releases/*|runtime-inspect/*/releases/*|cli/releases/*|demo/coakka-client/releases/*|coakka-tools/*/releases/*|maven/coakka/*/*/*/*.jar|maven/io/github/phuong-tran/coakka/*/*/*.jar)
        ;;
      *)
        fail "artifact path is outside the current public manifest surface in row ${line_no}: ${relative_path}"
        ;;
    esac
    if [[ "${seen_paths}" == *$'\n'"${relative_path}"$'\n'* ]]; then
      fail "duplicate artifact path in manifest row ${line_no}: ${relative_path}"
    fi
    if [[ "${seen_labels}" == *$'\n'"${label}"$'\n'* ]]; then
      fail "duplicate artifact label in manifest row ${line_no}: ${label}"
    fi
    if [[ ! "${expected_sha}" =~ ^[0-9a-f]{64}$ ]]; then
      fail "invalid sha256 in artifacts/public-artifacts.tsv row ${line_no}"
    fi
    if [[ ! -f "${repo_root}/${relative_path}" ]]; then
      fail "manifest artifact is missing: ${relative_path}"
    fi

    actual_sha="$(file_digest sha256 "${repo_root}/${relative_path}")"
    if [[ "${actual_sha}" != "${expected_sha}" ]]; then
      fail "manifest sha256 mismatch for ${relative_path}"
    fi
    seen_paths+="${relative_path}"$'\n'
    seen_labels+="${label}"$'\n'
    public_rows=$((public_rows + 1))
  done <"${manifest}"

  if [[ "${public_rows}" -eq 0 ]]; then
    fail "artifacts/public-artifacts.tsv has no public artifact rows"
  fi
}

verify_no_public_core_markers_in_tree() {
  local root="$1"
  local label="$2"
  local forbidden_re='koffi|protobuf|libuv|(^|[^[:alnum:]_])caf([^[:alnum:]_]|$)|runtime-ffi|proto/|[.]proto'
  local matches

  matches="$(
    grep -RInIE \
      --exclude='*.dll' \
      --exclude='*.dylib' \
      --exclude='*.so' \
      --exclude='*.a' \
      --exclude='*.lib' \
      --exclude='*.o' \
      --exclude='*.rlib' \
      --exclude='*.rmeta' \
      --exclude='*.tgz' \
      --exclude='*.tar.gz' \
      "${forbidden_re}" \
      "${root}" \
      | head -n 20 || true
  )"
  if [[ -n "${matches}" ]]; then
    echo "[verify-public-surface] public core marker leaked in ${label}" >&2
    echo "${matches}" >&2
    exit 1
  fi
}

verify_no_public_core_markers_in_archive() {
  local artifact="$1"
  local label="$2"
  local tmp_root

  tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/coakka-public-artifact.XXXXXX")"
  case "${artifact}" in
    *.tar.gz|*.tgz)
      COPYFILE_DISABLE=1 tar -xzf "${artifact}" -C "${tmp_root}"
      ;;
    *)
      fail "unsupported archive for public core marker scan: ${artifact#"${repo_root}"/}"
      ;;
  esac
  verify_no_public_core_markers_in_tree "${tmp_root}" "${label}"
  rm -rf "${tmp_root}"
}

verify_bun_archive_has_no_runtime_package_dependencies() {
  local artifact="$1"
  local tmp_root package_json

  tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/coakka-public-bun.XXXXXX")"
  COPYFILE_DISABLE=1 tar -xzf "${artifact}" -C "${tmp_root}"
  package_json="${tmp_root}/package/package.json"
  [[ -f "${package_json}" ]] || fail "Bun package archive is missing package/package.json"

  python3 - "${package_json}" <<'PY'
import json
import sys

package_json = sys.argv[1]
with open(package_json, "r", encoding="utf-8") as fh:
    package = json.load(fh)

for key in ("dependencies", "optionalDependencies", "peerDependencies"):
    deps = package.get(key) or {}
    if deps:
        rendered = ", ".join(sorted(deps))
        raise SystemExit(f"Bun package has runtime dependency entries in {key}: {rendered}")
PY
  rm -rf "${tmp_root}"
}

verify_archive_has_no_package_dependencies() {
  local artifact="$1"
  local label="$2"
  local tmp_root package_json

  tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/coakka-public-package.XXXXXX")"
  COPYFILE_DISABLE=1 tar -xzf "${artifact}" -C "${tmp_root}"
  package_json="${tmp_root}/package/package.json"
  [[ -f "${package_json}" ]] || fail "${label} archive is missing package/package.json"

  python3 - "${package_json}" "${label}" <<'PY'
import json
import sys

package_json = sys.argv[1]
label = sys.argv[2]
with open(package_json, "r", encoding="utf-8") as fh:
    package = json.load(fh)

for key in ("dependencies", "optionalDependencies", "peerDependencies"):
    deps = package.get(key) or {}
    if deps:
        rendered = ", ".join(sorted(deps))
        raise SystemExit(f"{label} package has dependency entries in {key}: {rendered}")
PY
  rm -rf "${tmp_root}"
}

verify_electron_archive_has_expected_runtime_package_dependencies() {
  local artifact="$1"
  local tmp_root package_json node_artifact_name expected_node_dependency

  tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/coakka-public-electron.XXXXXX")"
  COPYFILE_DISABLE=1 tar -xzf "${artifact}" -C "${tmp_root}"
  package_json="${tmp_root}/package/package.json"
  [[ -f "${package_json}" ]] || fail "Electron package archive is missing package/package.json"

  node_artifact_name="$(basename "$(public_manifest_path_for_label "runtime Node package")")"
  expected_node_dependency="${node_artifact_name#coakka-v2-connector-node-}"
  expected_node_dependency="${expected_node_dependency%.tgz}"

  python3 - "${package_json}" "${expected_node_dependency}" <<'PY'
import json
import sys

package_json = sys.argv[1]
expected_node_dependency = sys.argv[2]
with open(package_json, "r", encoding="utf-8") as fh:
    package = json.load(fh)

deps = package.get("dependencies") or {}
expected = {"coakka-v2-connector-node": expected_node_dependency}
if deps != expected:
    rendered = ", ".join(f"{name}={value}" for name, value in sorted(deps.items()))
    raise SystemExit(f"Electron package has unexpected runtime dependencies: {rendered}")

optional = package.get("optionalDependencies") or {}
if optional:
    rendered = ", ".join(sorted(optional))
    raise SystemExit(f"Electron package has dependency entries in optionalDependencies: {rendered}")
peers = package.get("peerDependencies") or {}
if peers != {"electron": ">=42"}:
    raise SystemExit(f"Electron package has unexpected peerDependencies: {peers}")
PY
  rm -rf "${tmp_root}"
}

verify_logger_electron_archive_has_expected_package_dependencies() {
  local artifact="$1"
  local tmp_root package_json node_artifact_name expected_node_dependency

  tmp_root="$(mktemp -d "${TMPDIR:-/tmp}/coakka-public-logger-electron.XXXXXX")"
  COPYFILE_DISABLE=1 tar -xzf "${artifact}" -C "${tmp_root}"
  package_json="${tmp_root}/package/package.json"
  [[ -f "${package_json}" ]] || fail "logger Electron package archive is missing package/package.json"

  node_artifact_name="$(basename "$(public_manifest_path_for_label "logger Node package")")"
  expected_node_dependency="${node_artifact_name#coakka-logger-node-}"
  expected_node_dependency="${expected_node_dependency%.tgz}"

  python3 - "${package_json}" "${expected_node_dependency}" <<'PY'
import json
import sys

package_json = sys.argv[1]
expected_node_dependency = sys.argv[2]
with open(package_json, "r", encoding="utf-8") as fh:
    package = json.load(fh)

deps = package.get("dependencies") or {}
expected = {
    "coakka-logger-node": expected_node_dependency
}
if deps != expected:
    rendered = ", ".join(f"{name}={value}" for name, value in sorted(deps.items()))
    raise SystemExit(f"logger Electron package has unexpected dependencies: {rendered}")

optional = package.get("optionalDependencies") or {}
if optional:
    rendered = ", ".join(sorted(optional))
    raise SystemExit(f"logger Electron package has dependency entries in optionalDependencies: {rendered}")
peers = package.get("peerDependencies") or {}
if peers != {"electron": ">=42"}:
    raise SystemExit(f"logger Electron package has unexpected peerDependencies: {peers}")
PY
  rm -rf "${tmp_root}"
}

verify_current_bun_tauri_public_boundary() {
  local bun_rel electron_rel logger_bun_rel logger_electron_rel logger_tauri_rel tauri_rel

  verify_no_public_core_markers_in_tree "${repo_root}/README.md" "root README"
  verify_no_public_core_markers_in_tree "${repo_root}/docs/coakka-logger/releases/2026-07-23-logger-bun-1.2.1-6fdcc69.md" "logger Bun release note"
  verify_no_public_core_markers_in_tree "${repo_root}/docs/coakka-logger/releases/2026-07-23-logger-tauri-electron-1.2.1-3e8a6ae.md" "logger Tauri/Electron release note"
  verify_no_public_core_markers_in_tree "${repo_root}/docs/coakka-runtime/releases/2026-07-23-runtime-bun-tauri-1.3.1-247df1b.md" "Bun/Tauri release note"
  verify_no_public_core_markers_in_tree "${repo_root}/docs/coakka-runtime/releases/2026-07-23-runtime-electron-1.3.1-4e0cab0.md" "Electron release note"

  bun_rel="$(public_manifest_path_for_label "runtime Bun package")"
  electron_rel="$(public_manifest_path_for_label "runtime Electron package")"
  logger_bun_rel="$(public_manifest_path_for_label "logger Bun package")"
  logger_electron_rel="$(public_manifest_path_for_label "logger Electron package")"
  logger_tauri_rel="$(public_manifest_path_for_label "logger Tauri source package")"
  tauri_rel="$(public_manifest_path_for_label "runtime Tauri source package")"

  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${bun_rel}")" "runtime Bun release directory"
  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${electron_rel}")" "runtime Electron release directory"
  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${logger_bun_rel}")" "logger Bun release directory"
  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${logger_electron_rel}")" "logger Electron release directory"
  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${logger_tauri_rel}")" "logger Tauri release directory"
  verify_no_public_core_markers_in_tree "${repo_root}/$(dirname "${tauri_rel}")" "runtime Tauri release directory"
  verify_no_public_core_markers_in_archive "${repo_root}/${bun_rel}" "runtime Bun artifact"
  verify_bun_archive_has_no_runtime_package_dependencies "${repo_root}/${bun_rel}"
  verify_no_public_core_markers_in_archive "${repo_root}/${electron_rel}" "runtime Electron artifact"
  verify_electron_archive_has_expected_runtime_package_dependencies "${repo_root}/${electron_rel}"
  verify_no_public_core_markers_in_archive "${repo_root}/${logger_bun_rel}" "logger Bun artifact"
  verify_archive_has_no_package_dependencies "${repo_root}/${logger_bun_rel}" "logger Bun"
  verify_no_public_core_markers_in_archive "${repo_root}/${logger_electron_rel}" "logger Electron artifact"
  verify_logger_electron_archive_has_expected_package_dependencies "${repo_root}/${logger_electron_rel}"
  verify_no_public_core_markers_in_archive "${repo_root}/${logger_tauri_rel}" "logger Tauri artifact"
  verify_no_public_core_markers_in_archive "${repo_root}/${tauri_rel}" "runtime Tauri artifact"
}

verify_android_maven_candidates() {
  local manifest release_dir artifact_name native_version version coordinate_dir
  local candidate_file coordinate_file algorithm metadata

  [[ -d "${repo_root}/maven/android/releases" ]] || return 0
  while IFS= read -r -d '' manifest; do
    release_dir="$(dirname "${manifest}")"
    IFS=$'\t' read -r artifact_name native_version version < <(
      python3 - "${manifest}" <<'PY'
import json
import sys

with open(sys.argv[1], "r", encoding="utf-8") as handle:
    manifest = json.load(handle)
artifact = manifest.get("artifact") or {}
print(
    f"{artifact.get('name', '')}\t"
    f"{artifact.get('bundled_native_package_version', '')}\t"
    f"{manifest.get('version', '')}"
)
PY
    )
    [[ -n "${artifact_name}" && -n "${native_version}" && -n "${version}" ]] ||
      fail "Android Maven candidate manifest is missing artifact identity: ${manifest#"${repo_root}/"}"
    [[ -f "${release_dir}/${artifact_name}" ]] ||
      fail "Android Maven candidate artifact is missing: ${release_dir#"${repo_root}/"}/${artifact_name}"
    "${repo_root}/coakka-runtime/scripts/verify-runtime-intake-artifact.py" \
      --lane android \
      --artifact "${release_dir}/${artifact_name}" \
      --expected-native-version "${native_version}" \
      --scanner "${repo_root}/scripts/scan-public-surface.sh"

    coordinate_dir="${repo_root}/maven/coakka/v2/coakka-runtime-android/${version}"
    for candidate_file in \
      "${artifact_name}" \
      "coakka-runtime-android-${version}-sources.jar" \
      "coakka-runtime-android-${version}.pom" \
      "coakka-runtime-android-${version}.module"; do
      coordinate_file="${coordinate_dir}/${candidate_file}"
      [[ -f "${release_dir}/${candidate_file}" ]] ||
        fail "Android candidate release file is missing: ${release_dir#"${repo_root}/"}/${candidate_file}"
      [[ -f "${coordinate_file}" ]] ||
        fail "Android Maven coordinate file is missing: ${coordinate_file#"${repo_root}/"}"
      cmp -s "${release_dir}/${candidate_file}" "${coordinate_file}" ||
        fail "Android Maven coordinate drifted from its candidate: ${coordinate_file#"${repo_root}/"}"
      for algorithm in md5 sha1 sha256 sha512; do
        [[ -f "${coordinate_file}.${algorithm}" ]] ||
          fail "Android Maven coordinate checksum is missing: ${coordinate_file#"${repo_root}/"}.${algorithm}"
      done
    done

    metadata="${repo_root}/maven/coakka/v2/coakka-runtime-android/maven-metadata.xml"
    [[ -f "${metadata}" ]] || fail "Android Maven metadata is missing"
    python3 - "${metadata}" "${version}" <<'PY'
import sys
import xml.etree.ElementTree as ET

metadata_path, expected_version = sys.argv[1:]
root = ET.parse(metadata_path).getroot()

if root.findtext("groupId") != "coakka.v2":
    raise SystemExit("Android Maven metadata has an unexpected groupId")
if root.findtext("artifactId") != "coakka-runtime-android":
    raise SystemExit("Android Maven metadata has an unexpected artifactId")
versioning = root.find("versioning")
if versioning is None:
    raise SystemExit("Android Maven metadata has no versioning element")
if versioning.findtext("latest") != expected_version:
    raise SystemExit("Android Maven metadata latest version is stale")
if versioning.findtext("release") != expected_version:
    raise SystemExit("Android Maven metadata release version is stale")
versions = [node.text for node in versioning.findall("./versions/version")]
if versions != [expected_version]:
    raise SystemExit(f"Android Maven metadata versions are unexpected: {versions}")
PY
  done < <(
    find "${repo_root}/maven/android/releases" \
      -mindepth 2 -maxdepth 2 -name manifest.json -print0
  )
}

require_file "README.md"
require_file "coakka-runtime/README.md"
require_file "coakka-logger/README.md"
require_file "LICENSE.md"
require_file "docs/common/public-artifact-contract.md"
require_file "artifacts/public-artifacts.tsv"
require_file "runtime-addons/README.md"
require_file "coakka-runtime/addons/manifest.schema.json"
require_file "coakka-runtime/scripts/verify-runtime-addon-release.py"
require_file "include/coakka/v2/client.h"
require_file "include/coakka/v2/control.h"
require_file "include/coakka/v2/runtime.h"
require_file "include/coakka/v2/transport.h"
require_file "include/coakka/v2/utils.h"
require_file "SHA256SUMS"

verify_current_runtime_native_matrix
verify_artifact_license
verify_public_document_links

(cd "${repo_root}" && shasum -a 256 -c SHA256SUMS >/dev/null)

if ! find "${repo_root}/runtime/native/releases" -mindepth 2 -maxdepth 2 \
  -name SHA256SUMS -print -quit | grep -q .; then
  echo "[verify-public-surface] missing runtime native release checksum file" >&2
  exit 1
fi

release_roots=()
for release_root in coakka-logger coakka-runtime logger runtime runtime-addons cli demo samples; do
  if [[ -d "${repo_root}/${release_root}" ]]; then
    release_roots+=("${repo_root}/${release_root}")
  fi
done
if [[ -d "${repo_root}/maven/android" ]]; then
  release_roots+=("${repo_root}/maven/android")
fi

while IFS= read -r -d '' sums_file; do
  release_dir="$(dirname "${sums_file}")"
  verify_sha256_file "${release_dir#"${repo_root}"/}"
done < <(find "${release_roots[@]}" -path '*/releases/*/SHA256SUMS' -print0)

verify_maven_sidecars

while IFS= read -r -d '' addon_manifest; do
  "${repo_root}/coakka-runtime/scripts/verify-runtime-addon-release.py" \
    --release-dir "$(dirname "${addon_manifest}")"
done < <(
  find "${repo_root}/runtime-addons" "${repo_root}/coakka-runtime/addons" \
    -path '*/native/releases/*/manifest.json' -print0
)

verify_public_artifact_manifest
verify_android_maven_candidates

if [[ "${COAKKA_PUBLIC_VERIFY_SKIP_CURRENT_BOUNDARY:-0}" != "1" ]]; then
  verify_current_bun_tauri_public_boundary
fi

if [[ -x "${repo_root}/scripts/check-native-artifact-linkage.sh" ]]; then
  "${repo_root}/scripts/check-native-artifact-linkage.sh"
fi

if [[ "${COAKKA_PUBLIC_VERIFY_SKIP_FRAMEWORK_ADAPTERS:-0}" != "1" ]]; then
  verify_framework_adapter_dependencies
fi

if [[ "${COAKKA_PUBLIC_VERIFY_SKIP_RUNTIME_JVM_BUNDLE:-0}" != "1" &&
      -x "${repo_root}/coakka-runtime/scripts/verify-runtime-jvm-native-bundle.sh" ]]; then
  "${repo_root}/coakka-runtime/scripts/verify-runtime-jvm-native-bundle.sh"
fi

scanner_inputs=(
  "${repo_root}/README.md"
  "${repo_root}/docs"
  "${repo_root}/include"
  "${repo_root}/coakka-http-runtime"
  "${repo_root}/coakka-runtime"
  "${repo_root}/coakka-logger"
  "${repo_root}/runtime-addons"
  "${repo_root}/samples"
  "${repo_root}/scripts"
  "${repo_root}/artifacts/public-artifacts.tsv"
)
if [[ -d "${repo_root}/maven/android" ]]; then
  scanner_inputs+=("${repo_root}/maven/android")
fi
if [[ -d "${repo_root}/maven/coakka/v2/coakka-runtime-android" ]]; then
  scanner_inputs+=("${repo_root}/maven/coakka/v2/coakka-runtime-android")
fi

while IFS= read -r -d '' release_file; do
  scanner_inputs+=("${release_file}")
done < <(find "${release_roots[@]}" -path '*/releases/*/RELEASE.txt' -print0)

if [[ -n "${COAKKA_PUBLIC_SURFACE_SCANNER:-}" ]]; then
  "${COAKKA_PUBLIC_SURFACE_SCANNER}" "${scanner_inputs[@]}"
elif [[ -x "${default_scanner}" ]]; then
  "${default_scanner}" "${scanner_inputs[@]}"
else
  echo "[verify-public-surface] no public surface scanner found; skipped content scan" >&2
fi

echo "[verify-public-surface] ok"
