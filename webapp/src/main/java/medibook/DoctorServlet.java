package medibook;

import com.google.gson.Gson;
import com.google.gson.JsonParseException;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.List;
import java.util.TreeSet;

/** GET /doctors?specialty=ENT calls Doctor & Schedule and shows index.jsp. */
@WebServlet("/doctors")
public class DoctorServlet extends HttpServlet {

    private static final Gson gson = new Gson();

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        String specialty = req.getParameter("specialty");
        boolean filtered = specialty != null && !specialty.isBlank();
        if (filtered) {
            specialty = specialty.trim();
        }

        String url = Config.get("doctor.url") + "/api/doctors";

        // All doctors with specialty drop-down list
        ApiClient.Result all = ApiClient.get(url);
        if (!all.isOk()) {
            showError(req, resp, all.errorMessage());
            return;
        }
        List<Doctor> allDoctors = parseDoctors(all);
        if (allDoctors == null) {
            showError(req, resp, "Unexpected reply from the doctor service");
            return;
        }

        TreeSet<String> specialties = new TreeSet<>();
        for (Doctor d : allDoctors) {
            specialties.add(d.getSpecialty());
        }

        // Filters only one specialty
        List<Doctor> shown = allDoctors;
        if (filtered) {
            ApiClient.Result one = ApiClient.get(
                    url + "?specialty=" + URLEncoder.encode(specialty, StandardCharsets.UTF_8));
            if (!one.isOk()) {
                showError(req, resp, one.errorMessage());
                return;
            }
            shown = parseDoctors(one);
            if (shown == null) {
                showError(req, resp, "Unexpected reply from the doctor service");
                return;
            }
        }

        req.setAttribute("doctors", shown);
        req.setAttribute("specialties", specialties);
        req.setAttribute("selectedSpecialty", filtered ? specialty : "");
        req.getRequestDispatcher("/index.jsp").forward(req, resp);
    }

    /** The JSON array -> list of Doctor, or null if the reply has the wrong shape. */
    private static List<Doctor> parseDoctors(ApiClient.Result result) {
        try {
            Doctor[] array = gson.fromJson(result.body, Doctor[].class);
            return array == null ? null : Arrays.asList(array);
        } catch (JsonParseException e) {
            return null;
        }
    }

    private static void showError(HttpServletRequest req, HttpServletResponse resp, String message)
            throws ServletException, IOException {
        req.setAttribute("message", message);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}
