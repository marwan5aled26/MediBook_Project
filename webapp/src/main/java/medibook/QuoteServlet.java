package medibook;

import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import java.io.IOException;
import java.math.BigDecimal;
import java.math.RoundingMode;

/** GET /quote?doctor_id=..&slot_id=.. asks Billing for the price and shows book.jsp. */
@WebServlet("/quote")
public class QuoteServlet extends HttpServlet {

    @Override
    protected void doGet(HttpServletRequest req, HttpServletResponse resp)
            throws ServletException, IOException {
        HttpSession session = req.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            resp.sendRedirect(req.getContextPath() + "/login");
            return;
        }
        int patientId = (Integer) session.getAttribute("patient_id");

        int doctorId = readNumber(req.getParameter("doctor_id"));
        int slotId = readNumber(req.getParameter("slot_id"));
        if (doctorId <= 0 || slotId <= 0) {
            showError(req, resp, "doctor_id and slot_id must be positive numbers");
            return;
        }

        // Billing calculates the price. It saves nothing.
        JsonObject body = new JsonObject();
        body.addProperty("patient_id", patientId);
        body.addProperty("doctor_id", doctorId);

        ApiClient.Result reply = ApiClient.post(
                Config.get("billing.url") + "/api/billing/quote", body);
        if (!reply.isOk()) {
            showError(req, resp, reply.errorMessage());
            return;
        }

        JsonObject quote = reply.body.getAsJsonObject();

        req.setAttribute("doctorId", doctorId);
        req.setAttribute("slotId", slotId);
        req.setAttribute("fee", money(quote, "consultation_fee"));
        req.setAttribute("discount", money(quote, "loyalty_discount"));
        req.setAttribute("insurancePlan", plan(quote));
        req.setAttribute("insuranceCovered", money(quote, "insurance_covered"));
        req.setAttribute("bookingFee", money(quote, "booking_fee"));
        req.setAttribute("total", money(quote, "total"));
        req.getRequestDispatcher("/book.jsp").forward(req, resp);
    }

    // 2 decimals and the currency, for example 135.00 EGP
    private static String money(JsonObject quote, String key) {
        if (!quote.has(key) || quote.get(key).isJsonNull()) {
            return "0.00 EGP";
        }
        BigDecimal value = quote.get(key).getAsBigDecimal().setScale(2, RoundingMode.HALF_UP);
        return value.toPlainString() + " EGP";
    }

    private static String plan(JsonObject quote) {
        if (!quote.has("insurance_plan") || quote.get("insurance_plan").isJsonNull()) {
            return "None";
        }
        return quote.get("insurance_plan").getAsString();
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