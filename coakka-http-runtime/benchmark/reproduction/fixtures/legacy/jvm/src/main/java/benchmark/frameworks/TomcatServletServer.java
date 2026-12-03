package benchmark.frameworks;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.apache.catalina.startup.Tomcat;

/** The direct servlet control uses the same Tomcat version as Spring MVC. */
public final class TomcatServletServer {
    private static final byte[] BODY = "0123456789abcdef0123456789abcdef".getBytes(StandardCharsets.US_ASCII);

    private TomcatServletServer() {}

    public static void main(String[] args) throws Exception {
        int port = Integer.parseInt(args[0]);
        var server = new Tomcat();
        server.setBaseDir(Path.of(System.getProperty("java.io.tmpdir"), "tomcat-" + port).toString());
        server.setPort(port);
        server.getConnector().setProperty("address", "127.0.0.1");
        var context = server.addContext("", server.getServer().getCatalinaBase().getAbsolutePath());
        var servlet = new HttpServlet() {
            @Override
            protected void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
                response.setStatus(HttpServletResponse.SC_OK);
                response.setContentType("application/octet-stream");
                response.setContentLength(BODY.length);
                response.getOutputStream().write(BODY);
            }
        };
        Tomcat.addServlet(context, "fixed", servlet);
        context.addServletMappingDecoded("/fixed", "fixed");
        server.start();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            try {
                server.stop();
                server.destroy();
                System.out.println("benchmark-shutdown=pass");
            } catch (Exception failure) {
                failure.printStackTrace();
            }
        }));
        server.getServer().await();
    }
}
