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
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.UUID;

/** Learning draft. Enable only after the team verifies the listing and cancellation flows. */
@WebServlet("/cancel-appointment")
public class CancelServlet extends HttpServlet {
    private static final long serialVersionUID = 1L;
    private static final String TOKEN_KEY = "appointmentCancelToken";

    private static boolean enabled() {
        return !"false".equalsIgnoreCase(System.getProperty("medibook.cancel.enabled", "true"));
    }

    // Called only after the listing servlet receives and validates the patient's list.
    static void prepareForm(HttpServletRequest req, HttpSession session) {
        if (!enabled()) return;
        String token = (String) session.getAttribute(TOKEN_KEY);
        if (token == null) {
            token = UUID.randomUUID().toString();
            session.setAttribute(TOKEN_KEY, token);
        }
        req.setAttribute("cancelToken", token);
        req.setAttribute("cancelEnabled", true);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        resp.setHeader("Cache-Control", "no-store");
        HttpSession session = req.getSession(false);
        Object sessionId = session == null ? null : session.getAttribute("patient_id");
        if (!(sessionId instanceof Integer) || (Integer) sessionId <= 0) {
            resp.sendRedirect(req.getContextPath() + "/login");
            return;
        }
        if (!enabled()) {
            showError(req, resp, 503, "Cancellation is not connected yet.");
            return;
        }
        String token = (String) session.getAttribute(TOKEN_KEY);
        String submitted = onlyParameter(req, "cancel_token");
        if (req.getQueryString() != null || token == null || submitted == null
                || !MessageDigest.isEqual(token.getBytes(StandardCharsets.UTF_8),
                        submitted.getBytes(StandardCharsets.UTF_8))) {
            showError(req, resp, 403, "Open My Appointments again before cancelling.");
            return;
        }
        int appointmentId;
        try {
            String value = onlyParameter(req, "appointment_id");
            if (value == null || !value.matches("[0-9]{1,10}")) throw new NumberFormatException();
            appointmentId = Integer.parseInt(value);
            if (appointmentId <= 0) throw new NumberFormatException();
        } catch (NumberFormatException ex) {
            showError(req, resp, 400, "Choose a valid appointment.");
            return;
        }

        // A hidden form field is not authorization. Check the booking with the service first.
        String url = Config.get("appointment.url") + "/api/appointments/" + appointmentId;
        ApiClient.Result lookup = ApiClient.get(url);
        if (lookup.status == 404) {
            showError(req, resp, 404, "Appointment not found.");
            return;
        }
        if (!lookup.isOk()) {
            showError(req, resp, 503, "Could not check this appointment. No cancel request was sent.");
            return;
        }
        JsonObject booking = objectOrNull(lookup.body);
        try {
            if (booking == null || MyAppointmentsServlet.readId(booking.get("appointment_id")) != appointmentId) {
                throw new IllegalArgumentException();
            }
            if (MyAppointmentsServlet.readId(booking.get("patient_id")) != (Integer) sessionId) {
                showError(req, resp, 404, "Appointment not found.");
                return;
            }
            String status = statusOf(booking);
            if (!"CONFIRMED".equals(status)) {
                showError(req, resp, 409, "Only confirmed appointments can be cancelled.");
                return;
            }
        } catch (IllegalArgumentException ex) {
            showError(req, resp, 502, "Could not verify this appointment. No cancel request was sent.");
            return;
        }

        // HTML sends POST to Java; Java sends PUT without a body to Flask.
        ApiClient.Result cancelled = ApiClient.put(url + "/cancel");
        if (cancelled.isOk() && confirmedCancellation(cancelled.body, appointmentId)) {
            resp.setStatus(HttpServletResponse.SC_SEE_OTHER);
            resp.setHeader("Location", req.getContextPath() + "/my-appointments");
        } else if (cancelled.status == 409 || cancelled.status == 404) {
            showError(req, resp, cancelled.status, "The appointment may have changed. Reopen My Appointments to check.");
        } else {
            int code = cancelled.unavailable || cancelled.status == 503 ? 503 : 502;
            showError(req, resp, code, "Cancellation could not be confirmed. Reopen My Appointments to check the status before trying again.");
        }
    }

    private static String onlyParameter(HttpServletRequest req, String name) {
        String[] values = req.getParameterValues(name);
        return values != null && values.length == 1 ? values[0] : null;
    }

    private static JsonObject objectOrNull(JsonElement value) {
        return value != null && value.isJsonObject() ? value.getAsJsonObject() : null;
    }

    private static String statusOf(JsonObject row) {
        JsonElement status = row.get("status");
        if (status == null || !status.isJsonPrimitive() || !status.getAsJsonPrimitive().isString()) {
            throw new IllegalArgumentException();
        }
        return status.getAsString();
    }

    private static boolean confirmedCancellation(JsonElement body, int appointmentId) {
        JsonObject row = objectOrNull(body);
        if (row == null) return false;
        try {
            return MyAppointmentsServlet.readId(row.get("appointment_id")) == appointmentId
                    && "CANCELLED".equals(statusOf(row));
        } catch (IllegalArgumentException ex) {
            return false;
        }
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, int status, String message)
            throws ServletException, IOException {
        resp.setStatus(status);
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
