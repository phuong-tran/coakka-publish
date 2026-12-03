#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif

#include "coakka/v2/runtime.h"

#include <dlfcn.h>
#include <openssl/evp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { SHA256_BYTES = 32, PATH_CAPACITY = 4096 };

static int sha256_file(const char *path, char output[2 * SHA256_BYTES + 1]) {
    FILE *file = fopen(path, "rb");
    if (file == NULL) return 0;
    EVP_MD_CTX *context = EVP_MD_CTX_new();
    unsigned char block[8192];
    unsigned char digest[SHA256_BYTES];
    unsigned length = 0;
    int ok = context != NULL && EVP_DigestInit_ex(context, EVP_sha256(), NULL) == 1;
    while (ok) {
        const size_t count = fread(block, 1, sizeof(block), file);
        if (count == 0) break;
        ok = EVP_DigestUpdate(context, block, count) == 1;
    }
    ok = ok && !ferror(file) && EVP_DigestFinal_ex(context, digest, &length) == 1 &&
        length == SHA256_BYTES;
    EVP_MD_CTX_free(context);
    fclose(file);
    if (!ok) return 0;
    for (size_t i = 0; i < length; ++i) {
        snprintf(output + 2 * i, 3, "%02x", (unsigned)digest[i]);
    }
    return 1;
}

int coakka_perf_admit_loaded_images(void) {
    const char *expected_path = getenv("COAKKA_PERF_CORE_PATH");
    const char *expected_hash = getenv("COAKKA_PERF_CORE_SHA256");
    const char *expected_commit = getenv("COAKKA_PERF_CORE_COMMIT");
    const char *expected_host_hash = getenv("COAKKA_PERF_HOST_SHA256");
    char core_path[PATH_CAPACITY], host_path[PATH_CAPACITY];
    char core_hash[2 * SHA256_BYTES + 1], host_hash[2 * SHA256_BYTES + 1];
    coakka_v2_runtime_info_t info = {0};
    Dl_info loaded = {0};
    void *symbol = dlsym(RTLD_DEFAULT, "coakka_v2_runtime_get_info");
    info.struct_size = sizeof(info);

    if (expected_path == NULL || expected_hash == NULL || expected_commit == NULL ||
        expected_host_hash == NULL || symbol == NULL || dladdr(symbol, &loaded) == 0 ||
        loaded.dli_fname == NULL || realpath(loaded.dli_fname, core_path) == NULL ||
        realpath("/proc/self/exe", host_path) == NULL ||
        !sha256_file(core_path, core_hash) || !sha256_file(host_path, host_hash) ||
        coakka_v2_runtime_get_info(&info) != COAKKA_V2_OK || info.git_commit == NULL) {
        fputs("identity admission could not observe the running images\n", stderr);
        return 0;
    }
    fprintf(stderr, "host=%s sha256=%s\ncore=%s sha256=%s commit=%s\n",
            host_path, host_hash, core_path, core_hash, info.git_commit);
    return strcmp(core_path, expected_path) == 0 && strcmp(core_hash, expected_hash) == 0 &&
        strcmp(host_hash, expected_host_hash) == 0 && strcmp(info.git_commit, expected_commit) == 0;
}
