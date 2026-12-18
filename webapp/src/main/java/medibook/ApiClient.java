package medibook;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

/** Calls the Flask services. Every servlet uses this class. */
public class ApiClient {

    private static final HttpClient client = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(3))
            .build();
    private static final Gson gson = new Gson();

    /** The reply of one call: HTTP status + JSON body. */
    public static class Result {
        public int status;
        public JsonElement body;       // null if the reply was not JSON
        public boolean unavailable;    // true if the service is down / timed out

        public boolean isOk() {
            return !unavailable && status >= 200 && status < 300;
        }

        /** The message to show to the user. */
        public String errorMessage() {
            if (unavailable) {
                return "This service is temporarily unavailable, please try again";
            }
            try {
                return body.getAsJsonObject().getAsJsonObject("error").get("message").getAsString();
            } catch (RuntimeException e) {
                return "Unexpected error (status " + status + ")";
            }
        }
    }

    public static Result get(String url) {
        return send(HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .GET()
                .build());
    }

    public static Result post(String url, JsonObject json) {
        return send(HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(gson.toJson(json)))
                .build());
    }

    /** Same as post(url, json) but with your own timeout (used for the booking, which calls many services). */
    public static Result post(String url, JsonObject json, int timeoutSeconds) {
        return send(HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(timeoutSeconds))
                .header("Content-Type", "application/json")
                .POST(HttpRequest.BodyPublishers.ofString(gson.toJson(json)))
                .build());
    }

    public static Result put(String url) {
        return send(HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .PUT(HttpRequest.BodyPublishers.noBody())
                .build());
    }

    /** PUT with a JSON body (used by the reschedule, which needs new_slot_id). */
    public static Result put(String url, JsonObject json) {
        return send(HttpRequest.newBuilder(URI.create(url))
                .timeout(Duration.ofSeconds(5))
                .header("Content-Type", "application/json")
                .PUT(HttpRequest.BodyPublishers.ofString(gson.toJson(json)))
                .build());
    }

    private static Result send(HttpRequest request) {
        Result result = new Result();
        try {
            HttpResponse<String> response = client.send(request, HttpResponse.BodyHandlers.ofString());
            result.status = response.statusCode();
            try {
                result.body = JsonParser.parseString(response.body());
            } catch (JsonParseException e) {
                result.body = null;
            }
        } catch (IOException e) {                 // connection refused or timeout
            result.unavailable = true;
            result.status = 503;
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            result.unavailable = true;
            result.status = 503;
        }
        return result;
    }
}