# CoAkka Runtime Addons

Artifact Source Addons acquire an artifact from a provider and verify its
size and SHA-256. CoAkka Runtime owns the subsequent File Lane transfer.
The addon archives have independent versions and compatibility contracts.

| Provider | Native release | Targets | Minimum Runtime in manifest |
| --- | --- | ---: | --- |
| [azure-blob](artifact-publisher-azure-blob/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [dropbox](artifact-publisher-dropbox/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [gcs](artifact-publisher-gcs/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [github-release](artifact-publisher-github-release/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [google-drive](artifact-publisher-google-drive/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [https](artifact-publisher-https/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [huggingface-hub](artifact-publisher-huggingface-hub/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [local-drop](artifact-publisher-local-drop/README.md) | 1.1.0+d1032f6d | 3 | 2.4.0 |
| [oci-registry](artifact-publisher-oci-registry/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [s3](artifact-publisher-s3/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |
| [sftp](artifact-publisher-sftp/README.md) | 1.2.0+88b9a047 | 5 | 2.3.0 |
| [webdav](artifact-publisher-webdav/README.md) | 1.1.0+d1032f6d | 5 | 2.4.0 |

The published bytes are mirrored from the
[historical warehouse](../../runtime-addons/README.md). Each manifest states
its required ABI family, Runtime features and qualified platform scope.
Local Drop covers the three POSIX targets.

The minimum Runtime in an addon manifest is an admission requirement. It does
not establish tested behavior with every later Core. The
[public addon samples](https://github.com/phuong-tran/coakka-samples/tree/main/coakka-runtime/addons)
pin Runtime 2.5.1 for their native fixtures. The
[Runtime 3.0.0 checks](../../docs/coakka-runtime/guides/native-addons-runtime3.md)
record separate Windows x86-64 and WSL2 evidence. Check the exact provider,
platform and Runtime before adopting an addon with Core 3.3. The evidence
linked here does not qualify the full addon matrix on Core 3.3.
