"""Release inputs for the managed Runtime replay fixtures."""

CORE_COMMIT = "16bdd692faf918d1a959c073ad20318392659f4b"
CORE_SHA = "caee625657621a0735f351b80eed993c59b668f330bfc775e1898986111aeb6d"
NUGET_SHA = "b3eb1a6e0be9ea231e27a8f2dac527d7828ad88d92a192dcfa4c996c287fdbeb"
SWIFT_REVISION = "25274e03986f52cea1232b3954943b2ee5cd5a83"
MAVEN_INPUTS = {
    "runtime-3.3.1.jar": ("io/github/phuong-tran/coakka/runtime/3.3.1",
                          "de34a82607d05d64d03f0b7e8c901b6c7a0c3098d60fe1d0e2f9afd37377a94e"),
    "kotlin-stdlib-2.3.10.jar": ("org/jetbrains/kotlin/kotlin-stdlib/2.3.10",
                                 "f61662c6d3a2f8ef5bd34362a02d877772c39f393cd394feb259dfaf7f4d8437"),
    "kotlinx-coroutines-core-jvm-1.10.2.jar": (
        "org/jetbrains/kotlinx/kotlinx-coroutines-core-jvm/1.10.2",
        "5ca175b38df331fd64155b35cd8cae1251fa9ee369709b36d42e0a288ccce3fd",
    ),
    "kotlinx-coroutines-jdk8-1.10.2.jar": (
        "org/jetbrains/kotlinx/kotlinx-coroutines-jdk8/1.10.2",
        "f861f9fa3b3088e6f7c59bc92a91adacf687b5bdeb081cf3608c5454f7739625",
    ),
}
