package medibook;

import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.LinkedHashMap;
import java.util.Map;

import com.google.gson.JsonObject;

import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;

/**
 * POST /book         books the appointment (Appointment service) and redirects to /confirmation.
 * GET  /confirmation shows confirmation.jsp for the last booking of this session.
 * The redirect (Post/Redirect/Get) means a page refresh never sends a second booking.
 */
@WebServlet({"/book", "/confirmation"})
public class BookServlet extends HttpServlet {

    private static final int MAX_REASON = 255;   // appointments.reason is VARCHAR(255)
    private static final int BOOK_TIMEOUT_SECONDS = 20;   // booking calls many services, 5 s is not enough

    // POST /book
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");   // reason can be written in Arabic

        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login");
            return;
        }
        int patientId = (Integer) session.getAttribute("patient_id");

        int doctorId = readNumber(req.getParameter("doctor_id"));
        int slotId = readNumber(req.getParameter("slot_id"));
        String reason = req.getParameter("reason") == null ? "" : req.getParameter("reason").trim();

        if (doctorId <= 0 || slotId <= 0) {
            showError(req, resp, "doctor_id and slot_id must be positive numbers");
            return;
        }
        if (reason.isEmpty()) {
            showError(req, resp, "Please write the reason for the visit");
            return;
        }
        if (reason.length() > MAX_REASON) {
            showError(req, resp, "The reason is too long (maximum " + MAX_REASON + " characters)");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", doctorId);
        body.addProperty("slot_id", slotId);
        body.addProperty("reason", reason);

        ApiClient.Result reply = ApiClient.post(
                Config.get("appointment.url") + "/api/appointments/book", body, BOOK_TIMEOUT_SECONDS);

        if (!reply.isOk()) {
            if (reply.unavailable) {
                showError(req, resp, "This service is temporarily unavailable. If you are not sure "
                        + "the booking went through, please check your appointments before trying again.");
            } else if (reply.status == 409) {
                // somebody else booked this slot a moment ago
                showError(req, resp,
                        "This slot was just booked by someone else. Please choose another slot.");
            } else {
                showError(req, resp, reply.errorMessage());
            }
            return;
        }

        Map<String, Object> booking;
        try {
            booking = readBooking(reply.body.getAsJsonObject());
        } catch (RuntimeException e) {          // missing field, wrong type, body not JSON
            showError(req, resp, "The appointment service sent an unexpected reply");
            return;
        }

        session.setAttribute("lastBooking", booking);
        resp.sendRedirect(req.getContextPath() + "/confirmation");
    }

    // GET /confirmation
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        Object booking = session == null ? null : session.getAttribute("lastBooking");
        if (!"/confirmation".equals(req.getServletPath()) || booking == null) {
            resp.sendRedirect(req.getContextPath() + "/doctors");   // nothing to show
            return;
        }
        req.setAttribute("booking", booking);
        req.getRequestDispatcher("/confirmation.jsp").forward(req, resp);
    }

    // helpers

    // Turns the booking reply into values ready for JSP
    private static Map<String, Object> readBooking(JsonObject reply) {
        JsonObject doctor = reply.getAsJsonObject("doctor");
        JsonObject slot = reply.getAsJsonObject("slot");
        JsonObject invoice = reply.getAsJsonObject("invoice");
        String notification = reply.get("notification").getAsString();

        Map<String, Object> booking = new LinkedHashMap<>();
        booking.put("appointmentId", reply.get("appointment_id").getAsInt());
        booking.put("status", reply.get("status").getAsString());
        booking.put("doctorName", doctor.get("name").getAsString());
        booking.put("room", doctor.get("room").getAsString());
        booking.put("slotDate", slot.get("slot_date").getAsString());
        booking.put("startTime", slot.get("start_time").getAsString());
        booking.put("total", money(invoice, "total"));
        booking.put("insuranceCovered", money(invoice, "insurance_covered"));
        booking.put("bookingFee", money(invoice, "booking_fee"));
        booking.put("notification", notification);
        booking.put("notificationSent", "SENT".equals(notification));
        return booking;
    }

    // 2 decimals and currency
    private static String money(JsonObject json, String key) {
        BigDecimal value = json.get(key).getAsBigDecimal().setScale(2, RoundingMode.HALF_UP);
        return value.toPlainString() + " EGP";
    }

    private static int readNumber(String text) {
        if (text == null) {
            return 0;
        }
        try {
            return Integer.parseInt(text.trim());
        } catch (NumberFormatException e) {
            return 0;
        }
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}