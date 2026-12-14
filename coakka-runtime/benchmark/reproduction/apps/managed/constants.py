"""Release inputs for the managed Runtime replay fixtures."""

CORE_COMMIT = "2af7d7bbff82400ef7a4193ea74e764c67c8e5e8"
CORE_SHA = "4f428b1dcae65c789cd0af46b9c953e405b0073230aa782811b4f9685b70096e"
NUGET_SHA = "22f845bfd9eaace4c0d4f7fe7e38bb03486b6ca34d181617336b0ff32ec1483c"
SWIFT_REVISION = "90a5d591a959d9d4fcdbff8e4f7887a181d52043"
MAVEN_INPUTS = {
    "runtime-3.4.1.jar": ("io/github/phuong-tran/coakka/runtime/3.4.1",
                          "4edfcc0a35ba8d1a97a159475ccf3aff9d5c412831eaa180016b7cb3c0b39c34"),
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
