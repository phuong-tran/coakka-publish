package benchmark.frameworks;

import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import org.eclipse.jetty.http.HttpHeader;
import org.eclipse.jetty.server.Handler;
import org.eclipse.jetty.server.Request;
import org.eclipse.jetty.server.Response;
import org.eclipse.jetty.server.Server;
import org.eclipse.jetty.server.ServerConnector;
import org.eclipse.jetty.util.Callback;
import org.eclipse.jetty.util.thread.QueuedThreadPool;

/** The Sample Jetty nonblocking handler without a CoAkka classpath. */
public final class JettyServer {
    private static final byte[] BODY = "0123456789abcdef0123456789abcdef".getBytes(StandardCharsets.US_ASCII);

    private JettyServer() {}

    public static void main(String[] args) throws Exception {
        var threads = new QueuedThreadPool(64, 8);
        threads.setName("jetty-benchmark");
        var server = new Server(threads);
        server.setStopTimeout(5_000);
        int selectors = Math.min(2, Runtime.getRuntime().availableProcessors());
        var listener = new ServerConnector(server, 1, selectors);
        listener.setHost("127.0.0.1");
        listener.setPort(Integer.parseInt(args[0]));
        listener.setAcceptQueueSize(256);
        server.addConnector(listener);
        server.setHandler(new Handler.Abstract.NonBlocking() {
            @Override
            public boolean handle(Request request, Response response, Callback callback) {
                if (!"/fixed".equals(request.getHttpURI().getPath()) || !"GET".equals(request.getMethod())) {
                    response.setStatus(404);
                    callback.succeeded();
                    return true;
                }
                response.setStatus(200);
                response.getHeaders().put(HttpHeader.CONTENT_TYPE, "application/octet-stream");
                response.getHeaders().put(HttpHeader.CONTENT_LENGTH, BODY.length);
                response.write(true, ByteBuffer.wrap(BODY), callback);
                return true;
            }
        });
        server.start();
        Runtime.getRuntime().addShutdownHook(new Thread(() -> {
            try {
                server.stop();
                System.out.println("benchmark-shutdown=pass");
            } catch (Exception failure) {
                failure.printStackTrace();
            }
        }));
        server.join();
    }
}
