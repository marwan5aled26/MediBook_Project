package medibook;

import com.google.gson.Gson;
import com.google.gson.JsonParseException;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {

    private static final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        int doctorId = readDoctorId(req.getParameter("doctor_id"));
        if (doctorId <= 0) {
            showError(req, resp, "doctor_id must be a positive number");
            return;
        }

        String base = Config.get("doctor.url") + "/api/doctors/" + doctorId;

        // Avaliable Doctors
        ApiClient.Result doctorReply = ApiClient.get(base);
        if (!doctorReply.isOk()) {
            showError(req, resp, doctorReply.errorMessage());
            return;
        }

        // Available slots
        ApiClient.Result slotsReply = ApiClient.get(base + "/slots");
        if (!slotsReply.isOk()) {
            showError(req, resp, slotsReply.errorMessage());
            return;
        }

        Doctor doctor;
        Slot[] slots;
        try {
            doctor = gson.fromJson(doctorReply.body, Doctor.class);
            slots = gson.fromJson(slotsReply.body, Slot[].class);
        } catch (JsonParseException e) {
            showError(req, resp, "Unexpected reply from the doctor service");
            return;
        }
        if (doctor == null || slots == null) {
            showError(req, resp, "Unexpected reply from the doctor service");
            return;
        }

        // group by date, keeping the order
        Map<String, List<Slot>> slotsByDate = new LinkedHashMap<>();
        for (Slot slot : slots) {
            slotsByDate.computeIfAbsent(slot.getSlotDate(), d -> new ArrayList<>()).add(slot);
        }

        req.setAttribute("doctor", doctor);
        req.setAttribute("slotsByDate", slotsByDate);
        req.getRequestDispatcher("/slots.jsp").forward(req, resp);
    }

    // Returns the number
    private static int readDoctorId(String text) {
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
