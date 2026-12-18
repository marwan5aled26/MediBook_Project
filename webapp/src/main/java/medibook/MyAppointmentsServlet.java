package medibook;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Learning draft: uses the brief's Patient GET contract; verify it with the team before deployment. */
@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {
    private static final long serialVersionUID = 1L;

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        resp.setHeader("Cache-Control", "no-store");
        HttpSession session = req.getSession(false);
        Object sessionId = session == null ? null : session.getAttribute("patient_id");
        if (!(sessionId instanceof Integer) || (Integer) sessionId <= 0) {
            resp.sendRedirect(req.getContextPath() + "/login");
            return;
        }
        int patientId = (Integer) sessionId;

        // Identity comes from LoginServlet's session, never the query string.
        String url = Config.get("patient.url") + "/api/patients/" + patientId + "/appointments";
        ApiClient.Result reply = ApiClient.get(url);
        if (!reply.isOk()) {
            if (reply.status == 405) {
                showError(req, resp, 502, "Appointment listing is not connected yet.");
            } else if (reply.status == 404) {
                showError(req, resp, 404, reply.errorMessage());
            } else {
                showError(req, resp, 503, "Appointment listing is temporarily unavailable. Try again later.");
            }
            return;
        }

        List<Map<String, Object>> appointments;
        try {
            appointments = readAppointments(reply.body, patientId);
        } catch (IllegalArgumentException ex) {
            showError(req, resp, 502, "The appointment service returned unexpected data.");
            return;
        }
        req.setAttribute("appointments", appointments);
        CancelServlet.prepareForm(req, session);
        req.getRequestDispatcher("/my-appointments.jsp").forward(req, resp);
    }

    // Read only the fields the JSP needs. An empty array is a successful empty list.
    private static List<Map<String, Object>> readAppointments(JsonElement body, int patientId) {
        if (body == null || !body.isJsonObject()) {
            throw new IllegalArgumentException("Expected an object");
        }
        JsonElement array = body.getAsJsonObject().get("appointments");
        if (array == null || !array.isJsonArray()) {
            throw new IllegalArgumentException("Expected an appointments array");
        }
        List<Map<String, Object>> rows = new ArrayList<>();
        for (JsonElement element : array.getAsJsonArray()) {
            if (!element.isJsonObject()) {
                throw new IllegalArgumentException("Expected an appointment object");
            }
            JsonObject row = element.getAsJsonObject();
            int id = readId(row.get("appointment_id"));
            JsonElement status = row.get("status");
            if (readId(row.get("patient_id")) != patientId || status == null
                    || !status.isJsonPrimitive() || !status.getAsJsonPrimitive().isString()) {
                throw new IllegalArgumentException("Invalid appointment row");
            }
            String state = status.getAsString();
            if (!List.of("CONFIRMED", "CANCELLED", "COMPLETED").contains(state)) {
                throw new IllegalArgumentException("Unknown appointment status");
            }
            rows.add(Map.of("appointment_id", id, "status", state));
        }
        return rows;
    }

    static int readId(JsonElement value) {
        if (value == null || !value.isJsonPrimitive() || !value.getAsJsonPrimitive().isNumber()) {
            throw new IllegalArgumentException("Expected a numeric ID");
        }
        try {
            int id = value.getAsBigDecimal().intValueExact();
            if (id > 0) return id;
        } catch (ArithmeticException | NumberFormatException ex) {
            throw new IllegalArgumentException("Expected a positive integer ID", ex);
        }
        throw new IllegalArgumentException("Expected a positive integer ID");
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, int status, String message)
            throws ServletException, IOException {
        resp.setStatus(status);
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
