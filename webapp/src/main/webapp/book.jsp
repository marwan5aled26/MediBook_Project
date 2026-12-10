<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Book appointment</title>
    <link rel="stylesheet" href="${pageContext.request.contextPath}/css/style.css">
</head>
<body>
    <h1>Booking summary</h1>

    <table>
        <tr><td>Consultation fee</td><td>${fee}</td></tr>
        <tr><td>Loyalty discount</td><td>${discount}</td></tr>
        <tr><td>Insurance plan</td><td>${insurancePlan}</td></tr>
        <tr><td>Insurance covered</td><td>${insuranceCovered}</td></tr>
        <tr><td>Booking fee</td><td>${bookingFee}</td></tr>
        <tr><td><b>Total to pay</b></td><td><b>${total}</b></td></tr>
    </table>

    <form method="post" action="${pageContext.request.contextPath}/book">
        <input type="hidden" name="doctor_id" value="${doctorId}">
        <input type="hidden" name="slot_id" value="${slotId}">
        <p>
            <label for="reason">Reason for the visit</label><br>
            <textarea id="reason" name="reason" rows="3" cols="40" required></textarea>
        </p>
        <button type="submit">Confirm booking</button>
    </form>
</body>
</html>