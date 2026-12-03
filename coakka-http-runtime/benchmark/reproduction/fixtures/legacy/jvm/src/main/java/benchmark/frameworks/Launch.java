package benchmark.frameworks;

import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HexFormat;

/** Project the actual code sources before starting the measured framework. */
public final class Launch {
    private Launch() {}

    public static void main(String[] args) throws Exception {
        if (args.length != 3) {
            throw new IllegalArgumentException("usage: Launch <fixture class> <framework class> <port>");
        }
        Class<?> fixture = Class.forName(args[0]);
        Class<?> framework = Class.forName(args[1], false, fixture.getClassLoader());
        identify("fixture", fixture);
        identify("module", framework);
        fixture.getMethod("main", String[].class).invoke(null, (Object) new String[] {args[2]});
    }

    private static void identify(String kind, Class<?> type) throws Exception {
        Path location = Path.of(type.getProtectionDomain().getCodeSource().getLocation().toURI());
        if (Files.isDirectory(location)) {
            location = location.resolve(type.getName().replace('.', '/') + ".class");
        }
        Path actual = location.toRealPath();
        String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                .digest(Files.readAllBytes(actual)));
        System.out.println("identity-" + kind + "=" + actual + "\t" + digest);
    }
}
