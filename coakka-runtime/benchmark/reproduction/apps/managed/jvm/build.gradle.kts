plugins {
    kotlin("jvm") version "2.3.21"
}

repositories {
    mavenCentral()
}

dependencies {
    // Preparation verifies the installed connector JAR and runtime support JARs.
    compileOnly(fileTree("inputs") { include("*.jar") })
}

kotlin {
    jvmToolchain(21)
    compilerOptions.allWarningsAsErrors.set(true)
}

tasks.jar {
    archiveFileName.set("fixture.jar")
}
