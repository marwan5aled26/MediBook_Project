package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;

/** GET /login shows the form. POST /login calls Patient login and starts the session. */
@WebServlet("/login")
public class LoginServlet extends HttpServlet {

    // the page after a successful login (DoctorServlet shows index.jsp)
    private static final String AFTER_LOGIN = "/doctors";

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        if (session != null && session.getAttribute("patient_id") != null) {
            resp.sendRedirect(req.getContextPath() + AFTER_LOGIN);   // already logged in
            return;
        }
        req.getRequestDispatcher("/login.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        JsonObject body = new JsonObject();
        body.addProperty("email", req.getParameter("email"));
        body.addProperty("password", req.getParameter("password"));

        ApiClient.Result result = ApiClient.post(
                Config.get("patient.url") + "/api/patients/login", body);

        if (!result.isOk()) {
            req.setAttribute("message", result.errorMessage());
            req.getRequestDispatcher("/error.jsp").forward(req, resp);
            return;
        }

        JsonObject patient = result.body.getAsJsonObject();

        // new session after login (the old one is dropped for safety)
        HttpSession old = req.getSession(false);
        if (old != null) {
            old.invalidate();
        }
        HttpSession session = req.getSession(true);
        session.setAttribute("patient_id", patient.get("patient_id").getAsInt());
        session.setAttribute("patient_name", patient.get("name").getAsString());
        session.setMaxInactiveInterval(30 * 60);                      // 30 minutes

        resp.sendRedirect(req.getContextPath() + AFTER_LOGIN);
    }
}
