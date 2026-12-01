package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.io.IOException;

/** GET /register shows the form. POST /register calls Patient service. */
@WebServlet("/register")
public class RegisterServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.getRequestDispatcher("/register.jsp").forward(req, resp);
    }

    @Override
    protected void doPost(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        req.setCharacterEncoding("UTF-8");

        // Gson builds the JSON, so a name like O"Brien is safe
        JsonObject body = new JsonObject();
        body.addProperty("name", req.getParameter("name"));
        body.addProperty("email", req.getParameter("email"));
        body.addProperty("phone", req.getParameter("phone"));
        body.addProperty("password", req.getParameter("password"));

        String plan = req.getParameter("plan");
        if (plan != null && !plan.isBlank()) {          // empty = no insurance
            body.addProperty("insurance_plan_code", plan);
        }

        ApiClient.Result result = ApiClient.post(
                Config.get("patient.url") + "/api/patients/register", body);

        if (result.isOk()) {
            resp.sendRedirect(req.getContextPath() + "/login?registered=1");
        } else {
            // show the service's message on the same form, keep what the user typed
            req.setAttribute("error", result.errorMessage());
            req.getRequestDispatcher("/register.jsp").forward(req, resp);
        }
    }
}
