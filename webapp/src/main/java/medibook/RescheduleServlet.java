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
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * F2 Reschedule.
 * doGet  shows the free slots of the same doctor for one CONFIRMED appointment.
 * doPost sends Appointment PUT /api/appointments/{id}/reschedule with new_slot_id.
 */
@WebServlet("/reschedule")
public class RescheduleServlet extends HttpServlet {
    private static final long serialVersionUID = 1L;

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        resp.setHeader("Cache-Control", "no-store");
        int appointmentId = readNumber(req.getParameter("appointment_id"));
        if (appointmentId <= 0) {
            showError(req, resp, 400, "Choose a valid appointment.");
            return;
        }

        // The appointment must exist, belong to this patient and still be CONFIRMED.
        JsonObject booking = ownConfirmedBooking(req, resp, appointmentId);
        if (booking == null) {
            return;                                   // ownConfirmedBooking already answered
        }

        int doctorId;
        int currentSlotId;
        try {
            doctorId = MyAppointmentsServlet.readId(booking.get("doctor_id"));
            currentSlotId = MyAppointmentsServlet.readId(booking.get("slot_id"));
        } catch (IllegalArgumentException ex) {
            showError(req, resp, 502, "The appointment service returned unexpected data.");
            return;
        }

        // Same doctor only, so we only offer this doctor's free slots.
        ApiClient.Result slotsReply = ApiClient.get(
                Config.get("doctor.url") + "/api/doctors/" + doctorId + "/slots");
        if (!slotsReply.isOk()) {
            showError(req, resp, 503, "Could not load the available slots. Try again later.");
            return;
        }

        List<Map<String, Object>> slots;
        try {
            slots = readSlots(slotsReply.body, currentSlotId);
        } catch (RuntimeException ex) {
            showError(req, resp, 502, "The doctor service returned unexpected data.");
            return;
        }

        req.setAttribute("appointmentId", appointmentId);
        req.setAttribute("slots", slots);
        req.getRequestDispatcher("/reschedule.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        resp.setHeader("Cache-Control", "no-store");
        int appointmentId = readNumber(req.getParameter("appointment_id"));
        int newSlotId = readNumber(req.getParameter("new_slot_id"));
        if (appointmentId <= 0 || newSlotId <= 0) {
            showError(req, resp, 400, "Choose a new slot.");
            return;
        }

        // Check again on POST: a hidden form field is not proof that this is the patient's appointment.
        JsonObject booking = ownConfirmedBooking(req, resp, appointmentId);
        if (booking == null) {
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("new_slot_id", newSlotId);

        ApiClient.Result reply = ApiClient.put(
                Config.get("appointment.url") + "/api/appointments/" + appointmentId + "/reschedule", body);

        if (reply.isOk()) {
            resp.setStatus(HttpServletResponse.SC_SEE_OTHER);
            resp.setHeader("Location", req.getContextPath() + "/my-appointments");
            return;
        }
        if (reply.status == 409) {
            showError(req, resp, 409, "That slot is no longer free. Please choose another one.");
            return;
        }
        if (reply.status == 400 || reply.status == 404) {
            showError(req, resp, reply.status, reply.errorMessage());
            return;
        }
        showError(req, resp, 503, "The appointment could not be changed. Reopen My Appointments to check it.");
    }

    /** Returns the booking when it belongs to the logged-in patient and is CONFIRMED, otherwise answers. */
    private static JsonObject ownConfirmedBooking(HttpServletRequest req, HttpServletResponse resp, int appointmentId)
            throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        Object sessionId = session == null ? null : session.getAttribute("patient_id");
        if (!(sessionId instanceof Integer) || (Integer) sessionId <= 0) {
            resp.sendRedirect(req.getContextPath() + "/login");
            return null;
        }

        ApiClient.Result reply = ApiClient.get(
                Config.get("appointment.url") + "/api/appointments/" + appointmentId);
        if (reply.status == 404) {
            showError(req, resp, 404, "Appointment not found.");
            return null;
        }
        if (!reply.isOk()) {
            showError(req, resp, 503, "Could not check this appointment. Try again later.");
            return null;
        }
        JsonObject booking = objectOrNull(reply.body);
        try {
            if (booking == null
                    || MyAppointmentsServlet.readId(booking.get("appointment_id")) != appointmentId) {
                throw new IllegalArgumentException();
            }
            if (MyAppointmentsServlet.readId(booking.get("patient_id")) != (Integer) sessionId) {
                showError(req, resp, 404, "Appointment not found.");
                return null;
            }
            if (!"CONFIRMED".equals(booking.get("status").getAsString())) {
                showError(req, resp, 409, "Only confirmed appointments can be rescheduled.");
                return null;
            }
        } catch (RuntimeException ex) {
            showError(req, resp, 502, "The appointment service returned unexpected data.");
            return null;
        }
        return booking;
    }

    // Read only the fields the page needs; the current slot is not offered.
    private static List<Map<String, Object>> readSlots(JsonElement body, int currentSlotId) {
        if (body == null || !body.isJsonArray()) {
            throw new IllegalArgumentException("Expected a slots array");
        }
        List<Map<String, Object>> rows = new ArrayList<>();
        for (JsonElement element : body.getAsJsonArray()) {
            if (!element.isJsonObject()) {
                throw new IllegalArgumentException("Expected a slot object");
            }
            JsonObject slot = element.getAsJsonObject();
            int slotId = MyAppointmentsServlet.readId(slot.get("slot_id"));
            if (slotId == currentSlotId) {
                continue;
            }
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("slot_id", slotId);
            row.put("date", text(slot.get("slot_date")));
            row.put("time", text(slot.get("start_time")));
            rows.add(row);
        }
        return rows;
    }

    private static String text(JsonElement value) {
        if (value == null || value.isJsonNull() || !value.isJsonPrimitive()) {
            throw new IllegalArgumentException("Expected text");
        }
        return value.getAsString();
    }

    private static JsonObject objectOrNull(JsonElement value) {
        return value != null && value.isJsonObject() ? value.getAsJsonObject() : null;
    }

    private static int readNumber(String value) {
        if (value == null || !value.matches("[0-9]{1,9}")) {
            return -1;
        }
        return Integer.parseInt(value);
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, int status, String message)
            throws ServletException, IOException {
        resp.setStatus(status);
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
