package medibook;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.time.LocalDate;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/dashboard")
public class DoctorDashboardServlet extends HttpServlet {

    private static final Gson gson = new Gson();

    // shows the form and the appointments of one doctor on one date
    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        ApiClient.Result doctorsReply = ApiClient.get(Config.get("doctor.url") + "/api/doctors");
        if (!doctorsReply.isOk()) {
            showError(req, resp, doctorsReply.errorMessage());
            return;
        }

        String doctorParam = req.getParameter("doctor_id");
        String dateParam = req.getParameter("date");
        int doctorId = readNumber(doctorParam);
        String date = readDate(dateParam);

        try {
            req.setAttribute("doctors", gson.fromJson(doctorsReply.body, Doctor[].class));

            // search only after the form is submitted
            if (doctorParam != null || dateParam != null) {
                if (doctorId <= 0 || date == null) {
                    showError(req, resp, "Please choose a doctor and a valid date");
                    return;
                }

                ApiClient.Result reply = ApiClient.get(Config.get("appointment.url")
                        + "/api/appointments?doctor_id=" + doctorId + "&date=" + date);
                if (!reply.isOk()) {
                    showError(req, resp, reply.errorMessage());
                    return;
                }

                List<Map<String, Object>> appointments = new ArrayList<>();
                Map<Integer, String> patientNames = new HashMap<>();

                for (JsonElement element : reply.body.getAsJsonArray()) {
                    JsonObject a = element.getAsJsonObject();
                    int patientId = a.get("patient_id").getAsInt();

                    String patientName = patientNames.get(patientId);
                    if (patientName == null) {
                        ApiClient.Result patient = ApiClient.get(
                                Config.get("patient.url") + "/api/patients/" + patientId);
                        if (!patient.isOk()) {
                            showError(req, resp, patient.errorMessage());
                            return;
                        }
                        patientName = patient.body.getAsJsonObject().get("name").getAsString();
                        patientNames.put(patientId, patientName);
                    }

                    ApiClient.Result slot = ApiClient.get(
                            Config.get("doctor.url") + "/api/slots/" + a.get("slot_id").getAsInt());
                    if (!slot.isOk()) {
                        showError(req, resp, slot.errorMessage());
                        return;
                    }

                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("id", a.get("appointment_id").getAsInt());
                    row.put("time", slot.body.getAsJsonObject().get("start_time").getAsString());
                    row.put("patientName", patientName);
                    row.put("reason", a.get("reason").isJsonNull() ? "" : a.get("reason").getAsString());
                    row.put("status", a.get("status").getAsString());
                    appointments.add(row);
                }
                req.setAttribute("appointments", appointments);
            }
        } catch (RuntimeException e) {          // missing field or wrong JSON shape
            showError(req, resp, "Unexpected reply from a service");
            return;
        }

        // show the success message only once
        HttpSession session = req.getSession();
        req.setAttribute("success", session.getAttribute("dashboardMessage"));
        session.removeAttribute("dashboardMessage");

        req.setAttribute("selectedDoctor", doctorId);
        req.setAttribute("selectedDate", date != null ? date : LocalDate.now().toString());
        req.getRequestDispatcher("/doctor.jsp").forward(req, resp);
    }

    // "Mark completed" button
    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        int appointmentId = readNumber(req.getParameter("appointment_id"));
        int doctorId = readNumber(req.getParameter("doctor_id"));
        String date = readDate(req.getParameter("date"));

        if (appointmentId <= 0 || doctorId <= 0 || date == null) {
            showError(req, resp, "Invalid request");
            return;
        }

        ApiClient.Result reply = ApiClient.put(Config.get("appointment.url")
                + "/api/appointments/" + appointmentId + "/complete");
        if (!reply.isOk()) {
            showError(req, resp, reply.errorMessage());
            return;
        }

        req.getSession().setAttribute("dashboardMessage",
                "Appointment #" + appointmentId + " marked as completed");

        // redirect so a refresh doesn't send the request again
        resp.sendRedirect(req.getContextPath() + "/dashboard?doctor_id=" + doctorId + "&date=" + date);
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

    private static String readDate(String text) {
        if (text == null) {
            return null;
        }
        try {
            return LocalDate.parse(text.trim()).toString();
        } catch (DateTimeParseException e) {
            return null;
        }
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
